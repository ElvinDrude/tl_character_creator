"""Extract spell and miracle lists from the casting pages of the rules snapshot.

A casting page has one table split into sections, each with a title row ("Low Level",
"High Level"), a header row of levels ("Level 0" to "Level 4", "Level 5" to
"Level 10"), optionally a "Rank to learn" row of numbers, then rows of entries. Each
row is a
prerequisite chain; rows in the High section continue the Low row with the same name
(Fire Dart 8 -> Fire Dart 10).

Site markup handled:

- `request` / `restrict` class on a row: every entry in it is restricted.
- `oldtext` (struck through): the entry is being removed and is left out.
- `newtext` (green): the entry is new and is kept.
- Descriptions: `<dt><span id=...>Title</span></dt><dd>` with `<cite>Label:</cite>`
  header fields. Only the header fields are kept, not the Effect text.
"""

from __future__ import annotations

import re
from copy import copy
from dataclasses import dataclass, field

from bs4 import BeautifulSoup, Tag

from tl_character_creator.rules.castings import (
    TRAP_RANK_TO_LEARN,
    Availability,
    CastingDescription,
    CastingEntry,
    CastingKind,
    CastingLine,
    CastingList,
    CastingListKind,
    CastingType,
    Downcasting,
    RankToLearn,
)
from tl_character_creator.rules.models import Restriction
from tl_character_creator.rules.names import VARIANT, chain_name

from . import pages as html
from .pages import MARKER_KINDS, SnapshotPages


@dataclass(frozen=True)
class CastingSource:
    """Where one casting list comes from, and what kind of list it is."""

    name: str
    """List name as used in the app."""
    casting_kind: CastingKind
    list_kind: CastingListKind
    page: str = ""
    """Snapshot page's base title (without "(New)"); defaults to `name`."""
    menu: str | None = None
    """Menu heading to pick the page by, when several pages share its title."""
    availability: Availability = Availability.PLAYER
    guild: str | None = None
    guild_subtype: str | None = None
    """The part of the guild that teaches this list (e.g. Tree Druids)."""
    extends: tuple[str, ...] = ()
    """For guild lists: the lists these castings form part of."""
    extends_every_miracle_list: bool = False
    """For guild lists that can be bought "from any miraculous list" (Triage)."""
    only_chains: frozenset[str] | None = None
    """If set, keep only lines whose chain name is in this set (for pages that hold
    castings for more than one parent list)."""

    @property
    def page_title(self) -> str:
        """The page to read: `page` if given, else the list name."""
        return self.page or self.name


def _school(name: str) -> CastingSource:
    """A school of magic open to every player character, on the page of that name."""
    return CastingSource(name, CastingKind.SPELL, CastingListKind.SCHOOL)


def _path(name: str) -> CastingSource:
    """A religious Path open to every player character, on the page of that name."""
    return CastingSource(name, CastingKind.MIRACLE, CastingListKind.PATH)


def _sect(name: str, menu: str | None = None) -> CastingSource:
    """A Sect of the Path of Nature, on the page of that name."""
    return CastingSource(name, CastingKind.MIRACLE, CastingListKind.SECT, menu=menu)


