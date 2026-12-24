"""The cost engine: the CP price of one purchase for a character.

Pure functions of the rules data, the curated guild effects and a `PricingContext`
(race, class or multi-class, Rank, current guild and the school/Path/Sect order). It
knows nothing of the character's history: the character model (M4) works out the
order surcharges, the threshold progress and which purchases come free, and asks the
engine for each price.

Order of operations (Characters and Guilds pages, user rulings):

1. **Level**: a casting's (or school-dependent skill's) level, plus the order surcharge
   for its list (primary +0, secondary +1, ...), plus any guild level shift. A shift
   below level 0 prices at level 0 and halves the cost ("Level 0 spells are at half
   cost").
2. **Class cost** from the race table, for each class; a guild's `cost_as_class` uses
   that class instead.
3. **Multi-class average**: floor of the mean, minimum 1.
4. **Guild reduction**: the best single `cost_multiplier` (floor, minimum 1), never
   below its `floor_class` cost.
5. **Threshold increment** (Enhance Life / Mana, Improve Standing): +1 per full
   threshold of points already bought.

Only the guild the character is currently a member of counts (user ruling). When
several reductions or level shifts from that guild cover one purchase, only the best
one applies. An effect with a `condition` the engine can't check is not applied: its
cheaper price is offered in `Price.conditional`, for the player to confirm.
"""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from ..rules.castings import CastingKind, CastingList, CastingListKind
from ..rules.curation import CuratedItem, Curation, GuildCuration
from ..rules.dataset import DataSet
from ..rules.effects import (
    CastingSelector,
    Choice,
    CostAsClass,
    CostMultiplier,
    Effect,
    LevelShift,
    OrderSurcharge,
    amount_value,
)
from ..rules.formulas import AsSkill, CostFormula, Free, NotAvailable, Variable
from ..rules.models import Race, SkillCost
from ..rules.names import chain_name, skill_base_name
from ..rules.selectors import resolve_skills


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


# Context ---------------------------------------------------------------------------


class GuildMembership(_Model):
    """The guild a character currently belongs to, and the choices made in it."""

    guild: str
    guild_rank: int = Field(default=1, ge=1)
    subtype: str | None = None
    """e.g. "Tree" for a Tree Druid."""
    choices: dict[str, list[str]] = Field(default_factory=dict[str, list[str]])
    """Choice id -> the options picked (one per pick; a choice made several times,
    like the Temple of Freedom's, lists each pick)."""


class PricingContext(_Model):
    """Everything about the character that a price depends on."""

    race: str
    classes: list[str] = Field(min_length=1, max_length=2)
    """One class, or the two classes of a multi-class."""
    rank: int = Field(default=0, ge=0)
    """Character Rank, for effects that start at a Rank."""
    guild: GuildMembership | None = None
    casting_order: dict[str, int] = Field(default_factory=dict[str, int])
    """School / Path / Sect list name -> its order surcharge (primary 0, secondary 1,
    ...; a non-Principle Path's Principles are 1). The primary school is the school
    list with surcharge 0."""


# Purchases -------------------------------------------------------------------------


class SkillPurchase(_Model):
    """One step of a race-table skill, e.g. "Dagger Mastery" or "Toughness" level 3."""

    skill: str
    """The race-table name; "(per level)" may be left off."""
    level: int = 0
    """The level bought, for level-priced skills (Toughness 3, Magic Ritual 2,
    Create Trap 4)."""
    principles: int | None = None
    """p, for Religious Ceremony and Consecrate Item."""
    weapon_chain: str | None = None
    """For skills priced "As Weapon ..." (Subdue Proficiency, Favoured / Chosen
    Weapon): the weapon chain, e.g. "1H Weapon"."""
    casting_list: str | None = None
    """For school / Sect dependent skills (Magic Ritual, Enchant Item, Religious
    Ceremony, Consecrate Item): the list, which sets the order surcharge."""


class CastingPurchase(_Model):
    """One spell or miracle, bought with Learn Spell / Learn Miracle."""

    casting_list: str
    entry: str
    order_list: str | None = None
    """The list whose order surcharge applies, if not this one (a guild list uses the
    list it extends; Triage uses the list it's bought from)."""


class ThresholdStat(StrEnum):
    """The stats whose cost rises with the race's threshold."""

    LIFE = "life"
    MANA = "mana"
    STANDING = "standing"


class StatPurchase(_Model):
    """One point of Enhance Life, Enhance Mana or Improve Standing."""

    stat: ThresholdStat
    bought_before: int = Field(default=0, ge=0)
    """Points of this stat already bought with CP (guild bonuses don't count)."""


