"""The golden saves (`golden.py`): every transcribed character saved as a file, whose
totals must not change unnoticed. A failure here means a change altered a real
character's costs or findings: if that's intended, regenerate them
(`python -m tests.saves.golden`) and say what changed."""

from pathlib import Path

import pytest

from tests.helpers import sheet_files
from tests.saves import golden
from tests.saves.golden import GOLDEN, golden_path, same_timeline, sheet_character
from tl_character_creator.character import Replayer
from tl_character_creator.saves import Totals, load_character


def test_every_sheet_has_a_golden_save() -> None:
    """Each transcribed character has a golden save, and each golden save a sheet
    (after adding or removing a sheet, run `python -m tests.saves.golden`)."""
    assert sorted(p.name for p in GOLDEN.glob("*.yaml")) == [
        p.name for p in sheet_files()
    ]


@pytest.mark.parametrize("sheet", sheet_files(), ids=lambda p: p.stem)
def test_a_golden_save_keeps_its_totals(sheet: Path, replayer: Replayer) -> None:
    """Loaded under the current rules, the character comes to the totals it was
    saved with (CP spent, Rank, rules broken, warnings not yet approved)."""
    loaded = load_character(golden_path(sheet), replayer)
    assert loaded.save.saved_totals.changes(Totals.of(loaded.replay)) == []


@pytest.mark.parametrize("sheet", sheet_files(), ids=lambda p: p.stem)
def test_a_golden_save_is_its_sheets_character(sheet: Path, replayer: Replayer) -> None:
    """The saved timeline is the one the sheet gives now (an edited sheet, or a
    change to how a sheet becomes a timeline, needs the saves regenerating)."""
    loaded = load_character(golden_path(sheet), replayer)
    assert same_timeline(loaded.character, sheet_character(sheet, replayer.engine))


def test_regenerating_says_what_changed(
    replayer: Replayer, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Regenerating writes a save for each new sheet, rewrites only those whose
    totals or character changed, saying how, and removes those with no sheet."""
    monkeypatch.setattr(golden, "GOLDEN", tmp_path)
    names = [p.stem for p in sheet_files()]
    assert golden.regenerate(replayer) == [f"{name}: new" for name in names]
    assert golden.regenerate(replayer) == []
    bryce = tmp_path / "bryce.yaml"
    text = bryce.read_text(encoding="utf-8")
    bryce.write_text(text.replace("cp_spent: 411", "cp_spent: 400"), encoding="utf-8")
    terciel = tmp_path / "terciel.yaml"
    renamed = terciel.read_text(encoding="utf-8").replace("name: Terciel", "name: T")
    terciel.write_text(renamed, encoding="utf-8")
    (tmp_path / "nobody.yaml").write_text(text, encoding="utf-8")
    assert golden.regenerate(replayer) == [
        "bryce: CP spent: 400 when saved, now 411",
        "terciel: the character changed (e.g. its sheet was edited)",
        "nobody: removed (its sheet is gone)",
    ]
    assert bryce.read_text(encoding="utf-8") == text
