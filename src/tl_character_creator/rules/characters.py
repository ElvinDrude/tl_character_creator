"""Character creation and advancement (Characters page): the starting CP and the
Monster Points each Character Point costs."""

from __future__ import annotations

STARTING_CP = 20
"""A new character's CP ("A character normally starts with 20 Character Points")."""


CP_PER_RANK = 10
"""Rank is the total CP / 10, rounded down ("Rank = Total CP / 10")."""


def rank_of(cp: int) -> int:
    """The Rank this many CP make (e.g. 20 CP: Rank 2)."""
    return cp // CP_PER_RANK


def rank_shown(cp: int) -> float:
    """Rank with its decimal place, as players write it (e.g. 436 CP: Rank 43.6);
    the rules use the whole Rank (`rank_of`)."""
    return cp / CP_PER_RANK


def mp_rate(cp_total: int) -> int:
    """MP per CP at this many total CP (Rank 2.1-10: 1, 10.1-20: 2, ...)."""
    return max(1, -(-cp_total // 100))
