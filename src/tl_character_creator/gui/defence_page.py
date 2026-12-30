"""The character sheet's Defence tab: the body diagram (Left Arm on the screen's
left, as drawn), each location opening to show how its protection is made up; Life,
Death Threshold, Willpower, Toughness and Dexterity, and the penalties that matter;
the what-if rows, a row picked shown on the diagram; and the armour worn, shields and
worn items, to add, edit and remove (user, 2026-12-29)."""

from __future__ import annotations

from functools import partial

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ..character.inventory import ItemKind
from ..rules.equipment import BodyLocation
from .glyphs import DOT
from .page_parts import heading, muted_label, page_body, plain_label, problem_label
from .sheet_page import CaseTable, SheetPage, moved, showing
from .sheet_view import (
    ArmourShown,
    DefenceView,
    LocationShown,
    Part,
    ShieldShown,
)

DIAGRAM_PLACES = {
    BodyLocation.HEAD: (0, 1),
    BodyLocation.LEFT_ARM: (1, 0),
    BodyLocation.CHEST: (1, 1),
    BodyLocation.RIGHT_ARM: (1, 3),
    BodyLocation.LEFT_LEG: (2, 1),
    BodyLocation.RIGHT_LEG: (2, 2),
}
"""Where each location's box goes on the diagram (row, column of four), as drawn
(Left Arm on the left): the head and chest over the middle two columns, the legs
under the chest."""

WIDE = {BodyLocation.HEAD, BodyLocation.CHEST}
"""The locations two columns wide."""


class DefencePage(SheetPage[DefenceView]):
    """The Defence tab."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """An empty page, until it's given what to show."""
        super().__init__(parent)
        self.chosen = 0
        """The armour row shown (0: as worn; else a what-if row)."""
        self.opened: set[BodyLocation] = set()
        """The locations whose make-up is shown."""
        self.shield_rows: dict[int, int] = {}
        """The row shown for each shield (by its place in the inventory)."""
        self.diagram: dict[BodyLocation, LocationBox] = {}

    def reset(self) -> None:
        """Show the armour as worn, no location opened, each shield's first row."""
        self.chosen = 0
        self.opened = set()
        self.shield_rows = {}

    def item_removed(self, index: int) -> None:
        """Keep each shield's row with the shield, after one is taken out."""
        self.shield_rows = moved(self.shield_rows, index)

    def build(self, view: DefenceView) -> QWidget:
        """The tab's contents."""
        if self.chosen >= len(view.armour):
            self.chosen = 0

        shown = view.armour[self.chosen]
        body, layout = page_body("Defence", "panelTitle")
        top = QHBoxLayout()
        top.addWidget(self._diagram(shown), 0, Qt.AlignmentFlag.AlignTop)
        top.addWidget(_stats(view, shown), 1, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(top)
        if self.chosen:
            layout.addWidget(showing(shown.label, shown.duration))

        for location in shown.locations:
            if location.location in self.opened:
                layout.addWidget(_details(location, shown.dexterity))

        for line in [*shown.reductions, *shown.notes]:
            layout.addWidget(plain_label(line))

        for problem in view.problems:
            layout.addWidget(problem_label(problem))

        if len(view.armour) > 1:
            layout.addWidget(heading("With castings"))
            table = CaseTable(
                "Armour with castings",
                ("Lasts", "Castings and abilities", "Protection"),
                [(a.duration or "", a.label, a.summary) for a in view.armour],
                self.chosen,
            )
            table.picked.connect(self._pick)
            layout.addWidget(table)

        layout.addWidget(heading("Armour worn"))
        layout.addWidget(self.item_rows(view.pieces, ItemKind.ARMOUR))
        layout.addWidget(heading("Shields"))
        for shield in view.shields:
            layout.addWidget(self._shield(shield))

        layout.addWidget(self.item_rows([], ItemKind.SHIELD))
        layout.addWidget(heading("Worn items"))
        layout.addWidget(self.item_rows(view.worn, ItemKind.WORN))
        if view.unknown:
            layout.addWidget(heading("Not in the rules data"))
            for item in view.unknown:
                layout.addWidget(self.item_row(item, editable=False))

        layout.addStretch(1)
        return body

    def _diagram(self, shown: ArmourShown) -> QWidget:
        """The body diagram: a box per location to open or close."""
        diagram = QWidget()
        diagram.setAccessibleName("Armour by body location")
        grid = QGridLayout(diagram)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(4)
        self.diagram = {}
        for location in shown.locations:
            opened = location.location in self.opened
            box = LocationBox(location, shown.dexterity, opened)
            box.toggled.connect(partial(self._toggle, location.location))
            row, column = DIAGRAM_PLACES[location.location]
            span = 2 if location.location in WIDE else 1
            grid.addWidget(box, row, column, 1, span)
            self.diagram[location.location] = box

        return diagram

    def _shield(self, shield: ShieldShown) -> QWidget:
        """A shield's row, with its Breakage Value and its what-if rows."""
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.item_row(shield.item))
        index = shield.item.index
        chosen = self.shield_rows.get(index, 0)
        if chosen >= len(shield.cases):
            chosen = 0

        case = shield.cases[chosen]
        step = shield.step or "no Proficiency"
        value = plain_label(
            f"Breaks on more than {case.breakage} Normal {DOT} {shield.size}, {step}"
        )
        value.setAccessibleName(f"{shield.item.label} breakage {case.breakage}")
        layout.addWidget(value)

        if len(shield.cases) > 1:
            table = CaseTable(
                f"{shield.item.label} with castings",
                ("Lasts", "Castings", "Breakage"),
                [(c.duration or "", c.label, str(c.breakage)) for c in shield.cases],
                chosen,
            )
            table.picked.connect(partial(self._pick_shield, index))
            layout.addWidget(table)

        return box

    def _toggle(self, location: BodyLocation) -> None:
        """Show or hide how a location's protection is made up."""
        self.opened ^= {location}
        self.rebuild()
        self.diagram[location].setFocus(Qt.FocusReason.OtherFocusReason)

    def _pick(self, row: int) -> None:
        """Show an armour row on the diagram."""
        if row != self.chosen:
            self.chosen = row
            self.rebuild()

    def _pick_shield(self, index: int, row: int) -> None:
        """Show a shield's row."""
        if row != self.shield_rows.get(index, 0):
            self.shield_rows[index] = row
            self.rebuild()


