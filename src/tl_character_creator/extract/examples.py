"""The worked examples on the rules pages, and the register of which test checks each
(`rules/examples.yaml`). `rules/EXAMPLES.md` is generated from the register.

Each register entry finds its example by page and the example's opening words
(`quote`), and holds a fingerprint of the whole text (`digest`), so a reworded example
is noticed. Run `python -m tl_character_creator.extract.examples` after a new snapshot
(`/update-rules`): it lists the examples that are new or changed, and the entries whose
example is gone, then rewrites `EXAMPLES.md`.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from enum import StrEnum
from pathlib import Path
from typing import Any

import yaml
from pydantic import Field

from ..rules.frozen import FrozenModel
from ..rules.loading import read_yaml
from .pages import RULES_DIR, ManifestPage, read_manifest

REGISTER = RULES_DIR / "examples.yaml"
"""The register: one entry per example."""

MARKDOWN = RULES_DIR / "EXAMPLES.md"
"""The register as a document, generated."""

QUOTE_LENGTH = 60
"""Characters of an example's opening that identify it on its page (more where two
examples on a page open alike)."""

_START = re.compile(r"^\s*>?\s*[*_]*Examples?[*_]*\s*[:.]")
_HEADING = re.compile(r"^#+\s+(.*)")


class ExampleStatus(StrEnum):
    """Whether a test checks an example (`meaning` says what each status means)."""

    TESTED = "tested"
    PARTIAL = "partial"
    UNTESTED = "untested"
    FAILS = "fails"
    NOT_BUILT = "not_built"
    OUT_OF_SCOPE = "out_of_scope"

    @property
    def label(self) -> str:
        """As the document shows it."""
        return {
            ExampleStatus.PARTIAL: "partly tested",
            ExampleStatus.NOT_BUILT: "not built",
            ExampleStatus.OUT_OF_SCOPE: "out of scope",
            ExampleStatus.FAILS: "**fails**",
        }.get(self, self.value)

    @property
    def meaning(self) -> str:
        """What the status means."""
        return _MEANINGS[self]


_MEANINGS = {
    ExampleStatus.TESTED: "a test asserts the example's numbers or outcome",
    ExampleStatus.PARTIAL: "a test covers part of it (the note says which part isn't)",
    ExampleStatus.UNTESTED: (
        "the app models it, but no test checks the example (the note sketches one)"
    ),
    ExampleStatus.FAILS: "the app gives a different answer from the example",
    ExampleStatus.NOT_BUILT: "character building the app doesn't model (yet)",
    ExampleStatus.OUT_OF_SCOPE: (
        "in-play mechanics, GM, monsters, money, crafting, old rules, flavour"
    ),
}


class RuleExample(FrozenModel):
    """One "Example:" passage on a rules page."""

    page: int
    title: str
    """The page's title."""
    section: str
    """The heading it's under."""
    entry: str
    """The skill or casting it's under, if any (a definition's term)."""
    text: str
    """The example, whitespace collapsed, without its "Example:"."""

    def opening(self, length: int) -> str:
        """The example's first `length` characters."""
        return self.text[:length]

    @property
    def digest(self) -> str:
        """A fingerprint of the whole text, to notice a reworded example."""
        return hashlib.sha1(self.text.encode()).hexdigest()[:10]


class RegisterEntry(FrozenModel):
    """Which test checks one example, or why none does."""

    page: int
    quote: str
    """The example's opening words (`QUOTE_LENGTH` characters, or more)."""
    digest: str
    """`RuleExample.digest` when the entry was written."""
    status: ExampleStatus
    tests: list[str] = Field(default_factory=list[str])
    """The tests that check it (`tests/<path>.py::<name>`)."""
    note: str | None = None
    doubt: str | None = None
    """Why the example looks wrong (and whether the user confirmed it), if it does."""


def rule_examples(rules_dir: Path = RULES_DIR) -> list[RuleExample]:
    """Every "Example:" passage on the current pages (superseded pages left out), in
    page order."""
    manifest = read_manifest((rules_dir / "manifest.json").read_text(encoding="utf-8"))
    pages = [
        p for p in manifest["pages"] if "md_file" in p and "superseded_by" not in p
    ]
    found: list[RuleExample] = []
    for page in sorted(pages, key=lambda p: p["id"]):
        found += _page_examples(page, page.get("md_file", ""), rules_dir)

    return found


