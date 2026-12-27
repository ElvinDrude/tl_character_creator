"""The school, Path and Sect order a character's purchases set; school balance and
Principle alternation; changes of Path; Circle / Druid surcharge reductions."""

from tests.helpers import all_checks, casting, play, skill
from tl_character_creator.character import (
    Buy,
    ChangePath,
    CharacterCheck,
    Created,
    EarnCP,
    GuildJoining,
    LeaveGuild,
    ReduceSurcharge,
    Replayer,
)
from tl_character_creator.engine import (
    CastingPurchase,
    Severity,
    SkillPurchase,
)
from tl_character_creator.engine.details import BackgroundDetail
from tl_character_creator.rules import DataSet

ELF_MAGE = Created(race="Elf", classes=["Mage"])


def first_entry(data: DataSet, casting_list: str, level: int) -> str:
    """The first entry of a list at a level."""
    return next(
        e.name
        for line in data.casting_list(casting_list).lines
        for e in line.entries
        if e.level == level
    )


def druid_at(cp: int) -> Created:
    """A Human Priest Druid (Path of Nature), joined at creation."""
    return Created(
        race="Human",
        classes=["Priest"],
        cp=cp,
        path="Nature",
        joins=GuildJoining(guild="Druids"),
    )


def test_winterlight_school_order(replayer: Replayer, data: DataSet) -> None:
    """Magic page: Winterlight learns Detect Magic (General primary), then Magic
    Ritual (Fire) 0 (Fire secondary, Earth & Air tertiary, Water closed)."""
    water = data.casting_list("Water").lines[0].entries[0].name
    replay = play(
        replayer,
        ELF_MAGE,
        EarnCP(cp=20),
        casting("General", "Detect Magic"),
        skill("Magic Ritual", 0, casting_list="Fire"),
        casting("Earth", "Endurance 3"),
        casting("Air", "Air Blast 2"),
        casting("Water", water),
    )
    assert [r.cost for r in replay.results[2:6]] == [2, 9, 6, 6]
    assert replay.state.schools == [["General"], ["Fire"], ["Air", "Earth"], ["Water"]]
    assert all_checks(replay, 6) == [(CharacterCheck.OPPOSING_SCHOOL, Severity.BLOCK)]
    assert "Water" in replay.state.closed_schools


def test_path_from_the_first_miracle_and_principles(replayer: Replayer) -> None:
    """Religion page: the first miracle sets the Path (e.g. Heal Wounds 4: Order); a
    Principle's miracles cost a level higher, and other Paths' are blocked."""
    priest = Created(race="Human", classes=["Priest"])
    order = play(replayer, priest, casting("Order", "Heal Wounds 4"))
    assert order.state.path == "Order"
    justice = play(
        replayer,
        priest.model_copy(update={"path": "Justice"}),
        casting("Order", "Heal Wounds 4"),
        casting("Chaos", "Destroy (T)"),
    )
    assert justice.results[1].cost == 4  # a Principle of Justice: a level higher
    assert all_checks(justice, 2) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]


def test_path_runes_set_the_path(replayer: Replayer) -> None:
    """Religion page: the first Read/Write <Path> Runes determine the Path, like a
    first miracle; Runes name the Path, so they can set Justice."""
    priest = Created(race="Human", classes=["Priest"])
    runes = skill("Read/Write Path Runes", casting_list="Justice")
    replay = play(replayer, priest, runes, casting("Chaos", "Destroy (T)"))
    assert replay.state.path == "Justice"
    assert all_checks(replay, 2) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]
    tree = play(replayer, priest, skill("Read/Write Path Runes", casting_list="Tree"))
    assert (tree.state.path, tree.state.sects) == ("Nature", ["Tree"])


