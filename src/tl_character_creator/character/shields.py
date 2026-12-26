"""Shields on the sheet: each shield's Breakage Value (The System page, "Shields";
Skills page, "<Shield> Proficiency").

"If an attack does more than 12 points of Normal damage, it will break any shield that
it strikes. Shield breakage can be increased by further skill levels, shield quality
and spells/miracles":

- the base, 12;
- the shield's quality (Superior +3, Master +6, Legendary +12);
- the shield skill for its size: Specialisation +3 ... Legendary Mastery +15. "A
  character without this skill cannot use the chosen shield type", so a shield without
  Proficiency can't be used.

A shield's size comes from its area (under 4 square feet Small, 4 or more Large:
R205). "Each additional 2 square feet, or part thereof, above 6 square feet requires
the character to have a level of strength": the sheet warns if the character's
Strength is too low (R203).

Castings (the what-if, `character.whatif.shields`) add their breakage, each at most
the shield's base with its quality (Strengthen "cannot exceed double the base Breakage
Value ... a superior shield, base 15, can have up to Strengthen 15"; R206).

The numbers come from The System page (`DataSet.shield_breakage`, `DataSet.quality`)
and the Skills page (`DataSet.shield_skills`).
"""

from __future__ import annotations

from collections.abc import Sequence
from math import ceil

from pydantic import BaseModel, ConfigDict

from ..engine import CostEngine, SkillPurchase
from ..engine.details import chain_and_step
from ..rules.equipment import ShieldSize
from ..rules.skill_names import MasteryStep, chain_step
from .combat import DamageLine
from .inventory import ShieldItem
from .state import CharacterState
from .stats import character_stats


class ShieldBreakage(BaseModel):
    """A shield's Breakage Value, with how it's made up, and whether it can be used."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    item: str
    size: ShieldSize
    step: MasteryStep | None
    """The shield skill step for its size (None: no Proficiency, so it can't be
    used)."""
    breakage: int
    """It breaks on more Normal damage than this."""
    lines: list[DamageLine]
    problems: list[str]
    """It can't be used without the skill, or without the Strength its size needs."""


def shield_size(shield: ShieldItem, engine: CostEngine) -> ShieldSize:
    """A shield's size from its area (R205)."""
    small = shield.area < engine.dataset.shield_skills.small_below
    return ShieldSize.SMALL if small else ShieldSize.LARGE


def shield_breakage(
    shield: ShieldItem,
    state: CharacterState,
    engine: CostEngine,
    castings: Sequence[tuple[int, str]] = (),
) -> ShieldBreakage:
    """A shield's Breakage Value from its base, quality, the character's shield skill
    and any castings' breakage (each at most the base: R206), and any problems using
    it."""
    size = shield_size(shield, engine)
    rules = engine.dataset.shield_skills
    lines = [DamageLine(source="shield base", amount=engine.dataset.shield_breakage)]
    quality = engine.dataset.quality.shield[shield.quality]
    if quality:
        lines.append(DamageLine(source=f"{shield.quality} quality", amount=quality))

    chain = f"{size} Shield"
    step = _shield_step(chain, state)
    problems: list[str] = []
    if step is None:
        proficiency = chain_step(chain, MasteryStep.PROFICIENCY)
        problems.append(f"{shield.label()}: can't be used without {proficiency}")
    elif rules.step_breakage[step]:
        lines.append(
            DamageLine(source=chain_step(chain, step), amount=rules.step_breakage[step])
        )

    base = engine.dataset.shield_breakage + quality
    for wanted, source in castings:  # each at most the base (R206)
        amount = min(wanted, base)
        limited = f" (limited to the base, {base})" if amount < wanted else ""
        lines.append(DamageLine(source=f"{source}{limited}", amount=amount))

    needed = _strength_needed(shield, size, engine)
    have = character_stats(state, engine).strength
    if needed > have:
        problems.append(
            f"{shield.label()}: needs {needed} levels of Strength (has {have})"
        )

    return ShieldBreakage(
        item=shield.label(),
        size=size,
        step=step,
        breakage=sum(line.amount for line in lines),
        lines=lines,
        problems=problems,
    )


def _strength_needed(shield: ShieldItem, size: ShieldSize, engine: CostEngine) -> int:
    """Strength levels a large shield needs: one for each 2 square feet, or part
    thereof, above 6."""
    rules = engine.dataset.shield_skills
    over = shield.area - rules.strength_above
    if size is ShieldSize.SMALL or over <= 0:
        return 0

    return ceil(over / rules.strength_every)


def _shield_step(chain: str, state: CharacterState) -> MasteryStep | None:
    """The best step owned of a shield chain ("Small Shield"), None if none."""
    steps = list(MasteryStep)
    best: MasteryStep | None = None
    for owned in state.owned:
        purchase = owned.purchase
        if owned.lost or not isinstance(purchase, SkillPurchase):
            continue

        where = chain_and_step(purchase.skill)
        if where is not None and where[0] == chain:
            step = MasteryStep(where[1])
            if best is None or steps.index(step) > steps.index(best):
                best = step

    return best
