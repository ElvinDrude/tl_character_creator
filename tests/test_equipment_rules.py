"""Guild requirements and vows on equipment, checked against the inventory: heavy
armour and large shields (R60), metal armour and studded leather (R225), metal weapons
(R226), the Vow of Poverty (R227)."""

from collections.abc import Sequence

import pytest
from pydantic import ValidationError

from tl_character_creator.character import (
    Buy,
    Character,
    Created,
    Event,
    GuildJoining,
    MakeChoice,
    Replay,
    Replayer,
    SpendFavour,
    character_sheet,
)
from tl_character_creator.character.equipment_rules import EquipmentCheck
from tl_character_creator.character.events import GiftOfWealth
from tl_character_creator.character.inventory import (
    ArmourItem,
    Item,
    ItemCasting,
    ShieldItem,
    WeaponItem,
    WornItem,
)
from tl_character_creator.engine import (
    Check,
    ChoiceValue,
    CostEngine,
    Severity,
    SkillPurchase,
)
from tl_character_creator.rules import DataSet, load_curation
from tl_character_creator.rules.equipment import (
    BodyLocation,
    ItemUse,
    Material,
    Quality,
)
from tl_character_creator.rules.favour import BoonKind


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    """The cost engine with the curated guild effects."""
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(engine: CostEngine) -> Replayer:
    """A replayer with that engine."""
    return Replayer(engine)


def member(guild: str, race: str = "Human", cp: int = 50) -> Created:
    """A new member of the guild."""
    return Created(
        race=race, classes=["Warrior"], cp=cp, joins=GuildJoining(guild=guild)
    )


def replay(
    replayer: Replayer,
    created: Created,
    items: Sequence[Item],
    *events: Event,
) -> Replay:
    """Replay a character with this inventory."""
    character = Character(name="Test", events=[created, *events], inventory=list(items))
    return replayer.replay(character)


def check(
    replayer: Replayer,
    engine: CostEngine,
    created: Created,
    items: Sequence[Item],
    *events: Event,
) -> EquipmentCheck:
    """The sheet's equipment check for a character with this inventory."""
    state = replay(replayer, created, items, *events).state
    return character_sheet(state, engine).equipment


def piece(armour: str, location: BodyLocation = BodyLocation.CHEST) -> ArmourItem:
    """An armour piece at one location (the chest by default)."""
    return ArmourItem(armour=armour, locations=[location])


def test_pathfinders_never_wear_heavy_armour_or_large_shields(
    replayer: Replayer, engine: CostEngine
) -> None:
    """518: Pathfinders "never wear heavy armour" and "never use any shield other than
    a small shield" (R60)."""
    chain, leather = piece("Chain"), piece("Leather")
    large, small = ShieldItem(area=5), ShieldItem(area=3)
    items = [chain, leather, large, small]
    found = check(replayer, engine, member("Pathfinders"), items)
    assert found.problems == [
        f'{chain.label()}: heavy armour (Pathfinders: "never wear heavy armour.")',
        f"{large.label()}: a large shield (Pathfinders: "
        '"never use any shield other than a small shield.")',
    ]
    assert found.notes == []


def test_no_guild_no_equipment_rules(replayer: Replayer, engine: CostEngine) -> None:
    """Without the guild, the same inventory breaks nothing."""
    warrior = Created(race="Human", classes=["Warrior"], cp=50)
    items = [piece("Chain"), ShieldItem(area=5), WeaponItem(weapon="1H Sword")]
    assert check(replayer, engine, warrior, items) == EquipmentCheck(
        problems=[], notes=[]
    )


def test_foresters_metal_armour_and_studded_leather(
    replayer: Replayer, engine: CostEngine
) -> None:
    """548: Foresters "not wear metal armour (this includes studded leather)": heavy
    armour is a problem; Reinforced Leather may be studded, so it's a note (R225)."""
    plate = piece("Plate")
    reinforced = piece("Reinforced Leather", BodyLocation.LEFT_ARM)
    items = [plate, reinforced, piece("Leather", BodyLocation.HEAD)]
    found = check(replayer, engine, member("Foresters"), items)
    [problem] = found.problems
    assert problem.startswith(f"{plate.label()}: metal armour (Foresters: ")
    [note] = found.notes
    assert note.startswith(f"{reinforced.label()}: barred if it's studded leather")


