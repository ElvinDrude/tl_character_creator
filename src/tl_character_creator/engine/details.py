"""What exactly a purchase is, beyond its race-table row and level (purchase identity,
`rules/PURCHASE_IDENTITY_DRAFT.md`).

One row often covers several things a character owns separately: "1H Weapon
Proficiency" is the 1H Sharp or the 1H Blunt chain, "Chain Proficiency" may be bought
again for a second layer, "Weapon Adept" is one use of an ability (Swift, Through, ...)
for a weapon type. The row and level price a purchase; its **detail** says which one
it is. Ownership, prerequisites and duplicate checks compare row, level and detail.

Which detail a row takes is fixed by the rules (`detail_kind`). Rows with only one
possible detail imply it (Dagger Proficiency is the Dagger type; an armour step with
no detail is the first layer), so it can be left out (`implied_detail`).
"""

from __future__ import annotations

from enum import StrEnum
from functools import cache
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from ..rules.names import MASTERY_STEPS, skill_base_name
from ..rules.skill_names import SkillName
from ..rules.weapons import ARMOUR_CHAINS, WEAPON_CHAINS, WeaponType, weapon_types


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


ADEPT_ROWS = (
    SkillName.WEAPON_ADEPT,
    SkillName.ARMOUR_ADEPT,
    SkillName.MAGIC_ADEPT,
    SkillName.MIRACLE_ADEPT,
)
"""The Adept skills: each purchase is one use of an ability."""

FAVOURED_ROWS = (SkillName.FAVOURED_WEAPON, SkillName.CHOSEN_WEAPON)

BACKGROUND_ROW = SkillName.BACKGROUND_SKILLS

TRAP_ROW = SkillName.CREATE_TRAP
"""Traps are bought with Create Trap at the trap's level."""

ARMOUR_LAYERS = 2
"""An armour skill may be bought twice, for two layers of the same armour (R22)."""


class DetailKind(StrEnum):
    """The kind of a purchase's detail: the `kind` field in saved data."""

    WEAPON = "weapon"
    ARMOUR = "armour"
    ARMOUR_PAIR = "armour_pair"
    ADEPT = "adept"
    FAVOURED = "favoured"
    BACKGROUND = "background"
    TRAP = "trap"


class WeaponDetail(_Model):
    """The weapon type of a weapon chain step or Subdue Proficiency."""

    kind: Literal[DetailKind.WEAPON] = DetailKind.WEAPON
    type: WeaponType


class ArmourDetail(_Model):
    """Which layer (copy) of an armour skill: layers aren't tied to body locations,
    so the label is only the player's note (R119)."""

    kind: Literal[DetailKind.ARMOUR] = DetailKind.ARMOUR
    layer: int = Field(default=1, ge=1, le=ARMOUR_LAYERS)
    label: str | None = None
    """A note shown on the sheet; not part of the identity."""


class ArmourPairDetail(_Model):
    """The two armours Enhanced Combination is learnt for; the same armour twice
    means both its layers (R120)."""

    kind: Literal[DetailKind.ARMOUR_PAIR] = DetailKind.ARMOUR_PAIR
    armours: tuple[str, str]


class AdeptDetail(_Model):
    """One use of an Adept ability, for a weapon type (Weapon Adept) or a spell /
    miracle chain (Magic / Miracle Adept); Armour Adepts need neither."""

    kind: Literal[DetailKind.ADEPT] = DetailKind.ADEPT
    ability: str
    type: WeaponType | None = None
    casting_list: str | None = None
    chain: str | None = None
    """The chain's name as in its first entry, e.g. "Fire Dart"."""


class FavouredDetail(_Model):
    """A Favoured / Chosen Weapon: a particular weapon and the style it's used in
    ("Uklor's Revenge", 1H Blunt). The style prices it; the name may be left out
    (a warning, R123)."""

    kind: Literal[DetailKind.FAVOURED] = DetailKind.FAVOURED
    type: WeaponType
    weapon: str | None = None


