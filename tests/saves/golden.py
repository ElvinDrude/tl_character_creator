"""The golden saves: real players' characters, saved as files in
`tests/saves/golden/` with their totals at the time.

`test_golden.py` checks each still loads to the same totals. A golden save is edited
like any saved character, in the app. After a change that alters their totals on
purpose (e.g. a new rules snapshot), re-save them from the repository's root:

    python -m tests.saves.golden

which says what changed for each character. A file is rewritten only when its totals
change, so its `rules_snapshot` is the snapshot they last changed under. The files are
written in the current save format: when the format changes, keep a copy of an older
one as a migration test.
"""

from pathlib import Path

from tl_character_creator.character import Replayer
from tl_character_creator.engine import CostEngine
from tl_character_creator.rules import load_curation, load_dataset
from tl_character_creator.saves import load_character, save_file, save_text

GOLDEN = Path(__file__).parent / "golden"
"""The golden saves."""


def golden_files() -> list[Path]:
    """Every golden save, by name."""
    return sorted(GOLDEN.glob("*.yaml"))


def regenerate(replayer: Replayer) -> list[str]:
    """Save every golden save again whose totals changed under the current rules.
    Returns what changed, one line each (e.g. "bryce: CP spent: 411 when saved, now
    415")."""
    report: list[str] = []
    for path in golden_files():
        loaded = load_character(path, replayer)
        save = save_file(loaded.character, replayer)
        changes = loaded.save.saved_totals.changes(save.saved_totals)
        if changes:
            report += [f"{path.stem}: {change}" for change in changes]
            path.write_text(save_text(save), encoding="utf-8")

    return report


def main() -> None:
    """Re-save the golden saves whose totals changed, and say what changed."""
    replayer = Replayer(CostEngine(load_dataset(), load_curation()))
    print("\n".join(regenerate(replayer)) or "No golden save changed.")


if __name__ == "__main__":
    main()
