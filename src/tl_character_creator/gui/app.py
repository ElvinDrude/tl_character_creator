"""Starting the GUI: `python -m tl_character_creator.gui [FILE]`."""

from __future__ import annotations

import sys
from argparse import ArgumentParser
from collections.abc import Sequence
from pathlib import Path

from PySide6.QtWidgets import QApplication

from ..character import Replayer
from ..engine import CostEngine
from ..rules import load_curation, load_dataset
from .style import STYLE
from .window import APP_NAME, run_window


def main(args: Sequence[str] | None = None) -> int:
    """Open the window (on a saved character, if one is named) and run until it's
    closed."""
    parser = ArgumentParser(description=APP_NAME)
    parser.add_argument("file", nargs="?", type=Path, help="a saved character")
    options = parser.parse_args(args)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    assert isinstance(app, QApplication)
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(STYLE)
    replayer = Replayer(CostEngine(load_dataset(), load_curation()))
    window = run_window(replayer, options.file)
    window.show()
    return app.exec()
