"""Magic items' Permanent castings (549): "always active", on the plain sheet and in
every what-if row (R237); on the item holding them (its Target: a weapon, a piece of
armour, a shield) or on its user (a worn item, or a casting on a person)."""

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
from tl_character_creator.character.abilities import CharacterSheet
from tl_character_creator.character.armour import LocationArmour
from tl_character_creator.character.inventory import (
    ArmourItem,
    Item,
    ItemCasting,
    ShieldItem,
    WeaponItem,
    WornItem,
)
from tl_character_creator.engine import (
    CastingPurchase,
    CostEngine,
    SkillPurchase,
    WeaponDetail,
)
from tl_character_creator.rules import DataSet, load_curation
from tl_character_creator.rules.equipment import BodyLocation, ItemUse
from tl_character_creator.rules.weapons import WeaponType


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    """The cost engine with the curated effects."""
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(engine: CostEngine) -> Replayer:
    """A replayer with that engine."""
    return Replayer(engine)


WARRIOR = Created(race="Human", classes=["Warrior"], cp=1000)
SWORD_SKILL = Buy(
    purchase=SkillPurchase(
        skill="1H Weapon Proficiency",
        detail=WeaponDetail(type=WeaponType.ONE_HANDED_SHARP),
    )
)
CHAIN_SKILL = Buy(purchase=SkillPurchase(skill="Chain Proficiency"))


def permanent(casting_list: str, entry: str) -> list[ItemCasting]:
    """One Permanent casting."""
    return [ItemCasting(casting_list=casting_list, entry=entry, use=ItemUse.PERMANENT)]


def sheet(
    replayer: Replayer, engine: CostEngine, items: Sequence[Item], *events: Event
) -> CharacterSheet:
    """The sheet of a Warrior with this inventory."""
    character = Character(name="Test", events=[WARRIOR, *events], inventory=list(items))
    return character_sheet(replayer.replay(character).state, engine)


def chest(locations: list[LocationArmour]) -> LocationArmour:
    """The chest's armour."""
    [found] = [loc for loc in locations if loc.location is BodyLocation.CHEST]
    return found


def test_a_permanent_flame_blade_on_its_sword(
    replayer: Replayer, engine: CostEngine
) -> None:
    """549: "G'Mord finds a Sword with a Permanent Flame Blade 4 ... he gains the
    benefit of the effect immediately when he uses the weapon": on the plain sheet,
    Fire 4 with that sword, not with another."""
    flaming = WeaponItem(weapon="1H Sword", castings=permanent("Fire", "Flame Blade 4"))
    plain = WeaponItem(weapon="1H Sword", name="Spare")
    found = sheet(replayer, engine, [flaming, plain], SWORD_SKILL)
    calls = [[call.label() for call in damage.power] for damage in found.weapons]
    assert calls == [["Fire 4"], []]
    assert found.weapons_with_castings == []  # nothing beyond the plain sheet


def test_a_ring_on_its_wearer(replayer: Replayer, engine: CostEngine) -> None:
    """549: "a Ring of Dexterity 2": its user's Dexterity, on the plain sheet."""
    ring = WornItem(
        name="Ring of Dexterity 2", castings=permanent("Life", "Dexterity 2")
    )
    found = sheet(replayer, engine, [ring])
    assert found.armour.dexterity == 2
    assert found.armour_with_castings == []


def test_a_ring_of_iron_skin(replayer: Replayer, engine: CostEngine) -> None:
    """A Permanent Iron Skin 4 on a ring: Normal armour 4 on the plain sheet."""
    ring = WornItem(
        name="Ring of Iron Skin", castings=permanent("Earth", "Iron Skin 4")
    )
    found = sheet(replayer, engine, [ring])
    assert chest(found.armour.locations).normal == 4


def test_a_strengthened_piece_alone(replayer: Replayer, engine: CostEngine) -> None:
    """A chain shirt with a Permanent Strengthen 2 (Target: Object): +2 on that piece
    only; the leather leggings don't get it."""
    shirt = ArmourItem(
        armour="Chain",
        locations=[BodyLocation.CHEST],
        castings=permanent("Order", "Strengthen 2"),
    )
    legs = ArmourItem(armour="Leather", locations=[BodyLocation.LEFT_LEG])
    found = sheet(replayer, engine, [shirt, legs], CHAIN_SKILL)
    [layer] = chest(found.armour.locations).layers
    assert layer.protection == 4 + 2
    [leg] = [loc for loc in found.armour.locations if loc.location == "Left Leg"]
    assert leg.normal == 1  # Leather 2, halved without skill


