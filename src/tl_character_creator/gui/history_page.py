"""The History tab: the character's timeline, event by event, with what it cost,
the CP spent so far, and its findings. Events can be shown (their step on its
tab), moved earlier or later, removed (all but the creation), given a note, and a
skill bought with CP can be made one of its guild's free skills. Points of one stat
bought one after another (with the same note) share a row, which acts on them
together."""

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
from .glyphs import ELLIPSIS
from .view import HistoryRow, counts_text, history_rows

PAY_IN_THRESHOLD = "Pay in Death Threshold"
"""The button paying a Summon Undead Servant level in Death Threshold."""
PAY_IN_LIFE = "Pay in Life"
"""The button paying it in Life again."""
COLUMNS = ("#", "Event", "CP", "Spent so far", "Findings", "Note")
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
    servant_payment = Signal(int, bool)
    """Pay a Summon Undead Servant level in Death Threshold (True) or Life (False):
    its index, and which."""
    agree_cost = Signal(int)
    """Ask for the cost agreed with the Character Ref for a purchase (its index)."""
    edit_note = Signal(object)
    """Ask for a new note on events (`list[int]`: a row's, all a run's points)."""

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
        header.setSectionResizeMode(
            COLUMNS.index("Note"), QHeaderView.ResizeMode.Stretch
        )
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
        self._note = _button(f"Note{ELLIPSIS}", "Write why the event happened")
        self._agreed = _button(
            f"Agreed cost{ELLIPSIS}",
            "A cost agreed with the Character Ref instead of the rules' price",
        )
        self._servant = _button(
            PAY_IN_THRESHOLD,
            "Pay this Summon Undead Servant level's Life in Death Threshold (levels "
            "paid so one after another share it), or in Life",
        )
        self._servant.clicked.connect(self._swap_servant_payment)
        self._agreed.clicked.connect(  # (a run of points: its last)
            lambda: self.agree_cost.emit(self._rows[self.selected()].indexes[-1])
        )
        self._rows: list[HistoryRow] = []
        self._moved: int | None = None
        """The new place of the first event of a row just moved (or one to keep
        selected: `keep_selected`), to select it."""
        self._show.clicked.connect(self._show_selected)
        self._up.clicked.connect(lambda: self._move(-1))
        self._down.clicked.connect(lambda: self._move(1))
        self._remove.clicked.connect(self._remove_selected)
        self._free.clicked.connect(
            lambda: self.take_free.emit(self._rows[self.selected()].indexes[0])
        )
        self._note.clicked.connect(
            lambda: self.edit_note.emit(list(self._rows[self.selected()].indexes))
        )
        buttons = QHBoxLayout()
        shown = (
            self._show,
            self._up,
            self._down,
            self._remove,
            self._free,
            self._agreed,
            self._servant,
            self._note,
        )
        for button in shown:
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
            cost, spent, note = _cost(shown.cost), str(shown.spent), shown.note or ""
            cells = (str(row), shown.title, cost, spent, found, note)
            for column, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if column in (0, 2, 3):
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )

                if shown.note and column in (1, len(COLUMNS) - 1):
                    item.setToolTip(shown.note)  # (a long one is cut short)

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

    def keep_selected(self, index: int) -> None:
        """Select the row holding event `index` when next shown, whichever row
        that is (e.g. after a note joins it to a run, or parts it from one)."""
        self._moved = index

    def _swap_servant_payment(self) -> None:
        """Pay the selected Summon Undead Servant level the other way."""
        row = self._rows[self.selected()]
        index = row.indexes[0]
        self._moved = index  # (keep it selected)
        self.servant_payment.emit(index, not row.servant_paid_in_threshold)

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
        moved or removed, nothing moves before it or off the end, only a skill
        bought with CP can be taken free, only a priced purchase (a run of points:
        its last) can have an agreed cost, a Summon Undead Servant level can be paid
        in Death Threshold or Life (the button says the other), and any event but
        the Guild Rank's CP earned since joining can have a note."""
        index = self.selected()
        last = self._table.rowCount() - 1
        self._show.setEnabled(index >= 0)
        self._up.setEnabled(index > 1)
        self._down.setEnabled(1 <= index < last)
        self._remove.setEnabled(index >= 1)
        self._free.setEnabled(index >= 1 and self._rows[index].can_take_free)
        self._note.setEnabled(index >= 0 and self._rows[index].can_note)
        self._agreed.setEnabled(index >= 1 and self._rows[index].can_agree_cost)
        paid = self._rows[index].servant_paid_in_threshold if index >= 1 else None
        self._servant.setEnabled(paid is not None)
        self._servant.setText(PAY_IN_LIFE if paid else PAY_IN_THRESHOLD)


def _button(text: str, tip: str) -> QPushButton:
    """A button acting on the event selected."""
    button = QPushButton(text)
    button.setToolTip(tip)
    return button


def _cost(cost: int) -> str:
    """CP spent by an event, blank for none."""
    return str(cost) if cost else ""