CASTING_SOURCES = [
    *map(_school, ["General", "Fire", "Earth", "Water", "Air", "Light"]),
    CastingSource(
        "Spellsword",
        CastingKind.SPELL,
        CastingListKind.SCHOOL,
        availability=Availability.GUILD_ONLY,
        guild="Bladesingers",
    ),
    *map(_path, ["Order", "Life", "Chaos", "Death"]),
    *map(_path, ["Justice", "Freedom", "Might", "Balance"]),
    # The Death Sect uses the Death Path list (see NATURE_SECTS).
    _sect("Tree"),
    _sect("Animal", menu="Religion"),  # a Monster Manual page has the same title
    _sect("Weather"),
    _sect("Seasonal"),
    # Guild lists: extra castings that form part of another list.
    CastingSource(
        "Illuminati",
        CastingKind.SPELL,
        CastingListKind.GUILD,
        availability=Availability.GUILD_ONLY,
        guild="Illuminati",
        extends=("Light",),
    ),
    CastingSource(
        "Demon Hunters (General)",
        CastingKind.SPELL,
        CastingListKind.GUILD,
        page="Demon Hunters",
        availability=Availability.GUILD_ONLY,
        guild="Demon Hunters",
        extends=("General",),
        only_chains=frozenset({"dismiss demon", "mass dismiss demon"}),
    ),
    CastingSource(
        # "the Detect Demon miracle as a miracle from a Path of their choice"
        "Demon Hunters (Detect Demon)",
        CastingKind.MIRACLE,
        CastingListKind.GUILD,
        page="Demon Hunters",
        availability=Availability.GUILD_ONLY,
        guild="Demon Hunters",
        extends=(
            "Order",
            "Life",
            "Chaos",
            "Death",
            "Justice",
            "Freedom",
            "Might",
            "Balance",
        ),
        only_chains=frozenset({"detect demon"}),
    ),
    CastingSource(
        "Druids",
        CastingKind.MIRACLE,
        CastingListKind.GUILD,
        availability=Availability.GUILD_ONLY,
        guild="Druids",
        guild_subtype="Tree",
        extends=("Tree",),
    ),
    CastingSource(
        "Healers (Life)",
        CastingKind.MIRACLE,
        CastingListKind.GUILD,
        page="Healers",
        availability=Availability.GUILD_ONLY,
        guild="Healers",
        extends=("Life",),
        only_chains=frozenset({"asylum", "incubate"}),
    ),
    CastingSource(
        "Healers (Triage)",
        CastingKind.MIRACLE,
        CastingListKind.GUILD,
        page="Healers",
        availability=Availability.GUILD_ONLY,
        guild="Healers",
        extends_every_miracle_list=True,
        only_chains=frozenset({"triage"}),
    ),
    # Proscribed: not available to player characters (kept for monsters).
    CastingSource(
        "Dark",
        CastingKind.SPELL,
        CastingListKind.SCHOOL,
        page="Darkness",
        availability=Availability.NOT_FOR_PCS,
    ),
    CastingSource(
        "Necromancy",
        CastingKind.SPELL,
        CastingListKind.SCHOOL,
        availability=Availability.NOT_FOR_PCS,
    ),
    CastingSource(
        "Demonology",
        CastingKind.SPELL,
        CastingListKind.SCHOOL,
        availability=Availability.NOT_FOR_PCS,
    ),
    CastingSource(
        "Anarchy",
        CastingKind.MIRACLE,
        CastingListKind.PATH,
        availability=Availability.NOT_FOR_PCS,
    ),
    CastingSource(
        "Dark Druids",
        CastingKind.MIRACLE,
        CastingListKind.GUILD,
        availability=Availability.NOT_FOR_PCS,
        guild="Dark Druids",
        extends=("Death",),
    ),
]

CASTINGS_PAGE = "Castings"

MAGIC_PAGE = "Magic"
"""The page with the Types of Mage table."""
"""Base title of the page with the general rules for learning spells and miracles
(uses "Castings (New)" while that exists)."""

NATURE_SECTS = ["Tree", "Animal", "Weather", "Seasonal", "Death"]
"""The five Sects of the Path of Nature, as casting list names (Religion page)."""

_LEVEL_HEADER = re.compile(r"^Level\s+(\d+)$", re.IGNORECASE)
_DESCRIPTION_FIELDS = {
    "range": "range",
    "duration": "duration",
    "type": "type",
    "target": "target",
    "resisted by": "resisted_by",
    "power": "power",
    "prerequisite": "prerequisite",
}
"""Normalised `<cite>` label -> `CastingDescription` field."""


_NO_TYPE = {"", "—", "–", "-"}
"""Type fields that give no type."""
_TYPE_SPELLINGS = {
    "Non-stackable": CastingType.NOT_STACKABLE,
    "Not stackable": CastingType.NOT_STACKABLE,
    "Non-Stackable": CastingType.NOT_STACKABLE,
    "Protective (Weapon)": CastingType.PROTECTIVE,
}
"""Type words written other than as the Types section names them."""
_DR_TYPE = re.compile(r"^DR ?(\d+|<n>) ?\[")
_BRACKETED = re.compile(r"\[([A-Z][a-z]+)\]")


def _types(written: str | None, effect: str | None) -> list[CastingType]:
    """A description's Type field as types: comma-separated (not inside a DR's
    brackets: "DR <n>[Power, Bleeding], Optional"); "see Effect" takes the types the
    Effect names in brackets."""
    if written is None:
        return []

    if written.lower() == "see effect":
        names = _BRACKETED.findall(effect or "")
        known = {t.value: t for t in CastingType}
        return list(dict.fromkeys(known[n] for n in names if n in known))

    found: list[CastingType] = []
    for word in re.split(r",\s*(?![^\[]*\])", written):
        word = word.strip()
        if word in _NO_TYPE:
            continue

        if _DR_TYPE.match(word):
            found.append(CastingType.DR)
        elif word in _TYPE_SPELLINGS:
            found.append(_TYPE_SPELLINGS[word])
        else:
            found.append(CastingType(word))

    return found


