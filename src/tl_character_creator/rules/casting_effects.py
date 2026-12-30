"""What castings do to a character's combat values, as data (M5b): parsed from the
casting descriptions into a draft (`extract/draft_casting_effects.py`), then reviewed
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
  not added to the skill's ("not cumulative with ... any Strength increasing
  skill"): the higher counts.
- **Claws** (Claw Hand): the claws' base damage (R169).

The armour effects (slice 2b):

- **Normal / Power armour** on the person (Iron / Bark / Fur Skin, Mystic Armour,
  Harden, Eye of the Storm; Fire / Storm Skin). Whether it's defensive and armouring
  (a Dexterity Penalty of its value) is the description's Type (`CastingType`), not
  the effect's. Armour that works only against some attacks (Bless on a person:
  against Undead) names its targets, shown as a note (R193).
- **Piece protection** (Strengthen on armour): +n to each piece, at most its base
  (R191).
- **Damage reduction** (Displacement, Camouflage, the Immunities, the Forms' DR
  options: every selection on them, R192), against the damage types it names.
- **Toughness / Dexterity / Transcend Armour** levels, added to the skill's (the best
  casting of each).

The shield effect (slice 3b): **breakage** (Strengthen, Reinforce: only one counts,
R206), at most the shield's base (R202).

The skill effects: **a weapon or shield skill step** (the Spellsword's "1H Weapon
<skill>", "Shield <skill>" ...: "use a particular one handed weapon type ... as if they
had a skill level of <skill>"), the step numbered n (Specialisation: 2); the higher of
it and the character's own step counts.
"""

from __future__ import annotations

import re
from enum import StrEnum
from typing import TYPE_CHECKING, Annotated, Literal

from pydantic import Field, model_validator

from .equipment import DamageType, Material, ShieldSize
from .frozen import FrozenModel
from .weapons import WeaponType

if TYPE_CHECKING:  # guild effects use these models, and the dataset loads guilds
    from .castings import CastingDescription
    from .dataset import DataSet


class CastingEffectType(StrEnum):
    """What a casting effect changes: the `type` field in curated data."""

    NORMAL_DAMAGE = "normal_damage"
    POWER_DAMAGE = "power_damage"
    STRENGTH = "strength"
    CLAWS = "claws"
    NORMAL_ARMOUR = "normal_armour"
    POWER_ARMOUR = "power_armour"
    PIECE_PROTECTION = "piece_protection"
    DAMAGE_REDUCTION = "damage_reduction"
    TOUGHNESS = "toughness"
    DEXTERITY = "dexterity"
    TRANSCEND_ARMOUR = "transcend_armour"
    SHIELD_BREAKAGE = "shield_breakage"
    WEAPON_SKILL = "weapon_skill"
    SHIELD_SKILL = "shield_skill"


class Scaled(FrozenModel):
    """An amount scaling with the casting's number: `times` x n + `plus`."""

    times: int = 1
    plus: int = 0

    def amount(self, n: int) -> int:
        """The amount for a casting numbered n (Ice Blade 2: n = 2)."""
        return self.times * n + self.plus


class _WeaponDamage(Scaled):
    """Damage a casting adds to a weapon, maybe only to a weapon that isn't metal."""

    non_metal: bool = False
    """Only non-metal weapons (Shillelagh)."""

    def suits(self, material: Material) -> bool:
        """Whether it can be on a weapon made of this material."""
        return not (self.non_metal and material.metal)


class NormalDamage(_WeaponDamage):
    """+n Normal damage to a weapon, at most the weapon's base (with its quality:
    R163; not Favoured / Chosen Weapon's bonus)."""

    type: Literal[CastingEffectType.NORMAL_DAMAGE] = CastingEffectType.NORMAL_DAMAGE
    damage_type: DamageType | None = None
    """Only weapons doing this damage (Blade Sharp: bladed; Bludgeon: bludgeoning)."""
    raises_strength_limit: bool = False
    """"The enhancement from this spell increases the amount of Strength that can be
    added to the damage" (Blade Sharp, Bludgeon: R162)."""


class PowerDamage(_WeaponDamage):
    """+n Power damage on a weapon, called separately ("Ice 2")."""

    type: Literal[CastingEffectType.POWER_DAMAGE] = CastingEffectType.POWER_DAMAGE
    call: str
    """The damage type called: "Ice", "Holy"."""
    limited_to_base: bool = False
    """At most the weapon's base (Shillelagh's Power option: R173)."""
    against: str | None = None
    """Who it's effective against, if not everyone (Bless: Undead and some extra
    planar creatures; shown as a note: R170)."""


class StrengthLevels(FrozenModel):
    """Levels of Strength (the casting's name: Double Strength is 2), not added to the
    skill's ("not cumulative"): the higher counts."""

    type: Literal[CastingEffectType.STRENGTH] = CastingEffectType.STRENGTH


