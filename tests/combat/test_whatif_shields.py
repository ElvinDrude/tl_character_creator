"""Shields with the character's own castings on, at full strength and down-cast: a
Strengthen, and a created Reinforce (M5b slice 3b, R202, R204, R206); and Reinforce on
armour."""

from tests.helpers import sheet_of, skill
from tl_character_creator.character import (
    Buy,
    CharacterCheck,
    Created,
    Event,
    GainCreatedCasting,
    Replayer,
)
from tl_character_creator.character.inventory import ArmourItem, ShieldItem
from tl_character_creator.engine import (
    CastingPurchase,
    CostEngine,
    CreatedCasting,
)
from tl_character_creator.engine.details import ArmourDetail
from tl_character_creator.rules.equipment import BodyLocation, Quality


def castings(casting_list: str, *entries: str) -> list[Buy]:
    """Buy castings from a list, in order."""
    return [
        Buy(
            purchase=CastingPurchase(casting_list=casting_list, entry=entry),
            approved=[CharacterCheck.REFINED],
        )
        for entry in entries
    ]


def reinforce(n: int) -> list[Event]:
    """A created Reinforce <n> ("Level: <n - 1>") on the Earth list, researched with
    Magic Ritual (Earth) and learnt as an instant cast (R204)."""
    level = n - 1
    rituals = [
        skill("Magic Ritual", level=r, casting_list="Earth") for r in range(level + 1)
    ]
    created = CreatedCasting(casting_list="Earth", name=f"Reinforce {n}", level=level)
    return [
        *rituals,
        GainCreatedCasting(casting=created),
        *castings("Earth", f"Reinforce {n}"),
    ]


ORDER_PRIEST = Created(race="Human", classes=["Priest"], cp=2000, path="Order")
MAGE = Created(race="Human", classes=["Mage"], cp=2000)
SMALL = skill("Small Shield Proficiency")
STRENGTHEN_4 = castings("Order", *(f"Strengthen {n}" for n in range(5)))


def test_strengthen_on_a_shield(replayer: Replayer, engine: CostEngine) -> None:
    """Order page, "Strengthen": "When cast on a shield, Strengthen increases its
    Breakage Value by <n>" (R202): a superior shield, base 15, with Strengthen 4: 19;
    down-cast to Strengthen 3 for an hour, 18."""
    superior = ShieldItem(area=3, quality=Quality.SUPERIOR)
    events = [ORDER_PRIEST, SMALL, *STRENGTHEN_4]
    [found] = sheet_of(replayer, engine, events, [superior]).shields_with_castings
    rows = [(c.duration, c.shield.breakage) for c in found.cases[:2]]
    assert rows == [("15 minutes", 19), ("1 hour", 18)]


def test_protection_adds_nothing_to_a_shield(
    replayer: Replayer, engine: CostEngine
) -> None:
    """790, "Protection": "Exhor casts Strengthen 1 and Protection on Katrin's shield.
    The Strengthen 1 increases its breakage value by 1. The Protection does not
    increase the shields breakage value": a shield (12) with both, 13."""
    events = [
        ORDER_PRIEST,
        SMALL,
        *castings("Order", "Strengthen 0", "Strengthen 1", "Protection"),
    ]
    [found] = sheet_of(
        replayer, engine, events, [ShieldItem(area=3)]
    ).shields_with_castings
    first = found.cases[0]
    assert (first.castings, first.shield.breakage) == (["Strengthen 1"], 13)


def test_reinforce_at_most_the_base(replayer: Replayer, engine: CostEngine) -> None:
    """Player-created Castings, "Reinforce": "increases its Breakage Value by <n> x 2.
    However, the total Breakage Value provided from the shield and this spell cannot
    exceed double the base Breakage Value (e.g. a shield, base 12, can have up to
    Reinforce 6 cast on it)": Reinforce 7 adds 12, not 14."""
    events = [MAGE, SMALL, *reinforce(7)]
    [found] = sheet_of(
        replayer, engine, events, [ShieldItem(area=3)]
    ).shields_with_castings
    first = found.cases[0]
    assert (first.castings, first.shield.breakage) == (["Reinforce 7"], 24)


