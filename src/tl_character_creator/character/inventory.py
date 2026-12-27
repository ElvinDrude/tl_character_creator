"""What the character owns now: weapons, armour and shields, each with its kind and
quality, and items worn for their castings; any of them may hold spells and miracles.
Saved with the character, not as timeline events: the sheet shows what the character
has today."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, model_validator

from ..rules.equipment import BodyLocation, ItemUse, Material, Quality, WeaponKind
from ..rules.frozen import FrozenModel


class ItemKind(StrEnum):
    """What an inventory item is: the `kind` field in saved data."""

    WEAPON = "weapon"
    ARMOUR = "armour"
    SHIELD = "shield"
    WORN = "worn"
    """Worn or carried for its castings (e.g. a ring, an amulet)."""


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


class WeaponItem(FrozenModel):
    """A weapon the character owns: a kind of the Normal Damage table ("1H Sword"),
    maybe named ("Uklor's Revenge")."""

    kind: Literal[ItemKind.WEAPON] = ItemKind.WEAPON
    weapon: str
    """The weapon kind, as the Normal Damage table names it."""
    name: str | None = None
    quality: Quality = Quality.STANDARD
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
    castings: list[ItemCasting] = Field(default_factory=list[ItemCasting])
    """Spells and miracles it holds."""

    def made_of(self, kind: WeaponKind) -> Material:
        """What it's made of: its own material, or its kind's default."""
        return kind.material if self.material is Material.DEFAULT else self.material

    def label(self) -> str:
        """The item as shown: "Superior 1H Sword", or its name with its kind."""
        quality = "" if self.quality is Quality.STANDARD else f"{self.quality} "
        default = self.material is Material.DEFAULT
        material = "" if default else f"{self.material} "
        kind = f"{quality}{material}{self.weapon}"
        return f"{self.name} ({kind})" if self.name else kind


class ArmourItem(FrozenModel):
    """A piece of armour the character owns: a kind of the armour table ("Chain"),
    covering some body locations (a Chain shirt: Chest and both arms). Its quality's
    bonus is split between "Improved Normal protection", "Reduced Dexterity Penalty"
    and "Reduced Casting Penalty" (The System page, "Armour Quality"): what isn't
    spent lowering a penalty raises its protection."""

    kind: Literal[ItemKind.ARMOUR] = ItemKind.ARMOUR
    armour: str
    """The armour kind, as the armour table names it."""
    name: str | None = None
    quality: Quality = Quality.STANDARD
    locations: list[BodyLocation] = Field(min_length=1)
    lower_dexterity_penalty: int = Field(default=0, ge=0)
    """Quality bonus spent lowering the Dexterity Penalty (per location)."""
    lower_casting_penalty: int = Field(default=0, ge=0)
    """Quality bonus spent lowering the Casting Penalty (per location)."""
    castings: list[ItemCasting] = Field(default_factory=list[ItemCasting])
    """Spells and miracles it holds."""

    def label(self) -> str:
        """The piece as shown: "Superior Chain (Chest, Left Arm, Right Arm)", or its
        name with its kind."""
        quality = "" if self.quality is Quality.STANDARD else f"{self.quality} "
        kind = f"{quality}{self.armour}"
        where = ", ".join(self.locations)
        return f"{self.name} ({kind}: {where})" if self.name else f"{kind} ({where})"


class ShieldItem(FrozenModel):
    """A shield the character owns, by its surface area (its size, Small or Large,
    follows from it: R205)."""

    kind: Literal[ItemKind.SHIELD] = ItemKind.SHIELD
    area: float = Field(gt=0)
    """Its surface area in square feet."""
    name: str | None = None
    quality: Quality = Quality.STANDARD
    castings: list[ItemCasting] = Field(default_factory=list[ItemCasting])
    """Spells and miracles it holds."""

    def label(self) -> str:
        """The shield as shown: "Superior shield (5 sq ft)", or its name."""
        quality = "" if self.quality is Quality.STANDARD else f"{self.quality} "
        kind = f"{quality}shield ({self.area:g} sq ft)"
        return f"{self.name} ({kind})" if self.name else kind[0].upper() + kind[1:]


class WornItem(FrozenModel):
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
