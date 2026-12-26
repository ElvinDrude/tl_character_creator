"""Combat values on the sheet: the Normal damage each weapon in the inventory does
(The System page, "Causing Damage"; Skills page).

A weapon's damage, for each way it's used (a 2H Spear: Sharp with the head, Blunt
with the haft):

- its kind's **base** damage (1H Sword 4), plus its **quality** (Superior +1,
  Masterwork +2, Legendary +4), which counts in the base for every limit (R163);
- **Favoured Weapon** +1, or **Chosen Weapon** +3, to the base of every weapon of the
  purchase's style (R168); with a Chosen Weapon, every other weapon's base is 1 lower
  ("This reduction in damage does not apply to other favoured/chosen weapons");
- the **weapon skill**: Specialisation +2, Expertise +4 ... Legendary Mastery +10 (the
  best of the weapon's types: a Staff uses Staff or Polearm skills);
- **Strength**, per level by the Strength table (+1 with 1H weapons, thrown ones too;
  +2 with 2H weapons; missile weapons by their size: R167; +1 with claws and fists),
  "limited to the base weapon damage" for 1H and 2H weapons (with the quality and
  Favoured / Chosen bonus, which "also effects the amount of damage that can be added
  due to Strength"), but not for claws and fists;
- with no skill in the weapon, "their total damage is halved (rounded down)".

A **dedicated weapon** (a Paladin's: `rules.effects.DedicatedWeapon`) is at least the
dedication's quality, with its permanent casting: a Strengthen's Normal damage (at most
the base; a cast one doesn't add: R179), or a Bless's Power damage call.

The numbers come from the Skills page (`DataSet.weapon_skills`) and The System page
(`DataSet.weapons`, `DataSet.quality`). A fist's damage is Soft: it causes no
bruising. Off-hand damage isn't shown (R166). The character's own castings are in the
what-if (`character.whatif`).
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict

from ..engine import CostEngine, SkillPurchase
from ..engine.details import FavouredDetail, WeaponDetail, chain_and_step
from ..rules.casting_effects import NormalDamage, PowerDamage
from ..rules.effects import Ability, DedicatedWeapon, amount_value
from ..rules.equipment import (
    DamageMode,
    DamageType,
    Quality,
    StrengthClass,
    WeaponKind,
)
from ..rules.skill_names import MasteryStep, SkillName
from ..rules.skill_rules import WeaponSkillRules
from ..rules.weapons import WEAPON_CHAINS
from .inventory import WeaponItem
from .state import CharacterState
from .stats import bonuses_in_force, character_stats


class DamageLine(BaseModel):
    """One part of a weapon's damage, for display."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source: str
    amount: int


class WeaponDamage(BaseModel):
    """A weapon's Normal damage, used one way, with how it's made up."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    item: str
    """The item's label ("Superior 1H Sword")."""
    damage_type: DamageType
    damage: int
    lines: list[DamageLine]
    skilled: bool
    """Whether the character has a skill for the weapon (without one, it's halved)."""
    soft: bool
    """Soft damage (fists): no bruising damage."""
    power: list[str]
    """Power damage calls always on the weapon (a dedicated Bless: "Holy 2"), with
    any targets."""


@dataclass(frozen=True)
class Boost:
    """What castings add to a weapon's Normal damage (the what-if, `character.whatif`):
    a Normal damage casting (at most the base, with quality: R163), maybe raising the
    Strength limit by what it adds (R162); a cast Strength (the higher of it and the
    skill counts: R171); the claws' base from Claw Hand (R169)."""

    normal: int = 0
    normal_source: str = ""
    raises_strength_limit: bool = False
    strength: int = 0
    """Levels of a cast Strength (0: none)."""
    strength_source: str = ""
    base: int | None = None
    """A base replacing the kind's (Claw Hand's level for claws)."""
    base_source: str = ""


@dataclass(frozen=True)
class _Dedication:
    """What a dedicated weapon has: its quality, and its casting's Normal damage and
    Power damage calls."""

    quality: Quality
    normal: int
    label: str
    """The dedication as shown: "Dedicated weapon (Strengthen 2)"."""
    power: list[str]


def power_call(effect: PowerDamage, amount: int) -> str:
    """A Power damage call ("Ice 2"), with the targets it works against."""
    against = f" (against {effect.against})" if effect.against else ""
    return f"{effect.call} {amount}{against}"


def weapon_damage(
    item: WeaponItem, state: CharacterState, engine: CostEngine
) -> list[WeaponDamage]:
    """The Normal damage a weapon does, for each way it's used."""
    kind = engine.dataset.weapon(item.weapon)
    return [mode_damage(item, mode, state, engine) for mode in kind.modes]