def test_a_strengthened_shield(replayer: Replayer, engine: CostEngine) -> None:
    """A shield with a Permanent Strengthen 2: its Breakage Value +2 (R202)."""
    shield = ShieldItem(area=3, castings=permanent("Order", "Strengthen 2"))
    found = sheet(
        replayer,
        engine,
        [shield],
        Buy(purchase=SkillPurchase(skill="Small Shield Proficiency")),
    )
    [breakage] = found.shields
    assert breakage.breakage == 12 + 2


def test_permanent_castings_in_every_what_if_row(
    replayer: Replayer, engine: CostEngine
) -> None:
    """With a casting of the character's own (Toughness 2 for 15 minutes), the
    ring's Dexterity is in every row: it's always active."""
    ring = WornItem(
        name="Ring of Dexterity 2", castings=permanent("Life", "Dexterity 2")
    )
    priest = Created(race="Human", classes=["Priest"], cp=1000, path="Order")
    toughness = [
        Buy(purchase=CastingPurchase(casting_list="Order", entry=f"Toughness {n}"))
        for n in (1, 2)
    ]
    character = Character(name="Test", events=[priest, *toughness], inventory=[ring])
    found = character_sheet(replayer.replay(character).state, engine)
    assert found.armour_with_castings
    assert all(case.armour.dexterity == 2 for case in found.armour_with_castings)


def activated(use: ItemUse, entry: str, charges: int = 0) -> list[ItemCasting]:
    """One casting to activate, on the Fire list."""
    return [ItemCasting(casting_list="Fire", entry=entry, use=use, charges=charges)]


def test_a_daily_item_at_full_strength_only(
    replayer: Replayer, engine: CostEngine
) -> None:
    """549: "Physara can ONLY cast this as a Fire Skin 4 once per day": offered at 15
    minutes, Power 4, never down-cast; not on the plain sheet."""
    amulet = WornItem(
        name="Amulet of Fire Skin", castings=activated(ItemUse.DAILY, "Fire Skin 4")
    )
    found = sheet(replayer, engine, [amulet])
    assert found.armour.locations[0].power == 0
    [case] = found.armour_with_castings
    assert (case.duration, case.castings) == (
        "15 minutes",
        ["Fire Skin 4 (Daily, Amulet of Fire Skin)"],
    )
    assert case.armour.locations[0].power == 4


def test_a_charged_item_needs_a_charge(replayer: Replayer, engine: CostEngine) -> None:
    """549: "When used, the item loses one of its charges": with none left, it isn't
    offered."""
    spent = WornItem(
        name="Spent amulet", castings=activated(ItemUse.CHARGED, "Fire Skin 4")
    )
    assert sheet(replayer, engine, [spent]).armour_with_castings == []
    charged = WornItem(
        name="Amulet", castings=activated(ItemUse.CHARGED, "Fire Skin 4", charges=3)
    )
    assert sheet(replayer, engine, [charged]).armour_with_castings != []