def _variants(entry: str) -> list[str]:
    """The range variants in a name: 'Tree Heal (S) 30' -> ['(S)']."""
    return VARIANT.findall(entry)


@dataclass
class _RawEntry:
    """An entry as read from a table cell, before descriptions are attached."""

    name: str
    level: int
    anchor: str | None
    restrictions: list[Restriction]


@dataclass
class _Tables:
    """Everything read from a page's casting tables."""

    rows: list[list[_RawEntry]] = field(default_factory=list[list[_RawEntry]])
    rank_to_learn: dict[int, int] = field(default_factory=dict[int, int])


def _level_columns(cells: list[Tag]) -> dict[int, int]:
    """Column index -> level, if this row is a "Level N" header row (else empty)."""
    found: dict[int, int] = {}
    for column, cell in enumerate(cells):
        match = _LEVEL_HEADER.match(html.text(cell))
        if match:
            found[column] = int(match.group(1))

    return found if len(found) >= 2 else {}


def _rank_row(cells: list[Tag], levels: dict[int, int]) -> dict[int, int] | None:
    """Level -> minimum Rank, if this row is a "Rank to learn" row of numbers."""
    values = {c: html.text(cells[c]) for c in levels if c < len(cells)}
    if not any(v.isdigit() for v in values.values()):
        return None

    if not all(v.isdigit() or v in ("", "No Minimum") for v in values.values()):
        return None

    return {levels[c]: int(v) for c, v in values.items() if v.isdigit()}


def _cell_entry(
    cell: Tag, level: int, restrictions: list[Restriction]
) -> _RawEntry | None:
    """The entry in one table cell, or None if it's empty or struck through."""
    for struck in cell.find_all("span", class_="oldtext"):
        struck.decompose()

    name = html.text(cell)
    if not name:
        return None

    link = cell.find("a", href=re.compile(r"^#"))
    anchor = str(link["href"])[1:] if isinstance(link, Tag) else None
    return _RawEntry(name, level, anchor, list(restrictions))


def _read_tables(soup: BeautifulSoup) -> _Tables:
    """Read every casting table on a page into raw rows and rank-to-learn values.

    Only tables with a "Level N" header row are casting tables; others (Season,
    Location, Type tables ...) are skipped. The level columns are re-read at each
    header row, because one table holds both the Low and the High section.
    """
    result = _Tables()
    for table in soup.find_all("table"):
        levels: dict[int, int] = {}
        for row in table.find_all("tr"):
            cells = html.cells(row)
            header = _level_columns(cells)
            if header:
                levels = header
                continue

            if not levels:
                continue

            ranks = _rank_row(cells, levels)
            if ranks is not None:  # styled as a title row on the site
                result.rank_to_learn.update(ranks)
                continue

            if "title" in html.css_classes(row):
                continue

            restrictions = [
                Restriction(kind=kind)
                for css, kind in MARKER_KINDS.items()
                if css in html.css_classes(row)
            ]
            entries = [
                entry
                for column, cell in enumerate(cells)
                if column in levels
                and (entry := _cell_entry(cell, levels[column], restrictions))
            ]
            if entries:
                result.rows.append(entries)

    return result


def _link_rows(rows: list[list[_RawEntry]]) -> list[list[_RawEntry]]:
    """Join High-section rows onto the Low-section rows they continue.

    A row whose first entry is level 5 or above continues the earlier line whose last
    entry has the same chain name (Fire Dart 8 -> Fire Dart 10). If two lines match
    (Tree Heal (S) and Tree Heal (T)), the one with the same range variant wins.
    Anything else starts a new line. A match that is still ambiguous is an error, so
    a site change can't silently mis-link chains.
    """
    lines: list[list[_RawEntry]] = []
    continued: set[int] = set()
    for row in rows:
        first = row[0]
        candidates = [
            i
            for i, line in enumerate(lines)
            if first.level >= 5
            and i not in continued
            and line[-1].level < first.level
            and chain_name(line[-1].name) == chain_name(first.name)
        ]
        if len(candidates) > 1:
            candidates = [
                i
                for i in candidates
                if _variants(lines[i][-1].name) == _variants(first.name)
            ]

        if len(candidates) > 1:
            raise ValueError(f"{first.name!r} could continue {len(candidates)} lines")

        if candidates:
            lines[candidates[0]].extend(row)
            continued.add(candidates[0])
        else:
            lines.append(list(row))

    return lines


