"""Download the TonyLARP rules from the BathLARP website "System" menu.

Writes, into the snapshot folder `rules/`:
  html/<id>-<slug>.html   raw content-space HTML of each page
  md/<id>-<slug>.md       Markdown conversion (tables preserved)
  manifest.json           page list, menu path, and "(New)" precedence

Run from the repository root:
  uv run python -m tl_character_creator.extract.fetch_rules            (download)
  uv run python -m tl_character_creator.extract.fetch_rules --offline  (re-convert
                                                                         saved html)
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.request
from datetime import UTC, datetime
from typing import NamedTuple

from bs4 import BeautifulSoup, Tag
from markdownify import markdownify

from .pages import (
    NEW_SUFFIX,
    RULES_DIR,
    Manifest,
    ManifestPage,
    base_title,
    css_classes,
    read_manifest,
)

BASE = "https://www.bathlarp.co.uk"
MENU_LABEL = "System"
UA = "Mozilla/5.0 (tl-character-creator rules fetcher)"
DELAY_S = 1.0


class MenuEntry(NamedTuple):
    """A link in the site menu, with the menu headings above it."""

    id: int
    title: str
    menu_path: list[str]


def get(url: str) -> str:
    """The page at `url`, as text."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def page_id(href: str) -> int | None:
    """The site's page id in a link ("/pages/799" -> 799), if it is a page link."""
    m = re.search(r"/pages/(\d+)", href)
    return int(m.group(1)) if m else None


def slug(title: str) -> str:
    """A page title as a file name part: "Skills (New)" -> "skills-new"."""
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def norm(title: str) -> str:
    """Key used to match 'X (New)' with 'X' (ignores case, hyphens, spaces)."""
    return re.sub(r"[^a-z0-9]", "", base_title(title).lower())


def annotate(content: Tag) -> None:
    """Turn meaningful CSS classes into visible text markers before conversion.

    Site stylesheet semantics:
      .restrict  brown   -> restricted skill: Guild must teach it
      .request   red     -> restricted skill: must be requested from Character Ref
      .oldtext   strike  -> wording being removed   -> {--text--}
      .newtext   green   -> wording being added     -> {++text++}
    """
    for el in content.find_all(class_=True):
        classes = set(css_classes(el))
        tags = [
            t
            for c, t in (("restrict", "RESTRICTED"), ("request", "REQUEST"))
            if c in classes
        ]
        if tags and el.name == "tr":
            cell = el.find(["td", "th"])
            if cell is not None:
                cell.insert(0, " ".join(f"[{t}]" for t in tags) + " ")
        elif tags:
            el.insert(0, f"[{' '.join(tags)}: ")
            el.append("]")

        if "oldtext" in classes:
            el.insert(0, "{--")
            el.append("--}")

        if "newtext" in classes:
            el.insert(0, "{++")
            el.append("++}")


def to_markdown(content: Tag, url: str, title: str) -> str:
    """A page's content as Markdown, with the site's markers as text and a header
    naming the source page."""
    annotate(content)
    header = f"<!-- source: {url} | title: {title} -->\n\n"
    md = markdownify(str(content), heading_style="ATX", bullets="-")
    md = re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"
    return header + md


def reconvert() -> None:
    """Regenerate md/ from the saved html/ without hitting the website."""
    manifest = read_manifest((RULES_DIR / "manifest.json").read_text(encoding="utf-8"))
    for p in manifest["pages"]:
        if "html_file" not in p or "md_file" not in p or "url" not in p:
            continue  # not fetched: see its `error`

        content = BeautifulSoup(
            (RULES_DIR / p["html_file"]).read_text(encoding="utf-8"), "html.parser"
        ).find(id="content-space")
        if content is None:
            raise ValueError(f"{p['html_file']}: no content-space div")

        (RULES_DIR / p["md_file"]).write_text(
            to_markdown(content, p["url"], p["title"]), encoding="utf-8"
        )

    print(f"reconverted {len(manifest['pages'])} pages")


def walk_menu(ul: Tag, path: list[str], out: list[MenuEntry]) -> None:
    """Add every page link under the menu list `ul` to `out`, depth first."""
    for li in ul.find_all("li", recursive=False):
        a = li.find("a")
        if a is None:
            continue

        title = a.get_text(strip=True)
        pid = page_id(str(a.get("href", "")))
        if pid is not None:
            out.append(MenuEntry(pid, title, path + [title]))

        sub = li.find("ul", recursive=False)
        if sub is not None:
            walk_menu(sub, path + [title], out)


def main() -> None:
    """Download every page in the System menu and write the snapshot."""
    soup = BeautifulSoup(get(BASE + "/"), "html.parser")
    label = next((t for t in soup.find_all("label") if t.string == MENU_LABEL), None)
    section = None if label is None else label.find_next_sibling("ul")
    if section is None:
        raise ValueError(f"menu '{MENU_LABEL}' not found")

    entries: list[MenuEntry] = []
    walk_menu(section, [], entries)

    # Pages can appear more than once in the menu; keep every menu path.
    pages: dict[int, ManifestPage] = {}
    for e in entries:
        p = pages.setdefault(
            e.id, {"id": e.id, "title": e.title, "menu_paths": [], "is_new": False}
        )
        if e.menu_path not in p["menu_paths"]:
            p["menu_paths"].append(e.menu_path)

    # "(New)" precedence: X (New) supersedes X.
    by_key: dict[str, list[ManifestPage]] = {}
    for p in pages.values():
        p["is_new"] = bool(NEW_SUFFIX.search(p["title"]))
        by_key.setdefault(norm(p["title"]), []).append(p)

    for group in by_key.values():
        news = [p for p in group if p["is_new"]]
        for p in group:
            if not p["is_new"] and news:
                p["superseded_by"] = news[0]["id"]

            if p["is_new"]:
                olds = [q["id"] for q in group if not q["is_new"]]
                if olds:
                    p["supersedes"] = olds

    (RULES_DIR / "html").mkdir(exist_ok=True)
    (RULES_DIR / "md").mkdir(exist_ok=True)
    for p in sorted(pages.values(), key=lambda p: p["id"]):
        url = f"{BASE}/pages/{p['id']}"
        print(f"fetching {p['id']:>4} {p['title']}")
        page = BeautifulSoup(get(url), "html.parser")
        content = page.find(id="content-space")
        if content is None:
            p["error"] = "no content-space div"
            continue

        name = f"{p['id']}-{slug(p['title'])}"
        p["url"] = url
        p["html_file"] = f"html/{name}.html"
        p["md_file"] = f"md/{name}.md"
        (RULES_DIR / p["html_file"]).write_text(str(content) + "\n", encoding="utf-8")
        (RULES_DIR / p["md_file"]).write_text(
            to_markdown(content, url, p["title"]), encoding="utf-8"
        )
        time.sleep(DELAY_S)

    # Remove files for pages that are no longer in the menu.
    keep = {
        file
        for p in pages.values()
        for file in (p.get("html_file"), p.get("md_file"))
        if file is not None
    }
    for d in ("html", "md"):
        for f in (RULES_DIR / d).iterdir():
            if f"{d}/{f.name}" not in keep:
                print(f"removing stale {d}/{f.name}")
                f.unlink()

    manifest: Manifest = {
        "source": BASE,
        "menu": MENU_LABEL,
        "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "precedence_rule": "A page titled 'X (New)' supersedes the page titled 'X'.",
        "pages": sorted(pages.values(), key=lambda p: p["id"]),
    }
    (RULES_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"done: {len(pages)} pages")


if __name__ == "__main__":
    reconvert() if "--offline" in sys.argv else main()
