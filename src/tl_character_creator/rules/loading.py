"""Load and save rules data sets as YAML.

A data set is a directory holding `dataset.yaml` (version info and file lists) and
one file per race, casting list, guild and guild group, in `races/`, `castings/`,
`guilds/` and `guild_groups/`. The
app ships with a bundled data set; newer ones can be loaded from any directory with the
same layout. In the standalone app (M8) the bundled data set is a `data` folder beside
the program, as plain files: newer rules data is used by replacing them (user,
2026-12-29).
"""

from __future__ import annotations

import sys
from collections.abc import Collection
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from .castings import CastingList
from .dataset import DataSet
from .guilds import Guild, GuildGroup
from .models import Race

PACKAGE_DATA_DIR = Path(__file__).parent.parent / "data"
"""The data set in the package (run from source, or installed with pip)."""

APP_DATA_FOLDER = "data"
"""The standalone app's data set: a folder of this name beside the program."""


def data_dir(frozen: bool, executable: Path) -> Path:
    """Where the bundled data set is: in the standalone app (`frozen`, the program
    at `executable`), the `data` folder beside the program, or beside the macOS app
    bundle holding it (`<name>.app/Contents/MacOS/<program>`); else the package's."""
    if not frozen:
        return PACKAGE_DATA_DIR

    program = executable.resolve().parent
    beside = [program / APP_DATA_FOLDER]
    if program.name == "MacOS" and program.parent.parent.suffix == ".app":
        beside.append(program.parents[2] / APP_DATA_FOLDER)

    found = [folder for folder in beside if (folder / "dataset.yaml").is_file()]
    return found[0] if found else beside[-1]


BUNDLED_DATA_DIR = data_dir(getattr(sys, "frozen", False), Path(sys.executable))
"""The data set the app reads (see `data_dir`)."""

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


def parse_yaml(text: str) -> Any:
    """Parse YAML text (safely: plain data only)."""
    return yaml.load(text, Loader=_LOADER)  # a safe loader: plain data only


def read_yaml(path: Path) -> Any:
    """Parse one YAML file (safely: plain data only)."""
    return parse_yaml(path.read_text(encoding="utf-8"))


class _Dumper(yaml.SafeDumper):
    """PyYAML's safe dumper, writing multi-line text as a block (`|`), as a person
    would."""


def _text(dumper: yaml.SafeDumper, value: str) -> yaml.ScalarNode:
    """A string, as a block if it has more than one line."""
    style = "|" if "\n" in value.rstrip("\n") else None
    return dumper.represent_scalar(  # pyright: ignore[reportUnknownMemberType]
        "tag:yaml.org,2002:str", value, style=style
    )


_Dumper.add_representer(str, _text)


def yaml_text(data: Any, width: int = 88) -> str:
    """Data as YAML text, keeping key order and non-ASCII text readable."""
    text: str = yaml.dump(  # pyright: ignore[reportUnknownMemberType]
        data, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=width
    )
    return text


def write_yaml(path: Path, data: Any, header: str = "", width: int = 88) -> None:
    """Write data as a YAML file, after a header (comment lines)."""
    path.write_text(header + yaml_text(data, width), encoding="utf-8")


def slug(name: str) -> str:
    """A name as a file name part: a race's, a list's (e.g. "Half-Elf" →
    "half-elf", "Healers (Life)" → "healers-life"), or a rules page's title
    ("Skills (New)" → "skills-new")."""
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
        stems = [slug(item.name) for item in items]
        header[files_key] = stems
        for stem, item in zip(stems, items, strict=True):
            write_yaml(
                folder / f"{stem}.yaml", compact(item, _ALWAYS_WRITTEN), width=100
            )

        for stale in set(folder.glob("*.yaml")) - {folder / f"{s}.yaml" for s in stems}:
            stale.unlink()

    write_yaml(directory / "dataset.yaml", header, width=100)


def compact(
    item: BaseModel, keep: Collection[str] = (), first: Collection[str] = ()
) -> dict[str, Any]:
    """A model as plain data, leaving out fields at their default value, except the
    fields named in `keep` (at any depth: e.g. the `type` that tells a union's
    models apart, which a default would otherwise drop). Fields named in `first` come
    first in their model, as a reader looks for them."""
    return _kept(
        item.model_dump(mode="json"),
        item.model_dump(mode="json", exclude_defaults=True),
        set(keep),
        set(first),
    )


def _kept(full: Any, trimmed: Any, keep: set[str], first: set[str]) -> Any:
    """`trimmed` (a dump without defaults), with the `keep` fields of `full` (the
    same dump with them) put back, in `full`'s order but `first` first."""
    if isinstance(full, dict) and isinstance(trimmed, dict):
        fields = sorted(full.items(), key=lambda kv: kv[0] not in first)  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType,reportUnknownLambdaType]
        return {
            k: _kept(v, trimmed[k], keep, first) if k in trimmed else v
            for k, v in fields  # pyright: ignore[reportUnknownVariableType]
            if k in trimmed or k in keep
        }

    if isinstance(full, list) and isinstance(trimmed, list):
        return [
            _kept(f, t, keep, first)
            for f, t in zip(full, trimmed, strict=True)  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
        ]

    return trimmed


_ALWAYS_WRITTEN = {"can_multiclass", "availability"}
"""Fields written even at their default value, because readers of the file want them."""
