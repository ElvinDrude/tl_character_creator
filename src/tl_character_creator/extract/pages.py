"""Access to the rules snapshot pages, and HTML helpers shared by the extractors."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any, NotRequired, TypedDict

from bs4 import BeautifulSoup, Tag

from tl_character_creator.rules.models import RestrictionKind

RULES_DIR = Path("rules")
"""The rules snapshot folder, relative to the repository root (run the tools from
there)."""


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
        manifest = json.loads((rules_dir / "manifest.json").read_text(encoding="utf-8"))
        self.snapshot = date.fromisoformat(manifest["fetched_at"][:10])
        self._by_title: dict[str, list[dict[str, Any]]] = {}
        for page in manifest["pages"]:
            if page.get("superseded_by") or "html_file" not in page:
                continue

            self._by_title.setdefault(base_title(page["title"]), []).append(page)

    def soup(self, title: str, menu: str | None = None) -> BeautifulSoup:
        """Parse the saved HTML of the current page with this base title.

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

        path = self.rules_dir / str(candidates[0]["html_file"])
        return BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
