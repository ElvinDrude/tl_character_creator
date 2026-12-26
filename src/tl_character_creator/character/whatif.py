"""What a character's weapons do with the character's own castings on, and with
their abilities in use (the what-if values; M5b slices 1b and 1c, user: "castings the
character knows").

For each weapon (and claws, if the character knows Claw Hand), each way it's used:
the damage with the best of the character's castings cast at full strength (15
minutes), and down-cast to last longer ("Spells and miracles with a 15 minute duration
can be extended by dropping the level of effect": 1 hour, 4 hours, 16 hours).

- The character's highest entry in each chain is cast, or an entry one, two or three
  steps down the chain (which needn't be known): the Castings page's down-casting.
- Weapon castings stack only from one School (spells) and one Principle / Sect
  (miracles); the best Normal and the best Power damage count (Castings page,
  "Stacking Weapon Spells/Miracles"). Every School / Principle pairing the character
  has is tried, and each casting's options (Shillelagh: Normal or Power). The best for
  Normal damage and the best for Power damage are shown side by side when they differ
  (R174).
- A casting's Normal damage is at most the weapon's base with its quality (R163);
  Blade Sharp only on Sharp damage, Bludgeon on Blunt, Shillelagh on non-metal weapons;
  Blade Sharp and Bludgeon raise the Strength limit (R162). None of them on claws.
- A cast Strength is on the character, not the weapon: the higher of it and the skill
  counts (R171), whatever the weapon castings.
- Claws: Claw Hand's level is their base (R169).
- Guild casting modifiers count: a level bonus ("<n+1>": the clawed Animal Druid's
  Claw Hand, R178; the Towers' specialised chain), the highest that covers a casting;
  and another way to cast it (the Bladesinger's Mystic Blade as Normal damage).
- A dedicated weapon's casting is always on it (`combat`): its Power damage calls join
  the castings', and a cast Strengthen doesn't add to a dedicated one (R179).
- Abilities, each in rows of its own (with and without castings): Berserk Rage's
  Strength levels on the skill (R177); Gladiator Points, every point split the best
  way between Normal damage (not capped, raising the Strength limit) and Strength, or
  every point on Mystic damage (R175, R176), with overuse, and no cap on Strength
  (R186). In every row, Favoured / Chosen Weapon's bonus may be converted to Mystic
  damage for the most Power damage (R180), the Strength limit keeping it (R181).
- Rows without castings are shown once, with no duration; a row with neither
  castings nor abilities is the sheet's plain damage, so it isn't shown.

Effects come from `data/curated/casting_effects.yaml` (`rules.casting_effects`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from enum import StrEnum
from itertools import product

from pydantic import BaseModel, ConfigDict

from ..engine import CastingPurchase, CostEngine
from ..engine.base import value_covers
from ..rules.casting_effects import (
    CastingEffect,
    CastingEffects,
    CastingOption,
    ClawDamage,
    NormalDamage,
    PowerDamage,
    StrengthLevels,
)
from ..rules.castings import CastingKind, CastingLine, CastingList
from ..rules.effects import (
    Ability,
    CastingModifier,
    PointBoost,
    PointBoostKind,
    StrengthWhile,
    amount_value,
)
from ..rules.equipment import DamageMode
from .combat import (
    Boost,
    PowerCall,
    WeaponDamage,
    focus_line,
    mode_damage,
    power_call,
)
from .inventory import WeaponItem
from .state import CharacterState
from .stats import BonusInForce, bonuses_in_force

WHAT_IF_DROPS = (0, 1, 2, 3)
"""Levels dropped shown in the what-if: full strength, then 1 hour, 4 hours, 16 hours
(the user's choice)."""

CLAWS = "Claws"
"""The Normal Damage table's claws."""

_NUMBER = re.compile(r"(\d+)$")


class BestFor(StrEnum):
    """What a row is the best for, when castings that can't stack (Blade Sharp or Ice
    Blade), or an ability's choices (Gladiator Points), force a choice: both options
    are shown side by side."""

    BOTH = "Normal and Power damage"
    NORMAL = "Normal damage"
    POWER = "Power damage"


class WhatIfCase(BaseModel):
    """A weapon's damage with castings on for one duration, and abilities in use."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    duration: str | None
    """How long the castings last (None: no castings, only abilities)."""
    best_for: BestFor
    damage: WeaponDamage
    power: list[PowerCall]
    """The Power damage calls: the weapon's own (a dedicated Bless), the abilities',
    then the castings'."""
    castings: list[str]
    """The castings cast, as cast: "Blade Sharp 3", or down-cast "Blade Sharp 4 as
    Blade Sharp 3"; with a level bonus, "Claw Hand 6 (+1)"."""
    abilities: list[str]
    """Abilities in use, with how long they last: "Berserk Rage (until no standing
    enemies are in sight)", "Chosen Weapon bonus as Mystic"."""


class WeaponWhatIf(BaseModel):
    """A weapon used one way, with the character's castings at each duration and
    abilities in use."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    item: str
    cases: list[WhatIfCase]


@dataclass(frozen=True)
class _Variant:
    """One way to use an ability: what it adds to the damage, and how it's shown."""

    boost: Boost
    """Only the ability fields (`base_bonus`, `strength_bonus`, `power`) are set."""
    label: str


_NO_ABILITY = (_Variant(Boost(), ""),)
"""Rows with castings alone."""


@dataclass(frozen=True)
class _Known:
    """A chain of a casting the character knows, with its curated effects."""

    casting_list: CastingList
    line: CastingLine
    index: int
    """The highest entry known in the line."""
    effects: CastingEffects
    extendable: bool
    """Whether it lasts 15 minutes, so it can be down-cast."""
    bonus: int
    """Levels added by a guild's casting modifier ("<n+1>")."""
    extra: tuple[CastingOption, ...]
    """Other ways to cast it on a weapon, from guild casting modifiers."""

    def cast(self, dropped: int) -> tuple[str, int] | None:
        """The entry cast with `dropped` levels dropped, and its number (n), with any
        level bonus: added to a numbered entry's number ("<n+1>"; "a specialised Flame
        Blade 10 would act as a Flame Blade 11"); for an unnumbered one, the highest
        entry at most that many levels higher (Towers: "if the gaps are only one
        level, such as for the Earth spell Strength, the mastered spell will be cast at
        the next highest effect"). None if the chain is too short or it can't be
        down-cast."""
        if dropped and not self.extendable:
            return None

        index = self.index - dropped
        if index < 0:
            return None

        entries = self.line.entries
        name = entries[index].name
        number = _NUMBER.search(name)
        if number:
            return name, int(number[1]) + self.bonus

        reach = entries[index].level + self.bonus
        return name, max(i for i, e in enumerate(entries) if e.level <= reach) + 1

    def group(self) -> tuple[CastingKind, str]:
        """What it stacks with: its School (spells) or Principle / Sect (miracles)."""
        listed = self.casting_list
        return listed.casting_kind, listed.extends[0] if listed.extends else listed.name


@dataclass(frozen=True)
class _Cast:
    """One known casting cast at one level."""

    known: _Known
    entry: str
    n: int
    label: str


def weapon_what_if(state: CharacterState, engine: CostEngine) -> list[WeaponWhatIf]:
    """Each inventory weapon (and claws from Claw Hand), each way it's used, with the
    character's castings at full strength and down-cast; then with each ability in use
    (Berserk Rage, Gladiator Points), with and without castings."""
    known = _known_castings(state, engine)
    bonuses = bonuses_in_force(state, engine)
    found: list[WeaponWhatIf] = []
    items = [item for item in state.inventory if isinstance(item, WeaponItem)]
    claws = [k for k in known if _effects_of(k, ClawDamage)]
    if claws:
        items.append(WeaponItem(weapon=CLAWS))

    for item in items:
        for mode in engine.dataset.weapon(item.weapon).modes:
            situations = [
                _NO_ABILITY,
                *_rages(bonuses),
                *_point_boosts(item, mode, bonuses, state, engine),
            ]
            cases = [
                case
                for variants in situations
                for dropped in WHAT_IF_DROPS
                for case in _cases(item, mode, dropped, known, variants, state, engine)
            ]
            if cases:
                found.append(
                    WeaponWhatIf(
                        item=f"{item.label()} ({mode.damage_type})", cases=cases
                    )
                )

    return found


def _rages(bonuses: list[BonusInForce]) -> list[tuple[_Variant, ...]]:
    """Each ability that adds Strength levels while in use (Berserk Rage, Greater
    Berserk Rage: R177)."""
    found: list[tuple[_Variant, ...]] = []
    for bonus in bonuses:
        effect = bonus.active.effect
        if isinstance(effect, StrengthWhile):
            boost = Boost(
                strength_bonus=effect.levels, strength_bonus_source=effect.ability
            )
            found.append((_Variant(boost, f"{effect.ability} ({effect.duration})"),))

    return found


def _point_boosts(
    item: WeaponItem,
    mode: DamageMode,
    bonuses: list[BonusInForce],
    state: CharacterState,
    engine: CostEngine,
) -> list[tuple[_Variant, ...]]:
    """Each ability whose pool buys combat boosts (Gladiator Points), as two variants
    (R175): every point split between Normal damage and Strength for the most Normal
    damage on this weapon, and every point on Power damage."""
    pools = {
        b.active.effect.name: amount_value(b.active.effect.pool, b.guild_rank, b.rank)
        for b in bonuses
        if isinstance(b.active.effect, Ability) and b.active.effect.pool is not None
    }
    boosts: dict[str, dict[PointBoostKind, PointBoost]] = {}
    for bonus in bonuses:
        effect = bonus.active.effect
        if isinstance(effect, PointBoost) and pools.get(effect.ability):
            boosts.setdefault(effect.ability, {})[effect.boost] = effect

    found: list[tuple[_Variant, ...]] = []
    for ability, kinds in boosts.items():
        points = pools[ability]
        variants: list[_Variant] = []
        normal = _best_normal(ability, points, kinds, item, mode, state, engine)
        if normal is not None:
            variants.append(normal)

        power = kinds.get(PointBoostKind.POWER_DAMAGE)
        units = power.most_units(points) if power else 0
        if power and units:
            boost = Boost(power=units, power_call=power.call or "")
            label = f"{ability} ({power.duration}): {power.call} {units}"
            variants.append(_Variant(boost, label))

        if variants:
            found.append(tuple(variants))

    return found


def _best_normal(
    ability: str,
    points: int,
    kinds: dict[PointBoostKind, PointBoost],
    item: WeaponItem,
    mode: DamageMode,
    state: CharacterState,
    engine: CostEngine,
) -> _Variant | None:
    """The split of a pool between Normal damage and Strength levels that does the
    most Normal damage with this weapon (fewer Strength levels on a tie); None if
    neither can be bought."""
    normal = kinds.get(PointBoostKind.NORMAL_DAMAGE)
    strength = kinds.get(PointBoostKind.STRENGTH)
    best: tuple[int, _Variant] | None = None
    levels = 0
    while strength is not None or levels == 0:
        spent = strength.units_cost(levels) if strength else 0
        if spent > points:
            break

        units = normal.most_units(points - spent) if normal else 0
        if units or levels:
            boost = Boost(
                base_bonus=units,
                base_bonus_source=ability,
                strength_bonus=levels,
                strength_bonus_source=ability,
            )
            damage = mode_damage(item, mode, state, engine, boost).damage
            if best is None or damage > best[0]:
                parts = [f"+{units} Normal damage"] if units else []
                parts += [f"+{levels} Strength"] if levels else []
                duration = (
                    normal or strength or kinds[PointBoostKind.POWER_DAMAGE]
                ).duration
                label = f"{ability} ({duration}): {', '.join(parts)}"
                best = (damage, _Variant(boost, label))

        if strength is None:
            break

        levels += 1

    return best[1] if best else None


def _cases(
    item: WeaponItem,
    mode: DamageMode,
    dropped: int,
    known: list[_Known],
    variants: tuple[_Variant, ...],
    state: CharacterState,
    engine: CostEngine,
) -> list[WhatIfCase]:
    """The best castings (and choice of the ability's variants) for a weapon used one
    way, at one duration: for the most Normal damage and for the most Power damage,
    side by side when they differ. Down-cast rows need castings; a row with neither
    castings nor abilities is the sheet's plain damage, so it isn't shown."""
    casts = [c for k in known if (c := _cast(k, dropped)) is not None]
    kind = engine.dataset.weapon(item.weapon)
    claws = kind.name == CLAWS
    base: tuple[int, str] | None = None
    if claws:
        claw_casts = [
            (c.n, c.label) for c in casts for _ in _effects_of(c.known, ClawDamage)
        ]
        if not claw_casts:
            return []

        base = max(claw_casts)

    strength = max(
        ((c.n, c.label) for c in casts if _effects_of(c.known, StrengthLevels)),
        default=(0, ""),
    )
    # What's on the character (Strength) and the claws' base, whatever the weapon
    # castings.
    person = Boost(
        strength=strength[0],
        strength_source=strength[1],
        base=base[0] if base else None,
        base_source=base[1] if base else "",
    )
    person_labels = [label for _, label in (strength, base or (0, "")) if label]
    weapon_casts = [] if claws else [c for c in casts if _on_weapon(c.known)]
    metal = "Metal" in (item.material or kind.material or "")
    rules = engine.dataset.weapon_skills
    focus = focus_line(kind, state, rules)
    conversions = (False, True) if focus is not None and focus.amount > 0 else (False,)
    scored: list[tuple[int, int, WhatIfCase]] = []
    for chosen in _stackable(weapon_casts):
        options = [_options(c.known) for c in chosen]
        for picks, variant, convert in product(
            product(*options), variants, conversions
        ):
            normal, power, used = _combine(chosen, picks, mode, metal)
            ability = variant.boost
            boost = replace(
                person,
                normal=normal.normal,
                normal_source=normal.normal_source,
                raises_strength_limit=normal.raises_strength_limit,
                base_bonus=ability.base_bonus,
                base_bonus_source=ability.base_bonus_source,
                strength_bonus=ability.strength_bonus,
                strength_bonus_source=ability.strength_bonus_source,
                power=ability.power,
                power_call=ability.power_call,
                focus_to_power=convert,
            )
            damage = mode_damage(item, mode, state, engine, boost)
            calls = damage.power + [_call(p, c, damage) for p, c in power]
            castings = list(dict.fromkeys(used + person_labels))
            abilities = [variant.label] if variant.label else []
            if convert and focus is not None:
                abilities.append(f"{focus.source} bonus as {rules.focus_call}")

            if dropped and not castings:
                continue

            case = WhatIfCase(
                duration=_duration(dropped, engine) if castings else None,
                best_for=BestFor.BOTH,
                damage=damage,
                power=calls,
                castings=castings,
                abilities=abilities,
            )
            best_power = max((call.amount for call in calls), default=0)
            scored.append((damage.damage, best_power, case))

    if not scored:
        return []

    normal = max(scored, key=lambda s: (s[0], s[1]))[2]
    power = max(scored, key=lambda s: (s[1], s[0]))[2]
    if normal == power:
        return [normal] if _shown(normal) else []

    return [
        case.model_copy(update={"best_for": best_for})
        for case, best_for in ((normal, BestFor.NORMAL), (power, BestFor.POWER))
        if _shown(case)
    ]


def _shown(case: WhatIfCase) -> bool:
    """Whether a row adds anything to the sheet's plain damage: castings or
    abilities."""
    return bool(case.castings or case.abilities)


def _stackable(casts: list[_Cast]) -> list[list[_Cast]]:
    """Every set of weapon castings that can be on a weapon together: the spells of
    one School and the miracles of one Principle / Sect (or none of either)."""
    spells = sorted(
        {c.known.group()[1] for c in casts if c.known.group()[0] is CastingKind.SPELL}
    )
    miracles = sorted(
        {c.known.group()[1] for c in casts if c.known.group()[0] is CastingKind.MIRACLE}
    )
    sets: list[list[_Cast]] = []
    for school in [None, *spells]:
        for principle in [None, *miracles]:
            sets.append([c for c in casts if c.known.group()[1] in (school, principle)])

    return sets


def _combine(
    chosen: list[_Cast],
    picks: tuple[list[CastingEffect], ...],
    mode: DamageMode,
    metal: bool,
) -> tuple[Boost, list[tuple[PowerDamage, _Cast]], list[str]]:
    """The best Normal damage and the Power damage these castings (with these options)
    give a weapon used one way, and the castings that count."""
    normal = Boost()
    power: list[tuple[PowerDamage, _Cast]] = []
    used: list[str] = []
    for cast, effects in zip(chosen, picks, strict=True):
        for effect in effects:
            if isinstance(effect, NormalDamage) and _fits(effect, mode, metal):
                amount = effect.amount(cast.n)
                if amount > normal.normal:
                    normal = Boost(
                        normal=amount,
                        normal_source=cast.label,
                        raises_strength_limit=effect.raises_strength_limit,
                    )
            elif isinstance(effect, PowerDamage) and not (effect.non_metal and metal):
                if effect.amount(cast.n) > 0:
                    power.append((effect, cast))
                    used.append(cast.label)

    if normal.normal:
        used.insert(0, normal.normal_source)

    return normal, power, used


def _fits(effect: NormalDamage, mode: DamageMode, metal: bool) -> bool:
    """Whether a Normal damage casting can be on a weapon used this way (Blade Sharp:
    Sharp damage; Bludgeon: Blunt; Shillelagh: non-metal)."""
    if effect.damage_type is not None and effect.damage_type is not mode.damage_type:
        return False

    return not (effect.non_metal and metal)


def _call(effect: PowerDamage, cast: _Cast, damage: WeaponDamage) -> PowerCall:
    """A Power damage call ("Ice 2"), limited to the base if it must be, with its
    targets."""
    amount = effect.amount(cast.n)
    if effect.limited_to_base:
        base = next(
            line.amount for line in damage.lines if line.source.endswith("base")
        )
        amount = min(amount, base)

    return power_call(effect, amount)


def _options(known: _Known) -> list[list[CastingEffect]]:
    """A casting's alternatives: its options' effects (or its one set of effects),
    and any a guild adds."""
    effects = known.effects
    own = [o.effects for o in effects.options] if effects.options else [effects.effects]
    return [list(o) for o in own] + [list(o.effects) for o in known.extra]


def _on_weapon(known: _Known) -> bool:
    """Whether a casting changes a weapon's damage (Normal or Power damage)."""
    return any(
        isinstance(e, NormalDamage | PowerDamage)
        for option in _options(known)
        for e in option
    )


def _effects_of(known: _Known, kind: type) -> list[CastingEffect]:
    """A casting's effects of one type."""
    return [e for option in _options(known) for e in option if isinstance(e, kind)]


def _cast(known: _Known, dropped: int) -> _Cast | None:
    """A known casting cast with `dropped` levels dropped (None: it can't be)."""
    cast = known.cast(dropped)
    if cast is None:
        return None

    entry, n = cast
    highest = known.line.entries[known.index].name
    label = entry if not dropped else f"{highest} as {entry}"
    if known.bonus:
        label += f" (+{known.bonus})"

    return _Cast(known, entry, n, label)


def _duration(dropped: int, engine: CostEngine) -> str:
    """How long a casting lasts with `dropped` levels dropped."""
    downcasting = engine.dataset.downcasting
    return downcasting.durations[dropped] if dropped else downcasting.from_duration


def _known_castings(state: CharacterState, engine: CostEngine) -> list[_Known]:
    """The character's castings with curated effects: the highest entry known in each
    chain (line), with the guild casting modifiers that cover it."""
    curated = {
        (list_name, e.casting): e
        for e in engine.curation.casting_effects
        for list_name in e.lists
        if e.effects or e.options
    }
    context = state.context()
    modifiers = [
        b
        for b in bonuses_in_force(state, engine)
        if isinstance(b.active.effect, CastingModifier)
        and (b.active.effect.level_bonus is not None or b.active.effect.option)
    ]
    highest: dict[tuple[str, int], _Known] = {}
    for owned in state.owned:
        purchase = owned.purchase
        if owned.lost or not isinstance(purchase, CastingPurchase):
            continue

        casting_list = engine.casting_list(purchase.casting_list, context)
        line = casting_list.line_of(purchase.entry)
        index = [e.name for e in line.entries].index(purchase.entry)
        title = line.entries[index].description
        effects = curated.get((casting_list.name, title or ""))
        if effects is None:
            continue

        description = casting_list.description(effects.casting)
        key = (casting_list.name, id(line))
        if key not in highest or index > highest[key].index:
            extendable = (
                description.duration == engine.dataset.downcasting.from_duration
            )
            covering = [b for b in modifiers if _covers(b, purchase, engine, state)]
            highest[key] = _Known(
                casting_list,
                line,
                index,
                effects,
                extendable,
                max((_level_bonus(b) for b in covering), default=0),
                tuple(o for b in covering if (o := _option(b)) is not None),
            )

    return list(highest.values())


def _covers(
    bonus: BonusInForce,
    purchase: CastingPurchase,
    engine: CostEngine,
    state: CharacterState,
) -> bool:
    """Whether a guild casting modifier covers a casting: by its selector, or by the
    chain its choice named (the Towers' specialised chain)."""
    context = state.context()
    target = engine.target(purchase, context)
    effect = bonus.active.effect
    if getattr(effect, "castings", None) is not None:
        return engine.covers(effect, target, engine.race(context), context)

    return any(value_covers(v, target) for v in bonus.active.chosen)


def _level_bonus(bonus: BonusInForce) -> int:
    """A casting modifier's level bonus at the character's Guild Rank and Rank."""
    effect = bonus.active.effect
    if not isinstance(effect, CastingModifier) or effect.level_bonus is None:
        return 0

    return amount_value(effect.level_bonus, bonus.guild_rank, bonus.rank)


def _option(bonus: BonusInForce) -> CastingOption | None:
    """Another way a casting modifier lets a casting work on a weapon."""
    effect = bonus.active.effect
    return effect.option if isinstance(effect, CastingModifier) else None