_THRESHOLD_SKILLS = {
    ThresholdStat.LIFE: "Enhance Life",
    ThresholdStat.MANA: "Enhance Mana",
    ThresholdStat.STANDING: "Improve Standing",
}


class CombinedPurchase(_Model):
    """Multicast, Combined Prayer or Multitrap: costs the total of its parts' prices
    ("the total CPs for the relevant Learn Spell skills")."""

    skill: str
    parts: list[CastingPurchase | SkillPurchase] = Field(min_length=2)


Purchase = SkillPurchase | CastingPurchase | StatPurchase | CombinedPurchase


# Results ---------------------------------------------------------------------------


class ConditionalPrice(_Model):
    """A cheaper price that applies only if the player confirms a condition."""

    cost: int
    condition: str
    source: str
    """The site text of the bonus offering it."""


class Price(_Model):
    """The price of one purchase."""

    cost: int
    breakdown: list[str]
    """How the cost was reached, step by step, for display."""
    conditional: list[ConditionalPrice] = Field(default_factory=list[ConditionalPrice])


class NotPurchasableError(ValueError):
    """The character can't buy this at any price (e.g. the class's cost is "-")."""


# Engine ----------------------------------------------------------------------------


@dataclass(frozen=True)
class _ActiveEffect:
    """A guild effect that applies to the character, with the text it came from."""

    effect: Effect
    source: str


@dataclass
class _Target:
    """What is being priced: a race-table row at a level, maybe a casting."""

    row: SkillCost
    level: int
    principles: int | None = None
    weapon_chain: str | None = None
    order_list: str | None = None
    """The list whose order surcharge applies (None: no surcharge)."""
    casting: tuple[CastingList, str] | None = None
    """For a casting: its list and entry name."""


_ORDER_SKILLS = (
    "Magic Ritual",
    "Enchant Item",
    "Religious Ceremony",
    "Consecrate Item",
)
"""School / Sect dependent skills with a level, priced with the order surcharge. Read /
Write Runes is school-dependent too but has no level, so no surcharge (user ruling)."""