def test_path_runes_own_path_first_then_adjacent(replayer: Replayer) -> None:
    """Skills (New): a character's first Path Runes are their own Path's; then those of
    the Paths closest to it, not diagonal (Flint, Order: Justice, Balance, Might)."""
    order = Created(race="Human", classes=["Priest"], path="Order")
    replay = play(
        replayer,
        order,
        skill("Read/Write Path Runes", casting_list="Justice"),
        skill("Read/Write Path Runes", casting_list="Order"),
        skill("Read/Write Path Runes", casting_list="Balance"),
        skill("Read/Write Path Runes", casting_list="Freedom"),
    )
    assert all_checks(replay, 1) == [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert all_checks(replay, 2) == []
    assert all_checks(replay, 3) == []
    assert all_checks(replay, 4) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]
    justice = order.model_copy(update={"path": "Justice"})
    just = play(  # Just, Justice: Life and Order after Justice
        replayer,
        justice,
        skill("Read/Write Path Runes", casting_list="Justice"),
        skill("Read/Write Path Runes", casting_list="Life"),
    )
    assert just.blocked == []


def test_ceremonies_for_the_own_path_only(replayer: Replayer) -> None:
    """Skills (New): Religious Ceremony and Consecrate Item only for the character's
    own Path or Sect; p is the Path's number of Principles (Religion page)."""
    justice = Created(race="Human", classes=["Priest"], path="Justice", cp=100)
    replay = play(
        replayer,
        justice,
        skill("Religious Ceremony", casting_list="Justice"),
        skill("Religious Ceremony", casting_list="Life"),
        skill("Consecrate Item", casting_list="Order"),
        skill("Consecrate Item", casting_list="Justice"),
    )
    assert replay.results[1].cost == 16  # p x (8 + 0), p = 2 worked out
    assert all_checks(replay, 1) == []
    assert all_checks(replay, 2) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]
    assert all_checks(replay, 3) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]
    assert (all_checks(replay, 4), replay.results[4].cost) == ([], 16)  # p = 2 too
    nature = Created(race="Human", classes=["Priest"], path="Nature", cp=100)
    sects = play(
        replayer,
        nature,
        skill("Religious Ceremony", casting_list="Tree"),
        skill("Consecrate Item", casting_list="Animal"),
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
        skill("Consecrate Item", casting_list="Order"),
        skill("Consecrate Item", casting_list="Justice"),
        skill("Consecrate Item", casting_list="Freedom"),
    )
    assert replay.results[1].cost == 5  # 1 x (8 + 0) = 8, x 2/3
    assert replay.results[2].cost == 12  # 2 x (8 + 0 + 1) = 18, x 2/3
    assert all_checks(replay, 2) == []
    assert all_checks(replay, 3) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]
    priest = artificer.model_copy(update={"joins": None})
    alone = play(replayer, priest, skill("Consecrate Item", casting_list="Justice"))
    assert all_checks(alone, 1) == [(CharacterCheck.NOT_YOUR_PATH, Severity.BLOCK)]


def test_school_runes_set_the_school_order(replayer: Replayer) -> None:
    """Magic page: the first Read/Write School Runes set the school order like a first
    spell (e.g. Fire primary, Air and Earth next)."""
    replay = play(
        replayer, ELF_MAGE, skill("Read/Write School Runes", casting_list="Fire")
    )
    assert replay.state.schools == [["Fire"], ["Air", "Earth"]]


def test_sect_order(replayer: Replayer) -> None:
    """Religion page: Tiddles takes Animal, then Tree as his Secondary Sect."""
    replay = play(
        replayer,
        Created(race="Human", classes=["Priest"]),
        casting("Animal", "Claw Hand 3"),
        casting("Tree", "Shillelagh 0"),
    )
    assert (replay.state.path, replay.state.sects) == ("Nature", ["Animal", "Tree"])
    assert [r.cost for r in replay.results[1:]] == [2, 4]


