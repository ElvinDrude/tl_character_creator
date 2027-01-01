"""The Kingdom Favour tab (650; R128-R135): Favour due from Rank, adjustments (given
or withheld beyond it, R133), the boons it was spent on, the balance, and the Hero
Abilities held (from Favour, a GM, or a Spiritual Influence). Its buttons ask the
window for the cards that add to it; Remove takes an event off the timeline."""

from __future__ import annotations

from functools import partial

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..rules.favour import FAVOUR_EVERY
from .favour import FavourView, LedgerLine
from .glyphs import ELLIPSIS
from .page_parts import empty_layout, heading, muted_label, page_body, plain_label


class FavourPage(QWidget):
    """The character's Kingdom Favour, with buttons to adjust it, spend it, and
    record a Hero Ability a GM granted."""

    adjust = Signal()
    """The card for Favour given or withheld is asked for."""
    spend = Signal()
    """The card for a boon is asked for."""
    grant = Signal()
    """The card for a Hero Ability granted by a GM is asked for."""
    remove = Signal(int)
    """An adjustment, boon or grant is to go (its event's index)."""

    def __init__(self) -> None:
        """An empty page."""
        super().__init__()
        body, layout = page_body("Kingdom Favour")
        layout.addWidget(
            muted_label(
                f"A character gains Kingdom Favour equal to their Rank / "
                f"{FAVOUR_EVERY}; more can be given, or some withheld, for their "
                "behaviour. It's spent on boons, during downtime. Restricted boons "
                "(Special Tuition (Restricted), Hero Ability, Restoration of the "
                "Spirit) need the Character Refs' approval."
            )
        )
        self._adjust = QPushButton(f"Adjust{ELLIPSIS}")
        self._adjust.setToolTip("Kingdom Favour given or withheld, and why")
        self._spend = QPushButton(f"Spend{ELLIPSIS}")
        self._spend.setToolTip("Spend Kingdom Favour on a boon")
        self._grant = QPushButton(f"Hero Ability from a GM{ELLIPSIS}")
        self._grant.setToolTip("A Hero Ability granted by a GM, not bought with Favour")
        self._adjust.setAccessibleName("Adjust Kingdom Favour")
        self._spend.setAccessibleName("Spend Kingdom Favour")
        self._grant.setAccessibleName("Hero Ability from a GM")
        self._adjust.clicked.connect(self.adjust)
        self._spend.clicked.connect(self.spend)
        self._grant.clicked.connect(self.grant)
        buttons = QHBoxLayout()
        for button in (self._spend, self._adjust, self._grant):
            buttons.addWidget(button)

        buttons.addStretch(1)
        self._ledger = QGridLayout()
        self._ledger.setHorizontalSpacing(12)
        self._ledger.setColumnStretch(1, 1)
        self._heroes = QGridLayout()
        self._heroes.setHorizontalSpacing(12)
        self._heroes.setColumnStretch(1, 1)
        layout.addLayout(buttons)
        layout.addLayout(self._ledger)
        layout.addWidget(heading("Hero Abilities"))
        layout.addLayout(self._heroes)
        layout.addStretch(1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(body)

    def show_favour(self, shown: FavourView) -> None:
        """Show the ledger and the Hero Abilities."""
        empty_layout(self._ledger)
        row = 0
        due = QLabel(f"From Rank {shown.rank} (Rank / {FAVOUR_EVERY})")
        self._ledger.addWidget(due, row, 0, 1, 2)
        self._ledger.addWidget(_number(shown.due, signed=False), row, 2)
        for line in shown.adjustments:
            row += 1
            self._line(row, line, signed=True)

        for line in shown.spent:
            row += 1
            self._line(row, line.model_copy(update={"favour": -line.favour}), True)

        row += 1
        balance = QLabel("Left to spend" if shown.balance >= 0 else "Overspent")
        balance.setObjectName("ladderName")
        self._ledger.addWidget(balance, row, 0, 1, 2)
        self._ledger.addWidget(_number(abs(shown.balance), signed=False), row, 2)
        empty_layout(self._heroes)
        if not shown.heroes:
            self._heroes.addWidget(muted_label("None."), 0, 0)

        for row, hero in enumerate(shown.heroes):
            self._heroes.addWidget(plain_label(f"{hero.name} ({hero.tier} KF)"), row, 0)
            said = f"{hero.source}: {hero.note}" if hero.note else hero.source
            self._heroes.addWidget(muted_label(said), row, 1)
            if hero.granted is not None:  # (a boon's goes with the boon)
                remove = self._remove_button(hero.name, hero.granted)
                self._heroes.addWidget(remove, row, 2)

    def _line(self, row: int, line: LedgerLine, signed: bool) -> None:
        """An adjustment or a boon: what, why (if noted), the Favour, and Remove."""
        self._ledger.addWidget(plain_label(line.text), row, 0)
        self._ledger.addWidget(muted_label(line.note or ""), row, 1)
        self._ledger.addWidget(_number(line.favour, signed=signed), row, 2)
        named = f"{line.text} {line.favour:+d}" + (
            f": {line.note}" if line.note else ""
        )
        self._ledger.addWidget(self._remove_button(named, line.index), row, 3)

    def _remove_button(self, what: str, index: int) -> QPushButton:
        """A button taking an event off the timeline."""
        button = QPushButton("Remove")
        button.setAccessibleName(f"Remove {what}")
        button.clicked.connect(partial(self.remove.emit, index))
        return button


def _number(favour: int, signed: bool) -> QLabel:
    """Kingdom Favour, right-aligned (signed: with + for a gain)."""
    label = QLabel(f"{favour:+d}" if signed else str(favour))
    label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    return label
