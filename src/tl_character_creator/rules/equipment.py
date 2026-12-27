"""Equipment as the rules describe it (The System page): weapon kinds with their base
damage, armour kinds with their base protection, the body locations armour covers, and
the bonus each quality of weapon, shield or armour gives.

A weapon kind is a row of the "Normal Damage" table ("1H Sword", 4, Metal, Sharp),
with the weapon types whose skills use it (Skills page: "1H Weapon (Sharp)
Proficiency allows a character to do 4 points of damage ... with all one handed
swords, axes, and other sharp weaponry - with the exception of daggers") and the
damage each level of Strength adds with it.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field, field_validator

from .frozen import FrozenModel
from .skill_names import SkillChain
from .weapons import WeaponType

ARMOUR_LAYERS = 2
"""At most two layers of armour on a body location ("You cannot wear more than 2
layers!", The System); an armour skill may be bought twice, for two layers of the
same armour (R22)."""


class Quality(StrEnum):
    """How well an item is made ("Master" on The System page is "Masterwork"
    elsewhere)."""

    STANDARD = "Standard"
    SUPERIOR = "Superior"
    MASTERWORK = "Masterwork"
    LEGENDARY = "Legendary"


class Material(StrEnum):
    """What a weapon is made of: its kind's, from the Normal Damage table's Material
    column ("the default material that the weapon is constructed from"), or an item's
    own when it's different, e.g. a rare metal (The System page, "Weapon Material":
    "Silver | Does Through damage to Were-creatures", Cold Iron likewise to Fae) or a
    sword made of bone (R226)."""

    DEFAULT = "Default"
    """An item made of its kind's default material (never a kind's own)."""
    METAL = "Metal"
    SILVER = "Silver"
    COLD_IRON = "Cold Iron"
    WOOD = "Wood"
    BONE = "Bone"
    STONE = "Stone"
    BODY = "Body"
    """Fists and claws (the table's Material is blank)."""

    @property
    def metal(self) -> bool:
        """Whether it's a metal (Silver and Cold Iron are; an item's `DEFAULT` isn't
        known until `WeaponItem.made_of` resolves it)."""
        return self in (Material.SILVER, Material.COLD_IRON, Material.METAL)


class ItemUse(StrEnum):
    """How a spell or miracle held in an item is used (Items page, "Activating
    Items")."""

    PERMANENT = "Permanent"
    """ "Always active (and cannot be turned off), with the spell/miracle either
    affecting the item or its user"."""
    DAILY = "Daily"
    """Activated, then "it cannot be used again until it recharges at dawn"."""
    CHARGED = "Charged"
    """Activated, then "the item loses one of its charges"."""
    SINGLE_USE = "Single Use"
    """Activated once."""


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


class DamageMode(FrozenModel):
    """One way a weapon does damage: its base and type (a 2H Spear does 7 Sharp with
    the head, 6 Blunt with the haft)."""

    damage: int = Field(ge=0)
    damage_type: DamageType


class WeaponKind(FrozenModel):
    """A row of the Normal Damage table."""

    name: str
    category: WeaponCategory
    modes: list[DamageMode] = Field(min_length=1)
    material: Material
    """What it's made of: the table's Material, with a metal head on a wooden haft
    ("Head: Metal, Haft: Wood") as metal (R226)."""
    weapon_types: list[WeaponType] = Field(min_length=1)
    """The weapon types whose skills it's used with (a Staff: Staff or 2H Polearm)."""
    strength_class: StrengthClass
    """Its row of the Strength table (thrown weapons as 1H, missile weapons by their
    size: R167)."""
    soft: bool = False
    """Its damage is "Soft" (fists): no bruising damage."""
    characteristics: str | None = None

    @field_validator("material")
    @classmethod
    def _own_material(cls, material: Material) -> Material:
        """A kind's material is the default, so it can't be `Material.DEFAULT`."""
        if material is Material.DEFAULT:
            raise ValueError("a weapon kind's material is its own, not DEFAULT")

        return material


class ShieldSize(StrEnum):
    """A shield's size, which its skills are bought for ("Small Shield
    Proficiency")."""

    SMALL = "Small"
    LARGE = "Large"

    @property
    def chain(self) -> SkillChain:
        """The skill chain for shields of this size ("Small Shield")."""
        return SkillChain(f"{self} Shield")


class BodyLocation(StrEnum):
    """The six body locations (The System page, "Life Points, Body Points and Taking
    Damage")."""

    HEAD = "Head"
    RIGHT_ARM = "Right Arm"
    LEFT_ARM = "Left Arm"
    CHEST = "Chest"
    LEFT_LEG = "Left Leg"
    RIGHT_LEG = "Right Leg"


class ArmourGroup(StrEnum):
    """The armour table's Type column."""

    LIGHT = "Light"
    HEAVY = "Heavy"


class CoverageDR(FrozenModel):
    """Damage reduction for covering enough body locations with one material: "If 4/6
    of your body locations are covered by Troll Skin then you gain the benefit of 1
    point of DR 1 [Power]"."""

    material: str
    locations: int = Field(ge=1)
    amount: int = Field(ge=1)
    against: str
    """The damage type it reduces ("Power")."""


class ArmourKind(FrozenModel):
    """A row of the armour table: Chain, 4 Normal protection, the Chain skill."""

    name: str
    group: ArmourGroup
    normal: int = Field(ge=0)
    skill: str
    """The armour skill chain bought for it: the table's Skill column as the race tables
    name it (Fur and Leather are "Furs/Leather": R21; Scale is Banded: R165)."""
    coverage_dr: CoverageDR | None = None
    characteristics: str | None = None

    @property
    def metal(self) -> bool:
        """Metal armour, for the Casting Penalty: Heavy armour (R187)."""
        return self.group is ArmourGroup.HEAVY


class QualityBonuses(FrozenModel):
    """What each quality adds (The System page's quality tables): Normal damage to a
    weapon, Normal protection to armour, breakage to a shield."""

    weapon: dict[Quality, int]
    armour: dict[Quality, int]
    shield: dict[Quality, int]
