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
what-if (`character.whatif.weapons`).
"""

from __future__ import annotations

from dataclasses import dataclass

from ..engine import CostEngine, SkillPurchase
from ..engine.details import (
    FavouredDetail,
    WeaponDetail,
)
from ..rules.casting_effects import NormalDamage, PowerDamage
from ..rules.effects import Ability, DedicatedWeapon, amount_value
from ..rules.equipment import (
    DamageMode,
    DamageType,
    Quality,
    StrengthClass,
    WeaponCategory,
    WeaponKind,
)
from ..rules.frozen import FrozenModel
from ..rules.skill_names import (
    MasteryStep,
    SkillChain,
    SkillName,
    chain_step,
    step_number,
)
from ..rules.skill_rules import WeaponSkillRules
from ..rules.weapons import BACKSTAB_TYPES, WEAPON_CHAINS
from .inventory import WeaponFocus, WeaponItem
from .lines import NO_LINE, ValueLine, capped_line
from .state import CharacterState
from .stats import (
    best_step,
    bonuses_in_force,
    character_stats,
)


class PowerCall(FrozenModel):
    """A Power damage call on a hit ("Ice 2"), with the targets it works against."""

    call: str
    amount: int
    against: str | None = None
    """Only these targets ("Undead and extra planar creatures of ..."): R170."""

    def label(self) -> str:
        """The call as shown: "Holy 2 (against Undead ...)"."""
        against = f" (against {self.against})" if self.against else ""
        return f"{self.call} {self.amount}{against}"


NO_POWER = PowerCall(call="", amount=0)
"""No Power damage (no ability adding any)."""


class WeaponDamage(FrozenModel):
    """A weapon's Normal damage, used one way, with how it's made up."""

    item: str
    """The item's label ("Superior 1H Sword")."""
    damage_type: DamageType
    damage: int
    base: int
    """The weapon's base Normal damage with its quality: castings add at most this
    much (R163)."""
    lines: list[ValueLine]
    skilled: bool
    """Whether the character has a skill for the weapon (without one, it's halved)."""
    soft: bool
    """Soft damage (fists): no bruising damage."""
    power: list[PowerCall]
    """Power damage calls: the weapon's own (a dedicated Bless), and an ability's
    (Gladiator Points, Favoured / Chosen Weapon's bonus as Mystic damage). None
    without a skill: "In order to do Power damage with a weapon, the character must
    be proficient in the weapon" (The System)."""
    surprise: ValueLine = NO_LINE
    """A surprise attack: the Normal damage Backstab (one-handed weapons, daggers,
    fists and claws) or Sniping (missile and thrown weapons) adds against an opponent
    whose back is turned, or who is Stunned or helpless; it needs a skill for the
    weapon ("You must be at least Proficient in the weapon you are wielding")."""

    @property
    def with_surprise(self) -> int:
        """The Normal damage with a surprise attack (Backstab or Sniping)."""
        return self.damage + self.surprise.amount


@dataclass(frozen=True)
class Boost:
    """What castings and abilities add to a weapon's damage (the what-if,
    `character.whatif.weapons`): a Normal damage casting (at most the base, with
    quality: R163), maybe raising the Strength limit by what it adds (R162); a cast
    Strength (the higher of it and the skill counts: it's "not cumulative with any
    Strength increasing skill"); the claws' base from Claw Hand (R169); an ability's
    base bonus (Gladiator Points: not capped, raising the Strength limit: R175, R176),
    Strength levels on the skill (Rage, Gladiator Points: R177) and Power damage;
    Favoured / Chosen Weapon's bonus as Power damage (R180, R181); a cast weapon skill
    step (e.g. the Spellsword's "1H Weapon Specialisation": the higher of it and the
    character's own step counts)."""

    normal: ValueLine = NO_LINE
    """A casting's Normal damage (at most the base)."""
    raises_strength_limit: bool = False
    strength: ValueLine = NO_LINE
    """Levels of a cast Strength."""
    base: ValueLine = NO_LINE
    """A base replacing the kind's (Claw Hand's level for claws)."""
    base_bonus: ValueLine = NO_LINE
    """An ability's bonus to the base (not capped)."""
    strength_bonus: ValueLine = NO_LINE
    """Levels an ability adds to the Strength skill."""
    power: PowerCall = NO_POWER
    """An ability's Power damage."""
    focus_to_power: bool = False
    """Favoured / Chosen Weapon's bonus converted to Power damage."""
    skill: ValueLine = NO_LINE
    """A cast weapon skill step, by number (`MasteryStep.number`: Specialisation 2)."""


