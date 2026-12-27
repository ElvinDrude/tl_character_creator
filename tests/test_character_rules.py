"""The character model's guild rules, free skills and stats."""

import pytest

from tl_character_creator.character import (
    Buy,
    ChangePath,
    Character,
    CharacterCheck,
    Created,
    Demoted,
    EarnCP,
    Event,
    FreeSource,
    GrantFree,
    GuildJoining,
    JoinGuild,
    LeaveGuild,
    MakeChoice,
    Promoted,
    ReduceSurcharge,
    Replay,
    Replayer,
    SpendCP,
    character_sheet,
    character_stats,
)
from tl_character_creator.engine import (
    CastingPurchase,
    CostEngine,
    Severity,
    SkillPurchase,
    StatPurchase,
)
from tl_character_creator.engine.details import BackgroundDetail, WeaponDetail
from tl_character_creator.rules import DataSet, WeaponType, load_curation
from tl_character_creator.rules.backgrounds import free_background_allowance
from tl_character_creator.rules.stats import Stat


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(data: DataSet, engine: CostEngine) -> Replayer:
    return Replayer(engine)


def play(replayer: Replayer, *events: Event) -> Replay:
    """Replay a timeline."""
    return replayer.replay(Character(name="Test", events=list(events)))


def skill(name: str, level: int = 0, **extra: str) -> SkillPurchase:
    """A skill purchase."""
    return SkillPurchase(skill=name, level=level, **extra)  # pyright: ignore[reportArgumentType]


def free(purchase: SkillPurchase, source: FreeSource = FreeSource.GUILD) -> GrantFree:
    """A free skill."""
    return GrantFree(purchase=purchase, source=source)


def miracle(casting_list: str, entry: str) -> Buy:
    """Buy a miracle or spell."""
    return Buy(purchase=CastingPurchase(casting_list=casting_list, entry=entry))


def checks(replay: Replay, index: int) -> list[tuple[str, Severity]]:
    """One event's findings as (check, severity) pairs."""
    return [(f.check, f.severity) for f in replay.results[index].findings]


def first_entry(data: DataSet, casting_list: str, level: int) -> str:
    """The first entry of a list at a level."""
    return next(
        e.name
        for line in data.casting_list(casting_list).lines
        for e in line.entries
        if e.level == level
    )


# Membership ---------------------------------------------------------------------------


def test_guild_race_requirement(replayer: Replayer) -> None:
    human = play(
        replayer,
        Created(
            race="Human", classes=["Mage"], joins=GuildJoining(guild="Bladesingers")
        ),
    )
    assert checks(human, 0) == [(CharacterCheck.MEMBERSHIP, Severity.BLOCK)]
    assert human.results[0].findings[0].source == "be an Elf."
    elf = play(
        replayer,
        Created(race="Elf", classes=["Mage"], joins=GuildJoining(guild="Bladesingers")),
    )
    assert elf.results[0].findings == []


def test_temples_take_no_path_or_their_own(replayer: Replayer) -> None:
    """Guilds page: "You may only join that guild if you follow that Path(s) OR you
    have no Path" (R210): a Temple takes a character with no Path, or its own; with
    another Path, joining is blocked."""
    priest = Created(race="Human", classes=["Priest"])
    temple = JoinGuild(guild="Temple of Order")
    assert play(replayer, priest, temple).blocked == []
    order = priest.model_copy(update={"path": "Order"})
    assert play(replayer, order, temple).blocked == []
    chaos = play(replayer, priest.model_copy(update={"path": "Chaos"}), temple)
    assert checks(chaos, 1) == [(CharacterCheck.MEMBERSHIP, Severity.BLOCK)]


