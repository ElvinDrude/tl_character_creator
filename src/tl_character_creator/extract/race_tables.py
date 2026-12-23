"""Extract races and their skill-cost tables from the rules snapshot in ``rules/``.

Sources (page titles from ``rules/manifest.json``):

- Starting stats and thresholds: the "Characters" page (Kingdom races) and the
  Amazons / Barbarians pages (OutKingdom races), each a table headed
  "Starting | Threshold" under the race's heading.
- Skill costs: one page per race. A table section starts with a header row whose
  first cell links to the Skills page category (e.g. "Weapons and Shields") and whose
  other cells are the class names.

Coloured markers (CSS classes) become :class:`Restriction` entries: a ``restrict`` /
``request`` class on a row restricts the whole skill; on a "Level N+" span, only
levels from N.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup, Tag

from tl_character_creator.rules.models import (
    DataSet,
    Race,
    Restriction,
    RestrictionKind,
    SkillCost,
    StatBlock,
)


@dataclass(frozen=True)
class RaceSource:
    """Where on the website one race's data lives."""

    name: str
    """Race name as used in the app."""
    stats_page: str
    """Page title holding the Starting/Threshold table."""
    stats_heading: str
    """Heading text above that table."""
    costs_page: str
    """Page title holding the race's skill-cost table."""
    can_multiclass: bool = True


RACE_SOURCES = [
    RaceSource("Human", "Characters", "Human", "Human"),
    RaceSource("Elf", "Characters", "Elf", "Elf"),
    RaceSource("Half-Elf", "Characters", "Half-Elf", "Half-Elf"),
    RaceSource("Half-Orc", "Characters", "Half-Orc", "Half-Orc"),
    RaceSource("Half-Ogre", "Characters", "Half-Ogre", "Half-Ogre"),
    # OutKingdom characters cannot multi-class (Characters page).
    RaceSource("Amazon", "Amazons", "Amazon", "Amazons", can_multiclass=False),
    RaceSource(
        "Barbarian", "Barbarians", "Barbarian", "Barbarians", can_multiclass=False
    ),
]

SKILL_NAME_ALIASES = {
    # OutKingdom tables use their own names for these; the user confirmed they are
    # the same skills. Rows are stored under the Kingdom name, with ``site_name`` kept.
    "Read/Write Runes": "Read/Write School Runes",
    "Read/Write Temple Runes": "Read/Write Path Runes",
}

CLASS_NAME_FIXES = {
    # Misspelt on the site; the user asked for the correct spelling.
    "Beserker": "Berserker",
}

STAT_ROWS = {"Life Points": "life", "Mana": "mana", "Standing": "standing"}
"""Starting/Threshold table row labels → :class:`Race` field names."""

_MARKER_KINDS = {
    "restrict": RestrictionKind.RESTRICTED,
    "request": RestrictionKind.REQUEST,
}
"""Site CSS class → restriction kind."""

_CATEGORY_LINK = re.compile(r"^529#")
_LEVEL_GATE = re.compile(r"Level\s+(\d+)\+")
_NOTE_ROW = re.compile(r"^[lp]\s*=")


def _text(tag: Tag) -> str:
    """A tag's visible text with whitespace collapsed to single spaces."""
    return " ".join(tag.get_text(" ").split())


def _css_classes(tag: Tag) -> list[str]:
    """The tag's CSS classes (BeautifulSoup may give a string or a list)."""
    value = tag.get("class")
    if value is None:
        return []
    return [value] if isinstance(value, str) else list(value)


def _cells(row: Tag) -> list[Tag]:
    """A table row's direct ``td``/``th`` cells."""
    return list(row.find_all(["td", "th"], recursive=False))


class _Pages:
    """Current (non-superseded) snapshot pages, looked up by title."""

    def __init__(self, rules_dir: Path) -> None:
        """Index the snapshot's manifest, skipping pages replaced by a "(New)" page."""
        self.rules_dir = rules_dir
        manifest = json.loads((rules_dir / "manifest.json").read_text(encoding="utf-8"))
        self.snapshot = date.fromisoformat(manifest["fetched_at"][:10])
        self._by_title: dict[str, dict[str, object]] = {}
        for page in manifest["pages"]:
            if page.get("superseded_by") or "html_file" not in page:
                continue
            self._by_title.setdefault(page["title"], page)

    def soup(self, title: str) -> BeautifulSoup:
        """Parse the saved HTML of the page with this title."""
        page = self._by_title[title]
        html = (self.rules_dir / str(page["html_file"])).read_text(encoding="utf-8")
        return BeautifulSoup(html, "html.parser")


def _stats(soup: BeautifulSoup, heading: str) -> dict[str, StatBlock | int]:
    """Read the Starting/Threshold table under the given heading.

    Returns :class:`Race` fields: ``death_threshold`` (a number; it has no threshold)
    and ``life`` / ``mana`` / ``standing`` as :class:`StatBlock`.
    """
    for h in soup.find_all(["h2", "h3"]):
        if _text(h) == heading:
            table = h.find_next("table")
            break
    else:
        raise ValueError(f"no heading {heading!r}")
    if not isinstance(table, Tag):
        raise ValueError(f"no table under {heading!r}")
    values: dict[str, StatBlock | int] = {}
    for row in table.find_all("tr"):
        cells = [_text(c) for c in _cells(row)]
        if len(cells) < 3 or not cells[1].isdigit():
            continue  # header row
        label, start, threshold = cells[0], int(cells[1]), cells[2]
        if label == "Death Threshold":
            values["death_threshold"] = start
        elif threshold.isdigit():
            values[STAT_ROWS[label]] = StatBlock(start=start, threshold=int(threshold))
        else:
            raise ValueError(f"{heading}: {label} has no threshold ({threshold!r})")
    return values


