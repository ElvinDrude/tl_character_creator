"""A Tree Druid's innate Bark Skin (488, R234): always on, Guild Rank / 20 Normal
armour; added to a cast Bark Skin; given as Power at 2:1 in the what-if, cast or
alone."""

from tests.helpers import at, sheet_of
from tl_character_creator.character import (
    Buy,
    Created,
    GuildJoining,
    Replayer,
)
from tl_character_creator.character.abilities import CharacterSheet
from tl_character_creator.engine import CastingPurchase, CostEngine

SILVANUS = Created(
    race="Human",
    classes=["Priest"],
    cp=500,
    path="Nature",
    joins=GuildJoining(guild="Druids", subtype="Tree"),
)
"""488: "Silvanus, a Guild Rank 50 Oak Druid, has an innate Bark Skin 2"."""

BARK_SKIN = [
    Buy(purchase=CastingPurchase(casting_list="Tree", entry=f"Bark Skin {n}"))
    for n in (2, 4)
]


def sheet(replayer: Replayer, engine: CostEngine, *events: Buy) -> CharacterSheet:
    """Silvanus's character sheet after these purchases."""
    return sheet_of(replayer, engine, [SILVANUS, *events])


def test_innate_bark_skin_is_always_on(replayer: Replayer, engine: CostEngine) -> None:
    """The plain sheet: innate Bark Skin 2 as Normal armour, with Bark Skin's
    Dexterity Penalty of its value."""
    armour = sheet(replayer, engine).armour
    assert at(armour.locations).normal == 2
    assert armour.dexterity_penalty.penalty == 2


def test_innate_adds_to_a_cast_bark_skin(
    replayer: Replayer, engine: CostEngine
) -> None:
    """ "If he casts Bark Skin 4, the effects stack, so he is effectively in Bark Skin
    6"; "This could instead provide 0 normal protection and 3 power protection"."""
    cases = sheet(replayer, engine, *BARK_SKIN).armour_with_castings
    normal, power = cases[:2]
    assert normal.castings == ["Bark Skin 4 (+2 innate)"]
    assert (
        at(normal.armour.locations).normal,
        normal.armour.locations[0].power,
    ) == (
        6,
        0,
    )
    assert power.castings == ["Bark Skin 4 (+2 innate) as Power"]
    assert (at(power.armour.locations).normal, power.armour.locations[0].power) == (
        0,
        3,
    )
    assert power.armour.dexterity_penalty.penalty == 0  # its Normal protection


def test_innate_alone_as_power(replayer: Replayer, engine: CostEngine) -> None:
    """ "This normal protection can be converted to power protection the same as the
    Bark Skin miracle if you Concentrate ... for 30 seconds": innate Bark Skin 2 as
    Power 1, in a row of its own."""
    [case] = sheet(replayer, engine).armour_with_castings
    assert case.abilities == [
        "Innate Bark Skin 2 as Power (Concentrate for 30 seconds)"
    ]
    assert (at(case.armour.locations).normal, case.armour.locations[0].power) == (
        0,
        1,
    )
