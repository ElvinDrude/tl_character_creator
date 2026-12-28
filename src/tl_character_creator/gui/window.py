"""The main window: menus, the summary strip, the skill tabs on the left and the
character sheet on the right, with the findings under it (see `rules/PLAN.md`, M7, and
`design/mockup.html`)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..character import Buy, Replayer
from ..engine import Purchase, Severity
from ..saves import SaveError
from .catalogue import skill_tabs
from .dialogs import ModalSheet, NewCharacterForm, message
from .session import Session
from .skill_page import SkillPage
from .view import FindingRow, Summary, findings, summary

APP_NAME = "TonyLARP Character Creator"
FILE_FILTER = "Characters (*.yaml *.yml);;All files (*)"
SHEET_TABS = ("Defence", "Weapons", "Spells", "Miracles")
"""The character sheet's tabs (filled in by later M7 steps)."""


class MainWindow(QMainWindow):
    """Edits one character at a time."""

    def __init__(self, session: Session) -> None:
        """A window editing `session`'s character."""
        super().__init__()
        self._session = session
        self._summary = SummaryStrip()
        self._skills = QTabWidget()
        self._skills.setDocumentMode(True)
        self._skills.setUsesScrollButtons(True)
        self._basics = BasicsPage()
        self._basics.rename.connect(self._rename)
        self._basics.cp_earned.connect(self._set_cp_earned)
        self._sheet = QTabWidget()
        self._sheet.setDocumentMode(True)
        for name in SHEET_TABS:
            placeholder = QLabel(f"{name}: coming in a later step of M7.")
            placeholder.setObjectName("muted")
            placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._sheet.addTab(placeholder, name)

        self._findings = FindingsPanel()
        self._dialog: ModalSheet | None = None
        self._closing = False
        side = QWidget()
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(0)
        side_layout.addWidget(self._sheet, 1)
        side_layout.addWidget(self._findings)
        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self._splitter.addWidget(self._skills)
        self._splitter.addWidget(side)
        self._splitter.setStretchFactor(0, 57)
        self._splitter.setStretchFactor(1, 43)
        self._splitter.setChildrenCollapsible(False)
        self._splitter.setHandleWidth(7)
        self._splitter.setSizes([780, 580])  # about 57 % : 43 %, as in the mockup
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._summary)
        layout.addWidget(self._splitter, 1)
        self.setCentralWidget(central)
        self.setContentsMargins(1, 0, 1, 1)  # room for the border (style): no top
        self._actions()
        snapshot = session.replayer.engine.dataset.rules_snapshot
        self.statusBar().showMessage(f"Rules data: bundled, snapshot {snapshot}")
        self.resize(1360, 860)
        self.refresh()

    @property
    def session(self) -> Session:
        """The character being edited."""
        return self._session

    @property
    def skill_tabs(self) -> QTabWidget:
        """The left-hand tabs: Basics, then the skill categories."""
        return self._skills

    @property
    def basics(self) -> BasicsPage:
        """The Basics tab."""
        return self._basics

    @property
    def findings_panel(self) -> FindingsPanel:
        """The findings under the character sheet."""
        return self._findings

    @property
    def undo_action(self) -> QAction:
        """Edit > Undo."""
        return self._undo

    def refresh(self) -> None:
        """Show the character as it now stands."""
        session = self._session
        engine = session.replayer.engine
        shown = summary(session.character.name, session.replay, engine)
        self._summary.show_summary(shown)
        self._basics.show_summary(shown, session.minimum_cp_earned)
        current = self._skills.currentIndex()
        shown_page = self._skills.currentWidget()
        place = shown_page.place() if isinstance(shown_page, SkillPage) else None
        while self._skills.count() > 1:  # Basics (tab 0) stays, keeping its focus
            page = self._skills.widget(1)
            self._skills.removeTab(1)  # takes the page out, but keeps it: drop it
            if page is not None:
                page.setParent(None)
                page.deleteLater()

        if self._skills.count() == 0:
            self._skills.addTab(self._basics, "Basics")

        for tab in skill_tabs(session.replay, engine):
            page = SkillPage(tab)
            page.buy.connect(self._buy)
            page.remove.connect(self._remove)
            count = f"  {tab.owned}" if tab.owned else ""
            self._skills.addTab(page, f"{tab.category}{count}")

        self._skills.setCurrentIndex(max(0, current))
        new_page = self._skills.currentWidget()
        if place is not None and isinstance(new_page, SkillPage):
            new_page.go_to(place)  # the same scroll position and focused step

        self._findings.show_findings(findings(session.replay))
        modified = "*" if session.modified else ""
        self.setWindowTitle(f"{session.character.name}{modified} · {APP_NAME}")
        usable = self._dialog is None  # a dialog keeps the menus off
        self._undo.setEnabled(usable and session.can_undo)
        self._redo.setEnabled(usable and session.can_redo)

    def _actions(self) -> None:
        """The menus and their shortcuts."""
        self._menu_actions: list[QAction] = []
        file = self.menuBar().addMenu("&File")
        for text, key, slot in (
            ("&New character…", QKeySequence.StandardKey.New, self.new_character),
            ("&Open…", QKeySequence.StandardKey.Open, self._open),
            ("&Save", QKeySequence.StandardKey.Save, self._save),
            ("Save &as…", QKeySequence.StandardKey.SaveAs, self._save_as),
        ):
            action = QAction(text, self)
            action.setShortcut(key)
            action.triggered.connect(slot)
            file.addAction(action)
            self._menu_actions.append(action)

        file.addSeparator()
        quit_action = QAction("&Quit", self)
        quit_action.setShortcut(QKeySequence.StandardKey.Quit)
        quit_action.triggered.connect(self.close)
        file.addAction(quit_action)
        edit = self.menuBar().addMenu("&Edit")
        self._undo = QAction("&Undo", self)
        self._undo.setShortcut(QKeySequence.StandardKey.Undo)
        self._undo.triggered.connect(lambda: self._edit(self._session.undo))
        self._redo = QAction("&Redo", self)
        self._redo.setShortcut(QKeySequence.StandardKey.Redo)
        self._redo.triggered.connect(lambda: self._edit(self._session.redo))
        edit.addAction(self._undo)
        edit.addAction(self._redo)
        self._menu_actions += [quit_action, self._undo, self._redo]

    def _edit(self, change: object) -> None:
        """Make a change to the session, then show the result."""
        assert callable(change)
        change()
        self.refresh()

    def _buy(self, purchases: list[Purchase]) -> None:
        """Buy these, in order, at the end of the timeline."""
        self._add([Buy(purchase=p) for p in purchases])

    def _add(self, events: list[Buy]) -> None:
        """Add events at the end of the timeline."""
        self._session.add(*events)
        self.refresh()

    def _set_cp_earned(self, total: int) -> None:
        """Set the CP earned (the creation's CP: every purchase is re-checked)."""
        if total != self._session.replay.state.cp_total:
            self._session.set_cp_earned(total)
            self.refresh()

    def _remove(self, events: list[int]) -> None:
        """Remove these events from the timeline."""
        self._session.remove(events)
        self.refresh()

    def _rename(self, name: str) -> None:
        """Rename the character."""
        if name.strip():
            self._session.rename(name.strip())
            self.refresh()

    def new_character(self) -> None:
        """Start a new character (after offering to save this one)."""
        self._may_discard(self._ask_new_character)

    def _ask_new_character(self) -> None:
        """Ask for the new character's name, race and classes, then edit it."""
        form = NewCharacterForm(self._session.replayer.engine.dataset)
        sheet = ModalSheet(self, "New character", form, ("Create", "Cancel"))

        def create() -> None:
            """Make the character chosen, and edit it."""
            name, race, classes = form.choice()
            self._replace(Session.new(self._session.replayer, name, race, classes))

        sheet.accepted.connect(create)
        self._show_dialog(sheet)

    @property
    def dialog(self) -> ModalSheet | None:
        """The dialog open over the window, if any."""
        return self._dialog

    def _show_dialog(self, sheet: ModalSheet) -> None:
        """A dialog is open over the window: the menus can't be used until it
        closes."""
        self._dialog = sheet
        self._use_menus(False)
        sheet.closed.connect(self._dialog_closed)

    def _message(self, title: str, text: str) -> None:
        """Tell the user something, on a card over the window."""
        self._show_dialog(message(self, title, text))

    def _dialog_closed(self) -> None:
        """The dialog has closed: the menus work again."""
        self._dialog = None
        self._use_menus(True)
        self.refresh()

    def _use_menus(self, usable: bool) -> None:
        """Let the menus and their shortcuts be used, or not (while a dialog is
        open). Undo and Redo are then set by `refresh`."""
        self.menuBar().setEnabled(usable)
        for action in self._menu_actions:
            action.setEnabled(usable)

    def _open(self) -> None:
        """Open a saved character (after offering to save this one)."""
        self._may_discard(self._choose_file)

    def _choose_file(self) -> None:
        """Ask for a saved character's file, and open it."""
        path, _ = QFileDialog.getOpenFileName(self, "Open a character", "", FILE_FILTER)
        if path:
            self.open_file(Path(path))

    def open_file(self, path: Path) -> None:
        """Open a saved character, showing any problem with the file."""
        try:
            session = Session.open(self._session.replayer, path)
        except (SaveError, OSError) as error:
            self._message("Can't open the file", f"{path.name}:\n{error}")
            return

        self._replace(session)
        if session.load_changes:
            self._message("Re-priced", "\n".join(session.load_changes))

    def _save(self) -> bool:
        """Save to the character's file (asking for one if it has none)."""
        self._basics.commit()
        if self._session.path is None:
            return self._save_as()

        return self.save_to(None)

    def _save_as(self) -> bool:
        """Save to a file the user chooses."""
        self._basics.commit()
        suggested = f"{self._session.character.name}.yaml"
        path, _ = QFileDialog.getSaveFileName(
            self, "Save the character", suggested, FILE_FILTER
        )
        if not path:
            return False

        return self.save_to(with_extension(Path(path)))

    def save_to(self, path: Path | None) -> bool:
        """Save to `path` (or the character's own file), saying so if it can't be
        saved; whether it was."""
        try:
            self._session.save(path)
        except OSError as error:
            where = path or self._session.path
            name = where.name if where else "the file"
            self._message("Can't save the file", f"{name}:\n{error}")
            return False

        self.refresh()
        return True

    def _replace(self, session: Session) -> None:
        """Edit another character."""
        self._session = session
        self._skills.setCurrentIndex(0)
        self.refresh()

    def _may_discard(self, then: Callable[[], None]) -> None:
        """Put the character aside, then do `then`: at once if it's saved,
        otherwise once the user chooses to save or discard its changes (not if
        they cancel, or don't save after all). An edit still being typed in Basics
        counts as a change."""
        self._basics.commit()
        if not self._session.modified:
            then()
            return

        name = self._session.character.name
        sheet = message(
            self,
            "Unsaved changes",
            f"Save the changes to {name}?",
            ("Save", "Discard", "Cancel"),
            cancel="Cancel",
        )

        def answered(choice: str) -> None:
            """Go on as the user chose."""
            if (choice == "Save" and self._save()) or choice == "Discard":
                then()

        sheet.answered.connect(answered)
        self._show_dialog(sheet)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt's name)
        """Offer to save before closing (a dialog already open flashes instead)."""
        if self._dialog is not None:
            self._dialog.flash()
            event.ignore()
            return

        self._basics.commit()  # an edit still being typed is a change
        if self._session.modified and not self._closing:
            event.ignore()
            self._may_discard(self._close_now)
        else:
            event.accept()

    def _close_now(self) -> None:
        """Close, the changes saved or discarded."""
        self._closing = True
        self.close()