class CostEngine:
    """Prices purchases from a data set and its curated guild effects."""

    def __init__(self, dataset: DataSet, curation: Curation) -> None:
        """Index the rules data for pricing."""
        self._dataset = dataset
        self._curation = curation
        self._guilds: dict[str, GuildCuration] = {g.guild: g for g in curation.guilds}

    # Public API ------------------------------------------------------------------

    def price(self, purchase: Purchase, context: PricingContext) -> Price:
        """The price of one purchase for this character.

        Raises `NotPurchasableError` if the character's class can't buy it at all, and
        `KeyError` / `ValueError` for unknown names or missing details.
        """
        race = self._race(context)
        effects = list(self._active_effects(context))
        if isinstance(purchase, CombinedPurchase):
            return self._price_combined(purchase, race, context)
        target = self._target(purchase, race, context)
        unconditional = [e for e in effects if e.effect.condition is None]
        price = self._compute(purchase, target, race, context, unconditional)
        offers: list[ConditionalPrice] = []
        for extra in effects:
            condition = extra.effect.condition
            if condition is None or not self._affects(extra, target, race, context):
                continue
            alternative = self._compute(
                purchase, target, race, context, [*unconditional, extra]
            )
            if alternative.cost < price.cost:
                offers.append(
                    ConditionalPrice(
                        cost=alternative.cost, condition=condition, source=extra.source
                    )
                )
        return price.model_copy(update={"conditional": offers})

    def price_all(
        self, purchases: Sequence[Purchase], context: PricingContext
    ) -> list[Price]:
        """Price several purchases, each on its own (e.g. the steps of a chain)."""
        return [self.price(p, context) for p in purchases]

    # Context -------------------------------------------------------------------

    def _race(self, context: PricingContext) -> Race:
        """The context's race, after checking its classes."""
        race = self._dataset.race(context.race)
        unknown = [c for c in context.classes if c not in race.classes]
        if unknown:
            raise ValueError(f"{race.name} has no class {unknown[0]!r}")
        if len(context.classes) == 2:
            if not race.can_multiclass:
                raise ValueError(f"{race.name} characters cannot multi-class")
            if context.classes[0] == context.classes[1]:
                raise ValueError("a multi-class needs two different classes")
        return race

    def _active_effects(self, context: PricingContext) -> Iterator[_ActiveEffect]:
        """The current guild's effects that apply to this character now."""
        membership = context.guild
        if membership is None:
            return
        curation = self._guilds.get(membership.guild)
        if curation is None:
            raise KeyError(f"no curated guild {membership.guild!r}")
        items: list[CuratedItem] = list(curation.bonuses)
        if membership.subtype is not None:
            subtype = curation.subtypes.get(membership.subtype)
            if subtype is None:
                raise KeyError(
                    f"{membership.guild} has no subtype {membership.subtype!r}"
                )
            items += subtype.bonuses
            for option_items in subtype.options.values():
                items += option_items  # each effect names its option (requires_choice)
        _check_choices(curation, context)
        for item in items:
            for effect in self._unfold(item.effects, membership):
                if self._applies_now(effect, context, membership):
                    yield _ActiveEffect(effect, item.text)

    def _unfold(
        self, effects: list[Effect], membership: GuildMembership
    ) -> Iterator[Effect]:
        """Effects with choices replaced by the effects of the options picked."""
        for effect in effects:
            if isinstance(effect, Choice):
                picked = membership.choices.get(effect.id, [])
                for option in effect.options:
                    if option.label in picked:
                        yield from self._unfold(option.effects, membership)
            else:
                yield effect

    @staticmethod
    def _applies_now(
        effect: Effect, context: PricingContext, membership: GuildMembership
    ) -> bool:
        """Whether an effect's timing, class and choice conditions are met."""
        if (
            effect.from_guild_rank is not None
            and membership.guild_rank < effect.from_guild_rank
        ):
            return False
        if effect.from_rank is not None and context.rank < effect.from_rank:
            return False
        if effect.classes and not set(effect.classes) & set(context.classes):
            return False
        required = effect.requires_choice
        return required is None or required.option in membership.choices.get(
            required.id, []
        )

    # Targets -------------------------------------------------------------------

    def _target(
        self, purchase: Purchase, race: Race, context: PricingContext
    ) -> _Target:
        """The race-table row and level a purchase is priced at."""
        if isinstance(purchase, SkillPurchase):
            row = _row(race, purchase.skill)
            order_list = None
            if skill_base_name(row.skill) in _ORDER_SKILLS:
                if purchase.casting_list is None:
                    raise ValueError(f"{row.skill} needs the casting_list it is for")
                order_list = purchase.casting_list
            return _Target(
                row=row,
                level=purchase.level,
                principles=purchase.principles,
                weapon_chain=purchase.weapon_chain,
                order_list=order_list,
            )
        if isinstance(purchase, CastingPurchase):
            casting_list = self._dataset.casting_list(purchase.casting_list)
            entry = casting_list.entry(purchase.entry)
            skill = (
                "Learn Spell"
                if casting_list.casting_kind is CastingKind.SPELL
                else "Learn Miracle"
            )
            order_list = purchase.order_list or (
                casting_list.extends[0] if casting_list.extends else casting_list.name
            )
            return _Target(
                row=_row(race, skill),
                level=entry.level,
                order_list=order_list,
                casting=(casting_list, entry.name),
            )
        if isinstance(purchase, StatPurchase):
            return _Target(row=_row(race, _THRESHOLD_SKILLS[purchase.stat]), level=0)
        raise TypeError(f"cannot price {purchase!r}")

    def _affects(
        self,
        active: _ActiveEffect,
        target: _Target,
        race: Race,
        context: PricingContext,
    ) -> bool:
        """Whether a cost-changing effect covers this target."""
        effect = active.effect
        if isinstance(effect, OrderSurcharge):
            return target.casting is not None and bool(
                _lists_of(target.casting[0]) & set(effect.lists)
            )
        if not isinstance(effect, CostMultiplier | LevelShift | CostAsClass):
            return False
        castings = getattr(effect, "castings", None)
        if target.casting is not None:
            return castings is not None and _casting_matches(
                castings, *target.casting, primary_school=self._primary_school(context)
            )
        if effect.skills is None:
            return False
        if target.row.skill not in resolve_skills(
            effect.skills, race, self._curation.skill_groups
        ):
            return False
        if castings is not None and castings.lists and target.order_list is not None:
            return target.order_list in castings.lists
        return True

    def _primary_school(self, context: PricingContext) -> str | None:
        """The school list with surcharge 0, if any."""
        for name, surcharge in context.casting_order.items():
            if surcharge == 0:
                casting_list = self._dataset.casting_list(name)
                if casting_list.list_kind is CastingListKind.SCHOOL:
                    return name
        return None

    # Pricing -------------------------------------------------------------------

    def _compute(
        self,
        purchase: Purchase,
        target: _Target,
        race: Race,
        context: PricingContext,
        effects: list[_ActiveEffect],
    ) -> Price:
        """The price with exactly these guild effects in force."""
        notes: list[str] = []
        relevant = [e for e in effects if self._affects(e, target, race, context)]
        level, halve = self._effective_level(target, context, relevant, notes)

        as_class = next(
            (e for e in relevant if isinstance(e.effect, CostAsClass)), None
        )
        if as_class is not None:
            assert isinstance(as_class.effect, CostAsClass)
            klass = as_class.effect.as_class
            cost = self._class_cost(race, klass, target, level, notes)
            notes.append(f"{klass} cost (guild): {cost}")
        else:
            costs = [
                self._class_cost(race, c, target, level, notes) for c in context.classes
            ]
            cost = _average(costs)
            if len(costs) == 2:
                notes.append(f"average of {costs[0]} and {costs[1]}: {cost}")

        if halve:
            cost = _reduce(cost, 1, 2)
            notes.append(f"level 0 at half cost: {cost}")

        cost = self._apply_multiplier(cost, target, race, level, relevant, notes)

        if isinstance(purchase, StatPurchase):
            threshold = getattr(race, purchase.stat.value).threshold
            increment = purchase.bought_before // threshold
            if increment:
                cost += increment
                notes.append(
                    f"+{increment} for {purchase.bought_before} points already bought "
                    f"(threshold {threshold}): {cost}"
                )
        return Price(cost=cost, breakdown=notes)

    def _effective_level(
        self,
        target: _Target,
        context: PricingContext,
        relevant: list[_ActiveEffect],
        notes: list[str],
    ) -> tuple[int, bool]:
        """The formula level, and whether a shift below 0 halves the cost."""
        level = target.level
        if target.order_list is not None:
            if target.order_list not in context.casting_order:
                raise ValueError(f"no order surcharge given for {target.order_list!r}")
            surcharge = context.casting_order[target.order_list]
            for active in relevant:
                if isinstance(active.effect, OrderSurcharge):
                    surcharge = max(0, surcharge + active.effect.shift)
                    notes.append(
                        f"order surcharge changed by the guild to +{surcharge}"
                    )
            if surcharge:
                notes.append(
                    f"level {level} + {surcharge} for {target.order_list} order"
                )
            level += surcharge
        shifts = [e.effect.shift for e in relevant if isinstance(e.effect, LevelShift)]
        if shifts:
            shift = min(shifts)
            level += shift
            notes.append(f"guild level shift {shift:+d}: level {level}")
        if level < 0:
            return 0, True
        return level, False

    def _class_cost(
        self, race: Race, klass: str, target: _Target, level: int, notes: list[str]
    ) -> int:
        """One class's cost for the target's row at a level (noted in `notes`)."""
        formula: CostFormula = target.row.costs[klass]
        name = target.row.skill
        if isinstance(formula, AsSkill):
            if target.weapon_chain is None:
                raise ValueError(f"{target.row.skill} needs the weapon_chain it is for")
            step = formula.skill.replace("Weapon ", "")
            reference = _row(race, f"{target.weapon_chain} {step}")
            formula = reference.costs[klass]
            name = f"{target.row.skill} (as {reference.skill})"
        if isinstance(formula, NotAvailable):
            raise NotPurchasableError(
                f"{race.name} {klass}s cannot learn {target.row.skill}"
            )
        if isinstance(formula, Variable):
            raise ValueError(f"{target.row.skill} is priced with a CombinedPurchase")
        if isinstance(formula, Free):
            return 0
        cost = formula.step_cost(level, target.principles)
        notes.append(f"{race.name} {klass} {name}: {formula} -> {cost}")
        return cost

    def _apply_multiplier(
        self,
        cost: int,
        target: _Target,
        race: Race,
        level: int,
        relevant: list[_ActiveEffect],
        notes: list[str],
    ) -> int:
        """The best single guild reduction, never below its floor class's cost."""
        best = cost
        best_note = ""
        for active in relevant:
            effect = active.effect
            if not isinstance(effect, CostMultiplier):
                continue
            reduced = _reduce(cost, effect.factor.numerator, effect.factor.denominator)
            note = f"guild {effect.factor} cost: {reduced}"
            if effect.floor_class is not None:
                floor = self._class_cost(race, effect.floor_class, target, level, [])
                if reduced < floor:
                    reduced = floor
                    note += f" (no lower than {effect.floor_class} cost {floor})"
            if reduced < best:
                best, best_note = reduced, note
        if best_note:
            notes.append(best_note)
        return best

    def _price_combined(
        self, purchase: CombinedPurchase, race: Race, context: PricingContext
    ) -> Price:
        """Multicast / Combined Prayer / Multitrap: the total of the parts' prices."""
        row = _row(race, purchase.skill)
        for klass in context.classes:
            formula = row.costs[klass]
            if isinstance(formula, NotAvailable):
                raise NotPurchasableError(
                    f"{race.name} {klass}s cannot learn {row.skill}"
                )
            if not isinstance(formula, Variable):
                raise ValueError(f"{row.skill} is not priced by its parts")
        parts = [self.price(part, context) for part in purchase.parts]
        cost = sum(p.cost for p in parts)
        notes = [f"{row.skill}: total of the parts {[p.cost for p in parts]} = {cost}"]
        return Price(cost=cost, breakdown=notes)


