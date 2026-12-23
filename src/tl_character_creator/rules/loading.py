"""Load and save rules data sets as YAML.

A data set is a directory holding ``dataset.yaml`` (version info) and one file per race
under ``races/``. The app ships with a bundled data set; newer ones can be loaded from
any directory with the same layout.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .models import DataSet, Race

BUNDLED_DATA_DIR = Path(__file__).parent.parent / "data"


def _read_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_dataset(directory: Path = BUNDLED_DATA_DIR) -> DataSet:
    """Load and validate a data set directory.

    ``dataset.yaml`` lists the race files (by name, without ``.yaml``) in order.
    """
    header: dict[str, Any] = _read_yaml(directory / "dataset.yaml")
    race_files: list[str] = header.pop("race_files")
    races = [_read_yaml(directory / "races" / f"{stem}.yaml") for stem in race_files]
    return DataSet.model_validate({**header, "races": races})


def _slug(name: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")


def save_dataset(dataset: DataSet, directory: Path) -> None:
    """Write a data set directory (used by the extraction scripts)."""
    (directory / "races").mkdir(parents=True, exist_ok=True)
    header = dataset.model_dump(mode="json", exclude={"races"})
    header["race_files"] = [_slug(race.name) for race in dataset.races]
    _write_yaml(directory / "dataset.yaml", header)
    expected: set[Path] = set()
    for race in dataset.races:
        path = directory / "races" / f"{_slug(race.name)}.yaml"
        expected.add(path)
        _write_yaml(path, _dump_race(race))
    for stale in set((directory / "races").glob("*.yaml")) - expected:
        stale.unlink()


def _dump_race(race: Race) -> dict[str, Any]:
    data = race.model_dump(mode="json", exclude_defaults=True)
    data.setdefault("can_multiclass", race.can_multiclass)
    return data


def _write_yaml(path: Path, data: Any) -> None:
    text: str = yaml.safe_dump(  # pyright: ignore[reportUnknownMemberType]
        data, sort_keys=False, allow_unicode=True, width=100
    )
    path.write_text(text, encoding="utf-8")
