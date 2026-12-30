"""A character's statistics (Life, Mana, Standing, Willpower ...), and the threshold
stats bought with CP (Skills page: Enhance Life, Enhance Mana, Improve Standing)."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from .skill_names import SkillName


class Stat(StrEnum):
    """Character statistics that bonuses change."""

    LIFE = "life"
    MANA = "mana"
    STANDING = "standing"
    WILLPOWER = "willpower"
    TOUGHNESS = "toughness"
    DEXTERITY = "dexterity"
    STRENGTH = "strength"
    DEATH_THRESHOLD = "death_threshold"


ThresholdStat = Literal[Stat.LIFE, Stat.MANA, Stat.STANDING]
"""The stats whose cost rises with the race's threshold (the type; the table is
`THRESHOLD_SKILLS`)."""

THRESHOLD_SKILLS: dict[ThresholdStat, SkillName] = {
    Stat.LIFE: SkillName.ENHANCE_LIFE,
    Stat.MANA: SkillName.ENHANCE_MANA,
    Stat.STANDING: SkillName.IMPROVE_STANDING,
}
"""The threshold stats, in the race tables' order, with the race-table skill that buys
each. A test checks it has every `ThresholdStat`."""

THRESHOLD_STATS: dict[str, ThresholdStat] = {
    skill: stat for stat, skill in THRESHOLD_SKILLS.items()
}
"""The threshold stat each race-table skill buys (e.g. Enhance Mana: Mana)."""
