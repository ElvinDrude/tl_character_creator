"""The History tab: the character's timeline, event by event, with what it cost,
the CP spent so far, and its findings. Events can be shown (their step on its
tab), moved earlier or later, removed (all but the creation), and a skill bought
with CP can be made one of its guild's free skills. Points of one
stat bought one after another share a row, which acts on them together."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..character import Replay
from .view import HistoryRow, counts_text, history_rows

COLUMNS = ("#", "Event", "CP", "Spent so far", "Findings")
"""The table's columns. There's no Rank: CP earned are the creation's, so every
event happens at the character's full Rank (user, 2026-12-28)."""


class HistoryPage(QWidget):
    """The timeline as a table, with buttons acting on the event selected."""

    show_event = Signal(int)
    """Show what an event bought: the event's index."""
    reorder = Signal(object)
    """Put the events in a new order (`list[int]`: their indexes, as
    `Session.reorder` takes)."""
    remove = Signal(object)
    """Remove events (`list[int]`)."""
    take_free = Signal(int)
    """Make a bought skill one of its guild's free skills: the event's index."""

    def __init__(self) -> None:
        """An empty page."""
        super().__init__()
        self._table = QTableWidget(0, len(COLUMNS))
        self._table.setHorizontalHeaderLabels(COLUMNS)
        self._table.setAccessibleName("Timeline")
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.verticalHeader().setVisible(False)
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._table.itemSelectionChanged.connect(self._enable)
        self._table.cellDoubleClicked.connect(self._double_clicked)
        self._show = _button("Show", "Show what the event bought")
        self._up = _button("Move up", "Move the event earlier")
        self._down = _button("Move down", "Move the event later")
        self._remove = _button("Remove", "Remove the event from the timeline")
        self._free = _button(
            "Take free",
            "Make the skill one of its guild's free skills (e.g. a Warden's Armour "
            "Proficiency bought with CP, or granted free for another reason): no CP",
        )
        self._rows: list[HistoryRow] = []
        self._moved: int | None = None
        """The new place of the first event of a row just moved, to select it."""
        self._show.clicked.connect(self._show_selected)
        self._up.clicked.connect(lambda: self._move(-1))
        self._down.clicked.connect(lambda: self._move(1))
        self._remove.clicked.connect(self._remove_selected)
        self._free.clicked.connect(
            lambda: self.take_free.emit(self._rows[self.selected()].indexes[0])
        )
        buttons = QHBoxLayout()
        for button in (self._show, self._up, self._down, self._remove, self._free):
            buttons.addWidget(button)

        buttons.addStretch(1)
        title = QLabel("History")
        title.setObjectName("pageTitle")
        note = QLabel(
            "The character's timeline: each event priced with the race, class and "
            "guild of its time. Moving or removing an event re-prices everything "
            "after it."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.addWidget(title)
        layout.addWidget(note)
        layout.addLayout(buttons)
        layout.addWidget(self._table, 1)
        self._enable()

    def selected(self) -> int:
        """The row selected (-1: none)."""
        rows = self._table.selectionModel().selectedRows()
        return rows[0].row() if rows else -1

    def select(self, row: int) -> None:
        """Select a row (e.g. the one just moved)."""
        if 0 <= row < self._table.rowCount():
            self._table.selectRow(row)

    def show_history(self, replay: Replay) -> None:
        """Show the timeline, keeping the selection where it was (or on the row
        just moved, wherever it is now: rows of one stat's points merge)."""
        selected = self.selected()
        self._rows = history_rows(replay)
        if self._moved is not None:
            moved, self._moved = self._moved, None
            selected = next(
                (n for n, row in enumerate(self._rows) if moved in row.indexes),
                selected,
            )

        self._table.setRowCount(len(self._rows))
        for row, shown in enumerate(self._rows):
            found = counts_text(shown.counts)
            cells = (str(row), shown.title, _cost(shown.cost), str(shown.spent), found)
            for column, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if column in (0, 2, 3):
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )

                if shown.note and column == 1:
                    item.setToolTip(shown.note)

                self._table.setItem(row, column, item)

        self.select(selected)
        self._enable()

    def column(self, name: str) -> list[str]:
        """A column's texts, top to bottom (e.g. "CP")."""
        at = COLUMNS.index(name)
        items = [self._table.item(row, at) for row in range(self._table.rowCount())]
        return [item.text() if item else "" for item in items]

    def _double_clicked(self, row: int, column: int) -> None:
        """A double-click shows the row's event."""
        self.show_event.emit(self._rows[row].indexes[0])

    def _show_selected(self) -> None:
        """Show the selected row's event."""
        self.show_event.emit(self._rows[self.selected()].indexes[0])

    def _remove_selected(self) -> None:
        """Remove the selected row's events (all a run's points), leaving nothing
        selected (the row after it was, so a second click removed it too)."""
        indexes = list(self._rows[self.selected()].indexes)
        self._table.clearSelection()
        self.remove.emit(indexes)

    def _move(self, by: int) -> None:
        """Move the selected row past its neighbour (a run moves as one), and keep
        it selected (found by its first event's new place, once shown)."""
        row = self.selected()
        blocks = [r.indexes for r in self._rows]
        blocks.insert(row + by, blocks.pop(row))
        self._moved = sum(len(block) for block in blocks[: row + by])
        self.reorder.emit([i for block in blocks for i in block])

    def _enable(self) -> None:
        """Offer what can be done with the event selected: the creation can't be
        moved or removed, nothing moves before it or off the end, and only a skill
        bought with CP can be taken free."""
        index = self.selected()
        last = self._table.rowCount() - 1
        self._show.setEnabled(index >= 0)
        self._up.setEnabled(index > 1)
        self._down.setEnabled(1 <= index < last)
        self._remove.setEnabled(index >= 1)
        self._free.setEnabled(index >= 1 and self._rows[index].can_take_free)


def _button(text: str, tip: str) -> QPushButton:
    """A button acting on the event selected."""
    button = QPushButton(text)
    button.setToolTip(tip)
    return button


def _cost(cost: int) -> str:
    """CP spent by an event, blank for none."""
    return str(cost) if cost else ""
