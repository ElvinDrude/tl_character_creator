"""Abilities in use, for the what-if values: the stat levels an ability adds while
it's used (`stat_while`), e.g. Berserk Rage's Strength, Greater Berserk Rage's
Toughness, the Sacrifices' Dexterity and Toughness, Self Preservation's. They come
from the guild's bonuses (current and kept) and the officer's rank abilities.

An ability's effects are used together (e.g. all of a Major's Self Preservation boosts
at once: R229), and an ability another in force improves on isn't offered (e.g. Noble
Sacrifice once Heroic Sacrifice is gained: R230).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from ...engine import CostEngine
from ...rules.effects import BoostedStat, StatWhile
from ...rules.stats import Stat
from ..ranks import rank_items
from ..state import CharacterState
from ..stats import bonuses_in_force


@dataclass
class AbilityInUse:
    """One ability's stat levels while it's in use."""

    ability: str
    duration: str
    levels: dict[BoostedStat, int] = field(default_factory=dict[BoostedStat, int])
    """Levels added to each stat."""
    minimums: dict[BoostedStat, int] = field(default_factory=dict[BoostedStat, int])
    """The level each stat is at least, counting only if higher than the character's
    own (e.g. Noble Sacrifice's Double Strength: R231)."""

    def level(self, stat: BoostedStat) -> int:
        """The levels it adds to a stat (0 if none)."""
        return self.levels.get(stat, 0)

    def minimum(self, stat: BoostedStat) -> int:
        """The level a stat is at least (0 if none)."""
        return self.minimums.get(stat, 0)

    def label(self, stats: tuple[BoostedStat, ...]) -> str:
        """How it's shown, with what it adds to these stats: "Noble Sacrifice (15
        minutes, then the Bladesinger dies): +2 Dexterity, +1 Toughness"."""
        parts = [f"+{self.level(s)} {s.title()}" for s in stats if self.level(s)]
        return ability_label(self.ability, self.duration, parts)


def ability_label(ability: str, duration: str, parts: Sequence[str] = ()) -> str:
    """An ability in use as a what-if row shows it: its name, how long it lasts,
    and what it adds (e.g. "Gladiator's Strength (1 hour): +2 Normal damage")."""
    added = f": {', '.join(parts)}" if parts else ""
    return f"{ability} ({duration}){added}"


def abilities_in_use(state: CharacterState, engine: CostEngine) -> list[AbilityInUse]:
    """Each ability that adds stat levels while it's used, with its levels summed,
    leaving out abilities that another in force supersedes."""
    effects = [b.active.effect for b in bonuses_in_force(state, engine)]
    effects += [e for _, items in rank_items(state, engine) for _, e in items]
    boosts = [e for e in effects if isinstance(e, StatWhile)]
    superseded = {name for boost in boosts for name in boost.supersedes}
    found: dict[str, AbilityInUse] = {}
    for boost in boosts:
        if boost.ability in superseded:
            continue

        ability = found.setdefault(
            boost.ability, AbilityInUse(ability=boost.ability, duration=boost.duration)
        )
        if boost.minimum:
            minimum = max(ability.minimum(boost.stat), boost.levels)
            ability.minimums[boost.stat] = minimum
        else:
            ability.levels[boost.stat] = ability.level(boost.stat) + boost.levels

    return list(found.values())


ARMOUR_STATS: tuple[BoostedStat, ...] = (Stat.DEXTERITY, Stat.TOUGHNESS)
"""The stats an ability in use changes on the armour sheet."""
