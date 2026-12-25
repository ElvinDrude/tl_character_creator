"""Read the Example Hero Abilities page: each Hero Ability's name and cost.

The page lists them as `<dt>` names with a `<dd>` starting "Cost: ..."; the effects
are curated (`data/curated/hero_abilities.yaml`), so only the names and costs are
extracted, for the curation check to notice new or changed examples.
"""

from __future__ import annotations

from bs4 import Tag

from tl_character_creator.rules.hero_abilities import HeroAbilityExample

from .pages import SnapshotPages, text

HERO_ABILITIES_PAGE = "Example Hero Abilities"


def extract_hero_abilities(pages: SnapshotPages) -> list[HeroAbilityExample]:
    """The example Hero Abilities, in page order."""
    soup = pages.soup(HERO_ABILITIES_PAGE)
    found: list[HeroAbilityExample] = []
    for dt in soup.find_all("dt"):
        dd = dt.find_next_sibling("dd")
        if not isinstance(dd, Tag):
            continue

        cost = next(
            (
                _after(cite)
                for cite in dd.find_all("cite")
                if text(cite).rstrip(":").lower() == "cost"
            ),
            None,
        )
        if cost is None:
            raise ValueError(f"{HERO_ABILITIES_PAGE}: {text(dt)!r} has no cost")

        name = text(dt).replace("\u200b", "")  # a zero-width space on the site
        found.append(HeroAbilityExample(name=name, cost=cost))

    if not found:
        raise ValueError(f"{HERO_ABILITIES_PAGE}: no Hero Abilities found")

    return found


def _after(cite: Tag) -> str:
    """The text after a `<cite>` label, up to the next line break."""
    parts: list[str] = []
    for sibling in cite.next_siblings:
        if isinstance(sibling, Tag) and sibling.name in ("br", "cite"):
            break

        parts.append(sibling.get_text() if isinstance(sibling, Tag) else str(sibling))

    return " ".join("".join(parts).split())
