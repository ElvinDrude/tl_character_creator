"""Dialogs drawn over the window: the new-character dialog (it dims and blocks the
window, flashes when clicked outside, cancels with Escape and creates the
character), and the messages that replaced message boxes (unsaved changes, a file
that can't be opened)."""

from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from tests.helpers import skill
from tl_character_creator.character import Replayer
from tl_character_creator.gui.dialogs import ModalSheet, NewCharacterForm
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.window import MainWindow


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a new, unchanged Human Warrior (so no "save changes?" question),
    with the new-character dialog open."""
    window = MainWindow(Session.new(replayer, "Wren", "Human", ["Warrior"]))
    window.resize(1000, 700)
    window.new_character()
    return window


def dialog_of(window: MainWindow) -> ModalSheet:
    """The dialog open over the window."""
    assert window.dialog is not None
    return window.dialog


def click(dialog: ModalSheet, label: str) -> None:
    """Click one of a dialog's buttons, by its label."""
    dialog.button(label).click()


@pytest.fixture
def changed(qapp: object, replayer: Replayer) -> MainWindow:
    """A shown window on a character with a change not saved."""
    window = MainWindow(Session.new(replayer, "Wren", "Human", ["Warrior"]))
    window.session.add(skill("Ambidexterity"))
    window.refresh()
    window.show()
    return window


def test_the_dialog_covers_the_window_and_blocks_the_menus(window: MainWindow):
    """The dialog covers the whole window (menus too), and the menus' shortcuts are
    off until it closes."""
    dialog = dialog_of(window)
    assert not dialog.isHidden()
    assert dialog.geometry() == window.rect()
    assert not window.menuBar().isEnabled()
    assert not window.undo_action.isEnabled()


def test_a_click_outside_the_card_flashes_it(window: MainWindow):
    """Clicking the dimmed window flashes the card; clicking the card doesn't."""
    dialog = dialog_of(window)
    QTest.mouseClick(dialog, Qt.MouseButton.LeftButton, pos=QPoint(3, 3))
    assert dialog.flashes == 1
    inside = dialog.card.geometry().center()
    QTest.mouseClick(dialog, Qt.MouseButton.LeftButton, pos=inside)
    assert dialog.flashes == 1


def test_escape_cancels(window: MainWindow):
    """Escape closes the dialog and leaves the character as it was."""
    QTest.keyClick(dialog_of(window), Qt.Key.Key_Escape)
    assert window.dialog is None
    assert window.menuBar().isEnabled()
    assert window.session.character.name == "Wren"


def test_create_starts_the_character_chosen(window: MainWindow):
    """Create makes the character named, with the race and classes chosen."""
    dialog = dialog_of(window)
    form = dialog.findChild(NewCharacterForm)
    assert form is not None
    form.name.setText("Robin")
    form.race.setCurrentText("Elf")
    form.first.setCurrentText("Mage")
    click(dialog, "Create")
    assert window.dialog is None
    created = window.session.character.created
    assert (window.session.character.name, created.race) == ("Robin", "Elf")
    assert created.classes == ["Mage"]


def test_unsaved_changes_are_asked_about_before_a_new_character(changed: MainWindow):
    """With changes not saved, New character first asks; Discard goes on to the
    new-character dialog."""
    changed.new_character()
    assert dialog_of(changed).title == "Unsaved changes"
    click(dialog_of(changed), "Discard")
    assert dialog_of(changed).title == "New character"


def test_cancelling_keeps_the_character(changed: MainWindow):
    """Cancel puts nothing aside: the character and its changes stay."""
    changed.new_character()
    click(dialog_of(changed), "Cancel")
    assert changed.dialog is None
    assert changed.session.modified


def test_enter_chooses_the_button_with_the_focus(changed: MainWindow, tmp_path: Path):
    """Enter on Cancel (Tabbed to) cancels: it chose the first button, Save, so the
    file was written. Enter elsewhere on the card still chooses Save."""
    assert QTest.qWaitForWindowActive(changed)
    path = tmp_path / "wren.yaml"
    changed.session.save(path)
    changed.session.add(skill("Set Broken Bone"))
    changed.new_character()
    cancel = dialog_of(changed).button("Cancel")
    cancel.setFocus()
    assert QApplication.focusWidget() is cancel
    QTest.keyClick(cancel, Qt.Key.Key_Return)
    assert changed.dialog is None
    assert "Set Broken Bone" not in path.read_text(encoding="utf-8")
    changed.new_character()
    QTest.keyClick(dialog_of(changed), Qt.Key.Key_Return)
    assert "Set Broken Bone" in path.read_text(encoding="utf-8")


