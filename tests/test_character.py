"""The character model: timelines replayed against the rules."""

import pytest
from pydantic import ValidationError

from tl_character_creator.character import (
    Adjustment,
    Buy,
    ChangePath,
    Character,
    CharacterCheck,
    Created,
    EarnCP,
    Event,
    FreeSource,
    GrantFree,
    GuildJoining,
    JoinGuild,
    LeaveGuild,
    MakeChoice,
    ReduceSurcharge,
    Replay,
    Replayer,
    SpendMP,
)
from tl_character_creator.engine import (
    CastingPurchase,
    Check,
    CombinedPurchase,
    CostEngine,
    Severity,
    SkillPurchase,
    StatPurchase,
)
from tl_character_creator.engine.details import FavouredDetail, TrapDetail
from tl_character_creator.rules import DataSet, WeaponType, load_curation
from tl_character_creator.rules.characters import mp_rate
from tl_character_creator.rules.stats import Stat


@pytest.fixture(scope="module")
def replayer(data: DataSet) -> Replayer:
    return Replayer(data, CostEngine(data, load_curation()))


def play(replayer: Replayer, *events: Event) -> Replay:
    """Replay a timeline."""
    return replayer.replay(Character(name="Test", events=list(events)))


def buy(
    skill: str,
    level: int = 0,
    approved: list[Check | CharacterCheck] | None = None,
    **extra: object,
) -> Buy:
    """Buy a skill step or level (extra: the purchase's other fields)."""
    purchase = SkillPurchase(skill=skill, level=level, **extra)  # pyright: ignore[reportArgumentType]
    return Buy(purchase=purchase, approved=list(approved or []))


def spell(
    casting_list: str, entry: str, approved: list[Check | CharacterCheck] | None = None
) -> Buy:
    """Buy a spell or miracle."""
    purchase = CastingPurchase(casting_list=casting_list, entry=entry)
    return Buy(purchase=purchase, approved=list(approved or []))


def checks(replay: Replay, index: int) -> list[tuple[str, Severity]]:
    """One event's findings as (check, severity) pairs."""
    return [(f.check, f.severity) for f in replay.results[index].findings]


ELF_MAGE = Created(race="Elf", classes=["Mage"])
SWORD = FavouredDetail(type=WeaponType("1H Sharp"), weapon="Sword")
AXE = FavouredDetail(type=WeaponType("1H Sharp"), weapon="Axe")
DAZZLE = TrapDetail(trap="Dazzle 2")


# School, Path and Sect order --------------------------------------------------------


def test_winterlight_school_order(replayer: Replayer, data: DataSet) -> None:
    """Magic page: Winterlight learns Detect Magic (General primary), then Magic
    Ritual (Fire) 0 (Fire secondary, Earth & Air tertiary, Water closed)."""
    water = data.casting_list("Water").lines[0].entries[0].name
    replay = play(
        replayer,
        ELF_MAGE,
        EarnCP(cp=20),
        spell("General", "Detect Magic"),
        buy("Magic Ritual", 0, casting_list="Fire"),
        spell("Earth", "Endurance 3"),
        spell("Air", "Air Blast 2"),
        spell("Water", water),
    )
    assert [r.cost for r in replay.results[2:6]] == [2, 9, 6, 6]
    assert replay.state.schools == [["General"], ["Fire"], ["Air", "Earth"], ["Water"]]
    assert checks(replay, 6) == [(CharacterCheck.OPPOSING_SCHOOL, Severity.BLOCK)]
    assert "Water" in replay.state.closed_schools


def test_path_from_the_first_miracle_and_principles(replayer: Replayer) -> None:
    priest = Created(race="Human", classes=["Priest"])
    order = play(replayer, priest, spell("Order", "Heal Wounds 4"))
    assert order.state.path == "Order"
    justice = play(
        replayer,
        priest.model_copy(update={"path": "Justice"}),
        spell("Order", "Heal Wounds 4"),
        spell("Chaos", "Destroy (T)"),
    )
    assert justice.results[1].cost == 4  # a Principle of Justice: a level higher
    assert checks(justice, 2) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]


