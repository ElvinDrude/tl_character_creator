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
from ...rules.skill_names import step_number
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
    best_cast,
    casts_at,
    duration_of,
    effects_of,
    known_castings,
)


class ShieldCase(FrozenModel):
    """A shield's Breakage Value with castings on for one duration."""

    duration: str
    castings: list[str]
    shield: ShieldBreakage


class ShieldWhatIf(FrozenModel):
    """A shield with the character's castings at each duration."""

    item: str
    cases: list[ShieldCase]


def shield_what_if(state: CharacterState, engine: CostEngine) -> list[ShieldWhatIf]:
    """Each shield in the inventory with the character's shield castings at full
    strength and down-cast (none if no casting applies)."""
    known = known_castings(state, engine)
    found: list[ShieldWhatIf] = []
    for shield in (i for i in state.inventory if isinstance(i, ShieldItem)):
        cases: list[ShieldCase] = []
        for dropped in WHAT_IF_DROPS:
            casts = casts_at(known, dropped)
            best = best_cast(casts, BreakageBonus) or NO_LINE
            skill = _skill_cast(casts, shield, state, engine)
            castings = [line.source for line in (best, skill) if line.source]
            if castings:
                cases.append(
                    ShieldCase(
                        duration=duration_of(dropped, engine),
                        castings=castings,
                        shield=shield_breakage(shield, state, engine, best, skill),
                    )
                )

        if cases:
            found.append(ShieldWhatIf(item=shield.label(), cases=cases))

    return found


def _skill_cast(
    casts: list[Cast], shield: ShieldItem, state: CharacterState, engine: CostEngine
) -> ValueLine:
    """The best cast shield skill step for the shield's size (e.g. "Shield
    Specialisation" cast for a small shield), by number, if it's higher than the
    character's own step (NO_LINE otherwise)."""
    size = shield_size(shield, engine)
    best = max(
        (
            ValueLine(source=cast.label, amount=cast.n)
            for cast in casts
            for effect in effects_of(cast.known, ShieldSkill)
            if isinstance(effect, ShieldSkill) and effect.size is size
        ),
        key=lambda line: line.amount,
        default=NO_LINE,
    )
    own = step_number(best_step(state, size.chain))
    return best if best.amount > own else NO_LINE
