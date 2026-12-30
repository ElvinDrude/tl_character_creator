"""Prerequisites stated in casting descriptions, resolved for one entry.

Within a casting table row every entry needs the earlier ones (the row chain). On top
of that, a description may state a prerequisite, often as a template shared by every
level: "Fire Ball <n>" needs "Fire Dart <n + 8>", so Fire Ball 4 needs Fire Dart 12.
Explicit prerequisites add to the row chain, they don't replace it (user ruling).

Forms on the site:

- `<n>` and `<n + k>`: the entry's number, plus k.
- `<Strength>`: the multiplier in the entry's name ("Mass Double Grip" needs "Double
  Grip (R)"; "Mass Grip" needs "Grip (R)").
- Range variants paired with alternatives: "Metal Immunity (S)/(T)" needs "Iron Skin
  14/Iron Skin 20", so (S) needs Iron Skin 14 and (T) Iron Skin 20.
- Several prerequisites: "Shrivel(R), Shatter(R)" or "... and ...", unless the whole
  text names one casting ("Trip and Entangle" is a trap). Repeated statements are
  joined with "; " by the extractor: the first is used.
- Single / Double traps: a "Double X" entry is covered by a description titled "X" or
  "Single/Double X", and "Spike Trap 20 (Single)/30 (Double)" gives each its own
  prerequisite.
- "X requires Y": only entry X needs Y.
- A prerequisite may be a skill rather than a casting ("Recognise Smell", "Discern
  Wounds"): any step / level of it will do.

Site quirks handled: `<n>` standing for a mastery step ("Mass Disguise <n>" covers Mass
Disguise Proficiency); names spaced differently ("Barkskin 14" is Bark Skin 14); an
entry whose name doesn't fit its description's title ("Mass Animate Undead 2" under
"Mass Animate Dead <n>"), which falls back to the entry's trailing number.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .castings import CastingList
from .dataset import DataSet
from .names import (
    LONGEST_STEPS_FIRST,
    MULTIPLIERS,
    skill_base_name,
)


@dataclass(frozen=True)
class CastingRequirement:
    """A casting that must be learnt first."""

    casting_list: str
    entry: str


@dataclass(frozen=True)
class SkillRequirement:
    """A skill (any step or level of it) that must be learnt first."""

    skill: str

    def names(self, skill: str) -> bool:
        """Whether a race-table skill is this one (any step or level of it: e.g.
        "Discern Wounds" names "Discern Wounds Specialisation"), ignoring case."""
        base, wanted = skill_base_name(skill).lower(), self.skill.lower()
        return base == wanted or base.startswith(f"{wanted} ")


Requirement = CastingRequirement | SkillRequirement


class PrerequisiteError(ValueError):
    """A stated prerequisite that can't be matched to a casting or skill."""


_STRENGTH = rf"(?P<strength>(?:(?:{'|'.join(MULTIPLIERS)}) )?)"
_VARIANTS = re.compile(r"((?:\([A-Z]\)/)+\([A-Z]\))")
_N = re.compile(r"<\s*n\s*(?:\+\s*(\d+))?\s*>")
_STEPS = "|".join(LONGEST_STEPS_FIRST)
_TRAILING_NUMBER = re.compile(r".*\s(?P<n>\d+)")


