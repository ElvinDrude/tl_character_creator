"""Pricing: the CP price of one purchase for a character.

Pure functions of the rules data, the curated guild effects and a `PricingContext`
(race, class or multi-class, Rank, current guild and the school/Path/Sect order). It
knows nothing of the character's history: the character model (M4) works out the
order surcharges, the threshold progress and which purchases come free, and asks for
each price.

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
6. **Path changes**: +1 per change of Path (on the final price, user ruling); a free
   skill stays free.

When several reductions or level shifts from the guild cover one purchase, only the
best one applies. An effect with a `condition` the engine can't check is not applied:
its cheaper price is offered in `Price.conditional`, for the player to confirm.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from pydantic import Field

from ..rules.effects import (
    CostAsClass,
    CostMultiplier,
    LevelShift,
    OrderSurcharge,
    RaceStatChange,
)
from ..rules.formulas import AsSkill, CostFormula, Free, NotAvailable, Variable
from ..rules.frozen import FrozenModel
from ..rules.models import Race
from .base import ActiveEffect, RulesView, Target, lists_of, value_covers
from .context import (
    THRESHOLD_SKILLS,
    CombinedPurchase,
    PricingContext,
    Purchase,
    StatPurchase,
)


class ConditionalPrice(FrozenModel):
    """A cheaper price that applies only if the player confirms a condition."""

    cost: int
    condition: str
    source: str
    """The site text of the bonus offering it."""


class Price(FrozenModel):
    """The price of one purchase."""

    cost: int
    breakdown: list[str]
    """How the cost was reached, step by step, for display."""
    conditional: list[ConditionalPrice] = Field(default_factory=list[ConditionalPrice])


class NotPurchasableError(ValueError):
    """The character can't buy this at any price (e.g. the class's cost is "-")."""


_THRESHOLD_SKILL_BY_STAT = {s.value: k for s, k in THRESHOLD_SKILLS.items()}
"""Stat name -> the skill that buys it, for the threshold stats."""

COST_EFFECTS = (
    CostMultiplier,
    LevelShift,
    CostAsClass,
    OrderSurcharge,
    RaceStatChange,
)

_REDUCTIONS = (CostMultiplier, LevelShift, CostAsClass)
"""Guild cost reductions, which a Kingdom Favour tuition doesn't combine with."""


