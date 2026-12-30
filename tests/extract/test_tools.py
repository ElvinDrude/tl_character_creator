"""The snapshot tools `/update-rules` runs: the Markdown converter, the change
report, the prerequisite gaps report and the casting effects draft."""

import json

import pytest
from bs4 import BeautifulSoup

from tl_character_creator.extract import (
    draft_casting_effects,
    find_prereq_gaps,
    report_changes,
)
from tl_character_creator.extract.fetch_rules import norm, page_id, to_markdown
from tl_character_creator.extract.pages import RULES_DIR, SnapshotPages, read_manifest
from tl_character_creator.rules import DataSet
from tl_character_creator.rules.loading import slug

MANIFEST = RULES_DIR / "manifest.json"


MARKERS = ("[RESTRICTED]", "[REQUEST]", "{--", "{++", "| --- |")
"""What the converter adds or keeps: the site's styles as text markers, and tables."""


def test_the_markdown_is_the_converted_html() -> None:
    """A page's Markdown is what the converter makes of its saved HTML today (the
    smallest page with each kind of marker or a table), so a change in the converter
    or markdownify shows up before a re-fetch."""
    manifest = read_manifest(MANIFEST.read_text(encoding="utf-8"))
    pages = [p for p in manifest["pages"] if "html_file" in p and "md_file" in p]
    texts = {
        p["id"]: (RULES_DIR / p["md_file"]).read_text(encoding="utf-8") for p in pages
    }
    chosen = {
        min(
            (p for p in pages if marker in texts[p["id"]]),
            key=lambda p: len(texts[p["id"]]),
        )["id"]
        for marker in MARKERS
    }
    for page in (p for p in pages if p["id"] in chosen and "url" in p):
        html = (RULES_DIR / page["html_file"]).read_text(encoding="utf-8")
        content = BeautifulSoup(html, "html.parser").find(id="content-space")
        assert content is not None, page["html_file"]
        markdown = to_markdown(content, page["url"], page["title"])
        assert markdown == texts[page["id"]], page["md_file"]


def test_page_names() -> None:
    """Page ids from links, file slugs, and "(New)" matching by base title."""
    assert page_id("/pages/799") == 799
    assert page_id("https://example.org/about") is None
    assert slug("Skills (New)") == "skills-new"
    assert norm("Player Created Castings (New)") == norm("Player-created Castings")


def test_the_change_report(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Against an older snapshot that lacked a page and called another by an older
    title, with the Skills page changed: the added and renamed pages are listed, and
    the Skills page first, as cost-critical."""
    current = json.loads(MANIFEST.read_text(encoding="utf-8"))
    old = json.loads(MANIFEST.read_text(encoding="utf-8"))
    added = old["pages"].pop()
    renamed = next(p for p in old["pages"] if p["id"] == 35)
    renamed["title"] = "Character Creation"
    skills = next(p for p in current["pages"] if p["id"] == 799)

    def git(*args: str) -> str:
        """Git as the report asks it: the old manifest, and the Skills page's diff."""
        if args[0] == "show":
            return json.dumps(old)

        return f"3\t1\t{RULES_DIR.as_posix()}/{skills['md_file']}\n"

    monkeypatch.setattr(report_changes, "git", git)
    report_changes.main()
    out = capsys.readouterr().out
    assert f"- {added['id']} {added['title']}" in out
    assert "- 35: Character Creation -> Characters" in out
    assert "- **COST** 799 Skills (New)  (+3 / -1 lines)" in out


def test_the_prerequisite_gaps_report_is_up_to_date(data: DataSet) -> None:
    """`PREREQUISITE_GAPS.md` is what `find_prereq_gaps` makes of the bundled data
    set (`/update-rules` regenerates it)."""
    pages = find_prereq_gaps.list_pages(SnapshotPages(RULES_DIR))
    findings = [
        finding
        for casting_list in [*data.castings, data.traps]
        for finding in find_prereq_gaps.renamings(
            casting_list, pages[casting_list.name]
        )
    ]
    text = find_prereq_gaps.report(findings, data.rules_snapshot.isoformat())
    expected = (RULES_DIR / "PREREQUISITE_GAPS.md").read_text(encoding="utf-8")
    assert text == expected


def test_the_casting_effects_draft_is_empty(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Every casting that may change weapon damage is curated, so the draft for the
    rest is empty."""
    draft_casting_effects.main()
    assert capsys.readouterr().out.strip() == "[]"
