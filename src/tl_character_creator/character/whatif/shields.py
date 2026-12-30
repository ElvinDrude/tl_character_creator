"""What a character's shields' Breakage Values are with the character's own castings on
(the shield what-if; M5b slice 3b), at full strength and down-cast.

- The castings are `character.whatif.castings`'s; shield castings (Strengthen: "+<n>",
  R202; a created Reinforce: "<n> x 2", R204) are Protective, not Defensive, so they
  don't stack by School or Principle.
- Only one casting counts, the best (Strengthen or Reinforce, not both: R206),
  adding at most the shield's base with its quality.
- A cast shield skill step (the Spellsword's "Shield <skill>", for the size chosen
  when cast) is on the character: the higher of it and the character's own step
  counts, with any breakage casting.
"""

from __future__ import annotations

from ...engine import CostEngine
from ...rules.casting_effects import (
    BreakageBonus,
    ShieldSkill,
)
from ...rules.frozen import FrozenModel
from ..inventory import ShieldItem
from ..lines import NO_LINE, ValueLine
from ..shields import (
    ShieldBreakage,
    shield_breakage,
    shield_size,
)
from ..state import CharacterState
from ..stats import best_step
from .castings import (
    WHAT_IF_DROPS,
    Cast,
    WhatIfCase,
    best_cast,
    cast_step,
    casts_at,
    permanent_castings,
    permanent_labels,
    row_duration,
    what_if_castings,
)


class ShieldCase(WhatIfCase):
    """A shield's Breakage Value with castings on for one duration."""

    shield: ShieldBreakage


class ShieldWhatIf(FrozenModel):
    """A shield with the character's castings at each duration."""

    item: str
    index: int
    """The shield's place in the inventory."""
    cases: list[ShieldCase]


def shield_what_if(state: CharacterState, engine: CostEngine) -> list[ShieldWhatIf]:
    """Each shield in the inventory with the character's shield castings at full
    strength and down-cast (none if no casting applies). Items' Permanent castings
    are in every row; a row they alone make is the plain sheet's. Items' castings to
    activate are offered at full strength only (R236)."""
    known = what_if_castings(state, engine)
    found: list[ShieldWhatIf] = []
    shields = [
        (index, item)
        for index, item in enumerate(state.inventory)
        if isinstance(item, ShieldItem)
    ]
    for index, shield in shields:
        cases: list[ShieldCase] = []
        for dropped in WHAT_IF_DROPS:
            casts = casts_at(known, dropped)
            best, skill = _shield_casts(casts, shield, state, engine)
            castings = [line.source for line in (best, skill) if line.source]
            permanent = permanent_labels(casts)
            duration = row_duration(castings, permanent, dropped, engine)
            if duration is not None:  # not the plain sheet (Permanent castings only)
                cases.append(
                    ShieldCase(
                        duration=duration,
                        castings=castings,
                        shield=shield_breakage(shield, state, engine, best, skill),
                    )
                )

        if cases:
            found.append(ShieldWhatIf(item=shield.label(), index=index, cases=cases))

    return found


def plain_shield(
    shield: ShieldItem, state: CharacterState, engine: CostEngine
) -> ShieldBreakage:
    """A shield's Breakage Value with the inventory's Permanent castings, which are
    "always active" (R237)."""
    casts = casts_at(permanent_castings(state, engine), 0)
    best, skill = _shield_casts(casts, shield, state, engine)
    return shield_breakage(shield, state, engine, best, skill)


def _shield_casts(
    casts: list[Cast], shield: ShieldItem, state: CharacterState, engine: CostEngine
) -> tuple[ValueLine, ValueLine]:
    """The best breakage casting on this shield (the character's own, one to
    activate, or the shield's own), and the best shield skill step on the character
    (e.g. "Shield Specialisation" cast for a small shield) if it's higher than their
    own."""
    on_shield = [c for c in casts if c.known.applies_to(shield)]
    on_person = [c for c in casts if c.known.on_person]
    best = best_cast(on_shield, BreakageBonus) or NO_LINE
    size = shield_size(shield, engine)
    skill = cast_step(
        on_person,
        ShieldSkill,
        lambda e: isinstance(e, ShieldSkill) and e.size is size,
        best_step(state, size.chain),
    )
    return best, skill
