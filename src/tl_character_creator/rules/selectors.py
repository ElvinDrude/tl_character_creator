"""Resolve skill and casting selectors to the skills and castings they cover.

Used to check the curated effects (every name must exist) and, later, by the cost
engine to decide whether an effect applies to a purchase.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from .castings import CastingList
from .effects import CastingSelector, SkillSelector, StepSet
from .models import Race
from .names import MASTERY_STEPS, chain_name, skill_base_name


class SkillGroups(BaseModel):
    """Hand-curated groups of skill chains (`data/curated/skill_groups.yaml`).

    The site uses phrases like "Melee Weapon skills" without defining them; the
    groups record the user's rulings.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    groups: dict[str, list[str]]
    """Group name -> chain names (e.g. melee_weapons -> [1H Weapon, Dagger, ...])."""
    basic_weapon_extras: list[str]
    """Skills in "basic weapon skills" besides the chain steps (Subdue, ...)."""
    weapon_adept: str
    """The Weapon Adept skill, added by `steps: all`."""


def _chain_steps(selector: SkillSelector) -> list[str]:
    """The chain steps a selector's `steps` / `up_to` allow."""
    steps: list[str] = list(MASTERY_STEPS)
    if isinstance(selector.steps, list):
        unknown = set(selector.steps) - set(MASTERY_STEPS)
        if unknown:
            raise ValueError(f"unknown chain steps {sorted(unknown)}")

        steps = list(selector.steps)

    if selector.up_to is not None:
        if selector.up_to not in MASTERY_STEPS:
            raise ValueError(f"unknown step {selector.up_to!r} in up_to")

        highest = MASTERY_STEPS.index(selector.up_to)
        steps = [s for s in steps if MASTERY_STEPS.index(s) <= highest]

    return steps


def resolve_skills(
    selector: SkillSelector, race: Race, groups: SkillGroups
) -> list[str]:
    """The race-table skill names a selector covers, in table order.

    Raises `ValueError` for any name, category, group, chain or step that doesn't
    exist, so curation typos are caught.
    """
    by_base = {skill_base_name(row.skill): row.skill for row in race.skills}
    categories = {row.category for row in race.skills}

    def table_name(name: str) -> str:
        """The race-table name for a skill given with or without "(per level)"."""
        found = by_base.get(skill_base_name(name))
        if found is None:
            raise ValueError(f"unknown skill {name!r}")

        return found

    chosen: set[str] = {table_name(n) for n in [*selector.names, *selector.include]}
    for category in selector.category:
        if category not in categories:
            raise ValueError(f"unknown skill category {category!r}")

        chosen |= {row.skill for row in race.skills if row.category == category}

    chains = list(selector.chain)
    for group in selector.group:
        if group not in groups.groups:
            raise ValueError(f"unknown skill group {group!r}")

        chains += groups.groups[group]

    steps = _chain_steps(selector)
    for chain in chains:
        if f"{chain} Proficiency" not in by_base:
            raise ValueError(f"unknown skill chain {chain!r}")

        chosen |= {table_name(f"{chain} {step}") for step in steps}

    if chains and selector.steps in (StepSet.BASIC, StepSet.ALL):
        chosen |= {table_name(n) for n in groups.basic_weapon_extras}

    if chains and selector.steps is StepSet.ALL:
        chosen.add(table_name(groups.weapon_adept))

    chosen -= {table_name(n) for n in selector.exclude}
    return [row.skill for row in race.skills if row.skill in chosen]


def resolve_castings(
    selector: CastingSelector, castings: list[CastingList]
) -> list[tuple[str, str]]:
    """The castings a selector covers, as (list name, entry name) pairs; empty for
    `own_primary_school` / `other_than_primary_school`, which depend on the character.

    Pairs, because the same entry name can appear in several lists ("Mend (T)" is an
    Earth spell and an Order miracle) and they are priced differently.

    `lists` and `chains` together mean "these chains, within these lists";
    `casting_kind` narrows either to spells or miracles. Raises `ValueError` for an
    unknown list, or a chain with no match.
    """
    by_name = {c.name: c for c in castings}
    unknown = [n for n in selector.lists if n not in by_name]
    if unknown:
        raise ValueError(f"unknown casting list {unknown[0]!r}")

    pool = [by_name[n] for n in selector.lists] if selector.lists else castings
    if selector.casting_kind is not None:
        pool = [c for c in pool if c.casting_kind is selector.casting_kind]

    if not selector.chains:
        found = [
            (c.name, e.name) for c in pool for line in c.lines for e in line.entries
        ]
        return list(dict.fromkeys(found)) if selector.lists else []

    entries: list[tuple[str, str]] = []
    for chain in selector.chains:
        wanted = chain_name(chain)
        matches = [
            (c.name, e.name)
            for c in pool
            for line in c.lines
            for e in line.entries
            if chain_name(e.name) == wanted
        ]
        if not matches:
            raise ValueError(f"unknown casting chain {chain!r}")

        entries += matches

    return list(dict.fromkeys(entries))