def test_a_guild_allowing_no_path_checks_the_first_path(replayer: Replayer) -> None:
    """Paladins may join with no Path; the first miracle must then be for one of
    theirs (Guilds page)."""
    paladin = Created(
        race="Human", classes=["Priest"], joins=GuildJoining(guild="Paladins")
    )
    assert play(replayer, paladin).blocked == []
    chaos = play(replayer, paladin, miracle("Chaos", "Destroy (T)"))
    assert checks(chaos, 1) == [(CharacterCheck.MEMBERSHIP, Severity.BLOCK)]
    order = play(replayer, paladin, miracle("Order", "Heal Wounds 4"))
    assert order.blocked == []


def test_outkingdom_characters_cannot_join_guilds(replayer: Replayer) -> None:
    replay = play(
        replayer,
        Created(race="Barbarian", classes=["Berserker"]),
        JoinGuild(guild="Guards"),
    )
    assert checks(replay, 1) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    assert replay.state.guild is None


# School balance and Principle alternation ---------------------------------------------


def test_tower_school_balance(replayer: Replayer, data: DataSet) -> None:
    """Towers: the primary school's spell levels must be at least 3 x the others'."""
    tower = Created(
        race="Elf", classes=["Mage"], cp=200, joins=GuildJoining(guild="Towers")
    )
    replay = play(
        replayer,
        tower,
        miracle("Fire", first_entry(data, "Fire", 0)),
        miracle("Earth", first_entry(data, "Earth", 0)),
    )
    assert replay.results[1].findings == []
    balance = [f for f in replay.results[2].findings if f.check == "school_balance"]
    assert balance and balance[0].severity is Severity.WARNING
    assert "Fire spell levels (1) must be at least 3 x" in balance[0].message


def test_principle_alternation(replayer: Replayer) -> None:
    """Religion page: a Priest of Justice must learn a Life miracle after an Order
    one."""
    justice = Created(race="Human", classes=["Priest"], cp=100, path="Justice")
    replay = play(
        replayer,
        justice,
        miracle("Order", "Heal Wounds 4"),
        miracle("Order", "Mend (T)"),
        miracle("Life", "Heal Life 4"),
        miracle("Order", "Mend (T)"),
    )
    assert checks(replay, 1) == []
    assert checks(replay, 2) == [
        (CharacterCheck.PRINCIPLE_ALTERNATION, Severity.WARNING)
    ]
    assert "Life" in replay.results[2].findings[0].message
    assert checks(replay, 3) == []


# Free skills --------------------------------------------------------------------------


def test_guild_free_skills_are_limited(replayer: Replayer) -> None:
    """Guards: two Armour Proficiencies of their choice."""
    guard = Created(
        race="Human", classes=["Warrior"], joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        free(skill("Plate Proficiency")),
        free(skill("Chain Proficiency")),
        free(skill("Banded Proficiency")),
        free(skill("Dagger Proficiency")),
    )
    assert [r.findings for r in replay.results[1:3]] == [[], []]
    assert checks(replay, 3) == [(CharacterCheck.FREE_SKILL, Severity.WARNING)]
    assert checks(replay, 4) == [(CharacterCheck.FREE_SKILL, Severity.WARNING)]
    assert replay.state.cp_spent == 0


def test_named_free_skills_once_each(replayer: Replayer) -> None:
    """Healers: Discern Wounds and Bind Wounds."""
    healer = Created(
        race="Human", classes=["Priest"], joins=GuildJoining(guild="Healers")
    )
    replay = play(
        replayer,
        healer,
        free(skill("Discern Wounds")),
        free(skill("Discern Wounds")),
        free(skill("Bind Wounds")),
    )
    assert set(checks(replay, 2)) == {
        (CharacterCheck.DUPLICATE, Severity.BLOCK),
        (CharacterCheck.FREE_SKILL, Severity.WARNING),
    }
    assert checks(replay, 3) == []


