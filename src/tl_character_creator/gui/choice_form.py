"""The card for adding to a row bought once per choice: the row's form (an Adept's
ability and weapon or chain, a trap, two armours, the castings to combine ...),
and what the purchase chosen would cost, or why it can't be bought."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from html import escape
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..character import Buy, FreeSource, GrantFree
from ..character.state import CharacterState
from ..engine import (
    CastingPurchase,
    CombinedPurchase,
    CostEngine,
    Purchase,
    SkillPurchase,
)
from ..engine.details import (
    AdeptDetail,
    ArmourPairDetail,
    BackgroundDetail,
    FavouredDetail,
    WeaponDetail,
)
from ..rules.backgrounds import BACKGROUND_LEVELS
from ..rules.weapons import WeaponType
from .catalogue import Step, StepStatus
from .choice_rows import (
    ADEPT_CHAINS,
    ChoiceRow,
    RowKind,
    adept_abilities,
    adept_chains,
    adept_weapon_types,
    armours,
    background_skills,
    combinable,
    favoured_weapon_types,
    free_background_levels,
    known_chains,
    subdue_weapon_types,
    why_not_free,
)
from .glyphs import DASH

Price = Callable[[Purchase], Step]
"""What a purchase would cost the character, as a step (`catalogue.offer`)."""


class ChoiceForm(QWidget):
    """The fields a choice row's purchase needs, and its price."""

    changed = Signal()
    """The purchase chosen (or whether it can be bought) changed."""

    def __init__(
        self,
        row: ChoiceRow,
        state: CharacterState,
        engine: CostEngine,
        price: Price,
        parent: QWidget | None = None,
    ) -> None:
        """A form for adding to `row`, priced by `price`."""
        super().__init__(parent)
        self._row = row
        self._state = state
        self._engine = engine
        self._price = price
        self._form = QFormLayout()
        self._boxes: dict[str, QComboBox] = {}
        self._values: dict[str, list[Any]] = {}
        """Each list's values, by position (Qt hands back item data as its own
        types: a weapon type came back a plain string)."""
        self._weapon: QLineEdit | None = None
        self._parts: QListWidget | None = None
        self._empty: str | None = None
        """Why nothing can be chosen (e.g. no spells known to combine)."""
        self.free: QCheckBox | None = None
        """A background skill level taken as one of the free ones (Backgrounds)."""
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.TextFormat.RichText)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self._form)
        layout.addWidget(self.summary)
        self._build()
        self._show()
        first = next(iter(self._boxes.values()), None) or self._weapon or self._parts
        if first is not None:
            self.setFocusProxy(first)

    def box(self, name: str) -> QComboBox:
        """One of the form's lists, by its field name (e.g. "Ability")."""
        return self._boxes[name]

    @property
    def parts(self) -> QListWidget | None:
        """The castings (or traps) to combine, ticked (a combining row)."""
        return self._parts

    @property
    def weapon(self) -> QLineEdit | None:
        """The weapon's name (a Favoured / Chosen Weapon)."""
        return self._weapon

    def purchase(self) -> Purchase | None:
        """The purchase the fields make (None: not complete, e.g. fewer than two
        castings ticked)."""
        row = self._row
        kind = row.kind
        if self._empty is not None:
            return None

        if kind is RowKind.ADEPT:
            return self._adept()

        if kind is RowKind.FAVOURED:
            name = self._weapon.text().strip() if self._weapon else ""
            detail = FavouredDetail(
                type=self._picked("Weapon style"), weapon=name or None
            )
            return SkillPurchase(skill=row.skill, detail=detail)

        if kind is RowKind.SUBDUE:
            detail = WeaponDetail(type=self._picked("Weapon type"))
            return SkillPurchase(skill=row.skill, detail=detail)

        if kind is RowKind.BACKGROUND:
            detail = BackgroundDetail(name=self._picked("Skill"))
            level = self._picked("Level")
            return SkillPurchase(skill=row.skill, level=level, detail=detail)

        if kind is RowKind.ARMOUR_PAIR:
            pair = (self._picked("First armour"), self._picked("Second armour"))
            return SkillPurchase(skill=row.skill, detail=ArmourPairDetail(armours=pair))

        if kind is RowKind.USE:
            return SkillPurchase(skill=row.skill)

        ticked = self._ticked()
        if len(ticked) < 2:
            return None

        return CombinedPurchase(skill=row.skill, parts=ticked)

    def step(self) -> Step | None:
        """The purchase chosen, priced (None: not complete)."""
        purchase = self.purchase()
        return None if purchase is None else self._price(purchase)

    def event_made(self) -> Buy | GrantFree | None:
        """The purchase chosen, as an event: bought, or a free background level
        (None: not complete)."""
        purchase = self.purchase()
        if purchase is None:
            return None

        if self._taken_free():
            return GrantFree(purchase=purchase, source=FreeSource.BACKGROUND)

        return Buy(purchase=purchase)

    def _taken_free(self) -> bool:
        """Whether a background level is taken as a free one."""
        free = self.free
        return free is not None and free.isEnabled() and free.isChecked()

    def _free_offered(self) -> None:
        """Offer a free level for the background skill picked if it can be one
        (ticked, as a new character's are free), or say why not."""
        free = self.free
        if free is None:
            return

        name = self._picked("Skill") or ""
        why_not = why_not_free(self._state, self._engine, name)
        left, allowed = free_background_levels(self._state)
        free.blockSignals(True)
        free.setEnabled(why_not is None)
        free.setChecked(why_not is None)
        free.setText(
            f"Free: one of the background's free levels ({left} of {allowed} left)"
            if why_not is None
            else f"Not free: {why_not}"
        )
        free.blockSignals(False)
        self._show()  # the summary follows the box (its signal was blocked)

    def can_buy(self) -> bool:
        """Whether the purchase chosen can be bought (warnings need approving
        later, but don't stop it)."""
        step = self.step()
        return step is not None and step.status is StepStatus.AVAILABLE

    def _build(self) -> None:
        """The fields for the row's kind."""
        row = self._row
        kind = row.kind
        if kind is RowKind.ADEPT:
            abilities = adept_abilities(self._engine, row.title)
            self._add_box(
                "Ability", [(f"{a.name} (level {a.level})", a) for a in abilities]
            )
            self.box("Ability").currentIndexChanged.connect(self._ability_changed)
            if row.title in ADEPT_CHAINS:
                chains = known_chains(
                    self._state, self._engine, ADEPT_CHAINS[row.title]
                )
                if not chains:
                    kind_name = ADEPT_CHAINS[row.title].value
                    self._empty = f"No {kind_name}s known yet: learn one first."

                self._add_box("Chain", [])
                self._ability_changed()
            elif row.title != "Armour Adept":
                self._add_box("Weapon type", [])
                self._ability_changed()
        elif kind is RowKind.FAVOURED:
            self._add_box("Weapon style", _types(favoured_weapon_types()))
            self._weapon = QLineEdit()
            self._weapon.setAccessibleName("Weapon")
            self._weapon.setPlaceholderText("e.g. Uklor's Revenge")
            self._weapon.textChanged.connect(self._show)
            self._form.addRow("Weapon", self._weapon)
        elif kind is RowKind.SUBDUE:
            types = subdue_weapon_types(self._state, self._engine)
            self._add_box("Weapon type", _types(types))
        elif kind is RowKind.BACKGROUND:
            names = background_skills(self._state, self._engine)
            self._add_box("Skill", [(name, name) for name in names])
            levels = [
                (step.value, index) for index, step in enumerate(BACKGROUND_LEVELS)
            ]
            self._add_box("Level", levels)
            self.free = QCheckBox("Free: one of the background's free levels")
            self.free.setAccessibleName("Free")
            self.free.toggled.connect(self._show)
            self._form.addRow("", self.free)
            self.box("Skill").currentIndexChanged.connect(self._free_offered)
            self._free_offered()
        elif kind is RowKind.ARMOUR_PAIR:
            names = [(name, name) for name in dict.fromkeys(armours(self._state))]
            self._add_box("First armour", names)
            self._add_box("Second armour", names)
        elif kind is RowKind.USE:
            pass  # nothing to name: one more use
        else:
            self._build_parts()

    def _build_parts(self) -> None:
        """A combining row's list of castings (or traps) owned, to tick two or more
        of."""
        found = combinable(self._state, self._engine, self._row.title)
        self._parts = QListWidget()
        self._parts.setAccessibleName("Parts")
        for name, part in found:
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, part)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self._parts.addItem(item)

        self._parts.itemChanged.connect(self._show)
        if not found:
            self._empty = "Nothing owned to combine yet."

        self._form.addRow("Combine", self._parts)

    def _add_box(self, name: str, items: Sequence[tuple[str, object]]) -> None:
        """A list of choices, each a label and its value."""
        box = QComboBox()
        box.setAccessibleName(name)
        box.addItems([label for label, _ in items])
        self._values[name] = [value for _, value in items]
        box.currentIndexChanged.connect(self._show)
        self._boxes[name] = box
        self._form.addRow(name, box)

    def _ability_changed(self) -> None:
        """An Adept's ability changed: offer the weapon types (Weapon Adept) or
        chains known (Magic / Miracle Adept) it can be bought for."""
        ability = self._picked("Ability")
        name = ability.name if ability else ""
        if "Weapon type" in self._boxes:
            types = adept_weapon_types(self._engine, name) if ability else []
            self._refill("Weapon type", [(t.value, t) for t in types])
        elif "Chain" in self._boxes:
            chains = adept_chains(self._state, self._engine, self._row.title, name)
            self._refill("Chain", [(f"{c} ({lst})", (lst, c)) for lst, c in chains])

        self._show()

    def _refill(self, name: str, items: Sequence[tuple[str, object]]) -> None:
        """Offer other choices in a list, keeping the one picked if it's still
        offered."""
        box = self._boxes[name]
        kept = self._picked(name)
        values = [value for _, value in items]
        box.blockSignals(True)
        box.clear()
        box.addItems([label for label, _ in items])
        self._values[name] = values
        box.setCurrentIndex(values.index(kept) if kept in values else 0)
        box.blockSignals(False)

    def _adept(self) -> SkillPurchase | None:
        """An Adept purchase from the fields."""
        ability = self._picked("Ability")
        if ability is None:
            return None

        if "Weapon type" in self._boxes:
            detail = AdeptDetail(ability=ability.name, type=self._picked("Weapon type"))
        elif "Chain" in self._boxes:
            picked = self._picked("Chain")
            if picked is None:  # no chain known it can apply to
                return None

            casting_list, chain = picked
            detail = AdeptDetail(
                ability=ability.name, casting_list=casting_list, chain=chain
            )
        else:
            detail = AdeptDetail(ability=ability.name)

        return SkillPurchase(skill=self._row.skill, level=ability.level, detail=detail)

    def _picked(self, name: str) -> Any:
        """A field's value (None: the list is empty)."""
        values = self._values.get(name, [])
        index = self._boxes[name].currentIndex() if name in self._boxes else -1
        return values[index] if 0 <= index < len(values) else None

    def _ticked(self) -> list[CastingPurchase | SkillPurchase]:
        """The parts ticked, in the list's order."""
        if self._parts is None:
            return []

        items = [self._parts.item(i) for i in range(self._parts.count())]
        return [
            item.data(Qt.ItemDataRole.UserRole)
            for item in items
            if item.checkState() is Qt.CheckState.Checked
        ]

    def _show(self) -> None:
        """Show what the purchase chosen costs, or why it can't be bought."""
        if self._empty is not None:
            self.summary.setText(escape(self._empty))
            self.changed.emit()
            return

        step = self.step()
        purchase = self.purchase()
        if step is None or purchase is None:
            ability = self._picked("Ability") if "Chain" in self._boxes else None
            self.summary.setText(
                f"No chain known that {ability.name} can apply to."
                if ability is not None
                else "Tick two or more to combine."
            )
        else:
            uses = len(self._state.all_owned(purchase)) if self._row.repeated else 0
            text = _summary(step, uses)
            if self._taken_free() and not step.owned:
                text = text.replace(
                    f"<b>Cost: {step.cost} CP</b>",
                    "<b>Free</b> (a background level)",
                )

            if step.owned and self._row.kind is RowKind.FAVOURED:
                text += (
                    "<br>A second weapon of this style needs its own name (e.g. "
                    '"Sword, left hand"), or none.'
                )

            self.summary.setText(text)

        self.changed.emit()


def _types(types: list[WeaponType]) -> list[tuple[str, object]]:
    """Weapon types as a list's items."""
    return [(t.value, t) for t in types]


def _summary(step: Step, uses: int) -> str:
    """A purchase's price, or that it's owned already, and its blocks and
    warnings; for a use bought again and again, how many are owned (`uses`)."""
    if step.owned:
        lines = ["<b>Owned already.</b>"]
    else:
        cost = DASH if step.cost is None else f"{step.cost} CP"
        lines = [f"<b>Cost: {cost}</b>"]
        if uses:
            lines.append(f"{uses} owned already: this is one more use per hour.")

    lines += [f"Blocked: {escape(b)}" for b in step.blocks]
    lines += [f"Needs approval: {escape(w)}" for w in step.warnings]
    return "<br>".join(lines)
