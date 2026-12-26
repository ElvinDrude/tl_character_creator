"""Gladiator Points (517): the pool ("one Gladiator point for every 3 Guild Ranks"),
the Daily Power Armour set from it (a guild pick, made again when it changes: R232),
priced by the thresholds of the Gladiator's physical stats, and the points left for
the 15-minute boosts the what-ifs spend. A Gladiator's only Power armour is Gladiator
Points' (R233).

The curated effects name the pool they draw on (`PointBoost.ability`,
`DailyPowerArmour.ability`), so nothing here names it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..engine import CostEngine
from ..rules.effects import (
    Ability,
    DailyPowerArmour,
    OwnPowerArmourOnly,
    PointBoost,
    amount_value,
)
from ..rules.stats import Stat
from .lines import NO_LINE, ValueLine
from .state import CharacterState
from .stats import bonuses_in_force, character_stats


@dataclass(frozen=True)
class DailyArmour:
    """The Daily Power Armour picked: its Power protection, the Gladiator Points it
    costs, and any problems with it."""

    power: ValueLine = NO_LINE
    cost: int = 0
    problems: list[str] = field(default_factory=list[str])


def gladiator_boosts(state: CharacterState, engine: CostEngine) -> list[PointBoost]:
    """The boosts Gladiator Points buy for 15 minutes (Normal and Power damage,
    Strength, Temporary Power Armour, Toughness)."""
    return [
        b.active.effect
        for b in bonuses_in_force(state, engine)
        if isinstance(b.active.effect, PointBoost)
    ]


def gladiator_points(state: CharacterState, engine: CostEngine) -> int:
    """The Gladiator Points pool (0 for a character without one)."""
    drawn = {boost.ability for boost in gladiator_boosts(state, engine)}
    return sum(
        amount_value(b.active.effect.pool, b.guild_rank, b.rank)
        for b in bonuses_in_force(state, engine)
        if isinstance(b.active.effect, Ability)
        and b.active.effect.pool is not None
        and b.active.effect.name in drawn
    )


def daily_power_armour(state: CharacterState, engine: CostEngine) -> DailyArmour:
    """The Daily Power Armour picked, and the Gladiator Points it costs: a problem if
    that's more than the pool."""
    picked = [
        (b.active.effect, value.level)
        for b in bonuses_in_force(state, engine)
        if isinstance(b.active.effect, DailyPowerArmour)
        for value in b.active.chosen
        if value.level
    ]
    if not picked:
        return DailyArmour()

    effect, amount = picked[-1]
    stats = character_stats(state, engine)
    levels = {
        Stat.WILLPOWER: stats.willpower,
        Stat.TOUGHNESS: stats.toughness,
        Stat.DEXTERITY: stats.dexterity,
    }
    cost = effect.cost(amount, [levels[stat] for stat in effect.stats])
    pool = gladiator_points(state, engine)
    problems: list[str] = []
    if cost > pool:
        problems.append(
            f"Daily Power Armour {amount} costs {cost} {effect.ability} (has {pool})"
        )

    line = ValueLine(source="Daily Power Armour", amount=amount)
    return DailyArmour(power=line, cost=cost, problems=problems)


def gladiator_points_left(state: CharacterState, engine: CostEngine) -> int:
    """The Gladiator Points left after Daily Power Armour (never below 0)."""
    spent = daily_power_armour(state, engine).cost
    return max(gladiator_points(state, engine) - spent, 0)


def only_gladiator_power_armour(state: CharacterState, engine: CostEngine) -> bool:
    """Whether the character's only Power armour is Gladiator Points' (R233)."""
    return any(
        isinstance(b.active.effect, OwnPowerArmourOnly)
        for b in bonuses_in_force(state, engine)
    )
