"""Read the Backgrounds page's skill table: which background has access to which
background skill (a Yes / No column per background)."""

from __future__ import annotations

from tl_character_creator.rules.backgrounds import Background

from .pages import SnapshotPages, cells, text

BACKGROUNDS_PAGE = "Backgrounds"


def extract_backgrounds(pages: SnapshotPages) -> list[Background]:
    """Every background with its skills, in the table's column order."""
    soup = pages.soup(BACKGROUNDS_PAGE)
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        header = [text(c) for c in cells(rows[0])] if rows else []
        if not header or header[0] != "Skill":
            continue

        names = header[1:]
        skills: dict[str, list[str]] = {n: [] for n in names}
        for row in rows[1:]:
            values = [text(c) for c in cells(row)]
            if len(values) != len(header):
                raise ValueError(f"{BACKGROUNDS_PAGE}: odd row {values}")

            for name, value in zip(names, values[1:], strict=True):
                if value not in ("Yes", "No"):
                    raise ValueError(f"{BACKGROUNDS_PAGE}: {values[0]}: {value!r}")

                if value == "Yes":
                    skills[name].append(values[0])

        return [Background(name=n, skills=skills[n]) for n in names]

    raise ValueError(f"{BACKGROUNDS_PAGE}: no background skill table")
