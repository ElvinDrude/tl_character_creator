"""The save format's versions: an older file is brought up to date step by step, and a
newer one is refused."""

from typing import Any

import pytest

from tl_character_creator.character import ReduceSurcharge
from tl_character_creator.saves import (
    MIGRATIONS,
    SAVE_FORMAT_VERSION,
    FormatError,
    SaveFile,
    migrate,
    read_save,
)


def _rename_cp(data: dict[str, Any]) -> dict[str, Any]:
    """A stand-in step from format 1 to 2: `cp` renamed `starting_cp`."""
    return {k: v for k, v in data.items() if k != "cp"} | {"starting_cp": data["cp"]}


def _add_notes(data: dict[str, Any]) -> dict[str, Any]:
    """A stand-in step from format 2 to 3: `notes` added."""
    return data | {"notes": "migrated"}


STEPS = {1: _rename_cp, 2: _add_notes}
"""Stand-in steps up to a format 3."""


def test_an_older_file_is_brought_up_to_date() -> None:
    """Each step from the file's version to the current one is applied in turn, and
    the file then has the current version."""
    data = {"format_version": 1, "cp": 20}
    assert migrate(data, current=3, migrations=STEPS) == {
        "format_version": 3,
        "starting_cp": 20,
        "notes": "migrated",
    }
    assert migrate({"format_version": 2, "starting_cp": 5}, 3, STEPS) == {
        "format_version": 3,
        "starting_cp": 5,
        "notes": "migrated",
    }


def test_a_current_file_is_unchanged() -> None:
    """A file of the current version is left as it is."""
    data = {"format_version": 3, "anything": 1}
    assert migrate(data, current=3, migrations=STEPS) == data


@pytest.mark.parametrize(
    ("version", "message"),
    [
        (None, "no format_version (a whole number): is this a saved character?"),
        ("1", "no format_version (a whole number): is this a saved character?"),
        (True, "no format_version (a whole number): is this a saved character?"),
        (0, "no format_version (a whole number): is this a saved character?"),
        (
            4,
            "saved by a newer version of the app (file format 4; this app reads up "
            "to 3): update the app to load it",
        ),
    ],
)
def test_a_file_of_no_known_version_is_refused(version: object, message: str) -> None:
    """A file without a whole-number version, or with a newer one than the app reads,
    can't be loaded."""
    with pytest.raises(FormatError) as error:
        migrate({"format_version": version}, current=3, migrations=STEPS)

    assert str(error.value) == message


def test_a_missing_step_is_an_error() -> None:
    """A version with no step to the next can't be brought up to date."""
    with pytest.raises(FormatError, match="no way to update a file of format 2"):
        migrate({"format_version": 1, "cp": 1}, current=3, migrations={1: _rename_cp})


def test_every_older_format_has_a_step() -> None:
    """The app can bring a file of every format it ever wrote up to date."""
    assert set(MIGRATIONS) == set(range(1, SAVE_FORMAT_VERSION))


def test_only_the_current_format_is_a_save_file() -> None:
    """The save model itself reads only the current format (older ones go through
    `migrate` first)."""
    newer = SAVE_FORMAT_VERSION + 1
    with pytest.raises(ValueError, match=f"expected format {SAVE_FORMAT_VERSION}, not"):
        SaveFile.model_validate({"format_version": newer})


FORMAT_1_REDUCTION = """\
format_version: 1
saved_by: 0.1.0
rules_snapshot: '2026-12-30'
saved_totals:
  cp_earned: 150
  cp_spent: 3
  rank: 15.0
character:
  name: Cerchio
  events:
  - type: created
    race: Human
    classes:
    - Mage
    cp: 150
    joins:
      guild: Circle
  - type: buy
    purchase:
      kind: casting
      casting_list: Fire
      entry: Ignite
  - type: reduce_surcharge
    casting_list: Fire
"""
"""A format 1 file with a surcharge reduction, which names no Guild Rank."""


def test_a_format_1_reduction_loads_as_the_one_due() -> None:
    """Format 2 lets a surcharge reduction name its Guild Rank (R251); a format 1
    file loads unchanged, its reduction the one due where it stands."""
    save = read_save(FORMAT_1_REDUCTION)
    assert save.format_version == SAVE_FORMAT_VERSION == 2
    reduction = save.character.events[-1]
    assert isinstance(reduction, ReduceSurcharge)
    assert (reduction.casting_list, reduction.guild_rank) == ("Fire", None)
