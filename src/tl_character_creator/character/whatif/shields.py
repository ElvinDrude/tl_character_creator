"""What a character's shields' Breakage Values are with the character's own castings on
(the shield what-if; M5b slice 3b), at full strength and down-cast.

- The castings are `character.whatif.castings`'s; shield castings (Strengthen: "+<n>",
  R202; a created Reinforce: "<n> x 2", R204) are Protective, not Defensive, so they
  don't stack by School or Principle.
- Only one casting counts, the best (Strengthen or Reinforce, not both: R206),
  adding at most the shield's base with its quality.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from ...engine import CostEngine
from ...rules.casting_effects import BreakageBonus
from ..inventory import ShieldItem
from ..shields import ShieldBreakage, shield_breakage
from ..state import CharacterState
from .castings import WHAT_IF_DROPS, cast_at, duration_of, effects_of, known_castings


class ShieldCase(BaseModel):
    """A shield's Breakage Value with castings on for one duration."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    duration: str
    castings: list[str]
    shield: ShieldBreakage


class ShieldWhatIf(BaseModel):
    """A shield with the character's castings at each duration."""

    model_config = ConfigDict(frozen=True, extra="forbid")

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
            best: tuple[int, str] | None = None
            for cast in (c for k in known if (c := cast_at(k, dropped)) is not None):
                for effect in effects_of(cast.known, BreakageBonus):
                    assert isinstance(effect, BreakageBonus)
                    amount = effect.amount(cast.n)
                    if best is None or amount > best[0]:
                        best = (amount, cast.label)

            if best is not None:
                cases.append(
                    ShieldCase(
                        duration=duration_of(dropped, engine),
                        castings=[best[1]],
                        shield=shield_breakage(shield, state, engine, best),
                    )
                )

        if cases:
            found.append(ShieldWhatIf(item=shield.label(), cases=cases))

    return found
