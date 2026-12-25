"""Equipment as the rules describe it (The System page): weapon kinds with their base
damage, and the bonus each quality of weapon, shield or armour gives.

A weapon kind is a row of the "Normal Damage" table ("1H Sword", 4, Metal, Sharp),
with the weapon types whose skills use it (Skills page: "1H Weapon (Sharp)
Proficiency allows a character to do 4 points of damage ... with all one handed
swords, axes, and other sharp weaponry - with the exception of daggers") and the
damage each level of Strength adds with it.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from .weapons import WeaponType


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Quality(StrEnum):
    """How well an item is made ("Master" on The System page is "Masterwork"
    elsewhere)."""

    STANDARD = "Standard"
    SUPERIOR = "Superior"
    MASTERWORK = "Masterwork"
    LEGENDARY = "Legendary"


class DamageType(StrEnum):
    """The Normal damage a weapon causes."""

    SHARP = "Sharp"
    BLUNT = "Blunt"


class WeaponCategory(StrEnum):
    """The Normal Damage table's sections."""

    MELEE = "Melee"
    MISSILE = "Missile"
    THROWN = "Thrown"


class StrengthClass(StrEnum):
    """The rows of the Skills page's Strength table: how a weapon takes Strength."""

    ONE_HANDED = "1H Weapon"
    TWO_HANDED = "2H Weapon"
    CLAWS = "Claws"
    FIST = "Fist"


class DamageMode(_Model):
    """One way a weapon does damage: its base and type (a 2H Spear does 7 Sharp with
    the head, 6 Blunt with the haft)."""

    damage: int = Field(ge=0)
    damage_type: DamageType


class WeaponKind(_Model):
    """A row of the Normal Damage table."""

    name: str
    category: WeaponCategory
    modes: list[DamageMode] = Field(min_length=1)
    material: str | None = None
    weapon_types: list[WeaponType] = Field(min_length=1)
    """The weapon types whose skills it's used with (a Staff: Staff or 2H Polearm)."""
    strength_class: StrengthClass
    """Its row of the Strength table (thrown weapons as 1H, missile weapons by their
    size: R167)."""
    soft: bool = False
    """Its damage is "Soft" (fists): no bruising damage."""
    characteristics: str | None = None


class QualityBonuses(_Model):
    """What each quality adds (The System page's quality tables): Normal damage to a
    weapon, Normal protection to armour, breakage to a shield."""

    weapon: dict[Quality, int]
    armour: dict[Quality, int]
    shield: dict[Quality, int]