def test_druids_metal_weapons_by_material(
    replayer: Replayer, engine: CostEngine
) -> None:
    """488: Druids "not use ... any metal weapon": by the item's material, or its
    kind's in the Normal Damage table, a metal head on a wooden haft included (R226)."""
    sword, spear = WeaponItem(weapon="1H Sword"), WeaponItem(weapon="1H Spear")
    silver_staff = WeaponItem(weapon="2H Staff", material=Material.SILVER)
    fine = [
        WeaponItem(weapon="1H Club"),
        WeaponItem(weapon="1H Sword", material=Material.BONE),
        WeaponItem(weapon="Longbow"),
    ]
    druid = Created(
        race="Human",
        classes=["Priest"],
        cp=50,
        path="Nature",
        joins=GuildJoining(guild="Druids"),
    )
    found = check(replayer, engine, druid, [sword, spear, silver_staff, *fine])
    barred = [p.split(":")[0] for p in found.problems]
    assert barred == [sword.label(), spear.label(), silver_staff.label()]
    assert all("a metal weapon (Druids: " in p for p in found.problems)


def test_dark_druids_metal_armour_as_foresters(
    replayer: Replayer, engine: CostEngine
) -> None:
    """250: Dark Druids, like Druids and Foresters: heavy armour a problem, Reinforced
    Leather a note (R225)."""
    chain, reinforced = piece("Chain"), piece("Reinforced Troll Skin")
    dark = Created(
        race="Elf",
        classes=["Priest"],
        cp=50,
        path="Nature",
        joins=GuildJoining(guild="Dark Druids"),
    )
    found = check(replayer, engine, dark, [chain, reinforced])
    assert [p.split(":")[0] for p in found.problems] == [chain.label()]
    assert [n.split(":")[0] for n in found.notes] == [reinforced.label()]


def vow(option: str) -> MakeChoice:
    """The Paladin Weapon vow (Guild Rank 5)."""
    return MakeChoice(
        choice="paladin_weapon_vow", option=option, value=ChoiceValue(text=option)
    )


def test_vow_of_poverty_standard_quality(
    replayer: Replayer, engine: CostEngine
) -> None:
    """86: the Vow of Poverty: "use only mundane quality equipment (except their
    Paladin Weapon)": items above Standard quality are problems, the dedicated weapon
    apart (R227)."""
    shield = ShieldItem(area=3, quality=Quality.SUPERIOR)
    dedicated = WeaponItem(weapon="1H Sword", quality=Quality.SUPERIOR, dedicated=True)
    items = [shield, dedicated, piece("Chain")]
    paladin = member("Paladins")
    found = check(replayer, engine, paladin, items, vow("Vow of Poverty"))
    assert found.problems == [
        f"{shield.label()}: Superior quality (Paladins: Vow of Poverty)"
    ]
    own = check(replayer, engine, paladin, items, vow("Own vow"))
    assert own.problems == []


def test_vow_of_poverty_bars_gift_of_wealth(replayer: Replayer) -> None:
    """86: "They may not choose the 'Gift of Wealth' Kingdom Favour option": a
    warning (R227)."""
    paladin = member("Paladins", cp=200)
    gift = SpendFavour(boon=GiftOfWealth(item="Superior sword"))

    def warnings(option: str) -> list[str]:
        """The gift's warnings after this vow."""
        result = replay(replayer, paladin, [], vow(option), gift).results[2]
        return [f.message for f in result.findings if f.severity is Severity.WARNING]

    assert warnings("Vow of Poverty") == ["the Vow of Poverty bars Gift of Wealth"]
    assert warnings("Own vow") == []


def test_boon_labels() -> None:
    """The boons as the Kingdom Favour page names them."""
    assert BoonKind.GIFT_OF_WEALTH.label == "Gift of Wealth"
    assert BoonKind.RESTORATION_OF_THE_SPIRIT.label == "Restoration of the Spirit"


def test_an_items_material_or_its_kinds(data: DataSet) -> None:
    """A weapon is made of its own material, else its kind's default (R226)."""
    sword, club = data.weapon("1H Sword"), data.weapon("1H Club")
    assert WeaponItem(weapon="1H Sword").made_of(sword) is Material.METAL
    bone = WeaponItem(weapon="1H Sword", material=Material.BONE)
    assert bone.made_of(sword) is Material.BONE
    assert WeaponItem(weapon="1H Club").made_of(club) is Material.WOOD
    cold_iron = WeaponItem(weapon="1H Club", material=Material.COLD_IRON)
    assert cold_iron.made_of(club).metal


def test_weapon_kinds_materials(data: DataSet) -> None:
    """The Normal Damage table's Material: a metal head on a wooden haft is metal, two
    wooden parts are wood, and fists and claws are the body (R226)."""
    materials = {name: data.weapon(name).material for name in ("1H Axe", "Longbow")}
    assert materials == {"1H Axe": Material.METAL, "Longbow": Material.WOOD}
    assert data.weapon("Claws").material is Material.BODY
    assert all(w.material is not Material.DEFAULT for w in data.weapons)


