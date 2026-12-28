"""Flashing a widget to draw attention to it (a dialog card clicked outside, a step a
finding is about), by switching a style property on and off.

The timers are tied to the widget, so a flash stops if the widget is deleted
meanwhile (e.g. the window is refreshed, which rebuilds the skill pages).
"""

from __future__ import annotations

from functools import partial

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget

FLASHES = 3
"""How many times a widget flashes."""
FLASH_MS = 110
"""How long each half of a flash lasts, in milliseconds."""


def flash(widget: QWidget, prop: str) -> None:
    """Flash `widget` by switching its style property `prop` on and off (the style
    sheet gives `[prop="true"]` its flashing look)."""
    for half in range(2 * FLASHES):
        on = half % 2 == 0
        QTimer.singleShot(half * FLASH_MS, widget, partial(mark, widget, prop, on))

    QTimer.singleShot(
        2 * FLASHES * FLASH_MS, widget, partial(mark, widget, prop, False)
    )


def mark(widget: QWidget, prop: str, on: bool) -> None:
    """Set a style property on `widget` and restyle it."""
    widget.setProperty(prop, on)
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