def test_free_skill_that_comes_with_a_purchase(replayer: Replayer) -> None:
    """Bounty Hunters: a free Subdue Proficiency with a weapon Specialisation."""
    hunter = Created(
        race="Human",
        classes=["Warrior"],
        cp=50,
        joins=GuildJoining(guild="Bounty Hunters"),
    )
    sharp = WeaponDetail(type=WeaponType("1H Sharp"))
    subdue = GrantFree(
        purchase=SkillPurchase(skill="Subdue Proficiency", detail=sharp),
        source=FreeSource.GUILD,
    )
    proficiency = SkillPurchase(skill="1H Weapon Proficiency", detail=sharp)
    early = play(replayer, hunter, Buy(purchase=proficiency), subdue)
    assert checks(early, 2) == [(CharacterCheck.FREE_SKILL, Severity.WARNING)]
    later = play(
        replayer,
        hunter,
        Buy(purchase=proficiency),
        Buy(purchase=SkillPurchase(skill="1H Weapon Specialisation", detail=sharp)),
        subdue,
    )
    assert later.results[3].findings == []


def test_free_background_skills(replayer: Replayer) -> None:
    """Backgrounds page: 4 free up to Rank 10, one more every 10 Ranks."""
    assert [free_background_allowance(r) for r in (2, 9, 10, 25)] == [4, 4, 5, 6]

    def background(name: str) -> GrantFree:
        detail = BackgroundDetail(name=name)
        purchase = SkillPurchase(skill="Background Skills", detail=detail)
        return GrantFree(purchase=purchase, source=FreeSource.BACKGROUND)

    nomad = [
        "Climbing",
        "Cooking",
        "Riding",
        "Rowing",
        "Sailing",
        "Swimming",
        "Tanning",
    ]
    free = [background(n) for n in nomad]
    start = Created(race="Human", classes=["Scout"], background="Nomad")
    replay = play(replayer, start, *free[:5], EarnCP(cp=80), free[5])
    assert [checks(replay, i) for i in range(1, 5)] == [[]] * 4
    assert checks(replay, 5) == [(CharacterCheck.FREE_SKILL, Severity.WARNING)]
    assert checks(replay, 7) == [(CharacterCheck.FREE_SKILL, Severity.WARNING)]
    ok = play(replayer, start.model_copy(update={"cp": 100}), *free[:5])
    assert ok.results[5].findings == []  # Rank 10: a fifth


# Promotions ---------------------------------------------------------------------------


def test_promotions_give_bonus_cp(replayer: Replayer) -> None:
    guard = Created(
        race="Human", classes=["Warrior"], cp=200, joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        Promoted(title="Admiral"),
        LeaveGuild(),
    )
    assert checks(replay, 1) == []
    assert checks(replay, 2) == [(CharacterCheck.RANK_DUE, Severity.NOTE)]
    assert checks(replay, 3) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    assert replay.state.cp_bonus == 15  # kept after leaving
    assert replay.state.ranks.gained == ["Corporal", "Sergeant"]
    loner = play(
        replayer, Created(race="Human", classes=["Warrior"]), Promoted(title="Corporal")
    )
    assert checks(loner, 1) == [(CharacterCheck.GUILD, Severity.BLOCK)]


# Stats --------------------------------------------------------------------------------


def test_stats_from_purchases(replayer: Replayer, engine: CostEngine) -> None:
    life = Buy(purchase=StatPurchase(stat=Stat.LIFE))
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"], cp=300),
        life,
        life,
        *[Buy(purchase=skill("Dexterity", n)) for n in (1, 2)],
        Buy(purchase=skill("Strength")),
        Buy(purchase=skill("Double Strength")),
    )
    stats = character_stats(replay.state, engine)
    human = engine.dataset.race("Human")
    assert stats.life == human.life.start + 2
    assert (stats.dexterity, stats.strength) == (2, 2)
    assert stats.death_threshold == human.death_threshold


def test_class_section_changes_life(replayer: Replayer, engine: CostEngine) -> None:
    """Barbarian Berserkers: Base Life 33 and Life Threshold 45 (Human's are 30, 30)."""
    life = Buy(purchase=StatPurchase(stat=Stat.LIFE))
    replay = play(
        replayer, Created(race="Barbarian", classes=["Berserker"], cp=200), *[life] * 31
    )
    costs = [r.cost for r in replay.results[1:]]
    assert costs[30] == costs[0]  # point 31 is still within the threshold of 45
    assert character_stats(replay.state, engine).life == 33 + 31


