# /// script
# requires-python = ">=3.11"
# dependencies = ["beautifulsoup4", "markdownify"]
# ///
"""Download the TonyLARP rules from the BathLARP website "System" menu.

Writes, next to this script:
  html/<id>-<slug>.html   raw content-space HTML of each page
  md/<id>-<slug>.md       Markdown conversion (tables preserved)
  manifest.json           page list, menu path, and "(New)" precedence

Run with:  uv run rules/fetch_rules.py            (download everything)
           uv run rules/fetch_rules.py --offline  (re-convert saved html only)
"""

from __future__ import annotations

import json
import re
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from bs4 import BeautifulSoup, Tag
from markdownify import markdownify

BASE = "https://www.bathlarp.co.uk"
MENU_LABEL = "System"
UA = "Mozilla/5.0 (tl-character-creator rules fetcher)"
DELAY_S = 1.0
OUT = Path(__file__).parent
NEW_SUFFIX = re.compile(r"\s*\(new\)\s*$", re.IGNORECASE)


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def page_id(href: str) -> int | None:
    m = re.search(r"/pages/(\d+)", href)
    return int(m.group(1)) if m else None


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def norm(title: str) -> str:
    """Key used to match 'X (New)' with 'X' (ignores case, hyphens, spaces)."""
    return re.sub(r"[^a-z0-9]", "", NEW_SUFFIX.sub("", title).lower())


def annotate(content: Tag) -> None:
    """Turn meaningful CSS classes into visible text markers before conversion.

    Site stylesheet semantics:
      .restrict  brown   -> restricted skill: Guild must teach it
      .request   red     -> restricted skill: must be requested from Character Ref
      .oldtext   strike  -> wording being removed   -> {--text--}
      .newtext   green   -> wording being added     -> {++text++}
    """
    for el in content.find_all(class_=True):
        classes = set(el.get("class", []))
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
    annotate(content)
    header = f"<!-- source: {url} | title: {title} -->\n\n"
    md = markdownify(str(content), heading_style="ATX", bullets="-")
    md = re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"
    return header + md


def reconvert() -> None:
    """Regenerate md/ from the saved html/ without hitting the website."""
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    for p in manifest["pages"]:
        if "html_file" not in p:
            continue

        content = BeautifulSoup(
            (OUT / p["html_file"]).read_text(encoding="utf-8"), "html.parser"
        ).find(id="content-space")
        (OUT / p["md_file"]).write_text(
            to_markdown(content, p["url"], p["title"]), encoding="utf-8"
        )

    print(f"reconverted {len(manifest['pages'])} pages")


def walk_menu(ul: Tag, path: list[str], out: list[dict]) -> None:
    for li in ul.find_all("li", recursive=False):
        a = li.find("a")
        if a is None:
            continue

        title = a.get_text(strip=True)
        pid = page_id(a.get("href", ""))
        if pid is not None:
            out.append({"id": pid, "title": title, "menu_path": path + [title]})

        sub = li.find("ul", recursive=False)
        if sub is not None:
            walk_menu(sub, path + [title], out)


def main() -> None:
    soup = BeautifulSoup(get(BASE + "/"), "html.parser")
    label = soup.find("label", string=MENU_LABEL)
    assert label is not None, f"menu '{MENU_LABEL}' not found"
    section = label.find_next_sibling("ul")
    entries: list[dict] = []
    walk_menu(section, [], entries)

    # Pages can appear more than once in the menu; keep every menu path.
    pages: dict[int, dict] = {}
    for e in entries:
        p = pages.setdefault(
            e["id"], {"id": e["id"], "title": e["title"], "menu_paths": []}
        )
        if e["menu_path"] not in p["menu_paths"]:
            p["menu_paths"].append(e["menu_path"])

    # "(New)" precedence: X (New) supersedes X.
    by_key: dict[str, list[dict]] = {}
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

    (OUT / "html").mkdir(exist_ok=True)
    (OUT / "md").mkdir(exist_ok=True)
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
        (OUT / p["html_file"]).write_text(str(content) + "\n", encoding="utf-8")
        (OUT / p["md_file"]).write_text(
            to_markdown(content, url, p["title"]), encoding="utf-8"
        )
        time.sleep(DELAY_S)

    # Remove files for pages that are no longer in the menu.
    keep = {p.get(k) for p in pages.values() for k in ("html_file", "md_file")}
    for d in ("html", "md"):
        for f in (OUT / d).iterdir():
            if f"{d}/{f.name}" not in keep:
                print(f"removing stale {d}/{f.name}")
                f.unlink()

    manifest = {
        "source": BASE,
        "menu": MENU_LABEL,
        "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "precedence_rule": "A page titled 'X (New)' supersedes the page titled 'X'.",
        "pages": sorted(pages.values(), key=lambda p: p["id"]),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"done: {len(pages)} pages")


if __name__ == "__main__":
    import sys

    reconvert() if "--offline" in sys.argv else main()
