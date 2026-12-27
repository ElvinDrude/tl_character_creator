"""Page lookup in the rules snapshot: "(New)" precedence and shared titles."""

import json
from pathlib import Path

import pytest

from tl_character_creator.extract.pages import SnapshotPages, base_title, read_manifest
from tl_character_creator.extract.report_changes import cost_critical_ids


def make_snapshot(tmp_path: Path, pages: list[dict[str, object]]) -> SnapshotPages:
    """Write a minimal snapshot (manifest + one HTML file per page) and index it."""
    (tmp_path / "html").mkdir()
    for page in pages:
        page["html_file"] = f"html/{page['id']}.html"
        (tmp_path / str(page["html_file"])).write_text(
            f"<div id='content-space'>{page['title']}</div>", encoding="utf-8"
        )

    manifest = {"fetched_at": "2026-12-23T00:00:00+00:00", "pages": pages}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return SnapshotPages(tmp_path)


def page(
    id: int, title: str, menu: str = "Player Rules", **extra: object
) -> dict[str, object]:
    """A manifest page entry under one menu heading."""
    return {"id": id, "title": title, "menu_paths": [[menu, title]], **extra}


def test_base_title() -> None:
    """The base title drops a "(New)" mark, in either case."""
    assert base_title("Order (New)") == "Order"
    assert base_title("Healers (new)") == "Healers"
    assert base_title("Order") == "Order"


def test_new_page_is_used_while_it_exists(tmp_path: Path) -> None:
    """A "(New)" page is used in place of the page it supersedes."""
    pages = make_snapshot(
        tmp_path,
        [page(1, "Castings", superseded_by=2), page(2, "Castings (New)")],
    )
    assert pages.soup("Castings").get_text() == "Castings (New)"


def test_plain_page_is_used_once_the_new_page_is_gone(tmp_path: Path) -> None:
    """Once the "(New)" page is gone, the plain page is used."""
    pages = make_snapshot(tmp_path, [page(1, "Castings")])
    assert pages.soup("Castings").get_text() == "Castings"


def test_menu_picks_between_pages_sharing_a_title(tmp_path: Path) -> None:
    """Pages sharing a title (e.g. the two "Animal" pages) need a menu to pick one."""
    pages = make_snapshot(
        tmp_path,
        [page(1, "Animal", "Religion"), page(2, "Animal", "Monster Manual (new)")],
    )
    with pytest.raises(ValueError, match="2 pages titled 'Animal'"):
        pages.soup("Animal")

    assert pages.soup("Animal", menu="Religion").get_text() == "Animal"


def test_missing_page_is_an_error(tmp_path: Path) -> None:
    """Asking for a page that isn't in the snapshot is an error."""
    pages = make_snapshot(tmp_path, [page(1, "Castings")])
    with pytest.raises(ValueError, match="0 pages titled 'Skills'"):
        pages.soup("Skills")


def test_cost_critical_pages() -> None:
    """The change report puts first the pages the costs and data come from: the
    tables, the casting lists and guilds (proscribed ones too), and "(New)" pages
    replacing them; not the Monster Manual or Money."""
    snapshot = Path(__file__).parents[2] / "rules"
    manifest = read_manifest((snapshot / "manifest.json").read_text(encoding="utf-8"))
    critical = cost_critical_ids(manifest["pages"])
    for page in (799, 787, 794, 582, 742, 522, 221, 113, 118, 833):
        assert page in critical, page

    for page in (496, 546, 120):
        assert page not in critical, page
