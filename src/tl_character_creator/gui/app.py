"""Starting the GUI: `python -m tl_character_creator.gui [FILE]`."""

from __future__ import annotations

import sys
from argparse import ArgumentParser
from collections.abc import Sequence
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from ..character import Replayer
from ..engine import CostEngine
from ..rules import BUNDLED_DATA_DIR, load_curation, load_dataset
from .style import apply_style
from .window import APP_NAME, run_window


def main(args: Sequence[str] | None = None) -> int:
    """Open the window (on a saved character, if one is named) and run until it's
    closed."""
    parser = ArgumentParser(description=APP_NAME)
    parser.add_argument("file", nargs="?", type=Path, help="a saved character")
    parser.add_argument(
        "--check-data",
        action="store_true",
        help="read the rules data and exit: 0 if it can be read (no window)",
    )
    options = parser.parse_args(args)
    if options.check_data:  # e.g. a built app's smoke test (M8)
        return 0 if isinstance(_engine(), CostEngine) else 1

    app = QApplication.instance() or QApplication(sys.argv[:1])
    assert isinstance(app, QApplication)
    app.setApplicationName(APP_NAME)
    apply_style(app)
    engine = _engine()
    if isinstance(engine, str):
        QMessageBox.critical(None, APP_NAME, engine)
        return 1

    window = run_window(Replayer(engine), options.file)
    window.show()
    return app.exec()


def _engine() -> CostEngine | str:
    """The cost engine on the rules data (in the standalone app, the `data` folder
    beside it, which the user may have replaced: M8), or why the data can't be
    read."""
    try:
        return CostEngine(load_dataset(), load_curation())
    except Exception as error:  # noqa: BLE001 (any fault in the files: say so)
        return (
            f"The rules data in {BUNDLED_DATA_DIR} can't be read, so the app can't "
            f"start:\n\n{error}"
        )
