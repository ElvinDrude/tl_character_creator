"""Guild damage sources (M5b slice 1c-i): a Paladin's dedicated weapon, the
Bladesinger's Mystic Blade as Normal damage, and casting level bonuses (a clawed Animal
Druid's Claw Hand, a Tower Mage's specialised chain); R178, R179."""

from collections.abc import Sequence

import pytest
from pydantic import ValidationError

from tl_character_creator.character import (
    Buy,
    Character,
    Created,
    Event,
    MakeChoice,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.abilities import CharacterSheet
from tl_character_creator.character.inventory import WeaponItem
from tl_character_creator.character.whatif import BestFor
from tl_character_creator.engine import (
    CastingPurchase,
    ChoiceValue,
    CostEngine,
    SkillPurchase,
)
from tl_character_creator.engine.details import WeaponDetail
from tl_character_creator.rules import DataSet, load_curation, load_dataset
from tl_character_creator.rules.equipment import Quality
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


STEPS = ["Proficiency", "Specialisation", "Expertise"]


def weapon_skill(chain: str, weapon_type: WeaponType, steps: int) -> list[Buy]:
    """A weapon chain's first steps for a weapon type."""
    detail = WeaponDetail(type=weapon_type)
    return [
        Buy(purchase=SkillPurchase(skill=f"{chain} {step}", detail=detail))
        for step in STEPS[:steps]
    ]


def castings(casting_list: str, *entries: str) -> list[Buy]:
    """Buy castings from a list, in order."""
    return [
        Buy(purchase=CastingPurchase(casting_list=casting_list, entry=entry))
        for entry in entries
    ]


def sheet(
    replayer: Replayer, engine: CostEngine, events: Sequence[Event], *items: WeaponItem
) -> CharacterSheet:
    """The character sheet for a timeline and inventory."""
    character = Character(name="Test", events=list(events), inventory=list(items))
    return character_sheet(replayer.replay(character).state, engine)


def paladin(dedication: str, cp: int, classes: str = "Warrior") -> Created:
    """A Paladin of Order from creation, so their Guild Rank is their Rank (CP / 10),
    with their dedication picked."""
    return Created(
        race="Human",
        classes=[classes],
        cp=cp,
        path="Order",
        guild="Paladins",
        guild_choices={"paladin_dedication": [dedication]},
    )


SWORD_SKILL = weapon_skill("1H Weapon", WeaponType.ONE_HANDED_SHARP, 1)
DEDICATED_SWORD = WeaponItem(weapon="1H Sword", dedicated=True)


# A Paladin's dedicated weapon --------------------------------------------------------


def test_a_dedicated_weapon_takes_its_strengthen(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Paladins page, "Dedicated Weapon": at Guild Rank 25 the dedication is level 2
    ("starts at level 0 ... increases by 1 every 10 Guild ranks"): a Superior sword
    (4 + 1) with Strengthen 2."""
    events = [paladin("Strengthen", 250), *SWORD_SKILL]
    [sword] = sheet(replayer, engine, events, DEDICATED_SWORD).weapons
    assert sword.damage == 7


def test_a_dedicated_weapon_is_master_at_level_5(
    replayer: Replayer, engine: CostEngine
) -> None:
    """ "When the weapon reaches level 5 it is improved to a Master Weapon": at Guild
    Rank 55, Masterwork (+2) with Strengthen 5 (under the base, 6): 4 + 2 + 5."""
    events = [paladin("Strengthen", 550), *SWORD_SKILL]
    [sword] = sheet(replayer, engine, events, DEDICATED_SWORD).weapons
    sources = [line.source for line in sword.lines]
    assert (sword.damage, sources[1]) == (11, "Masterwork quality (dedicated)")


def test_a_dedicated_bless_calls_holy(replayer: Replayer, engine: CostEngine) -> None:
    """A Bless dedication is one higher ("Strengthen 0 or Bless 1"): Bless 3 at Guild
    Rank 25, called Holy 3, against its targets."""
    events = [paladin("Bless", 250), *SWORD_SKILL]
    [sword] = sheet(replayer, engine, events, DEDICATED_SWORD).weapons
    assert sword.power[0].startswith("Holy 3 (against Undead")


def test_fists_cant_be_dedicated(replayer: Replayer, engine: CostEngine) -> None:
    """ "A Paladin's dedicated weapon bonus CANNOT be applied to fists/claws"."""
    events = [paladin("Bless", 250)]
    fist = WeaponItem(weapon="Fist", dedicated=True)
    [found] = sheet(replayer, engine, events, fist).weapons
    assert found.power == []


def test_only_one_weapon_can_be_dedicated() -> None:
    """R185: "The Paladin's main weapon is dedicated": one weapon, not two."""
    events: list[Event] = [paladin("Strengthen", 250)]
    second = WeaponItem(weapon="1H Mace", dedicated=True)
    with pytest.raises(ValidationError, match="only one weapon can be dedicated"):
        Character(name="Test", events=events, inventory=[DEDICATED_SWORD, second])


def test_a_cast_strengthen_doesnt_add_to_a_dedicated_one(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R179: Strengthen 3 cast on a sword dedicated with Strengthen 2 gives 3, not 5:
    4 + 1 (Superior) + 3."""
    events = [
        paladin("Strengthen", 250, classes="Priest"),
        *SWORD_SKILL,
        *castings("Order", "Strengthen 0", "Strengthen 1", "Strengthen 2"),
        *castings("Order", "Strengthen 3"),
    ]
    [sword] = sheet(replayer, engine, events, DEDICATED_SWORD).weapons_with_castings
    first = sword.cases[0]
    assert (first.damage.damage, first.castings) == (8, ["Strengthen 3"])


# The Bladesinger's Mystic Blade ------------------------------------------------------


def test_a_bladesinger_trades_mystic_blade_for_normal_damage(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Bladesingers page: "Agincourt is wielding a 2H Sword and doing 12's ... he
    decides to cast Mystic Blade 4 and modifies it to increase his Normal damage to
    16". A Superior 2H Sword with Expertise: 7 + 1 + 4 = 12."""
    bladesinger = Created(race="Elf", classes=["Mage"], cp=2000, guild="Bladesingers")
    mystic = [f"Mystic Blade {n}" for n in range(5)]
    events = [
        bladesinger,
        *weapon_skill("2H Weapon", WeaponType.TWO_HANDED_SHARP, 3),
        *castings("Spellsword", *mystic),
    ]
    sword = WeaponItem(weapon="2H Sword", quality=Quality.SUPERIOR)
    [found] = sheet(replayer, engine, events, sword).weapons_with_castings
    normal, power = found.cases[:2]
    assert (normal.best_for, normal.damage.damage, normal.power) == (
        BestFor.NORMAL,
        16,
        [],
    )
    assert (power.best_for, power.damage.damage, power.power) == (
        BestFor.POWER,
        12,
        ["Mystic 4"],
    )


# Casting level bonuses ---------------------------------------------------------------


def animal_druid(claws: str) -> Created:
    """A Wildcat Druid (no Strength bonus) from creation, saying whether their animal
    has claws (R178)."""
    return Created(
        race="Elf",
        classes=["Priest"],
        cp=2000,
        path="Nature",
        guild="Druids",
        guild_subtype="Animal",
        guild_choices={"druid_animal": ["Wildcat"], "druid_claws": [claws]},
    )


CLAW_HAND = castings("Animal", "Claw Hand 3", "Claw Hand 6")


def test_a_clawed_animal_druid_s_claw_hand(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Druids page, "Animal": "If cast on an Animal Druid whose chosen animal has claws
    then Claw Hand does <n+1> points of Normal damage per hit": Claw Hand 6 does 7, and
    down-cast to Claw Hand 3, 4."""
    events = [animal_druid("Has claws"), *CLAW_HAND]
    [claws] = sheet(replayer, engine, events).weapons_with_castings
    found = [(c.damage.damage, c.castings) for c in claws.cases]
    assert found == [
        (7, ["Claw Hand 6 (+1)"]),
        (4, ["Claw Hand 6 as Claw Hand 3 (+1)"]),
    ]


def test_claw_hand_without_claws(replayer: Replayer, engine: CostEngine) -> None:
    """An Animal Druid whose animal has no claws gets no bonus: Claw Hand 6 does 6."""
    events = [animal_druid("No claws"), *CLAW_HAND]
    [claws] = sheet(replayer, engine, events).weapons_with_castings
    assert claws.cases[0].damage.damage == 6


def test_a_tower_mage_s_specialised_chain(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Towers page: "a Fire Mage who has specialised in Flame Blade can cast a Flame
    Blade 0 as a Flame Blade 1": Flame Blade 4 is cast as 5."""
    mage = Created(race="Human", classes=["Mage"], cp=500, guild="Towers")
    flame = [f"Flame Blade {n}" for n in range(5)]
    chain = ChoiceValue(casting_list="Fire", chain="Flame Blade")
    events = [
        mage,
        *castings("Fire", *flame),
        MakeChoice(choice="towers_specialised_chain", value=chain),
    ]
    dagger = WeaponItem(weapon="1H Dagger")
    [found] = sheet(replayer, engine, events, dagger).weapons_with_castings
    first = found.cases[0]
    assert (first.power, first.castings) == (["Fire 5"], ["Flame Blade 4 (+1)"])