def test_path_runes_set_the_path(replayer: Replayer) -> None:
    """Religion page: the first Read/Write <Path> Runes determine the Path, like a
    first miracle; Runes name the Path, so they can set Justice."""
    priest = Created(race="Human", classes=["Priest"])
    runes = buy("Read/Write Path Runes", casting_list="Justice")
    replay = play(replayer, priest, runes, spell("Chaos", "Destroy (T)"))
    assert replay.state.path == "Justice"
    assert checks(replay, 2) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]
    tree = play(replayer, priest, buy("Read/Write Path Runes", casting_list="Tree"))
    assert (tree.state.path, tree.state.sects) == ("Nature", ["Tree"])


def test_path_runes_own_path_first_then_adjacent(replayer: Replayer) -> None:
    """Skills (New): a character's first Path Runes are their own Path's; then those of
    the Paths closest to it, not diagonal (Flint, Order: Justice, Balance, Might)."""
    order = Created(race="Human", classes=["Priest"], path="Order")
    replay = play(
        replayer,
        order,
        buy("Read/Write Path Runes", casting_list="Justice"),
        buy("Read/Write Path Runes", casting_list="Order"),
        buy("Read/Write Path Runes", casting_list="Balance"),
        buy("Read/Write Path Runes", casting_list="Freedom"),
    )
    assert checks(replay, 1) == [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert checks(replay, 2) == []
    assert checks(replay, 3) == []
    assert checks(replay, 4) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]
    justice = order.model_copy(update={"path": "Justice"})
    just = play(  # Just, Justice: Life and Order after Justice
        replayer,
        justice,
        buy("Read/Write Path Runes", casting_list="Justice"),
        buy("Read/Write Path Runes", casting_list="Life"),
    )
    assert just.blocked == []


def test_ceremonies_for_the_own_path_only(replayer: Replayer) -> None:
    """Skills (New): Religious Ceremony and Consecrate Item only for the character's
    own Path or Sect; p is the Path's number of Principles (Religion page)."""
    justice = Created(race="Human", classes=["Priest"], path="Justice", cp=100)
    replay = play(
        replayer,
        justice,
        buy("Religious Ceremony", casting_list="Justice"),
        buy("Religious Ceremony", casting_list="Life"),
        buy("Consecrate Item", casting_list="Order"),
        buy("Consecrate Item", casting_list="Justice"),
    )
    assert replay.results[1].cost == 16  # p x (8 + 0), p = 2 worked out
    assert checks(replay, 1) == []
    assert checks(replay, 2) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]
    assert checks(replay, 3) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]
    assert (checks(replay, 4), replay.results[4].cost) == ([], 16)  # p = 2 too
    nature = Created(race="Human", classes=["Priest"], path="Nature", cp=100)
    sects = play(
        replayer,
        nature,
        buy("Religious Ceremony", casting_list="Tree"),
        buy("Consecrate Item", casting_list="Animal"),
    )
    assert sects.blocked == []
    assert sects.state.sects == ["Tree", "Animal"]


def test_artificers_consecrate_for_adjacent_paths(replayer: Replayer) -> None:
    """Artificers: Consecrate Item for adjacent Paths, at +1 surcharge (user ruling);
    two-thirds cost. Not for other Paths, and not for non-members."""
    artificer = Created(
        race="Human",
        classes=["Priest"],
        path="Order",
        cp=100,
        joins=GuildJoining(guild="Artificers"),
    )
    replay = play(
        replayer,
        artificer,
        buy("Consecrate Item", casting_list="Order"),
        buy("Consecrate Item", casting_list="Justice"),
        buy("Consecrate Item", casting_list="Freedom"),
    )
    assert replay.results[1].cost == 5  # 1 x (8 + 0) = 8, x 2/3
    assert replay.results[2].cost == 12  # 2 x (8 + 0 + 1) = 18, x 2/3
    assert checks(replay, 2) == []
    assert checks(replay, 3) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]
    priest = artificer.model_copy(update={"joins": None})
    alone = play(replayer, priest, buy("Consecrate Item", casting_list="Justice"))
    assert checks(alone, 1) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]


def test_school_runes_set_the_school_order(replayer: Replayer) -> None:
    replay = play(
        replayer, ELF_MAGE, buy("Read/Write School Runes", casting_list="Fire")
    )
    assert replay.state.schools == [["Fire"], ["Air", "Earth"]]