def _page_examples(
    page: ManifestPage, md_file: str, rules_dir: Path
) -> list[RuleExample]:
    """The examples on one page (its Markdown file): each "Example:" blockquote, up to
    the next example or the end of the quote, with the heading and definition it's
    under."""
    lines = (rules_dir / md_file).read_text(encoding="utf-8").splitlines()
    found: list[RuleExample] = []
    heading = entry = ""
    index = 0
    while index < len(lines):
        line = lines[index]
        if match := _HEADING.match(line):
            heading, entry = match.group(1).strip(), ""
        elif _is_term(lines, index):
            entry = line.strip()
        elif _START.match(line):
            text = [line]
            index += 1
            while (
                index < len(lines)
                and lines[index].strip().startswith(">")
                and not _START.match(lines[index])
            ):
                text.append(lines[index])
                index += 1

            found.append(
                RuleExample(
                    page=page["id"],
                    title=page["title"],
                    section=heading,
                    entry=entry,
                    text=_clean(text),
                )
            )
            continue

        index += 1

    return found


def _is_term(lines: list[str], index: int) -> bool:
    """Whether a line is a definition's term (the next line starts its definition)."""
    line = lines[index]
    return (
        bool(line)
        and not line.startswith((" ", ">", "-", "|", "[", ":", "<!--"))
        and index + 1 < len(lines)
        and lines[index + 1].startswith(":")
    )


def _clean(lines: list[str]) -> str:
    """An example's text: quote markers and its "Example:" dropped, whitespace
    collapsed."""
    text = " ".join(line.strip().lstrip(">").strip() for line in lines)
    text = _START.sub("", text, count=1)
    return " ".join(text.split())


def quotes(examples: list[RuleExample]) -> dict[tuple[int, str], RuleExample]:
    """Each example by (page, opening words): `QUOTE_LENGTH` characters, or more where
    examples on a page open alike. An example repeated word for word on a page (e.g.
    Extend Range's, Skills) is one."""
    found: dict[tuple[int, str], RuleExample] = {}
    for page in sorted({e.page for e in examples}):
        texts = {e.text: e for e in examples if e.page == page}
        on_page = list(texts.values())
        length = QUOTE_LENGTH
        while True:
            openings = Counter(e.opening(length) for e in on_page)
            if all(n == 1 for n in openings.values()) or length > 1000:
                break

            length += 20

        found |= {(page, e.opening(length)): e for e in on_page}

    return found


def read_register(path: Path = REGISTER) -> list[RegisterEntry]:
    """The register's entries."""
    data: list[dict[str, Any]] = read_yaml(path)
    return [RegisterEntry.model_validate(item) for item in data]


def write_register(entries: list[RegisterEntry], path: Path = REGISTER) -> None:
    """Write the register (fields at their default left out)."""
    data = [e.model_dump(mode="json", exclude_defaults=True) for e in entries]
    text: str = yaml.safe_dump(  # pyright: ignore[reportUnknownMemberType]
        data, sort_keys=False, allow_unicode=True, width=88
    )
    header = (
        "# Every worked example on the current rules pages and the test that checks\n"
        "# it, or why none does (`extract/examples.py`). EXAMPLES.md is generated\n"
        "# from this file.\n"
    )
    path.write_text(header + text, encoding="utf-8")


def compare(
    examples: list[RuleExample], entries: list[RegisterEntry]
) -> tuple[list[RuleExample], list[tuple[RegisterEntry, RuleExample]], list[str]]:
    """The examples with no entry (new), the entries whose example was reworded
    (changed), and the entries whose example is gone or found twice."""
    by_quote = quotes(examples)
    claimed: dict[tuple[int, str], RegisterEntry] = {}
    gone: list[str] = []
    changed: list[tuple[RegisterEntry, RuleExample]] = []
    for entry in entries:
        matches = [
            key
            for key in by_quote
            if key[0] == entry.page and by_quote[key].text.startswith(entry.quote)
        ]
        if len(matches) != 1:
            what = "gone" if not matches else "found more than once"
            gone.append(f"{entry.page}: {entry.quote!r} ({what})")
            continue

        claimed[matches[0]] = entry
        example = by_quote[matches[0]]
        if example.digest != entry.digest:
            changed.append((entry, example))

    new = [e for key, e in by_quote.items() if key not in claimed]
    return new, changed, gone


