"""Backgrounds (Backgrounds page): a character's background decides which background
skills they may choose for free.

"A character may choose their Background at any time, but it may not be changed once
chosen." Free background skills (4 up to Rank 10, one more every 10 Ranks) must be
ones "their background has access to"; bought ones (5 CP each) "can be from any
background". Each skill has three levels, Proficiency, Expertise and Mastery, bought
or chosen one at a time.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from .skill_names import MasteryStep

BACKGROUND_LEVELS = (
    MasteryStep.PROFICIENCY,
    MasteryStep.EXPERTISE,
    MasteryStep.MASTERY,
)
"""A background skill's levels; a purchase's `level` is the index (0 Proficiency)."""


class Background(BaseModel):
    """A background and the background skills it has access to."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    skills: list[str]