def _cite_label(cite: Tag) -> str:
    """Normalise a `<cite>` label: "Pre-requisites:" -> "prerequisite"."""
    label = html.text(cite).lower().rstrip(": ").replace("-", "")
    label = re.sub(r"\s+", " ", label)
    return "prerequisite" if label.startswith("prerequisite") else label


def _cite_value(cite: Tag) -> str:
    """The text after a `<cite>` label, up to the next line break or label.

    Some labels leave their colon outside the `<cite>` ("<cite>Type</cite>: ..."), so
    a leading colon is dropped.
    """
    parts: list[str] = []
    for sibling in cite.next_siblings:
        if isinstance(sibling, Tag) and sibling.name in ("br", "cite"):
            break

        parts.append(sibling.get_text() if isinstance(sibling, Tag) else str(sibling))

    return " ".join("".join(parts).split()).removeprefix(":").strip()


@dataclass
class _Descriptions:
    """A page's descriptions, findable by anchor id or by chain name."""

    by_anchor: dict[str, CastingDescription] = field(
        default_factory=dict[str, CastingDescription]
    )
    by_chain: dict[str, CastingDescription] = field(
        default_factory=dict[str, CastingDescription]
    )

    def find(self, anchor: str | None, name: str) -> CastingDescription | None:
        """The description for an entry: by its link if that works, else by name.

        The name fallback covers entries with no link, links whose target id is
        misspelt on the site, and headings with no id.
        """
        if anchor is not None and anchor in self.by_anchor:
            return self.by_anchor[anchor]

        return self.by_chain.get(chain_name(name))


_PRIMARY_ONLY = re.compile(
    r"can only be learnt and cast if (?P<list>\w+) is the primary (?:School|Sect)"
)
"""A Form's sentence naming the list that must be the primary School / Sect."""


def _effect_text(dd: Tag) -> str | None:
    """A description's text after "Effect:", a paragraph (or list item) per block,
    without struck-out (`oldtext`) words."""
    dd = copy(dd)
    for struck in dd.find_all("span", class_="oldtext"):
        struck.decompose()

    for br in dd.find_all("br"):
        br.replace_with(" ")

    blocks: list[str] = []
    for child in dd.children:
        if not isinstance(child, Tag):
            continue

        items = child.find_all("li") if child.name in ("ul", "ol") else [child]
        for item in items:
            words = " ".join(item.get_text().split())
            if words:
                blocks.append(f"- {words}" if item.name == "li" else words)

    joined = "\n\n".join(blocks)
    if "Effect:" not in joined:
        return None

    return joined.split("Effect:", 1)[1].strip() or None


def _descriptions(soup: BeautifulSoup) -> _Descriptions:
    """Every description on the page.

    Stated prerequisites come from a "Prerequisite:" field and from prose sentences
    like "To learn X, a character must first learn Y." A Form's list comes from "X Form
    can only be learnt and cast if X is the primary School / Sect".
    """
    found = _Descriptions()
    for dt in soup.find_all("dt"):
        dd = dt.find_next_sibling("dd")
        if not isinstance(dd, Tag):
            continue

        fields: dict[str, str] = {}
        for cite in dd.find_all("cite"):
            key = _DESCRIPTION_FIELDS.get(_cite_label(cite))
            value = _cite_value(cite)
            if key and value and key not in fields:
                fields[key] = value

        prose = re.findall(r"must first (?:learn|know|have)\s+([^.]+)\.", html.text(dd))
        prerequisites = [fields.get("prerequisite", ""), *prose]
        joined = "; ".join(dict.fromkeys(p for p in prerequisites if p))
        if joined:
            fields["prerequisite"] = joined

        primary = _PRIMARY_ONLY.search(html.text(dd))
        if primary:
            fields["primary_only"] = primary["list"]

        effect = _effect_text(dd)
        if effect:
            fields["effect"] = effect

        description = CastingDescription(
            title=html.text(dt),
            types=_types(fields.get("type"), fields.get("effect")),
            **fields,
        )
        anchor = dt.find(id=True)
        if isinstance(anchor, Tag):
            found.by_anchor.setdefault(str(anchor["id"]), description)

        found.by_chain.setdefault(chain_name(description.title), description)

    return found


