"""The main window: menus, the summary strip, the skill tabs on the left and the
character sheet on the right, with the findings under it (see `docs/PLAN_HISTORY.md`,
M7, and `docs/mockup.html`)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from html import escape
from pathlib import Path
from typing import Any

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence, QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QSpinBox,
    QSplitter,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from ..character import (
    AdjustFavour,
    Adjustment,
    Buy,
    ChangeReason,
    ChangeStat,
    GainHeroAbility,
    GrantFree,
    GuildJoining,
    JoinGuild,
    LastingStat,
    MakeChoice,
    Replayer,
    SpendFavour,
)
from ..character.favour import boon_favour
from ..character.inventory import ItemKind, WeaponItem
from ..character.state import purchase_name
from ..engine import CastingPurchase, Purchase
from ..engine.context import ChoiceValue
from ..rules.castings import CastingKind
from ..rules.stats import Stat
from ..saves import SaveError
from .about import about_card, licences_card, shortcuts_card
from .basics import MOST_CP, BasicsPage, GuildForm, JoinWhen
from .boon_form import MOST_FAVOUR, BoonForm, HeroForm
from .casting_page import CastingPage
from .casting_sheet import casting_sheet
from .catalogue import (
    Step,
    Taking,
    casting_place,
    categories,
    offer,
    owned_counts,
    skill_tab,
    tab_title,
)
from .choice_form import ChoiceForm
from .choice_rows import ChoiceRow
from .companion import CompanionChange, companion_view
from .defence_page import DefencePage
from .dialogs import ModalSheet, NewCharacterForm, message
from .favour import BoonPreview, boon_preview, favour_view, preview
from .favour_page import FavourPage
from .findings_panel import FindingsPanel
from .flashing import flash
from .glyphs import DOT, ELLIPSIS
from .group_ranks import RankStep, group_ranks
from .guild_choice_form import GuildChoiceForm
from .guild_choices import GuildChoice, guild_choices
from .history_page import HistoryPage
from .item_form import KIND_NAMES, ItemForm
from .level_grid import widest
from .page_parts import NAME_WIDTH, PAGE_MARGIN, discard, muted_label, scrolled
from .reductions import reductions_view
from .session import Session
from .sheet_page import SheetPage
from .sheet_view import defence_view, weapons_view
from .skill_page import SkillPage
from .view import (
    LASTING_STAT_NAMES,
    REASON_NAMES,
    Summary,
    adjustment_lines,
    approvals,
    capitalised,
    change_lines,
    findings,
    item_rows,
    summary,
    with_items,
)
from .weapons_page import WeaponsPage
from .wrapping_tabs import WrappingTabs

APP_NAME = "TonyLARP Character Creator"
FILE_FILTER = "Characters (*.yaml *.yml);;All files (*)"
FINDINGS_HEIGHT = 240
"""The open findings' height until they're dragged, in pixels."""
SHEET_LEAST = 120
"""The least height the opened findings leave the character sheet, in pixels."""
MINUS_ONE = (ChangeReason.RESURRECTION, ChangeReason.TALISMAN)
"""Reasons for a lasting change that are -1 Death Threshold each (the pages': each
resurrection, each Talisman / Holy Symbol after the second)."""
MOST_CHANGE = 100
"""The lasting change card's bound (not a rule: a Death Threshold is a few points,
a Life sacrifice rarely more than a few dozen)."""
RULES_PRICE = "Use the rules' price"
"""The agreed cost card's button taking the agreed cost off."""
PREVIEW_PAUSE_MS = 250
"""How long typing on the Spend Favour card pauses before the boon is previewed (a
replay a key lagged on a long character)."""
SHEET_WIDTH = 580
"""The character sheet's width when the window opens, in pixels."""
SHEET_WIDTH_LEAST = 420
"""The least width the left panel leaves the sheet on a small screen, in pixels."""
WINDOW_HEIGHT = 980
"""The window's height when it opens (less on a smaller screen), in pixels."""
TITLE_SLACK = 40
"""Room for the tab titles' counts to grow (e.g. "Magic" to "Magic  72")."""


