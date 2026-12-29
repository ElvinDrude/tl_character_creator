"""The window's style: the mockup's look (`design/mockup.html`) in Qt terms. The
style sheet itself is `style.qss`, beside this module (where the IDE can show it as
CSS); this module loads it, fills in the accent's line colour for the theme
(`accent_line`), and makes the palette's muted colour readable (`muted`).
"""

from pathlib import Path

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

STYLE_FILE = Path(__file__).with_name("style.qss")
"""The style sheet (bundled with the code, as the rules data is)."""

STYLE = STYLE_FILE.read_text(encoding="utf-8")
"""The style sheet's text."""

OWNED_COLOUR = "#2e6a4e"
"""Owned steps' fill (white text on it: about 6.4:1), and the accent as a line or
text in a light theme (about 5.6:1 on the window); `style.qss` has it too."""

ACCENT_LINE_DARK = "#6cc195"
"""The accent as a line or text in a dark theme: the dark green was about 2:1 on
a dark window, this is about 6.5:1 (5.3:1 on a button)."""

LINE_TOKEN = "@accent-line"
"""Where `style.qss` has the accent as a line or text (`style_sheet` fills it in)."""

DARK_BELOW = 128
"""A theme is dark if its window colour's lightness (0-255) is below this."""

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


def accent_line(palette: QPalette) -> str:
    """The accent as a line or text (a border, a legend's "Next"): the owned green
    in a light theme, a lighter green in a dark one."""
    window = palette.color(QPalette.ColorRole.Window)
    return ACCENT_LINE_DARK if window.lightness() < DARK_BELOW else OWNED_COLOUR


def style_sheet(palette: QPalette) -> str:
    """The style sheet for a theme (its accent line colour filled in)."""
    return STYLE.replace(LINE_TOKEN, accent_line(palette))


def apply_style(app: QApplication) -> None:
    """Give the application the window's style: its muted colour, then the style
    sheet for its theme."""
    palette = app.palette()
    for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive):
        palette.setColor(group, QPalette.ColorRole.PlaceholderText, muted(palette))

    app.setPalette(palette)
    app.setStyleSheet(style_sheet(palette))
