"""Gladiator Points on armour (517): Daily Power Armour, a guild pick made again when
it changes, priced by the thresholds of the Gladiator's physical stats (R232); the
points left on Temporary Power Armour or Toughness in the armour what-if, and on weapon
boosts; no other Power armour for a Gladiator (R233)."""

from tests.helpers import skill
from tl_character_creator.character import (
    Character,
    CharacterState,
    Created,
    Event,
    GuildJoining,
    MakeChoice,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.abilities import CharacterSheet
from tl_character_creator.character.armour import ArmourBoost, armour_sheet
from tl_character_creator.character.gladiator_points import (
    daily_power_armour,
    gladiator_points_left,
)
from tl_character_creator.character.inventory import WeaponItem
from tl_character_creator.character.lines import ValueLine
from tl_character_creator.engine import ChoiceValue, CostEngine
from tl_character_creator.rules.effects import DailyPowerArmour
from tl_character_creator.rules.equipment import BodyLocation
from tl_character_creator.rules.stats import Stat

GLADIATOR = Created(
    race="Human", classes=["Warrior"], cp=300, joins=GuildJoining(guild="Gladiators")
)
"""A Gladiator at Guild Rank 30: 10 Gladiator Points, and no physical stats (every
Daily Power Armour point at 4)."""


def daily(*amounts: int) -> list[Event]:
    """Daily Power Armour picks, in order (the latest counts)."""
    return [
        MakeChoice(choice="gladiator_daily_power_armour", value=ChoiceValue(level=n))
        for n in amounts
    ]


def state_of(
    replayer: Replayer, events: list[Event], *items: WeaponItem
) -> CharacterState:
    """The state after a timeline, with this inventory."""
    character = Character(name="Test", events=events, inventory=list(items))
    return replayer.replay(character).state


def sheet(
    replayer: Replayer, engine: CostEngine, amount: int, *items: WeaponItem
) -> CharacterSheet:
    """The sheet of a Gladiator with this much Daily Power Armour picked."""
    state = state_of(replayer, [GLADIATOR, *daily(amount)], *items)
    return character_sheet(state, engine)


def chest_power(found: CharacterSheet) -> int:
    """The plain sheet's Power protection (the same on every location)."""
    [chest] = [
        loc for loc in found.armour.locations if loc.location is BodyLocation.CHEST
    ]
    return chest.power


def test_daily_power_armour_thresholds() -> None:
    """517: Nightshade (5, 2, 1) pays 1 GP a point up to 5, 2 up to 7, 3 for the 8th,
    then 4; Marius (3, 3, 3): 3 at 1, 3 at 2, 3 at 3."""
    daily = DailyPowerArmour(
        ability="Gladiator Points",
        stats=[Stat.WILLPOWER, Stat.TOUGHNESS, Stat.DEXTERITY],
        beyond=4,
    )
    assert [daily.cost(n, [2, 1, 5]) for n in (5, 7, 8, 9)] == [5, 9, 12, 16]
    assert daily.cost(9, [3, 3, 3]) == 18


def test_a_zero_third_threshold(replayer: Replayer, engine: CostEngine) -> None:
    """517: "Mattias has 4 Willpower, 4 Toughness and 0 Dexterity. He has a first Daily
    Power Armour threshold of 4 (at 1 GP per point), a second of 4 (at 2 GP per point),
    and a third of 0 (at 3 GP per point). All further Daily Power Armour above 8 is 4
    GP per point": 8 points cost 12, 9 cost 16."""
    mattias = Created(
        race="Human",
        classes=["Warrior"],
        cp=900,
        joins=GuildJoining(guild="Gladiators"),
    )
    stats = [skill(name, n) for name in ("Willpower", "Toughness") for n in range(1, 5)]
    found = [
        daily_power_armour(state_of(replayer, [mattias, *stats, *daily(n)]), engine)
        for n in (8, 9)
    ]
    assert [(d.power.amount, d.cost) for d in found] == [(8, 12), (9, 16)]


def test_daily_power_armour_on_the_sheet(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Daily Power Armour 2 costs 8 of the 10 points (no physical stats: 4 each): Power
    protection 2 on the plain sheet; 2 points are left."""
    found = sheet(replayer, engine, 2)
    assert (chest_power(found), found.armour.problems) == (2, [])
    state = state_of(replayer, [GLADIATOR, *daily(2)])
    assert daily_power_armour(state, engine).cost == 8
    assert gladiator_points_left(state, engine) == 2


def test_the_latest_pick_counts(replayer: Replayer, engine: CostEngine) -> None:
    """ "The amount may be changed at dawn or during trancing": a new pick replaces the
    old one."""
    replay = replayer.replay(Character(name="Test", events=[GLADIATOR, *daily(1, 2)]))
    assert all(not r.blocked for r in replay.results)
    assert daily_power_armour(replay.state, engine).power.amount == 2


def test_no_other_power_armour(replayer: Replayer, engine: CostEngine) -> None:
    """R233: a Gladiator's only Power armour is Gladiator Points': a cast Mystic
    Armour 3 adds none, and isn't the higher either."""
    state = state_of(replayer, [GLADIATOR, *daily(2)])
    mystic = ArmourBoost(power=ValueLine(source="Mystic Armour 3", amount=3))
    found = armour_sheet(state, engine, mystic)
    assert {location.power for location in found.locations} == {2}


def test_daily_power_armour_beyond_the_pool(
    replayer: Replayer, engine: CostEngine
) -> None:
    """3 points of Daily Power Armour would cost 12 of 10: a problem on the sheet."""
    found = sheet(replayer, engine, 3)
    assert found.armour.problems == [
        "Daily Power Armour 3 costs 12 Gladiator Points (has 10)"
    ]


def test_daily_power_armour_is_a_gladiators(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A character who isn't a Gladiator can't pick it (a block), and has no Daily
    Power Armour."""
    warrior = Created(race="Human", classes=["Warrior"], cp=300)
    replay = replayer.replay(Character(name="Test", events=[warrior, *daily(1)]))
    assert replay.results[1].blocked
    assert daily_power_armour(replay.state, engine).power.amount == 0


def test_the_points_left_in_the_what_if(replayer: Replayer, engine: CostEngine) -> None:
    """With Daily Power Armour 2 (8 points), the 2 left buy Temporary Power Armour 2,
    which stacks with the daily ("This stacks with power armour from daily power
    armour"): Power 4; or one Toughness level (2 points each)."""
    rows = {
        case.abilities[0]: case
        for case in sheet(replayer, engine, 2).armour_with_castings
    }
    temporary = rows["Gladiator Points (15 minutes): +2 Power armour"]
    assert temporary.armour.locations[0].power == 4
    toughness = rows["Gladiator Points (15 minutes): +1 Toughness"]
    assert toughness.armour.locations[0].normal == 1


def test_weapon_boosts_spend_the_points_left(
    replayer: Replayer, engine: CostEngine
) -> None:
    """The weapon what-if spends only the 2 points left after Daily Power Armour: e.g.
    +2 Normal damage with a fist, not the 10 the whole pool buys."""
    fist = WeaponItem(weapon="Fist")
    [weapon] = sheet(replayer, engine, 2, fist).weapons_with_castings
    labels = [label for case in weapon.cases for label in case.abilities]
    assert "Gladiator Points (15 minutes): +2 Normal damage" in labels