class LocationBox(QFrame):
    """A body location on the diagram: its name, Normal protection, then effective
    Dexterity and Power protection, a line each ("10", "+2 Dex", "+3 Power": user,
    2026-12-29);
    clicked (or Space / Enter), it opens or closes its make-up."""

    toggled = Signal()

    def __init__(
        self,
        location: LocationShown,
        dexterity: int,
        opened: bool,
        parent: QWidget | None = None,
    ) -> None:
        """A box for `location`, with the effective `dexterity` (the same for every
        location: it comes from the armour over them all), marked if `opened`."""
        super().__init__(parent)
        self.setObjectName("location")
        self.setProperty("open", opened)
        self.setProperty("halved", location.halved)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        name = QLabel(location.location)
        name.setObjectName("muted")
        normal = QLabel(str(location.normal))
        normal.setObjectName("locationValue")
        added = [  # a line each: an arm's box is narrow
            QLabel(f"+{n} {short}") for n, short, _ in _added(dexterity, location)
        ]
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(0)
        for label in (name, normal, *added):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(label)

        state = "shown" if opened else "hidden"
        spoken = "".join(f", {n} {word}" for n, _, word in _added(dexterity, location))
        halved = ", a piece without its skill" if location.halved else ""
        self.setAccessibleName(
            f"{location.location}: {location.normal} Normal{spoken}{halved}, "
            f"make-up {state}"
        )
        self.setToolTip("Click to show or hide how this is made up")

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (Qt's name)
        """Open or close."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.toggled.emit()
            return

        super().mousePressEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 (Qt's name)
        """Space or Enter opens or closes."""
        if event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.toggled.emit()
            return

        super().keyPressEvent(event)


def _stats(view: DefenceView, shown: ArmourShown) -> QWidget:
    """Life, Death Threshold, Willpower, Toughness and Dexterity, then the penalties
    that matter and effective Dexterity, each with how it's worked out."""
    box = QWidget()
    grid = QGridLayout(box)
    grid.setContentsMargins(12, 0, 0, 0)
    rows = [(name, str(value), "") for name, value in view.stats]
    rows += [(p.name, str(p.value), p.how) for p in shown.penalties]
    rows.append(("Effective Dexterity", str(shown.dexterity), shown.dexterity_how))
    for row, (name, value, how) in enumerate(rows):
        grid.addWidget(QLabel(name), row, 0)
        number = QLabel(value)
        number.setObjectName("statValue")
        number.setAccessibleName(f"{name} {value}")
        grid.addWidget(number, row, 1)
        if how:
            note = muted_label(how)
            grid.addWidget(note, row, 2)

    grid.setColumnStretch(2, 1)
    return box


def _added(dexterity: int, location: LocationShown) -> list[tuple[int, str, str]]:
    """What a location shows after its Normal protection, if any: effective
    Dexterity, then Power protection, each with its short and full name."""
    return [
        (amount, short, word)
        for amount, short, word in (
            (dexterity, "Dex", "Dexterity"),
            (location.power, "Power", "Power"),
        )
        if amount
    ]


def _details(location: LocationShown, dexterity: int) -> QFrame:
    """How a location's protection is made up."""
    card = QFrame()
    card.setObjectName("detail")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(10, 6, 10, 6)
    added = "".join(f" + {n} {word}" for n, _, word in _added(dexterity, location))
    title = QLabel(f"{location.location}: {location.normal} Normal{added}")
    title.setObjectName("detailTitle")
    layout.addWidget(title)
    parts: list[Part] = location.parts or [Part(source="No armour", amount=0)]
    for part in parts:
        line = QHBoxLayout()
        line.addWidget(plain_label(part.source), 1)
        line.addWidget(QLabel(str(part.amount)))
        layout.addLayout(line)

    return card
