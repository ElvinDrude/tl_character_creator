"""A skill tab's page: its ladders as rows of steps to click, and its stat rows. A
casting tab (Magic, Religious) also has a Path to pick for miracles, its other
skills, then a row of lists to choose from (schools, or the Path's lists or Sects)
and the chosen list's ladders under headings."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from html import escape

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import (
    QPalette,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..character import Buy, GrantFree
from ..character.identity import normalise
from ..engine import Purchase, StatPurchase
from ..rules.castings import CastingKind
from ..rules.stats import Stat, ThresholdStat
from .catalogue import (
    CastingChoice,
    Ladder,
    SkillTab,
    StatRow,
    Step,
    StepStatus,
    cost_text,
    finding_lines,
    tab_title,
)
from .choice_rows import ChoiceRow, RowKind, Uses
from .combos import path_box, picked_path
from .flashing import flash
from .flow import flow_widget
from .glyphs import DASH, ELLIPSIS, LOCKED_SAMPLE, MINUS, NEXT_SAMPLE, TIMES
from .level_grid import LevelGrid
from .page_parts import heading, page_body
from .step_button import TAG_RISE, StepButton
from .style import OWNED_COLOUR, accent_line

NAME_WIDTH = 200
"""Width of the ladders' name column, in pixels."""

USES_GAP = 14
"""Between one thing's uses (with its - and +) and the next's, so that its + and
the next one's - don't run together (pixels)."""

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
    focused: Purchase | str | None
    """What was focused: a step (or a stat's points, an owned choice) by what it
    stands for, as names can repeat (e.g. a spell and a skill both "Transcend
    Armour 1"), or another button by its accessible name (e.g. "Add Favoured
    Weapon")."""


