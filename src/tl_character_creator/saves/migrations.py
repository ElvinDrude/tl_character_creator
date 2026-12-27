"""The save format's versions, and the steps that bring an older file up to date.

A file's `format_version` says which format it was written in. When the format changes
incompatibly, `SAVE_FORMAT_VERSION` goes up by one and a step is added to
`MIGRATIONS` that turns a file of the old version into the new one, working on the
plain data read from YAML (before it's checked against the models). Loading applies
each step in turn, so a file of any older version can be read.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

SAVE_FORMAT_VERSION = 1
"""The save format this app writes."""

Migration = Callable[[dict[str, Any]], dict[str, Any]]
"""A step from one format version to the next, on a file's plain data."""

MIGRATIONS: dict[int, Migration] = {}
"""Format version n -> the step from version n to n + 1 (none yet)."""


class FormatError(ValueError):
    """A file whose format version can't be read by this app."""


def migrate(
    data: dict[str, Any],
    current: int = SAVE_FORMAT_VERSION,
    migrations: Mapping[int, Migration] = MIGRATIONS,
) -> dict[str, Any]:
    """A saved file's data brought up to the current format version, step by step.

    A file without a version, or of a newer version than this app reads, is a
    `FormatError`.
    """
    version = data.get("format_version")
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise FormatError(
            "no format_version (a whole number): is this a saved character?"
        )

    if version > current:
        raise FormatError(
            f"saved by a newer version of the app (file format {version}; this app "
            f"reads up to {current}): update the app to load it"
        )

    while version < current:
        step = migrations.get(version)
        if step is None:
            raise FormatError(f"no way to update a file of format {version}")

        version += 1
        data = step(data) | {"format_version": version}

    return data