def test_druids_warned_off_making_heavy_armour(replayer: Replayer) -> None:
    """488: Druids "not ... manufacturer any metal armour": Make Superior Heavy Armour
    warns, as for the Dark Druids."""
    druid = Created(
        race="Human",
        classes=["Priest"],
        cp=50,
        path="Nature",
        joins=GuildJoining(guild="Druids"),
    )
    make = Buy(purchase=SkillPurchase(skill="Make Superior Heavy Armour"))
    [result] = replay(replayer, druid, [], make).results[1:]
    assert Check.FORBIDDEN in {f.check for f in result.findings}


FLAME_BLADE = ItemCasting(
    casting_list="Fire", entry="Flame Blade 4", use=ItemUse.PERMANENT
)
"""549: "a Sword with a Permanent Flame Blade 4"."""

DEXTERITY_RING = WornItem(
    name="Ring of Dexterity 2",
    castings=[
        ItemCasting(casting_list="Life", entry="Dexterity 2", use=ItemUse.PERMANENT)
    ],
)
"""549: "a Ring of Dexterity 2"."""


def test_an_item_casting_and_a_worn_item() -> None:
    """Items hold castings, each with how it's used; only a Charged casting has
    charges. A worn item is named for what it holds (549: "a Ring of Dexterity 2")."""
    assert FLAME_BLADE.label() == "Permanent Flame Blade 4"
    charged = ItemCasting(
        casting_list="Death", entry="Drain Wounds 9", use=ItemUse.CHARGED, charges=3
    )
    assert charged.charges == 3
    with pytest.raises(ValidationError):
        ItemCasting(
            casting_list="Fire", entry="Fire Dart 1", use=ItemUse.DAILY, charges=1
        )

    ring = DEXTERITY_RING
    assert ring.label() == "Ring of Dexterity 2"
    with pytest.raises(ValidationError):
        WornItem(name="Plain ring", castings=[])


def test_item_castings_the_rules_dont_have(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A casting the list doesn't have is a problem on the sheet; a known one isn't."""
    typo = FLAME_BLADE.model_copy(update={"entry": "Flame Blade 44"})
    sword = WeaponItem(weapon="1H Sword", castings=[FLAME_BLADE])
    other = WeaponItem(weapon="1H Axe", castings=[typo])
    warrior = Created(race="Human", classes=["Warrior"], cp=50)
    found = check(replayer, engine, warrior, [sword, other])
    assert found.problems == ["1H Axe: Fire has no 'Flame Blade 44'"]


def test_item_kinds_the_rules_dont_have(replayer: Replayer, engine: CostEngine) -> None:
    """A weapon or armour kind the rules don't have is a problem on the sheet, and the
    item is left out of its combat values rather than stopping the sheet."""
    warrior = Created(race="Human", classes=["Warrior"], cp=50)
    sword = WeaponItem(weapon="1H Sword")
    items = [WeaponItem(weapon="Dagger"), piece("Plated"), sword]
    state = replay(replayer, warrior, items).state
    sheet = character_sheet(state, engine)
    assert sheet.equipment.problems == [
        "Dagger: no weapon kind 'Dagger'",
        "Plated (Chest): no armour kind 'Plated'",
    ]
    assert [w.item for w in sheet.weapons] == ["1H Sword"]
    assert [i.label() for i in state.inventory] == ["1H Sword"]


def test_a_dedicated_weapon_holds_no_castings(
    replayer: Replayer, engine: CostEngine
) -> None:
    """86: the dedicated weapon "can never be enchanted/consecrated to hold a
    spell/miracle"."""
    sword = WeaponItem(weapon="1H Sword", dedicated=True, castings=[FLAME_BLADE])
    found = check(replayer, engine, member("Paladins"), [sword])
    assert found.problems == [
        "1H Sword: a dedicated weapon can never hold a spell or miracle"
    ]


def test_vow_of_poverty_no_magic_items(replayer: Replayer, engine: CostEngine) -> None:
    """86: "mundane quality equipment": a Standard sword holding a casting, or a worn
    item, isn't mundane (R227)."""
    sword = WeaponItem(weapon="1H Sword", castings=[FLAME_BLADE])
    ring = DEXTERITY_RING
    paladin = member("Paladins")
    found = check(replayer, engine, paladin, [sword, ring], vow("Vow of Poverty"))
    assert found.problems == [
        "1H Sword: magic or miraculous (Paladins: Vow of Poverty)",
        "Ring of Dexterity 2: magic or miraculous (Paladins: Vow of Poverty)",
    ]
