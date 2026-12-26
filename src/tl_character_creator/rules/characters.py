"""Character creation and advancement (Characters page): the starting CP and the
Monster Points each Character Point costs."""

from __future__ import annotations

STARTING_CP = 20
"""A new character's CP ("A character normally starts with 20 Character Points")."""


def mp_rate(cp_total: int) -> int:
    """MP per CP at this many total CP (Rank 2.1-10: 1, 10.1-20: 2, ...)."""
    return max(1, -(-cp_total // 100))
