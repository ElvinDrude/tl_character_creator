"""The polish (M7 step 8): the Help menu's About, Licences and Keyboard shortcuts
cards, the keys that move between panels and to the search, one Tab stop per tab
row, and the keyboard focus drawn on every control the style sheet draws."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QMenu, QPushButton, QWidget

from tl_character_creator import __version__
from tl_character_creator.character import Replayer
from tl_character_creator.gui.about import about_card
from tl_character_creator.gui.licences import components
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.sheet_page import CaseTable
from tl_character_creator.gui.step_button import StepButton
from tl_character_creator.gui.style import style_sheet
from tl_character_creator.gui.window import MainWindow


def test_every_part_has_its_licence():
    """The app comes first; Qt's PySide6 and shiboken6 carry the bundled LGPL v3
    (with the GPL v3 it builds on); the others their own licence files."""
    parts = {c.name.lower().replace("_", "-"): c for c in components()}
    first = components()[0]
    assert (first.name, first.licence) == ("tl-character-creator", "Apache-2.0")
    assert "Apache License" in first.text
    for name in ("pyside6-essentials", "shiboken6"):
        part = parts[name]
        assert part.licence.endswith("(used under the LGPL-3.0)")
        assert "GNU LESSER GENERAL PUBLIC LICENSE" in part.text
        assert "GNU GENERAL PUBLIC LICENSE" in part.text

    assert parts["pydantic"].licence == "MIT"
    assert "Permission is hereby granted" in parts["pydantic"].text


def test_the_about_card(qapp: object):
    """About names the version and rules snapshot, and says Qt and PySide6 are used
    under the LGPL v3, with links to their source."""
    card = about_card("2026-12-23")
    assert isinstance(card, QLabel)
    text = card.text()
    assert __version__ in text
    assert "2026-12-23" in text
    assert "GNU Lesser General Public License v3" in text
    assert "download.qt.io" in text
    assert card.openExternalLinks()


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a new Mage, shown and active (focus needs it)."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    session.set_cp_earned(300)
    window = MainWindow(session)
    window.show()
    assert QTest.qWaitForWindowActive(window)
    return window


def test_the_help_menu(window: MainWindow):
    """Help has the shortcuts (F1), Licences and About; each opens its card. Quit
    has a key on every platform."""
    menus: dict[str, QMenu] = {}
    for action in window.menuBar().actions():
        menu = action.menu()
        assert isinstance(menu, QMenu)
        menus[action.text()] = menu

    help_menu = menus["&Help"]
    entries = [a.text() for a in help_menu.actions()]
    assert entries[0] == "&Keyboard shortcuts"
    assert help_menu.actions()[0].shortcut() == QKeySequence("F1")
    for action, title in zip(
        help_menu.actions(),
        ["Keyboard shortcuts", "Licences", "About TonyLARP Character Creator"],
        strict=True,
    ):
        action.trigger()
        assert window.dialog is not None and window.dialog.title == title
        window.dialog.choose("Close")

    quit_action = next(a for a in menus["&File"].actions() if a.text() == "&Quit")
    assert not quit_action.shortcut().isEmpty()


def test_f6_moves_between_the_panels(window: MainWindow):
    """F6 moves the focus to the next panel (the skill tabs, the sheet, the
    findings), round again; Shift+F6 back."""
    skills, sheet, findings = window.panels()
    skills.setFocus(Qt.FocusReason.TabFocusReason)
    order: list[QWidget | None] = []
    for _ in range(3):
        QTest.keyClick(window, Qt.Key.Key_F6)
        order.append(QApplication.focusWidget())

    assert order == [sheet, findings, skills]
    QTest.keyClick(window, Qt.Key.Key_F6, Qt.KeyboardModifier.ShiftModifier)
    assert QApplication.focusWidget() is findings


def test_ctrl_f_goes_to_the_spells_search(window: MainWindow):
    """Ctrl+F shows the Spells tab (from Defence) and puts the focus in its
    search."""
    assert window.sheet_tabs.currentWidget() is window.defence
    QTest.keyClick(window, Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier)
    assert window.sheet_tabs.currentWidget() is window.spells
    assert QApplication.focusWidget() is window.spells.search


def test_one_tab_stop_per_tab_row(window: MainWindow):
    """Only the title shown takes the focus from Tab (Left / Right move along),
    so Tab doesn't walk every title."""
    tabs = window.skill_tabs
    policies = [tabs.tabButton(i).focusPolicy() for i in range(tabs.count())]
    assert policies.count(Qt.FocusPolicy.TabFocus) == 1
    assert policies[tabs.currentIndex()] == Qt.FocusPolicy.TabFocus
    tabs.setCurrentIndex(2)
    assert tabs.tabButton(2).focusPolicy() == Qt.FocusPolicy.TabFocus
    assert tabs.tabButton(0).focusPolicy() == Qt.FocusPolicy.NoFocus


def test_tab_leaves_a_what_if_table(qapp: object):
    """Tab moves on from a what-if table, not from cell to cell."""
    table = CaseTable(
        "Rows", ("Lasts", "Castings", "Result"), [("", "As worn", "2")], 0
    )
    assert not table.tabKeyNavigation()


def test_the_focus_is_drawn(window: MainWindow):
    """A step button, a push button and a tab title look different with the
    keyboard focus (a border set by the style sheet hid the style's own mark)."""
    window.setStyleSheet(style_sheet(window.palette()))  # (the tests' app has none)
    window.skill_tabs.setCurrentIndex(3)  # a skill tab (after Kingdom Favour)
    QApplication.processEvents()
    step = next(x for x in window.findChildren(StepButton) if x.isVisible())
    button = next(
        x for x in window.findChildren(QPushButton) if x.isVisible() and x.isEnabled()
    )
    title = window.skill_tabs.tabButton(3)
    for widget in (step, button, title):
        widget.clearFocus()
        QApplication.processEvents()
        before = widget.grab().toImage()
        widget.setFocus(Qt.FocusReason.TabFocusReason)
        QApplication.processEvents()
        assert widget.grab().toImage() != before, widget