class SkillPage(QScrollArea):
    """One category of the skill table. Clicking a step asks to buy it (with the
    steps below it) or remove it (with the steps above it). The page is worked out
    and built the first time it's shown (or asked for), so a refresh only builds
    the tab in view."""

    buy = Signal(object)
    """The events adding what was chosen, in order (`list[Buy | GrantFree]`: bought,
    or taken as the guild's free skill)."""
    remove = Signal(object)
    """The events to remove (`list[int]`)."""
    choose = Signal(str)
    """Show another list (a casting tab): its name."""
    path = Signal(object)
    """The Path picked (a miracle tab; `str | None`, as `BasicsPage.path`)."""
    add_choice = Signal(object)
    """The card for adding to a row bought once per choice is asked for (its
    `ChoiceRow`)."""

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

    @property
    def loaded(self) -> bool:
        """Whether the page has been worked out and built."""
        return self._loaded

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
        body, layout = page_body(tab_title(tab.category))
        layout.addWidget(_legend(self.palette()))
        if tab.kind is CastingKind.MIRACLE:
            layout.addWidget(self._path_picker(tab.created_path))

        if tab.kind is not None:
            layout.addWidget(heading(f"Other {tab.category.lower()} skills"))

        layout.addLayout(self._grid(tab.ladders, tab.stats, tab.choice_rows))
        if tab.kind is None:
            self._sections(tab, layout)
        else:
            self._casting_lists(tab, layout)

        if tab.elsewhere:
            later = QLabel("Not in this tab yet: " + ", ".join(tab.elsewhere) + ".")
            later.setObjectName("muted")
            later.setWordWrap(True)
            layout.addWidget(later)

        layout.addStretch(1)
        self.setWidget(body)

    def _casting_lists(self, tab: SkillTab, layout: QVBoxLayout) -> None:
        """A casting tab's lists to choose from, just above the chosen list's
        sections (the tab's other skills, above them, don't depend on the list
        chosen: user, 2026-12-29)."""
        if tab.lists:
            chips = [
                self._chip(choice, choice.name == tab.chosen) for choice in tab.lists
            ]
            layout.addWidget(flow_widget(list(chips), spacing=6))
        elif tab.kind is CastingKind.MIRACLE:
            note = QLabel("Choose a Path to see its miracles.")
            note.setObjectName("muted")
            layout.addWidget(note)

        self._sections(tab, layout)

    def _sections(self, tab: SkillTab, layout: QVBoxLayout) -> None:
        """A tab's sections, each under its heading: a casting tab's chosen list,
        or the Traps (castings and traps in level columns)."""
        for section in tab.sections:
            layout.addWidget(heading(section.title))
            if section.note:
                note = QLabel(section.note)
                note.setObjectName("muted")
                note.setWordWrap(True)
                layout.addWidget(note)

            if _levelled(section.ladders):
                layout.addWidget(self._level_grid(section.ladders))
            else:
                layout.addLayout(self._grid(section.ladders, []))

    def _path_picker(self, path: str | None) -> QWidget:
        """The Path followed from creation, as in Basics: picking one sets it."""
        box = path_box(path)
        box.activated.connect(lambda: self.path.emit(picked_path(box)))
        label = QLabel("Path at creation")
        label.setObjectName("ladderName")
        label.setMinimumWidth(NAME_WIDTH)
        return flow_widget([label, box])

    def _chip(self, choice: CastingChoice, chosen: bool) -> QToolButton:
        """A list to choose: its name, where it stands in the order (e.g.
        "Primary"), its ritual level and what is owned of it."""
        button = QToolButton()
        facts = [choice.place]
        if choice.ritual is not None:
            facts.append(f"ritual {choice.ritual}")

        if choice.owned:
            facts.append(f"{choice.owned} owned")

        button.setText(f"{choice.name}\n{', '.join(facts)}")
        button.setAccessibleName(f"{choice.name} list")
        button.setToolTip(f"<b>{choice.name}</b><br>{escape(choice.note)}")
        button.setCheckable(True)
        button.setChecked(chosen)
        button.setProperty("chip", True)
        button.clicked.connect(lambda: self.choose.emit(choice.name))
        return button

    def _level_grid(self, ladders: list[Ladder]) -> LevelGrid:
        """Casting lines in level columns (`LevelGrid`)."""
        lines = [
            (
                _name(ladder.title, ladder.note, locked_reason(ladder)),
                [self._step(ladder, i) for i in range(len(ladder.steps))],
            )
            for ladder in ladders
        ]
        return LevelGrid(lines, NAME_WIDTH)

    def _grid(
        self,
        ladders: list[Ladder],
        stats: list[StatRow],
        choice_rows: list[ChoiceRow] | None = None,
    ) -> QGridLayout:
        """Ladders, stat rows and choice rows, each a name and its steps, with a
        faint rule between rows (a ladder may wrap onto several lines)."""
        rows: list[tuple[QLabel, QWidget]] = [
            (
                _name(ladder.title, ladder.note, locked_reason(ladder)),
                self._ladder(ladder),
            )
            for ladder in ladders
        ]
        rows += [(_name(stat.title, None), self._stat(stat)) for stat in stats]
        rows += [
            (_name(row.title, row.note), self._choice_row(row))
            for row in choice_rows or []
        ]
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(5)
        grid.setColumnMinimumWidth(0, NAME_WIDTH)
        grid.setColumnStretch(1, 1)
        for number, (name, steps) in enumerate(rows):
            if number:
                grid.addWidget(_rule(), 2 * number - 1, 0, 1, 2)

            grid.addWidget(name, 2 * number, 0, Qt.AlignmentFlag.AlignTop)
            grid.addWidget(steps, 2 * number, 1)

        return grid

    def _choice_row(self, row: ChoiceRow) -> QWidget:
        """A row bought once per choice: a button for each purchase owned (click
        to remove it), then "Add..." for the card. A row bought again and again
        shows each thing it's for once, with its count and - / + (`_uses`); one
        with nothing to choose (Lethal Strike) has no "Add..." once it has a use
        (user, 2026-12-29)."""
        buttons: list[QWidget] = []
        if row.repeated:
            buttons += [self._uses(uses) for uses in row.uses]

        for bought in [] if row.repeated else row.bought:
            paid = "free" if bought.free or not bought.cost else f"{bought.cost} CP"
            button = StepButton(bought.label, paid, "")
            button.setProperty("status", "owned")
            button.setAccessibleName(bought.name)
            self._targets.append((bought.purchase, button))
            if not bought.removable:
                button.setToolTip(
                    f"<b>{escape(bought.name)}</b><br>Owned for nothing (a grant)."
                )
            else:
                paid = "free" if bought.free else f"cost {bought.cost} CP"
                button.setToolTip(
                    f"<b>{escape(bought.name)}</b><br>Owned ({paid}). "
                    "Click to remove it."
                )
                index = bought.index
                button.clicked.connect(lambda _=False, i=index: self.remove.emit([i]))

            buttons.append(button)

        if not (row.kind is RowKind.USE and row.uses):  # nothing else to choose
            add = QPushButton(f"Add{ELLIPSIS}")
            add.setAccessibleName(f"Add {row.title}")
            add.setToolTip(f"Choose what to buy {row.title} for, and buy it")
            if row.closed is not None:  # its card would have nothing to offer
                add.setEnabled(False)
                add.setToolTip(f"Can't add {row.title} yet: it {row.closed}.")

            add.clicked.connect(lambda: self.add_choice.emit(row))
            buttons.append(add)

        return flow_widget(buttons, spacing=USES_GAP if row.repeated else 4)

    def _uses(self, uses: Uses) -> QWidget:
        """One thing a row is bought for again and again: one less (the last use
        bought), its uses and their cost, one more (at its price, or why not)."""
        less = QToolButton()
        less.setText(MINUS)
        less.setAccessibleName(f"{uses.name}: one less")
        less.setEnabled(bool(uses.removable))
        less.setToolTip("Remove the last use bought.")
        last = uses.removable[-1:]
        less.clicked.connect(lambda: self.remove.emit(last))
        shown = StepButton(uses.label, f"{TIMES}{uses.count}, {uses.cost} CP", "")
        shown.setProperty("status", "owned")
        shown.setAccessibleName(uses.name)
        shown.setToolTip(
            f"<b>{escape(uses.name)}</b><br>{uses.count} "
            f"use{'s' if uses.count != 1 else ''} per hour, {uses.cost} CP in all."
        )
        self._targets.append((uses.purchase, shown))
        more = QToolButton()
        more.setText("+")
        more.setAccessibleName(f"{uses.name}: one more")
        if uses.next_cost is None:
            more.setEnabled(False)
            reasons = "<br>".join(escape(b) for b in uses.next_blocks)
            more.setToolTip(f"Can't buy another use:<br>{reasons}")
        else:
            tip = [f"Buy another use: {uses.next_cost} CP."]
            tip += [f"Needs approval: {escape(w)}" for w in uses.next_warnings]
            more.setToolTip("<br>".join(tip))

        wanted = [Buy(purchase=uses.purchase)]
        more.clicked.connect(lambda: self.buy.emit(wanted))
        holder = QWidget()
        layout = QHBoxLayout(holder)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(_centred(less))
        layout.addWidget(shown)
        layout.addWidget(_centred(more))
        return holder

    def place(self) -> Place:
        """Where the page is: its scroll position, and the step focused (if any)."""
        if not self._loaded:
            return Place(scroll=0, focused=None)

        focused = QApplication.focusWidget()
        found: Purchase | str | None = None
        if isinstance(focused, QToolButton) and self.isAncestorOf(focused):
            shown = (p for p, widget in self._targets if widget is focused)
            found = next(shown, focused.accessibleName())

        return Place(scroll=self.verticalScrollBar().value(), focused=found)

    def can_reveal(self, purchase: Purchase) -> bool:
        """Whether this page shows `purchase` (a step, or a stat's points)."""
        self.ensure_loaded()
        return self._target(purchase) is not None

    def reveal(self, purchase: Purchase) -> None:
        """Scroll to the step (or the stat's points) that `purchase` is, focus it
        and flash it. The scrolling is done again once the page has been laid out:
        a page just rebuilt has no positions yet, and the place it was at (put
        back by `go_to`, also once laid out) mustn't scroll it away again."""
        target = self._target(purchase)
        if target is None:
            return

        self.ensureWidgetVisible(target)
        QTimer.singleShot(0, target, lambda: self.ensureWidgetVisible(target))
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
        if isinstance(place.focused, str):
            buttons = self.findChildren(QToolButton)
            named = (b for b in buttons if b.accessibleName() == place.focused)
            found = next(named, None)
        elif place.focused is not None:
            found = self._target(place.focused)
        else:
            found = None

        if found is not None:
            found.setFocus(Qt.FocusReason.OtherFocusReason)

        bar = self.verticalScrollBar()
        bar.setValue(place.scroll)
        QTimer.singleShot(0, lambda: bar.setValue(place.scroll))

    def _ladder(self, ladder: Ladder) -> QWidget:
        """A ladder's steps as buttons that wrap onto more rows when narrow."""
        buttons = [self._step(ladder, i) for i in range(len(ladder.steps))]
        return flow_widget(list(buttons))

    def _step(self, ladder: Ladder, index: int) -> StepButton:
        """One step's button: what it is, what it costs, and what a click does."""
        step = ladder.steps[index]
        cost = cost_text(step.cost)
        if step.free is not None:  # not priced: free if it can be taken now
            cost = "free" if step.status is StepStatus.AVAILABLE else DASH
        elif step.owned and step.cost == 0:
            cost = "free"

        label = step.label or ("Owned" if step.owned else "Buy")
        # a ladder saying why it's locked needs no LOCK on its steps (nothing above
        # a locked step can be bought; each step's tooltip has its own reason)
        said = step.tag == "LOCK" and locked_reason(ladder) is not None
        button = StepButton(label, cost, "" if said else step.tag, step.level)
        button.setProperty("status", _status_property(ladder, index))
        button.setToolTip(_tooltip(ladder, index))
        button.setAccessibleName(step.name)
        self._targets.append((step.purchase, button))
        if step.status is StepStatus.OWNED:
            events = ladder.to_remove(index)
            button.clicked.connect(lambda: self.remove.emit(events))
        elif step.status is StepStatus.AVAILABLE:
            wanted = ladder.events(index)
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
        button.setObjectName("statStep")
        button.setText(f"{MINUS}{count}")
        button.setAccessibleName(f"{stat.title}: {count} less")
        button.setToolTip(f"Remove the last {_points(count)} bought.")
        last = stat.indexes[-count:]
        button.setEnabled(len(stat.indexes) >= count)
        button.clicked.connect(lambda: self.remove.emit(last))
        return button

    def _more(self, stat: StatRow, count: int) -> QToolButton:
        """A button buying `count` more points, with their total price."""
        button = QToolButton()
        button.setObjectName("statStep")
        button.setText(f"+{count}")
        button.setAccessibleName(f"{stat.title}: {count} more")
        total = stat.cost_of(count)
        button.setEnabled(total is not None)
        if total is not None:
            button.setToolTip(f"Buy {_points(count)}: {total} CP.")

        wanted = [Buy(purchase=stat.purchase())] * count
        button.clicked.connect(lambda: self.buy.emit(wanted))
        return button