# Helpers ---------------------------------------------------------------------------


def _row(race: Race, skill: str) -> SkillCost:
    """A race-table row by name, with or without "(per level)"."""
    wanted = skill_base_name(skill)
    for row in race.skills:
        if skill_base_name(row.skill) == wanted:
            return row
    raise KeyError(f"{race.name} has no skill {skill!r}")


def _average(costs: list[int]) -> int:
    """A multi-class cost: floor of the mean, minimum 1 (a single class: its cost)."""
    if len(costs) == 1:
        return costs[0]
    return max(1, math.floor(sum(costs) / len(costs)))


def _reduce(cost: int, numerator: int, denominator: int) -> int:
    """A guild reduction: rounded down, minimum 1 (a free skill stays free)."""
    if cost == 0:
        return 0
    return max(1, cost * numerator // denominator)


def _declared_choices(curation: GuildCuration) -> dict[str, Choice]:
    """Every choice a guild offers (declared once, or inside any item), by id."""

    def walk(effects: list[Effect]) -> Iterator[Choice]:
        for effect in effects:
            if isinstance(effect, Choice):
                yield effect
                for option in effect.options:
                    yield from walk(option.effects)

    items = [
        *curation.bonuses,
        *curation.advanced_training,
        *curation.requirements,
        *curation.restrictions,
    ]
    for subtype in curation.subtypes.values():
        items += subtype.bonuses
        for option_items in subtype.options.values():
            items += option_items
    choices = [*curation.choices, *(c for i in items for c in walk(i.effects))]
    return {c.id: c for c in choices}


def _check_choices(curation: GuildCuration, context: PricingContext) -> None:
    """Refuse picks the guild doesn't allow (unknown options, options for other
    classes, more picks than the choice's count), so a slip can't silently change a
    price."""
    membership = context.guild
    assert membership is not None
    declared = _declared_choices(curation)
    for choice_id, picks in membership.choices.items():
        choice = declared.get(choice_id)
        if choice is None:
            raise ValueError(f"{curation.guild} has no choice {choice_id!r}")
        options = {o.label: o for o in choice.options}
        for pick in picks:
            option = options.get(pick)
            if option is None:
                raise ValueError(
                    f"{curation.guild} choice {choice_id!r} has no option {pick!r} "
                    f"(options: {sorted(options)})"
                )
            if option.classes and not set(option.classes) & set(context.classes):
                raise ValueError(
                    f"{curation.guild} option {pick!r} is only for {option.classes}"
                )
        allowed = amount_value(choice.count, membership.guild_rank, context.rank)
        if len(picks) > allowed:
            raise ValueError(
                f"{curation.guild} choice {choice_id!r} allows {allowed} pick(s) at "
                f"Guild Rank {membership.guild_rank}, not {len(picks)}"
            )


def _lists_of(casting_list: CastingList) -> set[str]:
    """A list's name and the lists it extends (a guild list counts as part of them)."""
    return {casting_list.name, *casting_list.extends}


def _casting_matches(
    selector: CastingSelector,
    casting_list: CastingList,
    entry: str,
    *,
    primary_school: str | None,
) -> bool:
    """Whether a casting selector covers one entry of a list."""
    lists = _lists_of(casting_list)
    if (
        selector.casting_kind is not None
        and casting_list.casting_kind is not selector.casting_kind
    ):
        return False
    if selector.chains and chain_name(entry) not in {
        chain_name(c) for c in selector.chains
    }:
        return False
    if selector.lists:
        return bool(lists & set(selector.lists))
    if selector.own_primary_school:
        return primary_school is not None and primary_school in lists
    if selector.other_than_primary_school:
        return (
            casting_list.list_kind is CastingListKind.SCHOOL
            and primary_school not in lists
        )
    return bool(selector.chains)