def test_guild_bonuses_and_kept_ones(replayer: Replayer, engine: CostEngine) -> None:
    """Temple of Life: Standing equal to Guild Rank, armour Guild Rank / 10. Both are
    [KEEP RESTRICTED]: after leaving, they're kept at their value on leaving, while
    following the Temple's requirements."""
    sage = Created(
        race="Human",
        classes=["Priest"],
        cp=250,
        path="Life",
        joins=GuildJoining(guild="Temple of Life"),
    )
    member = play(replayer, sage)
    stats = character_stats(member.state, engine)
    human = engine.dataset.race("Human")
    assert stats.standing == human.standing.start + 25
    assert (stats.armour_normal, stats.armour_power) == (2, 2)
    left = play(replayer, sage, LeaveGuild(), EarnCP(cp=100))
    after = character_stats(left.state, engine)
    assert after.standing == human.standing.start
    kept = {(c.stat, c.amount) for c in after.conditional}
    assert {("standing", 25), ("normal armour", 2), ("power armour", 2)} <= kept
    assert all("Temple of Life requirements" in c.condition for c in after.conditional)


# Stated prerequisites -----------------------------------------------------------------


def test_stated_prerequisites_add_to_the_row(replayer: Replayer) -> None:
    """Fire Ball 2 starts its row, but its description needs Fire Dart 10."""
    mage = Created(race="Elf", classes=["Mage"], cp=500)
    darts = [miracle("Fire", f"Fire Dart {n}") for n in (2, 4, 6, 8, 10)]
    early = play(replayer, mage, miracle("Fire", "Fire Ball 2"))
    blocks = [f for f in early.results[1].findings if f.check == "prerequisite"]
    assert [f.message for f in blocks] == ["needs Fire Dart 10 first"]
    later = play(replayer, mage, *darts, miracle("Fire", "Fire Ball 2"))
    assert not [f for f in later.results[6].findings if f.check == "prerequisite"]


def test_skill_prerequisites_of_castings(replayer: Replayer) -> None:
    """Healers' Triage needs the Discern Wounds skill."""
    healer = Created(
        race="Human",
        classes=["Priest"],
        path="Life",
        joins=GuildJoining(guild="Healers"),
    )
    triage = Buy(
        purchase=CastingPurchase(
            casting_list="Healers (Triage)", entry="Triage 1", order_list="Life"
        )
    )
    without = play(replayer, healer, triage)
    assert (CharacterCheck.PREREQUISITE, Severity.BLOCK) in checks(without, 1)
    discern = free(skill("Discern Wounds"))
    with_skill = play(replayer, healer, discern, triage)
    assert (CharacterCheck.PREREQUISITE, Severity.BLOCK) not in checks(with_skill, 2)


# Path changes -------------------------------------------------------------------------


def test_an_unknown_path_at_creation_is_blocked(replayer: Replayer) -> None:
    """A Path given at creation is checked as a change of Path is: an unknown one
    is a block, and not set."""
    replay = play(replayer, Created(race="Human", classes=["Priest"], path="Nopeness"))
    assert replay.state.path is None
    assert (CharacterCheck.PATH, Severity.BLOCK) in checks(replay, 0)


def test_no_path_to_change(replayer: Replayer) -> None:
    """With no Path yet, there's none to change (and no +1 on later prices): the
    first miracle, ceremony, consecration or Runes bought sets it (Religion page)."""
    priest = Created(race="Human", classes=["Priest"])
    replay = play(replayer, priest, ChangePath(path="Freedom"))
    assert replay.state.path is None
    assert checks(replay, 1) == [(CharacterCheck.PATH, Severity.BLOCK)]


