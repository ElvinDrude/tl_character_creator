"""Weapons with the character's own castings on, at full strength and down-cast (M5b
slice 1b, R162, R163, R169-R174)."""

from collections.abc import Sequence

import pytest

from tl_character_creator.character import (
    Buy,
    Character,
    Created,
    Event,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.inventory import WeaponItem
from tl_character_creator.character.whatif import BestFor, WeaponCase, WeaponWhatIf
from tl_character_creator.engine import CastingPurchase, CostEngine, SkillPurchase
from tl_character_creator.rules import DataSet, load_curation, load_dataset
from tl_character_creator.rules.equipment import Quality


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(data: DataSet, engine: CostEngine) -> Replayer:
    return Replayer(data, engine)


def skill(name: str) -> Buy:
    """Buy a skill."""
    return Buy(purchase=SkillPurchase(skill=name))


def castings(casting_list: str, *entries: str) -> list[Buy]:
    """Buy castings from a list, in order."""
    return [
        Buy(purchase=CastingPurchase(casting_list=casting_list, entry=entry))
        for entry in entries
    ]


def what_if(
    replayer: Replayer,
    engine: CostEngine,
    events: Sequence[Event],
    *items: WeaponItem,
) -> list[WeaponWhatIf]:
    """The sheet's weapons with castings, for a timeline and inventory."""
    character = Character(name="Test", events=list(events), inventory=list(items))
    return character_sheet(
        replayer.replay(character).state, engine
    ).weapons_with_castings


def damages(weapon: WeaponWhatIf) -> dict[str | None, int]:
    """A weapon's damage by duration."""
    return {case.duration: case.damage.damage for case in weapon.cases}


def calls(case: WeaponCase) -> list[str]:
    """A row's Power damage calls, as called."""
    return [call.label() for call in case.power]


MAGE = Created(race="Human", classes=["Mage"], cp=2000)
STRENGTH = [skill("Strength"), skill("Double Strength"), skill("Triple Strength")]


def test_traci(replayer: Replayer, engine: CostEngine) -> None:
    """787: Traci, with Double Strength and no skill, holds "a superior 1H sword, which
    currently has a Strengthen 2 running on it ... she is only doing 4 Normal
    damage" (9, halved)."""
    priest = Created(race="Human", classes=["Priest"], cp=800, path="Order")
    events = [
        priest,
        skill("Strength"),
        skill("Double Strength"),
        *castings("Order", "Strengthen 0", "Strengthen 1", "Strengthen 2"),
    ]
    sword = WeaponItem(weapon="1H Sword", quality=Quality.SUPERIOR)
    [weapon] = what_if(replayer, engine, events, sword)
    first = weapon.cases[0]
    assert (first.duration, first.damage.damage, first.castings) == (
        "15 minutes",
        4,
        ["Strengthen 2"],
    )


def test_blade_sharp_raises_the_strength_limit(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Blade Sharp adds at most the dagger's base (2) and "increases the amount of
    Strength that can be added" by what it adds (R162): 2 + 2 + 3 with Triple Strength.
    Down-cast, it drops a step down its chain: Blade Sharp 2 for an hour, 1 for four."""
    events = [
        MAGE,
        skill("Dagger Proficiency"),
        *STRENGTH,
        *castings(
            "Earth", "Mend (T)", "Blade Sharp 1", "Blade Sharp 2", "Blade Sharp 3"
        ),
    ]
    [dagger] = what_if(replayer, engine, events, WeaponItem(weapon="1H Dagger"))
    assert damages(dagger) == {"15 minutes": 7, "1 hour": 7, "4 hours": 6}
    assert dagger.cases[1].castings == ["Blade Sharp 3 as Blade Sharp 2"]


def test_spells_from_two_schools_dont_stack(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Castings page: "All spells must be from the same School": Blade Sharp (Earth)
    and Ice Blade (Water) can't both be on the dagger, so both options are shown side by
    side: the most Normal damage and the most Power damage."""
    events = [
        MAGE,
        skill("Dagger Proficiency"),
        *castings("Earth", "Mend (T)", "Blade Sharp 1", "Blade Sharp 2"),
        *castings("Water", "Ice Blade 1", "Ice Blade 2"),
    ]
    [dagger] = what_if(replayer, engine, events, WeaponItem(weapon="1H Dagger"))
    normal, power = dagger.cases[:2]
    assert (normal.duration, power.duration) == ("15 minutes", "15 minutes")
    assert (normal.best_for, normal.castings, calls(normal)) == (
        BestFor.NORMAL,
        ["Blade Sharp 2"],
        [],
    )
    assert (power.best_for, power.castings, calls(power)) == (
        BestFor.POWER,
        ["Ice Blade 2"],
        ["Ice 2"],
    )


def test_power_damage_is_called_separately(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Ice Blade alone: "Ice <n>" on top of the weapon's Normal damage."""
    events = [
        MAGE,
        skill("Dagger Proficiency"),
        *castings("Water", "Ice Blade 1", "Ice Blade 2"),
    ]
    [dagger] = what_if(replayer, engine, events, WeaponItem(weapon="1H Dagger"))
    first = dagger.cases[0]
    assert (first.damage.damage, calls(first)) == (2, ["Ice 2"])


def test_claws_and_a_cast_strength(replayer: Replayer, engine: CostEngine) -> None:
    """Claw Hand's level is the claws' base (R169); a cast Strength isn't limited by it
    (claws) and counts if it's higher than the skill (R171)."""
    druid = Created(race="Elf", classes=["Priest"], cp=2000, path="Nature")
    events = [
        druid,
        *castings(
            "Animal", "Claw Hand 3", "Claw Hand 6", "Strength", "Double Strength"
        ),
    ]
    [claws] = what_if(replayer, engine, events)
    assert claws.item == "Claws (Sharp)"
    assert damages(claws) == {"15 minutes": 8, "1 hour": 4}


def test_shillelagh_only_on_non_metal_weapons(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Shillelagh "can be cast on any non-metal (e.g. wood, bone, stone etc.) weapon":
    a Staff takes it (its Normal option, the higher damage), a Sword doesn't."""
    druid = Created(race="Elf", classes=["Priest"], cp=2000, path="Nature")
    events = [
        druid,
        *castings("Tree", "Trip", "Shillelagh 0", "Shillelagh 1", "Shillelagh 2"),
    ]
    found = what_if(
        replayer,
        engine,
        events,
        WeaponItem(weapon="2H Staff"),
        WeaponItem(weapon="1H Sword"),
    )
    assert [w.item for w in found] == ["2H Staff (Blunt)"]
    assert found[0].cases[0].castings == ["Shillelagh 2"]
