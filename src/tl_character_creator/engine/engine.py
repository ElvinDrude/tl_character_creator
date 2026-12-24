"""The cost engine: pricing and access checks in one object."""

from __future__ import annotations

from .access import AccessChecker
from .pricing import Pricer


class CostEngine(Pricer, AccessChecker):
    """Prices purchases (`price`, `price_all`) and checks whether they're allowed
    (`check`), from a data set and its curated guild effects."""