def test_a_change_to_the_same_path_is_blocked(replayer: Replayer) -> None:
    """Changing to the Path already followed isn't a change: blocked, and later
    prices don't go up."""
    life = Created(race="Human", classes=["Priest"], cp=200, path="Life")
    dagger = Buy(purchase=SkillPurchase(skill="Dagger Proficiency"))
    plain = play(replayer, life, dagger)
    replay = play(replayer, life, ChangePath(path="Life"), dagger)
    assert checks(replay, 1) == [(CharacterCheck.PATH, Severity.BLOCK)]
    assert replay.state.path_changes == 0
    assert replay.results[2].cost == plain.results[1].cost


def test_path_change(replayer: Replayer) -> None:
    """Religion page: a Priest of Justice who changes to Freedom loses his Order
    miracles, pays 1 CP more for everything, and must balance Life and Chaos."""
    justice = Created(race="Human", classes=["Priest"], cp=200, path="Justice")

    def background(name: str) -> Buy:  # a flat 5 CP for every class
        detail = BackgroundDetail(name=name)
        return Buy(purchase=SkillPurchase(skill="Background Skills", detail=detail))

    replay = play(
        replayer,
        justice,
        miracle("Order", "Heal Wounds 4"),
        miracle("Life", "Heal Life 4"),
        background("Climbing"),
        ChangePath(path="Freedom"),
        background("Swimming"),
        miracle("Chaos", "Destroy (T)"),
        background("Riding"),
    )
    state = replay.state
    assert not state.owns(CastingPurchase(casting_list="Order", entry="Heal Wounds 4"))
    assert state.owns(CastingPurchase(casting_list="Life", entry="Heal Life 4"))
    miracles = [o for o in state.owned if isinstance(o.purchase, CastingPurchase)]
    assert [o.lost for o in miracles[:2]] == [True, False]
    before, after = replay.results[3].cost or 0, replay.results[5].cost or 0
    assert after == before + 1
    assert checks(replay, 5) == [(CharacterCheck.PATH_BALANCE, Severity.WARNING)]
    assert checks(replay, 6) == []  # a Chaos miracle balances Life
    assert checks(replay, 7) == []


def test_path_change_breaks_a_temple_membership(replayer: Replayer) -> None:
    priest = Created(
        race="Human",
        classes=["Priest"],
        path="Justice",
        joins=GuildJoining(guild="Temple of Justice"),
    )
    replay = play(replayer, priest, ChangePath(path="Freedom"), ChangePath(path="Fish"))
    assert checks(replay, 1) == [(CharacterCheck.MEMBERSHIP, Severity.BLOCK)]
    assert checks(replay, 2) == [(CharacterCheck.PATH, Severity.BLOCK)]


# Surcharge reductions -----------------------------------------------------------------


def druid_at(cp: int) -> Created:
    """A Human Priest Druid (Path of Nature), joined at creation."""
    return Created(
        race="Human",
        classes=["Priest"],
        cp=cp,
        path="Nature",
        joins=GuildJoining(guild="Druids"),
    )


def test_druid_surcharge_reduction(replayer: Replayer) -> None:
    """Every 15 Guild Ranks a Druid may reduce a Sect's surcharge by 1, for Sects
    already learnt; it applies to later purchases while in the guild."""
    replay = play(
        replayer,
        druid_at(100),
        miracle("Animal", "Claw Hand 3"),
        miracle("Tree", "Trip"),  # Tree secondary: +1
        EarnCP(cp=50),  # Guild Rank 15
        ReduceSurcharge(casting_list="Tree"),
        miracle("Tree", "Tree Heal (S) 5"),
        ReduceSurcharge(casting_list="Tree"),
        LeaveGuild(),
        miracle("Tree", "Discern Nature"),
    )
    assert checks(replay, 4) == []
    assert [replay.results[i].cost for i in (2, 5, 8)] == [4, 2, 4]
    second = replay.results[6].findings
    assert [f.check for f in second] == [CharacterCheck.SURCHARGE_REDUCTION]
    assert "comes at Guild Rank 30" in second[0].message


