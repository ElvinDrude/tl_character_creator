"""What the character owns now: weapons (armour and shields to come), each with its
kind, quality and material. Saved with the character, not as timeline events: the
sheet shows what the character has today."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict

from ..rules.equipment import Quality


class ItemKind(StrEnum):
    """What an inventory item is: the `kind` field in saved data."""

    WEAPON = "weapon"


class WeaponItem(BaseModel):
    """A weapon the character owns: a kind of the Normal Damage table ("1H Sword"),
    maybe named ("Uklor's Revenge")."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal[ItemKind.WEAPON] = ItemKind.WEAPON
    weapon: str
    """The weapon kind, as the Normal Damage table names it."""
    name: str | None = None
    quality: Quality = Quality.STANDARD
    material: str | None = None
    """A rare material, if it isn't the kind's usual one (Silver, Cold Iron)."""
    dedicated: bool = False
    """The character's dedicated weapon (a Paladin's main weapon), which takes the
    dedication's quality and casting; only one (R185)."""

    def label(self) -> str:
        """The item as shown: "Superior 1H Sword", or its name with its kind."""
        quality = "" if self.quality is Quality.STANDARD else f"{self.quality} "
        material = f"{self.material} " if self.material else ""
        kind = f"{quality}{material}{self.weapon}"
        return f"{self.name} ({kind})" if self.name else kind


Item = WeaponItem
"""Anything the inventory holds (armour and shields will join it)."""