def markdown(examples: list[RuleExample], entries: list[RegisterEntry]) -> str:
    """The register as `EXAMPLES.md`: the counts, the doubtful examples, then every
    example by page."""
    entry_of: dict[int, RegisterEntry] = {}
    for entry in entries:
        for example in examples:
            if example.page == entry.page and example.text.startswith(entry.quote):
                entry_of[id(example)] = entry

    ids = _ids(examples)
    counts = Counter(entry_of[id(e)].status for e in examples if id(e) in entry_of)
    out = [
        "# Rules examples register",
        "",
        "Every worked example on the current rules pages (superseded pages left out),",
        "and the test that checks it, or why none does. Generated from",
        "`examples.yaml` by `python -m tl_character_creator.extract.examples`: edit",
        "that file, not this one.",
        "",
        "| Status | Meaning | Count |",
        "| --- | --- | --- |",
    ]
    for status in ExampleStatus:
        out.append(f"| {status.label} | {status.meaning} | {counts[status]} |")

    out += [f"| | total | {len(examples)} |", "", "## Doubtful examples", ""]
    out += [
        "Examples that look wrong against their own page, another page, or a ruling.",
        "",
        "| Example | Section | Doubt |",
        "| --- | --- | --- |",
    ]
    for example in examples:
        entry = entry_of.get(id(example))
        if entry is not None and entry.doubt:
            where = example.section + (f" / {example.entry}" if example.entry else "")
            link = (
                f"[{ids[id(example)]}](https://www.bathlarp.co.uk/pages/{example.page})"
            )
            out.append(f"| {link} | {_cell(where)} | {_cell(entry.doubt)} |")

    out += ["", "## By page"]
    for page in sorted({e.page for e in examples}):
        on_page = [e for e in examples if e.page == page]
        out += _page_table(on_page, entry_of, ids)

    return "\n".join(out) + "\n"


def _page_table(
    on_page: list[RuleExample],
    entry_of: dict[int, RegisterEntry],
    ids: dict[int, str],
) -> list[str]:
    """One page's section of the document."""
    first = on_page[0]
    counts = Counter(entry_of[id(e)].status for e in on_page if id(e) in entry_of)
    summary = ", ".join(
        f"{status.label.strip('*')} {counts[status]}"
        for status in ExampleStatus
        if counts[status]
    )
    out = [
        "",
        f"### {first.page} {first.title} ({len(on_page)})",
        "",
        f"<https://www.bathlarp.co.uk/pages/{first.page}> — {summary}",
        "",
        "| Id | Where | Example | Status | Test / note |",
        "| --- | --- | --- | --- | --- |",
    ]
    for example in on_page:
        entry = entry_of.get(id(example))
        status = entry.status.label if entry else "**not in the register**"
        test = ", ".join(f"`{t}`" for t in entry.tests) if entry else ""
        note = entry.note if entry and entry.note else ""
        both = f"{test}: {note}" if test and note else test or note
        where = example.entry or example.section
        text = _short(example.text)
        out.append(
            f"| {ids[id(example)]} | {_cell(where)} | {_cell(text)} | {status} | "
            f"{_cell(both)} |"
        )

    return out


def _ids(examples: list[RuleExample]) -> dict[int, str]:
    """Each example's id in the document: its page and place on the page ("799-4")."""
    ids: dict[int, str] = {}
    seen: Counter[int] = Counter()
    for example in examples:
        seen[example.page] += 1
        ids[id(example)] = f"{example.page}-{seen[example.page]}"

    return ids


def _short(text: str, length: int = 150) -> str:
    """The text, cut at a word to about `length` characters."""
    if len(text) <= length:
        return text

    return text[:length].rsplit(" ", 1)[0] + " ..."


def _cell(text: str) -> str:
    """Text for a table cell (pipes escaped)."""
    return text.replace("|", "\\|").strip()


def main() -> None:
    """List the examples new or changed since the register was written and the
    entries whose example is gone; rewrite `EXAMPLES.md`."""
    examples = rule_examples()
    entries = read_register()
    new, changed, gone = compare(examples, entries)
    print(f"{len(examples)} examples, {len(entries)} register entries")
    for example in new:
        print(f"- new: {example.page} {example.title}: {_short(example.text, 80)}")

    for entry, example in changed:
        print(f"- changed: {entry.page}: {_short(example.text, 80)}")

    for line in gone:
        print(f"- gone: {line}")

    MARKDOWN.write_text(markdown(examples, entries), encoding="utf-8")
    print(f"wrote {MARKDOWN}")


if __name__ == "__main__":
    main()
