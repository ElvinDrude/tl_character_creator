"""The golden saves: each transcribed character (`tests/characters`) saved as a file
in `tests/saves/golden/`, with its totals at the time.

`test_golden.py` checks each still loads to the same totals, with the timeline its
sheet gives. After a change that alters them on purpose (e.g. a new rules snapshot,
or an edited sheet), regenerate them from the repository's root:

    python -m tests.saves.golden

which says what changed for each character. A file is rewritten only when its
timeline or totals change, so its `rules_snapshot` is the snapshot they last changed
under. The files are written in the current save format: when the format changes,
keep a copy of an older one as a migration test.
"""

from pathlib import Path

from tests.helpers import sheet_files
from tl_character_creator.character import Character, Replayer
from tl_character_creator.engine import CostEngine
from tl_character_creator.rules import load_curation, load_dataset
from tl_character_creator.saves import load_character, save_file, save_text
from tl_character_creator.sheets import load_sheet
from tl_character_creator.sheets.timeline import sheet_to_character

GOLDEN = Path(__file__).parent / "golden"
"""The golden saves."""


def golden_path(sheet: Path) -> Path:
    """A sheet's golden save."""
    return GOLDEN / sheet.name


def sheet_character(sheet: Path, engine: CostEngine) -> Character:
    """The character a sheet gives (its timeline built by `sheet_to_character`)."""
    return sheet_to_character(load_sheet(sheet), engine.dataset, engine)


def same_timeline(saved: Character, sheets: Character) -> bool:
    """Whether two characters save the same (fields that aren't saved, e.g. a stat
    point's `bought_before`, which the replay works out, don't count)."""
    return saved.model_dump(mode="json") == sheets.model_dump(mode="json")


def regenerate(replayer: Replayer) -> list[str]:
    """Save every sheet's character again where its timeline or totals changed,
    and remove the saves whose sheet is gone. Returns what changed, one line each
    (e.g. "bryce: CP spent: 411 when saved, now 415")."""
    report: list[str] = []
    for sheet in sheet_files():
        path = golden_path(sheet)
        save = save_file(sheet_character(sheet, replayer.engine), replayer)
        if not path.exists():
            report.append(f"{sheet.stem}: new")
        else:
            before = load_character(path, replayer).save
            changes = before.saved_totals.changes(save.saved_totals)
            if not same_timeline(before.character, save.character):
                changes.insert(0, "the character changed (e.g. its sheet was edited)")

            if not changes:
                continue

            report += [f"{sheet.stem}: {change}" for change in changes]

        path.write_text(save_text(save), encoding="utf-8")

    for stale in sorted(
        set(GOLDEN.glob("*.yaml")) - set(map(golden_path, sheet_files()))
    ):
        stale.unlink()
        report.append(f"{stale.stem}: removed (its sheet is gone)")

    return report


def main() -> None:
    """Regenerate the golden saves and say what changed."""
    GOLDEN.mkdir(exist_ok=True)
    replayer = Replayer(CostEngine(load_dataset(), load_curation()))
    print("\n".join(regenerate(replayer)) or "No golden save changed.")


if __name__ == "__main__":
    main()
