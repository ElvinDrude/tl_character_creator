"""Shields on the sheet: the shield rules as data, and each shield's Breakage Value
(M5b slice 3a, R203, R205)."""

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
from tl_character_creator.character.inventory import ShieldItem
from tl_character_creator.character.shields import ShieldBreakage
from tl_character_creator.engine import CostEngine, SkillPurchase
from tl_character_creator.rules import DataSet, load_curation, load_dataset
from tl_character_creator.rules.equipment import Quality, ShieldSize
from tl_character_creator.rules.skill_names import MasteryStep


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(data: DataSet, engine: CostEngine) -> Replayer:
    return Replayer(data, engine)


WARRIOR = Created(race="Human", classes=["Warrior"], cp=1500)
STEPS = ["Proficiency", "Specialisation", "Expertise"]


def skills(*names: str) -> list[Buy]:
    """Buy skills, in order."""
    return [Buy(purchase=SkillPurchase(skill=name)) for name in names]


def shield_skill(size: str, steps: int) -> list[Buy]:
    """A shield chain's first steps ("Small Shield Proficiency" ...)."""
    return skills(*(f"{size} Shield {step}" for step in STEPS[:steps]))


def shield(
    replayer: Replayer, engine: CostEngine, events: Sequence[Event], item: ShieldItem
) -> ShieldBreakage:
    """The sheet's breakage for one shield."""
    character = Character(name="Test", events=[WARRIOR, *events], inventory=[item])
    [found] = character_sheet(replayer.replay(character).state, engine).shields
    return found


SMALL = ShieldItem(area=3)


def test_shield_numbers(data: DataSet) -> None:
    """The System page: "more than 12 points of Normal damage ... will break any
    shield"; the Skills page: Specialisation +3 ... Legendary Mastery +15."""
    steps = data.shield_skills.step_breakage
    assert (data.shield_breakage, steps[MasteryStep.LEGENDARY_MASTERY]) == (12, 15)


def test_a_shield_with_proficiency(replayer: Replayer, engine: CostEngine) -> None:
    """A small shield with Small Shield Proficiency breaks on more than 12."""
    found = shield(replayer, engine, shield_skill("Small", 1), SMALL)
    assert (found.size, found.breakage, found.problems) == (ShieldSize.SMALL, 12, [])


def test_a_superior_shield(replayer: Replayer, engine: CostEngine) -> None:
    """Order page, "Strengthen": "a superior shield, base 15"."""
    superior = ShieldItem(area=3, quality=Quality.SUPERIOR)
    assert shield(replayer, engine, shield_skill("Small", 1), superior).breakage == 15


def test_shield_expertise(replayer: Replayer, engine: CostEngine) -> None:
    """Expertise "Increases the amount of damage required to break the shield by 6"."""
    assert shield(replayer, engine, shield_skill("Small", 3), SMALL).breakage == 18


def test_no_proficiency_no_use(replayer: Replayer, engine: CostEngine) -> None:
    """ "A character without this skill cannot use the chosen shield type"."""
    found = shield(replayer, engine, [], SMALL)
    assert found.problems == [
        f"{SMALL.label()}: can't be used without Small Shield Proficiency"
    ]


def test_four_square_feet_is_large(replayer: Replayer, engine: CostEngine) -> None:
    """R205: under 4 square feet is Small, 4 or more Large, needing Large Shield
    skills."""
    found = shield(replayer, engine, shield_skill("Large", 1), ShieldItem(area=4))
    assert (found.size, found.problems) == (ShieldSize.LARGE, [])


def test_a_large_shield_needs_strength(replayer: Replayer, engine: CostEngine) -> None:
    """Skills page: "Large shields above 8 square feet require the character to also
    have Double Strength" (R203): 9 square feet with only Strength."""
    events = [*shield_skill("Large", 1), *skills("Strength")]
    big = ShieldItem(area=9)
    found = shield(replayer, engine, events, big)
    assert found.problems == [f"{big.label()}: needs 2 levels of Strength (has 1)"]


def test_enough_strength_for_a_large_shield(
    replayer: Replayer, engine: CostEngine
) -> None:
    """ "Large shields above 6 square feet require the character to also have
    Strength": 7 square feet with Strength is fine."""
    events = [*shield_skill("Large", 1), *skills("Strength")]
    assert shield(replayer, engine, events, ShieldItem(area=7)).problems == []
