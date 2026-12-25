"""What a character's weapons do with the character's own castings on (the what-if
values; M5b slice 1b, user: "castings the character knows").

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

Effects come from `data/curated/casting_effects.yaml` (`rules.casting_effects`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from enum import StrEnum
from itertools import product

from pydantic import BaseModel, ConfigDict

from ..engine import CastingPurchase, CostEngine
from ..rules.casting_effects import (
    CastingEffect,
    CastingEffects,
    ClawDamage,
    NormalDamage,
    PowerDamage,
    StrengthLevels,
)
from ..rules.castings import CastingKind, CastingLine, CastingList
from ..rules.equipment import DamageMode
from .combat import Boost, WeaponDamage, mode_damage
from .inventory import WeaponItem
from .state import CharacterState

WHAT_IF_DROPS = (0, 1, 2, 3)
"""Levels dropped shown in the what-if: full strength, then 1 hour, 4 hours, 16 hours
(the user's choice)."""

CLAWS = "Claws"
"""The Normal Damage table's claws."""

_NUMBER = re.compile(r"(\d+)$")


class BestFor(StrEnum):
    """What a set of castings is the best for, when castings that can't stack force a
    choice (Blade Sharp or Ice Blade): both options are shown side by side."""

    BOTH = "Normal and Power damage"
    NORMAL = "Normal damage"
    POWER = "Power damage"


class CastingCase(BaseModel):
    """A weapon's damage with castings on for one duration."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    duration: str
    best_for: BestFor
    damage: WeaponDamage
    power: list[str]
    """The Power damage calls the castings add ("Ice 2"), with any targets."""
    castings: list[str]
    """The castings cast, as cast: "Blade Sharp 3", or down-cast "Blade Sharp 4 as
    Blade Sharp 3"."""


class WeaponWhatIf(BaseModel):
    """A weapon used one way, with the character's castings at each duration."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    item: str
    cases: list[CastingCase]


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

    def cast(self, dropped: int) -> tuple[str, int] | None:
        """The entry cast with `dropped` levels dropped, and its number (n); None if
        the chain is too short or it can't be down-cast."""
        if dropped and not self.extendable:
            return None

        index = self.index - dropped
        if index < 0:
            return None

        name = self.line.entries[index].name
        number = _NUMBER.search(name)
        return name, int(number[1]) if number else index + 1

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
    character's castings at full strength and down-cast."""
    known = _known_castings(state, engine)
    found: list[WeaponWhatIf] = []
    items = list(state.inventory)
    claws = [k for k in known if _effects_of(k, ClawDamage)]
    if claws:
        items.append(WeaponItem(weapon=CLAWS))

    for item in items:
        for mode in engine.dataset.weapon(item.weapon).modes:
            cases = [
                case
                for dropped in WHAT_IF_DROPS
                for case in _cases(item, mode, dropped, known, state, engine)
            ]
            if cases:
                found.append(
                    WeaponWhatIf(
                        item=f"{item.label()} ({mode.damage_type})", cases=cases
                    )
                )

    return found


def _cases(
    item: WeaponItem,
    mode: DamageMode,
    dropped: int,
    known: list[_Known],
    state: CharacterState,
    engine: CostEngine,
) -> list[CastingCase]:
    """The best castings for a weapon used one way, at one duration: for the most
    Normal damage and for the most Power damage, side by side when they differ (none
    if nothing applies at that duration)."""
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
    scored: list[tuple[int, int, CastingCase]] = []
    for chosen in _stackable(weapon_casts):
        options = [_options(c.known.effects) for c in chosen]
        for picks in product(*options):
            normal, power, used = _combine(chosen, picks, mode, metal)
            boost = replace(
                person,
                normal=normal.normal,
                normal_source=normal.normal_source,
                raises_strength_limit=normal.raises_strength_limit,
            )
            damage = mode_damage(item, mode, state, engine, boost)
            calls = [_call(p, c, damage) for p, c in power]
            labels = used + person_labels
            best_power = max((p.amount(c.n) for p, c in power), default=0)
            case = CastingCase(
                duration=_duration(dropped, engine),
                best_for=BestFor.BOTH,
                damage=damage,
                power=calls,
                castings=list(dict.fromkeys(labels)),
            )
            if case.castings:
                scored.append((damage.damage, best_power, case))

    if not scored:
        return []

    normal = max(scored, key=lambda s: (s[0], s[1]))
    power = max(scored, key=lambda s: (s[1], s[0]))
    if normal[2] == power[2]:
        return [normal[2]]

    return [
        normal[2].model_copy(update={"best_for": BestFor.NORMAL}),
        power[2].model_copy(update={"best_for": BestFor.POWER}),
    ]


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


def _call(effect: PowerDamage, cast: _Cast, damage: WeaponDamage) -> str:
    """A Power damage call ("Ice 2"), limited to the base if it must be, with its
    targets."""
    amount = effect.amount(cast.n)
    if effect.limited_to_base:
        base = next(
            line.amount for line in damage.lines if line.source.endswith("base")
        )
        amount = min(amount, base)

    against = f" (against {effect.against})" if effect.against else ""
    return f"{effect.call} {amount}{against}"


def _options(effects: CastingEffects) -> list[list[CastingEffect]]:
    """A casting's alternatives: its options' effects, or its one set of effects."""
    if effects.options:
        return [option.effects for option in effects.options]

    return [list(effects.effects)]


def _on_weapon(known: _Known) -> bool:
    """Whether a casting changes a weapon's damage (Normal or Power damage)."""
    return any(
        isinstance(e, NormalDamage | PowerDamage)
        for option in _options(known.effects)
        for e in option
    )


def _effects_of(known: _Known, kind: type) -> list[CastingEffect]:
    """A casting's effects of one type."""
    return [
        e for option in _options(known.effects) for e in option if isinstance(e, kind)
    ]


def _cast(known: _Known, dropped: int) -> _Cast | None:
    """A known casting cast with `dropped` levels dropped (None: it can't be)."""
    cast = known.cast(dropped)
    if cast is None:
        return None

    entry, n = cast
    highest = known.line.entries[known.index].name
    label = entry if not dropped else f"{highest} as {entry}"
    return _Cast(known, entry, n, label)


def _duration(dropped: int, engine: CostEngine) -> str:
    """How long a casting lasts with `dropped` levels dropped."""
    downcasting = engine.dataset.downcasting
    return downcasting.durations[dropped] if dropped else downcasting.from_duration


def _known_castings(state: CharacterState, engine: CostEngine) -> list[_Known]:
    """The character's castings with curated effects: the highest entry known in each
    chain (line)."""
    curated = {
        (list_name, e.casting): e
        for e in engine.curation.casting_effects
        for list_name in e.lists
        if e.effects or e.options
    }
    context = state.context()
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
            highest[key] = _Known(casting_list, line, index, effects, extendable)

    return list(highest.values())
