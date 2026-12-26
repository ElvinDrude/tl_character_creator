"""The lines a sheet value is made up of (weapon damage, armour protection, shield
breakage), for display; also what a casting or ability adds, before it's capped."""

from __future__ import annotations

from ..rules.frozen import FrozenModel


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