class BackgroundDetail(_Model):
    """A background skill's name (free text until the background tables are data:
    R124)."""

    kind: Literal[DetailKind.BACKGROUND] = DetailKind.BACKGROUND
    name: str


class TrapDetail(_Model):
    """Which trap a Create Trap purchase is for (an entry of the trap table, bought at
    its level): "Spike Trap 15"."""

    kind: Literal[DetailKind.TRAP] = DetailKind.TRAP
    trap: str


Detail = Annotated[
    WeaponDetail
    | ArmourDetail
    | ArmourPairDetail
    | AdeptDetail
    | FavouredDetail
    | BackgroundDetail
    | TrapDetail,
    Field(discriminator="kind"),
]
"""Any purchase detail, told apart by `kind`."""


@cache  # a pure function of a skill name (details are frozen)
def chain_and_step(skill: str) -> tuple[str, str] | None:
    """A chain step's chain and step: "1H Weapon Mastery" -> ("1H Weapon", "Mastery");
    None if the skill isn't a step. Longest step names first, so "Advanced Mastery"
    isn't read as an "Advanced" chain's Mastery."""
    base = skill_base_name(skill)
    for step in sorted(MASTERY_STEPS, key=len, reverse=True):
        if base.endswith(f" {step}"):
            return base.removesuffix(f" {step}"), step

    return None


def detail_kind(skill: str) -> DetailKind | None:
    """The detail a race-table row takes (None: none)."""
    base = skill_base_name(skill)
    step = chain_and_step(base)
    if base == SkillName.SUBDUE_PROFICIENCY or (step and weapon_types(step[0])):
        return DetailKind.WEAPON

    if step and step[0] in ARMOUR_CHAINS:
        return DetailKind.ARMOUR

    if base == SkillName.ENHANCED_COMBINATION:
        return DetailKind.ARMOUR_PAIR

    if base in ADEPT_ROWS:
        return DetailKind.ADEPT

    if base in FAVOURED_ROWS:
        return DetailKind.FAVOURED

    if base == BACKGROUND_ROW:
        return DetailKind.BACKGROUND

    if base == TRAP_ROW:
        return DetailKind.TRAP

    return None


@cache  # a pure function of a skill name (details are frozen)
def implied_detail(skill: str) -> Detail | None:
    """The detail a row implies when there's only one possible: a weapon chain with
    one weapon type, or an armour step's first layer (None: it must be given)."""
    step = chain_and_step(skill)
    if step is None:
        return None

    types = weapon_types(step[0])
    if len(types) == 1:
        return WeaponDetail(type=types[0])

    if step[0] in ARMOUR_CHAINS:
        return ArmourDetail()

    return None


def identity(detail: Detail | None) -> tuple[object, ...] | None:
    """What makes two details the same purchase (an armour layer's label doesn't)."""
    if detail is None:
        return None

    exclude = {"label"} if isinstance(detail, ArmourDetail) else set[str]()
    return tuple(sorted(detail.model_dump(exclude=exclude).items()))


def weapon_chain(detail: Detail | None) -> str | None:
    """The chain a weapon or Favoured detail's type is bought on."""
    if isinstance(detail, WeaponDetail | FavouredDetail):
        return WEAPON_CHAINS[detail.type]

    return None


def describe(detail: Detail) -> str:
    """A detail in words, for messages: "1H Sharp", "layer 2", "Through, 2H Polearm"."""
    if isinstance(detail, WeaponDetail):
        return detail.type.value

    if isinstance(detail, ArmourDetail):
        return f"layer {detail.layer}" + (f", {detail.label}" if detail.label else "")

    if isinstance(detail, ArmourPairDetail):
        return " & ".join(detail.armours)

    if isinstance(detail, AdeptDetail):
        subject = detail.type.value if detail.type else detail.chain
        return f"{detail.ability}, {subject}" if subject else detail.ability

    if isinstance(detail, FavouredDetail):
        return f"{detail.weapon}, {detail.type.value}" if detail.weapon else detail.type

    if isinstance(detail, TrapDetail):
        return detail.trap

    return detail.name
