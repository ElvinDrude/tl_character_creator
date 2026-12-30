"""Typed models for races and their skill-cost tables.

Data files are YAML and validated through these models on load.
"""

from __future__ import annotations

from collections.abc import Sequence
from enum import StrEnum

from pydantic import Field, PrivateAttr, model_validator

from .formulas import (
    Formula,
    Free,
)
from .frozen import FrozenModel
from .names import skill_base_name
from .stats import Stat, ThresholdStat


class RestrictionKind(StrEnum):
    """What kind of permission a restricted skill needs (from the site's colours)."""

    RESTRICTED = "restricted"
    """Brown on the site: the character's Guild must teach it."""
    REQUEST = "request"
    """Red on the site: it must be requested from the Character Ref, always, even if
    the guild teaches it."""


class Restriction(FrozenModel):
    """A restriction on learning a skill, from the coloured markers on the site.

    `from_level`: if set, only levels at or above this are restricted ("Level 5+");
    otherwise the whole skill is.
    """

    kind: RestrictionKind
    from_level: int | None = None


class StatBlock(FrozenModel):
    """A race's starting value for Life, Mana or Standing, and its threshold.

    Each full threshold block bought raises the CP cost per point by 1.
    """

    start: int
    threshold: int


class SkillCost(FrozenModel):
    """One row of a race's skill-cost table: the cost formula for each class."""

    skill: str
    site_name: str | None = None
    """The race page's own name for this skill, if it differs (e.g. OutKingdom
    "Read/Write Runes" for "Read/Write School Runes")."""
    category: str
    costs: dict[str, Formula]
    restrictions: list[Restriction] = Field(default_factory=list[Restriction])
    note: str | None = None
    """Explanatory text from the table, e.g. "l = spell level"."""

    def cost_text(self, classes: Sequence[str]) -> str | None:
        """Its cost formula in words: a class's (e.g. "6 x level"), or a
        multi-class's two averaged, as they're priced (e.g. "average of Warrior 6 x
        level and Scout 4 x level"; one if they're the same); None if the table has
        none for the class."""
        formulas = [(name, self.costs[name]) for name in classes if name in self.costs]
        if not formulas:
            return None

        if len({str(formula) for _, formula in formulas}) == 1:
            return str(formulas[0][1])

        each = " and ".join(f"{name} {formula}" for name, formula in formulas)
        return f"average of {each}"


class Race(FrozenModel):
    """A playable race: starting stats, available classes and skill costs."""

    name: str
    death_threshold: int
    life: StatBlock
    mana: StatBlock
    standing: StatBlock
    classes: list[str]
    """Base classes available, in table column order."""
    can_multiclass: bool = True
    skills: list[SkillCost]
    _rows: dict[str, SkillCost] = PrivateAttr(default_factory=dict[str, SkillCost])
    """The rows by base name (rows are looked up for every purchase)."""

    def stat_block(self, stat: ThresholdStat) -> StatBlock:
        """The race's start and threshold for a threshold stat."""
        blocks = {
            Stat.LIFE: self.life,
            Stat.MANA: self.mana,
            Stat.STANDING: self.standing,
        }
        return blocks[stat]

    def model_post_init(self, context: object, /) -> None:
        """Index the rows by base name: the first row of a name, as a scan would
        find."""
        for row in self.skills:
            self._rows.setdefault(skill_base_name(row.skill), row)

    @model_validator(mode="after")
    def _every_skill_costs_every_class(self) -> Race:
        """Every skill row must give a cost for exactly this race's classes."""
        for row in self.skills:
            missing = set(self.classes) - set(row.costs)
            extra = set(row.costs) - set(self.classes)
            if missing or extra:
                raise ValueError(
                    f"{self.name} / {row.skill}: classes missing {sorted(missing)}, "
                    f"unexpected {sorted(extra)}"
                )

        return self

    def free_rows(self, classes: Sequence[str]) -> list[SkillCost]:
        """The rows free for these classes: every character of the race knows them
        from creation (Recognise Creature Proficiency)."""
        return [
            row
            for row in self.skills
            if all(isinstance(row.costs[c], Free) for c in classes)
        ]

    def skill(self, name: str) -> SkillCost:
        """A skill row by name, with or without the table's "(per level)"."""
        row = self._rows.get(skill_base_name(name))
        if row is None:
            raise KeyError(f"{self.name} has no skill {name!r}")

        return row