class SummaryStrip(QWidget):
    """Who the character is, Rank and CP, and the headline stats."""

    def __init__(self) -> None:
        """An empty strip."""
        super().__init__()
        self.setObjectName("summary")
        self._identity = QLabel()
        self._identity.setObjectName("identity")
        self._totals = QLabel()
        self._totals.setObjectName("totals")
        self._stats = QLabel()
        self._stats.setObjectName("stats")
        top = QHBoxLayout()
        top.addWidget(self._identity, 1)
        top.addWidget(self._totals)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 10, 16, 10)
        layout.addLayout(top)
        layout.addWidget(self._stats)

    def show_summary(self, shown: Summary) -> None:
        """Show this summary."""
        guild = "No guild"
        if shown.guild:
            guild = f"{shown.guild} (Guild Rank {shown.guild_rank})"

        classes = " / ".join(shown.classes)
        self._identity.setText(
            f"<b style='font-size:16pt'>{_escape(shown.name)}</b>"
            f" &nbsp;·&nbsp; {shown.race} &nbsp;·&nbsp; {classes} &nbsp;·&nbsp; {guild}"
        )
        left = (
            f"{shown.cp_left} unspent"
            if shown.cp_left >= 0
            else f"<span style='color:#c0392b'>{-shown.cp_left} over</span>"
        )
        bonus = f" + {shown.cp_bonus} bonus" if shown.cp_bonus else ""
        self._totals.setText(
            f"Rank <b style='font-size:16pt'>{shown.rank}</b> &nbsp; "
            f"CP <b style='font-size:16pt'>{shown.cp_spent}</b> / {shown.cp_earned}"
            f"{bonus} &nbsp; {left}"
        )
        self._stats.setText(
            " &nbsp;&nbsp; ".join(
                f"{name} <b>{value}</b>" for name, value in shown.stats
            )
        )