class ClawDamage(Scaled):
    """The claws' base Normal damage (Claw Hand: "claws which do <n> points of Normal
    damage per hit"; R169)."""

    type: Literal[CastingEffectType.CLAWS] = CastingEffectType.CLAWS


class NormalArmour(Scaled):
    """+n Normal armour on every location ("The target gains <n> points of Normal
    Armour"). If the casting's Type is Armouring, its Dexterity Penalty is its value
    ("the Dexterity Penalty is the same as the protective value")."""

    type: Literal[CastingEffectType.NORMAL_ARMOUR] = CastingEffectType.NORMAL_ARMOUR
    against: str | None = None
    """Only against these attacks (Bless: "effective against all Undead attacks"):
    shown as a note, not in the totals (R193)."""


class PowerArmour(Scaled):
    """+n Power armour on every location ("gives the character touched <n> points of
    Power protection")."""

    type: Literal[CastingEffectType.POWER_ARMOUR] = CastingEffectType.POWER_ARMOUR
    against: str | None = None
    """Only against these attacks: a note, not in the totals (R193)."""


class PieceProtection(Scaled):
    """+n Normal protection to each piece of armour it's cast on (Strengthen: "the
    total protection provided from the armour and this miracle cannot exceed double the
    base Normal Armour"): at most the piece's base, apart from its skill's (R191). It
    doesn't count towards the penalties."""

    type: Literal[CastingEffectType.PIECE_PROTECTION] = (
        CastingEffectType.PIECE_PROTECTION
    )
    suit_divisor: int = Field(ge=1)
    """Cast on a whole suit instead of a piece, it gives n / this, rounded down ("The
    increase in Normal Protection is only <n/2>"); the what-if shows both (R195)."""


class CastDamageReduction(Scaled):
    """Damage reduction n against damage types ("DR <n> [Normal]"; "DR2 [Normal,
    Fire]")."""

    type: Literal[CastingEffectType.DAMAGE_REDUCTION] = (
        CastingEffectType.DAMAGE_REDUCTION
    )
    types: list[str] = Field(min_length=1)
    against: str | None = None
    """Only against these attacks, or a type chosen when cast (Life Shield): a note,
    not in the totals (R193)."""
    stacks_with: list[str] = Field(default_factory=list[str])
    """Castings whose damage reduction of the same type it adds to, though such
    damage reduction doesn't usually stack (Light Form: "This stacks with DR from
    Displacement")."""


class ToughnessLevels(Scaled):
    """+n Toughness, added to the skill's ("they do stack with the character's
    skill"); casts don't stack with each other, the largest counts."""

    type: Literal[CastingEffectType.TOUGHNESS] = CastingEffectType.TOUGHNESS


class DexterityLevels(Scaled):
    """+n Dexterity, added to the skill's, the largest cast counting; "the Dexterity
    penalties for wearing armour and armouring spells/miracles still apply"."""

    type: Literal[CastingEffectType.DEXTERITY] = CastingEffectType.DEXTERITY


class TranscendLevels(Scaled):
    """+n levels of the Transcend Armour skill."""

    type: Literal[CastingEffectType.TRANSCEND_ARMOUR] = (
        CastingEffectType.TRANSCEND_ARMOUR
    )


class BreakageBonus(Scaled):
    """+n to a shield's Breakage Value (Strengthen: "increases its Breakage Value by
    <n>"; Reinforce: "by <n> x 2"), at most the shield's base (with quality); only the
    better of them counts (R206)."""

    type: Literal[CastingEffectType.SHIELD_BREAKAGE] = CastingEffectType.SHIELD_BREAKAGE


class _SkillStep(FrozenModel):
    """A skill step for the casting's duration: the step numbered n (`MasteryStep.
    numbered`: e.g. a cast "1H Weapon Specialisation" is Specialisation)."""


class WeaponSkill(_SkillStep):
    """Use a weapon of one of these types "as if they had a skill level of <skill>"
    (the type is chosen when cast: the what-if takes the weapon's)."""

    type: Literal[CastingEffectType.WEAPON_SKILL] = CastingEffectType.WEAPON_SKILL
    weapon_types: list[WeaponType] = Field(min_length=1)


class ShieldSkill(_SkillStep):
    """Use a shield of this size "as if they had a skill level of <skill>" (the size
    is chosen when cast: an option)."""

    type: Literal[CastingEffectType.SHIELD_SKILL] = CastingEffectType.SHIELD_SKILL
    size: ShieldSize


CastingEffect = Annotated[
    NormalDamage
    | PowerDamage
    | StrengthLevels
    | ClawDamage
    | NormalArmour
    | PowerArmour
    | PieceProtection
    | CastDamageReduction
    | ToughnessLevels
    | DexterityLevels
    | TranscendLevels
    | BreakageBonus
    | WeaponSkill
    | ShieldSkill,
    Field(discriminator="type"),
]
"""Any casting effect, told apart by `type`."""