def test_only_one_casting_improves_a_shield(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R206: Strengthen and Reinforce don't add: a shield (12) with Strengthen 4 and
    Reinforce 7 (12, the better) reaches 24, not 28."""
    both = Created(race="Human", classes=["Mage", "Priest"], cp=3000, path="Order")
    events = [both, SMALL, *STRENGTHEN_4, *reinforce(7)]
    [found] = sheet_of(
        replayer, engine, events, [ShieldItem(area=3)]
    ).shields_with_castings
    first = found.cases[0]
    assert (first.castings, first.shield.breakage) == (["Reinforce 7"], 24)


def test_reinforce_on_armour(replayer: Replayer, engine: CostEngine) -> None:
    """Reinforce on armour "increases its Normal Protection by <n>": Chain (4) with
    Chain Proficiency and Reinforce 3 on each piece, 7; on the suit "only <n/2>", 5."""
    chain = ArmourItem(armour="Chain", locations=[BodyLocation.CHEST])
    proficiency = skill("Chain Proficiency", detail=ArmourDetail(layer=1))
    events = [MAGE, proficiency, *reinforce(3)]
    cases = sheet_of(replayer, engine, events, [chain]).armour_with_castings
    chest = {
        case.castings[0]: found.normal
        for case in cases
        for found in case.armour.locations
        if found.location is BodyLocation.CHEST and case.duration == "15 minutes"
    }
    assert chest == {"Reinforce 3 on each piece": 7, "Reinforce 3 on the suit": 5}


def test_caled_s_reinforce(replayer: Replayer, engine: CostEngine) -> None:
    """791, "Reinforce": "Caled wears a suit of Studded Thick Leather armour, base 3,
    which covers his body and both arms. With Reinforce 4": "Cast the spell on one
    location, adding 3 points of Armour (the maximum for Studded Thick Leather)", or
    "on his suit ... adding 2 points": 6 or 5 with Proficiency. Down-casting a created
    Reinforce ("as a Reinforce 2 for 4 hours") isn't shown."""
    suit = ArmourItem(
        armour="Reinforced Leather",
        locations=[BodyLocation.CHEST, BodyLocation.LEFT_ARM, BodyLocation.RIGHT_ARM],
    )
    proficiency = skill("Reinforced Leather Proficiency", detail=ArmourDetail(layer=1))
    events = [MAGE, proficiency, *reinforce(4)]
    cases = sheet_of(replayer, engine, events, [suit]).armour_with_castings
    arms = {
        case.castings[0]: {
            found.normal
            for found in case.armour.locations
            if found.location in suit.locations
        }
        for case in cases
    }
    assert arms == {"Reinforce 4 on each piece": {6}, "Reinforce 4 on the suit": {5}}


def test_only_one_casting_improves_armour(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R207: "there can only be one source of improvement to normal armour at a time":
    Chain (4) with Strengthen 4 and Reinforce 3 takes the Strengthen alone, 8 (not
    11)."""
    both = Created(race="Human", classes=["Mage", "Priest"], cp=3000, path="Order")
    chain = ArmourItem(armour="Chain", locations=[BodyLocation.CHEST])
    proficiency = skill("Chain Proficiency", detail=ArmourDetail(layer=1))
    events = [both, proficiency, *STRENGTHEN_4, *reinforce(3)]
    cases = sheet_of(replayer, engine, events, [chain]).armour_with_castings
    each = next(
        c
        for c in cases
        if c.duration == "15 minutes" and c.castings[0].endswith("on each piece")
    )
    chest = next(
        found for found in each.armour.locations if found.location is BodyLocation.CHEST
    )
    assert (each.castings, chest.normal) == (["Strengthen 4 on each piece"], 8)