class BasicsPage(QWidget):
    """Who the character is: the name and CP earned (editable), the creation's race
    and classes, the guild."""

    rename = Signal(str)
    cp_earned = Signal(int)
    """The CP earned asked for (see `Session.set_cp_earned`)."""

    def __init__(self) -> None:
        """An empty page."""
        super().__init__()
        self._name = QLineEdit()
        self._name.setAccessibleName("Name")
        self._name.editingFinished.connect(self._send_name)
        self._shown_name = ""
        self._race = QLabel()
        self._classes = QLabel()
        self._guild = QLabel()
        self._earned = QSpinBox()
        self._earned.setRange(0, 100_000)
        self._earned.setAccessibleName("CP earned")
        self._earned.setKeyboardTracking(False)  # on Enter / leaving, not per digit
        self._earned.valueChanged.connect(self.cp_earned.emit)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        form.addRow("Name", self._name)
        form.addRow("Race", self._race)
        form.addRow("Class", self._classes)
        form.addRow("Guild", self._guild)
        form.addRow("CP earned", self._earned)
        self._name.setMinimumWidth(280)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 16)
        title = QLabel("Basics")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        note = QLabel(
            "Race and class are fixed at creation. CP earned are the character's "
            "from creation, so every purchase is checked against them. Choosing a "
            "guild, a Path and a background comes in a later step."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addLayout(form)
        layout.addStretch(1)

    @property
    def name_edit(self) -> QLineEdit:
        """The name field."""
        return self._name

    @property
    def cp_earned_edit(self) -> QSpinBox:
        """The CP earned field."""
        return self._earned

    def commit(self) -> None:
        """Send any edit still being typed (e.g. before saving or closing)."""
        self._earned.interpretText()  # sends `cp_earned` if the number changed
        self._send_name()

    def show_summary(self, shown: Summary, least_cp: int) -> None:
        """Show the character's basics (CP earned can't go below `least_cp`). A
        name being typed is left alone, unless the character's name has changed
        (e.g. by Undo)."""
        if shown.name != self._shown_name or not self._name.hasFocus():
            self._name.setText(shown.name)

        self._shown_name = shown.name

        self._race.setText(shown.race)
        self._classes.setText(" / ".join(shown.classes))
        self._guild.setText(shown.guild or "No guild")
        self._earned.blockSignals(True)  # showing, not asking
        self._earned.setMinimum(least_cp)
        self._earned.setValue(shown.cp_earned)
        self._earned.blockSignals(False)

    def _send_name(self) -> None:
        """Ask for the name typed, if it's new; a blank name puts the old one back."""
        name = self._name.text().strip()
        if not name:
            self._name.setText(self._shown_name)
        elif name != self._shown_name:
            self.rename.emit(name)


class FindingsPanel(QWidget):
    """The findings: a bar with the counts and the most serious one, opening into the
    list. It opens by itself when a block appears."""

    def __init__(self) -> None:
        """An empty, closed panel."""
        super().__init__()
        self.setObjectName("findings")
        self._bar = QToolButton()
        self._bar.setObjectName("findingsBar")
        self._bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self._bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._bar.clicked.connect(self._toggle)
        self._list = QListWidget()
        self._list.setObjectName("findingsList")
        self._list.setWordWrap(True)
        self._list.setVisible(False)
        self._list.setMaximumHeight(220)
        self._had_block = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._bar)
        layout.addWidget(self._list)
        self._rows: list[FindingRow] = []

    @property
    def is_open(self) -> bool:
        """Whether the list is showing."""
        return self._list.isVisibleTo(self)

    def severities(self) -> list[Severity]:
        """The severity of each finding shown, most serious first."""
        return [row.severity for row in self._rows]

    def show_findings(self, rows: list[FindingRow]) -> None:
        """Show these findings (most serious first)."""
        self._rows = rows
        counts = {s: sum(r.severity is s for r in rows) for s in Severity}
        blocks = counts[Severity.BLOCK]
        if blocks and not self._had_block:
            self._list.setVisible(True)

        self._had_block = blocks > 0
        parts = [
            f"{counts[level]} {level.value}{'s' if counts[level] != 1 else ''}"
            for level in Severity
            if counts[level]
        ]
        top = rows[0].message if rows and not self.is_open else ""
        caret = "▾" if self.is_open else "▴"
        self._bar.setText(f"Findings: {', '.join(parts) or 'none'}   {top}  {caret}")
        self._list.clear()
        for row in rows:
            item = QListWidgetItem(
                f"{row.severity.value.upper()} · {row.message}\n    {row.event_title}"
            )
            item.setData(Qt.ItemDataRole.UserRole, row.index)
            item.setToolTip(f"Event {row.index}: {row.event_title}")
            self._list.addItem(item)

    def _toggle(self) -> None:
        """Open or close the list."""
        self._list.setVisible(not self.is_open)
        self.show_findings(self._rows)


def with_extension(path: Path) -> Path:
    """A file to save to, with ".yaml" added if it has no extension (e.g. "wren"),
    so that Open lists it."""
    return path if path.suffix else path.with_suffix(".yaml")


def _escape(text: str) -> str:
    """Text made safe for a rich-text label."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def run_window(replayer: Replayer, path: Path | None = None) -> MainWindow:
    """A window for the character in `path`, or a new Human Warrior."""
    window = MainWindow(Session.new(replayer, "New character", "Human", ["Warrior"]))
    if path is not None:
        window.open_file(path)

    return window
