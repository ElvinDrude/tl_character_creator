"""Finding something by its name in a list of rules data."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import TypeVar

T = TypeVar("T")
"""Something looked up by name."""


def named(items: Iterable[T], name: str, what: str, key: Callable[[T], str]) -> T:
    """The item with this name (`key`), or a KeyError: "no <what> <name>" (e.g. "no
    casting list 'Firee'")."""
    found = next((item for item in items if key(item) == name), None)
    if found is None:
        raise KeyError(f"no {what} {name!r}")

    return found
