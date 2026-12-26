"""The guild choices the planner tries for a combination (the plan's "Planner + guild
choices" decision): each option, keeping the cheapest; free values only for what's on
the wish list.

- **Choices made on joining** (the Pathfinders' weapon chain, the Wardens' casting
  bonus, an Artisan's trade) are tried option by option, one choice at a time with the
  others kept, so a guild with several choices costs the sum of their options rather
  than their product.
- **Picks naming a skill** (the Temple of Freedom's half-cost skill per 10 Guild Ranks)
  are tried for each wish-list purchase an option covers, one pick at a time.
- A choice is only tried if one of its options could change a wish-list purchase (the
  engine's `covers`); the rest, which only give abilities (a Druid's animal, a Paladin's
  vow), are left unmade.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from ..character import MakeChoice
from ..character.abilities import describe_value
from ..engine import (
    CastingPurchase,
    ChoiceValue,
    CostEngine,
    NotPurchasableError,
    PricingContext,
    Purchase,
    SkillPurchase,
)
from ..rules.effects import Choice, ChoiceOption, ChoiceTiming, ValueKind
from ..rules.names import chain_title, skill_base_name
from ..rules.skill_names import ORDER_SKILLS

JOINING = (ChoiceTiming.ON_JOINING, ChoiceTiming.ON_FIRST_JOINING)
"""Choices made when joining: given on the character's creation."""


@dataclass(frozen=True)
class Pick:
    """One pick made after joining: an option and the value it names."""

    choice: str
    option: str
    value: ChoiceValue

    def event(self) -> MakeChoice:
        """The pick as a timeline event."""
        return MakeChoice(choice=self.choice, option=self.option, value=self.value)

    def describe(self) -> str:
        """The pick in words: "Medical skill: Bind Wounds", "Magic skill: Fire level
        1"."""
        return f"{self.option}: {describe_value(self.value)}"


@dataclass(frozen=True)
class Picks:
    """The choices assumed for a combination."""

    joining: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    """Options chosen on joining, by choice id (`Created.guild_choices`)."""
    later: tuple[Pick, ...] = ()

    def with_joining(self, choice: str, option: str) -> Picks:
        """These picks with a joining choice set to one option."""
        return Picks({**self.joining, choice: [option]}, self.later)

    def with_pick(self, pick: Pick) -> Picks:
        """These picks with one more later pick."""
        return Picks(self.joining, (*self.later, pick))

    def describe(self) -> dict[str, list[str]]:
        """The choices made, by choice id, for a result."""
        found = {k: list(v) for k, v in self.joining.items()}
        for pick in self.later:
            found.setdefault(pick.choice, []).append(pick.describe())

        return found


def tried_choices(
    guild: str,
    context: PricingContext,
    purchases: Sequence[Purchase],
    engine: CostEngine,
) -> list[Choice]:
    """The guild's choices worth trying for these purchases: made on joining with
    options, or picks naming a skill, with an option that could change a purchase."""
    found: list[Choice] = []
    for choice in engine.declared_choices(guild):
        joining = choice.made in JOINING and len(choice.options) >= 2
        skill_pick = choice.value is ValueKind.SKILL and bool(choice.options)
        if (joining or skill_pick) and any(
            covered(option, choice, context, purchases, engine)
            for option in choice.options
        ):
            found.append(choice)

    return found


def covered(
    option: ChoiceOption,
    choice: Choice,
    context: PricingContext,
    purchases: Sequence[Purchase],
    engine: CostEngine,
) -> list[Purchase]:
    """The purchases an option's effects (or the choice's own) could change."""
    race = engine.race(context)
    effects = [*option.effects, *choice.effects]
    found: list[Purchase] = []
    for purchase in purchases:
        try:
            target = engine.target(purchase, context)
        except (KeyError, ValueError, NotPurchasableError):
            continue

        if any(engine.covers(e, target, race, context) for e in effects):
            found.append(purchase)

    return found


def candidate_picks(
    choice: Choice,
    picks: Picks,
    context: PricingContext,
    purchases: Sequence[Purchase],
    engine: CostEngine,
) -> list[Pick]:
    """The next picks worth trying for a choice naming a skill: each option with each
    purchase it covers, leaving out values already picked."""
    chosen = [p.value for p in picks.later if p.choice == choice.id]
    found: list[Pick] = []
    for option in choice.options:
        for purchase in covered(option, choice, context, purchases, engine):
            for value in pick_values(purchase, engine):
                pick = Pick(choice.id, option.label, value)
                if value not in chosen and pick not in found:
                    found.append(pick)

    return found


def pick_values(purchase: Purchase, engine: CostEngine) -> list[ChoiceValue]:
    """What a pick could name to cover a purchase: its skill (a ritual's list and
    level too), or its casting's chain or level of the list."""
    if isinstance(purchase, CastingPurchase):
        casting_list = engine.dataset.casting_list(purchase.casting_list)
        level = casting_list.entry(purchase.entry).level
        return [
            ChoiceValue(
                casting_list=purchase.casting_list, chain=chain_title(purchase.entry)
            ),
            ChoiceValue(casting_list=purchase.casting_list, level=level),
        ]

    if isinstance(purchase, SkillPurchase):
        base = skill_base_name(purchase.skill)
        if base in ORDER_SKILLS:
            value = ChoiceValue(
                skill=base, casting_list=purchase.casting_list, level=purchase.level
            )
            return [value]

        return [ChoiceValue(skill=base)]

    return []
