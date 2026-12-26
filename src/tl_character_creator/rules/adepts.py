"""Curated checks for the Adept abilities' prerequisites (`data/curated/adepts.yaml`).

The Skills page's abilities and their prerequisite text are extracted
(`DataSet.adept_abilities`); what the text means is curated here, quoting it, so the
curation check reports text that changes:

- `uses_of`: "For each use of Undodgeable you buy, you must have bought a corresponding
  use of Swift": at least as many uses of each named ability, for the same weapon type
  or chain.
- `needs_any`: one of these skills ("Any of Chain, Banded or Plate Expertise"): a
  race-table row (at a level), or any chain of a skill group at a step.
- An Adept's general rules: abilities that can't be bought for some weapon types
  (`not_for`: Disarm isn't for Fist or Claw), and abilities missile weapons needn't
  learn first (`missile_skips`: Swift and Piercing).
"""

from __future__ import annotations

from pydantic import Field

from .dataset import DataSet
from .frozen import FrozenModel
from .names import skill_base_name
from .selectors import SkillGroups
from .skill_names import MasteryStep
from .weapons import WeaponType


class SkillNeed(FrozenModel):
    """A race-table row that meets a prerequisite (at `level`, for a level skill)."""

    skill: str
    level: int = 0


class GroupNeed(FrozenModel):
    """Any chain of a skill group, at a step, that meets a prerequisite."""

    group: str
    step: MasteryStep


Need = SkillNeed | GroupNeed
"""A skill that meets a prerequisite."""


class AbilityRules(FrozenModel):
    """What an ability's prerequisite text means."""

    text: str
    """The page's prerequisite text, as extracted."""
    uses_of: list[str] = Field(default_factory=list[str])
    needs_any: list[Need] = Field(default_factory=list[Need])


class ExcludedTypes(FrozenModel):
    """Weapon types an ability can't be bought for, with the text saying so."""

    text: str
    types: list[WeaponType]


class MissileSkips(FrozenModel):
    """Abilities that missile weapons needn't have bought first."""

    text: str
    abilities: list[str]


class AdeptCuration(FrozenModel):
    """The curated rules for one Adept skill."""

    adept: str
    abilities: dict[str, AbilityRules] = Field(default_factory=dict[str, AbilityRules])
    not_for: dict[str, ExcludedTypes] = Field(default_factory=dict[str, ExcludedTypes])
    missile_skips: MissileSkips | None = None


def check_adepts(
    dataset: DataSet, adepts: list[AdeptCuration], groups: SkillGroups
) -> tuple[list[str], list[str], list[str]]:
    """Stale, uncurated and invalid entries of the Adept curation."""
    stale: list[str] = []
    uncurated: list[str] = []
    invalid: list[str] = []
    curated = {
        (a.adept, name): rules for a in adepts for name, rules in a.abilities.items()
    }
    extracted = {(a.adept, a.name): a for a in dataset.adept_abilities}
    rows = {skill_base_name(s.skill) for r in dataset.races for s in r.skills}
    for key, ability in extracted.items():
        rules = curated.get(key)
        if ability.prerequisites is not None and rules is None:
            uncurated.append(f"{key[0]} {key[1]}: {ability.prerequisites!r}")
        elif rules is not None and rules.text != ability.prerequisites:
            stale.append(f"{key[0]} {key[1]}: now {ability.prerequisites!r}")

    for (adept, name), rules in curated.items():
        if (adept, name) not in extracted:
            stale.append(f"{adept}: no ability {name!r}")
            continue

        invalid += [
            f"{adept} {name}: unknown ability {other!r}"
            for other in rules.uses_of
            if (adept, other) not in extracted
        ]
        for need in rules.needs_any:
            if isinstance(need, SkillNeed):
                if skill_base_name(need.skill) not in rows:
                    invalid.append(f"{adept} {name}: unknown skill {need.skill!r}")
            elif need.group not in groups.groups:
                invalid.append(f"{adept} {name}: unknown group {need.group!r}")

    for adept in adepts:
        names = [
            *adept.not_for,
            *(adept.missile_skips.abilities if adept.missile_skips else []),
        ]
        invalid += [
            f"{adept.adept}: unknown ability {n!r}"
            for n in names
            if (adept.adept, n) not in extracted
        ]

    return stale, uncurated, invalid