@dataclass(frozen=True)
class _Dedication:
    """What a dedicated weapon has: its quality, and its casting's Normal damage and
    Power damage calls."""

    quality: Quality
    normal: int
    label: str
    """The dedication as shown: "Dedicated weapon (Strengthen 2)"."""
    power: list[PowerCall]


def power_call(effect: PowerDamage, amount: int) -> PowerCall:
    """A casting's Power damage call ("Ice 2"), with the targets it works against."""
    return PowerCall(call=effect.call, amount=amount, against=effect.against)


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
    base = boost.base.amount or mode.damage
    source = boost.base.source if boost.base.amount else kind.name
    lines = [ValueLine(source=f"{source} base", amount=base)]
    dedication = _dedication(item, kind, state, engine)
    grade = item.quality if dedication is None else dedication.quality
    quality = engine.dataset.quality.weapon[grade]
    if quality:
        why = "" if grade is item.quality else " (dedicated)"
        lines.append(ValueLine(source=f"{grade} quality{why}", amount=quality))

    focus = focus_line(item, kind, state, rules)
    if focus is not None:
        lines.append(focus)

    step = weapon_step(kind, state)
    step_source = f"weapon {step}"
    if boost.skill.amount > step_number(step):
        step = MasteryStep.numbered(boost.skill.amount)
        step_source = f"weapon {step} ({boost.skill.source})"

    if step is not None and rules.step_damage[step]:
        lines.append(ValueLine(source=step_source, amount=rules.step_damage[step]))

    if boost.base_bonus.amount:  # not capped by the base (R175)
        lines.append(boost.base_bonus)

    wanted, raises_limit = boost.normal, boost.raises_strength_limit
    if dedication is not None and dedication.normal > wanted.amount:  # R179
        wanted = ValueLine(source=dedication.label, amount=dedication.normal)
        raises_limit = False

    line = capped_line(wanted, base + quality)  # at most the base (R163)
    if line.amount:
        lines.append(line)

    normal = line.amount

    row = rules.strength_for(kind.strength_class)
    skill_levels = character_stats(state, engine).strength
    bonus = boost.strength_bonus
    boosted = skill_levels + bonus.amount  # Rage: on the skill (R177)
    cast = boost.strength.amount
    levels = max(boosted, cast)  # a cast Strength doesn't add to the skill
    strength = levels * row.per_level
    if strength:
        limit = (
            base + quality + (focus.amount if focus else 0) + boost.base_bonus.amount
        )
        limit += normal if raises_limit else 0
        name = "Strength"
        if cast > boosted:
            name = boost.strength.source
        elif bonus.amount:
            name = f"Strength +{bonus.amount} ({bonus.source})"

        line = capped_line(
            ValueLine(source=name, amount=strength),
            limit if row.limited_to_base else strength,
        )
        if line.amount:
            lines.append(line)

    calls = dict[str, int]()
    skilled = step is not None
    if skilled and boost.focus_to_power and focus is not None and focus.amount > 0:
        # Only the bonus turns to Power damage: the Strength limit keeps it (R181).
        calls[rules.focus_call] = focus.amount
        lines.append(
            ValueLine(
                source=f"{focus.source} as {rules.focus_call}", amount=-focus.amount
            )
        )

    if skilled and boost.power.amount:  # stacks with the Favoured / Chosen bonus's
        call = boost.power.call
        calls[call] = calls.get(call, 0) + boost.power.amount

    total = sum(line.amount for line in lines)
    if not skilled:
        halved = total // 2
        lines.append(ValueLine(source="no skill: halved", amount=halved - total))
        total = halved

    return WeaponDamage(
        item=item.label(),
        damage_type=mode.damage_type,
        damage=max(total, 0),
        base=base + quality,
        lines=lines,
        skilled=skilled,
        soft=kind.soft,
        power=[
            *(dedication.power if dedication and skilled else []),
            *(PowerCall(call=call, amount=amount) for call, amount in calls.items()),
        ],
        surprise=_surprise(kind, state, rules) if skilled else NO_LINE,
    )