class MainWindow(QMainWindow):
    """Edits one character at a time."""

    def __init__(self, session: Session) -> None:
        """A window editing `session`'s character."""
        super().__init__()
        self._session = session
        self._summary = SummaryStrip()
        self._skills = WrappingTabs()  # titles wrap, none hidden (design review)
        backgrounds = [b.name for b in session.replayer.engine.dataset.backgrounds]
        self._basics = BasicsPage(backgrounds)
        self._basics_scroll = scrolled(self._basics)  # (notes, long sections)
        self._basics.rename.connect(self._rename)
        self._basics.notes.connect(self._set_notes)
        self._basics.cp_earned.connect(self._set_cp_earned)
        self._basics.background.connect(self._set_background)
        self._basics.path.connect(self._set_path)
        self._basics.change_guild.connect(self.change_guild)
        self._basics.guild_rank.connect(self._set_guild_rank)
        self._basics.pick.connect(self._pick)
        self._basics.remove_event.connect(self._remove_event)
        self._basics.adjust_cp.connect(self._ask_cp_adjustment)
        self._basics.record_change.connect(self._ask_stat_change)
        self._basics.servant_payment.connect(self._pay_servants)
        self._basics.set_amount.connect(self._set_amount)
        self._basics.rank_step.connect(self._take_rank_step)
        self._basics.officer_style.connect(self._pick_officer_style)
        self._basics.companion_change.connect(self._take_companion_step)
        self._basics.change_title_name.connect(self._ask_title_name)
        self._basics.reduce_surcharge.connect(self._ask_reduction)
        self._basics.remove_reduction.connect(self._remove_reduction)
        self._chosen: dict[str, str] = {}
        """The list each casting tab shows (e.g. "Magic": "Fire"), by category."""
        self._history = HistoryPage()
        self._history.show_event.connect(self.show_event)
        self._history.reorder.connect(self._reorder)
        self._history.remove.connect(self._remove)
        self._history.take_free.connect(self._take_free)
        self._history.edit_note.connect(self._edit_note)
        self._history.agree_cost.connect(self._ask_agreed_cost)
        self._history.servant_payment.connect(self._pay_servant)
        self._favour = FavourPage()
        self._favour_scroll = scrolled(self._favour)
        self._favour.adjust.connect(self._ask_adjustment)
        self._favour.spend.connect(self._ask_boon)
        self._favour.grant.connect(self._ask_grant)
        self._favour.remove.connect(self._remove_event)
        self._sheet = WrappingTabs()  # drawn as the left tabs are (user)
        self._defence = DefencePage()
        self._weapons = WeaponsPage()
        for page in (self._defence, self._weapons):
            page.add_item.connect(self._add_item)
            page.edit_item.connect(self._edit_item)
            page.remove_item.connect(self._remove_item)

        self._spells = CastingPage(CastingKind.SPELL)
        self._miracles = CastingPage(CastingKind.MIRACLE)
        for casting_page in (self._spells, self._miracles):
            casting_page.show_casting.connect(self._show_casting)

        self._sheet.addTab(self._defence, "Defence")
        self._sheet.addTab(self._weapons, "Weapons")
        self._sheet.addTab(self._spells, "Spells")
        self._sheet.addTab(self._miracles, "Miracles")

        self._findings = FindingsPanel()
        self._findings.approve.connect(self._approve)
        self._findings.withdraw.connect(self._withdraw)
        self._findings.show_event.connect(self.show_event)
        self._findings.show_item.connect(self.show_item)
        self._findings.approve_item.connect(self._approve_item)
        self._findings.withdraw_item.connect(self._withdraw_item)
        self._dialogs: list[ModalSheet] = []
        """The dialogs open over the window, the one on top last (one can open
        over another, e.g. an error putting an edit in before "Unsaved changes")."""
        self._closing = False
        side = QSplitter(Qt.Orientation.Vertical)  # the findings can be dragged up
        side.addWidget(self._sheet)
        side.addWidget(self._findings)
        side.setStretchFactor(0, 1)
        side.setStretchFactor(1, 0)
        side.setChildrenCollapsible(False)
        side.setHandleWidth(7)
        side.splitterMoved.connect(self._findings_moved)
        self._side = side
        self._findings_height = FINDINGS_HEIGHT
        self._findings.opened.connect(self._findings_opened)
        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self._splitter.addWidget(self._skills)
        self._splitter.addWidget(side)
        self._splitter.setStretchFactor(0, 57)
        self._splitter.setStretchFactor(1, 43)
        self._splitter.setChildrenCollapsible(False)
        self._splitter.setHandleWidth(7)
        self._splitter.setSizes([780, SHEET_WIDTH])  # until `fit_to` a screen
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
        self.resize(1360, 860)  # until `fit_to` a screen
        self.refresh()
        # start on Basics' Name (the focus fell on the sheet's first tab title, whose
        # focus ring made it look chosen whichever tab was)
        self._basics.name_edit.setFocus(Qt.FocusReason.OtherFocusReason)

    def fit_to(self, available: QRect) -> None:
        """Take the size the panels need at their widest (`left_width`, and the
        sheet's), within `available` (the screen's room for windows): there, the
        tab titles fit on one row and casting tables have their names beside their
        columns. On a smaller screen, the left panel gives way first, down to
        leave the sheet `SHEET_WIDTH_LEAST`."""
        handle = self._splitter.handleWidth()
        frame = self.contentsMargins().left() + self.contentsMargins().right()
        wanted = self.left_width() + handle + SHEET_WIDTH + frame
        width = min(wanted, available.width())
        height = min(WINDOW_HEIGHT, available.height())
        room = width - handle - frame
        left = min(self.left_width(), max(room - SHEET_WIDTH_LEAST, room // 2))
        self.resize(width, height)
        self._splitter.setSizes([left, room - left])

    def left_width(self) -> int:
        """The left panel's width at its widest: room for the tab titles on one
        row, and for any casting table with its names beside its columns (a page's
        margins and scroll bar around it), with `TITLE_SLACK` for tab counts
        growing."""
        bar = self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)
        page = widest(NAME_WIDTH) + 2 * PAGE_MARGIN + bar
        return max(self._skills.one_row_width() + TITLE_SLACK, page)

    @property
    def session(self) -> Session:
        """The character being edited."""
        return self._session

    @property
    def skill_tabs(self) -> WrappingTabs:
        """The left-hand tabs: Basics, History, Kingdom Favour, then the skill
        categories (from index 3)."""
        return self._skills

    @property
    def sheet_tabs(self) -> WrappingTabs:
        """The character sheet's tabs, on the right."""
        return self._sheet

    @property
    def side_splitter(self) -> QSplitter:
        """The right-hand side: the character sheet above, the findings below."""
        return self._side

    @property
    def defence(self) -> DefencePage:
        """The sheet's Defence tab."""
        return self._defence

    @property
    def weapons(self) -> WeaponsPage:
        """The sheet's Weapons tab."""
        return self._weapons

    @property
    def spells(self) -> CastingPage:
        """The sheet's Spells tab."""
        return self._spells

    @property
    def miracles(self) -> CastingPage:
        """The sheet's Miracles tab."""
        return self._miracles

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
        section = engine.class_section(session.replay.state.context())
        joined = session.guild_joined_at
        choices = guild_choices(session.replay, engine, joined or 0)
        self._basics.show_basics(
            shown,
            session.character.created,
            session.character.notes,
            session.minimum_cp_earned,
            adjustment_lines(session.replay),
            change_lines(session.replay),
            section,
            choices,
            group_ranks(session.replay, engine),
            companion_view(session.replay, engine),
            reductions_view(session.replay, engine),
        )
        current = self._skills.currentIndex()
        shown_page = self._skills.currentWidget()
        place = shown_page.place() if isinstance(shown_page, SkillPage) else None
        if isinstance(shown_page, SkillPage):
            # Show Basics while the old pages go: taking out the page shown would
            # show the next, and build it (every page, one after another).
            self._skills.setCurrentIndex(0)

        # Basics, History and Kingdom Favour stay
        for index in reversed(range(self._skills.count())):
            page = self._skills.widget(index)
            if isinstance(page, SkillPage):
                self._skills.removeTab(index)  # takes the page out: drop it too
                discard(page)

        if self._skills.count() == 0:
            self._skills.addTab(self._basics_scroll, "Basics")
            self._skills.addTab(self._history, "History")
            self._skills.addTab(self._favour_scroll, "Kingdom Favour")

        race = engine.dataset.race(session.replay.state.race)
        owned = owned_counts(session.replay, engine)
        for offset, category in enumerate(categories(race)):
            chosen = self._chosen.get(category)
            load = partial(skill_tab, session.replay, engine, category, chosen)
            page = SkillPage(category, load)
            page.buy.connect(self._add)
            page.remove.connect(self._remove)
            page.choose.connect(partial(self._choose, category))
            page.add_choice.connect(self._add_choice)
            page.path.connect(self._set_path)
            count = f"  {owned[category]}" if owned[category] else ""
            title = f"{tab_title(category)}{count}"
            self._skills.insertTab(3 + offset, page, title)  # after Basics ... Favour

        self._history.show_history(session.replay)
        self._favour.show_favour(favour_view(session.replay))
        character, replay = session.character, session.replay
        self._defence.set_load(partial(defence_view, character, replay, engine))
        self._weapons.set_load(partial(weapons_view, character, replay, engine))
        for casting_page in (self._spells, self._miracles):
            kind = casting_page.kind
            casting_page.set_load(partial(casting_sheet, replay, engine, kind))

        self._skills.setCurrentIndex(max(0, current))
        new_page = self._skills.currentWidget()
        if place is not None and isinstance(new_page, SkillPage):
            new_page.go_to(place)  # the same scroll position and focused step

        self._show_findings()

    def _show_findings(self) -> None:
        """Show the findings, and what follows them (the title's unsaved mark, Undo
        and Redo): all an approval changes (`refresh` shows the rest)."""
        session = self._session
        engine = session.replayer.engine
        character, replay = session.character, session.replay
        on_items, approved_items = item_rows(character, replay, engine)
        self._findings.show_findings(
            with_items(findings(replay), on_items),
            approvals(replay) + approved_items,
        )
        modified = "*" if session.modified else ""
        self.setWindowTitle(f"{session.character.name}{modified} {DOT} {APP_NAME}")
        usable = not self._dialogs  # a dialog keeps the menus off
        self._undo.setEnabled(usable and session.can_undo)
        self._redo.setEnabled(usable and session.can_redo)

    def _actions(self) -> None:
        """The menus and their shortcuts."""
        self._menu_actions: list[QAction] = []
        file = self.menuBar().addMenu("&File")
        for text, key, slot in (
            (
                f"&New character{ELLIPSIS}",
                QKeySequence.StandardKey.New,
                self.new_character,
            ),
            (f"&Open{ELLIPSIS}", QKeySequence.StandardKey.Open, self._open),
            ("&Save", QKeySequence.StandardKey.Save, self._save),
            (
                f"Save &as{ELLIPSIS}",
                standard_key(QKeySequence.StandardKey.SaveAs, "Ctrl+Shift+S"),
                self._save_as,
            ),
        ):
            action = QAction(text, self)
            action.setShortcut(key)
            action.triggered.connect(slot)
            file.addAction(action)
            self._menu_actions.append(action)

        file.addSeparator()
        quit_action = QAction("&Quit", self)
        quit_action.setShortcut(standard_key(QKeySequence.StandardKey.Quit, "Ctrl+Q"))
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
        for keys, slot in (
            ("F6", partial(self.next_panel, 1)),
            ("Shift+F6", partial(self.next_panel, -1)),
            ("Ctrl+F", self.search_castings),
        ):
            action = QAction(self)
            action.setShortcut(QKeySequence(keys))
            action.triggered.connect(slot)
            self.addAction(action)  # no menu entry: the shortcuts card lists it
            self._menu_actions.append(action)

        help_menu = self.menuBar().addMenu("&Help")
        for text, key, slot in (
            ("&Keyboard shortcuts", "F1", self.show_shortcuts),
            (f"&Licences{ELLIPSIS}", "", self.show_licences),
            (f"&About {APP_NAME}", "", self.show_about),
        ):
            action = QAction(text, self)
            if key:
                action.setShortcut(QKeySequence(key))

            action.triggered.connect(slot)
            help_menu.addAction(action)
            self._menu_actions.append(action)

    def panels(self) -> list[QWidget]:
        """Where F6 moves the focus, in turn: the skill tabs' title, the character
        sheet's, the findings' bar."""
        skills = self._skills.tabButton(self._skills.currentIndex())
        sheet = self._sheet.tabButton(self._sheet.currentIndex())
        return [skills, sheet, self._findings.bar]

    def next_panel(self, by: int) -> None:
        """Move the focus to the next panel (`by` 1) or the one before (-1)."""
        panels = [self._skills, self._sheet, self._findings]
        focused = QApplication.focusWidget()
        here = next(
            (i for i, p in enumerate(panels) if focused and p.isAncestorOf(focused)),
            len(panels) - 1 if by > 0 else 0,
        )
        target = self.panels()[(here + by) % len(panels)]
        target.setFocus(Qt.FocusReason.TabFocusReason)

    def search_castings(self) -> None:
        """Go to the Spells or Miracles tab's search (the one shown, else Spells)."""
        page = self._sheet.currentWidget()
        if not isinstance(page, CastingPage):
            page = self._spells
            self._sheet.setCurrentWidget(page)

        if page.search is not None:
            page.search.setFocus(Qt.FocusReason.ShortcutFocusReason)
            page.search.selectAll()

    def show_shortcuts(self) -> None:
        """The keyboard shortcuts, on a card."""
        self._show_dialog(
            ModalSheet(
                self, "Keyboard shortcuts", shortcuts_card(), ("Close",), "Close"
            )
        )

    def show_licences(self) -> None:
        """Every part of the app with its licence, on a card."""
        self._show_dialog(
            ModalSheet(self, "Licences", licences_card(), ("Close",), "Close")
        )

    def show_about(self) -> None:
        """About the app, on a card."""
        snapshot = self._session.replayer.engine.dataset.rules_snapshot
        card = about_card(snapshot.isoformat())
        self._show_dialog(
            ModalSheet(self, f"About {APP_NAME}", card, ("Close",), "Close")
        )

    def _edit(self, change: object) -> None:
        """Make a change to the session (Undo, Redo), then show the result. Anything
        still being typed (e.g. notes, left for the Edit menu) is sent first: sent
        after, it cleared what Redo could bring back."""
        assert callable(change)
        self._basics.commit()
        change()
        self.refresh()

    def _add(self, events: Sequence[Buy | GrantFree]) -> None:
        """Add events at the end of the timeline."""
        self._session.add(*events)
        self.refresh()

    def _set_cp_earned(self, total: int) -> None:
        """Set the CP earned (the creation's CP: every purchase is re-checked)."""
        if total != self._session.replay.state.cp_total:
            try:
                self._session.set_cp_earned(total)
            except ValueError as refused:  # (the box goes back to the CP earned)
                self._message("CP earned not set", f"{str(refused).capitalize()}.")

            self.refresh()

    def _set_background(self, background: str | None) -> None:
        """Set the background chosen at creation."""
        self._session.set_background(background)
        self.refresh()

    def _set_path(self, path: str | None) -> None:
        """Set the Path followed from creation (the one set already changes
        nothing: a picker sends it again when picked again)."""
        if path == self._session.character.created.path:
            return

        self._session.set_path(path)
        self.refresh()

    def _choose(self, category: str, name: str) -> None:
        """Show another list on a casting tab."""
        self._chosen[category] = name
        self.refresh()

    def _set_guild_rank(self, guild_rank: int) -> None:
        """Set the Guild Rank in the current guild."""
        state = self._session.replay.state
        if state.guild is None or guild_rank == state.guild_rank:
            return

        try:
            self._session.set_guild_rank(guild_rank)
        except ValueError as error:
            self._message("Can't set the Guild Rank", str(error))

        self.refresh()

    def change_guild(self) -> None:
        """Ask for a guild (or none) and its choices, and whether from creation or
        from now on, then join it."""
        joining = self._current_joining()
        classes = list(self._session.replay.state.classes)
        form = GuildForm(self._session.replayer.engine, classes, joining)
        sheet = ModalSheet(self, "Guild", form, ("Join", "Cancel"))

        def join() -> None:
            """Join the guild chosen (or change the current guild's joining)."""
            chosen, when = form.choice()
            if when is JoinWhen.IN_PLACE and chosen is not None:
                self._session.change_joining(chosen)
            else:
                self._session.join_guild(chosen, when is JoinWhen.FROM_CREATION)

            self.refresh()

        sheet.accepted.connect(join)
        self._show_dialog(sheet)

    def _pick(self, choice: GuildChoice, changing: int | None) -> None:
        """Ask for a pick of a guild choice on a card, then make it: in place of
        the pick `changing`, or as a new event at the end."""
        session = self._session
        form = GuildChoiceForm(choice, session.replay.state, session.replayer.engine)
        sheet = ModalSheet(self, choice.label, form, ("Choose", "Cancel"))

        def allow() -> None:
            """Offer Choose only for a complete pick (e.g. with its text typed)."""
            sheet.set_enabled("Choose", form.event_made() is not None)

        form.changed.connect(allow)
        allow()

        def make() -> None:
            """Make the pick chosen."""
            event = form.event_made()
            if event is None:
                return

            if changing is None:
                session.add(event)
            else:
                session.replace(changing, event)

            self.refresh()

        sheet.accepted.connect(make)
        self._show_dialog(sheet)

    def _set_amount(self, choice: GuildChoice, amount: int) -> None:
        """Set a number set at any time anew (a Daily Power Armour): its old
        settings go, and the new one (none for 0) goes at the end of the timeline,
        priced with the stats as they are now."""
        if amount == choice.amount:
            return

        made = MakeChoice(choice=choice.id, value=ChoiceValue(level=amount))
        self._session.remake([p.index for p in choice.picks], made if amount else None)
        self.refresh()

    def _take_rank_step(self, step: RankStep) -> None:
        """Change the guild group title: add the step's promotion or demotion at
        the end of the timeline, or take off the last event it reverses."""
        if step.undoes is not None:
            self._remove([step.undoes])
            return

        self._session.add(step.event)
        self.refresh()

    def _take_companion_step(self, change: CompanionChange) -> None:
        """Change the Fetch / Spirit Guide (e.g. points bought joining the last
        event, or taken off the last ones), as one change."""
        self._session.amend(change.removed, change.replaced, change.added)
        self.refresh()

    def _pick_officer_style(self, choice: str, option: str) -> None:
        """Pick an officer's style (a change of style from now on)."""
        self._session.add(MakeChoice(choice=choice, option=option))
        self.refresh()

    def _remove_event(self, index: int) -> None:
        """Take one event off the timeline (e.g. a guild choice's pick, a CP
        adjustment, a Kingdom Favour adjustment, boon or grant)."""
        self._remove([index])

    def _add_choice(self, row: ChoiceRow) -> None:
        """Ask what to buy a choice row for (an Adept's ability and weapon, a trap
        ...) on a card showing its price, then buy it."""
        session = self._session
        engine = session.replayer.engine

        def price(
            purchase: Purchase,
            siblings: Sequence[Purchase] = (),
            *,
            taking: Taking = Taking.OFFERED,
        ) -> Step:
            """What the purchase would cost now (`offer`)."""
            name = purchase_name(purchase)
            return offer(
                purchase, name, session.replay, engine, siblings, taking=taking
            )

        form = ChoiceForm(row, session.replay.state, engine, price)
        sheet = ModalSheet(self, row.title, form, ("Buy", "Cancel"))

        def allow() -> None:
            """Offer Buy only for a complete purchase that can be bought."""
            sheet.set_enabled("Buy", form.can_buy())

        def buy() -> None:
            """Buy the purchase chosen, or take it free (with a background skill's
            lower levels)."""
            events = form.events_made()
            if events:
                self._add(events)

        form.changed.connect(allow)
        allow()
        sheet.accepted.connect(buy)
        self._show_dialog(sheet)

    def _add_item(self, kind: ItemKind) -> None:
        """Ask for a new inventory item of `kind`, then add it."""
        self._item_card(kind, None)

    def _edit_item(self, index: int) -> None:
        """Ask for changes to inventory item `index`, then make them."""
        item = self._session.character.inventory[index]
        self._item_card(item.kind, index)

    def show_item(self, index: int) -> None:
        """Show an inventory item: its row on its sheet tab (Weapons for a weapon,
        else Defence), scrolled to and flashed."""
        item = self._session.character.inventory[index]
        page = self._weapons if isinstance(item, WeaponItem) else self._defence
        self._sheet.setCurrentWidget(page)
        rows = [f for f in page.findChildren(QFrame) if f.property("item") == index]
        if rows:
            row = rows[0]
            page.ensureWidgetVisible(row)
            # again once laid out: a page just rebuilt (it was hidden after a
            # change) has no positions yet, and puts its old scroll position back
            QTimer.singleShot(0, row, lambda: page.ensureWidgetVisible(row))
            flash(row, "found")

    def _approve_item(self, index: int, check: str) -> None:
        """Approve a warning about an inventory item."""
        self._session.approve_item(index, check)
        self.refresh()

    def _withdraw_item(self, index: int, check: str) -> None:
        """Withdraw a warning's approval on an inventory item."""
        self._session.withdraw_item(index, check)
        self.refresh()

    def _sheet_pages(self) -> list[SheetPage[Any]]:
        """The character sheet's pages."""
        return [self._defence, self._weapons, self._spells, self._miracles]

    def _remove_item(self, index: int) -> None:
        """Take inventory item `index` out (the sheet's picks move with the items
        after it)."""
        self._session.remove_item(index)
        for page in self._sheet_pages():
            page.item_removed(index)

        self.refresh()

    def _item_card(self, kind: ItemKind, index: int | None) -> None:
        """The card for a new item (`index` None) or the one at `index`."""
        inventory = self._session.character.inventory
        item = inventory[index] if index is not None else None
        elsewhere = any(
            isinstance(other, WeaponItem) and other.dedicated
            for place, other in enumerate(inventory)
            if place != index
        )
        engine = self._session.replayer.engine
        form = ItemForm(kind, engine.dataset, item, elsewhere)
        verb = "Add" if item is None else "Save"
        title = f"Add {KIND_NAMES[kind]}" if item is None else f"Edit {item.label()}"
        sheet = ModalSheet(self, title, form, (verb, "Cancel"))

        def allow() -> None:
            """Offer Add / Save only for a complete item the inventory can take,
            saying why not (e.g. a third layer of armour on a location)."""
            made = form.item_made()
            problem = None if made is None else self._session.item_problem(index, made)
            form.show_problem(problem)
            sheet.set_enabled(verb, made is not None and problem is None)

        def keep() -> None:
            """Add the item, or put it in place of the one edited."""
            made = form.item_made()
            if made is None:
                return

            problem = self._session.item_problem(index, made)
            if problem is not None:  # Add / Save is off then: never a crash
                self._message(f"Can't {verb.lower()} the {KIND_NAMES[kind]}", problem)
                return

            if index is None:
                self._session.add_item(made)
            else:
                self._session.replace_item(index, made)

            self.refresh()

        form.changed.connect(allow)
        allow()
        sheet.accepted.connect(keep)
        self._show_dialog(sheet)

    def _current_joining(self) -> GuildJoining | None:
        """The current guild as it was joined (with its subtype and choices)."""
        joined = self._session.guild_joined_at
        if joined is None:
            return None

        event = self._session.character.events[joined]
        if isinstance(event, JoinGuild):
            return GuildJoining(
                **event.model_dump(include={"guild", "subtype", "choices"})
            )

        return self._session.character.created.joins

    def _reorder(self, order: list[int]) -> None:
        """Put the events in a new order (from the History tab)."""
        self._session.reorder(order)
        self.refresh()

    @property
    def favour_page(self) -> FavourPage:
        """The Kingdom Favour tab."""
        return self._favour

    @property
    def history(self) -> HistoryPage:
        """The History tab."""
        return self._history

    def _remove(self, events: list[int]) -> None:
        """Remove these events from the timeline."""
        self._session.remove(events)
        self.refresh()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 (Qt's name)
        """Size the findings once the window is laid out, if they opened before
        (e.g. on a file with a block): the splitter had no height to share then."""
        super().showEvent(event)
        if self._findings.is_open:
            QTimer.singleShot(0, self, lambda: self._findings_opened(True))

    def _findings_opened(self, open_: bool) -> None:
        """Give the opened findings the height they last had; closed, they take
        only their bar's (the splitter doesn't shrink them by itself). Before the
        window is shown, its first showing does it (`showEvent`)."""
        if not self.isVisible():
            return

        total = sum(self._side.sizes())
        if open_:
            height = min(self._findings_height, total - SHEET_LEAST)
        else:
            height = self._findings.maximumHeight()

        self._side.setSizes([total - height, height])

    def _findings_moved(self) -> None:
        """Remember the height the open findings were dragged to."""
        if self._findings.is_open:
            self._findings_height = self._side.sizes()[1]

    def _approve(self, indexes: list[int], check: str) -> None:
        """Approve a warning on events (only the findings, History's counts and the
        summary change: the pages aren't rebuilt)."""
        self._session.approve(indexes, check)
        self._approval_shown()

    def _withdraw(self, indexes: list[int], check: str) -> None:
        """Withdraw a warning's approval on events."""
        self._session.withdraw(indexes, check)
        self._approval_shown()

    def _approval_shown(self) -> None:
        """Show what an approval on events changes: the summary, History's counts
        and the findings (an approval changes no price, step or sheet value; the
        whole window was rebuilt for it)."""
        session = self._session
        engine = session.replayer.engine
        self._summary.show_summary(
            summary(session.character.name, session.replay, engine)
        )
        self._history.show_history(session.replay)
        self._show_findings()

    def show_event(self, index: int) -> None:
        """Show what an event bought: its step on its tab (the creation and other
        events: the Basics tab; a purchase no tab offers yet: say so)."""
        event = self._session.character.events[index]
        if isinstance(event, AdjustFavour | SpendFavour | GainHeroAbility):
            self._skills.setCurrentWidget(self._favour_scroll)
            return

        if not isinstance(event, Buy | GrantFree):
            self._skills.setCurrentIndex(0)
            return

        self.show_purchase(event.purchase)

    def _show_casting(self, purchase: CastingPurchase) -> None:
        """Show a casting from the sheet (Spells, Miracles) on its skill tab, as it
        was bought (with the list it's priced under: a guild list's step is shown
        under that one)."""
        self.show_purchase(purchase)

    def show_purchase(self, purchase: Purchase) -> None:
        """Show a purchase's step on its tab (its list first, for a casting), or
        say no tab offers it yet."""
        engine = self._session.replayer.engine
        place = casting_place(purchase, self._session.replay, engine)
        if place is not None:  # show its list on its casting tab first
            category, listed = place
            self._chosen[category] = listed
            self.refresh()

        for tab in range(1, self._skills.count()):
            page = self._skills.widget(tab)
            if isinstance(page, SkillPage) and page.can_reveal(purchase):
                self._skills.setCurrentIndex(tab)
                page.reveal(purchase)
                return

        name = purchase_name(purchase)
        self.statusBar().showMessage(f"{name} isn't on a tab yet.", 5000)

    def _take_free(self, index: int) -> None:
        """Make bought event `index` one of its guild's free skills, or say why it
        can't be."""
        refused = self._session.take_free(index)
        if refused is not None:
            self.statusBar().showMessage(f"Not taken free: {refused}.", 8000)
            return

        self.refresh()

    def _ask_cp_adjustment(self) -> None:
        """Ask for CP agreed with the Character Ref (R1): how many, whether they
        count towards Rank (not unless the Ref says so, R214), and why; then add
        them."""
        cp = QSpinBox()
        cp.setAccessibleName("CP")
        cp.setRange(-MOST_CP, MOST_CP)  # (from 0: Enter adds nothing unchosen)
        earned = self._session.replay.state.cp_total
        towards = QCheckBox("Counts towards Rank (only if the Character Ref says so)")
        why = QLineEdit()
        why.setAccessibleName("Why")
        why.setPlaceholderText("e.g. +7 Destiny, from the Midsummer game")
        form = QWidget()
        layout = QFormLayout(form)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addRow("CP (+ given, - taken)", cp)
        layout.addRow(towards)
        layout.addRow("Why", why)
        form.setFocusProxy(cp)
        sheet = ModalSheet(self, "Adjust CP", form, ("Add", "Cancel"))

        def allow() -> None:
            """Offer Add for a change (not 0) that leaves CP earned 0 or more (a
            negative Rank, else)."""
            below = towards.isChecked() and earned + cp.value() < 0
            sheet.set_enabled("Add", cp.value() != 0 and not below)

        cp.valueChanged.connect(allow)
        towards.toggled.connect(allow)
        allow()

        def keep() -> None:
            """Add the adjustment."""
            if cp.value():
                note = why.text().strip() or None
                made = Adjustment(
                    cp=cp.value(), counts_for_rank=towards.isChecked(), note=note
                )
                self._session.add(made)
                self.refresh()

        sheet.accepted.connect(keep)
        self._show_dialog(sheet)

    def _ask_stat_change(self) -> None:
        """Ask for a lasting change to Death Threshold or maximum Life: why (a
        resurrection, a Talisman / Holy Symbol after the second, Soul Rip or Steal:
        Death Threshold -1, which can be changed), which stat, by how much, and a
        note; then record it. Summon Undead Servant's are taken with the purchase."""
        reasons = [r for r in ChangeReason if r is not ChangeReason.UNDEAD_SERVANT]
        reason = QComboBox()
        reason.setAccessibleName("Reason")
        reason.addItems([capitalised(REASON_NAMES[r]) for r in reasons])
        reason.setCurrentIndex(-1)  # (chosen: Enter records nothing unchosen)
        reason.setPlaceholderText("Choose why")
        stats: list[LastingStat] = [Stat.DEATH_THRESHOLD, Stat.LIFE]
        stat = QComboBox()
        stat.setAccessibleName("Stat")
        stat.addItems([capitalised(LASTING_STAT_NAMES[s]) for s in stats])
        amount = QSpinBox()
        amount.setAccessibleName("By")
        amount.setRange(-MOST_CHANGE, MOST_CHANGE)
        why = QLineEdit()
        why.setAccessibleName("Why")
        why.setPlaceholderText("e.g. raised by the Temple of Life at the spring game")
        form = QWidget()
        layout = QFormLayout(form)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addRow("Reason", reason)
        layout.addRow("Stat", stat)
        layout.addRow("By (+ or -)", amount)
        layout.addRow("Note", why)
        form.setFocusProxy(reason)
        sheet = ModalSheet(self, "Record a lasting change", form, ("Add", "Cancel"))

        def allow() -> None:
            """Offer Add once a reason is chosen and the change isn't 0."""
            sheet.set_enabled("Add", reason.currentIndex() >= 0 and amount.value() != 0)

        def picked(at: int) -> None:
            """A reason other than "other" changes Death Threshold. A resurrection or
            a Talisman / Holy Symbol after the second is -1 (filled in while no
            amount is set); Soul Rip or Steal vary (a Steal may gain)."""
            if 0 <= at < len(reasons) and reasons[at] is not ChangeReason.OTHER:
                stat.setCurrentIndex(stats.index(Stat.DEATH_THRESHOLD))
                if reasons[at] in MINUS_ONE and amount.value() == 0:
                    amount.setValue(-1)

            allow()

        def changed(value: int) -> None:
            """The amount changed: Add is offered unless it's 0."""
            allow()

        reason.currentIndexChanged.connect(picked)
        amount.valueChanged.connect(changed)
        allow()

        def keep() -> None:
            """Record the change."""
            at = reason.currentIndex()
            if at >= 0 and amount.value():
                made = ChangeStat(
                    stat=stats[stat.currentIndex()],
                    amount=amount.value(),
                    reason=reasons[at],
                    note=why.text().strip() or None,
                )
                self._session.add(made)
                self.refresh()

        sheet.accepted.connect(keep)
        self._show_dialog(sheet)

    def _ask_adjustment(self) -> None:
        """Ask for Kingdom Favour given or withheld, and why (R133), then add it."""
        amount = QSpinBox()
        amount.setAccessibleName("Kingdom Favour")
        amount.setRange(-MOST_FAVOUR, MOST_FAVOUR)
        amount.setValue(1)
        why = QLineEdit()
        why.setAccessibleName("Why")
        why.setPlaceholderText("e.g. defending the West Gate; a point delayed")
        form = QWidget()
        layout = QFormLayout(form)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addRow("Kingdom Favour (+ given, - withheld)", amount)
        layout.addRow("Why", why)
        form.setFocusProxy(amount)
        sheet = ModalSheet(self, "Adjust Kingdom Favour", form, ("Add", "Cancel"))

        def allow(value: int) -> None:
            """Offer Add for a change (not 0)."""
            sheet.set_enabled("Add", value != 0)

        amount.valueChanged.connect(allow)

        def keep() -> None:
            """Add the adjustment."""
            if amount.value():
                note = why.text().strip() or None
                self._session.add(AdjustFavour(amount=amount.value(), note=note))
                self.refresh()

        sheet.accepted.connect(keep)
        self._show_dialog(sheet)

    def _ask_boon(self) -> None:
        """Ask for a boon to spend Kingdom Favour on, showing what it would cost
        and any blocks or warnings (the timeline replayed with it), then spend."""
        session = self._session
        engine = session.replayer.engine
        shown = favour_view(session.replay)
        boons = BoonForm(session.replay, engine, shown.influences)
        said = QLabel()
        said.setObjectName("muted")
        said.setWordWrap(True)
        said.setTextFormat(Qt.TextFormat.PlainText)  # (names typed: not markup)
        said.setAccessibleName("What it would do")
        form = QWidget()
        layout = QVBoxLayout(form)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(boons)
        layout.addWidget(said)
        form.setFocusProxy(boons)
        form.setMinimumWidth(480)
        sheet = ModalSheet(
            self,
            "Spend Kingdom Favour",
            form,
            ("Spend", "Cancel"),
            allow=lambda label: label != "Spend" or ready(),
        )

        def show() -> BoonPreview | None:
            """Say what the boon would do, and offer Spend unless it's blocked or
            incomplete; what was said (None: no boon yet)."""
            later.stop()
            boon = boons.boon()
            if boon is None:
                said.setText("")
                sheet.set_enabled("Spend", False)
                return None

            event = SpendFavour(boon=boon)
            result = preview(session.replayer, session.character, event)
            told = boon_preview(result, boon_favour(boon), shown.balance)
            said.setText("\n".join(told.lines))
            sheet.set_enabled("Spend", not told.blocked)
            return told

        def ready() -> bool:
            """Whether Spend may close the card: the boon previewed now if it
            changed since (e.g. Enter pressed as typing stops), and complete and not
            blocked; if not, the card stays open, saying why."""
            told = show() if later.isActive() else None
            return boons.boon() is not None and (told is None or not told.blocked)

        def spend() -> None:
            """Spend the Favour on the boon (`ready` has checked it)."""
            boon = boons.boon()
            if boon is not None:
                session.add(SpendFavour(boon=boon))
                self.refresh()

        def pending() -> None:
            """A change: previewed once typing pauses. Spend is offered meanwhile
            (e.g. Enter right after typing): it previews first, and says why if the
            boon can't be spent."""
            sheet.set_enabled("Spend", True)
            later.start()

        later = QTimer(sheet)  # one replay once typing pauses, not one a key
        later.setSingleShot(True)
        later.setInterval(PREVIEW_PAUSE_MS)
        later.timeout.connect(show)
        sheet.closed.connect(later.stop)  # (no replay for a card gone)
        boons.changed.connect(pending)
        show()
        sheet.accepted.connect(spend)
        self._show_dialog(sheet)

    def _ask_grant(self) -> None:
        """Ask for a Hero Ability a GM granted (not bought with Favour), then add
        it."""
        hero = HeroForm(self._session.replayer.engine)
        why = QLineEdit()
        why.setAccessibleName("Why")
        why.setPlaceholderText("e.g. the Baron's grant, at the Midsummer game")
        form = QWidget()
        layout = QVBoxLayout(form)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(hero)
        reason = QFormLayout()
        reason.addRow("Why", why)
        layout.addLayout(reason)
        form.setFocusProxy(hero)
        sheet = ModalSheet(self, "Hero Ability from a GM", form, ("Add", "Cancel"))
        hero.changed.connect(
            lambda: sheet.set_enabled("Add", hero.ability() is not None)
        )
        sheet.set_enabled("Add", hero.ability() is not None)

        def keep() -> None:
            """Add the grant."""
            ability = hero.ability()
            if ability is not None:
                note = why.text().strip() or None
                self._session.add(GainHeroAbility(ability=ability, note=note))
                self.refresh()

        sheet.accepted.connect(keep)
        self._show_dialog(sheet)

    def _ask_reduction(self, guild_rank: int) -> None:
        """Ask which School / Sect the surcharge reduction of `guild_rank` went to,
        then take it there (R251)."""
        engine = self._session.replayer.engine
        shown = reductions_view(self._session.replay, engine)
        if shown is None:
            return

        row = next((r for r in shown.rows if r.guild_rank == guild_rank), None)
        if row is None:  # e.g. Guild Rank lowered since the button was shown
            return

        if not row.lists:
            self._message(
                "Nothing to reduce",
                f"No {shown.kind} learnt from has a surcharge to reduce.",
            )
            return

        box = QComboBox()
        box.setAccessibleName(shown.kind)
        box.addItems(row.lists)
        if row.taken:
            box.setCurrentText(row.taken)

        form = QWidget()
        layout = QFormLayout(form)
        layout.setContentsMargins(0, 0, 0, 0)
        note = QLabel(
            f"A {shown.kind} you had learnt from, in play, by Guild Rank "
            f"{guild_rank} (the app can't tell when: that's your word). Its "
            "surcharge goes down by 1 for purchases after the reduction."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addRow(note)
        layout.addRow(shown.kind, box)
        form.setFocusProxy(box)
        sheet = ModalSheet(
            self, f"Guild Rank {guild_rank} reduction", form, ("Save", "Cancel")
        )

        def keep() -> None:
            """Take the reduction for the list picked."""
            self._session.set_reduction(guild_rank, box.currentText())
            self.refresh()

        sheet.accepted.connect(keep)
        self._show_dialog(sheet)

    def _remove_reduction(self, guild_rank: int) -> None:
        """Take the surcharge reduction of `guild_rank` off."""
        self._session.set_reduction(guild_rank, None)
        self.refresh()

    def _ask_title_name(self) -> None:
        """Ask for the name taken in the guild title (a Druid's tree), then take it:
        it's chosen once (R250), so a name taken already is corrected in place."""
        state = self._session.replay.state
        named = state.guild.title_name if state.guild else None
        field = QLineEdit(named or "")
        field.setAccessibleName("Name in title")
        field.setPlaceholderText("e.g. Oak, for Oak Druid (blank: no name)")
        field.setMinimumWidth(360)
        title = "Change the name in the title" if named else "Name in the title"
        sheet = ModalSheet(self, title, field, ("Save", "Cancel"))

        def keep() -> None:
            """Take the name written."""
            self._session.set_title_name(field.text())
            self.refresh()

        sheet.accepted.connect(keep)
        self._show_dialog(sheet)

    def _pay_servant(self, index: int, in_threshold: bool) -> None:
        """Pay one Summon Undead Servant level in Death Threshold or Life (R131),
        from History."""
        self._pay_servants([index], in_threshold)

    def _pay_servants(self, indexes: list[int], in_threshold: bool) -> None:
        """Pay Summon Undead Servant levels (one, or a lot's from Basics) in Death
        Threshold or Life (R131, R254, R255)."""
        self._session.set_servant_payment(indexes, in_threshold)
        self._history.keep_selected(indexes[0])
        self.refresh()

    def _ask_agreed_cost(self, index: int) -> None:
        """Ask for the cost agreed with the Character Ref for purchase `index`
        instead of the rules' price (R1, e.g. half cost from a Baron), and why; or
        go back to the rules' price."""
        event = self._session.character.events[index]
        if not isinstance(event, Buy):
            return

        rules = self._session.rules_price(index)
        cost = QSpinBox()
        cost.setAccessibleName("Agreed cost")
        cost.setRange(0, MOST_CP)
        cost.setSuffix(" CP")
        cost.setValue(event.cost_override if event.cost_override is not None else rules)
        why = QLineEdit(event.note or "")
        why.setAccessibleName("Why")
        why.setPlaceholderText("e.g. half cost, from the Baron")
        form = QWidget()
        layout = QFormLayout(form)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addRow(
            muted_label(
                f"By the rules, it costs {rules} CP here. Use the rules' price keeps "
                "the note as written in Why (clear it to drop it)."
            )
        )
        layout.addRow("Agreed cost", cost)
        layout.addRow("Why", why)
        form.setFocusProxy(cost)
        title = f"Agreed cost: {purchase_name(event.purchase)}"
        buttons = ("Save", RULES_PRICE, "Cancel")
        sheet = ModalSheet(self, title, form, buttons)
        sheet.set_enabled(RULES_PRICE, event.cost_override is not None)

        def answered(label: str) -> None:
            """Set the agreed cost, or go back to the rules' price. Saving the rules'
            price with none agreed yet agrees nothing (e.g. Enter as the card
            opens); an agreed cost kept as it was stays agreed (the rules' price may
            have come to equal it)."""
            if label == "Save":
                none_yet = event.cost_override is None and cost.value() == rules
                agreed = None if none_yet else cost.value()
                self._session.set_agreed_cost(index, agreed, why.text())
            elif label == RULES_PRICE:
                self._session.set_agreed_cost(index, None, why.text())
            else:
                return

            self._history.keep_selected(index)  # (rows may merge or split)
            self.refresh()

        sheet.answered.connect(answered)
        self._show_dialog(sheet)

    def _edit_note(self, indexes: list[int]) -> None:
        """Ask for the note on these events (a History row's), then set it."""
        field = QLineEdit(self._session.character.events[indexes[0]].note or "")
        field.setAccessibleName("Note")
        field.setPlaceholderText("Why it happened (blank: no note)")
        field.setMinimumWidth(420)
        sheet = ModalSheet(self, "Note", field, ("Save", "Cancel"))

        def keep() -> None:
            """Set the note written (not the text kept for the CP earned since
            joining: say so)."""
            try:
                self._session.set_note(indexes, field.text())
            except ValueError as refused:
                self._message("Note not set", f"{str(refused).capitalize()}.")
                return

            self._history.keep_selected(indexes[0])
            self.refresh()

        sheet.accepted.connect(keep)
        self._show_dialog(sheet)

    def _set_notes(self, notes: str | None) -> None:
        """Change the character's notes: only the title's unsaved mark and Undo /
        Redo follow, not the pages (a rebuild under a click leaving the notes box,
        e.g. on a guild choice's button, lost the click)."""
        self._session.set_notes(notes)
        self._show_findings()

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
        """The dialog open over the window (the one on top), if any."""
        return self._dialogs[-1] if self._dialogs else None

    def _show_dialog(self, sheet: ModalSheet) -> None:
        """A dialog is open over the window: the menus can't be used until it
        closes (and any under it)."""
        self._dialogs.append(sheet)
        self._use_menus(False)
        sheet.closed.connect(partial(self._dialog_closed, sheet))

    def _message(self, title: str, text: str) -> None:
        """Tell the user something, on a card over the window."""
        self._show_dialog(message(self, title, text))

    def _dialog_closed(self, sheet: ModalSheet) -> None:
        """A dialog has closed: the menus work again, unless another is open."""
        self._dialogs.remove(sheet)
        if not self._dialogs:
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
        """Save to a file the user chooses. The picker adds ".yaml" to a name typed
        without it before asking whether to replace a file of that name; one that
        doesn't add it doesn't ask either, so the file isn't replaced unasked."""
        self._basics.commit()
        dialog = save_dialog(self, f"{self._session.character.name}.yaml")
        chosen = Path(dialog.selectedFiles()[0]) if dialog.exec() else None
        dialog.deleteLater()
        if chosen is None:
            return False

        path = with_extension(chosen)
        if path != chosen and path.exists():
            message = f"{path.name} exists already: pick it to replace it."
            self._message("Not saved", message)
            return False

        return self.save_to(path)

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
        self._chosen = {}
        self._skills.setCurrentIndex(0)
        self._basics.reset()
        for page in self._sheet_pages():
            page.reset()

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
        if self.dialog is not None:
            self.dialog.flash()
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
            f"<b style='font-size:16pt'>{escape(shown.name)}</b>"
            f" &nbsp; {shown.race} {classes}, {guild}"
        )
        left = (
            f"{shown.cp_left} unspent"
            if shown.cp_left >= 0
            else f"<span style='color:#c0392b'>{-shown.cp_left} over</span>"
        )
        sign = "-" if shown.cp_bonus < 0 else "+"  # (a negative adjustment: "- 2")
        bonus = f" {sign} {abs(shown.cp_bonus)} bonus" if shown.cp_bonus else ""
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


def standard_key(
    key: QKeySequence.StandardKey, fallback: str
) -> QKeySequence.StandardKey | QKeySequence:
    """The platform's key for an action, or `fallback` where it has none (Qt gives
    Windows no Save as or Quit key), so the keys the shortcuts card lists work."""
    return key if QKeySequence.keyBindings(key) else QKeySequence(fallback)


def save_dialog(parent: QWidget, suggested: str) -> QFileDialog:
    """The file picker for Save as: it adds ".yaml" to a name typed without one
    before it asks whether to replace a file of that name (".yaml" added after it
    had looked replaced "wren.yaml" unasked)."""
    dialog = QFileDialog(parent, "Save the character", suggested, FILE_FILTER)
    dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
    dialog.setDefaultSuffix("yaml")
    return dialog


def with_extension(path: Path) -> Path:
    """A file to save to, with ".yaml" added if it has no extension (e.g. "wren"),
    so that Open lists it."""
    return path if path.suffix else path.with_suffix(".yaml")


def run_window(replayer: Replayer, path: Path | None = None) -> MainWindow:
    """A window for the character in `path`, or a new Human Warrior, sized for
    its screen (`MainWindow.fit_to`)."""
    window = MainWindow(Session.new(replayer, "New character", "Human", ["Warrior"]))
    screen = window.screen()
    window.fit_to(screen.availableGeometry())
    if path is not None:
        window.open_file(path)

    return window