def test_unknown_names_block_rather_than_stop_the_replay(replayer: Replayer) -> None:
    """A saved purchase naming something the rules don't have, or not naming the list
    it needs, is a block (nothing is added), and the replay goes on (R100)."""
    replay = play(
        replayer,
        ELF_MAGE,
        buy("Read/Write School Runes"),
        buy("Juggling"),
        spell("Fire", "Fire Dart 3"),
        spell("Nope", "Fire Dart 2"),
        ReduceSurcharge(casting_list="Nope"),
        spell("Fire", "Fire Dart 2"),
    )
    for index in range(1, 6):
        assert checks(replay, index) == [(CharacterCheck.UNKNOWN_NAME, Severity.BLOCK)]

    assert checks(replay, 6) == []
    assert [o.purchase for o in replay.state.held()][-1] == CastingPurchase(
        casting_list="Fire", entry="Fire Dart 2"
    )


def test_sect_order(replayer: Replayer) -> None:
    """Religion page: Tiddles takes Animal, then Tree as his Secondary Sect."""
    replay = play(
        replayer,
        Created(race="Human", classes=["Priest"]),
        spell("Animal", "Claw Hand 3"),
        spell("Tree", "Shillelagh 0"),
    )
    assert (replay.state.path, replay.state.sects) == ("Nature", ["Animal", "Tree"])
    assert [r.cost for r in replay.results[1:]] == [2, 4]


# Prerequisites ---------------------------------------------------------------------


def test_missing_prerequisites_are_applied_and_flagged(replayer: Replayer) -> None:
    replay = play(
        replayer,
        Created(race="Human", classes=["Scout"], cp=100),
        buy("Dagger Specialisation"),
        buy("Dagger Proficiency"),
        buy("Toughness", 2),
        buy("Create Trap", 1, detail=DAZZLE),
        buy("Recognise Tracks Proficiency"),
        buy("Recognise Tracks Specialisation"),
        buy("Create Trap", 1, detail=TrapDetail(trap="Knockback Trap")),
    )
    prerequisite = [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert checks(replay, 1) == prerequisite
    assert replay.state.owns(SkillPurchase(skill="Dagger Specialisation"))  # kept
    assert checks(replay, 2) == []
    assert checks(replay, 3) == prerequisite  # Toughness 1 first
    assert checks(replay, 4) == prerequisite  # Recognise Tracks Specialisation first
    assert checks(replay, 7) == []
    assert [r.index for r in replay.blocked] == [1, 3, 4]


def test_advanced_and_legendary_mastery_follow_mastery(replayer: Replayer) -> None:
    """Found replaying the example sheets: "Advanced Mastery" isn't read as an
    "Advanced" chain's Mastery."""
    steps = ["Proficiency", "Specialisation", "Expertise", "Mastery"]
    steps += ["Advanced Mastery", "Legendary Mastery"]
    replay = play(
        replayer,
        Created(
            race="Human",
            classes=["Warrior"],
            cp=2000,
            joins=GuildJoining(guild="Guards"),
        ),
        *[buy(f"Dagger {s}") for s in steps],
    )
    prerequisites = [
        f for r in replay.results for f in r.findings if f.check == "prerequisite"
    ]
    assert prerequisites == []


def test_everyone_knows_recognise_creature(replayer: Replayer) -> None:
    """Recognise Creature Proficiency is free for every race and class: every
    character has it (user ruling), so Specialisation needs nothing more."""
    replay = play(
        replayer,
        Created(race="Half-Elf", classes=["Scout"]),
        buy("Recognise Creature Specialisation"),
    )
    assert replay.state.owns(SkillPurchase(skill="Recognise Creature Proficiency"))
    assert replay.blocked == []


def test_adepts_have_no_level_chain(replayer: Replayer) -> None:
    """Skills page: each Adept ability has its own level and can be learnt more than
    once (Matthias buys a level 3 adept directly)."""
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"], cp=500),
        buy("Weapon Adept", 3),
        buy("Weapon Adept", 3),
    )
    assert replay.blocked == []


