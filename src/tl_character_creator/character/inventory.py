"""What the character owns now: weapons, armour and shields, each with its kind and
quality, and items worn for their castings; any of them may hold spells and miracles.
Saved with the character, not as timeline events: the sheet shows what the character
has today."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal, NamedTuple

from pydantic import Field, model_validator

from ..rules.castings import CastingLine, CastingList
from ..rules.dataset import DataSet
from ..rules.equipment import BodyLocation, ItemUse, Material, Quality, WeaponKind
from ..rules.frozen import FrozenModel
from .findings import CharacterCheck


class ItemKind(StrEnum):
    """What an inventory item is: the `kind` field in saved data."""

    WEAPON = "weapon"
    ARMOUR = "armour"
    SHIELD = "shield"
    WORN = "worn"
    """Worn or carried for its castings (e.g. a ring, an amulet)."""


class Acts(StrEnum):
    """Where an item's casting acts."""

    ITEM = "item"
    """On the item holding it (e.g. a sword's Flame Blade, a ring's Strengthen on the
    ring)."""
    USER = "user"
    """On whoever holds or wears it, or (one to activate) cast where they choose."""
    NOWHERE = "nowhere"
    """Nowhere: it can't be embedded in that item (e.g. a ring's Permanent Flame
    Blade)."""


def where_it_acts(item: Item, target: str | None, use: ItemUse) -> Acts:
    """Where a casting in an item acts, by its description's Target. A Permanent one
    (Creating Items, "Permanent"): "Embedded effects that target a character effect
    the wearer/holder of the item. Effects that target an item must be embedded in an
    appropriate item and effect the item, thus a permanent Ice Blade cannot be
    embedded in an item that is not a weapon." One to activate acts on a weapon,
    armour or shield holding it if its Target isn't only a person, else wherever the
    user casts it (R236)."""
    words = (target or "").lower()
    if use is not ItemUse.PERMANENT:
        if isinstance(item, WornItem) or words.strip() in ("", "person"):
            return Acts.USER

        return Acts.ITEM

    if ("weapon" in words and isinstance(item, WeaponItem)) or "object" in words:
        return Acts.ITEM

    if "weapon" in words and "person" not in words:
        return Acts.NOWHERE

    return Acts.USER


class ItemCasting(FrozenModel):
    """A spell or miracle held in an item (Items page): the casting, and how it's
    used. Whether it acts on the item or its user is its description's Target (e.g.
    "a Sword with a Permanent Flame Blade 4"; "a Ring of Dexterity 2"). The character
    is taken to be attuned to every item (R235)."""

    casting_list: str
    entry: str
    """The casting's entry on its list ("Flame Blade 4")."""
    use: ItemUse
    charges: int = Field(default=0, ge=0)
    """Charges left, for a Charged casting ("When used, the item loses one of its
    charges")."""

    @model_validator(mode="after")
    def _charges_if_charged(self) -> ItemCasting:
        """Only a Charged casting has charges."""
        if self.charges and self.use is not ItemUse.CHARGED:
            raise ValueError(f"{self.entry}: only a Charged casting has charges")

        return self

    def label(self) -> str:
        """The casting as shown: "Permanent Flame Blade 4"."""
        return f"{self.use} {self.entry}"


class WeaponFocus(StrEnum):
    """Which focus skill a weapon is the character's for: Favoured Weapon is "a
    particular weapon (not weapon type)" (Skills page), and so is the Chosen Weapon it
    becomes (R212)."""

    FAVOURED = "favoured"
    CHOSEN = "chosen"
    """A Chosen Weapon, which is Favoured too."""


class _Approvable(FrozenModel):
    """What every item has: the warnings about it approved (by the Character Ref, or
    the player), as a timeline event has (`character.item_checks`)."""

    approved: list[CharacterCheck] = Field(default_factory=list[CharacterCheck])
    """Warnings approved for this item, by check (e.g. "armour_quality")."""


class _Equipment(_Approvable):
    """What a weapon, armour piece and shield share: a name if it has one (e.g.
    "Uklor's Revenge"), its quality, and the spells and miracles it holds."""

    name: str | None = None
    quality: Quality = Quality.STANDARD
    castings: list[ItemCasting] = Field(default_factory=list[ItemCasting])
    """Spells and miracles it holds."""

    def _quality(self) -> str:
        """Its quality as a label's prefix: "Superior ", or nothing if Standard."""
        return "" if self.quality is Quality.STANDARD else f"{self.quality} "


