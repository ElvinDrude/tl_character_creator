"""The main window: clicking steps buys and removes them, the findings open on a
block, undo, earning CP."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QRect, Qt
from PySide6.QtGui import QAction, QFocusEvent, QFont, QFontMetrics, QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QPushButton,
    QScrollArea,
)

from tests.helpers import skill
from tl_character_creator.character import Buy, EarnCP, GuildJoining, Replayer
from tl_character_creator.character.checks import GuildFree
from tl_character_creator.character.state import purchase_name
from tl_character_creator.engine import Severity, SkillPurchase
from tl_character_creator.gui import window as window_module
from tl_character_creator.gui.catalogue import (
    Ladder,
    SkillTab,
    Step,
    StepStatus,
    tab_title,
)
from tl_character_creator.gui.glyphs import DASH
from tl_character_creator.gui.level_grid import LevelGrid, Mode
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.skill_page import SkillPage
from tl_character_creator.gui.step_button import PAD_X, PAD_Y, TAG_RISE, StepButton
from tl_character_creator.gui.window import (
    SHEET_WIDTH,
    SHEET_WIDTH_LEAST,
    MainWindow,
    save_dialog,
    standard_key,
    with_extension,
)

from .widgets import named_button, skill_page, step_button


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a new Human Warrior with 50 CP more to spend."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(EarnCP(cp=50))
    return MainWindow(session)


def test_the_tabs_are_basics_then_the_race_categories(window: MainWindow):
    """Basics, History and Kingdom Favour first (History was hidden behind the tab
    bar's scroll arrows at the end; design review), then one tab per category of the
    race's table (Religious titled Miracles)."""
    race = window.session.replayer.engine.dataset.race("Human")
    categories = list(dict.fromkeys(row.category for row in race.skills))
    tabs = window.skill_tabs
    titles = [tabs.tabText(i).split("  ")[0] for i in range(tabs.count())]
    assert titles == [
        "Basics",
        "History",
        "Kingdom Favour",
        *map(tab_title, categories),
    ]
    assert "Miracles" in titles


def test_clicking_steps_buys_and_removes_them(window: MainWindow):
    """Choosing Dagger Specialisation buys Proficiency too; choosing Proficiency
    again removes both."""
    step_button(window, "Dagger Specialisation").click()
    events = window.session.character.events
    bought = [purchase_name(e.purchase) for e in events if isinstance(e, Buy)]
    assert bought == ["Dagger Proficiency", "Dagger Specialisation"]
    assert step_button(window, "Dagger Proficiency").property("status") == "owned"
    step_button(window, "Dagger Proficiency").click()
    assert not any(isinstance(e, Buy) for e in window.session.character.events)
    assert window.windowTitle().startswith("Wren*")


def test_undo_takes_back_the_last_change(window: MainWindow):
    """Edit > Undo removes the purchase just made."""
    step_button(window, "Ambidexterity").click()
    assert window.session.replay.state.cp_spent == 10
    window.undo_action.trigger()
    assert window.session.replay.state.cp_spent == 0


def test_the_findings_open_when_a_block_appears(window: MainWindow):
    """A block (here a step bought without the one below it) opens the list."""
    panel = window.findings_panel
    assert not panel.is_open
    window.session.add(skill("Dagger Specialisation"))
    window.refresh()
    assert panel.is_open


def test_setting_cp_earned_in_basics_clears_an_overspend(window: MainWindow):
    """The Basics page's CP earned sets the creation's CP, so an overspend clears."""
    step_button(window, "Triple Strength").click()  # 20 + 30 + 45 of 70 CP
    assert window.findings_panel.severities() == [Severity.WARNING]
    window.basics.cp_earned.emit(100)
    assert window.session.replay.state.cp_total == 100
    assert window.findings_panel.severities() == []


def test_stat_buttons_buy_and_remove_several_points(window: MainWindow):
    """Enhance Life's +3 buys three points; its -3 is enabled once there are three to
    remove, and removes them."""
    less = step_button(window, "Enhance Life: 3 less")
    assert not less.isEnabled()
    step_button(window, "Enhance Life: 3 more").click()
    events = window.session.character.events
    assert sum(isinstance(e, Buy) for e in events) == 3
    step_button(window, "Enhance Life: 3 less").click()
    assert not any(isinstance(e, Buy) for e in window.session.character.events)


def test_mana_is_bought_in_ones_fives_and_tens(window: MainWindow):
    """Enhance Mana has +1, +5 and +10 buttons."""
    for count in (1, 5, 10):
        assert step_button(window, f"Enhance Mana: {count} more").isEnabled()


def test_old_skill_pages_are_removed_on_refresh(window: MainWindow):
    """Each change rebuilds the skill pages: the old ones are removed, not left
    behind the tabs (where one was drawn over the Basics page)."""
    pages = len(window.findChildren(SkillPage))
    step_button(window, "Ambidexterity").click()
    step_button(window, "Set Broken Bone").click()
    assert len(window.findChildren(SkillPage)) == pages


def save_action(window: MainWindow) -> QAction:
    """File > Save."""
    return next(a for a in window.findChildren(QAction) if a.text() == "&Save")


def test_a_name_being_typed_is_saved(window: MainWindow, tmp_path: Path):
    """Save takes in a name still being typed (no Enter yet)."""
    path = tmp_path / "wren.yaml"
    window.session.save(path)
    window.basics.name_edit.setText("Robin")
    save_action(window).trigger()
    assert "name: Robin" in path.read_text(encoding="utf-8")


def test_closing_takes_in_a_name_being_typed(window: MainWindow, tmp_path: Path):
    """A name typed but not entered is a change: closing a saved character asks
    about it."""
    window.session.save(tmp_path / "wren.yaml")
    window.show()
    window.basics.name_edit.setText("Robin")
    assert not window.close()
    assert window.dialog is not None
    assert window.dialog.title == "Unsaved changes"


def test_the_name_field_follows_undo_while_focused(window: MainWindow):
    """After renaming and undoing (the field still focused), it shows the name the
    character has; a blank name puts the old one back."""
    window.show()
    assert QTest.qWaitForWindowActive(window)
    name = window.basics.name_edit
    name.setFocus()
    name.setText("Robin")
    name.editingFinished.emit()
    assert window.session.character.name == "Robin"
    window.undo_action.trigger()
    assert name.hasFocus()
    assert name.text() == "Wren"
    name.setText("  ")
    name.editingFinished.emit()
    assert name.text() == "Wren"


def test_basics_shows_and_edits_the_characters_notes(qapp: object, replayer: Replayer):
    """A character's notes (e.g. in every golden save) show in Basics; notes typed
    are kept when the box loses the focus, or on saving while it has it (`commit`);
    Undo puts the old ones back in the box."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_notes("From the paper sheet.")
    window = MainWindow(session)
    window.show()
    assert QTest.qWaitForWindowActive(window)
    notes = window.basics.notes_edit
    assert notes.toPlainText() == "From the paper sheet."
    notes.setFocus()
    notes.setPlainText("From the paper sheet.\nGuild rank not stated.")
    window.basics.name_edit.setFocus()
    assert window.session.character.notes == (
        "From the paper sheet.\nGuild rank not stated."
    )
    window.undo_action.trigger()
    assert notes.toPlainText() == "From the paper sheet."
    notes.setFocus()
    notes.setPlainText("Typed, not yet left.")
    window.basics.commit()
    assert window.session.character.notes == "Typed, not yet left."


def test_notes_left_alone_change_nothing(qapp: object, replayer: Replayer):
    """A character whose notes end in a newline (as every golden save's do) isn't
    changed by sending the notes untouched (e.g. on closing the window)."""
    created = Session.new(replayer, "Wren", "Human", ["Warrior"]).character
    loaded = created.model_copy(update={"notes": "Line one.\nLine two.\n"})
    window = MainWindow(Session(replayer, loaded))
    window.basics.commit()
    assert not window.session.modified
    assert not window.session.can_undo


def test_notes_are_kept_while_typing_goes_on_elsewhere(window: MainWindow):
    """Losing the focus to a menu or another window (e.g. Alt-Tab to a paper
    sheet) sends nothing, so a new line being typed stays; leaving for another part
    of the window sends the notes without rebuilding the page (a button clicked to
    leave the box was rebuilt under the click, which was lost)."""
    window.show()
    assert QTest.qWaitForWindowActive(window)
    notes = window.basics.notes_edit
    notes.setFocus()
    notes.setPlainText("Line one\n")
    for reason in (
        Qt.FocusReason.PopupFocusReason,
        Qt.FocusReason.ActiveWindowFocusReason,
    ):
        QApplication.sendEvent(notes, QFocusEvent(QEvent.Type.FocusOut, reason))
        assert window.session.character.notes is None
        assert notes.toPlainText() == "Line one\n"

    window.session.join_guild(GuildJoining(guild="Guards"), from_creation=True)
    window.refresh()
    promote = named_button(window.basics, "Promote to Lance Corporal")
    QApplication.sendEvent(
        notes, QFocusEvent(QEvent.Type.FocusOut, Qt.FocusReason.MouseFocusReason)
    )
    assert window.session.character.notes == "Line one"
    assert notes.toPlainText() == "Line one\n"
    assert window.basics.isAncestorOf(promote)  # not rebuilt: a click goes through


def test_notes_being_typed_survive_a_refresh(qapp: object, replayer: Replayer):
    """Notes loaded with a trailing newline (e.g. a golden save's): a refresh while
    more is being typed in the box leaves the typing alone (it put the saved notes
    back, and the typing was lost). Tab moves on rather than typing a tab."""
    created = Session.new(replayer, "Wren", "Human", ["Warrior"]).character
    loaded = created.model_copy(update={"notes": "From the paper sheet.\n"})
    window = MainWindow(Session(replayer, loaded))
    window.show()
    assert QTest.qWaitForWindowActive(window)
    notes = window.basics.notes_edit
    notes.setFocus()
    notes.setPlainText("From the paper sheet.\nMore, being typed")
    window.refresh()
    assert notes.toPlainText() == "From the paper sheet.\nMore, being typed"
    assert notes.tabChangesFocus()


def test_undo_from_the_menu_sends_the_notes_first(window: MainWindow):
    """Undo picked from the menu while notes are being typed (the box loses the
    focus to the menu, which sends nothing) sends them first, so Undo takes them
    back and Redo can bring them again (sent after, they cleared the redo)."""
    window.show()
    assert QTest.qWaitForWindowActive(window)
    step_button(window, "Ambidexterity").click()
    notes = window.basics.notes_edit
    notes.setFocus()
    notes.setPlainText("Typed before Undo")
    window.undo_action.trigger()
    assert window.session.character.notes is None
    assert len(window.session.character.events) == 3  # the purchase stays
    assert window.session.can_redo
    window.session.redo()
    assert window.session.character.notes == "Typed before Undo"


def test_a_page_keeps_its_place_after_a_click(window: MainWindow):
    """Buying near the bottom of a long tab keeps it scrolled where it was, with
    the step clicked still focused."""
    window.resize(900, 420)
    window.show()
    assert QTest.qWaitForWindowActive(window)
    window.skill_tabs.setCurrentIndex(3)  # Weapons and Shields
    page = window.skill_tabs.currentWidget()
    assert isinstance(page, SkillPage)
    QApplication.processEvents()
    page.verticalScrollBar().setValue(300)
    button = step_button(window, "Large Shield Proficiency")
    button.setFocus()
    button.click()
    QApplication.processEvents()
    page = window.skill_tabs.currentWidget()
    assert isinstance(page, SkillPage)
    assert page.verticalScrollBar().value() == 300
    focused = QApplication.focusWidget()
    assert focused is not None
    assert focused.accessibleName() == "Large Shield Proficiency"


def test_the_step_bought_keeps_the_focus_not_its_namesake(window: MainWindow):
    """Space on 1H Blunt Proficiency leaves 1H Blunt's step focused, so a second
    Space removes it again (the focus went to 1H Sharp's step, of the same name,
    and the second Space bought that one)."""
    window.show()
    assert QTest.qWaitForWindowActive(window)
    window.skill_tabs.setCurrentIndex(3)  # Weapons and Shields
    blunt = step_button(window, "1H Weapon Proficiency (1H Blunt)")
    blunt.setFocus()
    QTest.keyClick(blunt, Qt.Key.Key_Space)
    focused = QApplication.focusWidget()
    assert focused is not None
    assert focused.accessibleName() == "1H Weapon Proficiency (1H Blunt)"
    QTest.keyClick(focused, Qt.Key.Key_Space)
    assert not any(isinstance(e, Buy) for e in window.session.character.events)


def test_findings_opened_before_the_window_is_shown_get_their_height(
    qapp: object, replayer: Replayer
):
    """A character with a block opens the findings as the window is made: once
    shown, they have their usual height (they had what was left of no height,
    about 91 px)."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(skill("Dagger Specialisation"))  # no Proficiency: a block
    window = MainWindow(session)
    assert window.findings_panel.is_open
    window.resize(1400, 900)
    window.show()
    assert QTest.qWaitForWindowExposed(window)
    QApplication.processEvents()
    assert window.side_splitter.sizes()[1] == 240


def test_the_basics_page_is_kept_across_refreshes(window: MainWindow):
    """Basics isn't taken out and put back (which dropped its focus); it scrolls
    (its notes and long sections made the window too tall for a small screen)."""
    window.show()
    assert QTest.qWaitForWindowActive(window)
    earned = window.basics.cp_earned_edit
    earned.setFocus()
    window.basics.cp_earned.emit(90)
    tab = window.skill_tabs.widget(0)
    assert isinstance(tab, QScrollArea) and tab.widget() is window.basics
    assert earned.hasFocus()


def test_saving_adds_the_yaml_extension():
    """A name typed without an extension gets ".yaml", so Open lists it."""
    assert with_extension(Path("wren")) == Path("wren.yaml")
    assert with_extension(Path("wren.yml")) == Path("wren.yml")


def test_a_platform_without_a_key_gets_the_listed_one(
    qapp: object, monkeypatch: pytest.MonkeyPatch
):
    """Where Qt's table gives a platform no Save as key (Windows), Save as still
    has Ctrl+Shift+S, as the shortcuts card says (it had none)."""

    def no_keys(key: QKeySequence.StandardKey) -> list[QKeySequence]:
        """No key for any action, as for Save as on Windows."""
        return []

    monkeypatch.setattr(QKeySequence, "keyBindings", no_keys)
    key = standard_key(QKeySequence.StandardKey.SaveAs, "Ctrl+Shift+S")
    assert key == QKeySequence("Ctrl+Shift+S")


def test_the_save_picker_adds_yaml_before_asking_to_replace(window: MainWindow):
    """Save as's picker adds ".yaml" itself, so its question about replacing a
    file is about "wren.yaml" (".yaml" was added after it, which replaced
    wren.yaml unasked)."""
    dialog = save_dialog(window, "Wren.yaml")
    assert dialog.acceptMode() is QFileDialog.AcceptMode.AcceptSave
    assert dialog.defaultSuffix() == "yaml"
    assert not dialog.testOption(QFileDialog.Option.DontConfirmOverwrite)


class NoSuffixPicker:
    """A file picker that hands back the name typed, without adding ".yaml" (as
    some platforms' pickers might), so it never asked about wren.yaml."""

    def __init__(self, chosen: Path) -> None:
        """A picker on which `chosen` is typed."""
        self._chosen = chosen

    def open(self, parent: object, suggested: str) -> NoSuffixPicker:
        """Stand in for `save_dialog`: this picker, whatever it's asked."""
        return self

    def exec(self) -> int:
        """Accepted."""
        return 1

    def selectedFiles(self) -> list[str]:  # noqa: N802 (Qt's name)
        """The name typed."""
        return [str(self._chosen)]

    def deleteLater(self) -> None:  # noqa: N802 (Qt's name)
        """Nothing to delete."""


def save_as(window: MainWindow) -> None:
    """Choose File > Save as."""
    actions = window.findChildren(QAction)
    next(a for a in actions if a.text().startswith("Save &as")).trigger()


def test_save_as_doesnt_replace_a_file_unasked(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """With a picker that doesn't add ".yaml", "wren" typed where wren.yaml exists
    isn't saved over it: a card says so."""
    existing = tmp_path / "wren.yaml"
    existing.write_text("someone else's", encoding="utf-8")
    picker = NoSuffixPicker(tmp_path / "wren")
    monkeypatch.setattr(window_module, "save_dialog", picker.open)
    save_as(window)
    assert existing.read_text(encoding="utf-8") == "someone else's"
    assert window.dialog is not None
    assert window.dialog.title == "Not saved"
    window.dialog.choose("OK")
    kit = NoSuffixPicker(tmp_path / "kit")
    monkeypatch.setattr(window_module, "save_dialog", kit.open)
    save_as(window)
    assert (tmp_path / "kit.yaml").exists()


def test_a_free_steps_cost_line(qapp: object):
    """A step the guild's free skill covers says "free" only if it can be taken
    now (a locked one said "free" too); one owned free says "free" ("0 CP")."""
    free = GuildFree("Wardens", "Wardens: a bonus", None, 1)
    proficiency = SkillPurchase(skill="Chain Proficiency")
    locked = Step(
        label="Prof",
        name="Chain Proficiency",
        purchase=proficiency,
        status=StepStatus.LOCKED,
        cost=0,
        blocks=["blocked"],
        free=free,
    )
    owned = locked.model_copy(
        update={"status": StepStatus.OWNED, "blocks": [], "free": None, "index": 1}
    )
    available = locked.model_copy(update={"status": StepStatus.AVAILABLE, "blocks": []})
    costs: list[str] = []
    for step in (locked, owned, available):
        tab = SkillTab(category="Armour", ladders=[Ladder(title="Chain", steps=[step])])
        page = SkillPage("Armour", lambda tab=tab: tab)
        page.ensure_loaded()
        button = page.findChild(StepButton)
        assert button is not None
        costs.append(button.cost)

    assert costs == [DASH, "free", "free"]


def test_a_steps_tooltip_shows_its_messages_as_written(qapp: object):
    """A block's message is shown as written in the step's tooltip (rich text):
    it was put in unescaped, so "<" started a tag and the rest went missing."""
    step = Step(
        label="Prof",
        name="Chain Proficiency",
        purchase=SkillPurchase(skill="Chain Proficiency"),
        status=StepStatus.LOCKED,
        blocks=["needs <2 armour skills>"],
    )
    tab = SkillTab(category="Armour", ladders=[Ladder(title="Chain", steps=[step])])
    page = SkillPage("Armour", lambda: tab)
    page.ensure_loaded()
    button = page.findChild(StepButton)
    assert button is not None
    assert "Blocked: needs &lt;2 armour skills&gt;" in button.toolTip()


def test_a_step_shows_its_tag_on_its_top_edge(window: MainWindow):
    """Dagger Legendary Mastery, a request to the Character Ref, is tagged "REF"
    (not "REF" in its label, with an orange border; design review). The tag sits
    across the top edge, so it takes no width from the label."""
    button = step_button(window, "Dagger Legendary Mastery")
    assert isinstance(button, StepButton)
    assert (button.label, button.tag) == ("Legend", "REF")
    untagged = StepButton("Legend", button.cost, "")
    assert button.sizeHint() == untagged.sizeHint()


def test_on_a_large_screen_every_panel_has_its_widest_layout(
    qapp: object, replayer: Replayer
):
    """Fitted to a 1920 x 1040 screen, the window opens wide enough for the tab
    titles on one row and the castings table with its names beside its columns;
    the sheet keeps its width (user, 2026-12-29)."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    session.set_cp_earned(300)
    window = MainWindow(session)
    window.fit_to(QRect(0, 0, 1920, 1040))
    window.show()
    assert QTest.qWaitForWindowActive(window)
    tabs = window.skill_tabs
    assert len({tabs.tabButton(i).y() for i in range(tabs.count())}) == 1
    magic = skill_page(window, "Magic")
    tabs.setCurrentWidget(magic)
    QTest.qWait(50)
    grid = magic.findChildren(LevelGrid)[0]
    assert grid.fit(grid.width()) is Mode.BESIDE
    assert window.width() <= 1920
    assert window.side_splitter.width() >= SHEET_WIDTH


def test_on_a_small_screen_the_window_fits_it(qapp: object, replayer: Replayer):
    """Fitted to a 1366 x 728 screen, the window takes the screen, and the left
    panel gives way first, leaving the sheet its least width."""
    window = MainWindow(Session.new(replayer, "Wren", "Human", ["Mage"]))
    window.fit_to(QRect(0, 0, 1366, 728))
    window.show()
    assert QTest.qWaitForWindowActive(window)
    assert (window.width(), window.height()) == (1366, 728)
    assert window.side_splitter.width() >= SHEET_WIDTH_LEAST


def test_both_panels_tabs_are_drawn_alike(window: MainWindow):
    """The character sheet's tabs are drawn as the skill tabs are, the same
    height, so the two panels match (user, 2026-12-29)."""
    sheet = window.sheet_tabs
    titles = [sheet.tabText(i) for i in range(sheet.count())]
    assert titles == ["Defence", "Weapons", "Spells", "Miracles"]
    skills = window.skill_tabs
    assert type(sheet) is type(skills)
    height = skills.tabButton(0).sizeHint().height()
    assert sheet.tabButton(0).sizeHint().height() == height


def test_a_step_label_fits_its_button(qapp: object):
    """A short label over a short cost ("Prof", "3 CP") isn't cut short: its
    button leaves room for the label's measured width ("Pr..." before)."""
    for label in ("Prof", "Spec", "Masterwork Sword 1, 1H Sharp"):
        button = StepButton(label, "3 CP", "")
        bold = QFont(button.font())
        bold.setWeight(QFont.Weight.DemiBold)
        room = button.sizeHint().width() - 2 * PAD_X
        shown = QFontMetrics(bold).elidedText(label, Qt.TextElideMode.ElideRight, room)
        assert shown == label


def test_a_click_builds_only_the_page_shown(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
):
    """A step clicked rebuilds the window, but only the page on show is built
    (once): taking the old pages out had shown, and so built, each in turn, which
    made every click lag (user, 2026-12-29)."""
    window.show()
    assert QTest.qWaitForWindowActive(window)
    subterfuge = skill_page(window, "Subterfuge")
    window.skill_tabs.setCurrentWidget(subterfuge)  # late in the tabs: the old
    QApplication.processEvents()  # pages before it were shown as they went
    button = next(  # only this page built (`step_button` builds others)
        b
        for b in subterfuge.findChildren(StepButton)
        if b.accessibleName() == "Backstab Proficiency"
    )
    built: list[str] = []
    show_tab = SkillPage.show_tab

    def counted(page: SkillPage, tab: SkillTab) -> None:
        """Build a page, noting which."""
        built.append(page.category)
        show_tab(page, tab)

    monkeypatch.setattr(SkillPage, "show_tab", counted)
    button.click()
    QApplication.processEvents()
    assert built == ["Subterfuge"]


# The design critique (2026-12-30) -------------------------------------------------


def test_next_marks_only_ladders_already_started(window: MainWindow):
    """A ladder not started has no "next" step (every ladder's first step was
    marked, so the mark guided nothing); once one is owned, the step after it is."""
    assert step_button(window, "Dagger Proficiency").property("status") == "available"
    step_button(window, "Dagger Proficiency").click()
    assert step_button(window, "Dagger Specialisation").property("status") == "next"


def test_the_legend_is_one_line_and_the_clicks_are_in_its_tooltip(window: MainWindow):
    """The legend says what the colours and tags mean, on one line; how a click
    works is in its tooltip (it took two lines on every tab)."""
    page = skill_page(window, "Weapons and Shields")
    [legend] = [label for label in page.findChildren(QLabel) if "Owned" in label.text()]
    assert "Click" not in legend.text() and not legend.wordWrap()
    assert "Click a later step" in legend.toolTip()


def test_a_locked_ladder_says_why_once(window: MainWindow):
    """Creature Lore says why beside its name ("needs Recognise Creature
    Specialisation first"), and its steps drop their LOCK tags (each step had one),
    keeping their Rank ones (R20 on Mastery)."""
    page = skill_page(window, "Knowledge")
    names = [label.text() for label in page.findChildren(QLabel)]
    lore = next(text for text in names if text.startswith("Creature Lore"))
    assert "Locked: needs Recognise Creature Specialisation first" in lore
    tags = [
        b.tag
        for b in page.findChildren(StepButton)
        if b.accessibleName().startswith("Creature Lore")
    ]
    assert tags[:4] == ["", "", "", "R20"]


def test_a_steps_tag_is_big_enough_to_read(qapp: object):
    """A tag's text is at least 0.8 of the button's (0.7: about 6 pt), and its box
    ends above the label's capitals (made bigger, it covered their tops)."""
    button = StepButton("Legend", "192 CP", "REF")
    bold, _, tiny = button._fonts()  # pyright: ignore[reportPrivateUsage]
    assert tiny.pointSizeF() >= 0.8 * button.font().pointSizeF() - 1e-6
    label = QFontMetrics(bold)
    capitals = TAG_RISE + PAD_Y + label.ascent() - label.capHeight()
    assert QFontMetrics(tiny).height() <= capitals


def test_the_summary_joins_its_facts_with_commas(window: MainWindow):
    """The summary reads "Wren  Human Warrior, No guild" (facts were dot-joined,
    unlike the rest of the window)."""
    identity = next(
        label
        for label in window.findChildren(QLabel)
        if label.objectName() == "identity"
    )
    assert "middot" not in identity.text()
    assert "Human Warrior, No guild" in identity.text()


def test_the_findings_bar_is_marked_by_its_worst_finding(window: MainWindow):
    """The closed bar's edge is coloured by its worst finding (a block here)."""
    window.session.add(skill("Dagger Specialisation"))  # without Proficiency
    window.refresh()
    bar = window.findings_panel.bar
    assert isinstance(bar, QPushButton)  # a tool button can't align its text left
    assert bar.property("severity") == "block"


def test_the_sheet_titles_are_smaller_than_the_skill_pages(window: MainWindow):
    """The sheet panel's page titles are a step smaller, so the left panel leads."""
    window.show()  # (a sheet page is built when shown)
    QTest.qWaitForWindowExposed(window)
    titles = [
        label.objectName()
        for label in window.defence.findChildren(QLabel)
        if label.text() == "Defence"
    ]
    assert titles == ["panelTitle"]


def test_the_window_starts_on_the_name(window: MainWindow):
    """The focus starts on Basics' Name (it fell on the sheet's first tab title,
    whose ring made it look chosen)."""
    window.show()
    assert QTest.qWaitForWindowActive(window)
    assert QApplication.focusWidget() is window.basics.name_edit
