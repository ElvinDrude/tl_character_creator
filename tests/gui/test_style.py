"""The window's style: muted text that can be read, and list buttons that fit
their text."""

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from tl_character_creator.gui.style import (
    ACCENT_LINE_DARK,
    LINE_TOKEN,
    OWNED_COLOUR,
    STYLE,
    accent_line,
    muted,
    style_sheet,
)


def luminance(colour: QColor) -> float:
    """A colour's relative luminance (WCAG 2.1)."""

    def channel(value: int) -> float:
        """One sRGB channel, linearised."""
        c = value / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return (
        0.2126 * channel(colour.red())
        + 0.7152 * channel(colour.green())
        + 0.0722 * channel(colour.blue())
    )


def contrast(text: QColor, background: QColor) -> float:
    """The contrast ratio (1 to 21) of text on an opaque background, the text
    drawn over it with its own opacity (Qt's default placeholder colour is the text
    colour at half opacity)."""
    a = text.alphaF()
    shown = QColor(
        round(text.red() * a + background.red() * (1 - a)),
        round(text.green() * a + background.green() * (1 - a)),
        round(text.blue() * a + background.blue() * (1 - a)),
    )
    light, dark = sorted((luminance(shown), luminance(background)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def test_muted_text_passes_wcag_aa(qapp: object):
    """Muted text on the window colour reaches 4.5:1, in the light palette and a
    dark one (the default placeholder colour was about 3:1; design review)."""
    light = QApplication.palette()
    dark = QPalette(light)
    dark.setColor(QPalette.ColorRole.Window, QColor("#202124"))
    dark.setColor(QPalette.ColorRole.WindowText, QColor("#e8eaed"))
    for palette in (light, dark):
        window = palette.color(QPalette.ColorRole.Window)
        assert contrast(muted(palette), window) >= 4.5


def test_a_chosen_list_button_keeps_its_font():
    """The chosen school's button isn't made bold: it was sized for regular text,
    so bold text was cut short ("order +...3 owned"; design review)."""
    checked = STYLE[STYLE.index('QToolButton[chip="true"]:checked') :]
    rule = checked[: checked.index("}")]
    assert "font" not in rule


def test_the_accent_line_reads_in_either_theme(qapp: object):
    """The accent as a line or text (the next step's border, the legend's "Next")
    reaches 4.5:1 on the window in a light theme and a dark one: the owned green
    was about 2:1 on a dark window. Fills keep the owned green (white text on it
    reads in both)."""
    light = QApplication.palette()
    light.setColor(QPalette.ColorRole.Window, QColor("#efefef"))
    dark = QPalette(light)
    dark.setColor(QPalette.ColorRole.Window, QColor("#2b2b2b"))
    assert (accent_line(light), accent_line(dark)) == (OWNED_COLOUR, ACCENT_LINE_DARK)
    for palette in (light, dark):
        window = palette.color(QPalette.ColorRole.Window)
        assert contrast(QColor(accent_line(palette)), window) >= 4.5

    sheet = style_sheet(dark)
    assert LINE_TOKEN not in sheet
    assert (
        f'QToolButton[status="next"] {{ border: 2px solid {ACCENT_LINE_DARK}; }}'
        in sheet
    )
    assert f'QToolButton[status="owned"] {{ background: {OWNED_COLOUR};' in sheet
    assert contrast(QColor("white"), QColor(OWNED_COLOUR)) >= 4.5
