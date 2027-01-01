"""Read the Example Hero Abilities page: each Hero Ability's name, cost and what it
does.

The page lists them as `<dt>` names with a `<dd>` starting "Cost: ..." then
"Effect: ...". The effects on prices are curated (`data/curated/hero_abilities.yaml`);
the names and costs are extracted for the curation check to notice new or changed
examples, and the text to explain each on the Spend Kingdom Favour card.
"""

from __future__ import annotations

from copy import copy

from bs4 import Tag

from tl_character_creator.rules.hero_abilities import HeroAbilityExample

from .pages import (
    SnapshotPages,
    cite_label,
    cite_value,
    definitions,
    text,
)

HERO_ABILITIES_PAGE = "Example Hero Abilities"


def extract_hero_abilities(pages: SnapshotPages) -> list[HeroAbilityExample]:
    """The example Hero Abilities, in page order."""
    soup = pages.soup(HERO_ABILITIES_PAGE)
    found: list[HeroAbilityExample] = []
    for dt, dd in definitions(soup):
        cost = next(
            (
                cite_value(cite)
                for cite in dd.find_all("cite")
                if cite_label(cite) == "cost"
            ),
            None,
        )
        if cost is None:
            raise ValueError(f"{HERO_ABILITIES_PAGE}: {text(dt)!r} has no cost")

        name = text(dt).replace("\u200b", "")  # a zero-width space on the site
        effect = _effect(dd)
        found.append(HeroAbilityExample(name=name, cost=cost, effect=effect))

    if not found:
        raise ValueError(f"{HERO_ABILITIES_PAGE}: no Hero Abilities found")

    return found


def _effect(dd: Tag) -> str:
    """A Hero Ability's text: its paragraphs (lines kept, e.g. a Fetch's stats),
    without its own "Cost: ..." line and the "Effect:" label (the first
    paragraph's)."""
    paragraphs: list[str] = []
    for number, paragraph in enumerate(dd.find_all("p")):
        kept = copy(paragraph)  # (the page's soup is shared: leave it as it is)
        for br in kept.find_all("br"):
            br.replace_with("\n")

        lines = [" ".join(line.split()) for line in kept.get_text().split("\n")]
        lines = [line for line in lines if line]
        if number == 0 and lines and lines[0].startswith("Cost:"):
            lines = lines[1:]  # its own cost (not e.g. a casting's "Cost: 2 Mana")

        if number == 0 and lines and lines[0].startswith("Effect:"):
            lines[0] = lines[0].removeprefix("Effect:").strip()

        said = "\n".join(line for line in lines if line)
        if said:
            paragraphs.append(said.replace("\u200b", ""))

    return "\n\n".join(paragraphs)
