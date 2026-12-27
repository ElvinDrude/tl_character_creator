"""Armour on the sheet: the armour table and the Skills page's armour numbers as data,
and the protection at each body location, as the rules' worked examples work it out
and the Dexterity and Casting Penalties and damage reduction it gives (M5b slice 2a,
R119-R120, R165, R187-R190)."""

from collections.abc import Sequence

import pytest
from pydantic import ValidationError

from tests.helpers import armour_skill, at, piece, skill
from tl_character_creator.character import (
    Character,
    Created,
    Event,
    GuildJoining,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.armour import ArmourSheet
from tl_character_creator.character.inventory import ArmourItem, Item
from tl_character_creator.engine import CostEngine
from tl_character_creator.engine.details import ArmourPairDetail
from tl_character_creator.rules import DataSet
from tl_character_creator.rules.equipment import BodyLocation, Quality
from tl_character_creator.rules.skill_names import MasteryStep

WARRIOR = Created(race="Human", classes=["Warrior"], cp=1500)
STEPS = ["Proficiency", "Specialisation", "Expertise", "Mastery"]
CHEST = BodyLocation.CHEST
SHIRT = [BodyLocation.CHEST, BodyLocation.LEFT_ARM, BodyLocation.RIGHT_ARM]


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
    assert at(sheet).normal == 2


def test_superior_fur_with_expertise(replayer: Replayer, engine: CostEngine) -> None:
    """799: "a set of superior Fur, which would normally provides 2 points of Normal
    protection. If she learnt Fur Expertise, it would provide her with 4"."""
    events = armour_skill("Furs/Leather", 3)
    fur = piece("Fur", quality=Quality.SUPERIOR)
    assert at(armour(replayer, engine, events, fur)).normal == 4


def test_studded_leather_with_specialisation(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787: "G'Mord is wearing Studded Leather which, with his Specialisation skill,
    gives him 4 points of Armour" (Reinforced Leather, 3 + 1)."""
    events = armour_skill("Reinforced Leather", 2)
    sheet = armour(replayer, engine, events, piece("Reinforced Leather"))
    assert at(sheet).normal == 4


def test_toughness_adds_to_the_armour(replayer: Replayer, engine: CostEngine) -> None:
    """787: G'Mord's 4 points of Armour "and he also has 4 points of Toughness. He
    thus has 8 points of Protection + Body"."""
    toughness = [skill("Toughness", level=n) for n in range(1, 5)]
    events = [*armour_skill("Reinforced Leather", 2), *toughness]
    sheet = armour(replayer, engine, events, piece("Reinforced Leather"))
    assert at(sheet).normal == 8


def test_superior_chain_with_proficiency(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787: Grunhilda's superior Chain with Chain Proficiency: 4 + 1 (the page's 7
    includes a Strengthen 2: armour castings come in slice 2b)."""
    events = armour_skill("Chain", 1)
    chain = piece("Chain", quality=Quality.SUPERIOR)
    assert at(armour(replayer, engine, events, chain)).normal == 5


def test_armour_without_skill_is_halved(replayer: Replayer, engine: CostEngine) -> None:
    """787: "If a character wears armour with which they have no skill, their total
    protection is halved (rounded down)": superior Chain, 5, gives 2."""
    chain = piece("Chain", quality=Quality.SUPERIOR)
    assert at(armour(replayer, engine, [], chain)).normal == 2


def test_only_the_unskilled_layer_is_halved(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R188: Plate (no skill: 3) over Chain with Proficiency (4): 7."""
    events = armour_skill("Chain", 1)
    sheet = armour(replayer, engine, events, piece("Chain"), piece("Plate"))
    assert at(sheet).normal == 7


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
    found = [at(armour(replayer, engine, events, i)).normal for i in (lowered, split)]
    assert found == [4, 5]


# Two layers --------------------------------------------------------------------------

LAYERED = [piece("Chain"), piece("Leather")]


def test_two_layers_add_up(replayer: Replayer, engine: CostEngine) -> None:
    """799, Combination: "Grunhilda wears Chain & Thick Leather and has learnt the
    skills Leather Expertise and Chain Expertise ... she has (4 + 6) 10 points"."""
    events = [*armour_skill("Furs/Leather", 3), *armour_skill("Chain", 3)]
    assert at(armour(replayer, engine, events, *LAYERED)).normal == 10


def test_one_layer_or_two_either_way(replayer: Replayer, engine: CostEngine) -> None:
    """799, Combination: "Grunhilda, with the skills Leather Expertise and Chain
    Expertise could wear just Thick Leather, just Chain, Thick Leather on Chain or
    Chain on Thick Leather": 4, 6, and 10 whichever layer is listed first."""
    events = [*armour_skill("Furs/Leather", 3), *armour_skill("Chain", 3)]
    worn = [
        [piece("Leather")],
        [piece("Chain")],
        [piece("Leather"), piece("Chain")],
        [piece("Chain"), piece("Leather")],
    ]
    found = [at(armour(replayer, engine, events, *items)).normal for items in worn]
    assert found == [4, 6, 10, 10]


def test_combination_adds_one(replayer: Replayer, engine: CostEngine) -> None:
    """799: "She then learns Combination ... (4 + 6 + 1) 11 points"."""
    events = [
        *armour_skill("Furs/Leather", 3),
        *armour_skill("Chain", 3),
        skill("Combination"),
    ]
    assert at(armour(replayer, engine, events, *LAYERED)).normal == 11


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
    assert at(armour(replayer, engine, events, *LAYERED)).normal == 13


def test_one_armour_twice_needs_its_second_layer(
    replayer: Replayer, engine: CostEngine
) -> None:
    """799: "Grunhilda wants to wear Thick Leather on Thick Leather. She needs to buy
    the Leather Proficiency skill again": with only one layer's Expertise, 4 + 1
    (halved)."""
    events = armour_skill("Furs/Leather", 3)
    sheet = armour(replayer, engine, events, piece("Leather"), piece("Leather"))
    layers = at(sheet).layers
    assert [(layer.layer, layer.protection) for layer in layers] == [(1, 4), (2, 1)]


def test_the_better_piece_takes_the_better_layer(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Fur (1) and Leather (2) are both Furs/Leather (R21): with Expertise on layer 1
    and Proficiency on layer 2, Leather takes layer 1 (4) and Fur layer 2 (1): 5."""
    events = [*armour_skill("Furs/Leather", 3), *armour_skill("Furs/Leather", 1, 2)]
    sheet = armour(replayer, engine, events, piece("Fur"), piece("Leather"))
    assert at(sheet).normal == 5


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

PALADIN = Created(
    race="Human", classes=["Warrior"], cp=300, joins=GuildJoining(guild="Paladins")
)


def test_a_paladin_s_armour_instead_of_weaker_armour(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Paladins page: Guild Rank 30 gives 3 Normal and Power armour, which worn armour
    doesn't add to (R189): Leather (2) gives way to it."""
    events = armour_skill("Furs/Leather", 1)
    sheet = armour(replayer, engine, events, piece("Leather"), created=PALADIN)
    chest = at(sheet)
    assert (chest.normal, chest.power) == (3, 3)


def test_a_paladin_s_armour_under_stronger_armour(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R189: Chain (4) is better than the Paladin's 3, so it counts alone."""
    events = armour_skill("Chain", 1)
    sheet = armour(replayer, engine, events, piece("Chain"), created=PALADIN)
    assert at(sheet).normal == 4


# The Dexterity Penalty ---------------------------------------------------------------

LEGS = [BodyLocation.LEFT_LEG, BodyLocation.RIGHT_LEG]
GRAZER_CHAIN = piece("Chain", CHEST, *LEGS)
JACKET = piece("Leather", *SHIRT)
CHAIN_SKILLS = [*armour_skill("Chain", 1), *armour_skill("Furs/Leather", 1)]


def test_the_average_armour_rounded_up(replayer: Replayer, engine: CostEngine) -> None:
    """787, "Dexterity Penalty": "Grazer is wearing Chain on his Body and Legs, which
    totals 12 points of armour. His Dexterity Penalty is thus 2"."""
    sheet = armour(replayer, engine, CHAIN_SKILLS, GRAZER_CHAIN)
    penalty = sheet.dexterity_penalty
    assert (penalty.armour_points, penalty.penalty) == (12, 2)


def test_layers_add_to_the_penalty(replayer: Replayer, engine: CostEngine) -> None:
    """787: "adding a Thick Leather jacket, which covers his Body and Arms and
    increases his total armour points to 18. His Dexterity Penalty thus increases to
    3"."""
    sheet = armour(replayer, engine, CHAIN_SKILLS, GRAZER_CHAIN, JACKET)
    assert sheet.dexterity_penalty.penalty == 3


def test_superior_protection_adds_to_the_penalty(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787: "a Superior Chain shirt that provides 5 points of Normal protection to his
    Body and Legs. This increases his total armour points to 21 and hence his Dexterity
    penalty increases to 4"."""
    superior = piece("Chain", CHEST, *LEGS, quality=Quality.SUPERIOR)
    sheet = armour(replayer, engine, CHAIN_SKILLS, superior, JACKET)
    penalty = sheet.dexterity_penalty
    assert (penalty.armour_points, penalty.penalty) == (21, 4)


def test_armour_skills_dont_add_to_the_penalty(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787: "Buying Specialisation, Expertise etc. does not increase the Dexterity
    Penalty": Grazer's Chain with Chain Expertise is still 12 points."""
    events = armour_skill("Chain", 3)
    sheet = armour(replayer, engine, events, GRAZER_CHAIN)
    assert sheet.dexterity_penalty.armour_points == 12


GRUNHILDA = piece("Chain", *SHIRT, *LEGS, quality=Quality.SUPERIOR)


def test_grunhilda_s_penalty_with_proficiency(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787, "Armour": superior Chain on Body, Arms and Legs with Chain Proficiency: "a
    Dexterity/Casting Penalty of 5 [25 armour points / 6 rounded up N.B. The Strengthen
    does not affect]"."""
    sheet = armour(replayer, engine, armour_skill("Chain", 1), GRUNHILDA)
    penalties = (sheet.dexterity_penalty.penalty, sheet.casting_penalty.penalty)
    assert penalties == (5, 5)


def test_grunhilda_s_penalty_without_skill(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787: without the skill, "a Dexterity/Casting Penalty of 9 [50 armour points / 6
    rounded up]"."""
    sheet = armour(replayer, engine, [], GRUNHILDA)
    penalty = sheet.dexterity_penalty
    assert (penalty.armour_points, penalty.penalty) == (50, 9)


def test_quality_lowering_the_dexterity_penalty(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787, "Armour Quality": the Master Chain shirt with "-2 Dexterity Penalty ... 6
    Armour points for Dexterity Penalty & 12 Armour points for Casting Penalty"."""
    shirt = piece(
        "Chain", *SHIRT, quality=Quality.MASTERWORK, lower_dexterity_penalty=2
    )
    sheet = armour(replayer, engine, armour_skill("Chain", 1), shirt)
    points = (
        sheet.dexterity_penalty.armour_points,
        sheet.casting_penalty.armour_points,
    )
    assert points == (6, 12)


@pytest.mark.parametrize(
    ("dexterity", "casting", "expected"),
    [
        (0, 0, (6, 18, 18)),
        (2, 0, (4, 6, 12)),
        (0, 2, (4, 12, 6)),
        (1, 0, (5, 12, 15)),
        (0, 1, (5, 15, 12)),
        (1, 1, (4, 9, 9)),
    ],
)
def test_a_master_chain_shirt_s_bonuses(
    replayer: Replayer,
    engine: CostEngine,
    dexterity: int,
    casting: int,
    expected: tuple[int, int, int],
) -> None:
    """787, "Armour Quality": "A Master Chain shirt covering Body and Arms can give
    one of the following bonuses": e.g. "+2 Normal armour: This would provide 6 points
    of Normal armour, 18 Armour points for Dexterity Penalty & 18 Armour points for
    Casting Penalty"; each as (Normal armour, Dexterity points, Casting points)."""
    shirt = piece(
        "Chain",
        *SHIRT,
        quality=Quality.MASTERWORK,
        lower_dexterity_penalty=dexterity,
        lower_casting_penalty=casting,
    )
    sheet = armour(replayer, engine, armour_skill("Chain", 1), shirt)
    found = (
        at(sheet).normal,
        sheet.dexterity_penalty.armour_points,
        sheet.casting_penalty.armour_points,
    )
    assert (found, sheet.problems) == (expected, [])


KARN = [skill("Dexterity", level=n) for n in range(1, 4)]
THIN_LEATHER = piece("Padded", *SHIRT, *LEGS)


def test_the_penalty_comes_off_dexterity(
    replayer: Replayer, engine: CostEngine
) -> None:
    """799, Manoeuvre in Armour: "Karn has Dexterity 3 and usually wears Thin Leather
    that provides 1 point of Normal armour to his Body, Arms and Legs. His Dexterity
    Penalty is -1" (Padded: the Changelog removed thin leather)."""
    events = [*KARN, *armour_skill("Furs/Leather", 1)]
    sheet = armour(replayer, engine, events, THIN_LEATHER)
    assert (sheet.dexterity_penalty.penalty, sheet.dexterity) == (1, 2)


def test_manoeuvre_in_armour_offsets_the_penalty(
    replayer: Replayer, engine: CostEngine
) -> None:
    """799: "He then learns Manoeuvre in Armour 1, which removes this penalty and
    allows him to use his full Dexterity"."""
    manoeuvre = skill("Manoeuvre in Armour", level=1)
    events = [*KARN, *armour_skill("Furs/Leather", 1), manoeuvre]
    sheet = armour(replayer, engine, events, THIN_LEATHER)
    assert (sheet.dexterity_penalty.penalty, sheet.dexterity) == (0, 3)


# The Casting Penalty -----------------------------------------------------------------

MAGE = Created(race="Human", classes=["Mage"], cp=1500)
HURL_CHAIN = piece("Chain", *SHIRT)


def test_metal_armour_s_casting_penalty(replayer: Replayer, engine: CostEngine) -> None:
    """44, "Casting Penalty": "Hurl ... wears Chain on his Body and Arms, which totals
    12 points of metal armour. His Casting Penalty is hence 2"."""
    events = armour_skill("Chain", 1)
    sheet = armour(replayer, engine, events, HURL_CHAIN, created=MAGE)
    assert sheet.casting_penalty.penalty == 2


def test_superior_metal_armour_s_casting_penalty(
    replayer: Replayer, engine: CostEngine
) -> None:
    """44: "superior (increased Normal protection) Chain for his Body and Arms, which
    totals 15 points of metal armour. His Casting Penalty is now 3"."""
    superior = piece("Chain", *SHIRT, quality=Quality.SUPERIOR)
    sheet = armour(replayer, engine, armour_skill("Chain", 1), superior, created=MAGE)
    assert sheet.casting_penalty.penalty == 3


def test_transcend_armour_offsets_the_casting_penalty(
    replayer: Replayer, engine: CostEngine
) -> None:
    """44, the ritual example: "Hurl - Transcend Armour 2 - Chain on Body & Arms (12
    points) - Casting Penalty 0"."""
    transcend = [skill("Transcend Armour", level=n) for n in (1, 2)]
    events = [*armour_skill("Chain", 1), *transcend]
    sheet = armour(replayer, engine, events, HURL_CHAIN, created=MAGE)
    assert sheet.casting_penalty.penalty == 0


def test_full_plate_s_casting_penalty(replayer: Replayer, engine: CostEngine) -> None:
    """44: "Chuck - Transcend Armour 0 - Full plate on all locations (36 points) -
    Casting Penalty 6"."""
    plate = piece("Plate", *BodyLocation)
    sheet = armour(replayer, engine, armour_skill("Plate", 1), plate, created=MAGE)
    assert sheet.casting_penalty.penalty == 6


def test_chain_on_the_body_alone(replayer: Replayer, engine: CostEngine) -> None:
    """44, the ritual example: "Lob - Transcend Armour 0 - Chain on Body (4 points) -
    Casting Penalty 1" (the ritual's total of 7 is in play)."""
    sheet = armour(
        replayer, engine, armour_skill("Chain", 1), piece("Chain"), created=MAGE
    )
    penalty = sheet.casting_penalty
    assert (penalty.armour_points, penalty.penalty) == (4, 1)


def test_leather_isn_t_metal(replayer: Replayer, engine: CostEngine) -> None:
    """R187: only Heavy armour is metal, so a Leather jacket gives no Casting
    Penalty (but still a Dexterity Penalty)."""
    events = armour_skill("Furs/Leather", 1)
    sheet = armour(replayer, engine, events, JACKET, created=MAGE)
    penalties = (sheet.dexterity_penalty.penalty, sheet.casting_penalty.penalty)
    assert penalties == (1, 0)


# Damage reduction --------------------------------------------------------------------


def test_troll_skin_on_four_locations(replayer: Replayer, engine: CostEngine) -> None:
    """787: "If 4/6 of your body locations are covered by Troll Skin then you gain the
    benefit of 1 point of DR 1 [Power]"; Reinforced Troll Skin counts."""
    skin = [
        piece("Troll Skin", *SHIRT),
        piece("Reinforced Troll Skin", BodyLocation.HEAD),
    ]
    sheet = armour(replayer, engine, [], *skin)
    found = [(dr.amount, dr.against, dr.source) for dr in sheet.damage_reduction]
    assert found == [(1, "Power", "Troll Skin")]


def test_troll_skin_on_three_locations(replayer: Replayer, engine: CostEngine) -> None:
    """Three locations of Troll Skin aren't enough."""
    sheet = armour(replayer, engine, [], piece("Troll Skin", *SHIRT))
    assert sheet.damage_reduction == []
