"""The left-hand tabs: titles that wrap onto more rows instead of hiding behind
scroll arrows, in an order that never changes."""

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QStyle, QStyleOptionTab, QTabBar

from tl_character_creator.gui.wrapping_tabs import WrappingTabs

TITLES = [
    "Basics",
    "History",
    "Weapons and Shields  1",
    "Armour",
    "Physical/Mental  5",
    "Medical",
    "Magic  72",
    "Miracles",
    "Knowledge",
    "Subterfuge",
    "Manufacture",
]


def tabs_at(width: int) -> WrappingTabs:
    """The window's eleven titles, shown at `width`."""
    tabs = WrappingTabs()
    for title in TITLES:
        tabs.addTab(QLabel(title), title)

    tabs.resize(width, 400)
    tabs.show()
    QTest.qWaitForWindowExposed(tabs)
    return tabs


def rows(tabs: WrappingTabs) -> int:
    """How many rows the titles take."""
    return len({tabs.tabButton(i).y() for i in range(tabs.count())})


def test_titles_wrap_when_narrow_and_none_is_hidden(qapp: object):
    """At 800 px the titles take two rows, every one of them inside the tabs;
    at 1600 px, one row."""
    narrow = tabs_at(800)
    assert rows(narrow) == 2
    for index in range(narrow.count()):
        button = narrow.tabButton(index)
        assert button.isVisible()
        assert narrow.rect().contains(button.geometry())

    assert rows(tabs_at(1600)) == 1


def test_titles_reflow_when_resized(qapp: object):
    """Widening the tabs puts the titles back on one row."""
    tabs = tabs_at(800)
    tabs.resize(1600, 400)
    QTest.qWait(10)
    assert rows(tabs) == 1


def test_choosing_a_tab_keeps_the_order(qapp: object):
    """Choosing Magic shows its page and marks its title, and no title moves."""
    tabs = tabs_at(800)
    before = [tabs.tabButton(i).pos() for i in range(tabs.count())]
    tabs.tabButton(6).click()
    assert tabs.currentIndex() == 6
    assert tabs.tabButton(6).isChecked()
    assert [tabs.tabButton(i).pos() for i in range(tabs.count())] == before


def test_keys_move_between_tabs(qapp: object):
    """Right on a focused title shows the next tab; Ctrl+PgUp the one before,
    wrapping round from the first to the last."""
    tabs = tabs_at(800)
    tabs.tabButton(0).setFocus()
    QTest.keyClick(tabs.tabButton(0), Qt.Key.Key_Right)
    assert tabs.currentIndex() == 1
    tabs.setCurrentIndex(0)
    QTest.keyClick(
        tabs.tabButton(0), Qt.Key.Key_PageUp, Qt.KeyboardModifier.ControlModifier
    )
    assert tabs.currentIndex() == len(TITLES) - 1


def test_removing_a_tab_keeps_its_page(qapp: object):
    """As with Qt's tabs, a removed page is taken out, not deleted (the window
    deletes the skill pages itself)."""
    tabs = tabs_at(800)
    page = tabs.widget(3)
    tabs.removeTab(3)
    assert tabs.count() == len(TITLES) - 1
    assert page is not None
    assert page.objectName() == ""  # still a live object
    assert tabs.tabText(3) == "Physical/Mental  5"


def test_titles_are_drawn_as_a_tab_bars_tabs(qapp: object):
    """A title is the style's tab, the same height as a `QTabBar`'s tab (user,
    2026-12-29), with its ends by where it sits in its row."""
    tabs = tabs_at(800)
    bar = QTabBar()
    bar.setDocumentMode(True)
    bar.addTab("Basics")
    assert tabs.tabButton(0).sizeHint().height() == bar.tabSizeHint(0).height()
    buttons = [tabs.tabButton(i) for i in range(tabs.count())]
    top = min(b.y() for b in buttons)
    first_row = [b for b in buttons if b.y() == top]
    positions = [b.option().position for b in first_row]
    assert positions[0] is QStyleOptionTab.TabPosition.Beginning
    assert positions[-1] is QStyleOptionTab.TabPosition.End
    assert all(p is QStyleOptionTab.TabPosition.Middle for p in positions[1:-1])
    second = tabs.tabButton(len(first_row))
    assert second.option().position is QStyleOptionTab.TabPosition.Beginning


def test_the_chosen_title_is_drawn_selected(qapp: object):
    """The chosen title is the selected tab, and its neighbours know it (the style
    draws their ends against it)."""
    tabs = tabs_at(1600)
    tabs.setCurrentIndex(3)
    assert tabs.tabButton(3).option().state & QStyle.StateFlag.State_Selected
    assert not tabs.tabButton(2).option().state & QStyle.StateFlag.State_Selected
    selected = QStyleOptionTab.SelectedPosition
    assert tabs.tabButton(2).option().selectedPosition is selected.NextIsSelected
    assert tabs.tabButton(4).option().selectedPosition is selected.PreviousIsSelected
