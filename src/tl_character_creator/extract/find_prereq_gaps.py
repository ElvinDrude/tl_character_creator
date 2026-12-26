"""List casting/trap table rows that change name without a stated prerequisite.

Rule (from the user): within a row of a casting/trap table, each entry requires the
earlier entries in that row. When the name changes partway along a row
(e.g. Ignite -> Combust 2), the later entry's description should say
"Prerequisite: <earlier entry>". This script finds the name changes and checks for that.

Writes rules/PREREQUISITE_GAPS.md. Run from the repository root:
  uv run python -m tl_character_creator.extract.find_prereq_gaps
Only current pages are checked: a page superseded by a "(New)" page is skipped.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from bs4 import BeautifulSoup, Tag

from .pages import RULES_DIR, ManifestPage, css_classes, read_manifest

LEVEL_RE = re.compile(r"^Level\s+(\d+)$", re.IGNORECASE)
VARIANT_RE = re.compile(r"\s*\((?:[A-Z]|Single|Double)\)\s*$")
# Words that scale a spell/trap rather than rename it, anywhere in the name
# (Trip and Entangle -> Double Trip and Entangle;
# Reduce Weakness -> Reduce Double Weakness).
MULTIPLIERS = re.compile(
    r"\b(?:Single|Double|Triple|Quadruple|Quintuple)\s+", re.IGNORECASE
)
# Mastery steps are the same skill levelling up
# (Disguise Proficiency -> Disguise Specialisation).
MASTERY = re.compile(
    r"\s+(?:Proficiency|Specialisation|Expertise|(?:Advanced |Legendary )?Mastery)$",
    re.IGNORECASE,
)


def clean(text: str) -> str:
    """Text with runs of whitespace collapsed to single spaces, and trimmed."""
    return re.sub(r"\s+", " ", text).strip()


def base_name(entry: str) -> str:
    """Name with level numbers, variants and multipliers removed, lower-cased.

    'Fire Dart 4' -> 'fire dart'; 'Destroy (R)' -> 'destroy';
    'Double Fracture Trap' -> 'fracture trap'.
    """
    name = VARIANT_RE.sub("", entry)
    name = re.sub(r"\s*\d+$", "", name)
    name = re.sub(r"<n>|\(n\)", "", name, flags=re.IGNORECASE)
    name = MULTIPLIERS.sub("", name.strip())
    name = MASTERY.sub("", name.strip())
    return clean(name).lower()


@dataclass
class Entry:
    """A casting or trap in a table row, with its level and description link."""

    text: str
    level: int
    anchor: str | None


@dataclass
class Finding:
    """An entry whose name differs from the entry before it in the row."""

    page: ManifestPage
    table_label: str
    prev: Entry
    new: Entry
    prereq: str | None

    @property
    def status(self) -> str:
        """missing (no stated prerequisite), ok (it names the earlier entry) or
        mismatch (it names something else)."""
        if self.prereq is None:
            return "missing"

        if base_name(self.prev.text) in self.prereq.lower():
            return "ok"

        return "mismatch"


def descriptions(soup: BeautifulSoup) -> dict[str, tuple[str, str | None]]:
    """Map anchor id and lower-cased title -> (title, prerequisite text or None)."""
    out: dict[str, tuple[str, str | None]] = {}
    for dt in soup.find_all("dt"):
        dd = dt.find_next_sibling("dd")
        prereq = None
        if dd is not None:
            for cite in dd.find_all("cite"):
                if clean(cite.get_text()).lower().startswith("prerequisite"):
                    parts: list[str] = []
                    for sib in cite.next_siblings:
                        if isinstance(sib, Tag) and sib.name in ("br", "cite"):
                            break

                        parts.append(
                            sib.get_text() if isinstance(sib, Tag) else str(sib)
                        )

                    prereq = clean("".join(parts))
                    break

            # Prose form: "To learn X, a character must first learn Y."
            prose = re.findall(
                r"must first (?:learn|know|have)\s+([^.]+)\.", clean(dd.get_text())
            )
            if prose:
                parts = [p for p in [prereq, *(clean(x) for x in prose)] if p]
                prereq = "; ".join(dict.fromkeys(parts))

        title = clean(dt.get_text())
        value = (title, prereq)
        span = dt.find(id=True)
        if span is not None:
            out[str(span["id"])] = value

        out[base_name(title)] = value

    return out


def level_tables(soup: BeautifulSoup) -> Iterator[tuple[str, list[Entry]]]:
    """Yield (label, row entries) for each data row under a 'Level N' header row.

    One HTML table can hold several sections (e.g. 'Low Level' levels 0-4, then
    'High Level' levels 5-10), each with its own title and Level header rows, so the
    label and column->level map are updated whenever a new header row appears.
    """
    for table in soup.find_all("table"):
        label = ""
        levels: dict[int, int] = {}
        for tr in table.find_all("tr"):
            cells = tr.find_all(["td", "th"])
            found = {
                c: int(m.group(1))
                for c, cell in enumerate(cells)
                if (m := LEVEL_RE.match(clean(cell.get_text())))
            }
            if len(found) >= 2:
                levels = found
                continue

            if "title" in css_classes(tr):
                first = clean(cells[0].get_text()) if cells else ""
                if first and "clarification" not in css_classes(tr):
                    label = first

                continue

            if not levels:
                continue

            entries: list[Entry] = []
            for c, cell in enumerate(cells):
                for struck in cell.find_all("span", class_="oldtext"):
                    struck.decompose()  # struck through on the site: being removed

                text = clean(cell.get_text())
                if (
                    c not in levels
                    or not text
                    or re.fullmatch(r"[\d\s\-\u2013]+|No Minimum", text)
                ):
                    continue

                a = cell.find("a", href=re.compile(r"^#"))
                entries.append(
                    Entry(text, levels[c], str(a["href"])[1:] if a else None)
                )

            if len(entries) >= 2:
                yield label, entries


def main() -> None:
    """Write `PREREQUISITE_GAPS.md` from the current snapshot pages."""
    manifest = read_manifest((RULES_DIR / "manifest.json").read_text(encoding="utf-8"))
    findings: list[Finding] = []
    for page in manifest["pages"]:
        if page.get("superseded_by") or "html_file" not in page:
            continue

        soup = BeautifulSoup(
            (RULES_DIR / page["html_file"]).read_text(encoding="utf-8"), "html.parser"
        )
        descs = descriptions(soup)
        for label, row in level_tables(soup):
            for prev, new in zip(row, row[1:], strict=False):
                if base_name(prev.text) == base_name(new.text):
                    continue

                desc = descs.get(new.anchor or "") or descs.get(base_name(new.text))
                findings.append(
                    Finding(page, label, prev, new, desc[1] if desc else None)
                )

    lines = [
        "# Prerequisite gaps in casting and trap tables",
        "",
        "Generated by `python -m tl_character_creator.extract.find_prereq_gaps` "
        f"from the snapshot fetched "
        f"{manifest['fetched_at']}. Do not edit by hand.",
        "",
        "Within a table row, every entry requires the earlier entries. "
        "Where the **name changes**",
        "partway along a row, the later entry's description should state",
        "`Prerequisite: <earlier entry>`. Statuses:",
        "",
        "- **missing**: the description has no Prerequisite line.",
        "- **mismatch**: a Prerequisite is stated but does not name the earlier "
        "entry in the row.",
        "  Both apply: the earlier row entry *and* the stated prerequisite "
        "are required.",
        "- **ok**: the stated Prerequisite names the earlier entry "
        "(listed for completeness).",
        "",
        "Until the site is fixed, the app treats the row order as the "
        "prerequisite chain.",
        "",
    ]
    for status in ("missing", "mismatch", "ok"):
        group = [f for f in findings if f.status == status]
        lines += [f"## {status.capitalize()} ({len(group)})", ""]
        if not group:
            lines += ["- none", ""]
            continue

        lines += [
            "| Page | Table | Earlier entry (level) | Renamed entry (level) "
            "| Stated prerequisite |",
            "| --- | --- | --- | --- | --- |",
        ]
        for f in group:
            lines.append(
                f"| {f.page['id']} {f.page['title']} | {f.table_label} "
                f"| {f.prev.text} ({f.prev.level}) "
                f"| {f.new.text} ({f.new.level}) | {f.prereq or '-'} |"
            )

        lines.append("")

    (RULES_DIR / "PREREQUISITE_GAPS.md").write_text("\n".join(lines), encoding="utf-8")
    counts = {
        s: sum(f.status == s for f in findings) for s in ("missing", "mismatch", "ok")
    }
    print(f"wrote PREREQUISITE_GAPS.md: {counts}")


if __name__ == "__main__":
    main()