def test_tower_school_balance(replayer: Replayer, data: DataSet) -> None:
    """Towers: the primary school's spell levels must be at least 3 x the others'."""
    tower = Created(
        race="Elf", classes=["Mage"], cp=200, joins=GuildJoining(guild="Towers")
    )
    replay = play(
        replayer,
        tower,
        casting("Fire", first_entry(data, "Fire", 0)),
        casting("Earth", first_entry(data, "Earth", 0)),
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
        casting("Order", "Heal Wounds 4"),
        casting("Order", "Mend (T)"),
        casting("Life", "Heal Life 4"),
        casting("Order", "Mend (T)"),
    )
    assert all_checks(replay, 1) == []
    assert all_checks(replay, 2) == [
        (CharacterCheck.PRINCIPLE_ALTERNATION, Severity.WARNING)
    ]
    assert "Life" in replay.results[2].findings[0].message
    assert all_checks(replay, 3) == []


def test_an_unknown_path_at_creation_is_blocked(replayer: Replayer) -> None:
    """A Path given at creation is checked as a change of Path is: an unknown one
    is a block, and not set."""
    replay = play(replayer, Created(race="Human", classes=["Priest"], path="Nopeness"))
    assert replay.state.path is None
    assert (CharacterCheck.PATH, Severity.BLOCK) in all_checks(replay, 0)


def test_no_path_to_change(replayer: Replayer) -> None:
    """With no Path yet, there's none to change (and no +1 on later prices): the
    first miracle, ceremony, consecration or Runes bought sets it (Religion page)."""
    priest = Created(race="Human", classes=["Priest"])
    replay = play(replayer, priest, ChangePath(path="Freedom"))
    assert replay.state.path is None
    assert all_checks(replay, 1) == [(CharacterCheck.PATH, Severity.BLOCK)]


def test_a_change_to_the_same_path_is_blocked(replayer: Replayer) -> None:
    """Changing to the Path already followed isn't a change: blocked, and later
    prices don't go up."""
    life = Created(race="Human", classes=["Priest"], cp=200, path="Life")
    dagger = Buy(purchase=SkillPurchase(skill="Dagger Proficiency"))
    plain = play(replayer, life, dagger)
    replay = play(replayer, life, ChangePath(path="Life"), dagger)
    assert all_checks(replay, 1) == [(CharacterCheck.PATH, Severity.BLOCK)]
    assert replay.state.path_changes == 0
    assert replay.results[2].cost == plain.results[1].cost


def test_path_change(replayer: Replayer) -> None:
    """Religion page: a Priest of Justice who changes to Freedom loses his Order
    miracles, pays 1 CP more for everything, and must balance Life and Chaos."""
    justice = Created(race="Human", classes=["Priest"], cp=200, path="Justice")

    def background(name: str) -> Buy:  # a flat 5 CP for every class
        """Buy a background skill, by name."""
        detail = BackgroundDetail(name=name)
        return Buy(purchase=SkillPurchase(skill="Background Skills", detail=detail))

    replay = play(
        replayer,
        justice,
        casting("Order", "Heal Wounds 4"),
        casting("Life", "Heal Life 4"),
        background("Climbing"),
        ChangePath(path="Freedom"),
        background("Swimming"),
        casting("Chaos", "Destroy (T)"),
        background("Riding"),
    )
    state = replay.state
    assert not state.owns(CastingPurchase(casting_list="Order", entry="Heal Wounds 4"))
    assert state.owns(CastingPurchase(casting_list="Life", entry="Heal Life 4"))
    miracles = [o for o in state.owned if isinstance(o.purchase, CastingPurchase)]
    assert [o.lost for o in miracles[:2]] == [True, False]
    before, after = replay.results[3].cost or 0, replay.results[5].cost or 0
    assert after == before + 1
    assert all_checks(replay, 5) == [(CharacterCheck.PATH_BALANCE, Severity.WARNING)]
    assert all_checks(replay, 6) == []  # a Chaos miracle balances Life
    assert all_checks(replay, 7) == []


