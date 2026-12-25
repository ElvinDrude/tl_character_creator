"""Barbarian companions (Fetch / Spirit Guide) and a Witch Doctor's one school."""

import pytest

from tl_character_creator.character import (
    Buy,
    ChangePath,
    ChangeSchool,
    Character,
    CharacterCheck,
    Created,
    EarnCP,
    Event,
    ImproveCompanion,
    Replay,
    Replayer,
    SpendCP,
    character_sheet,
)
from tl_character_creator.engine import CostEngine, Severity, SkillPurchase
from tl_character_creator.rules import (
    CompanionAbility,
    CompanionKind,
    DataSet,
    load_curation,
    load_dataset,
)


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(data: DataSet, engine: CostEngine) -> Replayer:
    return Replayer(data, engine)


def play(replayer: Replayer, *events: Event) -> Replay:
    """Replay a timeline."""
    return replayer.replay(Character(name="Test", events=list(events)))


def checks(replay: Replay, index: int) -> list[tuple[str, Severity]]:
    """One event's own findings as (check, severity) pairs (not the engine's)."""
    own = {c.value for c in CharacterCheck}
    return [
        (f.check, f.severity) for f in replay.results[index].findings if f.check in own
    ]


def barbarian(class_name: str, cp: int, path: str | None = None) -> Created:
    """A Barbarian of a class."""
    return Created(race="Barbarian", classes=[class_name], cp=cp, path=path)


def improve(ability: CompanionAbility, level: int) -> ImproveCompanion:
    """Improve the companion."""
    return ImproveCompanion(ability=ability, level=level)


def ritual(school: str, level: int, skill: str = "Magic Ritual") -> Buy:
    """Buy a level of Magic Ritual (or Enchant Item) for a school."""
    return Buy(purchase=SkillPurchase(skill=skill, level=level, casting_list=school))


ON_CHARACTER = SpendCP(cp=50, note="the character's first 50 CP")
COMPANION = (CharacterCheck.COMPANION, Severity.BLOCK)
SCHOOL = (CharacterCheck.SCHOOL, Severity.BLOCK)


# The tables -------------------------------------------------------------------------


def test_companion_tables(data: DataSet) -> None:
    """538: "Life Points | 15 | 2", "Spells | 1 level 0 / 1 level 1 | 2 x (l + 1)";
    the Spirit Guide "Life Points | 18 | 1", no spells."""
    fetch = data.companion("Witch Doctor")
    guide = data.companion("Shaman")
    assert fetch is not None and guide is not None
    assert (fetch.name, guide.name) == (CompanionKind.FETCH, CompanionKind.SPIRIT_GUIDE)
    assert data.companion("Berserker") is None
    base = {r.ability: r.base for r in fetch.rows}
    assert base[CompanionAbility.LIFE] == 15
    assert base[CompanionAbility.DEXTERITY] == 2
    assert fetch.spell_slots == [0, 1]
    assert guide.row(CompanionAbility.MANA) is None
    assert guide.row(CompanionAbility.SPELLS) is None


# Improving a companion --------------------------------------------------------------


def test_fazer_transfers_ten_cp(replayer: Replayer, engine: CostEngine) -> None:
    """538, Fazer: a Rank 9 Witch Doctor earns 20 CP and transfers 10 to his Fetch,
    "an additional level 0 spell (for 2 points) and Willpower 2 (for 8 points)". He
    is now a Rank 11 Character."""
    fazer = barbarian("Witch Doctor", 90)
    replay = play(
        replayer,
        fazer,
        ON_CHARACTER,
        ritual("Fire", 0),
        EarnCP(cp=20),
        improve(CompanionAbility.SPELLS, 0),
        improve(CompanionAbility.WILLPOWER, 2),
    )
    assert [replay.results[i].cost for i in (4, 5)] == [2, 8]
    assert checks(replay, 4) == [] and checks(replay, 5) == []
    assert replay.state.rank == 11
    companion = character_sheet(replay.state, engine).companion
    assert companion is not None
    assert companion.name == "Fetch"
    assert companion.abilities["Willpower"] == 2
    assert companion.abilities["Life Points"] == 15
    assert companion.spell_slots == [0, 0, 1]
    assert (companion.cp, companion.borrow) == (10, 2)  # one more every 5 Ranks