def _surprise(
    kind: WeaponKind, state: CharacterState, rules: WeaponSkillRules
) -> ValueLine:
    """What Backstab (a one-handed melee weapon, a dagger, a fist or claws) or Sniping
    (a missile or thrown weapon) adds with this weapon, at the character's step."""
    if kind.category is WeaponCategory.MELEE:
        if not set(kind.weapon_types) & set(BACKSTAB_TYPES):
            return NO_LINE

        chain, extras = SkillChain.BACKSTAB, rules.backstab
    else:
        chain, extras = SkillChain.SNIPING, rules.sniping

    step = best_step(state, chain)
    if step is None:
        return NO_LINE

    return ValueLine(source=chain_step(chain, step), amount=extras[step])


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


def skilled_with(kind: WeaponKind, state: CharacterState) -> bool:
    """Whether the character has a skill for a weapon: without one, its damage is
    halved and it can't do Power damage."""
    return weapon_step(kind, state) is not None


def weapon_step(kind: WeaponKind, state: CharacterState) -> MasteryStep | None:
    """The best weapon skill step owned for any of the kind's weapon types (None: no
    skill). Claws have no skill chain for player characters (R125), so they're never
    halved: they count as Proficiency (R169)."""
    found: list[MasteryStep] = []
    for weapon_type in kind.weapon_types:
        chain = WEAPON_CHAINS[weapon_type]
        if chain is None:
            return MasteryStep.PROFICIENCY

        step = best_step(
            state,
            chain,
            lambda d, t=weapon_type: isinstance(d, WeaponDetail) and d.type is t,
        )
        found += [step] if step is not None else []

    return max(found, key=lambda step: step.position, default=None)


def focus_line(
    item: WeaponItem, kind: WeaponKind, state: CharacterState, rules: WeaponSkillRules
) -> ValueLine | None:
    """Favoured / Chosen Weapon's change to the base: the Chosen bonus for the weapon
    marked Chosen, the Favoured bonus for one marked Favoured (or Chosen), each with a
    purchase for its style; the Chosen penalty for any other weapon once a Chosen
    Weapon is owned (R212)."""
    styles: dict[str, set[object]] = {}
    for owned in state.held():
        purchase = owned.purchase
        if isinstance(purchase, SkillPurchase) and isinstance(
            purchase.detail, FavouredDetail
        ):
            styles.setdefault(purchase.skill, set()).add(purchase.detail.type)

    types = set(kind.weapon_types)
    chosen = styles.get(SkillName.CHOSEN_WEAPON, set())
    if item.focus is WeaponFocus.CHOSEN and types & chosen:
        return ValueLine(source=SkillName.CHOSEN_WEAPON, amount=rules.chosen_bonus)

    favoured = styles.get(SkillName.FAVOURED_WEAPON, set())
    if item.focus is not None and types & favoured:
        return ValueLine(source=SkillName.FAVOURED_WEAPON, amount=rules.favoured_bonus)

    if chosen:
        return ValueLine(
            source="a Chosen Weapon elsewhere", amount=rules.chosen_elsewhere
        )

    return None