def _build_lines(
    raw_lines: list[list[_RawEntry]], descriptions: _Descriptions
) -> tuple[list[CastingLine], list[CastingDescription]]:
    """Attach descriptions to entries and build the final lines.

    An entry without its own link shares the description of the entry before it in
    the line, as long as both have the same chain name (Fire Dart 4 after Fire Dart 2);
    otherwise it's looked up by name. Only descriptions used by an entry are returned.
    """
    lines: list[CastingLine] = []
    used: dict[str, CastingDescription] = {}
    for raw_line in raw_lines:
        entries: list[CastingEntry] = []
        previous: _RawEntry | None = None
        current: CastingDescription | None = None
        for raw in raw_line:
            same_chain = previous is not None and chain_name(
                previous.name
            ) == chain_name(raw.name)
            if raw.anchor is not None or not same_chain or current is None:
                current = descriptions.find(raw.anchor, raw.name)

            if current is not None:
                used.setdefault(current.title, current)

            entries.append(
                CastingEntry(
                    name=raw.name,
                    level=raw.level,
                    restrictions=raw.restrictions,
                    description=current.title if current else None,
                )
            )
            previous = raw

        lines.append(CastingLine(entries=entries))

    return lines, list(used.values())


def _extract_list(
    source: CastingSource,
    soup: BeautifulSoup,
    every_miracle_list: list[str],
    general_ranks: list[RankToLearn],
) -> CastingList:
    """Build one `CastingList` from its page."""
    tables = _read_tables(soup)
    _check_rank_rows(source, tables.rank_to_learn, general_ranks)
    raw_lines = _link_rows(tables.rows)
    if source.only_chains is not None:
        raw_lines = [
            line for line in raw_lines if chain_name(line[0].name) in source.only_chains
        ]

    if not raw_lines:
        raise ValueError(f"{source.page_title}: no castings found for {source.name}")

    lines, descriptions = _build_lines(raw_lines, _descriptions(soup))
    extends = (
        every_miracle_list if source.extends_every_miracle_list else source.extends
    )
    return CastingList(
        name=source.name,
        casting_kind=source.casting_kind,
        list_kind=source.list_kind,
        availability=source.availability,
        guild=source.guild,
        guild_subtype=source.guild_subtype,
        extends=list(extends),
        lines=lines,
        descriptions=descriptions,
    )


def _check_rank_rows(
    source: CastingSource, rank_rows: dict[int, int], general: list[RankToLearn]
) -> None:
    """A list's own "Rank to learn" row must agree with the general table.

    The per-list rows are copies of the Castings page table; a difference means the
    site contradicts itself, which the user needs to hear about.
    """
    expected = {r.level: r.instant_cast for r in general}
    for level, rank in rank_rows.items():
        if expected.get(level) != rank:
            raise ValueError(
                f"{source.page_title}: level {level} needs Rank {rank}, but the "
                f"Castings page says {expected.get(level)}"
            )


def extract_rank_to_learn(pages: SnapshotPages) -> list[RankToLearn]:
    """Read the general minimum-Rank table from the Castings page.

    Columns: Character Rank | Level (instant cast) | Level (ritual). "N/A" in the
    instant column means rituals only at that level.
    """
    soup = pages.soup(CASTINGS_PAGE)
    for table in soup.find_all("table"):
        header = [html.text(c) for c in html.cells(table.find("tr") or table)]
        if not header or header[0] != "Character Rank":
            continue

        rows: list[RankToLearn] = []
        for row in table.find_all("tr")[1:]:
            rank, instant, ritual = (html.text(c) for c in html.cells(row))
            rows.append(
                RankToLearn(
                    level=int(ritual),
                    instant_cast=int(rank) if instant.isdigit() else None,
                    ritual=int(rank),
                )
            )
            if instant.isdigit() and instant != ritual:
                raise ValueError(
                    f"{CASTINGS_PAGE}: instant {instant} != ritual {ritual}"
                )

        return rows

    raise ValueError(f"{CASTINGS_PAGE}: no minimum-Rank table found")


_CREATED_PAGE = "Player-created Castings"
"""The page with examples of player-created castings (Reinforce, Wall of Earth ...)."""


