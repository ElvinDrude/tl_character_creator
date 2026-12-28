"""A skill tab's page: its ladders as rows of steps to click, and its stat rows."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QLabel,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..character.identity import normalise
from ..engine import Purchase, StatPurchase
from ..rules.stats import Stat, ThresholdStat
from .catalogue import Ladder, SkillTab, StatRow, Step, StepStatus
from .flashing import flash
from .flow import flow_widget

NAME_WIDTH = 200
"""Width of the ladders' name column, in pixels."""

STAT_STEPS: dict[ThresholdStat, tuple[int, ...]] = {
    Stat.LIFE: (1, 3),
    Stat.MANA: (1, 5, 10),
    Stat.STANDING: (1, 5, 10),
}
"""How many points a stat's buttons buy or remove at once: Life is often bought in
threes, Mana and Standing in fives and tens (user, 2026-12-28)."""


@dataclass(frozen=True)
class Place:
    """Where a skill page is: kept across a refresh, which rebuilds the page."""

    scroll: int
    focused: str | None
    """The accessible name of the step focused (e.g. "Staff Specialisation")."""


class SkillPage(QScrollArea):
    """One category of the skill table. Clicking a step asks to buy it (with the
    steps below it) or remove it (with the steps above it). The page is worked out
    and built the first time it's shown (or asked for), so a refresh only builds
    the tab in view."""

    buy = Signal(object)
    """The purchases to buy, in order (`list[Purchase]`)."""
    remove = Signal(object)
    """The events to remove (`list[int]`)."""

    def __init__(
        self, category: str, load: Callable[[], SkillTab], parent: QWidget | None = None
    ) -> None:
        """A page for `category`, whose tab `load` works out when it's needed."""
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.category = category
        self._load = load
        self._loaded = False
        self._targets: list[tuple[Purchase, QWidget]] = []

    def ensure_loaded(self) -> None:
        """Work out and build the page, if that hasn't been done yet."""
        if not self._loaded:
            self._loaded = True
            self.show_tab(self._load())

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 (Qt's name)
        """Build the page the first time it's shown."""
        self.ensure_loaded()
        super().showEvent(event)

    def show_tab(self, tab: SkillTab) -> None:
        """Show this tab's ladders (replacing what was shown)."""
        self._targets: list[tuple[Purchase, QWidget]] = []
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(16, 12, 16, 16)
        title = QLabel(tab.category)
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        layout.addWidget(_legend())
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        grid.setColumnMinimumWidth(0, NAME_WIDTH)
        grid.setColumnStretch(1, 1)
        for row, ladder in enumerate(tab.ladders):
            grid.addWidget(
                _name(ladder.title, ladder.note), row, 0, Qt.AlignmentFlag.AlignTop
            )
            grid.addWidget(self._ladder(ladder), row, 1)

        start = len(tab.ladders)
        for offset, stat in enumerate(tab.stats):
            grid.addWidget(_name(stat.title, None), start + offset, 0)
            grid.addWidget(self._stat(stat), start + offset, 1)

        layout.addLayout(grid)
        if tab.elsewhere:
            later = QLabel("Not in this tab yet: " + ", ".join(tab.elsewhere) + ".")
            later.setObjectName("muted")
            later.setWordWrap(True)
            layout.addWidget(later)

        layout.addStretch(1)
        self.setWidget(body)

    def place(self) -> Place:
        """Where the page is: its scroll position, and the step focused (if any)."""
        if not self._loaded:
            return Place(scroll=0, focused=None)

        focused = QApplication.focusWidget()
        name = None
        if isinstance(focused, QToolButton) and self.isAncestorOf(focused):
            name = focused.accessibleName()

        return Place(scroll=self.verticalScrollBar().value(), focused=name)

    def can_reveal(self, purchase: Purchase) -> bool:
        """Whether this page shows `purchase` (a step, or a stat's points)."""
        self.ensure_loaded()
        return self._target(purchase) is not None

    def reveal(self, purchase: Purchase) -> None:
        """Scroll to the step (or the stat's points) that `purchase` is, focus it
        and flash it."""
        target = self._target(purchase)
        if target is None:
            return

        self.ensureWidgetVisible(target)
        target.setFocus(Qt.FocusReason.OtherFocusReason)
        flash(target, "found")

    def _target(self, purchase: Purchase) -> QWidget | None:
        """The widget that stands for `purchase` (a step's button, a stat's
        points), if the page has one."""
        wanted = normalise(purchase)
        for shown, button in self._targets:
            if isinstance(wanted, StatPurchase) and isinstance(shown, StatPurchase):
                if wanted.stat == shown.stat:
                    return button
            elif normalise(shown) == wanted:
                return button

        return None

    def go_to(self, place: Place) -> None:
        """Go back to a place on (the previous version of) the page: the same scroll
        position, and the same step focused. The scrolling waits until the page has
        been laid out."""
        self.ensure_loaded()
        if place.focused is not None:
            for button in self.findChildren(QToolButton):
                if button.accessibleName() == place.focused:
                    button.setFocus(Qt.FocusReason.OtherFocusReason)
                    break

        bar = self.verticalScrollBar()
        bar.setValue(place.scroll)
        QTimer.singleShot(0, lambda: bar.setValue(place.scroll))

    def _ladder(self, ladder: Ladder) -> QWidget:
        """A ladder's steps as buttons that wrap onto more rows when narrow."""
        buttons = [self._step(ladder, i) for i in range(len(ladder.steps))]
        return flow_widget(list(buttons))

    def _step(self, ladder: Ladder, index: int) -> QToolButton:
        """One step's button: what it is, what it costs, and what a click does."""
        step = ladder.steps[index]
        button = QToolButton()
        cost = "–" if step.cost is None else f"{step.cost} CP"
        label = step.label or ("Owned" if step.owned else "Buy")
        mark = {"request": " REF", "approval": " !"}.get(_flag(step), "")
        button.setText(f"{label}{mark}\n{cost}")
        button.setProperty("status", _status_property(ladder, index))
        button.setProperty("flag", _flag(step))
        button.setToolTip(_tooltip(ladder, index))
        button.setAccessibleName(step.name)
        self._targets.append((step.purchase, button))
        if step.status is StepStatus.OWNED:
            events = ladder.to_remove(index)
            button.clicked.connect(lambda: self.remove.emit(events))
        elif step.status is StepStatus.AVAILABLE:
            wanted: list[Purchase] = [s.purchase for s in ladder.to_buy(index)]
            if wanted:
                button.clicked.connect(lambda: self.buy.emit(wanted))
            else:
                button.setEnabled(False)
        else:
            button.setEnabled(step.status is StepStatus.FREE)

        return button

    def _stat(self, stat: StatRow) -> QWidget:
        """A stat row: remove points, the points bought, buy points (by the
        stat's steps, e.g. 1 or 3 for Life), wrapping when narrow."""
        steps = STAT_STEPS[stat.stat]
        points = QLabel(str(stat.points))
        points.setAccessibleName(f"{stat.title}: points")
        points.setFocusPolicy(Qt.FocusPolicy.ClickFocus)  # Show can focus it
        self._targets.append((stat.purchase(), points))
        points.setObjectName("statPoints")
        points.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note = QLabel("" if stat.cost is None else f"next point {stat.cost} CP")
        note.setObjectName("muted")
        widgets: list[QWidget] = [
            *(self._less(stat, count) for count in reversed(steps)),
            points,
            *(self._more(stat, count) for count in steps),
            note,
        ]
        return flow_widget(widgets)

    def _less(self, stat: StatRow, count: int) -> QToolButton:
        """A button removing the last `count` points bought (if there are as
        many)."""
        button = QToolButton()
        button.setText(f"−{count}")
        button.setAccessibleName(f"{stat.title}: {count} less")
        button.setToolTip(f"Remove the last {_points(count)} bought.")
        last = stat.indexes[-count:]
        button.setEnabled(len(stat.indexes) >= count)
        button.clicked.connect(lambda: self.remove.emit(last))
        return button

    def _more(self, stat: StatRow, count: int) -> QToolButton:
        """A button buying `count` more points, with their total price."""
        button = QToolButton()
        button.setText(f"+{count}")
        button.setAccessibleName(f"{stat.title}: {count} more")
        total = stat.cost_of(count)
        button.setEnabled(total is not None)
        if total is not None:
            button.setToolTip(f"Buy {_points(count)}: {total} CP.")

        wanted: list[Purchase] = [stat.purchase()] * count
        button.clicked.connect(lambda: self.buy.emit(wanted))
        return button


def _legend() -> QWidget:
    """What the step colours and marks mean."""
    samples: list[QWidget] = []
    for text, status in (("Owned", "owned"), ("Next", "next"), ("Locked", "locked")):
        sample = QToolButton()
        sample.setText(text)
        sample.setProperty("status", status)
        sample.setEnabled(status != "locked")
        sample.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        samples.append(sample)

    note = QLabel(
        "! needs approval · REF needs the Character Ref · click a later step to buy "
        "every step up to it, an owned step to remove it and those above"
    )
    note.setObjectName("muted")
    note.setWordWrap(True)
    holder = QWidget()
    layout = QVBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 6)
    layout.addWidget(flow_widget(samples, spacing=8))
    layout.addWidget(note)
    return holder


