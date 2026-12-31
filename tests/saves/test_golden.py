"""The golden saves (`golden.py`): real players' characters saved as files, whose
totals must not change unnoticed. A failure here means a change altered a real
character's costs or findings: if that's intended, re-save them
(`python -m tests.saves.golden`) and say what changed."""

import shutil
from pathlib import Path

import pytest

from tests.saves import golden
from tests.saves.golden import golden_files
from tl_character_creator.character import Replayer
from tl_character_creator.saves import Totals, load_character


@pytest.mark.parametrize("path", golden_files(), ids=lambda p: p.stem)
def test_a_golden_save_keeps_its_totals(path: Path, replayer: Replayer) -> None:
    """Loaded under the current rules, the character comes to the totals it was
    saved with (CP spent, Rank, rules broken, warnings not yet approved)."""
    loaded = load_character(path, replayer)
    assert loaded.save.saved_totals.changes(Totals.of(loaded.replay)) == []


def test_regenerating_says_what_changed(
    replayer: Replayer, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Regenerating rewrites only the saves whose totals changed, saying how (e.g.
    a Bryce saved with 400 CP spent, who now comes to 411)."""
    for path in golden_files():
        shutil.copy(path, tmp_path / path.name)

    monkeypatch.setattr(golden, "GOLDEN", tmp_path)
    assert golden.regenerate(replayer) == []
    bryce = tmp_path / "bryce.yaml"
    text = bryce.read_text(encoding="utf-8")
    bryce.write_text(text.replace("cp_spent: 411", "cp_spent: 400"), encoding="utf-8")
    assert golden.regenerate(replayer) == ["bryce: CP spent: 400 when saved, now 411"]
    assert "cp_spent: 411" in bryce.read_text(encoding="utf-8")
    assert golden.regenerate(replayer) == []  # rewritten with its totals now
