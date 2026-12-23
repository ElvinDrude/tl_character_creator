"""Typed models for the TonyLARP rules data (races and their skill-cost tables).

Data files are YAML and validated through these models on load.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .formulas import Formula

DATA_SCHEMA_VERSION = 1
"""Bump when the shape of the data files changes incompatibly."""


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class RestrictionKind(StrEnum):
    """What kind of permission a restricted skill needs (from the site's colours)."""

    RESTRICTED = "restricted"
    """Brown on the site: the character's Guild must teach it."""
    REQUEST = "request"
    """Red on the site: it must be requested from the Character Ref, always, even if
    the guild teaches it."""


class Restriction(_Model):
    """A restriction on learning a skill, from the coloured markers on the site.

    ``from_level``: if set, only levels at or above this are restricted ("Level 5+");
    otherwise the whole skill is.
    """

    kind: RestrictionKind
    from_level: int | None = None


class StatBlock(_Model):
    """A race's starting value for Life, Mana or Standing, and its threshold.

    Each full threshold block bought raises the CP cost per point by 1.
    """

    start: int
    threshold: int


class SkillCost(_Model):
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


class Race(_Model):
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

    @model_validator(mode="after")
    def _every_skill_costs_every_class(self) -> Race:
        for row in self.skills:
            missing = set(self.classes) - set(row.costs)
            extra = set(row.costs) - set(self.classes)
            if missing or extra:
                raise ValueError(
                    f"{self.name} / {row.skill}: classes missing {sorted(missing)}, "
                    f"unexpected {sorted(extra)}"
                )
        return self

    def skill(self, name: str) -> SkillCost:
        """Look up a skill row by name."""
        for row in self.skills:
            if row.skill == name:
                return row
        raise KeyError(f"{self.name} has no skill {name!r}")


class DataSet(_Model):
    """A complete, versioned set of rules data."""

    schema_version: int = DATA_SCHEMA_VERSION
    rules_snapshot: date
    """Date the source rules were fetched from the website."""
    races: list[Race]

    @model_validator(mode="after")
    def _check_schema_version(self) -> DataSet:
        if self.schema_version != DATA_SCHEMA_VERSION:
            raise ValueError(
                f"data schema version {self.schema_version} is not supported "
                f"(this app reads version {DATA_SCHEMA_VERSION})"
            )
        return self

    def race(self, name: str) -> Race:
        """Look up a race by name."""
        for race in self.races:
            if race.name == name:
                return race
        raise KeyError(f"no race {name!r}")