def _name(title: str, note: str | None) -> QLabel:
    """A ladder's name, with its cost formula under it if it has one."""
    label = QLabel(title if note is None else f"{title}<br><small>{note}</small>")
    label.setObjectName("ladderName")
    label.setWordWrap(True)
    label.setMaximumWidth(NAME_WIDTH)
    return label


def _points(count: int) -> str:
    """A count of points (e.g. "1 point", "3 points")."""
    return f"{count} point{'s' if count != 1 else ''}"


def _status_property(ladder: Ladder, index: int) -> str:
    """The style a step's button takes: owned, next (the lowest not owned), locked,
    or available."""
    step = ladder.steps[index]
    if step.owned:
        return "owned"

    if step.status is StepStatus.LOCKED:
        return "locked"

    first = next((i for i, s in enumerate(ladder.steps) if not s.owned), None)
    return "next" if index == first else "available"


def _flag(step: Step) -> str:
    """The mark on a step: "request", "approval" (another warning), or none."""
    if step.owned:
        return ""

    if step.request:
        return "request"

    return "approval" if step.warnings else ""


def _tooltip(ladder: Ladder, index: int) -> str:
    """A step's tooltip: its name, then what clicking does, then its blocks and
    warnings."""
    step = ladder.steps[index]
    lines = [f"<b>{step.name}</b>"]
    if step.status is StepStatus.OWNED:
        lines.append(
            f"Owned (cost {step.cost} CP). Click to remove it"
            + (" and the steps above it." if len(ladder.to_remove(index)) > 1 else ".")
        )
    elif step.status is StepStatus.FREE:
        lines.append("Owned for nothing (the race's, a guild's or a grant).")
    elif step.status is StepStatus.AVAILABLE:
        wanted = ladder.to_buy(index)
        total = sum(s.cost or 0 for s in wanted)
        if len(wanted) > 1:
            parts = " + ".join(f"{s.label} {s.cost}" for s in wanted)
            lines.append(f"Click to buy {parts} = {total} CP.")
        elif wanted:
            lines.append(f"Click to buy it: {total} CP.")
        else:
            lines.append("A step below it is locked.")

    lines += [f"Blocked: {b}" for b in step.blocks]
    lines += [f"Needs approval: {w}" for w in step.warnings]
    return "<br>".join(lines)
