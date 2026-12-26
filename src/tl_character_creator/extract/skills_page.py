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

from bs4 import BeautifulSoup, Tag

from tl_character_creator.rules.equipment import StrengthClass
from tl_character_creator.rules.models import Race
from tl_character_creator.rules.names import skill_base_name
from tl_character_creator.rules.paths import PATHS
from tl_character_creator.rules.skill_names import (
    ADEPT_ROWS,
    MasteryStep,
    SkillChain,
    SkillName,
)
from tl_character_creator.rules.skill_rules import (
    AdeptAbility,
    ArmourSkillRules,
    PathRestriction,
    ShieldSkillRules,
    SkillPrerequisite,
    StrengthDamage,
    WeaponSkillRules,
)

from .pages import (
    SnapshotPages,
    cells,
    definitions,
    own_text,
    text,
)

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

_STEP_DAMAGE = re.compile(r"do (\d+) additional points of damage")
_WEAPON_STEP = re.compile(r"^<(?:Melee|Throwing|Missile) Weapon> (?P<step>.+)$")
_SURPRISE_STEP = re.compile(r"^(?P<chain>Backstab|Sniping) (?P<step>.+)$")
_SURPRISE_DAMAGE = re.compile(
    r"Increases the Normal damage a character does .*?by (\d+)"
)
_INCREASED = re.compile(r"base damage for the specified weapon is increased by (\d+)")
_REDUCED = re.compile(r"base damage reduced by (\d+)")
_ARMOUR_STEP = re.compile(r"^<Armour> (?P<step>.+)$")
_STEP_PROTECTION = re.compile(
    r"Increases the Normal protection granted by the type of the armour by (\d+)"
)
_ARMOUR_CAP = re.compile(r"cannot exceed (\w+) the base Normal protection")
_LAYERS_PLUS = re.compile(r"sum of the two armour types plus (\w+)")
_LAYERS_STEP = re.compile(r"needs to have learnt (\w+) in both")
_SHIELD_STEP = re.compile(r"^<Shield> (?P<step>.+)$")
_STEP_BREAKAGE = re.compile(r"damage required to break the shield by (\d+)")
_SMALL_SHIELD = re.compile(
    r"small shield has a surface area less than (\d+) square feet"
)
_SHIELD_STRENGTH = re.compile(
    r"Each additional (\d+) square feet, or part thereof, above (\d+) square feet "
    r"requires the character to have a level of strength"
)
_MANOEUVRE = re.compile(r"reduces a character.s Dexterity Penalty by (\d+)")
_TRANSCEND = re.compile(
    r"casting penalty for wearing metal armour.* by (\d+) per level"
)
_NUMBER_WORDS = {"one": 1, "two": 2, "double": 2, "three": 3, "triple": 3}
"""Numbers the page writes as words ("plus one", "double the base")."""
_CONVERTED = re.compile(
    r"convert the bonus Normal damage from (?:Favoured|Chosen) Weapon to (\w+) damage"
)


@dataclass(frozen=True)
class SkillPageRules:
    """What the Skills page says beyond the cost tables."""

    prerequisites: list[SkillPrerequisite]
    adept_abilities: list[AdeptAbility]
    path_restrictions: list[PathRestriction]
    weapons: WeaponSkillRules
    armours: ArmourSkillRules
    shields: ShieldSkillRules


def extract_skill_rules(pages: SnapshotPages, race: Race) -> SkillPageRules:
    """The Skills page's prerequisites between skills, its Adept abilities and its
    Path restrictions. Skill names are checked against `race`'s cost table (every race
    has the same rows)."""
    soup = pages.soup(SKILLS_PAGE)
    rows = {skill_base_name(s.skill) for s in race.skills}
    prerequisites: list[SkillPrerequisite] = []
    abilities: list[AdeptAbility] = []
    restrictions: list[PathRestriction] = []
    for dt, dd in definitions(soup):
        skill = text(dt)
        for paragraph in dd.find_all("p"):
            match = _NEEDS.match(text(paragraph))
            if match:
                needs = match["needs"]
                _check_row(skill, rows)
                _check_row(needs, rows)
                prerequisites.append(SkillPrerequisite(skill=skill, needs=needs))

        if skill in ADEPT_ROWS:
            _check_row(skill, rows)
            abilities += _abilities(skill, dd)

        barred = _PATHS_BARRED.search(text(dd))
        if barred:
            _check_row(skill, rows)
            paths = _path_names(barred["paths"], skill)
            restrictions.append(PathRestriction(skill=skill, paths=paths))

    return SkillPageRules(
        prerequisites,
        abilities,
        restrictions,
        _weapon_rules(soup),
        _armour_rules(soup),
        _shield_rules(soup),
    )