def test_surcharge_reductions_cannot_be_delayed_or_for_new_lists(
    replayer: Replayer,
) -> None:
    """Druids: "this bonus cannot be delayed": one not taken at Guild Rank 15 is lost,
    so one taken at Guild Rank 30 is the Guild Rank 30 one; and it's for a Sect
    already learnt."""
    late = play(
        replayer,
        druid_at(100),
        miracle("Animal", "Claw Hand 3"),
        miracle("Tree", "Trip"),
        EarnCP(cp=200),  # Guild Rank 30: the first was due at 15
        ReduceSurcharge(casting_list="Tree"),
        ReduceSurcharge(casting_list="Tree"),
    )
    assert checks(late, 4) == []
    second = late.results[5].findings[0].message
    assert "next reduction comes at Guild Rank 45" in second
    new_sect = play(
        replayer,
        druid_at(150),
        miracle("Animal", "Claw Hand 3"),
        miracle("Weather", "Thunder Clap 1"),  # learnt at Guild Rank 15
        ReduceSurcharge(casting_list="Weather"),
    )
    assert "nothing was learnt from Weather before Guild Rank 15" in (
        new_sect.results[3].findings[0].message
    )
    wrong = play(replayer, druid_at(150), ReduceSurcharge(casting_list="Fire"))
    assert checks(wrong, 1) == [(CharacterCheck.SURCHARGE_REDUCTION, Severity.BLOCK)]


def test_sy_takes_no_reduction_at_guild_rank_30(replayer: Replayer) -> None:
    """Druids, Sy: Tree reduced at Guild Rank 15; at 30 no other Sect learnt, so no
    reduction; at 45 Weather (Rust learnt since), +2 to +1."""
    replay = play(
        replayer,
        druid_at(100),
        miracle("Animal", "Claw Hand 3"),
        miracle("Tree", "Tree Heal (S) 5"),  # Tree: +1
        EarnCP(cp=50),  # Guild Rank 15
        ReduceSurcharge(casting_list="Tree"),  # Tree: +0
        EarnCP(cp=150),  # Guild Rank 30: nothing to reduce
        miracle("Weather", "Rust (T)"),  # Weather: +2
        EarnCP(cp=150),  # Guild Rank 45
        ReduceSurcharge(casting_list="Weather"),  # Weather: +1
        miracle("Weather", "Rust (R)"),
    )
    assert checks(replay, 4) == []
    assert checks(replay, 8) == []
    assert replay.results[9].cost == 6  # Rust (R), level 1, as level 2: 2 x (2 + 1)


# The character sheet ------------------------------------------------------------------


def test_defender_title_and_rank_abilities(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A Sergeant's abilities replace the Corporal's; officer abilities follow the
    chosen style."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=500, joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        MakeChoice(choice="defender_officer_style", option="Bravado"),
    )
    assert checks(replay, 3) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    sheet = character_sheet(replay.state, engine)
    assert sheet.title == "Guard Sergeant"
    names = [(e.name, e.uses_per_day) for e in sheet.entries]
    assert ("Remove Fear (R)", 2) in names  # Sergeant's, not Corporal's 1/day
    assert ("Remove Fear (R)", 1) not in names
    left = play(replayer, guard, Promoted(title="Corporal"), LeaveGuild())
    assert (
        character_sheet(left.state, engine).entries == []
    )  # rank abilities are [LOSE]


def sheet_names(replay: Replay, engine: CostEngine) -> list[tuple[str, int | None]]:
    """The character sheet's entries as (name, uses per day)."""
    return [
        (e.name, e.uses_per_day) for e in character_sheet(replay.state, engine).entries
    ]