def _legend(palette: QPalette) -> QLabel:
    """What the step colours and tags mean, on one line of plain text (samples
    that aren't buttons, so they don't look clickable); "Next" in the accent's line
    colour for the theme (`palette`)."""
    owned = (
        f"<span style='background:{OWNED_COLOUR}; color:white'>&nbsp;Owned&nbsp;</span>"
    )
    next_ = (
        f"<span style='color:{accent_line(palette)}; font-weight:600'>"
        f"{NEXT_SAMPLE} Next</span>"
    )
    legend = QLabel(
        f"{owned} &nbsp; {next_} &nbsp; {LOCKED_SAMPLE} Locked &nbsp; REF: ask the "
        "Character Ref &nbsp; !: needs approval &nbsp; R40: needs Rank 40"
    )
    legend.setObjectName("muted")
    legend.setToolTip(  # how a click works: on each step's tooltip too
        "Click a later step to buy every step up to it, or an owned step to remove "
        "it and those above."
    )
    return legend


def _centred(button: QToolButton) -> QWidget:
    """A - or + button, centred on the frame of the entry beside it (which starts
    below its tag's rise)."""
    holder = QWidget()
    layout = QVBoxLayout(holder)
    layout.setContentsMargins(0, TAG_RISE, 0, 0)
    layout.addWidget(button, 0, Qt.AlignmentFlag.AlignVCenter)
    return holder