def _weapon_rules(soup: BeautifulSoup) -> WeaponSkillRules:
    """The weapon skill steps' damage, Strength's table, and Favoured / Chosen
    Weapon's change to the base. Melee, throwing and missile steps must agree."""
    steps: dict[MasteryStep, int] = {MasteryStep.PROFICIENCY: 0}
    surprise: dict[str, dict[MasteryStep, int]] = {
        SkillChain.BACKSTAB: {},
        SkillChain.SNIPING: {},
    }
    found: dict[str, Tag] = {}
    for dt, dd in definitions(soup):
        name = text(dt)
        found[name] = dd
        surprise_step = _SURPRISE_STEP.match(name)
        if surprise_step is not None:
            step = MasteryStep(surprise_step["step"])
            extra = _number_word(_SURPRISE_DAMAGE, text(dd), name)
            surprise[surprise_step["chain"]][step] = extra

        weapon_step = _WEAPON_STEP.match(name)
        damage = _STEP_DAMAGE.search(text(dd))
        if weapon_step is None or damage is None:
            continue

        step = MasteryStep(weapon_step["step"])
        if steps.setdefault(step, int(damage[1])) != int(damage[1]):
            raise ValueError(f"{SKILLS_PAGE}: {name} disagrees with the other weapons")

    if len(steps) != len(MasteryStep):
        raise ValueError(f"{SKILLS_PAGE}: weapon step damage not found for every step")

    for chain, extras in surprise.items():
        if len(extras) != len(MasteryStep):
            raise ValueError(f"{SKILLS_PAGE}: {chain} damage not found for every step")

    favoured = _number_word(
        _INCREASED, text(found[SkillName.FAVOURED_WEAPON]), SkillName.FAVOURED_WEAPON
    )
    chosen = _number_word(
        _INCREASED, text(found[SkillName.CHOSEN_WEAPON]), SkillName.CHOSEN_WEAPON
    )
    elsewhere = _number_word(
        _REDUCED, text(found[SkillName.CHOSEN_WEAPON]), SkillName.CHOSEN_WEAPON
    )
    return WeaponSkillRules(
        step_damage=steps,
        strength=_strength_table(found[f"<{SkillName.STRENGTH}> {SkillName.STRENGTH}"]),
        favoured_bonus=favoured,
        chosen_bonus=chosen,
        chosen_elsewhere=-elsewhere,
        focus_call=_focus_call(found),
        backstab=surprise[SkillChain.BACKSTAB],
        sniping=surprise[SkillChain.SNIPING],
    )


def _armour_rules(soup: BeautifulSoup) -> ArmourSkillRules:
    """Each armour skill step's extra protection (all with the same cap),
    Combination / Enhanced Combination's bonus and the step they need, and what
    Manoeuvre in Armour and Transcend Armour take off the penalties per level."""
    steps: dict[MasteryStep, int] = {MasteryStep.PROFICIENCY: 0}
    caps: set[int] = set()
    found: dict[str, str] = {}
    for dt, dd in definitions(soup):
        name, words = text(dt), text(dd)
        found[name] = words
        step = _ARMOUR_STEP.match(name)
        protection = _STEP_PROTECTION.search(words)
        if step is None or protection is None:
            continue

        steps[MasteryStep(step["step"])] = int(protection[1])
        caps.add(_number_word(_ARMOUR_CAP, words, name))

    if len(steps) != len(MasteryStep) or len(caps) != 1:
        raise ValueError(f"{SKILLS_PAGE}: armour steps' protection or cap not found")

    combination = found[SkillName.COMBINATION]
    enhanced = found[SkillName.ENHANCED_COMBINATION]
    return ArmourSkillRules(
        step_protection=steps,
        cap_multiple=caps.pop(),
        combination=_number_word(_LAYERS_PLUS, combination, SkillName.COMBINATION),
        combination_step=_layers_step(combination, SkillName.COMBINATION),
        enhanced_combination=_number_word(
            _LAYERS_PLUS, enhanced, SkillName.ENHANCED_COMBINATION
        ),
        enhanced_combination_step=_layers_step(
            enhanced, SkillName.ENHANCED_COMBINATION
        ),
        manoeuvre_per_level=_number_word(
            _MANOEUVRE,
            found[SkillName.MANOEUVRE_IN_ARMOUR],
            SkillName.MANOEUVRE_IN_ARMOUR,
        ),
        transcend_per_level=_number_word(
            _TRANSCEND, found[SkillName.TRANSCEND_ARMOUR], SkillName.TRANSCEND_ARMOUR
        ),
    )


