"""The planner: a wish list priced for every race, class and guild, as if bought from
scratch (M5)."""

import pytest

from tl_character_creator.character import Replayer
from tl_character_creator.character.identity import normalise
from tl_character_creator.character.ordering import buying_order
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


# Guild choices ----------------------------------------------------------------------


DAGGERS = [
    SkillPurchase(skill="Dagger Proficiency"),
    SkillPurchase(skill="Dagger Specialisation"),
    SkillPurchase(skill="Dagger Expertise"),
]


def test_a_joining_choice_takes_the_cheapest_option(replayer: Replayer) -> None:
    """Pathfinders: "one weapon chain at half cost" is assumed to be the Dagger chain
    the list buys, and says so."""
    pathfinder = Combination(race="Human", classes=["Scout"], guild="Pathfinders")
    chosen = plan_one(DAGGERS, pathfinder, replayer)
    plain = plan_one(DAGGERS, Combination(race="Human", classes=["Scout"]), replayer)
    assert chosen is not None and plain is not None
    assert chosen.choices == {"pathfinder_weapon_chain": ["Dagger"]}
    assert chosen.total_cp < plain.total_cp


def test_a_pick_names_a_skill_on_the_list(replayer: Replayer) -> None:
    """Temple of Freedom: a half-cost skill per 10 Guild Ranks; at Guild Rank 20 one
    pick halves Bind Wounds (Medical). Plate Proficiency is in no pick's category."""
    wish = [
        SkillPurchase(skill="Bind Wounds"),
        SkillPurchase(skill="Plate Proficiency"),
    ]
    freedom = Combination(
        race="Human", classes=["Priest"], guild="Temple of Freedom", path="Freedom"
    )
    result = plan_one(wish, freedom, replayer, rank=20)
    assert result is not None
    assert result.choices == {"freedom_half_cost_skill": ["Medical skill: Bind Wounds"]}


def test_choices_that_change_nothing_are_left_unmade(replayer: Replayer) -> None:
    """A Pathfinder buying Bind Wounds: the weapon chain doesn't matter, so no choice
    is assumed."""
    pathfinder = Combination(race="Human", classes=["Scout"], guild="Pathfinders")
    result = plan_one([SkillPurchase(skill="Bind Wounds")], pathfinder, replayer)
    assert result is not None
    assert result.choices == {}


def test_a_pick_names_a_spell_chain_or_level(replayer: Replayer) -> None:
    """A Freedom Priest at Guild Rank 10-19 has one pick: for Fire Dart 2 and 4 it
    names the Fire Dart chain; for Fire Dart 2 and Combust 2 the Fire level 1 they
    share (the cheaper of the chain and the level)."""
    freedom = Combination(
        race="Human", classes=["Priest"], guild="Temple of Freedom", path="Freedom"
    )

    def picks(*entries: str) -> list[str]:
        """The half-cost picks assumed for these Fire spells."""
        wish = [CastingPurchase(casting_list="Fire", entry=e) for e in entries]
        result = plan_one(wish, freedom, replayer, rank=15)
        assert result is not None
        return result.choices["freedom_half_cost_skill"]

    assert picks("Fire Dart 2", "Fire Dart 4") == ["Magic skill: Fire: Fire Dart"]
    assert picks("Fire Dart 2", "Combust 2") == ["Magic skill: Fire level 1"]


# Speed: pruning and workers ---------------------------------------------------------


def test_pruned_guilds_match_planning_them_in_full(
    data: DataSet, engine: CostEngine, replayer: Replayer
) -> None:
    """A guild planned from the no-guild result (one replay when it can't change a
    price) gives what planning it on its own gives: Towers (primary-school spells),
    Druids (an exact Path), Gladiators (melee at half cost), Guards and no guild."""
    wish = [
        SkillPurchase(skill="Dagger Specialisation"),
        CastingPurchase(casting_list="Fire", entry="Fire Dart 4"),
        CastingPurchase(casting_list="Life", entry="Heal Life 9"),
    ]
    planned = {r.combination.label(): r for r in plan(wish, data, engine, workers=1)}
    asked = [normalise(p) for p in wish]
    ordered = [asked[i] for i in buying_order(asked, data)]
    for combination in combinations(data, engine):
        if combination.race != "Human" or combination.guild not in (
            None,
            "Towers",
            "Druids",
            "Gladiators",
            "Guards",
        ):
            continue

        alone = plan_one(ordered, combination, replayer, wish=asked)
        assert planned.get(combination.label()) == alone, combination.label()


def test_workers_give_the_same_results(data: DataSet, engine: CostEngine) -> None:
    """Planning races and classes in worker processes changes nothing."""
    assert plan(WISH, data, engine, workers=2) == plan(WISH, data, engine, workers=1)
