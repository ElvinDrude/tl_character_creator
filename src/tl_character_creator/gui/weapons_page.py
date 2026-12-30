"""The character sheet's Weapons tab: a card per weapon in the inventory (and claws
from Claw Hand), each way it's used with its damage as carried, how that's made up,
and the what-if rows, a row picked shown in its place; weapons to add, edit and
remove (user, 2026-12-29)."""

from __future__ import annotations

from functools import partial

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from ..character.inventory import ItemKind
from ..rules.equipment import DamageType
from .glyphs import DOT, MINUS
from .page_parts import heading, muted_label, page_body, plain_label
from .sheet_page import CaseTable, SheetPage, moved_place, showing
from .sheet_view import DamageShown, ModeShown, WeaponCard, WeaponsView

CLAWS_KEY = -1
"""The claws' card in `WeaponsPage.chosen` (they're no inventory item)."""


class WeaponsPage(SheetPage[WeaponsView]):
    """The Weapons tab."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """An empty page, until it's given what to show."""
        super().__init__(parent)
        self.chosen: dict[tuple[int, DamageType], int] = {}
        """The row shown for each weapon used each way (by its place in the
        inventory; claws: `CLAWS_KEY`), if not the first."""

    def reset(self) -> None:
        """Show each weapon's first row (as carried)."""
        self.chosen = {}

    def item_removed(self, index: int) -> None:
        """Keep each weapon's rows with the weapon, after one is taken out."""
        self.chosen = {
            (place, damage): row
            for (key, damage), row in self.chosen.items()
            if (place := moved_place(key, index)) is not None
        }

    def build(self, view: WeaponsView) -> QWidget:
        """The tab's contents."""
        body, layout = page_body("Weapons", "panelTitle")
        if not view.cards:
            empty = QLabel("No weapons yet: add the weapons the character carries.")
            empty.setObjectName("muted")
            layout.addWidget(empty)

        for card in view.cards:
            layout.addWidget(self._card(card))

        add = self.add_button(ItemKind.WEAPON)
        layout.addWidget(add, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addStretch(1)
        return body

    def _card(self, card: WeaponCard) -> QFrame:
        """A weapon's card: the item (to edit or remove), then each way it's used."""
        frame = QFrame()
        frame.setObjectName("weaponCard")
        frame.setAccessibleName(card.title)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(10, 8, 10, 8)
        if card.item is not None:
            layout.addWidget(self.item_row(card.item))
        else:
            title = plain_label(card.title)
            title.setObjectName("detailTitle")
            layout.addWidget(title)

        key = card.item.index if card.item is not None else CLAWS_KEY
        for mode in card.modes:
            if len(card.modes) > 1:
                layout.addWidget(heading(mode.damage_type))

            layout.addWidget(self._mode(key, card.title, mode))

        return frame

    def _mode(self, key: int, title: str, mode: ModeShown) -> QWidget:
        """A weapon used one way: the row picked (the first: as carried), then the
        what-if rows to pick from."""
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        chosen = self.chosen.get((key, mode.damage_type), 0)
        if chosen >= len(mode.cases):
            chosen = 0

        shown = mode.cases[chosen]
        layout.addWidget(_damage(title, mode.damage_type, shown, chosen > 0))
        if len(mode.cases) > 1:
            table = CaseTable(
                f"{title} ({mode.damage_type}) with castings",
                ("Lasts", "Castings and abilities", "Damage"),
                [(c.duration or "", c.label, _short(c)) for c in mode.cases],
                chosen,
            )
            table.picked.connect(partial(self._pick, key, mode.damage_type))
            layout.addWidget(table)

        return box

    def _pick(self, key: int, damage_type: DamageType, row: int) -> None:
        """Show a weapon's row."""
        if row != self.chosen.get((key, damage_type), 0):
            self.chosen[(key, damage_type)] = row
            self.rebuild()


def _damage(
    title: str, damage_type: DamageType, shown: DamageShown, picked: bool
) -> QWidget:
    """A weapon's damage one way: the number, its Power calls, and how it's made
    up."""
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(2)
    number = QLabel(f"{shown.damage} Normal")
    number.setObjectName("damageValue")
    number.setAccessibleName(f"{title} ({damage_type}) damage {shown.damage}")
    layout.addWidget(number)
    if shown.power:
        layout.addWidget(plain_label("Power: " + ", ".join(shown.power)))

    if picked:
        layout.addWidget(showing(shown.label, shown.duration))

    soft = " (Soft: no bruising)" if shown.soft else ""
    made = [f"{damage_type}{soft}"]
    made += [
        f"{p.source} {_signed(p.amount) if i else p.amount}"
        for i, p in enumerate(shown.parts)
    ]
    meta = muted_label(f" {DOT} ".join(made))
    layout.addWidget(meta)
    if shown.surprise:
        layout.addWidget(plain_label(shown.surprise))

    return box


def _signed(amount: int) -> str:
    """A part after the first, with its sign: "+4", or a minus sign for "-2"."""
    return f"+{amount}" if amount >= 0 else f"{MINUS}{-amount}"


def _short(case: DamageShown) -> str:
    """A row's damage in short: "13, Fire 8"."""
    return ", ".join([str(case.damage), *case.power])
