"""Load and save rules data sets as YAML.

A data set is a directory holding `dataset.yaml` (version info and file lists) and
one file per race, casting list, guild and guild group, in `races/`, `castings/`,
`guilds/` and `guild_groups/`. The
app ships with a bundled data set; newer ones can be loaded from any directory with the
same layout.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from .castings import CastingList
from .dataset import DataSet
from .guilds import Guild, GuildGroup
from .models import Race

BUNDLED_DATA_DIR = Path(__file__).parent.parent / "data"

_SECTIONS = {
    "races": "race_files",
    "castings": "casting_files",
    "guilds": "guild_files",
    "guild_groups": "guild_group_files",
}
"""Data set field → the `dataset.yaml` key listing its files (in order)."""


_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
"""libyaml's safe loader when PyYAML has it (several times faster), else PyYAML's
own."""


def read_yaml(path: Path) -> Any:
    """Parse one YAML file (safely: plain data only)."""
    with path.open(encoding="utf-8") as f:
        return yaml.load(f, Loader=_LOADER)  # a safe loader: plain data only


def _write_yaml(path: Path, data: Any) -> None:
    """Write data as YAML, keeping key order and non-ASCII text readable."""
    text: str = yaml.safe_dump(  # pyright: ignore[reportUnknownMemberType]
        data, sort_keys=False, allow_unicode=True, width=100
    )
    path.write_text(text, encoding="utf-8")


def _slug(name: str) -> str:
    """File name stem for a race or list name.

    E.g. "Half-Elf" → "half-elf", "Healers (Life)" → "healers-life".
    """
    return "-".join("".join(c if c.isalnum() else " " for c in name.lower()).split())


def load_dataset(directory: Path = BUNDLED_DATA_DIR) -> DataSet:
    """Load and validate a data set directory."""
    data: dict[str, Any] = read_yaml(directory / "dataset.yaml")
    for section, files_key in _SECTIONS.items():
        stems: list[str] = data.pop(files_key)
        data[section] = [read_yaml(directory / section / f"{s}.yaml") for s in stems]

    return DataSet.model_validate(data)


def save_dataset(dataset: DataSet, directory: Path) -> None:
    """Write a data set directory (used by the extraction scripts).

    Files for races or lists no longer in the data set are removed.
    """
    header = dataset.model_dump(mode="json", exclude=set(_SECTIONS))
    for section, files_key in _SECTIONS.items():
        items: list[Race] | list[CastingList] | list[Guild] | list[GuildGroup] = (
            getattr(dataset, section)
        )
        folder = directory / section
        folder.mkdir(parents=True, exist_ok=True)
        stems = [_slug(item.name) for item in items]
        header[files_key] = stems
        for stem, item in zip(stems, items, strict=True):
            _write_yaml(folder / f"{stem}.yaml", _dump(item))

        for stale in set(folder.glob("*.yaml")) - {folder / f"{s}.yaml" for s in stems}:
            stale.unlink()

    _write_yaml(directory / "dataset.yaml", header)


def _dump(item: BaseModel) -> dict[str, Any]:
    """A model as plain data, leaving out fields that are at their default value.

    Fields that are always useful to see (e.g. `can_multiclass`) are kept.
    """
    trimmed = item.model_dump(mode="json", exclude_defaults=True)
    full = item.model_dump(mode="json")
    return {k: v for k, v in full.items() if k in trimmed or k in _ALWAYS_WRITTEN} | {
        k: trimmed[k] for k in trimmed
    }


_ALWAYS_WRITTEN = {"can_multiclass", "availability"}
"""Fields written even at their default value, because readers of the file want them."""
