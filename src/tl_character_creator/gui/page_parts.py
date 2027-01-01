"""What the pages are built from: a page's body with its title, section headings,
labels (plain text, a problem, muted), rows of a name and its steps (a ladder's
step style, a stat's -/+ buttons), and discarding a widget taken off a page."""

from __future__ import annotations

from collections.abc import Sequence
from html import escape

from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QLabel,
    QLayout,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .glyphs import MINUS

PAGE_MARGIN = 16
"""A page's margin at the left and right, in pixels."""

NAME_WIDTH = 200
"""Width of the ladders' name column, in pixels."""


def page_body(title: str, kind: str = "pageTitle") -> tuple[QWidget, QVBoxLayout]:
    """A page's contents, with its title (`kind`: its style, e.g. the sheet panel's
    smaller "panelTitle"), and the layout to add the rest to."""
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(PAGE_MARGIN, 12, PAGE_MARGIN, 16)
    label = QLabel(title)
    label.setObjectName(kind)
    layout.addWidget(label)
    return body, layout


def scrolled(page: QWidget) -> QScrollArea:
    """A page in a scroll area of its own, frameless (e.g. Basics: its notes and
    long sections made the window too tall for a small screen)."""
    area = QScrollArea()
    area.setWidget(page)
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    return area


def heading(text: str) -> QLabel:
    """A heading over a section of a page: semibold and muted, so what's under it
    leads (sentence case: all-capital labels read as template chrome; design
    guidance)."""
    label = QLabel(text)
    label.setObjectName("sectionTitle")
    return label


def plain_label(text: str) -> QLabel:
    """Text shown as it is (an item's name may hold "<"), wrapping."""
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


def problem_label(text: str) -> QLabel:
    """A problem the rules have with something, marked as a warning."""
    label = plain_label(text)
    label.setObjectName("problem")
    return label


def muted_label(text: str) -> QLabel:
    """Plain, muted, wrapping text (e.g. a note, "Showing: ...")."""
    label = plain_label(text)
    label.setObjectName("muted")
    return label


def ladder_name(title: str, note: str | None, locked: str | None = None) -> QLabel:
    """A ladder's name, with its cost formula under it (muted) if it has one, and
    why it's locked if it is."""
    muted = QApplication.palette().color(QPalette.ColorRole.PlaceholderText).name()
    lines = [escape(title)]
    lines += [note] if note is not None else []
    lines += [f"Locked: {escape(locked)}"] if locked is not None else []
    under = "<br>".join(
        f"<span style='color:{muted}; font-weight:400'>{line}</span>"
        for line in lines[1:]
    )
    label = QLabel("<br>".join([lines[0], under]) if under else lines[0])
    label.setObjectName("ladderName")
    label.setWordWrap(True)
    label.setMaximumWidth(NAME_WIDTH)
    return label


def row_rule() -> QFrame:
    """A faint line between two rows."""
    rule = QFrame()
    rule.setObjectName("rowRule")
    rule.setFixedHeight(1)
    return rule


def rows_grid(rows: Sequence[tuple[QLabel, QWidget]]) -> QGridLayout:
    """Rows of a name and its steps, with a faint rule between rows (the steps
    may wrap onto several lines)."""
    grid = QGridLayout()
    grid.setHorizontalSpacing(12)
    grid.setVerticalSpacing(5)
    grid.setColumnMinimumWidth(0, NAME_WIDTH)
    grid.setColumnStretch(1, 1)
    for number, (name, steps) in enumerate(rows):
        if number:
            grid.addWidget(row_rule(), 2 * number - 1, 0, 1, 2)

        grid.addWidget(name, 2 * number, 0, Qt.AlignmentFlag.AlignTop)
        grid.addWidget(steps, 2 * number, 1)

    return grid


def rung_status(owned: Sequence[bool], locked: Sequence[bool], index: int) -> str:
    """The style a ladder step's button takes (its `status` property): owned, next
    (the lowest not owned, once the ladder is started), locked, or available."""
    if owned[index]:
        return "owned"

    if locked[index]:
        return "locked"

    if not any(owned):  # not started: nothing is next
        return "available"

    return "next" if index == owned.index(False) else "available"


def points_text(count: int) -> str:
    """A count of points (e.g. "1 point", "3 points")."""
    return f"{count} point{'s' if count != 1 else ''}"


def points_label(points: int, name: str) -> QLabel:
    """A stat row's points, between its - and + buttons."""
    label = QLabel(str(points))
    label.setAccessibleName(name)
    label.setObjectName("statPoints")
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return label


def stat_step(count: int, name: str) -> QToolButton:
    """A stat row's button buying (`count` > 0) or removing that many points."""
    button = QToolButton()
    button.setObjectName("statStep")
    button.setText(f"+{count}" if count > 0 else f"{MINUS}{-count}")
    button.setAccessibleName(name)
    return button


def empty_layout(layout: QLayout) -> None:
    """Take every widget out of a layout (discarded), to be rebuilt."""
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget() if item is not None else None
        if widget is not None:  # (unparented while shown, it took the focus)
            discard(widget)


def discard(widget: QWidget) -> None:
    """Drop a widget taken off a page: hidden first (unparented while shown, it
    showed as a window of its own and took the focus), then deleted once the event
    it may be handling (e.g. the click that rebuilds the page) is over."""
    widget.hide()
    widget.setParent(None)
    widget.deleteLater()