class WeaponItem(_Equipment):
    """A weapon the character owns: a kind of the Normal Damage table ("1H Sword")."""

    kind: Literal[ItemKind.WEAPON] = ItemKind.WEAPON
    weapon: str
    """The weapon kind, as the Normal Damage table names it."""
    material: Material = Material.DEFAULT
    """What it's made of, if not its kind's default material, e.g. Silver, or bone
    (R226)."""
    focus: WeaponFocus | None = None
    """The character's Favoured or Chosen Weapon, if it is one: only it gets the bonus
    (R212), with a purchase for its style."""
    dedicated: bool = False
    """The character's dedicated weapon (a Paladin's main weapon), which takes the
    dedication's quality and casting; only one ("The Paladin's main weapon is
    dedicated", Paladins)."""

    def made_of(self, kind: WeaponKind) -> Material:
        """What it's made of: its own material, or its kind's default."""
        return kind.material if self.material is Material.DEFAULT else self.material

    def label(self) -> str:
        """The item as shown: "Superior 1H Sword", or its name with its kind."""
        default = self.material is Material.DEFAULT
        material = "" if default else f"{self.material} "
        kind = f"{self._quality()}{material}{self.weapon}"
        return f"{self.name} ({kind})" if self.name else kind


class ArmourItem(_Equipment):
    """A piece of armour the character owns: a kind of the armour table ("Chain"),
    covering some body locations (a Chain shirt: Chest and both arms). Its quality's
    bonus is split between "Improved Normal protection", "Reduced Dexterity Penalty"
    and "Reduced Casting Penalty" (The System page, "Armour Quality"): what isn't
    spent lowering a penalty raises its protection."""

    kind: Literal[ItemKind.ARMOUR] = ItemKind.ARMOUR
    armour: str
    """The armour kind, as the armour table names it."""
    locations: list[BodyLocation] = Field(min_length=1)
    lower_dexterity_penalty: int = Field(default=0, ge=0)
    """Quality bonus spent lowering the Dexterity Penalty (per location)."""
    lower_casting_penalty: int = Field(default=0, ge=0)
    """Quality bonus spent lowering the Casting Penalty (per location)."""

    def label(self) -> str:
        """The piece as shown: "Superior Chain (Chest, Left Arm, Right Arm)", or its
        name with its kind."""
        kind = f"{self._quality()}{self.armour}"
        where = ", ".join(self.locations)
        return f"{self.name} ({kind}: {where})" if self.name else f"{kind} ({where})"

    def piece_label(self) -> str:
        """The piece without the locations it covers, as a location lists what it
        wears: "Superior Chain", or its name with its kind."""
        kind = f"{self._quality()}{self.armour}"
        return f"{self.name} ({kind})" if self.name else kind


class ShieldItem(_Equipment):
    """A shield the character owns, by its surface area (its size, Small or Large,
    follows from it: R205)."""

    kind: Literal[ItemKind.SHIELD] = ItemKind.SHIELD
    area: float = Field(gt=0)
    """Its surface area in square feet."""

    def label(self) -> str:
        """The shield as shown: "Superior shield (5 sq ft)", or its name."""
        kind = f"{self._quality()}shield ({self.area:g} sq ft)"
        return f"{self.name} ({kind})" if self.name else kind[0].upper() + kind[1:]


class WornItem(_Approvable):
    """Something worn or carried for the spells and miracles it holds, by name (e.g.
    "Ring of Dexterity 2", "Amulet of Drain Wounds 9")."""

    kind: Literal[ItemKind.WORN] = ItemKind.WORN
    name: str
    castings: list[ItemCasting] = Field(min_length=1)

    def label(self) -> str:
        """The item as shown: its name."""
        return self.name


Item = Annotated[
    WeaponItem | ArmourItem | ShieldItem | WornItem, Field(discriminator="kind")
]
"""Anything the inventory holds."""


class HeldCasting(NamedTuple):
    """An item's casting found in the rules data: its list, its line and place in
    it, and where it acts (`where_it_acts`)."""

    casting_list: CastingList
    line: CastingLine
    place: int
    """Its place in its line."""
    acts: Acts


def held_casting(item: Item, held: ItemCasting, dataset: DataSet) -> HeldCasting | None:
    """An item's casting in the rules data, and where it acts by its description's
    Target (None: the rules don't have its list or entry, a problem on the sheet)."""
    try:
        casting_list = dataset.casting_list(held.casting_list)
        line, index = casting_list.locate(held.entry)
    except KeyError:
        return None

    title = line.entries[index].description
    target = casting_list.description(title).target if title else None
    return HeldCasting(casting_list, line, index, where_it_acts(item, target, held.use))


def unknown_kind(item: Item, dataset: DataSet) -> str | None:
    """What an item names that the rules don't have (its weapon or armour kind), if
    anything: nothing can be worked out for it, so a saved typo is a problem on the
    sheet rather than stopping it."""
    try:
        if isinstance(item, WeaponItem):
            dataset.weapon(item.weapon)
        elif isinstance(item, ArmourItem):
            dataset.armour(item.armour)
    except KeyError as error:
        return str(error.args[0])

    return None
