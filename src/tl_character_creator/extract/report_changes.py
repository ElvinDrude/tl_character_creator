"""Report how the rules snapshot differs from the last committed snapshot.

Compares rules/manifest.json with the version in git HEAD and lists:
  - pages added to / removed from the System menu, and renamed pages
  - "(New)" precedence changes
  - pages whose content changed, with cost-critical pages listed first

Run from the repository root:
  uv run python -m tl_character_creator.extract.report_changes
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from .pages import RULES_DIR, Manifest, ManifestPage, base_title, read_manifest

COST_CRITICAL_TITLES = {
    "Characters",
    "Skills",
    "Guilds",
    "Castings",
    "Human",
    "Elf",
    "Half-Elf",
    "Half-Orc",
    "Half-Ogre",
    "Amazons",
    "Barbarians",
    "OutKingdom",
    "Magic",
    "Religion",
    "The System",
    "Scouting Lore",
    "Player-created Castings",
    "Backgrounds",
    "Example Hero Abilities",
}
"""Pages that feed CP costs or the bundled data directly, by base title (a "(New)"
page counts as its namesake): changes here almost certainly need data or test
updates."""

COST_CRITICAL_MENUS = (
    "Guilds",
    "Magic",
    "Religion",
    "Proscribed Guilds",
    "Proscribed Castings",
)
"""Menus whose pages are all cost-critical: the guilds and the casting lists, the
proscribed ones included (they're in the data too)."""


def git(*args: str) -> str:
    """The output of a git command (empty if it fails)."""
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, check=False
    ).stdout


def load_old() -> Manifest | None:
    """The manifest in git HEAD, or None if there's no commit or no manifest yet."""
    if not git("rev-parse", "--verify", "HEAD").strip():
        return None

    text = git("show", f"HEAD:{RULES_DIR.as_posix()}/manifest.json")
    return read_manifest(text) if text.strip() else None


def is_cost_critical(p: ManifestPage) -> bool:
    """Whether a change to the page probably changes CP costs or the bundled data
    (`COST_CRITICAL_TITLES`, `COST_CRITICAL_MENUS`)."""
    return base_title(p["title"]) in COST_CRITICAL_TITLES or any(
        menu in path[:-1] for path in p["menu_paths"] for menu in COST_CRITICAL_MENUS
    )


def cost_critical_ids(pages: list[ManifestPage]) -> set[int]:
    """The cost-critical pages' ids: by title or menu, and every "(New)" page that
    supersedes one (Demonology (New) is only under Future Rules Changes)."""
    critical = {p["id"] for p in pages if is_cost_critical(p)}
    return critical | {
        p["id"] for p in pages if critical.intersection(p.get("supersedes", []))
    }


def main() -> None:
    """Print the change report as Markdown."""
    new = read_manifest((RULES_DIR / "manifest.json").read_text(encoding="utf-8"))
    old = load_old()
    print(f"# Rules change report\n\nNew snapshot fetched: {new['fetched_at']}")
    if old is None:
        print("\nNo committed snapshot to compare against: this is the baseline.")
        print(f"{len(new['pages'])} pages captured.")
        return

    print(f"Previous snapshot:    {old['fetched_at']}\n")

    o = {p["id"]: p for p in old["pages"]}
    n = {p["id"]: p for p in new["pages"]}

    added = [n[i] for i in n.keys() - o.keys()]
    removed = [o[i] for i in o.keys() - n.keys()]
    renamed = [
        (o[i], n[i]) for i in n.keys() & o.keys() if o[i]["title"] != n[i]["title"]
    ]
    prec = [
        (n[i], o[i].get("superseded_by"), n[i].get("superseded_by"))
        for i in n.keys() & o.keys()
        if o[i].get("superseded_by") != n[i].get("superseded_by")
    ]

    def section(title: str, rows: list[str]) -> None:
        """Print one report section, or "none"."""
        print(f"## {title}\n")
        print("\n".join(rows) if rows else "- none")
        print()

    section("Pages added", [f"- {p['id']} {p['title']}" for p in added])
    section("Pages removed", [f"- {p['id']} {p['title']}" for p in removed])
    section(
        "Pages renamed",
        [f"- {a['id']}: {a['title']} -> {b['title']}" for a, b in renamed],
    )
    section(
        "Precedence changes",
        [f"- {p['id']} {p['title']}: superseded_by {a} -> {b}" for p, a, b in prec]
        + [
            f"- NEW page {p['id']} {p['title']} supersedes {p.get('supersedes')}"
            for p in added
            if p.get("supersedes")
        ],
    )

    # Content changes in tracked files (new pages are listed under "Pages added").
    stat: dict[str, tuple[str, str]] = {}
    md_dir = f"{RULES_DIR.as_posix()}/md"
    for line in git("diff", "--numstat", "HEAD", "--", md_dir).splitlines():
        a, d, path = line.split("\t")
        stat[Path(path).name] = (a, d)

    by_file = {Path(p["md_file"]).name: p for p in new["pages"] if "md_file" in p}
    changed = [(by_file[f], f, s) for f, s in stat.items() if f in by_file]
    critical = cost_critical_ids(new["pages"])
    changed.sort(key=lambda x: (x[0]["id"] not in critical, x[0]["id"]))
    section(
        "Content changed (cost-critical first)",
        [
            f"- {'**COST** ' if p['id'] in critical else ''}{p['id']} {p['title']}"
            f"  (+{a} / -{d} lines)  `md/{f}`"
            for p, f, (a, d) in changed
        ],
    )
    print(f"Inspect a page with:  git diff HEAD -- {md_dir}/<file>")


if __name__ == "__main__":
    main()
