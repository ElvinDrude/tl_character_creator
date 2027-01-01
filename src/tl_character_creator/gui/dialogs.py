"""Dialogs and messages drawn inside the main window (`ModalSheet`, `message`), and
the new-character form.

A dialog in a window of its own relies on the window manager to take focus and to
flash when the window behind it is clicked, and some don't (e.g. WSLg). A sheet is a
card over the main window, which it dims: it takes the keyboard focus, flashes (and
beeps) when anything outside it is clicked, accepts with Enter and cancels with
Escape (user, 2026-12-28). It doesn't wait for an answer: what follows is connected
to its signals. Only the file pickers are windows of their own.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import isValid

from ..rules import DataSet
from .flashing import flash

NO_SECOND_CLASS = "None"
SCRIM = QColor(0, 0, 0, 110)
"""The shade over the window behind a sheet."""


class ModalSheet(QWidget):
    """A dialog drawn over the whole window, which it dims: only the card can be
    used until one of its buttons is chosen (or Escape pressed). It removes itself
    when closed."""

    closed = Signal()
    """It has closed (sent before the answer, so a dialog that follows can open)."""
    answered = Signal(str)
    """The button chosen, by its label (Escape: the cancel button's, or "")."""
    accepted = Signal()
    """The first button (the default, also chosen by Enter) was chosen."""
    rejected = Signal()
    """The cancel button was chosen, or Escape pressed."""

    def __init__(
        self,
        window: QWidget,
        title: str,
        content: QWidget,
        buttons: Sequence[str] = ("OK", "Cancel"),
        cancel: str | None = "Cancel",
        allow: Callable[[str], bool] | None = None,
    ) -> None:
        """Show `content` under `title`, with `buttons` (the first is the
        default); `cancel` names the one that cancels, if any; `allow`, if given,
        is asked before a button closes it (False: it stays open, e.g. a boon found
        blocked when Spend is pressed)."""
        super().__init__(window)
        self.setObjectName("scrim")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.title = title
        self.flashes = 0
        """How many times it has flashed (for the tests)."""
        self._buttons = list(buttons)
        self._cancel = cancel
        self._allow = allow
        self._done = False
        """Closed: it answers nothing more (it's deleted later)."""
        self._return_to = QApplication.focusWidget()
        """What had the focus before it opened, to have it back after."""
        self._card = QFrame()
        self._card.setObjectName("sheet")
        heading = QLabel(title)
        heading.setObjectName("sheetTitle")
        row = QHBoxLayout()
        row.addStretch(1)
        pushed: list[QPushButton] = []
        for index, label in enumerate(self._buttons):
            button = QPushButton(label)
            pushed.append(button)
            button.setDefault(index == 0)
            button.setAutoDefault(False)
            button.clicked.connect(partial(self.choose, label))
            row.addWidget(button)

        self._pushed = dict(zip(self._buttons, pushed, strict=True))
        inside = QVBoxLayout(self._card)
        inside.setContentsMargins(24, 18, 24, 18)
        inside.setSpacing(12)
        inside.addWidget(heading)
        inside.addWidget(content)
        inside.addLayout(row)
        layout = QGridLayout(self)
        layout.addWidget(self._card, 1, 1)
        layout.setRowStretch(0, 1)
        layout.setRowStretch(2, 1)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(2, 1)
        self._window = window
        window.installEventFilter(self)
        self.setGeometry(window.rect())
        self.raise_()
        self.show()
        focus = content.focusProxy() or content  # e.g. a form's first field
        if not focus.focusPolicy() & Qt.FocusPolicy.TabFocus:  # e.g. a message
            focus = pushed[0]  # (its text takes a click's focus, not Tab's)

        focus.setFocus(Qt.FocusReason.PopupFocusReason)

    @property
    def card(self) -> QFrame:
        """The dialog itself, on the dimmed window."""
        return self._card

    def button(self, label: str) -> QPushButton:
        """One of the card's buttons, by its label."""
        return self._pushed[label]

    def set_enabled(self, label: str, enabled: bool) -> None:
        """Offer a button or not (e.g. Buy, until the form is complete)."""
        self._pushed[label].setEnabled(enabled)

    def choose(self, label: str) -> None:
        """Close, with this button chosen (not a button that's disabled, e.g. by
        Enter)."""
        if self._done or (
            label in self._pushed and not self._pushed[label].isEnabled()
        ):
            return

        if self._allow is not None and not self._allow(label):
            self.flash()
            return

        self._close()
        self.answered.emit(label)
        if label == self._buttons[0]:
            self.accepted.emit()

        if label == self._cancel:
            self.rejected.emit()

    def flash(self) -> None:
        """Draw attention to the card: beep, ask the window manager to alert, and
        flash the card's border."""
        self.flashes += 1
        QApplication.beep()
        QApplication.alert(self._window)
        flash(self._card, "flash")

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt's name)
        """Dim the window behind the card."""
        painter = QPainter(self)
        painter.fillRect(self.rect(), SCRIM)
        painter.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (Qt's name)
        """A click outside the card flashes it (the window behind can't be used)."""
        if not self._card.geometry().contains(event.position().toPoint()):
            self.flash()

        event.accept()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 (Qt's name)
        """Escape cancels; Enter chooses the button with the focus, else the first
        (a button that isn't the default passes Enter on to the card)."""
        if self._done:
            return

        if event.key() == Qt.Key.Key_Escape:
            self._close()
            self.answered.emit(self._cancel or "")
            self.rejected.emit()
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            focused = QApplication.focusWidget()
            chosen = next(
                (label for label, button in self._pushed.items() if button is focused),
                self._buttons[0],
            )
            self.choose(chosen)
        else:
            super().keyPressEvent(event)

    def focusNextPrevChild(self, next: bool) -> bool:  # noqa: N802 (Qt's name)
        """Tab and Shift+Tab go round the card's fields and buttons only, never to
        the window behind it (once it's closed, as anywhere: hiding it moves the
        focus on with this)."""
        if self._done:
            return super().focusNextPrevChild(next)

        chain = self._focus_chain()
        if chain:
            current = QApplication.focusWidget()
            at = chain.index(current) if current in chain else -1
            step = 1 if next else -1
            chain[(at + step) % len(chain)].setFocus(Qt.FocusReason.TabFocusReason)

        return True

    def _focus_chain(self) -> list[QWidget]:
        """The card's widgets that Tab stops at, in tab order."""
        chain: list[QWidget] = []
        widget = self._card.nextInFocusChain()
        while widget is not None and widget is not self._card:
            if (
                self._card.isAncestorOf(widget)
                and widget.isEnabled()
                and widget.isVisibleTo(self._card)
                and widget.focusPolicy() & Qt.FocusPolicy.TabFocus
            ):
                chain.append(widget)

            widget = widget.nextInFocusChain()

        return chain

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        """Keep covering the window when it's resized."""
        if watched is self._window and event.type() == QEvent.Type.Resize:
            self.setGeometry(self._window.rect())

        return False

    def _close(self) -> None:
        """Stop covering the window, give the focus back to what had it before
        (if it's still there), and go."""
        self._done = True
        self._window.removeEventFilter(self)
        self.hide()
        back = self._return_to
        if back is not None and isValid(back) and back.isVisible():
            back.setFocus(Qt.FocusReason.OtherFocusReason)

        self.deleteLater()
        self.closed.emit()


def message(
    window: QWidget,
    title: str,
    text: str,
    buttons: Sequence[str] = ("OK",),
    cancel: str | None = None,
) -> ModalSheet:
    """A message on a card over the window (instead of a message box)."""
    label = QLabel(text)
    label.setObjectName("sheetText")
    label.setWordWrap(True)
    label.setMinimumWidth(360)
    label.setMaximumWidth(520)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return ModalSheet(window, title, label, buttons, cancel)


class NewCharacterForm(QWidget):
    """A name, a race and a class (or two, for a multi-class)."""

    def __init__(self, dataset: DataSet, parent: QWidget | None = None) -> None:
        """Choose from the races and classes of `dataset`."""
        super().__init__(parent)
        self._dataset = dataset
        self.name = QLineEdit("New character")
        self.name.setAccessibleName("Name")
        self.name.selectAll()
        self.name.setMinimumWidth(260)
        self.race = QComboBox()
        self.race.setAccessibleName("Race")
        self.race.addItems([race.name for race in dataset.races])
        self.first = QComboBox()
        self.first.setAccessibleName("Class")
        self.second = QComboBox()
        self.second.setAccessibleName("Second class")
        self.race.currentTextChanged.connect(self._classes)
        self.first.currentTextChanged.connect(self._seconds)
        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.addRow("Name", self.name)
        form.addRow("Race", self.race)
        form.addRow("Class", self.first)
        form.addRow("Second class", self.second)
        self._classes(self.race.currentText())
        self.setFocusProxy(self.name)

    def choice(self) -> tuple[str, str, list[str]]:
        """The name, race and classes chosen."""
        classes = [self.first.currentText()]
        if self.second.isEnabled() and self.second.currentText() != NO_SECOND_CLASS:
            classes.append(self.second.currentText())

        return (
            self.name.text().strip() or "New character",
            self.race.currentText(),
            classes,
        )

    def _classes(self, race: str) -> None:
        """Offer the race's classes."""
        self.first.clear()
        self.first.addItems(self._dataset.race(race).classes)
        self._seconds(self.first.currentText())

    def _seconds(self, first: str) -> None:
        """Offer a second class, if the race can multi-class."""
        race = self._dataset.race(self.race.currentText())
        self.second.clear()
        self.second.addItems(
            [NO_SECOND_CLASS, *(c for c in race.classes if c != first)]
        )
        self.second.setEnabled(race.can_multiclass)