class CastingOption(FrozenModel):
    """One of a casting's options, chosen when it's cast (Shillelagh: Normal or
    Power damage)."""

    label: str
    effects: list[CastingEffect]


class CastingEffects(FrozenModel):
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
    created: bool = False
    """An example on the Player-created Castings page (Reinforce): a character's
    created casting of its chain, on one of `lists`, gets these effects (R204)."""

    @model_validator(mode="after")
    def _effects_or_options(self) -> CastingEffects:
        """A casting has effects or options, not both (no effects at all: reviewed and
        found not to change combat values)."""
        if self.effects and self.options:
            raise ValueError(f"{self.casting}: effects or options, not both")

        return self

    def description(self, dataset: DataSet, casting_list: str) -> CastingDescription:
        """The description it quotes: a list's, or a Player-created Castings
        example's (`created`)."""
        if self.created:
            return dataset.created_example(self.casting)

        return dataset.casting_list(casting_list).description(self.casting)


_WEAPONISH = re.compile(r"weapon|claw|hand|fist|strength", re.IGNORECASE)
_DAMAGE = re.compile(
    r"normal damage|power damage|additional .*damage|levels of strength|does <n>",
    re.IGNORECASE,
)


_PROTECTIVE = re.compile(
    r"(gain|gives?|provides?|increases?)\w*\b[^.]{0,40}?"
    r"((Normal|Power) (Armour|protection)|\bDR ?(\d+|<n>)|damage reduction)"
    r"|\bDR ?(\d+|<n>) \[|increases the targets? Toughness"
    r"|increases the target’s (Toughness|Dexterity)|Transcend Armour skill",  # noqa: RUF001 (the site's apostrophe)
    re.IGNORECASE,
)


_BREAKAGE = re.compile(r"Breakage Value", re.IGNORECASE)


_SKILL = re.compile(
    r"skill level|gives? the target the [\w ]+ skill|as the [\w ]+ skill",
    re.IGNORECASE,
)


def skill_candidates(dataset: DataSet) -> list[tuple[str, str]]:
    """The (list, description title) pairs that may give a skill: e.g. "as if they had
    a skill level of <skill>", "gives the target the Ambidexterity skill". Each must
    be curated."""
    return _effect_matches(dataset, _SKILL)


def shield_candidates(dataset: DataSet) -> list[tuple[str, str]]:
    """The (list, description title) pairs that may change a shield's breakage: the
    Effect mentions a Breakage Value. Each must be curated."""
    return _effect_matches(dataset, _BREAKAGE)


def armour_candidates(dataset: DataSet) -> list[tuple[str, str]]:
    """The (list, description title) pairs that may change protection: an Effect that
    gains, gives, provides or increases armour, protection or damage reduction, names a
    damage reduction ("DR <n> ["), or increases Toughness, Dexterity or the Transcend
    Armour skill. Each must be curated (an entry with no effects if it doesn't change
    combat values), so a new or reworded casting isn't missed."""
    return _effect_matches(dataset, _PROTECTIVE)


def _effect_matches(
    dataset: DataSet, pattern: re.Pattern[str]
) -> list[tuple[str, str]]:
    """The (list, description title) pairs whose Effect matches a pattern."""
    return [
        (casting_list.name, description.title)
        for casting_list in dataset.castings
        for description in casting_list.descriptions
        if pattern.search(description.effect or "")
    ]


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


def check_casting_effects(
    dataset: DataSet, curated: list[CastingEffects]
) -> tuple[list[str], list[str], list[str]]:
    """Stale, uncurated and invalid entries of the casting effects curation: an entry
    whose casting isn't described on one of its lists or whose quoted words are no
    longer in its Effect text (stale, e.g. a reworded page), and a casting that may
    change weapon damage, protection, a shield's breakage or a skill with no entry
    (uncurated: a new or reworded casting). None are invalid: the models check their
    own fields."""
    stale: list[str] = []
    for effects in curated:
        for list_name in effects.lists:
            try:
                description = effects.description(dataset, list_name)
            except KeyError as error:
                stale.append(f"{effects.casting} ({list_name}): {error.args[0]}")
                continue

            if effects.text not in (description.effect or ""):
                stale.append(f"{effects.casting} ({list_name}): {effects.text!r}")

    entries = {(name, e.casting) for e in curated for name in e.lists}
    candidates = [
        *weapon_candidates(dataset),
        *armour_candidates(dataset),
        *shield_candidates(dataset),
        *skill_candidates(dataset),
    ]
    uncurated = [
        f"{title} ({list_name}): may change combat values"
        for list_name, title in dict.fromkeys(candidates)
        if (list_name, title) not in entries
    ]
    return stale, uncurated, []