def test_officer_bonuses_come_one_title_late(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Defenders page, Kelvor: a Sergeant who becomes a Lieutenant gains nothing; as a
    Captain he gains the Lieutenant bonuses, as an Overcaptain the Captain's, always one
    title behind. He keeps the Sergeant bonuses (user rulings)."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=800, joins=GuildJoining(guild="Guards")
    )
    events: list[Event] = [
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        MakeChoice(choice="defender_officer_style", option="Inspire"),
        Promoted(title="Lieutenant"),
    ]
    lieutenant = play(replayer, *events)
    assert checks(lieutenant, 4) == [(CharacterCheck.RANK_REQUEST, Severity.WARNING)]
    assert character_sheet(lieutenant.state, engine).title == "Guard Lieutenant"
    names = sheet_names(lieutenant, engine)
    assert ("Remove Fear (R)", 2) in names
    assert not any(name.startswith("Inspire") for name, _ in names)
    assert not any(name.startswith("Superior") for name, _ in names)
    captain = play(replayer, *events, Promoted(title="Captain"))
    names = sheet_names(captain, engine)
    assert ("Inspire: Willpower 1", 1) in names  # the Lieutenant's
    assert ("Remove Fear (R)", 2) in names  # the Sergeant's, kept
    assert captain.state.cp_bonus == 15  # Corporal 5 + Sergeant 10
    overcaptain = play(
        replayer, *events, Promoted(title="Captain"), Promoted(title="Overcaptain")
    )
    names = sheet_names(overcaptain, engine)
    assert ("Inspire: Willpower 1", 2) in names  # the Captain's
    gifts = [name for name, _ in names if name.startswith("Superior")]
    assert len(gifts) == 2  # Lieutenant's and Captain's gifts add up (user ruling)


def test_equipment_gifts_add_up_and_go_on_demotion(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Defenders page: each new officer rank gives a piece of equipment (they add up,
    user ruling); on demotion it's taken back, and given back on re-promotion."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=1200, joins=GuildJoining(guild="Guards")
    )
    officer: list[Event] = [
        guard,
        Promoted(title="Lieutenant"),
        Promoted(title="Captain"),
        Promoted(title="Overcaptain"),
    ]

    def gifts(*events: Event) -> list[str]:
        return [
            e.name
            for e in character_sheet(play(replayer, *events).state, engine).entries
            if e.kind == "equipment"
        ]

    assert len(gifts(*officer)) == 3  # Superior, Superior, Master
    assert any(g.startswith("Master") for g in gifts(*officer))
    demoted = [*officer, Demoted(title="Captain")]
    assert len(gifts(*demoted)) == 2
    assert len(gifts(*demoted, Promoted(title="Overcaptain"))) == 3


def test_bonus_cp_once_per_title(replayer: Replayer) -> None:
    """Defenders page, Marduk: demoted to Corporal and promoted to Sergeant again, he
    doesn't get the 10 bonus CP again."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=500, joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        Demoted(title="Corporal"),
        Promoted(title="Sergeant"),
        Demoted(title="Lead Sergeant"),
        Demoted(title="Lieutenant"),
    )
    assert replay.state.cp_bonus == 15
    assert replay.state.ranks.held == {
        "Non Commissioned Officer (NCO) Ranks": "Sergeant"
    }
    assert checks(replay, 5) == [(CharacterCheck.GUILD, Severity.BLOCK)]  # not lower
    assert checks(replay, 6) == [(CharacterCheck.GUILD, Severity.BLOCK)]  # none held


def test_a_promotion_must_be_to_a_higher_title(replayer: Replayer) -> None:
    """A promotion to the title held, or one below it, is blocked and changes nothing:
    dropping a title is a demotion."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=500, joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        Promoted(title="Sergeant"),
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
    )
    assert checks(replay, 2) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    assert checks(replay, 3) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    held = replay.state.ranks.held
    assert held == {"Non Commissioned Officer (NCO) Ranks": "Sergeant"}
    assert replay.state.cp_bonus == 10  # the Sergeant's, once


