"""Armour on the sheet: the armour table and the Skills page's armour numbers as data,
and the protection at each body location, as the rules' worked examples work it out
(M5b slice 2a-i, R119-R120, R165, R188, R189)."""

from collections.abc import Sequence

import pytest
from pydantic import ValidationError

from tl_character_creator.character import (
    Buy,
    Character,
    Created,
    Event,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.armour import ArmourSheet, LocationArmour
from tl_character_creator.character.inventory import ArmourItem, Item
from tl_character_creator.engine import CostEngine, SkillPurchase
from tl_character_creator.engine.details import ArmourDetail, ArmourPairDetail
from tl_character_creator.rules import DataSet, load_curation, load_dataset
from tl_character_creator.rules.equipment import BodyLocation, Quality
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
STEPS = ["Proficiency", "Specialisation", "Expertise", "Mastery"]
CHEST = BodyLocation.CHEST
SHIRT = [BodyLocation.CHEST, BodyLocation.LEFT_ARM, BodyLocation.RIGHT_ARM]


def armour_skill(chain: str, steps: int, layer: int = 1) -> list[Buy]:
    """An armour chain's first steps, for one layer (copy) of the skill."""
    detail = ArmourDetail(layer=layer)
    return [
        Buy(purchase=SkillPurchase(skill=f"{chain} {step}", detail=detail))
        for step in STEPS[:steps]
    ]


def skill(name: str, **extra: object) -> Buy:
    """Buy a skill (extra: the purchase's other fields)."""
    return Buy(purchase=SkillPurchase(skill=name, **extra))  # pyright: ignore[reportArgumentType]


def piece(armour: str, *where: BodyLocation, **extra: object) -> ArmourItem:
    """A piece of armour covering these locations (the Chest if none given)."""
    locations = list(where) or [CHEST]
    return ArmourItem(armour=armour, locations=locations, **extra)  # pyright: ignore[reportArgumentType]


def armour(
    replayer: Replayer,
    engine: CostEngine,
    events: Sequence[Event],
    *items: ArmourItem,
    created: Created = WARRIOR,
) -> ArmourSheet:
    """The sheet's armour for a timeline and inventory."""
    character = Character(name="Test", events=[created, *events], inventory=list(items))
    return character_sheet(replayer.replay(character).state, engine).armour


def at(sheet: ArmourSheet, location: BodyLocation) -> LocationArmour:
    """The protection at one location."""
    return next(found for found in sheet.locations if found.location is location)


# The rules as data -------------------------------------------------------------------


def test_scale_is_bought_as_banded(data: DataSet) -> None:
    """R165: Scale counts as Banded, 5 Normal protection, on the Banded skill."""
    scale = data.armour("Scale")
    assert (scale.normal, scale.skill, scale.metal) == (5, "Banded", True)


def test_fur_and_leather_are_one_skill(data: DataSet) -> None:
    """R21: Fur, Padded, Leather and Troll Skin are bought as Furs/Leather."""
    names = ["Fur", "Padded", "Leather", "Troll Skin"]
    assert {data.armour(n).skill for n in names} == {"Furs/Leather"}


def test_magnetic_beast_alloy_is_four_kinds(data: DataSet) -> None:
    """The row "Magnetic Beast Alloy Chain/Scale/Banded/Plate", "4/5/5/6", is a kind
    each, with the alloy's damage reduction for covering 4 of 6 locations."""
    plate = data.armour("Magnetic Beast Alloy Plate")
    assert plate.normal == 6
    assert plate.coverage_dr is not None
    assert (plate.coverage_dr.locations, plate.coverage_dr.against) == (4, "Power")


def test_reinforced_troll_skin_shares_troll_skin_s_note(data: DataSet) -> None:
    """Troll Skin's Characteristics cell spans Reinforced Troll Skin's row too, so
    both count towards "covered by Troll Skin"."""
    dr = data.armour("Reinforced Troll Skin").coverage_dr
    assert dr is not None and dr.material == "Troll Skin"


def test_armour_skill_numbers(data: DataSet) -> None:
    """Skills page: Specialisation +1 ... Legendary Mastery +5, capped at double the
    base; Combination +1 with Expertise, Enhanced Combination +2 with Mastery."""
    rules = data.armour_skills
    assert rules.step_protection[MasteryStep.LEGENDARY_MASTERY] == 5
    assert (rules.cap_multiple, rules.combination, rules.enhanced_combination) == (
        2,
        1,
        2,
    )


# Protection at a location ------------------------------------------------------------


def test_fur_specialisation_reaches_the_cap(
    replayer: Replayer, engine: CostEngine
) -> None:
    """799: "a suit of Fur, which would normally provides 1 point of Normal protection.
    Having the Fur Specialisation skill means it provides her with 2 ... She would gain
    no advantage for learning Fur Expertise"."""
    expertise = armour_skill("Furs/Leather", 3)
    sheet = armour(replayer, engine, expertise, piece("Fur"))
    assert at(sheet, CHEST).normal == 2


def test_superior_fur_with_expertise(replayer: Replayer, engine: CostEngine) -> None:
    """799: "a set of superior Fur, which would normally provides 2 points of Normal
    protection. If she learnt Fur Expertise, it would provide her with 4"."""
    events = armour_skill("Furs/Leather", 3)
    fur = piece("Fur", quality=Quality.SUPERIOR)
    assert at(armour(replayer, engine, events, fur), CHEST).normal == 4


def test_studded_leather_with_specialisation(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787: "G'Mord is wearing Studded Leather which, with his Specialisation skill,
    gives him 4 points of Armour" (Reinforced Leather, 3 + 1)."""
    events = armour_skill("Reinforced Leather", 2)
    sheet = armour(replayer, engine, events, piece("Reinforced Leather"))
    assert at(sheet, CHEST).normal == 4


def test_toughness_adds_to_the_armour(replayer: Replayer, engine: CostEngine) -> None:
    """787: G'Mord's 4 points of Armour "and he also has 4 points of Toughness. He
    thus has 8 points of Protection + Body"."""
    toughness = [skill("Toughness", level=n) for n in range(1, 5)]
    events = [*armour_skill("Reinforced Leather", 2), *toughness]
    sheet = armour(replayer, engine, events, piece("Reinforced Leather"))
    assert at(sheet, CHEST).normal == 8


def test_superior_chain_with_proficiency(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787: Grunhilda's superior Chain with Chain Proficiency: 4 + 1 (the page's 7
    includes a Strengthen 2: armour castings come in slice 2b)."""
    events = armour_skill("Chain", 1)
    chain = piece("Chain", quality=Quality.SUPERIOR)
    assert at(armour(replayer, engine, events, chain), CHEST).normal == 5


def test_armour_without_skill_is_halved(replayer: Replayer, engine: CostEngine) -> None:
    """787: "If a character wears armour with which they have no skill, their total
    protection is halved (rounded down)": superior Chain, 5, gives 2."""
    chain = piece("Chain", quality=Quality.SUPERIOR)
    assert at(armour(replayer, engine, [], chain), CHEST).normal == 2


def test_only_the_unskilled_layer_is_halved(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R188: Plate (no skill: 3) over Chain with Proficiency (4): 7."""
    events = armour_skill("Chain", 1)
    sheet = armour(replayer, engine, events, piece("Chain"), piece("Plate"))
    assert at(sheet, CHEST).normal == 7


def test_quality_spent_on_a_penalty_doesn_t_protect(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787, "Armour Quality": a Master Chain shirt with "-2 Dexterity Penalty: This
    would provide 4 points of Normal armour"; with "+1 Normal armour, -1 Dexterity
    Penalty", 5."""
    events = armour_skill("Chain", 1)
    master = {"quality": Quality.MASTERWORK, "armour": "Chain", "locations": SHIRT}
    lowered = ArmourItem(**master, lower_dexterity_penalty=2)  # pyright: ignore[reportArgumentType]
    split = ArmourItem(**master, lower_dexterity_penalty=1)  # pyright: ignore[reportArgumentType]
    found = [
        at(armour(replayer, engine, events, i), CHEST).normal for i in (lowered, split)
    ]
    assert found == [4, 5]


# Two layers --------------------------------------------------------------------------

LAYERED = [piece("Chain"), piece("Leather")]


def test_two_layers_add_up(replayer: Replayer, engine: CostEngine) -> None:
    """799, Combination: "Grunhilda wears Chain & Thick Leather and has learnt the
    skills Leather Expertise and Chain Expertise ... she has (4 + 6) 10 points"."""
    events = [*armour_skill("Furs/Leather", 3), *armour_skill("Chain", 3)]
    assert at(armour(replayer, engine, events, *LAYERED), CHEST).normal == 10


def test_combination_adds_one(replayer: Replayer, engine: CostEngine) -> None:
    """799: "She then learns Combination ... (4 + 6 + 1) 11 points"."""
    events = [
        *armour_skill("Furs/Leather", 3),
        *armour_skill("Chain", 3),
        skill("Combination"),
    ]
    assert at(armour(replayer, engine, events, *LAYERED), CHEST).normal == 11


def test_enhanced_combination_adds_two(replayer: Replayer, engine: CostEngine) -> None:
    """799: "Leather Mastery, Chain Mastery and Enhanced Combination (Leather & Chain).
    When wearing Thick Leather & Chain, she now has (4 + 7 + 2) 13 points"."""
    pair = ArmourPairDetail(armours=("Furs/Leather", "Chain"))
    events = [
        *armour_skill("Furs/Leather", 4),
        *armour_skill("Chain", 4),
        skill("Combination"),
        skill("Enhanced Combination", detail=pair),
    ]
    assert at(armour(replayer, engine, events, *LAYERED), CHEST).normal == 13


def test_one_armour_twice_needs_its_second_layer(
    replayer: Replayer, engine: CostEngine
) -> None:
    """799: "Grunhilda wants to wear Thick Leather on Thick Leather. She needs to buy
    the Leather Proficiency skill again": with only one layer's Expertise, 4 + 1
    (halved)."""
    events = armour_skill("Furs/Leather", 3)
    sheet = armour(replayer, engine, events, piece("Leather"), piece("Leather"))
    layers = at(sheet, CHEST).layers
    assert [(layer.layer, layer.protection) for layer in layers] == [(1, 4), (2, 1)]


def test_the_better_piece_takes_the_better_layer(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Fur (1) and Leather (2) are both Furs/Leather (R21): with Expertise on layer 1
    and Proficiency on layer 2, Leather takes layer 1 (4) and Fur layer 2 (1): 5."""
    events = [*armour_skill("Furs/Leather", 3), *armour_skill("Furs/Leather", 1, 2)]
    sheet = armour(replayer, engine, events, piece("Fur"), piece("Leather"))
    assert at(sheet, CHEST).normal == 5


def test_no_more_than_two_layers() -> None:
    """787: "You cannot wear more than 2 layers!"."""
    pieces: list[Item] = [piece("Chain"), piece("Leather"), piece("Fur")]
    with pytest.raises(ValidationError, match="more than 2 layers on the Chest"):
        Character(name="Test", events=[WARRIOR], inventory=pieces)


def test_quality_spent_twice_is_a_problem(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A Superior piece (+1) can't lower both penalties by 1."""
    chain = piece(
        "Chain",
        quality=Quality.SUPERIOR,
        lower_dexterity_penalty=1,
        lower_casting_penalty=1,
    )
    sheet = armour(replayer, engine, [], chain)
    assert sheet.problems == [f"{chain.label()}: spends 2 of its quality's 1"]


# Guild armour ------------------------------------------------------------------------

PALADIN = Created(race="Human", classes=["Warrior"], cp=300, guild="Paladins")


def test_a_paladin_s_armour_instead_of_weaker_armour(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Paladins page: Guild Rank 30 gives 3 Normal and Power armour, which worn armour
    doesn't add to (R189): Leather (2) gives way to it."""
    events = armour_skill("Furs/Leather", 1)
    sheet = armour(replayer, engine, events, piece("Leather"), created=PALADIN)
    chest = at(sheet, CHEST)
    assert (chest.normal, chest.power) == (3, 3)


def test_a_paladin_s_armour_under_stronger_armour(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R189: Chain (4) is better than the Paladin's 3, so it counts alone."""
    events = armour_skill("Chain", 1)
    sheet = armour(replayer, engine, events, piece("Chain"), created=PALADIN)
    assert at(sheet, CHEST).normal == 4