def test_path_change_breaks_a_temple_membership(replayer: Replayer) -> None:
    """A Temple member changing to another Path breaks the membership (R210): a block; a
    change to an unknown Path is blocked too."""
    priest = Created(
        race="Human",
        classes=["Priest"],
        path="Justice",
        joins=GuildJoining(guild="Temple of Justice"),
    )
    replay = play(replayer, priest, ChangePath(path="Freedom"), ChangePath(path="Fish"))
    assert all_checks(replay, 1) == [(CharacterCheck.MEMBERSHIP, Severity.BLOCK)]
    assert all_checks(replay, 2) == [(CharacterCheck.PATH, Severity.BLOCK)]


def test_druid_surcharge_reduction(replayer: Replayer) -> None:
    """Every 15 Guild Ranks a Druid may reduce a Sect's surcharge by 1, for Sects
    already learnt; it applies to later purchases while in the guild."""
    replay = play(
        replayer,
        druid_at(100),
        casting("Animal", "Claw Hand 3"),
        casting("Tree", "Trip"),  # Tree secondary: +1
        EarnCP(cp=50),  # Guild Rank 15
        ReduceSurcharge(casting_list="Tree"),
        casting("Tree", "Tree Heal (S) 5"),
        ReduceSurcharge(casting_list="Tree"),
        LeaveGuild(),
        casting("Tree", "Discern Nature"),
    )
    assert all_checks(replay, 4) == []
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
        casting("Animal", "Claw Hand 3"),
        casting("Tree", "Trip"),
        EarnCP(cp=200),  # Guild Rank 30: the first was due at 15
        ReduceSurcharge(casting_list="Tree"),
        ReduceSurcharge(casting_list="Tree"),
    )
    assert all_checks(late, 4) == []
    second = late.results[5].findings[0].message
    assert "next reduction comes at Guild Rank 45" in second
    new_sect = play(
        replayer,
        druid_at(150),
        casting("Animal", "Claw Hand 3"),
        casting("Weather", "Thunder Clap 1"),  # learnt at Guild Rank 15
        ReduceSurcharge(casting_list="Weather"),
    )
    assert "nothing was learnt from Weather before Guild Rank 15" in (
        new_sect.results[3].findings[0].message
    )
    wrong = play(replayer, druid_at(150), ReduceSurcharge(casting_list="Fire"))
    assert all_checks(wrong, 1) == [
        (CharacterCheck.SURCHARGE_REDUCTION, Severity.BLOCK)
    ]


def test_sy_takes_no_reduction_at_guild_rank_30(replayer: Replayer) -> None:
    """Druids, Sy: Tree reduced at Guild Rank 15; at 30 no other Sect learnt, so no
    reduction; at 45 Weather (Rust learnt since), +2 to +1."""
    replay = play(
        replayer,
        druid_at(100),
        casting("Animal", "Claw Hand 3"),
        casting("Tree", "Tree Heal (S) 5"),  # Tree: +1
        EarnCP(cp=50),  # Guild Rank 15
        ReduceSurcharge(casting_list="Tree"),  # Tree: +0
        EarnCP(cp=150),  # Guild Rank 30: nothing to reduce
        casting("Weather", "Rust (T)"),  # Weather: +2
        EarnCP(cp=150),  # Guild Rank 45
        ReduceSurcharge(casting_list="Weather"),  # Weather: +1
        casting("Weather", "Rust (R)"),
    )
    assert all_checks(replay, 4) == []
    assert all_checks(replay, 8) == []
    assert replay.results[9].cost == 6  # Rust (R), level 1, as level 2: 2 x (2 + 1)


def test_a_change_to_the_path_of_nature(replayer: Replayer) -> None:
    """A Priest of Life who changes to the Path of Nature loses their Life miracles (the
    Nature Sects' miracles are their own) and follows Nature."""
    life = Created(race="Human", classes=["Priest"], cp=200, path="Life")
    replay = play(
        replayer,
        life,
        casting("Life", "Heal Life 4"),
        ChangePath(path="Nature"),
        casting("Tree", "Trip"),
    )
    assert replay.state.path == "Nature"
    assert not replay.state.owns(
        CastingPurchase(casting_list="Life", entry="Heal Life 4")
    )
    assert replay.state.owns(CastingPurchase(casting_list="Tree", entry="Trip"))
