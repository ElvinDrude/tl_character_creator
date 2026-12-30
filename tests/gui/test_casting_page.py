"""The sheet's Spells tab in the window: searching as typed, filtering by type, the
Ritual view, and a line's name showing it on its skill tab."""

import pytest
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QCheckBox, QLabel, QToolButton

from tests.helpers import adept, castings, multicast, ritual
from tl_character_creator.character import Buy, GuildJoining, Replayer
from tl_character_creator.engine import CastingPurchase
from tl_character_creator.gui.casting_page import CastingPage
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.skill_page import SkillPage
from tl_character_creator.gui.window import MainWindow
from tl_character_creator.rules.castings import CastingType


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A Fire Mage with Magic Ritual (Fire) 2, showing the Spells tab."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    session.set_cp_earned(3000)
    session.add(
        *castings("Fire", "Fire Dart 2", "Fire Dart 4", "Fire Dart 6", "Ignite")
    )
    session.add(*(ritual("Fire", n) for n in range(3)))
    window = MainWindow(session)
    window.sheet_tabs.setCurrentWidget(window.spells)
    window.show()
    assert QTest.qWaitForWindowActive(window)
    return window


def names(page: CastingPage) -> list[str]:
    """The lines shown (their labels' accessible names)."""
    return [
        label.accessibleName()
        for label in page.findChildren(QLabel)
        if label.accessibleName() and label.isVisibleTo(page)
    ]


def chip(page: CastingPage, text: str) -> QToolButton:
    """A choice button by its text."""
    return next(b for b in page.findChildren(QToolButton) if b.text() == text)


def test_a_search_filters_as_it_is_typed(window: MainWindow):
    """Typing in the search shows only what matches, and the search keeps the
    focus (only the results are built again)."""
    page = window.spells
    assert page.search is not None
    page.search.setFocus()
    QTest.keyClicks(page.search, "ign")
    QApplication.processEvents()
    assert names(page) == ["Ignite"]
    assert QApplication.focusWidget() is page.search


def test_the_check_boxes_keep_the_focus(window: MainWindow):
    """Toggling Compact (or the Ritual view's "Only lines known as instants")
    builds the view again with the box still focused (unnamed, the focus went to
    the tab title)."""
    page = window.spells
    compact = next(b for b in page.findChildren(QCheckBox) if b.text() == "Compact")
    compact.setFocus()
    compact.click()
    focused = QApplication.focusWidget()
    assert isinstance(focused, QCheckBox) and focused.text() == "Compact"
    assert focused.isChecked()


def test_a_type_with_no_lines_left_shows_every_type(window: MainWindow):
    """A type picked whose lines are all gone (e.g. its last casting removed)
    shows every type again (it showed "Nothing matches.", no chip picked)."""
    page = window.spells
    page.wanted = CastingType.ARMOURING  # a Fire Mage here has none
    page.rebuild()
    assert page.wanted is None
    assert names(page) == ["Fire Dart 6", "Ignite"]


def test_a_type_shows_only_its_lines(window: MainWindow):
    """Picking a type shows only lines of it; All shows every line again."""
    page = window.spells
    chip(page, "Elemental 1").click()
    assert names(page) == ["Fire Dart 6"]
    chip(page, "All 2").click()
    assert names(page) == ["Fire Dart 6", "Ignite"]


def test_the_ritual_view(window: MainWindow):
    """The Ritual view lists the School's lines as rituals at Magic Ritual 2, each
    saying how far it does no damage."""
    page = window.spells
    chip(page, "Ritual").click()
    shown = names(page)
    assert "Fire Dart: no damage up to Fire Dart 2" in shown
    assert page.ritual


def test_a_lines_name_shows_it_on_its_skill_tab(window: MainWindow):
    """A line's name is a link to its casting on the Magic tab."""
    page = window.spells
    label = next(x for x in page.findChildren(QLabel) if x.accessibleName() == "Ignite")
    label.linkActivated.emit("1")
    shown = window.skill_tabs.currentWidget()
    assert isinstance(shown, SkillPage) and shown.category == "Magic"
    assert window.focusWidget() is not None
    assert window.focusWidget().accessibleName() == "Ignite"  # the step, focused


