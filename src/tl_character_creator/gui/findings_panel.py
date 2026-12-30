"""The findings under the character sheet: a bar with the counts and the most serious
finding, opening into the list. Each finding can be shown (its step on its tab), and
a warning approved; approved warnings are listed after the rest, to withdraw."""

from __future__ import annotations

from functools import partial
from html import escape

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..engine import Severity
from .glyphs import CLOSED_MARK, OPEN_MARK
from .view import FindingRow, counts_text

QWIDGETSIZE_MAX = (1 << 24) - 1
"""Qt's largest widget size (no limit)."""


class FindingsPanel(QWidget):
    """The findings, most serious first, then the approved warnings. It opens by
    itself when a block appears."""

    approve = Signal(object, str)
    """Approve a warning: the events' indexes (`list[int]`) and the check."""
    withdraw = Signal(object, str)
    """Withdraw a warning's approval: the events' indexes and the check."""
    show_event = Signal(int)
    """Show what an event bought: the event's index."""
    approve_item = Signal(int, str)
    """Approve a warning about an inventory item: its place, and the check."""
    withdraw_item = Signal(int, str)
    """Withdraw a warning's approval on an inventory item."""
    show_item = Signal(int)
    """Show an inventory item on the sheet: its place in the inventory."""
    opened = Signal(bool)
    """The list was opened (True) or closed (False)."""

    def __init__(self) -> None:
        """An empty, closed panel."""
        super().__init__()
        self.setObjectName("findings")
        self._bar = QPushButton()  # (a tool button ignores the style's text-align)
        self._bar.setObjectName("findingsBar")
        # Its text mustn't widen the sheet (a long finding gave it a 672 px least
        # width): the layout ignores the text's width, and the text is cut to fit.
        self._bar.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self._bar.installEventFilter(self)
        self._bar_text = ""
        self._bar.clicked.connect(self._toggle)
        self._list = QScrollArea()
        self._list.setObjectName("findingsList")
        self._list.setWidgetResizable(True)
        self._list.setWidget(QWidget())  # so there's always one to take
        self._list.setVisible(False)
        self._had_block = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._bar)
        layout.addWidget(self._list)
        self._rows: list[FindingRow] = []
        self._approved: list[FindingRow] = []
        self._frames: list[QFrame] = []
        self.setMaximumHeight(self._bar.sizeHint().height())  # closed

    @property
    def bar(self) -> QPushButton:
        """The bar with the counts, which opens and closes the list."""
        return self._bar

    @property
    def is_open(self) -> bool:
        """Whether the list is showing."""
        return self._list.isVisibleTo(self)

    def severities(self) -> list[Severity]:
        """The severity of each finding shown (not the approved ones), most serious
        first."""
        return [row.severity for row in self._rows]

    def show_findings(self, rows: list[FindingRow], approved: list[FindingRow]) -> None:
        """Show these findings (most serious first), then the approved warnings.
        The list keeps its scroll position, and a focused button's row keeps the
        focus (the next row's, if its row has gone, e.g. once approved)."""
        self._rows = rows
        self._approved = approved
        blocks = any(r.severity is Severity.BLOCK for r in rows)
        opening = blocks and not self._had_block
        self._had_block = blocks
        self._show_bar()
        scroll = self._list.verticalScrollBar().value()
        focused = self._focused()
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(8, 6, 8, 8)
        layout.setSpacing(4)
        self._frames = [self._row(row) for row in rows]
        for frame in self._frames:
            layout.addWidget(frame)

        if self._approved:
            heading = QLabel("Approved")
            heading.setObjectName("muted")
            layout.addWidget(heading)
            approved_frames = [self._row(row) for row in self._approved]
            for frame in approved_frames:
                layout.addWidget(frame)

            self._frames += approved_frames

        layout.addStretch(1)
        old = self._list.takeWidget()  # its button may be the one being clicked
        self._list.setWidget(body)
        old.deleteLater()

        bar = self._list.verticalScrollBar()
        bar.setValue(scroll)
        QTimer.singleShot(0, self._list, partial(bar.setValue, scroll))
        if focused is not None:
            self._refocus(*focused)

        if opening:
            self.set_open(True)

    def set_open(self, open_: bool) -> None:
        """Open or close the list. Closed, the panel is only its bar (so the sheet
        above takes the room); open, it can be dragged to any height."""
        self._list.setVisible(open_)
        self.setMaximumHeight(
            QWIDGETSIZE_MAX if open_ else self._bar.sizeHint().height()
        )
        self._show_bar()
        self.opened.emit(open_)

    def _show_bar(self) -> None:
        """The bar's text: the counts, and (closed) the most serious finding."""
        counts = {s: sum(r.severity is s for r in self._rows) for s in Severity}
        extra = f" ({len(self._approved)} approved)" if self._approved else ""
        top = self._rows[0].message if self._rows and not self.is_open else ""
        top = " / ".join(top.splitlines())  # one line: the bar is one line high
        worst = next((s for s in Severity if counts[s]), None)
        self._bar.setProperty("severity", worst.value if worst else "none")
        self._bar.style().unpolish(self._bar)  # the edge follows the property
        self._bar.style().polish(self._bar)
        caret = OPEN_MARK if self.is_open else CLOSED_MARK
        summary = counts_text(counts) or "none"
        self._bar_text = f"{caret}  Findings: {summary}{extra}   {top}"
        self._bar.setToolTip(self._bar_text)
        self._fit_bar()

    def bar_text(self) -> str:
        """The bar's text in full (it shows as much as fits)."""
        return self._bar_text

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt's name)
        """Cut the bar's text to its new width when it's resized."""
        if watched is self._bar and event.type() is QEvent.Type.Resize:
            self._fit_bar()

        return super().eventFilter(watched, event)

    def _fit_bar(self) -> None:
        """Show as much of the bar's text as fits (the caret first, so it stays)."""
        room = self._bar.width() - 28  # its padding
        text = self._bar.fontMetrics().elidedText(
            self._bar_text, Qt.TextElideMode.ElideRight, max(room, 0)
        )
        self._bar.setText(text)

    def _focused(self) -> tuple[int, str] | None:
        """The row and the button focused in the list (by its text), if any."""
        widget = QApplication.focusWidget()
        if not isinstance(widget, QPushButton):
            return None

        for position, frame in enumerate(self._frames):
            if frame.isAncestorOf(widget):
                return position, widget.text()

        return None

    def _refocus(self, position: int, text: str) -> None:
        """Focus the button with this text in the row at `position` (or its
        first button, or the last row's if there are fewer rows now)."""
        if not self._frames:
            return

        frame = self._frames[min(position, len(self._frames) - 1)]
        buttons = frame.findChildren(QPushButton)
        same = [b for b in buttons if b.text() == text]
        (same or buttons)[0].setFocus(Qt.FocusReason.OtherFocusReason)

    def _row(self, row: FindingRow) -> QFrame:
        """One finding: its severity, message and event, and its buttons."""
        frame = QFrame()
        frame.setObjectName("finding")
        frame.setProperty(
            "severity", "approved" if row.approved else row.severity.value
        )
        tag = QLabel(_tag(row))
        tag.setObjectName("findingTag")
        message = escape(row.message).replace("\n", "<br>")
        text = QLabel(f"{message}<br><small>{escape(row.event_title)}</small>")
        text.setWordWrap(True)
        text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(8, 4, 6, 4)
        layout.addWidget(tag, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(text, 1)
        show = QPushButton("Show")
        show.setAccessibleName(f"Show: {row.message}")
        show.setToolTip(f"Show: {row.event_title}")
        if row.item is not None:
            show.clicked.connect(partial(self.show_item.emit, row.item))
        else:
            show.clicked.connect(partial(self.show_event.emit, row.index))

        layout.addWidget(show, 0, Qt.AlignmentFlag.AlignTop)
        where = "the event" if row.item is None else "the item"
        if row.approved:
            withdraw = QPushButton("Withdraw")
            withdraw.setAccessibleName(f"Withdraw: {row.message}")
            withdraw.setToolTip("Withdraw this approval")
            withdraw.clicked.connect(partial(self._answer, row, approve=False))
            layout.addWidget(withdraw, 0, Qt.AlignmentFlag.AlignTop)
        elif row.severity is Severity.WARNING:
            approve = QPushButton("Approve")
            approve.setAccessibleName(f"Approve: {row.message}")
            approve.setToolTip(
                f"Approve it (e.g. as the Character Ref agreed): saved on {where}"
            )
            approve.clicked.connect(partial(self._answer, row, approve=True))
            layout.addWidget(approve, 0, Qt.AlignmentFlag.AlignTop)

        return frame

    def _answer(self, row: FindingRow, approve: bool) -> None:
        """Approve a warning, or withdraw its approval: on its events, or on its
        item."""
        if row.item is not None:
            signal = self.approve_item if approve else self.withdraw_item
            signal.emit(row.item, row.check)
        else:
            signal = self.approve if approve else self.withdraw
            signal.emit(list(row.indexes), row.check)

    def _toggle(self) -> None:
        """Open or close the list."""
        self.set_open(not self.is_open)


def _tag(row: FindingRow) -> str:
    """A finding's tag: its severity, or how it was approved."""
    if not row.needed:
        return "NOT NEEDED"

    return "APPROVED" if row.approved else row.severity.value.upper()