def test_demotion_drops_the_abilities(replayer: Replayer, engine: CostEngine) -> None:
    guard = Created(
        race="Human", classes=["Warrior"], cp=500, joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        Demoted(title="Corporal"),
    )
    assert ("Remove Fear (R)", 1) in sheet_names(replay, engine)
    assert character_sheet(replay.state, engine).title == "Guard Corporal"


def test_bought_commission(replayer: Replayer, engine: CostEngine) -> None:
    """Defenders page, Issuis: a bought commission has no minimum Guild Rank and no
    superior equipment, and later promotions must be bought too."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=100, joins=GuildJoining(guild="Guards")
    )
    style = MakeChoice(choice="defender_officer_style", option="Self Preservation")
    replay = play(
        replayer,
        guard,
        style,
        Promoted(title="Lieutenant", bought=True),
        Promoted(title="Captain"),
        Promoted(title="Corporal", bought=True),
    )
    assert checks(replay, 2) == [
        (CharacterCheck.RANK_DUE, Severity.NOTE),  # costs at least 45 Groats
        (CharacterCheck.RANK_REQUEST, Severity.WARNING),
    ]
    assert "45 Groats" in replay.results[2].findings[0].message
    assert checks(replay, 3) == [
        (CharacterCheck.BOUGHT_RANK, Severity.WARNING),
        (CharacterCheck.RANK_DUE, Severity.NOTE),
        (CharacterCheck.RANK_REQUEST, Severity.WARNING),
    ]
    assert (CharacterCheck.GUILD, Severity.BLOCK) in checks(replay, 4)
    lieutenant = play(replayer, guard, style, Promoted(title="Lieutenant", bought=True))
    kinds = [e.kind for e in character_sheet(lieutenant.state, engine).entries]
    assert "equipment" not in kinds
    assert "ability" in kinds  # Self Preservation: Dexterity 1


def test_officer_style_change_restarts_at_lieutenant(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Defenders page: a changed style starts with the Lieutenant ability and improves
    with every title; after a second change, with every other title (user ruling)."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=1500, joins=GuildJoining(guild="Guards")
    )
    inspire = MakeChoice(choice="defender_officer_style", option="Inspire")
    preserve = MakeChoice(choice="defender_officer_style", option="Self Preservation")
    officer: list[Event] = [
        guard,
        inspire,
        Promoted(title="Lieutenant"),
        Promoted(title="Captain"),
        Promoted(title="Overcaptain"),
    ]

    def style(*events: Event) -> list[tuple[str, int | None]]:
        names = sheet_names(play(replayer, *officer, *events), engine)
        return [n for n in names if n[0].startswith(("Inspire", "Self"))]

    assert style() == [("Inspire: Willpower 1", 2), ("Inspire: Toughness 1", 1)]
    assert style(preserve) == [("Self Preservation: Dexterity 1", 1)]
    major = Promoted(title="Lieutenant-Major")
    assert ("Self Preservation: Toughness 1", 1) in style(preserve, major)  # Captain's
    twice = [preserve, inspire, major]
    assert style(*twice) == [("Inspire: Willpower 1", 1)]  # every other title
    assert style(*twice, Promoted(title="Major")) == [("Inspire: Willpower 1", 2)]


def test_sheet_abilities_scale_with_rank(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Barbarian Berserkers rage Rank / 5 times a day."""
    berserker = play(replayer, Created(race="Barbarian", classes=["Berserker"], cp=450))
    assert berserker.blocked == []  # Barbarians are Humans
    rage = next(
        e
        for e in character_sheet(berserker.state, engine).entries
        if e.name == "Berserk Rage"
    )
    assert (rage.uses_per_day, rage.origin) == (9, "Barbarian Berserker")


def test_cp_spent_on_things_the_app_cannot_price(replayer: Replayer) -> None:
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"]),
        SpendCP(cp=12, note="a removed skill"),
    )
    assert (replay.results[1].cost, replay.state.cp_spent) == (12, 12)
