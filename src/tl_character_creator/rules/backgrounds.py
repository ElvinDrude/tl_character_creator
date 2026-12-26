"""Backgrounds (Backgrounds page): a character's background decides which background
skills they may choose for free.

"A character may choose their Background at any time, but it may not be changed once
chosen." Free background skills (4 up to Rank 10, one more every 10 Ranks) must be
ones "their background has access to"; bought ones (5 CP each) "can be from any
background". Each skill has three levels, Proficiency, Expertise and Mastery, bought
or chosen one at a time.
"""

from __future__ import annotations

from .frozen import FrozenModel
from .skill_names import MasteryStep

BACKGROUND_LEVELS = (
    MasteryStep.PROFICIENCY,
    MasteryStep.EXPERTISE,
    MasteryStep.MASTERY,
)
"""A background skill's levels; a purchase's `level` is the index (0 Proficiency)."""


FREE_BACKGROUND_SKILLS = 4
"""Free background skill levels up to Rank 10 (Backgrounds page)."""


def free_background_allowance(rank: int) -> int:
    """Free background skill levels allowed at a Rank: 4, plus one every 10 Ranks
    from Rank 10 ("an additional free background skill every 10 Ranks, starting at
    Rank 10, 20, 30")."""
    return FREE_BACKGROUND_SKILLS + rank // 10


class Background(FrozenModel):
    """A background and the background skills it has access to."""

    name: str
    skills: list[str]