def _levelled(ladders: list[Ladder]) -> bool:
    """Whether every step of these ladders is a casting with a level (a section
    shown in level columns)."""
    return bool(ladders) and all(
        step.level is not None for ladder in ladders for step in ladder.steps
    )


def _rule() -> QFrame:
    """A faint line between two rows."""
    rule = QFrame()
    rule.setObjectName("rowRule")
    rule.setFixedHeight(1)
    return rule


def _name(title: str, note: str | None, locked: str | None = None) -> QLabel:
    """A ladder's name, with its cost formula under it (muted) if it has one, and
    why it's locked if it is (`locked_reason`)."""
    muted = QApplication.palette().color(QPalette.ColorRole.PlaceholderText).name()
    lines = [escape(title)]
    lines += [note] if note is not None else []
    lines += [f"Locked: {escape(locked)}"] if locked is not None else []
    under = "<br>".join(
        f"<span style='color:{muted}; font-weight:400'>{line}</span>"
        for line in lines[1:]
    )
    label = QLabel("<br>".join([lines[0], under]) if under else lines[0])
    label.setObjectName("ladderName")
    label.setWordWrap(True)
    label.setMaximumWidth(NAME_WIDTH)
    return label


def locked_reason(ladder: Ladder) -> str | None:
    """Why a ladder can't be gone up, said once beside its name: the first block of
    its lowest step not owned, if that's locked other than by Rank (its steps then
    drop their LOCK tags, keeping their Rank ones: e.g. Creature Lore, needing
    Recognise Creature Specialisation)."""
    step = next((s for s in ladder.steps if not s.owned), None)
    if step is None or step.tag != "LOCK" or not step.blocks:
        return None

    return step.blocks[0]