def test_adepts_and_multicasts_are_shown(qapp: object, replayer: Replayer):
    """A line shows its Adept uses (compact too); Multicasts have their own
    section."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    session.set_cp_earned(3000)
    swift = adept("Magic Adept", "Swift", casting_list="Fire", chain="Fire Dart")
    session.add(
        *castings("Fire", "Fire Dart 2", "Fire Dart 4", "Fire Dart 6", "Ignite")
    )
    session.add(Buy(purchase=swift), multicast("Fire", "Fire Dart 6", "Ignite"))
    window = MainWindow(session)
    window.sheet_tabs.setCurrentWidget(window.spells)
    window.show()
    page = window.spells
    texts = [label.text() for label in page.findChildren(QLabel)]
    assert "Adept: Swift" in texts
    assert "Multicast: Fire Dart 6 + Ignite" in names(page)
    page.findChildren(QCheckBox)[0].setChecked(True)  # Compact
    texts = [x.text() for x in page.findChildren(QLabel) if x.isVisibleTo(page)]
    assert "Adept: Swift" in texts


def muted_texts(page: CastingPage) -> list[str]:
    """The page's notes shown (e.g. "Nothing matches.")."""
    return [
        label.text()
        for label in page.findChildren(QLabel)
        if label.objectName() == "muted" and label.isVisibleTo(page)
    ]


def test_a_ritual_search_matching_nothing(window: MainWindow):
    """A Ritual view search matching no line says so (it said there was no ritual
    level yet)."""
    page = window.spells
    chip(page, "Ritual").click()
    assert page.search is not None
    page.search.setText("zzz")
    QApplication.processEvents()  # new rows show on the next pass
    assert "Nothing matches." in muted_texts(page)
    assert "No Magic Ritual level yet." not in muted_texts(page)


def test_a_multicast_found_by_the_search(qapp: object, replayer: Replayer):
    """A search matching only a Multicast's casting shows it, not "Nothing
    matches." above it."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    session.set_cp_earned(3000)
    session.add(
        *castings("Fire", "Fire Dart 2", "Fire Dart 4", "Fire Dart 6", "Ignite")
    )
    session.add(multicast("Fire", "Fire Dart 4", "Ignite"))
    window = MainWindow(session)
    window.sheet_tabs.setCurrentWidget(window.spells)
    window.show()
    page = window.spells
    assert page.search is not None
    page.search.setText("dart 4")
    QApplication.processEvents()
    assert names(page) == ["Multicast: Fire Dart 4 + Ignite"]
    assert "Nothing matches." not in muted_texts(page)


def test_a_guild_lists_casting_is_shown_on_its_tab(qapp: object, replayer: Replayer):
    """A Healer's Triage (a guild list extending every Path) is shown on the
    Miracles tab under the list it was bought under ("isn't on a tab yet")."""
    session = Session.new(replayer, "Rowan", "Human", ["Priest"])
    session.set_cp_earned(300)
    session.set_path("Life")
    session.join_guild(GuildJoining(guild="Healers"), from_creation=True)
    triage = CastingPurchase(
        casting_list="Healers (Triage)", entry="Triage 1", order_list="Life"
    )
    session.add(Buy(purchase=triage))
    window = MainWindow(session)
    window.sheet_tabs.setCurrentWidget(window.miracles)
    window.show()
    page = window.miracles
    label = next(
        x for x in page.findChildren(QLabel) if x.accessibleName() == "Triage 1"
    )
    label.linkActivated.emit("0")
    shown = window.skill_tabs.currentWidget()
    assert isinstance(shown, SkillPage) and shown.category == "Religious"
    assert "isn't on a tab yet" not in window.statusBar().currentMessage()