def test_a_single_use_flame_blade_on_its_sword(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A sword holding a Single Use Flame Blade 4: Fire 4 on that sword, in the
    what-if at 15 minutes only."""
    sword = WeaponItem(
        weapon="1H Sword", castings=activated(ItemUse.SINGLE_USE, "Flame Blade 4")
    )
    found = sheet(replayer, engine, [sword], SWORD_SKILL)
    assert [d.power for d in found.weapons] == [[]]
    [weapon] = found.weapons_with_castings
    [case] = weapon.cases
    assert case.duration == "15 minutes"
    assert [call.label() for call in case.power] == ["Fire 4"]


def casters(
    replayer: Replayer,
    engine: CostEngine,
    created: Created,
    items: Sequence[Item],
    *events: Event,
) -> CharacterSheet:
    """The sheet of a caster with this inventory."""
    character = Character(name="Test", events=[created, *events], inventory=list(items))
    return character_sheet(replayer.replay(character).state, engine)


def chain(casting_list: str, *entries: str) -> list[Buy]:
    """Castings bought in order."""
    return [
        Buy(purchase=CastingPurchase(casting_list=casting_list, entry=entry))
        for entry in entries
    ]


MAGE = Created(race="Human", classes=["Mage"], cp=2000)
DAGGER_SKILL = Buy(
    purchase=SkillPurchase(
        skill="Dagger Proficiency", detail=WeaponDetail(type=WeaponType.DAGGER)
    )
)
FLAMING_DAGGER = WeaponItem(
    weapon="1H Dagger", castings=permanent("Fire", "Flame Blade 4")
)


def test_cedrics_bless_displaces_his_maces(
    replayer: Replayer, engine: CostEngine
) -> None:
    """797, Stacking Weapon Spells/Miracles: "Cedric ... has a mace with a permanent
    Bless 1. If he casts Bless 3 on it, for 15 minutes the Bless 1 is displaced": the
    cast Bless's Holy call alone, not both."""
    cedric = Created(race="Human", classes=["Priest"], cp=2000, path="Life")
    mace = WeaponItem(weapon="1H Mace", castings=permanent("Life", "Bless 1"))
    blunt = WeaponDetail(type=WeaponType.ONE_HANDED_BLUNT)
    skill = Buy(purchase=SkillPurchase(skill="1H Weapon Proficiency", detail=blunt))
    blesses = chain("Life", "Bless 1", "Bless 2", "Bless 3")
    found = casters(replayer, engine, cedric, [mace], skill, *blesses)
    assert [[c.call for c in d.power] for d in found.weapons] == [["Holy"]]
    assert [c.amount for c in found.weapons[0].power] == [1]
    [weapon] = found.weapons_with_castings
    rows = [(c.duration, [p.amount for p in c.power]) for c in weapon.cases]
    assert rows == [("15 minutes", [3]), ("1 hour", [2])]  # 4 hours: no better


def test_another_school_bounces_off_a_permanent_casting(
    replayer: Replayer, engine: CostEngine
) -> None:
    """797: "Any spell from a different School will bounce": a dagger's Permanent
    Flame Blade 4 is always on, so the Mage's own Ice Blade (Water) can't be added;
    and their own Flame Blade 2 would displace the stronger one, so no row."""
    ice = chain("Water", "Ice Blade 1", "Ice Blade 2")
    found = casters(replayer, engine, MAGE, [FLAMING_DAGGER], DAGGER_SKILL, *ice)
    assert [[c.label() for c in d.power] for d in found.weapons] == [["Fire 4"]]
    assert found.weapons_with_castings == []
    flame = chain("Fire", "Flame Blade 1", "Flame Blade 2")
    found = casters(replayer, engine, MAGE, [FLAMING_DAGGER], DAGGER_SKILL, *flame)
    assert found.weapons_with_castings == []


def test_a_defensive_spell_bounces_off_a_permanent_one(
    replayer: Replayer, engine: CostEngine
) -> None:
    """797, Stacking Defensive: a ring's Permanent Iron Skin 4 (Earth) is always on,
    so the Mage's own Fire Skin (Fire) bounces: no row."""
    ring = WornItem(
        name="Ring of Iron Skin", castings=permanent("Earth", "Iron Skin 4")
    )
    fire_skin = chain("Fire", "Fire Skin 1", "Fire Skin 2", "Fire Skin 3")
    found = casters(replayer, engine, MAGE, [ring], *fire_skin)
    assert chest(found.armour.locations).normal == 4
    assert found.armour_with_castings == []


def test_a_ring_cant_hold_a_permanent_flame_blade(
    replayer: Replayer, engine: CostEngine
) -> None:
    """72, Permanent: "Effects that target an item must be embedded in an appropriate
    item and effect the item, thus a permanent Ice Blade cannot be embedded in an
    item that is not a weapon": a ring's Permanent Flame Blade is a problem and gives
    no weapon anything; a ring's Permanent Strengthen (Target: Object) strengthens
    the ring, not the character's sword, armour or shield."""
    flame = WornItem(name="Ring of Fire", castings=permanent("Fire", "Flame Blade 4"))
    strong = WornItem(
        name="Ring of Strength", castings=permanent("Order", "Strengthen 2")
    )
    sword = WeaponItem(weapon="1H Sword")
    shirt = ArmourItem(armour="Chain", locations=[BodyLocation.CHEST])
    shield = ShieldItem(area=3)
    small = Buy(purchase=SkillPurchase(skill="Small Shield Proficiency"))
    items = [flame, strong, sword, shirt, shield]
    found = sheet(replayer, engine, items, SWORD_SKILL, CHAIN_SKILL, small)
    assert found.equipment.problems == [
        "Ring of Fire: a Permanent Flame Blade 4 can't be embedded in it "
        "(Target: Weapon; Creating Items)"
    ]
    assert [(d.damage, d.power) for d in found.weapons] == [(4, [])]
    assert chest(found.armour.locations).normal == 4
    assert [s.breakage for s in found.shields] == [12]
    assert found.weapons_with_castings == []
