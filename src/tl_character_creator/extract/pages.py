"""Access to the rules snapshot pages, and HTML helpers shared by the extractors."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import NotRequired, TypedDict

from bs4 import BeautifulSoup, Tag

from tl_character_creator.rules.models import Restriction, RestrictionKind

RULES_DIR = Path("rules")
"""The rules snapshot folder, relative to the repository root (run the tools from
there)."""

DOCS_DIR = Path("docs")
"""The project's documents, where the tools write their reports (e.g.
`EXAMPLES.md`), relative to the repository root."""


class ManifestPage(TypedDict):
    """One page in the snapshot's `manifest.json`, as `fetch_rules` writes it."""

    id: int
    title: str
    menu_paths: list[list[str]]
    is_new: bool
    superseded_by: NotRequired[int]
    supersedes: NotRequired[list[int]]
    url: NotRequired[str]
    html_file: NotRequired[str]
    md_file: NotRequired[str]
    error: NotRequired[str]


class Manifest(TypedDict):
    """The snapshot's `manifest.json`: where and when it was fetched, and its pages."""

    source: str
    menu: str
    fetched_at: str
    precedence_rule: str
    pages: list[ManifestPage]


def read_manifest(text: str) -> Manifest:
    """Parse a `manifest.json` (from the snapshot, or an older one from git)."""
    return json.loads(text)


MARKER_KINDS = {
    "restrict": RestrictionKind.RESTRICTED,
    "request": RestrictionKind.REQUEST,
}
"""Site CSS class -> restriction kind."""

LEVEL_GATE = re.compile(r"Level\s+(\d+)\+")
"""A "Level N+" marker: the restriction applies from level N upwards."""


SPELLING_FIXES = {"Beserker": "Berserker"}
"""The site's misspellings, corrected wherever they're read (R115)."""


def spelling_fixed(text: str) -> str:
    """Text with the site's misspellings corrected ("Beserker" -> "Berserker")."""
    for wrong, right in SPELLING_FIXES.items():
        text = text.replace(wrong, right)

    return text


def text(tag: Tag) -> str:
    """A tag's visible text with whitespace collapsed to single spaces.

    No separator is added between child tags, so inline markup doesn't gain stray
    spaces ("(<span>NCO</span>)" stays "(NCO)").
    """
    return " ".join(tag.get_text().split())


def css_classes(tag: Tag) -> list[str]:
    """The tag's CSS classes (BeautifulSoup may give a string or a list)."""
    value = tag.get("class")
    if value is None:
        return []

    return [value] if isinstance(value, str) else list(value)


def own_text(cell: Tag) -> str:
    """A cell's text without footnote marks (`<sup>`), spaces collapsed."""
    parts = [
        piece
        for piece in cell.find_all(string=True)
        if not any(p.name == "sup" for p in piece.parents)
    ]
    return " ".join("".join(parts).split())


def table_after(soup: BeautifulSoup, heading_id: str) -> Tag | None:
    """The first table after the element with this id (None: no such element or
    table)."""
    heading = soup.find(id=heading_id)
    table = heading.find_next("table") if heading is not None else None
    return table if isinstance(table, Tag) else None


def required_table_after(soup: BeautifulSoup, heading_id: str, missing: str) -> Tag:
    """The first table after the element with this id, or a ValueError saying
    what's `missing` (a reworded page is noticed)."""
    table = table_after(soup, heading_id)
    if table is None:
        raise ValueError(missing)

    return table


def marker_restrictions(tag: Tag, from_level: int | None = None) -> list[Restriction]:
    """The restrictions a tag's marker classes give (`MARKER_KINDS`), from a level
    if given (a "Level N+" span's)."""
    return [
        Restriction(kind=kind, from_level=from_level)
        for css, kind in MARKER_KINDS.items()
        if css in css_classes(tag)
    ]


def cite_label(cite: Tag) -> str:
    """A `<cite>` label, normalised: "Pre-requisites:" -> "prerequisite", "Cost:"
    -> "cost"."""
    label = text(cite).lower().rstrip(": ").replace("-", "")
    label = re.sub(r"\s+", " ", label)
    return "prerequisite" if label.startswith("prerequisite") else label


def cite_value(cite: Tag) -> str:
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


def definitions(
    tag: BeautifulSoup | Tag, recursive: bool = True
) -> Iterator[tuple[Tag, Tag]]:
    """Each term of the definition lists in `tag` with its description (`<dt>`,
    `<dd>`); a term with none is skipped. `recursive` False: only `tag`'s own
    terms (`tag` being a `<dl>`)."""
    for dt in tag.find_all("dt", recursive=recursive):
        dd = dt.find_next_sibling("dd")
        if isinstance(dd, Tag):
            yield dt, dd


def cells(row: Tag) -> list[Tag]:
    """A table row's direct `td`/`th` cells."""
    return list(row.find_all(["td", "th"], recursive=False))


NEW_SUFFIX = re.compile(r"\s*\(new\)\s*$", re.IGNORECASE)
"""The "(New)" title suffix of a page that replaces an older page."""


def base_title(title: str) -> str:
    """A page title without any "(New)" suffix: "Order (New)" -> "Order"."""
    return NEW_SUFFIX.sub("", title)


class SnapshotPages:
    """Current snapshot pages, looked up by base title.

    Pages are named without their "(New)" suffix, so callers don't need to know
    whether a rules change is still pending: "Order" finds "Order (New)" while it
    exists, and the plain "Order" page once the change has been accepted and the
    "(New)" page removed.
    """

    def __init__(self, rules_dir: Path) -> None:
        """Index the snapshot's manifest, skipping pages replaced by a "(New)" page."""
        self.rules_dir = rules_dir
        manifest = read_manifest(
            (rules_dir / "manifest.json").read_text(encoding="utf-8")
        )
        self.snapshot = date.fromisoformat(manifest["fetched_at"][:10])
        self._by_title: dict[str, list[ManifestPage]] = {}
        for page in manifest["pages"]:
            if page.get("superseded_by") or "html_file" not in page:
                continue

            self._by_title.setdefault(base_title(page["title"]), []).append(page)

    def page(self, title: str, menu: str | None = None) -> ManifestPage:
        """The current page with this base title.

        `menu` picks between pages that share a title (e.g. "Animal" is both a
        Religion page and a Monster Manual page): only pages with that heading in
        their menu path are considered. An ambiguous or missing page is an error.
        """
        candidates = [
            page
            for page in self._by_title.get(title, [])
            if menu is None or any(menu in path for path in page["menu_paths"])
        ]
        if len(candidates) != 1:
            where = f" under {menu!r}" if menu else ""
            raise ValueError(f"{len(candidates)} pages titled {title!r}{where}")

        return candidates[0]

    def soup(self, title: str, menu: str | None = None) -> BeautifulSoup:
        """Parse the saved HTML of the current page with this base title (see
        `page`)."""
        html_file = self.page(title, menu).get("html_file")
        assert html_file is not None  # only fetched pages are indexed
        path = self.rules_dir / html_file
        return BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