class Pricer(RulesView):
    """Prices purchases."""

    def price(self, purchase: Purchase, context: PricingContext) -> Price:
        """The price of one purchase for this character.

        Raises `NotPurchasableError` if the character's class can't buy it at all, and
        `KeyError` / `ValueError` for unknown names or missing details.
        """
        race = self.race(context)
        if isinstance(purchase, CombinedPurchase):
            return self._price_combined(purchase, race, context)

        target = self.target(purchase, context)
        relevant = [
            e
            for e in self.cost_effects(context)
            if self.affects(e, target, race, context)
        ]
        if context.cost_as is not None:  # a Kingdom Favour tuition: no guild reductions
            relevant = [e for e in relevant if not isinstance(e.effect, _REDUCTIONS)]

        unconditional = [e for e in relevant if e.effect.condition is None]
        price = self._compute(purchase, target, race, context, unconditional)
        offers: list[ConditionalPrice] = []
        for extra in relevant:
            condition = extra.effect.condition
            if condition is None:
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

    def cost_effects(self, context: PricingContext) -> list[ActiveEffect]:
        """The effects in force that can change a price (`COST_EFFECTS`)."""
        return [e for e in self.effects(context) if isinstance(e.effect, COST_EFFECTS)]

    def affects(
        self, active: ActiveEffect, target: Target, race: Race, context: PricingContext
    ) -> bool:
        """Whether a cost-changing effect covers this target."""
        effect = active.effect
        if isinstance(effect, RaceStatChange):
            skill = _THRESHOLD_SKILL_BY_STAT.get(effect.stat.value)
            return effect.threshold is not None and skill == target.row.skill

        if isinstance(effect, OrderSurcharge):
            return target.casting is not None and bool(
                lists_of(target.casting[0]) & set(effect.lists)
            )

        if isinstance(effect, CostMultiplier) and effect.only_chosen:
            if not any(value_covers(v, target) for v in active.chosen):
                return False

        return self.covers(effect, target, race, context)

    def _compute(
        self,
        purchase: Purchase,
        target: Target,
        race: Race,
        context: PricingContext,
        relevant: list[ActiveEffect],
    ) -> Price:
        """The price with exactly these guild effects in force."""
        notes: list[str] = []
        level, halve = self._effective_level(target, context, relevant, notes)

        as_class = next(
            (e.effect for e in relevant if isinstance(e.effect, CostAsClass)), None
        )
        if context.cost_as is not None:
            klass = context.cost_as
            cost = self._class_cost(race, klass, target, level, notes)
            notes.append(f"{klass} base cost (Kingdom Favour tuition): {cost}")
        elif as_class is not None:
            klass = as_class.as_class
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
            for active in relevant:  # e.g. a Barbarian Berserker's Life Threshold 45
                if (
                    isinstance(active.effect, RaceStatChange)
                    and active.effect.threshold
                ):
                    threshold = active.effect.threshold

            bonus = context.threshold_bonus.get(purchase.stat.value, 0)
            if bonus:
                threshold += bonus
                notes.append(f"threshold +{bonus} (Kingdom Favour): {threshold}")

            increment = purchase.bought_before // threshold
            if increment:
                cost += increment
                notes.append(
                    f"+{increment} for {purchase.bought_before} points already bought "
                    f"(threshold {threshold}): {cost}"
                )

        if context.path_changes and cost:
            cost += context.path_changes
            notes.append(f"+{context.path_changes} for changing Path: {cost}")

        return Price(cost=cost, breakdown=notes)

    @staticmethod
    def _effective_level(
        target: Target,
        context: PricingContext,
        relevant: list[ActiveEffect],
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

    @staticmethod
    def _class_cost(
        race: Race, klass: str, target: Target, level: int, notes: list[str]
    ) -> int:
        """One class's cost for the target's row at a level (noted in `notes`)."""
        formula: CostFormula = target.row.costs[klass]
        name = target.row.skill
        if isinstance(formula, AsSkill):
            if target.weapon_chain is None:
                raise ValueError(f"{target.row.skill} needs the weapon type it is for")

            step = formula.skill.replace("Weapon ", "")
            reference = race.skill(f"{target.weapon_chain} {step}")
            formula = reference.costs[klass]
            name = f"{target.row.skill} (as {reference.skill})"

        if isinstance(formula, NotAvailable):
            raise NotPurchasableError(
                f"{race.name} {klass}s cannot learn {target.row.skill}"
            )

        if isinstance(formula, Variable):
            raise ValueError(f"{target.row.skill} is priced with a CombinedPurchase")

        if isinstance(formula, Free):
            notes.append(f"{race.name} {klass} {name}: free")
            return 0

        cost = formula.step_cost(level, target.principles)
        notes.append(f"{race.name} {klass} {name}: {formula} -> {cost}")
        return cost

    def _apply_multiplier(
        self,
        cost: int,
        target: Target,
        race: Race,
        level: int,
        relevant: list[ActiveEffect],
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
        row = race.skill(purchase.skill)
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


def _average(costs: list[int]) -> int:
    """A multi-class cost: floor of the mean, minimum 1 (a single class: its cost). A
    skill free for both classes stays free."""
    if len(costs) == 1 or not any(costs):
        return costs[0]

    return max(1, math.floor(sum(costs) / len(costs)))


def _reduce(cost: int, numerator: int, denominator: int) -> int:
    """A guild reduction: rounded down, minimum 1 (a free skill stays free)."""
    if cost == 0:
        return 0

    return max(1, cost * numerator // denominator)
