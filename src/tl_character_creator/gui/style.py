"""The window's style: the mockup's look (`design/mockup.html`) in Qt terms. The
style sheet itself is `style.qss`, beside this module (where the IDE can show it as
CSS); this module loads it, and makes the palette's muted colour readable (`muted`).
"""

from pathlib import Path

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

STYLE_FILE = Path(__file__).with_name("style.qss")
"""The style sheet (bundled with the code, as the rules data is)."""

STYLE = STYLE_FILE.read_text(encoding="utf-8")
"""The style sheet's text."""

OWNED_COLOUR = "#2e6a4e"
"""Owned steps, and the accent (white text on it: about 6.9:1); `style.qss` has
it too."""

MUTED_SHARE = 0.62
"""How much of the text colour muted text keeps (the rest is the background's):
enough for WCAG AA's 4.5:1 on the window colour (the default placeholder colour
was about 3:1)."""


def muted(palette: QPalette) -> QColor:
    """The colour for muted text: the text colour, part way to the window's."""
    text = palette.color(QPalette.ColorRole.WindowText)
    window = palette.color(QPalette.ColorRole.Window)
    share = MUTED_SHARE
    return QColor(
        round(text.red() * share + window.red() * (1 - share)),
        round(text.green() * share + window.green() * (1 - share)),
        round(text.blue() * share + window.blue() * (1 - share)),
    )


def apply_style(app: QApplication) -> None:
    """Give the application the window's style: its muted colour, then the style
    sheet."""
    palette = app.palette()
    for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive):
        palette.setColor(group, QPalette.ColorRole.PlaceholderText, muted(palette))

    app.setPalette(palette)
    app.setStyleSheet(STYLE)
