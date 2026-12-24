"""Report how the rules snapshot differs from the last committed snapshot.

Compares rules/manifest.json with the version in git HEAD and lists:
  - pages added to / removed from the System menu, and renamed pages
  - "(New)" precedence changes
  - pages whose content changed, with cost-critical pages listed first

Run from the repo root:  python3 rules/report_changes.py
Standard library only.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

RULES = Path(__file__).parent
ROOT = RULES.parent

# Pages that feed CP costs directly.
# Changes here almost certainly need data/test updates.
COST_CRITICAL_TITLES = {
    "Characters",
    "Skills (New)",
    "Skills",
    "Guilds",
    "Castings (New)",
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
}
GUILD_MENU = "Guilds"


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=False
    ).stdout


def load_old() -> dict | None:
    if not git("rev-parse", "--verify", "HEAD").strip():
        return None

    text = git("show", "HEAD:rules/manifest.json")
    return json.loads(text) if text.strip() else None


def is_cost_critical(p: dict) -> bool:
    return p["title"] in COST_CRITICAL_TITLES or any(
        GUILD_MENU in path[:-1] for path in p.get("menu_paths", [])
    )


def main() -> None:
    new = json.loads((RULES / "manifest.json").read_text(encoding="utf-8"))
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
            f"- NEW page {p['id']} {p['title']} supersedes {p['supersedes']}"
            for p in added
            if p.get("supersedes")
        ],
    )

    # Content changes in tracked files (new pages are listed under "Pages added").
    stat: dict[str, tuple[str, str]] = {}
    for line in git("diff", "--numstat", "HEAD", "--", "rules/md").splitlines():
        a, d, path = line.split("\t")
        stat[Path(path).name] = (a, d)

    by_file = {Path(p["md_file"]).name: p for p in new["pages"] if "md_file" in p}
    changed = [(by_file[f], s) for f, s in stat.items() if f in by_file]
    changed.sort(key=lambda x: (not is_cost_critical(x[0]), x[0]["id"]))
    section(
        "Content changed (cost-critical first)",
        [
            f"- {'**COST** ' if is_cost_critical(p) else ''}{p['id']} {p['title']}"
            f"  (+{a} / -{d} lines)  `{p['md_file']}`"
            for p, (a, d) in changed
        ],
    )
    print("Inspect a page with:  git diff HEAD -- rules/md/<file>")


if __name__ == "__main__":
    main()
