"""The lines a sheet value is made up of (weapon damage, armour protection, shield
breakage), for display; also what a casting or ability adds, before it's capped."""

from __future__ import annotations

from ..rules.frozen import FrozenModel
from ..rules.skill_names import MasteryStep, step_number


class ValueLine(FrozenModel):
    """One part of a value: where it comes from, and how much it adds."""

    source: str
    amount: int


NO_LINE = ValueLine(source="", amount=0)
"""A line adding nothing: what isn't there (no casting, no ability)."""


def capped_line(line: ValueLine, cap: int, limit: str = "the base") -> ValueLine:
    """The line, adding at most `cap` ("limited to the base, 7" when capped);
    `NO_LINE` if it adds nothing."""
    amount = min(line.amount, cap)
    if not amount:
        return NO_LINE

    limited = f" (limited to {limit}, {cap})" if amount < line.amount else ""
    return ValueLine(source=f"{line.source}{limited}", amount=amount)


def higher_step(
    own: MasteryStep | None, cast: ValueLine
) -> tuple[MasteryStep | None, bool]:
    """The skill step that counts: a cast one (`cast`: its step by number, e.g. a
    Spellsword's Specialisation) if it's higher than the character's own, else
    their own ("the higher of the cast and the character's own step counts"); and
    whether it's the cast one."""
    if cast.amount > step_number(own):
        return MasteryStep.numbered(cast.amount), True

    return own, False
