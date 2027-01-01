"""Hero Abilities (Example Hero Abilities page; `docs/KINGDOM_FAVOUR_DRAFT.md`, R130).

The Character Refs can invent Hero Abilities at any time, often following the example
page for other skills, so the app keeps a curated list of the known ones
(`data/curated/hero_abilities.yaml`): the examples (their names and costs are
extracted, so the curation check sees new or changed ones) and any the Refs create
later. Each known Hero Ability has its Kingdom Favour tiers (cumulative: "For 2 KF:
All of the above, and ...") and, where it changes prices, effects:

- `price_difference`: skills of one weapon type bought at the difference between its
  price and another type's, when that type's skill of the same step is owned
  (Flexible Fighter: 2H sword "at the price difference between 2H and 1H sword skill
  as long as he has bought 1H sword skill of that level"); `favoured` adds Favoured /
  Chosen Weapon; `refund` gives back, on gaining it, what was paid above that.
- `extra_adept`: an Adept ability the Adept skill doesn't normally have, for one chain
  (Air Blast Adept: "purchase the Piercing adept for Air Blast as a level 1 spell
  adept"), needing uses of others first.
- `narrative`: text only.

Parameters (`from` / `to` weapon types, `casting_list` / `chain`) default to the
example's and can be set on the character's Hero Ability, for variants.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field

from .frozen import FrozenModel
from .weapons import WeaponType


class HeroAbilityExample(FrozenModel):
    """A Hero Ability on the example page, as extracted."""

    name: str
    cost: str
    """The page's cost text, e.g. "1-2KF", "1 KF+"."""
    effect: str
    """What it does, as the page says it (paragraphs apart by a blank line), with
    any other lines the page gives it (e.g. who may have it): shown on the Spend
    Kingdom Favour card."""


class HeroEffectType(StrEnum):
    """The kinds of Hero Ability effect."""

    PRICE_DIFFERENCE = "price_difference"
    EXTRA_ADEPT = "extra_adept"
    NARRATIVE = "narrative"


class PriceDifference(FrozenModel):
    """Skills of the `to` weapon type at the difference between their price and the
    `from` type's, when the `from` skill of the same step is owned."""

    type: Literal[HeroEffectType.PRICE_DIFFERENCE] = HeroEffectType.PRICE_DIFFERENCE
    favoured: bool = False
    """Also Favoured / Chosen Weapon (not just the chain's steps and Subdue)."""
    refund: bool = True
    """On gaining it, give back what was paid above the difference for those owned."""


class ExtraAdept(FrozenModel):
    """An Adept ability for the parameters' chain, at a level, after uses of others."""

    type: Literal[HeroEffectType.EXTRA_ADEPT] = HeroEffectType.EXTRA_ADEPT
    adept: str
    ability: str
    level: int
    uses_of: list[str] = Field(default_factory=list[str])


class HeroNarrative(FrozenModel):
    """No effect on prices; the text is shown."""

    type: Literal[HeroEffectType.NARRATIVE] = HeroEffectType.NARRATIVE
    text: str


HeroEffect = Annotated[
    PriceDifference | ExtraAdept | HeroNarrative, Field(discriminator="type")
]
"""Any Hero Ability effect, told apart by `type`."""


class HeroAbilityCuration(FrozenModel):
    """A known Hero Ability."""

    name: str
    cost: str | None = None
    """For an example: the page's cost text, as extracted (checked for changes)."""
    parameters: dict[str, str] = Field(default_factory=dict[str, str])
    """The example's parameters, which a character's Hero Ability can change."""
    tiers: dict[int, list[HeroEffect]] = Field(
        default_factory=dict[int, list[HeroEffect]]
    )
    """Kingdom Favour spent -> the effects added at that tier (tiers add up)."""
    note: str | None = None


def effects_at(curation: HeroAbilityCuration, favour: int) -> list[HeroEffect]:
    """The effects of a Hero Ability with this much Kingdom Favour put into it: those
    of every tier up to it ("For 2 KF: All of the above, and ...")."""
    return [
        effect
        for tier, effects in sorted(curation.tiers.items())
        if tier <= favour
        for effect in effects
    ]


def check_hero_abilities(
    examples: list[HeroAbilityExample],
    curated: list[HeroAbilityCuration],
    adepts: set[str],
) -> tuple[list[str], list[str], list[str]]:
    """Stale, uncurated and invalid entries: every example must be curated with its
    cost as on the page; a curated example no longer on the page is stale; effects
    must name real weapon types and Adept skills."""
    by_name = {c.name: c for c in curated}
    on_page = {e.name for e in examples}
    stale = [
        f"Hero Ability {c.name!r}: no longer an example"
        for c in curated
        if c.cost is not None and c.name not in on_page
    ]
    uncurated: list[str] = []
    for example in examples:
        known = by_name.get(example.name)
        if known is None:
            uncurated.append(f"Hero Ability {example.name!r} ({example.cost})")
        elif known.cost != example.cost:
            stale.append(f"Hero Ability {example.name!r}: cost now {example.cost!r}")

    invalid: list[str] = []
    types = {t.value for t in WeaponType}
    for curation in curated:
        effects = [e for tier in curation.tiers.values() for e in tier]
        if any(isinstance(e, PriceDifference) for e in effects):
            for key in ("from", "to"):
                if curation.parameters.get(key) not in types:
                    invalid.append(
                        f"Hero Ability {curation.name!r}: {key} isn't a weapon type"
                    )

        invalid += [
            f"Hero Ability {curation.name!r}: no Adept skill {e.adept!r}"
            for e in effects
            if isinstance(e, ExtraAdept) and e.adept not in adepts
        ]

    return stale, uncurated, invalid