def test_casting_rows_are_chains(replayer: Replayer, data: DataSet) -> None:
    line = data.casting_list("Fire").line_of("Fire Dart 4")
    first, second = line.entries[0].name, line.entries[1].name
    replay = play(
        replayer,
        ELF_MAGE.model_copy(update={"cp": 100}),
        spell("Fire", second),
        spell("Fire", first),
    )
    assert checks(replay, 1) == [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert first in replay.results[1].findings[0].message
    assert checks(replay, 2) == []


def test_chosen_weapon_needs_favoured_weapon(replayer: Replayer) -> None:
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"], cp=200),
        buy("Chosen Weapon", detail=SWORD),
        buy("Favoured Weapon", detail=AXE),
        buy("Chosen Weapon", detail=AXE),
    )
    assert checks(replay, 1) == [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert checks(replay, 3) == []


# CP, MP and Rank ---------------------------------------------------------------------


def test_multicast_costs_what_was_paid(replayer: Replayer, data: DataSet) -> None:
    """Skills (New) / user ruling: Multicast costs the CP actually paid for its parts,
    so a later Path change (+1 on every price) doesn't change it."""
    first, second = (e.name for e in data.casting_list("General").lines[0].entries[:2])
    parts: list[CastingPurchase | SkillPurchase] = [
        CastingPurchase(casting_list="General", entry=first),
        CastingPurchase(casting_list="General", entry=second),
    ]
    replay = play(
        replayer,
        ELF_MAGE.model_copy(update={"cp": 100}),
        spell("General", first),
        spell("General", second),
        ChangePath(path="Order"),
        Buy(purchase=CombinedPurchase(skill="Multicast", parts=parts)),
    )
    paid = sum(r.cost or 0 for r in replay.results[1:3])
    assert paid
    assert replay.results[4].cost == paid


def test_cp_accounting_and_approvals(replayer: Replayer) -> None:
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"]),
        Adjustment(cp=7, note="Destiny"),
        buy("Plate Proficiency"),  # 6 of 27
        buy("Plate Specialisation"),  # 12 of 27
        buy("Plate Expertise"),  # 24: overspent
        buy("Plate Mastery", approved=[CharacterCheck.NOT_ENOUGH_CP]),
    )
    assert replay.state.rank == 2  # the adjustment doesn't count for Rank
    assert replay.state.cp_available == 27 - (6 + 12 + 24 + 48)
    [overspent] = replay.results[4].findings
    assert (overspent.check, overspent.approved) == (
        CharacterCheck.NOT_ENOUGH_CP,
        False,
    )
    assert replay.results[5].findings[0].approved
    assert [r.index for r in replay.unapproved] == [4]


def test_mp_convert_at_the_rate_for_the_rank(replayer: Replayer) -> None:
    """Characters page: 1 MP per CP up to Rank 10, 2 MP per CP to Rank 20, ..."""
    assert [mp_rate(cp) for cp in (20, 100, 101, 200, 201)] == [1, 1, 2, 2, 3]
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"]),
        SpendMP(mp=80),  # 20 -> 100 CP
        SpendMP(mp=6),  # 1 MP for CP 101, then 2 MP each: 102, 103; 1 MP left
    )
    assert replay.state.cp_total == 103
    assert replay.state.mp_spent == 85
    assert checks(replay, 2) == [(CharacterCheck.MP_LEFT_OVER, Severity.NOTE)]


def test_rank_to_learn_uses_cp_spent_before_the_purchase(
    replayer: Replayer, data: DataSet
) -> None:
    level_5 = next(
        e.name
        for line in data.casting_list("Fire").lines
        for e in line.entries
        if e.level == 5
    )
    replay = play(
        replayer,
        ELF_MAGE.model_copy(update={"cp": 300}),
        spell("Fire", level_5, approved=[Check.REQUEST]),
    )
    rank = [f for f in replay.results[1].findings if f.check == Check.RANK_TO_LEARN]
    assert rank and rank[0].severity is Severity.BLOCK


def test_threshold_points_count_on_replay(replayer: Replayer) -> None:
    """Elf Life Threshold 27: the 28th point bought costs one more."""
    life = Buy(purchase=StatPurchase(stat=Stat.LIFE))
    replay = play(
        replayer, Created(race="Elf", classes=["Warrior"], cp=200), *[life] * 28
    )
    costs = [r.cost or 0 for r in replay.results[1:]]
    assert costs[26] + 1 == costs[27]
    assert replay.state.stat_points(Stat.LIFE) == 28


def test_free_skills_cost_nothing(replayer: Replayer) -> None:
    replay = play(
        replayer,
        Created(race="Amazon", classes=["Outrider"]),
        GrantFree(
            purchase=SkillPurchase(skill="Reinforced Leather Proficiency"),
            source=FreeSource.GUILD,
            note="Amazon free armour proficiency",
        ),
    )
    assert (replay.results[1].cost, replay.state.cp_spent) == (0, 0)