def stated_prerequisites(
    dataset: DataSet, casting_list: CastingList, entry_name: str
) -> list[Requirement]:
    """What an entry's description says must be learnt first (beyond its row)."""
    entry = casting_list.entry(entry_name)
    if entry.description is None:
        return []

    description = casting_list.description(entry.description)
    if description.prerequisite is None:
        return []

    text = description.prerequisite.split(";")[0].strip()
    title = description.title.removeprefix("Single/Double ")
    double = entry.name.startswith("Double ") and not title.startswith("Double ")
    name = entry.name.removeprefix("Double ") if double else entry.name
    match = _template(title).fullmatch(name) or (
        _TRAILING_NUMBER.fullmatch(name) if "<n>" in title else None
    )
    if match is None:
        raise PrerequisiteError(f"{entry.name!r} doesn't match {description.title!r}")

    sizes = _SIZES.fullmatch(text)
    if sizes is not None:
        number = sizes["double"] if double else sizes["single"]
        text = f"{sizes['name']}{number}"

    if " requires " in text:
        who, text = text.split(" requires ", 1)
        if _substitute(who, match, description.title) != entry.name:
            return []

    text = _substitute(text, match, description.title)
    whole = _find_casting(dataset, casting_list, text.strip(" ."))
    if whole is not None:
        return [whole]

    names = [n.strip(" .") for n in re.split(r",| and ", text) if n.strip(" .")]
    return [_resolve(dataset, casting_list, name) for name in names]


_SIZES = re.compile(
    r"(?P<name>.*?)(?P<single>\d+) \(Single\)/(?P<double>\d+) \(Double\)"
)
"""A Single / Double pair of prerequisites: "Spike Trap 15 (Single)/25 (Double)"."""


_TOKEN = re.compile(r"(<n>|<Strength> |(?:\([A-Z]\)/)+\([A-Z]\))")


def _template(title: str) -> re.Pattern[str]:
    """A regular expression matching the entry names a description title covers."""
    parts: list[str] = []
    for token in _TOKEN.split(title):
        if token == "<n>":
            parts.append(rf"(?P<n>\d+|{_STEPS})")
        elif token == "<Strength> ":
            parts.append(_STRENGTH)
        elif _VARIANTS.fullmatch(token):
            options = "|".join(re.escape(v) for v in token.split("/"))
            parts.append(f"(?P<variant>{options})")
        else:
            parts.append(re.escape(token))

    return re.compile("".join(parts))


def _substitute(text: str, match: re.Match[str], title: str) -> str:
    """Fill a prerequisite template in with the entry's number, multiplier, variant."""
    groups = match.groupdict()
    variants = _VARIANTS.search(title)
    if (
        variants
        and groups.get("variant")
        and "/" in text
        and not _VARIANTS.search(text)
    ):
        index = variants.group(1).split("/").index(groups["variant"])
        text = text.split("/")[index]
    elif variants and groups.get("variant"):
        text = text.replace(variants.group(1), groups["variant"])

    if "<Strength> " in text or "<Strength>" in text:
        text = text.replace("<Strength> ", groups.get("strength") or "")
        text = text.replace("<Strength>", (groups.get("strength") or "").strip())

    if _N.search(text):
        if groups.get("n") is None:
            raise PrerequisiteError(f"{text!r} needs a number the entry doesn't have")

        value: str = groups["n"]
        if not value.isdigit():  # a mastery step stands in for the number
            text = _N.sub(value, text)
        else:
            text = _N.sub(lambda m: str(int(value) + int(m.group(1) or 0)), text)

    return " ".join(re.sub(r"(\S)\(", r"\1 (", text).split())


def _find_casting(
    dataset: DataSet, casting_list: CastingList, name: str
) -> CastingRequirement | None:
    """The casting a name refers to, in this list first, then any list."""
    wanted = _squash(name)
    lists = [casting_list, *(c for c in dataset.castings if c is not casting_list)]
    for candidate in lists:
        for entry in candidate.entries:
            if _squash(entry.name) == wanted:
                return CastingRequirement(candidate.name, entry.name)

    return None


def _resolve(dataset: DataSet, casting_list: CastingList, name: str) -> Requirement:
    """The casting (in this list first, then any list) or skill a name refers to."""
    found = _find_casting(dataset, casting_list, name)
    if found is not None:
        return found

    requirement = SkillRequirement(name)
    if any(requirement.names(row.skill) for row in dataset.races[0].skills):
        return requirement

    raise PrerequisiteError(f"{casting_list.name}: no casting or skill {name!r}")


def _squash(name: str) -> str:
    """A name lower-cased without spaces, to match "Barkskin" with "Bark Skin"."""
    return "".join(name.lower().split())
