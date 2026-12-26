"""What castings do to a character's combat values, as data (M5b): parsed from the
casting descriptions into a draft (`rules/draft_casting_effects.py`), then reviewed
and kept in `data/curated/casting_effects.yaml`. Each entry quotes the description's
words, so a test notices when the page changes.

Amounts scale with the casting's number: Ice Blade 2 is <n> = 2 (`times` x n +
`plus`). The weapon effects (slice 1b):

- **Normal damage** (Blade Sharp, Bludgeon, Strengthen, Shillelagh): +n, "up to a
  maximum of the weapon's base damage" (Strengthen and Shillelagh: "the total damage
  provided from the weapon and this miracle cannot exceed double the base", the same
  thing). Blade Sharp and Bludgeon also raise the Strength limit (R162).
- **Power damage** (Ice / Flame / Chaos / Shadow / Sun / Mystic Blade, Bless, Unholy
  Strike, Shillelagh's other option): +n, called separately ("Ice 2").
- **Strength** (the Strength casting): levels of Strength by name (Double Strength: 2),
  not added to the skill's: the higher counts (R171).
- **Claws** (Claw Hand): the claws' base damage (R169).
"""

from __future__ import annotations

import re
from enum import StrEnum
from typing import TYPE_CHECKING, Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .equipment import DamageType

if TYPE_CHECKING:  # guild effects use these models, and the dataset loads guilds
    from .dataset import DataSet


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class CastingEffectType(StrEnum):
    """What a casting effect changes: the `type` field in curated data."""

    NORMAL_DAMAGE = "normal_damage"
    POWER_DAMAGE = "power_damage"
    STRENGTH = "strength"
    CLAWS = "claws"


class _Scaled(_Model):
    """An amount scaling with the casting's number: `times` x n + `plus`."""

    times: int = 1
    plus: int = 0

    def amount(self, n: int) -> int:
        """The amount for a casting numbered n (Ice Blade 2: n = 2)."""
        return self.times * n + self.plus


class NormalDamage(_Scaled):
    """+n Normal damage to a weapon, at most the weapon's base (with its quality:
    R163; not Favoured / Chosen Weapon's bonus)."""

    type: Literal[CastingEffectType.NORMAL_DAMAGE] = CastingEffectType.NORMAL_DAMAGE
    damage_type: DamageType | None = None
    """Only weapons doing this damage (Blade Sharp: bladed; Bludgeon: bludgeoning)."""
    non_metal: bool = False
    """Only non-metal weapons (Shillelagh)."""
    raises_strength_limit: bool = False
    """"The enhancement from this spell increases the amount of Strength that can be
    added to the damage" (Blade Sharp, Bludgeon: R162)."""


class PowerDamage(_Scaled):
    """+n Power damage on a weapon, called separately ("Ice 2")."""

    type: Literal[CastingEffectType.POWER_DAMAGE] = CastingEffectType.POWER_DAMAGE
    call: str
    """The damage type called: "Ice", "Holy"."""
    non_metal: bool = False
    limited_to_base: bool = False
    """At most the weapon's base (Shillelagh's Power option: R173)."""
    against: str | None = None
    """Who it's effective against, if not everyone (Bless: Undead and some extra
    planar creatures; shown as a note: R170)."""


class StrengthLevels(_Model):
    """Levels of Strength (the casting's name: Double Strength is 2), not added to the
    skill's: the higher counts (R171)."""

    type: Literal[CastingEffectType.STRENGTH] = CastingEffectType.STRENGTH


class ClawDamage(_Scaled):
    """The claws' base Normal damage (Claw Hand: "claws which do <n> points of Normal
    damage per hit"; R169)."""

    type: Literal[CastingEffectType.CLAWS] = CastingEffectType.CLAWS


CastingEffect = Annotated[
    NormalDamage | PowerDamage | StrengthLevels | ClawDamage,
    Field(discriminator="type"),
]
"""Any casting effect, told apart by `type`."""


class CastingOption(_Model):
    """One of a casting's options, chosen when it's cast (Shillelagh: Normal or
    Power damage)."""

    label: str
    effects: list[CastingEffect]


class CastingEffects(_Model):
    """A casting description's effects, curated: quoting its words, for the lists
    that describe it this way."""

    casting: str
    """The description's title ("Ice Blade <n>")."""
    lists: list[str] = Field(min_length=1)
    text: str
    """Words quoted from the description's Effect text (checked against the page)."""
    note: str | None = None
    effects: list[CastingEffect] = Field(default_factory=list["CastingEffect"])
    options: list[CastingOption] = Field(default_factory=list[CastingOption])
    """Alternatives chosen when cast; empty if it has one effect set."""

    @model_validator(mode="after")
    def _effects_or_options(self) -> CastingEffects:
        """A casting has effects or options, not both (no effects at all: reviewed and
        found not to change combat values)."""
        if self.effects and self.options:
            raise ValueError(f"{self.casting}: effects or options, not both")

        return self


_WEAPONISH = re.compile(r"weapon|claw|hand|fist|strength", re.IGNORECASE)
_DAMAGE = re.compile(
    r"normal damage|power damage|additional .*damage|levels of strength|does <n>",
    re.IGNORECASE,
)


def weapon_candidates(dataset: DataSet) -> list[tuple[str, str]]:
    """The (list, description title) pairs that may change a weapon's damage: a weapon
    target, or weapons, claws, hands or Strength early in the Effect, with damage or
    Strength mentioned. Each must be curated (an entry with no effects if it doesn't
    change combat values), so a new or reworded casting isn't missed."""
    found: list[tuple[str, str]] = []
    for casting_list in dataset.castings:
        for description in casting_list.descriptions:
            effect = description.effect or ""
            target = description.target or ""
            weaponish = "weapon" in target.lower() or _WEAPONISH.search(effect[:300])
            if weaponish and _DAMAGE.search(effect):
                found.append((casting_list.name, description.title))

    return found
