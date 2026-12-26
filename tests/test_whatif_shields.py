"""Shields with the character's own castings on, at full strength and down-cast: a
Strengthen, and a created Reinforce (M5b slice 3b, R202, R204, R206); and Reinforce on
armour."""

from collections.abc import Sequence

import pytest

from tl_character_creator.character import (
    Buy,
    Character,
    Created,
    Event,
    GainCreatedCasting,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.abilities import CharacterSheet
from tl_character_creator.character.inventory import ArmourItem, Item, ShieldItem
from tl_character_creator.engine import (
    CastingPurchase,
    CostEngine,
    CreatedCasting,
    SkillPurchase,
)
from tl_character_creator.engine.details import ArmourDetail
from tl_character_creator.rules import DataSet, load_curation, load_dataset
from tl_character_creator.rules.equipment import BodyLocation, Quality


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(data: DataSet, engine: CostEngine) -> Replayer:
    return Replayer(data, engine)


def buy(skill: str, **extra: object) -> Buy:
    """Buy a skill (extra: the purchase's other fields)."""
    return Buy(purchase=SkillPurchase(skill=skill, **extra))  # pyright: ignore[reportArgumentType]


def castings(casting_list: str, *entries: str) -> list[Buy]:
    """Buy castings from a list, in order."""
    return [
        Buy(
            purchase=CastingPurchase(casting_list=casting_list, entry=entry),
            approved=["refined"],
        )
        for entry in entries
    ]


def sheet(
    replayer: Replayer, engine: CostEngine, events: Sequence[Event], *items: Item
) -> CharacterSheet:
    """The character sheet for a timeline and inventory."""
    character = Character(name="Test", events=list(events), inventory=list(items))
    return character_sheet(replayer.replay(character).state, engine)


def reinforce(n: int) -> list[Event]:
    """A created Reinforce <n> ("Level: <n - 1>") on the Earth list, researched with
    Magic Ritual (Earth) and learnt as an instant cast (R204)."""
    level = n - 1
    rituals = [
        buy("Magic Ritual", level=r, casting_list="Earth") for r in range(level + 1)
    ]
    created = CreatedCasting(casting_list="Earth", name=f"Reinforce {n}", level=level)
    return [
        *rituals,
        GainCreatedCasting(casting=created),
        *castings("Earth", f"Reinforce {n}"),
    ]


ORDER_PRIEST = Created(race="Human", classes=["Priest"], cp=2000, path="Order")
MAGE = Created(race="Human", classes=["Mage"], cp=2000)
SMALL = buy("Small Shield Proficiency")
STRENGTHEN_4 = castings("Order", *(f"Strengthen {n}" for n in range(5)))


def test_strengthen_on_a_shield(replayer: Replayer, engine: CostEngine) -> None:
    """Order page, "Strengthen": "When cast on a shield, Strengthen increases its
    Breakage Value by <n>" (R202): a superior shield, base 15, with Strengthen 4: 19;
    down-cast to Strengthen 3 for an hour, 18."""
    superior = ShieldItem(area=3, quality=Quality.SUPERIOR)
    events = [ORDER_PRIEST, SMALL, *STRENGTHEN_4]
    [found] = sheet(replayer, engine, events, superior).shields_with_castings
    rows = [(c.duration, c.shield.breakage) for c in found.cases[:2]]
    assert rows == [("15 minutes", 19), ("1 hour", 18)]


def test_reinforce_at_most_the_base(replayer: Replayer, engine: CostEngine) -> None:
    """Player-created Castings, "Reinforce": "increases its Breakage Value by <n> x 2.
    However, the total Breakage Value provided from the shield and this spell cannot
    exceed double the base Breakage Value (e.g. a shield, base 12, can have up to
    Reinforce 6 cast on it)": Reinforce 7 adds 12, not 14."""
    events = [MAGE, SMALL, *reinforce(7)]
    [found] = sheet(replayer, engine, events, ShieldItem(area=3)).shields_with_castings
    first = found.cases[0]
    assert (first.castings, first.shield.breakage) == (["Reinforce 7"], 24)


def test_only_one_casting_improves_a_shield(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R206: Strengthen and Reinforce don't add: a shield (12) with Strengthen 4 and
    Reinforce 7 (12, the better) reaches 24, not 28."""
    both = Created(race="Human", classes=["Mage", "Priest"], cp=3000, path="Order")
    events = [both, SMALL, *STRENGTHEN_4, *reinforce(7)]
    [found] = sheet(replayer, engine, events, ShieldItem(area=3)).shields_with_castings
    first = found.cases[0]
    assert (first.castings, first.shield.breakage) == (["Reinforce 7"], 24)


def test_reinforce_on_armour(replayer: Replayer, engine: CostEngine) -> None:
    """Reinforce on armour "increases its Normal Protection by <n>": Chain (4) with
    Chain Proficiency and Reinforce 3 on each piece, 7; on the suit "only <n/2>", 5."""
    chain = ArmourItem(armour="Chain", locations=[BodyLocation.CHEST])
    proficiency = buy("Chain Proficiency", detail=ArmourDetail(layer=1))
    events = [MAGE, proficiency, *reinforce(3)]
    cases = sheet(replayer, engine, events, chain).armour_with_castings
    chest = {
        case.castings[0]: found.normal
        for case in cases
        for found in case.armour.locations
        if found.location is BodyLocation.CHEST and case.duration == "15 minutes"
    }
    assert chest == {"Reinforce 3 on each piece": 7, "Reinforce 3 on the suit": 5}


def test_only_one_casting_improves_armour(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R207: "there can only be one source of improvement to normal armour at a time":
    Chain (4) with Strengthen 4 and Reinforce 3 takes the Strengthen alone, 8 (not
    11)."""
    both = Created(race="Human", classes=["Mage", "Priest"], cp=3000, path="Order")
    chain = ArmourItem(armour="Chain", locations=[BodyLocation.CHEST])
    proficiency = buy("Chain Proficiency", detail=ArmourDetail(layer=1))
    events = [both, proficiency, *STRENGTHEN_4, *reinforce(3)]
    cases = sheet(replayer, engine, events, chain).armour_with_castings
    each = next(
        c
        for c in cases
        if c.duration == "15 minutes" and c.castings[0].endswith("on each piece")
    )
    chest = next(
        found for found in each.armour.locations if found.location is BodyLocation.CHEST
    )
    assert (each.castings, chest.normal) == (["Strengthen 4 on each piece"], 8)
