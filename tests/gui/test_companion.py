"""A Barbarian companion as Basics shows it (`gui.companion`)."""

from tests.helpers import play, ritual
from tl_character_creator.character import (
    Created,
    EarnCP,
    Event,
    ImproveCompanion,
    Replayer,
    SpendCP,
)
from tl_character_creator.gui.companion import (
    CompanionChange,
    CompanionView,
    LevelLadder,
    PointsLine,
    companion_view,
)
from tl_character_creator.gui.view import event_title
from tl_character_creator.rules import CompanionAbility

WITCH_DOCTOR = Created(race="Barbarian", classes=["Witch Doctor"], cp=300)
SHAMAN = Created(race="Barbarian", classes=["Shaman"], cp=300, path="Balance")
ON_CHARACTER = SpendCP(cp=50, note="the character's first 50 CP")
LIFE = CompanionAbility.LIFE
DEXTERITY = CompanionAbility.DEXTERITY


def shown(replayer: Replayer, *events: Event) -> CompanionView:
    """The companion after these events."""
    view = companion_view(play(replayer, *events), replayer.engine)
    assert view is not None
    return view


def points(view: CompanionView, ability: CompanionAbility) -> PointsLine:
    """The stat row of a points ability."""
    return next(line for line in view.points if line.ability is ability)


def ladder(view: CompanionView, ability: CompanionAbility) -> LevelLadder:
    """The ladder of a levels ability."""
    return next(line for line in view.ladders if line.ability is ability)


def improve(ability: CompanionAbility, level: int) -> ImproveCompanion:
    """Improve the companion."""
    return ImproveCompanion(ability=ability, level=level)


def test_only_a_witch_doctor_or_a_shaman_has_one(replayer: Replayer) -> None:
    """Another class (e.g. a Berserker, a Warrior) has no companion to show."""
    berserker = Created(race="Barbarian", classes=["Berserker"], cp=300)
    warrior = Created(race="Human", classes=["Warrior"])
    for created in (berserker, warrior):
        assert companion_view(play(replayer, created), replayer.engine) is None


def test_a_spirit_guide_waits_to_be_called(replayer: Replayer) -> None:
    """538: a new Shaman's Spirit Guide shows its base table (Life 18, Standing 3 a
    point each; Dexterity 1, Willpower 0, Toughness 2; no spells), and can't be
    improved until the first 50 CP are spent on the character."""
    waiting = shown(replayer, SHAMAN)
    assert waiting.name == "Spirit Guide"
    assert [(p.ability, p.value, p.price) for p in waiting.points] == [
        (CompanionAbility.LIFE, 18, 1),
        (CompanionAbility.STANDING, 3, 1),
    ]
    assert [(la.ability, la.note) for la in waiting.ladders] == [
        (CompanionAbility.DEXTERITY, "10 x level"),
        (CompanionAbility.WILLPOWER, "8 x level"),
        (CompanionAbility.TOUGHNESS, "9 x level"),
    ]
    assert waiting.spells is None
    assert [m.split(" (")[0] for m in waiting.waiting] == [
        "the first 50 CP spent must be on the character, not the Spirit Guide"
    ]
    assert waiting.summary.startswith("0 CP transferred")
    called = shown(replayer, SHAMAN, ON_CHARACTER)
    assert called.waiting == []
    assert "can borrow 6 of its abilities" in called.summary  # Rank 30


def test_points_join_the_last_event_if_it_bought_the_same(replayer: Replayer) -> None:
    """+3 Life Points right after 2 bought makes that event 5 (its note kept);
    after another event they're a new event."""
    noted = ImproveCompanion(ability=LIFE, level=2, note="after the Fire Darts")
    joined = points(shown(replayer, SHAMAN, ON_CHARACTER, noted), LIFE)
    assert joined.value == 20
    five = noted.model_copy(update={"level": 5})
    assert joined.more(3) == CompanionChange(replaced={2: five})
    apart = points(shown(replayer, SHAMAN, ON_CHARACTER, noted, EarnCP(cp=10)), LIFE)
    assert apart.more(3) == CompanionChange(added=[improve(LIFE, 3)])