def test_the_focus_goes_back_when_a_card_closes(changed: MainWindow):
    """The focus goes back to what had it before the card (here Basics' Change
    guild button), not into the closed card and then nowhere."""
    assert QTest.qWaitForWindowActive(changed)
    change = next(
        b
        for b in changed.basics.findChildren(QPushButton)
        if b.accessibleName() == "Change guild"
    )
    change.setFocus()
    change.click()
    QTest.keyClick(dialog_of(changed), Qt.Key.Key_Escape)
    assert QApplication.focusWidget() is change


def test_a_closed_card_answers_nothing_more(changed: MainWindow):
    """A card closed but not yet deleted ignores another answer (e.g. a second
    Enter before it's gone): it joined a guild twice."""
    changed.new_character()
    dialog = dialog_of(changed)
    answers: list[str] = []
    dialog.answered.connect(answers.append)
    dialog.choose("Cancel")
    dialog.choose("Cancel")
    QTest.keyClick(dialog, Qt.Key.Key_Escape)
    assert answers == ["Cancel"]


def test_a_message_focuses_its_first_button(changed: MainWindow):
    """A message card focuses its first button (it focused its text, which can be
    selected with the mouse), so Enter or Space answers it."""
    assert QTest.qWaitForWindowActive(changed)
    changed.new_character()
    assert QApplication.focusWidget() is dialog_of(changed).button("Save")


def test_save_saves_then_goes_on(changed: MainWindow, tmp_path: Path):
    """Save (to the character's file) saves, then goes on."""
    path = tmp_path / "wren.yaml"
    changed.session.save(path)
    changed.session.add(skill("Set Broken Bone"))
    changed.new_character()
    click(dialog_of(changed), "Save")
    assert "Set Broken Bone" in path.read_text(encoding="utf-8")
    assert dialog_of(changed).title == "New character"


def test_closing_with_changes_asks_first(changed: MainWindow):
    """Closing the window asks about the changes; it closes once they're
    discarded."""
    assert not changed.close()
    assert changed.isVisible()
    click(dialog_of(changed), "Discard")
    assert not changed.isVisible()


def test_a_file_that_cannot_be_opened_is_reported(window: MainWindow, tmp_path: Path):
    """A file that isn't a saved character is reported on a card, by name."""
    QTest.keyClick(dialog_of(window), Qt.Key.Key_Escape)
    path = tmp_path / "notes.yaml"
    path.write_text("shopping: [eggs]\n", encoding="utf-8")
    window.open_file(path)
    dialog = dialog_of(window)
    assert dialog.title == "Can't open the file"
    assert any("notes.yaml" in label.text() for label in dialog.findChildren(QLabel))


def test_the_name_field_has_the_focus_when_the_dialog_opens(window: MainWindow):
    """Typing straight away goes to the new character's name."""
    window.show()
    assert QTest.qWaitForWindowActive(window)
    form = dialog_of(window).findChild(NewCharacterForm)
    assert form is not None
    assert QApplication.focusWidget() is form.name


def test_tab_stays_inside_the_card(changed: MainWindow):
    """Tab goes round the card's buttons, never to the window behind."""
    assert QTest.qWaitForWindowActive(changed)
    changed.new_character()
    dialog = dialog_of(changed)
    for _ in range(5):
        focused = QApplication.focusWidget()
        assert focused is not None
        assert dialog.card.isAncestorOf(focused)
        QTest.keyClick(focused, Qt.Key.Key_Tab)


def test_a_failed_save_is_reported(changed: MainWindow, tmp_path: Path):
    """Saving into a folder that doesn't exist says so, on a card, and the changes
    still count as unsaved."""
    assert not changed.save_to(tmp_path / "missing" / "wren.yaml")
    assert dialog_of(changed).title == "Can't save the file"
    assert changed.session.modified


def test_a_refresh_leaves_the_menus_off_while_a_dialog_is_open(changed: MainWindow):
    """Undo stays off under a card, even when the window is refreshed."""
    assert changed.undo_action.isEnabled()
    changed.new_character()
    changed.refresh()
    assert not changed.undo_action.isEnabled()


def test_menus_stay_off_while_a_card_under_another_is_open(changed: MainWindow):
    """A card opened over another (e.g. an error, then "Unsaved changes"): closing
    the top one leaves the menus off, the one under it on show (closing it turned
    them on under the other)."""
    changed.new_character()
    under = dialog_of(changed)
    changed.save_to(Path("/nonexistent/folder/wren.yaml"))  # "Can't save the file"
    top = dialog_of(changed)
    assert top is not under
    top.choose("OK")
    assert changed.dialog is under
    assert not changed.menuBar().isEnabled()
    under.choose("Cancel")
    assert changed.dialog is None
    assert changed.menuBar().isEnabled()
