"""What the character owns now: weapons, armour and shields, each with its kind and
quality. Saved with the character, not as timeline events: the sheet shows
what the character has today."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field

from ..rules.equipment import BodyLocation, Material, Quality, WeaponKind
from ..rules.frozen import FrozenModel


class ItemKind(StrEnum):
    """What an inventory item is: the `kind` field in saved data."""

    WEAPON = "weapon"
    ARMOUR = "armour"
    SHIELD = "shield"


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

    def label(self) -> str:
        """The shield as shown: "Superior shield (5 sq ft)", or its name."""
        quality = "" if self.quality is Quality.STANDARD else f"{self.quality} "
        kind = f"{quality}shield ({self.area:g} sq ft)"
        return f"{self.name} ({kind})" if self.name else kind[0].upper() + kind[1:]


Item = Annotated[WeaponItem | ArmourItem | ShieldItem, Field(discriminator="kind")]
"""Anything the inventory holds."""
