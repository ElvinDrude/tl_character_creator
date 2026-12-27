"""What a character's weapons do with the character's own castings on, and with
their abilities in use (the what-if values; M5b slices 1b and 1c, user: "castings the
character knows").

For each weapon (and claws, if the character knows Claw Hand), each way it's used:
the damage with the best of the character's castings cast at full strength (15
minutes), and down-cast to last longer ("Spells and miracles with a 15 minute duration
can be extended by dropping the level of effect": 1 hour, 4 hours, 16 hours).

- The castings, down-casting, stacking groups and guild casting modifiers are
  `character.whatif.castings`'s.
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
  counts (Strength: "not cumulative with ... any Strength increasing skill"),
  whatever the weapon castings.
- A cast weapon skill step (the Spellsword's "1H Weapon <skill>", "2H Weapon
  <skill>", "Throwing <skill>") is on the character too: for a weapon of its types,
  the higher of it and the character's own step counts, for the step's damage, for
  being skilled (Power damage; Backstab and Sniping) and against halving.
- Claws: Claw Hand's level is their base (R169).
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

from dataclasses import dataclass, replace
from itertools import product

from ...engine import CostEngine
from ...rules.casting_effects import (
    CastingEffect,
    ClawDamage,
    NormalDamage,
    PowerDamage,
    StrengthLevels,
    WeaponSkill,
)
from ...rules.effects import (
    PointBoost,
    PointBoostKind,
)
from ...rules.equipment import (
    DamageMode,
    Material,
    WeaponKind,
)
from ...rules.frozen import FrozenModel
from ...rules.skill_names import step_number
from ...rules.stats import Stat
from ..combat import (
    Boost,
    PowerCall,
    WeaponDamage,
    focus_line,
    mode_damage,
    power_call,
    skilled_with,
    weapon_step,
)
from ..gladiator_points import gladiator_boosts, gladiator_points_left
from ..inventory import WeaponItem
from ..lines import NO_LINE, ValueLine
from ..state import CharacterState
from .abilities import abilities_in_use
from .castings import (
    WHAT_IF_DROPS,
    BestFor,
    Cast,
    Known,
    best_cast,
    casts_at,
    duration_of,
    effects_of,
    options_of,
    permanent_castings,
    side_by_side,
    stackable,
    what_if_castings,
)

CLAWS = "Claws"
"""The Normal Damage table's claws."""


class WeaponCase(FrozenModel):
    """A weapon's damage with castings on for one duration, and abilities in use."""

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


class WeaponWhatIf(FrozenModel):
    """A weapon used one way, with the character's castings at each duration and
    abilities in use."""

    item: str
    cases: list[WeaponCase]


@dataclass(frozen=True)
class _Variant:
    """One way to use an ability: what it adds to the damage, and how it's shown."""

    boost: Boost
    """Only the ability fields (`base_bonus`, `strength_bonus`, `power`, and a
    `strength` the ability gives) are set."""
    label: str


_NO_ABILITY = (_Variant(Boost(), ""),)
"""Rows with castings alone."""


