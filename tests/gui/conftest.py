"""The Qt application the window tests need, drawing offscreen (no display).

Only the window tests ask for it, so the GUI's Qt-free modules are tested without Qt.
"""

import os
from collections.abc import Iterator

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="session")
def qapp() -> Iterator[object]:
    """The one Qt application for the run."""
    from PySide6.QtWidgets import QApplication  # noqa: PLC0415 (Qt only when asked)

    yield QApplication.instance() or QApplication([])