def test_morrigan_improves_her_spirit_guide(replayer: Replayer) -> None:
    """538, Morrigan: a Rank 14 Shaman earns 20 CP and spends 8 "giving her Spirit
    Guide Willpower 1"; she is now Rank 16."""
    morrigan = barbarian("Shaman", 140, path="Balance")
    replay = play(
        replayer,
        morrigan,
        ON_CHARACTER,
        EarnCP(cp=20),
        improve(CompanionAbility.WILLPOWER, 1),
    )
    assert replay.results[3].cost == 8
    assert replay.state.rank == 16


def test_the_next_level_costs_in_full(replayer: Replayer) -> None:
    """538: "Dexterity 3 costs 24 CPs, it does NOT cost 8 CPs" (the Fetch has Dexterity
    2); "Toughness 3 costs 27 CPs" (the Spirit Guide has Toughness 2). Levels are
    bought one at a time."""
    witch_doctor = barbarian("Witch Doctor", 200)
    fetch = play(
        replayer, witch_doctor, ON_CHARACTER, improve(CompanionAbility.DEXTERITY, 3)
    )
    assert fetch.results[2].cost == 24
    shaman = barbarian("Shaman", 200, path="Balance")
    guide = play(replayer, shaman, ON_CHARACTER, improve(CompanionAbility.TOUGHNESS, 3))
    assert guide.results[2].cost == 27
    skipped = play(
        replayer, witch_doctor, ON_CHARACTER, improve(CompanionAbility.DEXTERITY, 4)
    )
    assert checks(skipped, 2) == [COMPANION]
    owned = play(
        replayer, witch_doctor, ON_CHARACTER, improve(CompanionAbility.DEXTERITY, 2)
    )
    assert checks(owned, 2) == [COMPANION]  # the base already
    points = play(replayer, shaman, ON_CHARACTER, improve(CompanionAbility.LIFE, 5))
    assert points.results[2].cost == 5  # 1 CP a point


def test_called_at_rank_five_after_fifty_cp(
    replayer: Replayer, engine: CostEngine
) -> None:
    """538: "you cannot spend CPs on your Fetch until you have called your Fetch (i.e.
    are at least a Rank 5 Witchdoctor and so your first 50 CPs spent must be on your
    character"; only a Witch Doctor has a Fetch, only a Shaman a Spirit Guide."""
    willpower = improve(CompanionAbility.WILLPOWER, 2)
    early = play(replayer, barbarian("Witch Doctor", 40), willpower)
    assert checks(early, 1) == [COMPANION, COMPANION]  # Rank 4, nothing spent
    unspent = play(replayer, barbarian("Witch Doctor", 100), SpendCP(cp=40), willpower)
    assert checks(unspent, 2) == [COMPANION]  # 40 on the character
    berserker = play(replayer, barbarian("Berserker", 100), ON_CHARACTER, willpower)
    assert checks(berserker, 2) == [COMPANION]
    shaman = barbarian("Shaman", 100, path="Balance")
    mana = play(replayer, shaman, ON_CHARACTER, improve(CompanionAbility.MANA, 3))
    assert checks(mana, 2) == [COMPANION]  # Standing, not Mana
    young = play(replayer, barbarian("Witch Doctor", 40))
    assert character_sheet(young.state, engine).companion is None  # not called yet
    called = play(replayer, barbarian("Witch Doctor", 40), EarnCP(cp=10))
    assert character_sheet(called.state, engine).companion is not None


def test_spell_slots_up_to_the_ritual_level(replayer: Replayer) -> None:
    """538: "You cannot buy a spell slot greater than level 10 for your Fetch", nor
    "greater than your ritual level"."""
    witch_doctor = barbarian("Witch Doctor", 300)
    rituals = [ritual("Fire", 0), ritual("Fire", 1)]
    replay = play(
        replayer,
        witch_doctor,
        ON_CHARACTER,
        *rituals,
        improve(CompanionAbility.SPELLS, 1),
    )
    assert checks(replay, 4) == []
    assert replay.results[4].cost == 4  # 2 x (1 + 1)
    above = play(
        replayer,
        witch_doctor,
        ON_CHARACTER,
        *rituals,
        improve(CompanionAbility.SPELLS, 2),
    )
    assert checks(above, 4) == [COMPANION]
    none = play(
        replayer, witch_doctor, ON_CHARACTER, improve(CompanionAbility.SPELLS, 0)
    )
    assert checks(none, 2) == [COMPANION]  # no Magic Ritual
    eleven = play(
        replayer, witch_doctor, ON_CHARACTER, improve(CompanionAbility.SPELLS, 11)
    )
    assert checks(eleven, 2) == [COMPANION]


