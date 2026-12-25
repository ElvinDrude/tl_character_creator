"""The planner: a wish list priced for every race, class and guild, as if bought from
scratch (M5)."""

import pytest

from tl_character_creator.character import Replayer
from tl_character_creator.engine import (
    AdeptDetail,
    CastingPurchase,
    CostEngine,
    SkillPurchase,
)
from tl_character_creator.planner import (
    Combination,
    PlanResult,
    combinations,
    plan,
    plan_one,
)
from tl_character_creator.rules import DataSet, load_curation, load_dataset
from tl_character_creator.rules.weapons import WeaponType


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(data: DataSet, engine: CostEngine) -> Replayer:
    return Replayer(data, engine)


WISH = [
    SkillPurchase(skill="Dagger Proficiency"),
    SkillPurchase(skill="Dagger Specialisation"),
    CastingPurchase(casting_list="General", entry="Detect Magic"),
]


@pytest.fixture(scope="module")
def results(data: DataSet, engine: CostEngine) -> list[PlanResult]:
    return plan(WISH, data, engine)


def test_every_race_class_and_legal_guild(data: DataSet, engine: CostEngine) -> None:
    """Kingdom races: 4 classes and 6 multi-classes, in no guild or a legal guild
    (Druids by Sect, Temples by Path); Amazons and Barbarians: their 3 class sections.
    No proscribed guild."""
    found = combinations(data, engine)
    labels = {c.label() for c in found}
    assert "Human Warrior/Scout, Pathfinders" in labels
    assert "Elf Priest, Druids (Tree), Nature" in labels
    assert "Human Priest, Temple of Life, Life" in labels
    assert "Amazon Battlestrider, no guild" in labels
    assert not any("Temple of Chaos" in label for label in labels)
    assert not any(c.race == "Barbarian" and c.guild for c in found)
    humans = [c for c in found if c.race == "Human"]
    assert len({tuple(c.classes) for c in humans}) == 10


def test_results_are_sorted_buyable_and_cheapest_first(
    results: list[PlanResult],
) -> None:
    """Buyable combinations come first, cheapest first; Barbarians can't learn
    spells, so they're last."""
    buyable = [r for r in results if r.buyable]
    assert [r.total_cp for r in buyable] == sorted(r.total_cp for r in buyable)
    assert results.index(buyable[-1]) == len(buyable) - 1
    barbarian = next(r for r in results if r.combination.race == "Barbarian")
    assert not barbarian.buyable
    assert any("Detect Magic" in b for b in barbarian.blocked)


def test_unjoinable_guilds_are_left_out(results: list[PlanResult]) -> None:
    """Bladesingers "must be an Elf": no Human Bladesinger is shown."""
    bladesingers = {
        r.combination.race for r in results if r.combination.guild == "Bladesingers"
    }
    assert bladesingers == {"Elf"}


def test_just_enough_cp(data: DataSet, replayer: Replayer) -> None:
    """The character has the CP the list costs, so Rank and Guild Rank follow it."""
    wish = [
        SkillPurchase(skill="Plate Proficiency"),
        SkillPurchase(skill="Plate Specialisation"),
        SkillPurchase(skill="Plate Expertise"),
    ]
    guard = Combination(race="Human", classes=["Warrior"], guild="Guards")
    result = plan_one(wish, guard, replayer)
    assert result is not None
    assert result.cp == result.total_cp > 20
    assert result.rank == result.cp // 10
    assert result.warnings == []


def test_a_target_rank(replayer: Replayer) -> None:
    """With a target Rank, the character has that Rank's CP, whatever the list
    costs."""
    mage = Combination(race="Elf", classes=["Mage"])
    result = plan_one(WISH, mage, replayer, rank=10)
    assert result is not None
    assert (result.cp, result.rank) == (100, 10)
    assert result.total_cp < result.cp


# Missing prerequisites --------------------------------------------------------------


def test_missing_chain_steps_are_added(replayer: Replayer) -> None:
    """Dagger Expertise without the lower steps, Fire Dart 6 without Fire Dart 2 and
    4: each is added, priced and listed."""
    wish = [
        SkillPurchase(skill="Dagger Expertise"),
        CastingPurchase(casting_list="Fire", entry="Fire Dart 6"),
    ]
    mage = Combination(race="Human", classes=["Scout", "Mage"])
    result = plan_one(wish, mage, replayer)
    assert result is not None
    assert result.added == [
        "Dagger Proficiency (Dagger)",
        "Dagger Specialisation (Dagger)",
        "Fire Dart 2",
        "Fire Dart 4",
    ]
    assert result.blocked == []


def test_cross_skill_prerequisites_are_added_once(replayer: Replayer) -> None:
    """Lethal Strike needs Dagger Proficiency, as does Dagger Specialisation: added
    once. Undodgeable needs a use of Swift for the same weapon."""
    undodgeable = AdeptDetail(ability="Undodgeable", type=WeaponType.DAGGER)
    wish = [
        SkillPurchase(skill="Dagger Specialisation"),
        SkillPurchase(skill="Lethal Strike"),
        SkillPurchase(skill="Weapon Adept", level=2, detail=undodgeable),
    ]
    scout = Combination(race="Human", classes=["Scout"])
    result = plan_one(wish, scout, replayer)
    assert result is not None
    assert result.added == [
        "Dagger Proficiency (Dagger)",
        "Weapon Adept 1 (Swift, Dagger)",
    ]
    assert result.blocked == []


def test_a_need_no_purchase_meets_stays_blocked(replayer: Replayer) -> None:
    """Combination needs "Expertise in two armour skills": not one purchase, so the
    planner can't add it."""
    warrior = Combination(race="Human", classes=["Warrior"])
    result = plan_one([SkillPurchase(skill="Combination")], warrior, replayer)
    assert result is not None
    assert result.added == []
    assert any("Expertise in two armour skills" in b for b in result.blocked)