def weapon_what_if(state: CharacterState, engine: CostEngine) -> list[WeaponWhatIf]:
    """Each inventory weapon (and claws from Claw Hand), each way it's used, with the
    character's castings at full strength and down-cast; then with each ability in use
    (Berserk Rage, Gladiator Points), with and without castings. Items' Permanent
    castings are in every row; a row they alone make is the plain sheet's.
    Items' castings to activate are offered at full strength only (R236)."""
    known = what_if_castings(state, engine)
    found: list[WeaponWhatIf] = []
    items = [item for item in state.inventory if isinstance(item, WeaponItem)]
    claws = [k for k in known if effects_of(k, ClawDamage)]
    if claws:
        items.append(WeaponItem(weapon=CLAWS))

    for item in items:
        for mode in engine.dataset.weapon(item.weapon).modes:
            situations = [
                _NO_ABILITY,
                *_strength_abilities(state, engine),
                *_gladiator_points(item, mode, state, engine),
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


def plain_weapon_damage(
    item: WeaponItem, state: CharacterState, engine: CostEngine
) -> list[WeaponDamage]:
    """The Normal damage a weapon does, each way it's used, with the inventory's
    Permanent castings, which are "always active": the best of them as the what-if
    combines castings (R237), their Power damage calls with the weapon's own."""
    known = permanent_castings(state, engine)
    found: list[WeaponDamage] = []
    for mode in engine.dataset.weapon(item.weapon).modes:
        cases = _cases(item, mode, 0, known, _NO_ABILITY, state, engine, plain=True)
        if not cases:  # claws without Claw Hand
            found.append(mode_damage(item, mode, state, engine))
            continue

        best = cases[0]  # the best for Normal damage, or for both
        found.append(best.damage.model_copy(update={"power": best.power}))

    return found


def _strength_abilities(
    state: CharacterState, engine: CostEngine
) -> list[tuple[_Variant, ...]]:
    """Each ability that changes Strength while in use: Strength levels on the skill
    (e.g. Berserk Rage, Greater Berserk Rage: R177), or a Strength that counts like a
    cast one, if higher than the character's (e.g. Noble Sacrifice's Double Strength:
    R231)."""
    found: list[tuple[_Variant, ...]] = []
    for ability in abilities_in_use(state, engine):
        added = ValueLine(source=ability.ability, amount=ability.level(Stat.STRENGTH))
        at_least = ValueLine(
            source=ability.ability, amount=ability.minimum(Stat.STRENGTH)
        )
        if added.amount or at_least.amount:
            boost = Boost(strength_bonus=added, strength=at_least)
            label = f"{ability.ability} ({ability.duration})"
            found.append((_Variant(boost, label),))

    return found


def _gladiator_points(
    item: WeaponItem, mode: DamageMode, state: CharacterState, engine: CostEngine
) -> list[tuple[_Variant, ...]]:
    """Gladiator Points' boosts, as two variants (R175): every point split between
    Normal damage and Strength for the most Normal damage on this weapon, and every
    point on Power damage; the points Daily Power Armour sets aside aren't spent
    (R232)."""
    points = gladiator_points_left(state, engine)
    kinds = {boost.boost: boost for boost in gladiator_boosts(state, engine)}
    if not points or not kinds:
        return []

    variants: list[_Variant] = []
    normal = _gladiator_normal(points, kinds, item, mode, state, engine)
    if normal is not None:
        variants.append(normal)

    power = kinds.get(PointBoostKind.POWER_DAMAGE)
    units = power.most_units(points) if power else 0
    skilled = skilled_with(engine.dataset.weapon(item.weapon), state)
    if power and units and skilled:
        boost = Boost(power=PowerCall(call=power.call or "", amount=units))
        label = f"{power.ability} ({power.duration}): {power.call} {units}"
        variants.append(_Variant(boost, label))

    return [tuple(variants)] if variants else []


def _gladiator_normal(
    points: int,
    kinds: dict[PointBoostKind, PointBoost],
    item: WeaponItem,
    mode: DamageMode,
    state: CharacterState,
    engine: CostEngine,
) -> _Variant | None:
    """The split of the Gladiator Points left between Normal damage and Strength
    levels that does the most Normal damage with this weapon (fewer Strength levels on
    a tie); None if neither can be bought."""
    normal = kinds.get(PointBoostKind.NORMAL_DAMAGE)
    strength = kinds.get(PointBoostKind.STRENGTH)
    ability = next(iter(kinds.values())).ability
    best: tuple[int, _Variant] | None = None
    levels = 0
    while strength is not None or levels == 0:
        spent = strength.units_cost(levels) if strength else 0
        if spent > points:
            break

        units = normal.most_units(points - spent) if normal else 0
        if units or levels:
            boost = Boost(
                base_bonus=ValueLine(source=ability, amount=units),
                strength_bonus=ValueLine(source=ability, amount=levels),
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
    known: list[Known],
    variants: tuple[_Variant, ...],
    state: CharacterState,
    engine: CostEngine,
    plain: bool = False,
) -> list[WeaponCase]:
    """The best castings (and choice of the ability's variants) for a weapon used one
    way, at one duration: for the most Normal damage and for the most Power damage,
    side by side when they differ. Down-cast rows need castings of the character's
    own (or an item's to activate); a row with none of them nor abilities is the
    sheet's plain damage (with Permanent castings), so it isn't shown unless `plain`.
    Without a skill for the weapon, it can't do Power damage, so no Power castings
    count. A casting on an item is only on that item."""
    casts = [c for c in casts_at(known, dropped) if c.known.applies_to(item)]
    permanent = {c.label for c in casts if c.known.permanent}
    kind = engine.dataset.weapon(item.weapon)
    claws = kind.name == CLAWS
    base = best_cast(casts, ClawDamage) if claws else None
    if claws and base is None:
        return []

    strength = max(
        (
            ValueLine(source=c.label, amount=c.n)
            for c in casts
            if effects_of(c.known, StrengthLevels)
        ),
        key=lambda line: (line.amount, line.source),
        default=NO_LINE,
    )
    # What's on the character (Strength) and the claws' base, whatever the weapon
    # castings.
    skill = _skill_cast(casts, kind, state)
    person = Boost(strength=strength, base=base or NO_LINE, skill=skill)
    person_labels = [
        line.source for line in (strength, person.base, skill) if line.source
    ]
    skilled = skilled_with(kind, state) or skill.amount > 0
    weapon_casts = [] if claws else [c for c in casts if _on_weapon(c.known, skilled)]
    material = item.made_of(kind)
    rules = engine.dataset.weapon_skills
    focus = focus_line(item, kind, state, rules)
    converts = skilled and focus is not None and focus.amount > 0
    conversions = (False, True) if converts else (False,)
    scored: list[tuple[tuple[int, ...], tuple[int, ...], WeaponCase]] = []
    for chosen in stackable(weapon_casts):
        options = [options_of(c.known) for c in chosen]
        for picks, variant, convert in product(
            product(*options), variants, conversions
        ):
            normal, power, used = _combine(chosen, picks, mode, material, skilled)
            ability = variant.boost
            boost = replace(
                person,
                normal=normal.normal,
                raises_strength_limit=normal.raises_strength_limit,
                base_bonus=ability.base_bonus,
                strength=max(
                    person.strength, ability.strength, key=lambda line: line.amount
                ),
                strength_bonus=ability.strength_bonus,
                power=ability.power,
                focus_to_power=convert,
            )
            damage = mode_damage(item, mode, state, engine, boost)
            calls = damage.power + [_call(p, c, damage) for p, c in power]
            castings = list(dict.fromkeys(used + person_labels))
            abilities = [variant.label] if variant.label else []
            if convert and focus is not None:
                abilities.append(f"{focus.source} bonus as {rules.focus_call}")

            cast = [c for c in castings if c not in permanent]
            case = WeaponCase(
                duration=duration_of(dropped, engine) if cast else None,
                best_for=BestFor.BOTH,
                damage=damage,
                power=calls,
                castings=castings,
                abilities=abilities,
            )
            best_power = max((call.amount for call in calls), default=0)
            scored.append(
                ((damage.damage, best_power), (best_power, damage.damage), case)
            )

    if not scored:
        return []

    return [
        case.model_copy(update={"best_for": best_for})
        for case, best_for in side_by_side(scored)
        if plain or _shown(case, permanent, dropped)
    ]


def _shown(case: WeaponCase, permanent: set[str], dropped: int) -> bool:
    """Whether a row adds anything to the sheet's plain damage (which has the
    Permanent castings): other castings, or (at full strength) abilities. Casting
    nothing competes with every row, so a casting that's worse than none (one
    displacing a stronger Permanent casting) isn't shown."""
    cast = [c for c in case.castings if c not in permanent]
    return bool(cast) or (bool(case.abilities) and not dropped)


def _combine(
    chosen: list[Cast],
    picks: tuple[list[CastingEffect], ...],
    mode: DamageMode,
    material: Material,
    skilled: bool,
) -> tuple[Boost, list[tuple[PowerDamage, Cast]], list[str]]:
    """The best Normal damage and the Power damage these castings (with these options)
    give a weapon used one way (Power damage only if `skilled` with it), and the
    castings that count."""
    normal = Boost()
    power: list[tuple[PowerDamage, Cast]] = []
    used: list[str] = []
    for cast, effects in zip(chosen, picks, strict=True):
        for effect in effects:
            if isinstance(effect, NormalDamage) and _fits(effect, mode, material):
                amount = effect.amount(cast.n)
                if amount > normal.normal.amount:
                    normal = Boost(
                        normal=ValueLine(source=cast.label, amount=amount),
                        raises_strength_limit=effect.raises_strength_limit,
                    )
            elif isinstance(effect, PowerDamage) and skilled and effect.suits(material):
                if effect.amount(cast.n) > 0:
                    power.append((effect, cast))
                    used.append(cast.label)

    if normal.normal.source:
        used.insert(0, normal.normal.source)

    return normal, power, used


def _fits(effect: NormalDamage, mode: DamageMode, material: Material) -> bool:
    """Whether a Normal damage casting can be on a weapon used this way (Blade Sharp:
    Sharp damage; Bludgeon: Blunt; Shillelagh: non-metal)."""
    if effect.damage_type is not None and effect.damage_type is not mode.damage_type:
        return False

    return effect.suits(material)


def _call(effect: PowerDamage, cast: Cast, damage: WeaponDamage) -> PowerCall:
    """A Power damage call ("Ice 2"), limited to the base (with quality: R163, R173)
    if it must be, with its targets."""
    amount = effect.amount(cast.n)
    if effect.limited_to_base:
        amount = min(amount, damage.base)

    return power_call(effect, amount)


def _skill_cast(
    casts: list[Cast], kind: WeaponKind, state: CharacterState
) -> ValueLine:
    """The best cast weapon skill step for one of the kind's weapon types (e.g. "1H
    Weapon Specialisation" for a sword), by number, if it's higher than the
    character's own step (NO_LINE otherwise)."""
    best = max(
        (
            ValueLine(source=cast.label, amount=cast.n)
            for cast in casts
            for effect in effects_of(cast.known, WeaponSkill)
            if isinstance(effect, WeaponSkill)
            and set(effect.weapon_types) & set(kind.weapon_types)
        ),
        key=lambda line: line.amount,
        default=NO_LINE,
    )
    return best if best.amount > step_number(weapon_step(kind, state)) else NO_LINE


def _on_weapon(known: Known, skilled: bool) -> bool:
    """Whether a casting changes a weapon's damage: Normal damage, or Power damage if
    the character is `skilled` with the weapon."""
    kinds = (NormalDamage, PowerDamage) if skilled else (NormalDamage,)
    return any(isinstance(e, kinds) for option in options_of(known) for e in option)
