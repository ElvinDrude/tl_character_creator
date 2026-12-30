"""What the pages are built from: a page's body with its title, section headings,
labels (plain text, a problem, muted), and discarding a widget taken off a page."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

PAGE_MARGIN = 16
"""A page's margin at the left and right, in pixels."""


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


def discard(widget: QWidget) -> None:
    """Drop a widget taken off a page: hidden first (unparented while shown, it
    showed as a window of its own and took the focus), then deleted once the event
    it may be handling (e.g. the click that rebuilds the page) is over."""
    widget.hide()
    widget.setParent(None)
    widget.deleteLater()