def test_points_come_off_the_last_events(replayer: Replayer) -> None:
    """2 then 3 Life Points bought (with an event between): -1 makes the 3 a 2,
    -3 takes the 3 off, -5 takes both off, and -10 is more than was bought."""
    line = points(
        shown(
            replayer,
            SHAMAN,
            ON_CHARACTER,
            improve(LIFE, 2),
            EarnCP(cp=10),
            improve(LIFE, 3),
        ),
        LIFE,
    )
    assert line.less(1) == CompanionChange(replaced={4: improve(LIFE, 2)})
    assert line.less(3) == CompanionChange(removed=[4])
    assert line.less(4) == CompanionChange(removed=[4], replaced={2: improve(LIFE, 1)})
    assert line.less(5) == CompanionChange(removed=[4, 2])
    assert line.less(10) is None


def test_a_ladder_buys_up_to_a_level_and_takes_off_from_one(
    replayer: Replayer,
) -> None:
    """538: "Dexterity 3 costs 24 CPs" (the Fetch has Dexterity 2, its own: not
    taken off); clicking 4 buys 3 and 4; with 3 and 4 bought, clicking 3 takes
    both off. The ladder shows two levels beyond the one held, at least 5."""
    base = ladder(shown(replayer, WITCH_DOCTOR, ON_CHARACTER), DEXTERITY)
    assert [(r.level, r.cost, r.base) for r in base.rungs] == [
        (1, 8, True),
        (2, 16, True),
        (3, 24, False),
        (4, 32, False),
        (5, 40, False),
    ]
    assert (base.rungs[1].buy, base.rungs[1].remove) == ([], [])
    assert base.rungs[3].buy == [improve(DEXTERITY, 3), improve(DEXTERITY, 4)]
    bought = ladder(
        shown(
            replayer,
            WITCH_DOCTOR,
            ON_CHARACTER,
            improve(DEXTERITY, 3),
            improve(DEXTERITY, 4),
        ),
        DEXTERITY,
    )
    assert [r.level for r in bought.rungs][-1] == 6
    assert [(r.index, r.remove) for r in bought.rungs[2:4]] == [(2, [2, 3]), (3, [3])]


def test_a_fetchs_spell_slots_go_up_to_the_ritual_level(replayer: Replayer) -> None:
    """538: the Fetch starts with a level 0 and a level 1 slot; a new one costs "2 x
    (l + 1)", at a level up to the Witch Doctor's Magic Ritual (none without
    one), and each bought slot can be taken off."""
    spells = CompanionAbility.SPELLS
    no_ritual = shown(replayer, WITCH_DOCTOR, ON_CHARACTER).spells
    assert no_ritual is not None
    assert (no_ritual.new, no_ritual.note is not None) == ([], True)
    rituals = [ritual("Fire", level) for level in range(3)]
    store = shown(
        replayer, WITCH_DOCTOR, ON_CHARACTER, *rituals, improve(spells, 0)
    ).spells
    assert store is not None
    assert [(s.label, s.change) for s in store.new] == [
        ("Level 0 (2 CP)", CompanionChange(added=[improve(spells, 0)])),
        ("Level 1 (4 CP)", CompanionChange(added=[improve(spells, 1)])),
        ("Level 2 (6 CP)", CompanionChange(added=[improve(spells, 2)])),
    ]
    assert (store.base, store.slots) == ([0, 1], [0, 1, 0])
    assert [(s.label, s.change) for s in store.taken_off] == [
        ("Take off a level 0 slot", CompanionChange(removed=[5]))
    ]


def test_history_names_what_an_improvement_bought() -> None:
    """A companion improvement's History title says what it bought."""
    assert [
        event_title(improve(LIFE, 3)),
        event_title(improve(CompanionAbility.WILLPOWER, 2)),
        event_title(improve(CompanionAbility.SPELLS, 0)),
    ] == [
        "Improved the companion: 3 Life Points",
        "Improved the companion: Willpower 2",
        "Improved the companion: a level 0 spell slot",
    ]