def extract_created_examples(pages: SnapshotPages) -> list[CastingDescription]:
    """The Player-created Castings page's example descriptions."""
    found = _descriptions(pages.soup(_CREATED_PAGE))
    return list({id(d): d for d in found.by_chain.values()}.values())


_EXTENDABLE = re.compile(r"with a (\d+) minute duration can be extended")


def extract_downcasting(pages: SnapshotPages) -> Downcasting:
    """The Castings page's down-casting table (levels dropped -> duration)."""
    soup = pages.soup(CASTINGS_PAGE)
    heading = soup.find(id="down")
    table = heading.find_next("table") if heading is not None else None
    intro = heading.find_next("p") if heading is not None else None
    extendable = (
        _EXTENDABLE.search(html.text(intro)) if isinstance(intro, Tag) else None
    )
    if not isinstance(table, Tag) or extendable is None:
        raise ValueError(f"{CASTINGS_PAGE}: no down-casting table")

    durations: dict[int, str] = {}
    for row in table.find_all("tr")[1:]:
        dropped, duration = (html.text(c) for c in html.cells(row))
        durations[int(dropped)] = duration

    return Downcasting(from_duration=f"{extendable[1]} minutes", durations=durations)


def extract_castings(
    pages: SnapshotPages, general_ranks: list[RankToLearn]
) -> list[CastingList]:
    """Build every casting list in `CASTING_SOURCES` from the snapshot pages.

    Raises `ValueError` if a page no longer has the expected layout, so a website
    change is noticed rather than producing wrong data.
    """
    every_miracle_list = [
        source.name
        for source in CASTING_SOURCES
        if source.casting_kind is CastingKind.MIRACLE
        and source.list_kind in (CastingListKind.PATH, CastingListKind.SECT)
        and source.availability is Availability.PLAYER
    ]
    mage_names = _mage_names(pages)
    lists: list[CastingList] = []
    for source in CASTING_SOURCES:
        casting_list = _extract_list(
            source,
            pages.soup(source.page_title, source.menu),
            every_miracle_list,
            general_ranks,
        )
        if source.list_kind is CastingListKind.SCHOOL:
            if source.name not in mage_names:
                raise ValueError(f"{MAGIC_PAGE}: no mage name for {source.name}")

            casting_list = casting_list.model_copy(
                update={"mage_name": mage_names[source.name]}
            )

        lists.append(casting_list)

    return lists


def _mage_names(pages: SnapshotPages) -> dict[str, str]:
    """The Types of Mage table: Primary School -> name ("Fire": "Pyromancer"), without
    the footnote marks."""
    soup = pages.soup(MAGIC_PAGE)
    heading = soup.find(id="mages")
    table = heading.find_next("table") if heading is not None else None
    if not isinstance(table, Tag):
        raise ValueError(f"{MAGIC_PAGE}: no Types of Mage table")

    names: dict[str, str] = {}
    for row in table.find_all("tr"):
        values = [
            " ".join("".join(c.find_all(string=True, recursive=False)).split())
            for c in html.cells(row)
        ]
        if len(values) == 2 and values[0] != "Primary School":
            names[values[0]] = values[1]

    return names


TRAPS_PAGE = "Scouting Lore"
"""The page with the trap table (its "(New)" version while there is one)."""

TRAPS = "Traps"
"""The trap table's name as a casting list."""


def extract_traps(pages: SnapshotPages) -> CastingList:
    """The trap table: each row a chain (Spike Trap 5 -> 10 -> ...), levels 0-5, with
    the descriptions' stated prerequisites. Its "Rank to Learn" row must match
    `TRAP_RANK_TO_LEARN`, so a rules change can't go unnoticed."""
    soup = pages.soup(TRAPS_PAGE)
    tables = _read_tables(soup)
    if tables.rank_to_learn != TRAP_RANK_TO_LEARN:
        raise ValueError(
            f"{TRAPS_PAGE}: trap Rank to learn is {tables.rank_to_learn}, "
            f"not {TRAP_RANK_TO_LEARN}"
        )

    if not tables.rows:
        raise ValueError(f"{TRAPS_PAGE}: no trap table found")

    lines, descriptions = _build_lines(tables.rows, _descriptions(soup))
    return CastingList(
        name=TRAPS,
        casting_kind=CastingKind.TRAP,
        list_kind=CastingListKind.TRAPS,
        lines=lines,
        descriptions=descriptions,
    )
