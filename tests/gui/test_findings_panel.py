"""The findings list: approving a warning and withdrawing it, and showing what a
finding is about."""

import sys

import pytest
from PySide6.QtCore import QEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton, QScrollArea

from tl_character_creator.character import Buy, EarnCP, Replayer
from tl_character_creator.engine import Check, Severity, StatPurchase
from tl_character_creator.gui import flashing
from tl_character_creator.gui.findings_panel import FindingsPanel
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.skill_page import SkillPage
from tl_character_creator.gui.view import FindingRow
from tl_character_creator.gui.window import MainWindow
from tl_character_creator.rules.stats import Stat

from .widgets import findings_button, step_button

REQUEST = "Fist Expertise must be requested"
"""The start of the request warning on Fist Expertise."""


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A shown window on a Human Warrior with no guild who has just bought Fist
    Expertise: two warnings on that event (a request to the Character Ref, and
    Advanced Training)."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(EarnCP(cp=50))
    window = MainWindow(session)
    window.show()
    assert QTest.qWaitForWindowActive(window)
    step_button(window, "Fist Expertise").click()
    return window


def test_a_warning_can_be_approved_and_withdrawn(window: MainWindow):
    """Approve moves the request among the approved warnings, saved on its event;
    Withdraw brings it back."""
    last = len(window.session.character.events) - 1
    assert window.findings_panel.severities() == [Severity.WARNING] * 2
    findings_button(window, f"Approve: {REQUEST}").click()
    assert window.session.character.events[last].approved == [Check.REQUEST]
    assert window.findings_panel.severities() == [Severity.WARNING]
    findings_button(window, f"Withdraw: {REQUEST}").click()
    assert window.session.character.events[last].approved == []
    assert window.findings_panel.severities() == [Severity.WARNING] * 2


def test_show_goes_to_the_step_on_its_tab(window: MainWindow):
    """Show on a finding of the Fist Expertise purchase goes to its tab and focuses
    the step."""
    window.skill_tabs.setCurrentIndex(0)
    findings_button(window, f"Show: {REQUEST}").click()
    QApplication.processEvents()
    page = window.skill_tabs.currentWidget()
    assert isinstance(page, SkillPage)
    focused = QApplication.focusWidget()
    assert focused is not None
    assert focused.accessibleName() == "Fist Expertise"
    assert page.isAncestorOf(focused)


def test_showing_a_stat_point_goes_to_its_row(window: MainWindow):
    """A stat point's event shows the stat's row: its points take the focus (its +1
    button may be disabled, and Qt won't focus a disabled button)."""
    window.session.add(Buy(purchase=StatPurchase(stat=Stat.LIFE)))
    window.refresh()
    window.show_event(len(window.session.character.events) - 1)
    focused = QApplication.focusWidget()
    assert focused is not None
    assert focused.accessibleName() == "Enhance Life: points"


def test_showing_the_creation_goes_to_basics(window: MainWindow):
    """Events that buy nothing (e.g. the creation) show the Basics tab."""
    window.skill_tabs.setCurrentIndex(3)  # a skill tab
    window.show_event(0)
    assert window.skill_tabs.currentIndex() == 0


def test_a_flash_stops_when_the_page_is_rebuilt(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
):
    """Show flashes the step; approving straight after rebuilds the pages. The
    flash's timers stop with the deleted button (they used to raise "already
    deleted" errors; with the old pages deleted at once, as here, Python crashes).
    The flash is shortened for the test."""
    errors: list[BaseException] = []

    def record(kind: type[BaseException], error: BaseException, trace: object) -> None:
        """Note an error raised in a Qt callback."""
        errors.append(error)

    monkeypatch.setattr(sys, "excepthook", record)
    monkeypatch.setattr(flashing, "FLASH_MS", 10)  # a quick flash, for the test
    findings_button(window, f"Show: {REQUEST}").click()
    findings_button(window, f"Approve: {REQUEST}").click()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)  # old pages go
    QTest.qWait((2 * flashing.FLASHES + 2) * 10)  # then every flash timer fires
    assert errors == []


def test_an_approval_no_longer_needed_can_be_withdrawn(window: MainWindow):
    """Approve the overspend, then raise CP earned: the approval is listed as not
    needed now, and Withdraw takes it off the event."""
    step_button(window, "Triple Strength").click()  # 14 + 95 of 70 CP: overspent
    last = len(window.session.character.events) - 1
    findings_button(window, "Approve: 39 CP overspent").click()
    window.basics.cp_earned.emit(500)
    findings_button(window, "Withdraw: No not enough cp warning now").click()
    assert window.session.character.events[last].approved == []