def _restrictions(row: Tag, name_cell: Tag) -> list[Restriction]:
    """Restrictions marked on a cost-table row.

    A marker class on the row itself restricts every level of the skill. A marker
    class on a "Level N+" span inside the name cell restricts levels N and above.
    """
    found = [
        Restriction(kind=kind)
        for css, kind in _MARKER_KINDS.items()
        if css in _css_classes(row)
    ]
    for span in name_cell.find_all("span"):
        gate = _LEVEL_GATE.search(_text(span))
        if gate is None:
            continue
        found += [
            Restriction(kind=kind, from_level=int(gate.group(1)))
            for css, kind in _MARKER_KINDS.items()
            if css in _css_classes(span)
        ]
    return found


def _skill_name(name_cell: Tag) -> str:
    """Row label without any "Level N+" marker span."""
    parts: list[str] = []
    for child in name_cell.children:
        if (
            isinstance(child, Tag)
            and child.name == "span"
            and _LEVEL_GATE.search(_text(child))
        ):
            continue
        parts.append(child.get_text(" ") if isinstance(child, Tag) else str(child))
    return " ".join("".join(parts).split())


def _category_header(cells: list[Tag]) -> tuple[str, list[str]] | None:
    """If this row starts a category section, return (category, class names).

    Header rows look like ``Weapons and Shields | Warrior | Priest | Scout | Mage``,
    with the first cell linking to that category on the Skills page.
    """
    link = cells[0].find("a", href=_CATEGORY_LINK)
    if not isinstance(link, Tag):
        return None
    classes = [CLASS_NAME_FIXES.get(_text(c), _text(c)) for c in cells[1:]]
    return _text(link), classes


def _with_note(previous: SkillCost, row: Tag, name_cell: Tag) -> SkillCost:
    """Fold a note row ("l = spell level, Level 5+") into the skill row above it.

    The note text explains the formula's variables; any "Level N+" marker in it is a
    level-gated restriction on that skill.
    """
    return previous.model_copy(
        update={
            "note": _skill_name(name_cell).rstrip(", "),
            "restrictions": [*previous.restrictions, *_restrictions(row, name_cell)],
        }
    )


def _skill_row(
    row: Tag, cells: list[Tag], category: str, classes: list[str]
) -> SkillCost:
    """Build a :class:`SkillCost` from a skill row of a cost table.

    A single cost cell spanning every class column (e.g. "As Weapon Specialisation")
    applies to every class. OutKingdom skill names are mapped to the Kingdom name.
    """
    values = [_text(c) for c in cells[1:]]
    if len(values) == 1:
        values = values * len(classes)
    site_name = _skill_name(cells[0])
    if len(values) != len(classes):
        raise ValueError(f"{site_name!r}: {len(values)} costs, {len(classes)} classes")
    name = SKILL_NAME_ALIASES.get(site_name, site_name)
    return SkillCost.model_validate(
        {
            "skill": name,
            "site_name": site_name if site_name != name else None,
            "category": category,
            "costs": dict(zip(classes, values, strict=True)),
            "restrictions": _restrictions(row, cells[0]),
        }
    )


def _cost_rows(soup: BeautifulSoup) -> tuple[list[str], list[SkillCost]]:
    """Read a race page's skill-cost table: its class names and one row per skill.

    Walks every table row in page order. Each row is one of:

    - a category header (sets the current category and the class columns),
    - a note row starting "l =" / "p =" (belongs to the skill row above),
    - a skill row.

    Rows before the first category header (other tables on the page) are ignored.
    The class columns must be the same in every section.
    """
    classes: list[str] = []
    rows: list[SkillCost] = []
    category = ""
    for table in soup.find_all("table"):
        for row in table.find_all("tr"):
            cells = _cells(row)
            if not cells:
                continue
            header = _category_header(cells)
            if header is not None:
                category, section_classes = header
                if classes and section_classes != classes:
                    raise ValueError(f"class columns changed: {classes} → {header}")
                classes = section_classes
            elif not classes:
                continue
            elif _NOTE_ROW.match(_text(cells[0])) and rows:
                rows[-1] = _with_note(rows[-1], row, cells[0])
            else:
                rows.append(_skill_row(row, cells, category, classes))
    if not rows:
        raise ValueError("no skill-cost table found")
    return classes, rows


def extract_dataset(rules_dir: Path) -> DataSet:
    """Build a :class:`DataSet` from the rules snapshot directory.

    Raises ``ValueError`` if a page no longer has the expected layout, so a website
    change is noticed rather than producing wrong data.
    """
    pages = _Pages(rules_dir)
    races: list[Race] = []
    for source in RACE_SOURCES:
        stats = _stats(pages.soup(source.stats_page), source.stats_heading)
        classes, skills = _cost_rows(pages.soup(source.costs_page))
        races.append(
            Race.model_validate(
                {
                    "name": source.name,
                    **stats,
                    "classes": classes,
                    "can_multiclass": source.can_multiclass,
                    "skills": skills,
                }
            )
        )
    return DataSet(rules_snapshot=pages.snapshot, races=races)