# Guilds ------------------------------------------------------------------------------


def test_guild_rank_counts_from_joining(replayer: Replayer) -> None:
    replay = play(replayer, Created(race="Human", classes=["Warrior"], cp=170))
    assert replay.state.guild_rank is None
    joined = play(
        replayer,
        Created(race="Human", classes=["Warrior"], cp=170),
        JoinGuild(guild="Guards"),
        EarnCP(cp=100),
    )
    assert joined.state.guild_rank == 10  # joined at Rank 17, now Rank 27
    founder = play(
        replayer,
        Created(race="Human", classes=["Warrior"], joins=GuildJoining(guild="Guards")),
    )
    assert founder.state.guild_rank == 2  # joined at creation: Guild Rank = Rank


def test_leaving_a_guild_ends_its_reductions(replayer: Replayer) -> None:
    replay = play(
        replayer,
        Created(
            race="Human",
            classes=["Warrior"],
            cp=100,
            joins=GuildJoining(guild="Guards"),
        ),
        buy("Plate Proficiency"),
        LeaveGuild(),
        buy("Plate Specialisation"),
        LeaveGuild(),
    )
    assert [replay.results[1].cost, replay.results[3].cost] == [3, 12]
    assert [g.guild for g in replay.state.former_guilds] == ["Guards"]
    assert checks(replay, 4) == [(CharacterCheck.GUILD, Severity.BLOCK)]


def test_joining_needs_leaving_first(replayer: Replayer) -> None:
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"], joins=GuildJoining(guild="Guards")),
        JoinGuild(guild="Gladiators"),
    )
    assert checks(replay, 1) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    assert replay.state.guild is not None
    assert replay.state.guild.guild == "Gladiators"


def test_choices_made_later(replayer: Replayer) -> None:
    replay = play(
        replayer,
        Created(
            race="Human", classes=["Scout"], joins=GuildJoining(guild="Pathfinders")
        ),
        buy("Dagger Proficiency"),
        MakeChoice(choice="pathfinder_weapon_chain", option="Dagger"),
        buy("Dagger Specialisation"),
        MakeChoice(choice="pathfinder_weapon_chain", option="Spear"),
    )
    assert [replay.results[1].cost, replay.results[3].cost] == [2, 2]  # 4 halved
    assert checks(replay, 4) == [(CharacterCheck.GUILD, Severity.BLOCK)]


def test_outkingdom_choices_go_to_the_class_section(replayer: Replayer) -> None:
    replay = play(
        replayer,
        Created(race="Amazon", classes=["Battlestrider"]),
        MakeChoice(choice="amazon_fabled_enemy", option="Undead"),
    )
    assert replay.results[1].findings == []
    assert replay.state.guild is not None
    assert replay.state.guild.guild == "Amazon Battlestrider"


# The saved form ----------------------------------------------------------------------


def test_timelines_round_trip_through_plain_data() -> None:
    character = Character(
        name="Test",
        events=[
            Created(race="Elf", classes=["Mage"]),
            spell("General", "Detect Magic"),
            Buy(purchase=StatPurchase(stat=Stat.MANA)),
            GrantFree(
                purchase=SkillPurchase(skill="Combination"), source=FreeSource.OTHER
            ),
        ],
    )
    data = character.model_dump(mode="json")
    assert data["events"][1]["purchase"]["kind"] == "casting"
    assert Character.model_validate(data) == character


def test_first_event_must_be_creation(replayer: Replayer) -> None:
    with pytest.raises(ValueError, match="first event"):
        play(replayer, EarnCP(cp=5))


def test_an_approval_names_a_known_check() -> None:
    """A saved approval names an engine or timeline check: a misspelt one doesn't load
    (it would approve nothing)."""
    purchase = {"kind": "skill", "skill": "Evaluate"}
    assert Buy.model_validate({"purchase": purchase, "approved": ["request"]})
    with pytest.raises(ValidationError):
        Buy.model_validate({"purchase": purchase, "approved": ["requets"]})


def test_a_character_starts_with_its_creation() -> None:
    """A saved character whose first event isn't its creation, or that is created
    twice, doesn't load."""
    created = Created(race="Human", classes=["Warrior"])
    with pytest.raises(ValidationError, match="first event"):
        Character(name="Test", events=[EarnCP(cp=5), created])

    with pytest.raises(ValidationError, match="once"):
        Character(name="Test", events=[created, created])
