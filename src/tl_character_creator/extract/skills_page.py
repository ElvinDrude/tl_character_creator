"""Read the Skills page's prerequisites between skills, its Adept abilities and the
skills some Paths can't have.

The page is a list of `<dt>` skill names, each with a `<dd>` description:

- a paragraph "The skill X must already have been taken." (or "must have already
  been taken") names a prerequisite. Ones naming a `<placeholder>` ("The skill
  <Melee Weapon> Proficiency ... in the weapon type") are chain steps, which the
  character model checks itself, so they're skipped.
- an Adept's description lists abilities as paragraphs starting with a `<cite>` name,
  then "Level: n" and an optional "Prerequisites: ..." line.
- a sentence "cannot be taken by characters who follow the Path of Life, Justice or
  Freedom and a character cannot follow the Path of ... once ..." names the Paths.

Every skill named must be a row of the race tables, so a renamed skill fails the
extraction rather than silently dropping a rule.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from bs4 import Tag

from tl_character_creator.rules.models import Race
from tl_character_creator.rules.names import skill_base_name
from tl_character_creator.rules.paths import PATHS
from tl_character_creator.rules.skill_rules import (
    AdeptAbility,
    PathRestriction,
    SkillPrerequisite,
)

from .pages import SnapshotPages, text

SKILLS_PAGE = "Skills"
"""The Skills page's base title (its "(New)" version while there is one)."""

_NEEDS = re.compile(
    r"The skill (?P<needs>[^<>]+?)(?: skill)? must (?:already have|have already) "
    r"been taken\.?$"
)
"""The page's prerequisite sentence, with a skill name (not a `<placeholder>`)."""

_LEVEL = re.compile(r"^Level:\s*(\d+)$")
_PREREQUISITES = re.compile(r"^Prerequisites:\s*(.+?)\.?$")

_PATHS_BARRED = re.compile(
    r"cannot be taken by characters who follow the Path of (?P<paths>[^.]+?) and a "
    r"character cannot follow the Path of (?P=paths) once"
)
"""The page's sentence on Paths a skill can't be combined with."""

ADEPTS = ("Weapon Adept", "Armour Adept", "Magic Adept", "Miracle Adept")
"""The Adept skills whose abilities are listed on the page."""


@dataclass(frozen=True)
class SkillPageRules:
    """What the Skills page says beyond the cost tables."""

    prerequisites: list[SkillPrerequisite]
    adept_abilities: list[AdeptAbility]
    path_restrictions: list[PathRestriction]


def extract_skill_rules(pages: SnapshotPages, race: Race) -> SkillPageRules:
    """The Skills page's prerequisites between skills, its Adept abilities and its
    Path restrictions. Skill names are checked against `race`'s cost table (every race
    has the same rows)."""
    soup = pages.soup(SKILLS_PAGE)
    rows = {skill_base_name(s.skill) for s in race.skills}
    prerequisites: list[SkillPrerequisite] = []
    abilities: list[AdeptAbility] = []
    restrictions: list[PathRestriction] = []
    for dt in soup.find_all("dt"):
        dd = dt.find_next_sibling("dd")
        if not isinstance(dd, Tag):
            continue

        skill = text(dt)
        for paragraph in dd.find_all("p"):
            match = _NEEDS.match(text(paragraph))
            if match:
                needs = match["needs"]
                _check_row(skill, rows)
                _check_row(needs, rows)
                prerequisites.append(SkillPrerequisite(skill=skill, needs=needs))

        if skill in ADEPTS:
            _check_row(skill, rows)
            abilities += _abilities(skill, dd)

        barred = _PATHS_BARRED.search(text(dd))
        if barred:
            _check_row(skill, rows)
            paths = _path_names(barred["paths"], skill)
            restrictions.append(PathRestriction(skill=skill, paths=paths))

    return SkillPageRules(prerequisites, abilities, restrictions)


def _path_names(listed: str, skill: str) -> list[str]:
    """The Paths in "Life, Justice or Freedom", each checked to be a Path."""
    names = [n.strip() for n in re.split(r",| or | and ", listed) if n.strip()]
    for name in names:
        if name not in PATHS:
            raise ValueError(f"{skill}: {name!r} isn't a Path")

    return names


def _abilities(adept: str, dd: Tag) -> list[AdeptAbility]:
    """The abilities listed in an Adept's description."""
    found: list[AdeptAbility] = []
    for paragraph in dd.find_all("p"):
        cite = paragraph.find("cite")
        if not isinstance(cite, Tag):
            continue

        lines = [" ".join(s.split()) for s in paragraph.get_text("\n").split("\n")]
        lines = [line for line in lines if line]
        name, rest = lines[0], lines[1:]
        level = next((_LEVEL.match(line) for line in rest if _LEVEL.match(line)), None)
        if level is None:
            raise ValueError(f"{adept} {name}: no 'Level: n' line")

        needs = next(
            (_PREREQUISITES.match(line) for line in rest if _PREREQUISITES.match(line)),
            None,
        )
        prerequisites = needs[1] if needs else None
        found.append(
            AdeptAbility(
                adept=adept,
                name=name,
                level=int(level[1]),
                prerequisites=None if prerequisites == "None" else prerequisites,
            )
        )

    return found


def _check_row(skill: str, rows: set[str]) -> None:
    """Fail if a skill named on the page isn't a race-table row."""
    if skill not in rows:
        raise ValueError(f"Skills page names {skill!r}, which isn't in the cost tables")
