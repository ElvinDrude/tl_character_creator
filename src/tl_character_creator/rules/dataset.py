"""A complete, versioned set of rules data: races and casting lists."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, model_validator

from .castings import CastingKind, CastingList, CastingListKind, RankToLearn
from .models import Race

DATA_SCHEMA_VERSION = 1
"""Bump when the shape of the data files changes incompatibly."""


class DataSet(BaseModel):
    """A complete, versioned set of rules data."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: int = DATA_SCHEMA_VERSION
    rules_snapshot: date
    """Date the source rules were fetched from the website."""
    races: list[Race]
    castings: list[CastingList]
    nature_sects: list[str]
    """Names of the casting lists that are Sects of the Path of Nature (the Death Sect
    uses the Death Path list)."""
    casting_rank_to_learn: list[RankToLearn]
    """Minimum Rank to learn each spell/miracle level (the same for every list)."""

    @model_validator(mode="after")
    def _check_schema_version(self) -> DataSet:
        """Refuse data written for a different schema version."""
        if self.schema_version != DATA_SCHEMA_VERSION:
            raise ValueError(
                f"data schema version {self.schema_version} is not supported "
                f"(this app reads version {DATA_SCHEMA_VERSION})"
            )
        return self

    @model_validator(mode="after")
    def _check_casting_references(self) -> DataSet:
        """Casting list names are unique, and every list named elsewhere exists."""
        names = [c.name for c in self.castings]
        duplicates = {n for n in names if names.count(n) > 1}
        if duplicates:
            raise ValueError(f"duplicate casting lists: {sorted(duplicates)}")
        for casting_list in self.castings:
            for parent in casting_list.extends:
                if parent not in names:
                    raise ValueError(f"{casting_list.name} extends unknown {parent!r}")
        for sect in self.nature_sects:
            if sect not in names:
                raise ValueError(f"unknown Nature sect list {sect!r}")
        return self

    def race(self, name: str) -> Race:
        """Look up a race by name."""
        for race in self.races:
            if race.name == name:
                return race
        raise KeyError(f"no race {name!r}")

    def casting_list(self, name: str) -> CastingList:
        """Look up a casting list by name."""
        for casting_list in self.castings:
            if casting_list.name == name:
                return casting_list
        raise KeyError(f"no casting list {name!r}")

    def miracle_lists(self) -> list[CastingList]:
        """Every non-guild list of miracles (Paths and Sects)."""
        return [
            c
            for c in self.castings
            if c.casting_kind is CastingKind.MIRACLE
            and c.list_kind is not CastingListKind.GUILD
        ]