def _shield_rules(soup: BeautifulSoup) -> ShieldSkillRules:
    """Each shield skill step's extra breakage, and the shield sizes by area (from
    Shield Proficiency's description)."""
    steps: dict[MasteryStep, int] = {MasteryStep.PROFICIENCY: 0}
    proficiency = ""
    for dt, dd in definitions(soup):
        name, words = text(dt), text(dd)
        step = _SHIELD_STEP.match(name)
        if step is None:
            continue

        if step["step"] == MasteryStep.PROFICIENCY:
            proficiency = words

        breakage = _STEP_BREAKAGE.search(words)
        if breakage is not None:
            steps[MasteryStep(step["step"])] = int(breakage[1])

    small = _SMALL_SHIELD.search(proficiency)
    strength = _SHIELD_STRENGTH.search(proficiency)
    if len(steps) != len(MasteryStep) or small is None or strength is None:
        raise ValueError(f"{SKILLS_PAGE}: shield steps or sizes not found")

    return ShieldSkillRules(
        step_breakage=steps,
        small_below=int(small[1]),
        strength_above=int(strength[2]),
        strength_every=int(strength[1]),
    )


def _number_word(pattern: re.Pattern[str], words: str, skill: str) -> int:
    """A number a skill's description states, as digits or a word ("plus one")."""
    match = pattern.search(words)
    if match is None:
        raise ValueError(f"{SKILLS_PAGE}: {skill}: {pattern.pattern!r} not found")

    value = match[1]
    return int(value) if value.isdigit() else _NUMBER_WORDS[value.lower()]


def _layers_step(words: str, skill: str) -> MasteryStep:
    """The step both layers need for Combination / Enhanced Combination."""
    match = _LAYERS_STEP.search(words)
    if match is None:
        raise ValueError(f"{SKILLS_PAGE}: {skill}: the step it needs not found")

    return MasteryStep(match[1])


def _focus_call(found: dict[str, Tag]) -> str:
    """The damage Favoured and Chosen Weapon's bonus can be converted to ("convert the
    bonus Normal damage from Favoured Weapon to Mystic damage"); both must agree."""
    calls = set[str]()
    for skill in (SkillName.FAVOURED_WEAPON, SkillName.CHOSEN_WEAPON):
        match = _CONVERTED.search(text(found[skill]))
        if match is None:
            raise ValueError(f"{SKILLS_PAGE}: {skill}: no conversion of its bonus")

        calls.add(match[1])

    if len(calls) != 1:
        raise ValueError(f"{SKILLS_PAGE}: Favoured and Chosen convert differently")

    return calls.pop()


def _strength_table(dd: Tag) -> list[StrengthDamage]:
    """Strength's damage per level for each kind of weapon; a footnote mark means
    "limited to the base weapon damage"."""
    table = dd.find("table")
    if not isinstance(table, Tag):
        raise ValueError(f"{SKILLS_PAGE}: no Strength table")

    rows: list[StrengthDamage] = []
    for row in table.find_all("tr"):
        label, value = cells(row)
        amount = own_text(value)
        if not amount:
            continue

        rows.append(
            StrengthDamage(
                strength_class=StrengthClass(own_text(label)),
                per_level=int(amount.removeprefix("+")),
                limited_to_base=value.find("sup") is not None,
            )
        )

    if {r.strength_class for r in rows} != set(StrengthClass):
        raise ValueError(f"{SKILLS_PAGE}: Strength table rows {rows}")

    return rows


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