def test_path_change_leaves_companion_prices(replayer: Replayer) -> None:
    """R136: the companion table isn't a class column, so no +1 after a Path change."""
    shaman = barbarian("Shaman", 200, path="Balance")
    replay = play(
        replayer,
        shaman,
        ON_CHARACTER,
        ChangePath(path="Might"),
        improve(CompanionAbility.WILLPOWER, 1),
    )
    assert replay.results[3].cost == 8


# One school ------------------------------------------------------------------------


def test_witch_doctor_rituals_from_one_school(replayer: Replayer) -> None:
    """538: "Witch Doctors use Magic Rituals from ONE School only"; Enchant Item too
    (R137). Other classes aren't limited."""
    witch_doctor = barbarian("Witch Doctor", 300)
    replay = play(replayer, witch_doctor, ritual("Fire", 0), ritual("Water", 0))
    assert SCHOOL in checks(replay, 2)
    enchant = play(
        replayer,
        witch_doctor,
        ritual("Fire", 0),
        ritual("Fire", 0, skill="Enchant Item"),
        ritual("Earth", 0, skill="Enchant Item"),
    )
    assert checks(enchant, 2) == []
    assert SCHOOL in checks(enchant, 3)
    mage = Created(race="Human", classes=["Mage"], cp=300)
    other = play(replayer, mage, ritual("Fire", 0), ritual("Earth", 0))
    assert SCHOOL not in checks(other, 2)


def test_changing_school_loses_the_fetch_and_rituals(
    replayer: Replayer, engine: CostEngine
) -> None:
    """538 / R138: "loses their Fetch from their previous School (and any CPs spent on
    it) and gains a basic Fetch for the new School"; the old school's rituals are
    removed with no refund; the new school is the primary school."""
    witch_doctor = barbarian("Witch Doctor", 300)
    before = [
        witch_doctor,
        ON_CHARACTER,
        ritual("Fire", 0),
        ritual("Fire", 1),
        improve(CompanionAbility.WILLPOWER, 2),
    ]
    replay = play(
        replayer,
        *before,
        ChangeSchool(school="Water"),
        ritual("Water", 0),
        ritual("Fire", 2),
    )
    assert checks(replay, 5) == [(CharacterCheck.SCHOOL, Severity.NOTE)]
    fresh = play(replayer, witch_doctor, ritual("Water", 0))
    assert replay.results[6].cost == fresh.results[1].cost  # Water is primary
    assert checks(replay, 6) == []  # not closed as Fire's opposite
    assert SCHOOL in checks(replay, 7)  # Fire is no longer the school
    lost = [o for o in replay.state.owned if o.lost]
    assert [o.removed for o in lost] == ["school_change", "school_change"]
    changed = play(replayer, *before, ChangeSchool(school="Water"))
    assert changed.state.cp_spent == play(replayer, *before).state.cp_spent  # no refund
    companion = character_sheet(replay.state, engine).companion
    assert companion is not None
    assert companion.abilities["Willpower"] == 1  # a basic Fetch
    assert (companion.cp, companion.lost_cp) == (0, 8)


def test_school_changes_that_dont_fit(replayer: Replayer) -> None:
    """Only a Witch Doctor with a school changes it, to a different school."""
    witch_doctor = barbarian("Witch Doctor", 300)
    water = ChangeSchool(school="Water")
    cases = {
        "a Shaman": play(replayer, barbarian("Shaman", 300, path="Balance"), water),
        "no school yet": play(replayer, witch_doctor, water),
        "the same school": play(replayer, witch_doctor, ritual("Water", 0), water),
        "not a school": play(
            replayer, witch_doctor, ritual("Fire", 0), ChangeSchool(school="Order")
        ),
    }
    for name, replay in cases.items():
        assert checks(replay, len(replay.results) - 1) == [SCHOOL], name
