"""The lines a sheet value is made up of (weapon damage, armour protection, shield
breakage), for display."""

from __future__ import annotations

from ..rules.frozen import FrozenModel


class ValueLine(FrozenModel):
    """One part of a value: where it comes from, and how much it adds."""

    source: str
    amount: int


def capped_line(
    source: str, wanted: int, cap: int, limit: str = "the base"
) -> ValueLine | None:
    """A line adding `wanted`, at most `cap` ("limited to the base, 7" when capped);
    None if it adds nothing."""
    amount = min(wanted, cap)
    if not amount:
        return None

    limited = f" (limited to {limit}, {cap})" if amount < wanted else ""
    return ValueLine(source=f"{source}{limited}", amount=amount)