def test_the_list_keeps_its_place_after_approving(window: MainWindow):
    """With many findings, approving one near the bottom keeps the list scrolled
    where it was, and the focus on the next row's Approve."""
    for name in ("Small Shield Mastery", "Large Shield Mastery", "Staff Mastery"):
        step_button(window, name).click()  # each overspent

    panel = window.findings_panel
    scroll = panel.findChild(QScrollArea)
    assert scroll is not None
    scroll.setVisible(True)  # open the list
    QApplication.processEvents()
    bar = scroll.verticalScrollBar()
    assert bar.maximum() > 0
    bar.setValue(bar.maximum())
    where = bar.value()
    approves = [b for b in panel.findChildren(QPushButton) if b.text() == "Approve"]
    approves[-2].setFocus()
    approves[-2].click()
    QApplication.processEvents()
    assert bar.value() == where  # (the range grows: the row moves to Approved)
    focused = QApplication.focusWidget()
    assert isinstance(focused, QPushButton)
    assert focused.text() == "Approve"


def test_the_open_list_can_be_dragged_taller(window: MainWindow):
    """Open, the findings can be dragged taller than they start (well beyond two
    findings); closed, they're only their bar."""
    window.resize(1000, 900)
    panel = window.findings_panel
    splitter = window.side_splitter
    closed = splitter.sizes()[1]
    assert closed <= panel.minimumSizeHint().height() + 10  # just the bar
    panel.set_open(True)
    QApplication.processEvents()
    total = sum(splitter.sizes())
    splitter.setSizes([total - 560, 560])
    QApplication.processEvents()
    scroll = panel.findChild(QScrollArea)
    assert scroll is not None
    assert scroll.height() > 450
    panel.set_open(False)
    QApplication.processEvents()
    assert splitter.sizes()[1] == closed


def test_approving_a_runs_overspend_approves_every_point(window: MainWindow):
    """Life points bought past the CP earned give one overspend row; Approve puts
    the approval on every point's event."""
    step_button(window, "Double Strength").click()  # 14 + 50 of 70 CP: 6 left
    for _ in range(3):
        step_button(window, "Enhance Life: 3 more").click()  # 9 points at 1 CP

    rows = [
        b
        for b in window.findings_panel.findChildren(QPushButton)
        if b.text() == "Approve"
    ]
    overspend = [b for b in rows if "overspent" in b.accessibleName()]
    assert len(overspend) == 1
    overspend[0].click()
    points = [
        e
        for e in window.session.character.events
        if isinstance(e, Buy) and isinstance(e.purchase, StatPurchase)
    ]
    assert [e.approved for e in points] == [[]] * 6 + [["not_enough_cp"]] * 3


def test_a_long_finding_does_not_widen_the_sheet(window: MainWindow):
    """The closed bar shows the most serious finding, cut short to fit: its text
    doesn't set the sheet's least width (a long one gave it 672 px, so the
    window couldn't give the left panel its room)."""
    panel = window.findings_panel
    assert "Fist Expertise needs Advanced Training" in panel.bar_text()
    width = panel.fontMetrics().horizontalAdvance(panel.bar_text())
    assert panel.minimumSizeHint().width() < width
    assert panel.minimumSizeHint().width() < 200


def test_a_finding_of_two_lines_shows_on_one(qapp: object):
    """The closed bar is one line high: a finding of several lines (an item's
    problems of one check, joined) shows on one, not cut through the middle."""
    panel = FindingsPanel()
    row = FindingRow(
        severity=Severity.WARNING,
        message="first problem\nsecond problem",
        indexes=[],
        event_title="Ring",
        check="equipment",
        item=0,
    )
    panel.show_findings([row], [])
    assert panel.bar_text().endswith("first problem / second problem")


def test_approving_leaves_the_pages_as_they_are(window: MainWindow):
    """An approval changes no price, step or sheet value: the skill pages aren't
    rebuilt (the whole window was, which made Approve slow), only the findings."""
    pages = window.findChildren(SkillPage)
    findings_button(window, "Approve").click()
    assert window.findChildren(SkillPage) == pages
    assert findings_button(window, "Withdraw")