def mode_damage(
    item: WeaponItem,
    mode: DamageMode,
    state: CharacterState,
    engine: CostEngine,
    boost: Boost | None = None,
) -> WeaponDamage:
    """A weapon's Normal damage used one way, with castings' boost if any."""
    boost = boost or Boost()
    kind = engine.dataset.weapon(item.weapon)
    rules = engine.dataset.weapon_skills
    base = mode.damage if boost.base is None else boost.base
    source = kind.name if boost.base is None else boost.base_source
    lines = [DamageLine(source=f"{source} base", amount=base)]
    dedication = _dedication(item, kind, state, engine)
    grade = item.quality if dedication is None else dedication.quality
    quality = engine.dataset.quality.weapon[grade]
    if quality:
        why = "" if grade is item.quality else " (dedicated)"
        lines.append(DamageLine(source=f"{grade} quality{why}", amount=quality))

    focus = _focus(kind, state, rules)
    if focus is not None:
        lines.append(focus)

    step = _skill_step(kind, state)
    if step is not None and rules.step_damage[step]:
        lines.append(
            DamageLine(source=f"weapon {step}", amount=rules.step_damage[step])
        )

    wanted, normal_source = boost.normal, boost.normal_source
    raises_limit = boost.raises_strength_limit
    if dedication is not None and dedication.normal > wanted:  # the higher (R179)
        wanted, normal_source, raises_limit = dedication.normal, dedication.label, False

    normal = min(wanted, base + quality)  # castings: at most the base (R163)
    if normal:
        limited = f" (limited to the base, {base + quality})" if normal < wanted else ""
        lines.append(DamageLine(source=f"{normal_source}{limited}", amount=normal))

    row = rules.strength_for(kind.strength_class)
    skill_levels = character_stats(state, engine).strength
    levels = max(skill_levels, boost.strength)  # a cast Strength doesn't add (R171)
    strength = levels * row.per_level
    if strength:
        limit = base + quality + (focus.amount if focus else 0)
        limit += normal if raises_limit else 0
        added = min(strength, limit) if row.limited_to_base else strength
        name = boost.strength_source if boost.strength > skill_levels else "Strength"
        limited = f" (limited to the base, {limit})" if added < strength else ""
        lines.append(DamageLine(source=f"{name}{limited}", amount=added))

    total = sum(line.amount for line in lines)
    if step is None:
        halved = total // 2
        lines.append(DamageLine(source="no skill: halved", amount=halved - total))
        total = halved

    return WeaponDamage(
        item=item.label(),
        damage_type=mode.damage_type,
        damage=max(total, 0),
        lines=lines,
        skilled=step is not None,
        soft=kind.soft,
        power=dedication.power if dedication else [],
    )


def _dedication(
    item: WeaponItem, kind: WeaponKind, state: CharacterState, engine: CostEngine
) -> _Dedication | None:
    """A dedicated weapon's quality and casting, from the character's dedication and
    its ability's level (None: not dedicated, or no dedication in force; never fists or
    claws)."""
    if not item.dedicated or kind.strength_class in (
        StrengthClass.CLAWS,
        StrengthClass.FIST,
    ):
        return None

    bonuses = bonuses_in_force(state, engine)
    levels = {
        b.active.effect.name: amount_value(b.active.effect.level, b.guild_rank, b.rank)
        for b in bonuses
        if isinstance(b.active.effect, Ability) and b.active.effect.level is not None
    }
    grades = list(Quality)
    for bonus in bonuses:
        effect = bonus.active.effect
        if not isinstance(effect, DedicatedWeapon) or effect.ability not in levels:
            continue

        level = levels[effect.ability]
        n = level + effect.plus
        reached = [s.quality for s in effect.qualities if s.from_level <= level]
        quality = max([item.quality, *reached], key=grades.index)
        curated = next(
            e
            for e in engine.curation.casting_effects
            if e.casting == effect.casting and effect.casting_list in e.lists
        )
        effects = curated.effects
        normal = sum(e.amount(n) for e in effects if isinstance(e, NormalDamage))
        calls = [
            power_call(e, e.amount(n)) for e in effects if isinstance(e, PowerDamage)
        ]
        label = f"{effect.ability} ({effect.casting.replace('<n>', str(n))})"
        return _Dedication(quality, normal, label, calls)

    return None


def _skill_step(kind: WeaponKind, state: CharacterState) -> MasteryStep | None:
    """The best weapon skill step owned for any of the kind's weapon types (None: no
    skill). Claws have no skill chain for player characters (R125), so they're never
    halved: they count as Proficiency (R169)."""
    steps = list(MasteryStep)
    best: MasteryStep | None = None
    for weapon_type in kind.weapon_types:
        chain = WEAPON_CHAINS[weapon_type]
        if chain is None:
            return MasteryStep.PROFICIENCY

        for owned in state.owned:
            purchase = owned.purchase
            if owned.lost or not isinstance(purchase, SkillPurchase):
                continue

            where = chain_and_step(purchase.skill)
            detail = purchase.detail
            if (
                where is not None
                and where[0] == chain
                and isinstance(detail, WeaponDetail)
                and detail.type is weapon_type
            ):
                step = MasteryStep(where[1])
                if best is None or steps.index(step) > steps.index(best):
                    best = step

    return best


def _focus(
    kind: WeaponKind, state: CharacterState, rules: WeaponSkillRules
) -> DamageLine | None:
    """Favoured / Chosen Weapon's change to the base: the Chosen bonus for a Chosen
    Weapon's style, the Favoured bonus for a Favoured one's, the Chosen penalty for any
    other weapon once a Chosen Weapon is owned (styles: R168)."""
    styles: dict[str, set[object]] = {}
    for owned in state.owned:
        purchase = owned.purchase
        if (
            not owned.lost
            and isinstance(purchase, SkillPurchase)
            and isinstance(purchase.detail, FavouredDetail)
        ):
            styles.setdefault(purchase.skill, set()).add(purchase.detail.type)

    types = set(kind.weapon_types)
    chosen = styles.get(SkillName.CHOSEN_WEAPON, set())
    if types & chosen:
        return DamageLine(source=SkillName.CHOSEN_WEAPON, amount=rules.chosen_bonus)

    if types & styles.get(SkillName.FAVOURED_WEAPON, set()):
        return DamageLine(source=SkillName.FAVOURED_WEAPON, amount=rules.favoured_bonus)

    if chosen:
        return DamageLine(
            source="a Chosen Weapon elsewhere", amount=rules.chosen_elsewhere
        )

    return None