def _points(count: int) -> str:
    """A count of points (e.g. "1 point", "3 points")."""
    return f"{count} point{'s' if count != 1 else ''}"


def _free_line(step: Step) -> str:
    """Whose free skill a step taken free is (e.g. "Furs/Leather Proficiency: free
    from the Wardens.")."""
    return escape(f"{step.name}: {step.free.text if step.free else ''}.")


def _status_property(ladder: Ladder, index: int) -> str:
    """The style a step's button takes: owned, next (the lowest not owned), locked,
    or available."""
    step = ladder.steps[index]
    if step.owned:
        return "owned"

    if step.status is StepStatus.LOCKED:
        return "locked"

    if not any(s.owned for s in ladder.steps):  # not started: nothing is next
        return "available"

    first = next((i for i, s in enumerate(ladder.steps) if not s.owned), None)
    return "next" if index == first else "available"


def _tooltip(ladder: Ladder, index: int) -> str:
    """A step's tooltip: its name, then what clicking does, then its blocks and
    warnings."""
    step = ladder.steps[index]
    lines = [f"<b>{step.name}</b>"]
    if step.level is not None:
        lines.append(f"Level {step.level}")

    if step.status is StepStatus.OWNED:
        paid = "free" if step.cost == 0 else f"cost {step.cost} CP"
        lines.append(
            f"Owned ({paid}). Click to remove it"
            + (" and the steps above it." if len(ladder.to_remove(index)) > 1 else ".")
        )
    elif step.status is StepStatus.FREE:
        lines.append("Owned for nothing (the race's, Kingdom Favour's or a grant).")
    elif step.status is StepStatus.AVAILABLE:
        wanted = ladder.to_buy(index)
        free = [isinstance(e, GrantFree) for e in ladder.events(index)]
        taken = list(zip(wanted, free, strict=True))
        paid = [s.paid(is_free) for s, is_free in taken]  # None: can't be priced
        total = cost_text(None if None in paid else sum(p or 0 for p in paid))
        if len(wanted) > 1:
            parts = " + ".join(
                f"{s.label} {'free' if is_free else cost_text(p)}"
                for (s, is_free), p in zip(taken, paid, strict=True)
            )
            lines.append(f"Click to buy {parts} = {total}.")
        elif wanted and free[0]:
            lines.append("Click to take it free.")
        elif wanted:
            lines.append(f"Click to buy it: {total}.")
        else:
            lines.append("A step below it is locked.")

        lines += [_free_line(s) for s, is_free in taken if is_free]

    lines += finding_lines(step.blocks, step.warnings)
    return "<br>".join(lines)
