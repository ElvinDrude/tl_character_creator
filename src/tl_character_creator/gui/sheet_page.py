"""What the character sheet's Defence and Weapons tabs share: a page worked out and
built when it's shown (after a change, only the tab in view is rebuilt), keeping its
scroll position; the what-if rows as a table to pick a row from; and the inventory's
items as rows to edit or remove."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from typing import Generic, TypeVar

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QResizeEvent, QShowEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..character.inventory import ItemKind
from .glyphs import DOT, ELLIPSIS
from .item_form import KIND_NAMES
from .sheet_view import ItemShown

V = TypeVar("V")
"""What a page shows (`DefenceView`, `WeaponsView`)."""

PAGE_MARGIN = 16
"""A page's margin at the left and right, in pixels."""


class SheetPage(QScrollArea, Generic[V]):
    """A sheet tab's page: worked out and built when shown, rebuilt after a change
    only while shown (else the next time it is), at the same scroll position."""

    add_item = Signal(object)
    """Add an item of this kind (`ItemKind`)."""
    edit_item = Signal(int)
    """Edit the item at this place in the inventory."""
    remove_item = Signal(int)
    """Take the item at this place out of the inventory."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """An empty page, until it's given what to show (`set_load`)."""
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self._load: Callable[[], V] | None = None
        self._stale = False
        self._body: QWidget | None = None
        self._view: V | None = None

    @property
    def stale(self) -> bool:
        """Whether the page waits to be rebuilt (it isn't shown)."""
        return self._stale

    def set_load(self, load: Callable[[], V]) -> None:
        """Show what `load` works out: now if the page is shown, else when it is."""
        self._load = load
        self._stale = True
        if self.isVisible():
            self._build()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 (Qt's name)
        """Build the page if it changed while hidden."""
        if self._stale:
            self._build()

        super().showEvent(event)

    def build(self, view: V) -> QWidget:
        """The page's contents for `view` (each page's own)."""
        raise NotImplementedError

    def rebuild(self) -> None:
        """Build the page again from what was last worked out (e.g. a what-if row
        picked, a filter changed: the character hasn't)."""
        self._build(reload=False)

    def _build(self, reload: bool = True) -> None:
        """Work out (unless not `reload`ing) and build the page, at the scroll
        position it had (once laid out)."""
        if self._load is None:
            return

        self._stale = False
        if reload or self._view is None:
            self._view = self._load()

        bar = self.verticalScrollBar()
        scroll = bar.value()
        body = self.build(self._view)
        if self._body is not None:  # setWidget would delete it at once, while it
            self.takeWidget()  # may be handling the click that rebuilds the page
            self._body.hide()  # (e.g. a location opened); hidden, or unparented it
            self._body.setParent(None)  # can show as a window of its own
            self._body.deleteLater()

        self._body = body
        self.setWidget(body)
        bar.setValue(scroll)
        QTimer.singleShot(0, lambda: bar.setValue(scroll))

    def item_rows(self, items: Sequence[ItemShown], kind: ItemKind) -> QWidget:
        """The items of one kind as rows to edit or remove, then "Add..."."""
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        for item in items:
            layout.addWidget(self.item_row(item))

        add = QPushButton(f"Add {KIND_NAMES[kind]}{ELLIPSIS}")
        add.setAccessibleName(f"Add {KIND_NAMES[kind]}")
        add.clicked.connect(partial(self.add_item.emit, kind))
        layout.addWidget(add, 0, Qt.AlignmentFlag.AlignLeft)
        return box

    def item_row(self, item: ItemShown, editable: bool = True) -> QFrame:
        """An item: its label, the castings it holds and any problems with it, with
        Edit... and Remove (Remove only, for an item the rules data doesn't know)."""
        row = QFrame()
        row.setObjectName("itemRow")
        row.setProperty("item", item.index)  # found by Show on a finding
        layout = QHBoxLayout(row)
        layout.setContentsMargins(8, 4, 4, 4)
        text = QVBoxLayout()
        text.addWidget(plain_label(item.label))
        if item.castings:
            held = plain_label(f" {DOT} ".join(item.castings))
            held.setObjectName("muted")
            text.addWidget(held)

        for problem in item.problems:
            text.addWidget(problem_label(problem))

        for problem in item.approved:
            approved = plain_label(f"{problem} (approved)")
            approved.setObjectName("muted")
            text.addWidget(approved)

        layout.addLayout(text, 1)
        if editable:
            edit = QPushButton(f"Edit{ELLIPSIS}")
            edit.setAccessibleName(f"Edit {item.label}")
            edit.clicked.connect(partial(self.edit_item.emit, item.index))
            layout.addWidget(edit, 0, Qt.AlignmentFlag.AlignTop)

        remove = QPushButton("Remove")
        remove.setAccessibleName(f"Remove {item.label}")
        remove.clicked.connect(partial(self.remove_item.emit, item.index))
        layout.addWidget(remove, 0, Qt.AlignmentFlag.AlignTop)
        return row


class CaseTable(QTableWidget):
    """What-if rows to pick from: how long the castings last, what's cast and in
    use, and the result; the row picked is shown above (the first: as worn or
    carried). As tall as its rows: the page scrolls, not the table."""

    picked = Signal(int)
    """A row was picked (its index)."""

    def __init__(
        self,
        name: str,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
        chosen: int,
        parent: QWidget | None = None,
    ) -> None:
        """A table named `name` (for screen readers), with `chosen` picked."""
        super().__init__(len(rows), len(headers), parent)
        self.setAccessibleName(name)
        self.setHorizontalHeaderLabels(list(headers))
        self.verticalHeader().hide()
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setWordWrap(True)
        self.setTabKeyNavigation(False)  # Tab moves on, not from cell to cell
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for r, row in enumerate(rows):
            for c, text in enumerate(row):
                self.setItem(r, c, QTableWidgetItem(text))

        self.resizeRowsToContents()
        self.selectRow(chosen)
        self.itemSelectionChanged.connect(self._selection_changed)
        self._fit()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 (Qt's name)
        """Wrapped text takes more or fewer lines at a new width: fit the rows
        again."""
        super().resizeEvent(event)
        self.resizeRowsToContents()
        self._fit()

    def _selection_changed(self) -> None:
        """Say which row is picked now."""
        rows = self.selectionModel().selectedRows()
        if rows:
            self.picked.emit(rows[0].row())

    def _fit(self) -> None:
        """Be as tall as the header and rows."""
        height = self.horizontalHeader().height() + 2 * self.frameWidth()
        height += sum(self.rowHeight(r) for r in range(self.rowCount()))
        self.setFixedHeight(height)


def heading(text: str) -> QLabel:
    """A heading over a section of a page (as the skill pages')."""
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


def page_body(title: str) -> tuple[QWidget, QVBoxLayout]:
    """A page's contents, with its title, and the layout to add the rest to."""
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(PAGE_MARGIN, 12, PAGE_MARGIN, 16)
    label = QLabel(title)
    label.setObjectName("pageTitle")
    layout.addWidget(label)
    return body, layout
