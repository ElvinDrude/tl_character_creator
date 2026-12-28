"""The main window: clicking steps buys and removes them, the findings open on a
block, undo, earning CP."""

from pathlib import Path

import pytest
from PySide6.QtGui import QAction
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QToolButton

from tests.helpers import skill
from tl_character_creator.character import Buy, EarnCP, Replayer
from tl_character_creator.character.state import purchase_name
from tl_character_creator.engine import Severity
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.skill_page import SkillPage
from tl_character_creator.gui.window import MainWindow, with_extension


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a new Human Warrior with 50 CP more to spend."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(EarnCP(cp=50))
    return MainWindow(session)


def step_button(window: MainWindow, name: str) -> QToolButton:
    """The button of a step, by its full name, on whichever skill page has it."""
    for page in window.findChildren(SkillPage):
        for button in page.findChildren(QToolButton):
            if button.accessibleName() == name:
                return button

    raise AssertionError(f"no step {name!r}")


def test_the_tabs_are_basics_then_the_race_categories(window: MainWindow):
    """Basics first, then one tab per category of the race's table."""
    race = window.session.replayer.engine.dataset.race("Human")
    categories = list(dict.fromkeys(row.category for row in race.skills))
    tabs = window.skill_tabs
    titles = [tabs.tabText(i).split("  ")[0] for i in range(tabs.count())]
    assert titles == ["Basics", *categories]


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


def test_a_page_keeps_its_place_after_a_click(window: MainWindow):
    """Buying near the bottom of a long tab keeps it scrolled where it was, with
    the step clicked still focused."""
    window.resize(900, 420)
    window.show()
    assert QTest.qWaitForWindowActive(window)
    window.skill_tabs.setCurrentIndex(1)  # Weapons and Shields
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


def test_the_basics_page_is_kept_across_refreshes(window: MainWindow):
    """Basics isn't taken out and put back (which dropped its focus)."""
    window.show()
    assert QTest.qWaitForWindowActive(window)
    earned = window.basics.cp_earned_edit
    earned.setFocus()
    window.basics.cp_earned.emit(90)
    assert window.skill_tabs.widget(0) is window.basics
    assert earned.hasFocus()


def test_saving_adds_the_yaml_extension():
    """A name typed without an extension gets ".yaml", so Open lists it."""
    assert with_extension(Path("wren")) == Path("wren.yaml")
    assert with_extension(Path("wren.yml")) == Path("wren.yml")
