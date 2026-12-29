"""The card for adding or editing an inventory item (a weapon, a piece of armour, a
shield, or something worn for its castings): its kind, name, quality and what else
its kind has, and the spells and miracles it holds."""

from __future__ import annotations

from functools import partial

from pydantic import ValidationError
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..character.inventory import (
    ArmourItem,
    Item,
    ItemCasting,
    ItemKind,
    ShieldItem,
    WeaponFocus,
    WeaponItem,
    WornItem,
)
from ..character.whatif.weapons import CLAWS
from ..rules.dataset import DataSet
from ..rules.equipment import BodyLocation, ItemUse, Material, Quality
from .glyphs import ELLIPSIS

KIND_NAMES = {
    ItemKind.WEAPON: "weapon",
    ItemKind.ARMOUR: "armour",
    ItemKind.SHIELD: "shield",
    ItemKind.WORN: "worn item",
}
"""Each kind of item in words, for the card's title (e.g. "Add armour")."""

NAME_HINTS = {
    ItemKind.WEAPON: "Optional, e.g. Uklor's Revenge",
    ItemKind.ARMOUR: "Optional",
    ItemKind.SHIELD: "Optional",
    ItemKind.WORN: "Required, e.g. Ring of Strength",
}
"""What the name field says while it's empty."""

OWN_MATERIAL = "Its kind's own"
"""The material list's entry for a weapon made of its kind's default material."""

NO_FOCUS = "No"
FOCUS_NAMES = {
    None: NO_FOCUS,
    WeaponFocus.FAVOURED: "Favoured Weapon",
    WeaponFocus.CHOSEN: "Chosen Weapon",
}
"""Whether a weapon is the character's Favoured or Chosen Weapon, in words."""

BODY_PLACES = {
    BodyLocation.HEAD: (0, 1),
    BodyLocation.LEFT_ARM: (1, 0),
    BodyLocation.CHEST: (1, 1),
    BodyLocation.RIGHT_ARM: (1, 2),
    BodyLocation.LEFT_LEG: (2, 0),
    BodyLocation.RIGHT_LEG: (2, 2),
}
"""Where each location's box goes in the armour's "covers" grid (row, column): as
the body is drawn, Left Arm on the left (the design)."""

PROBLEM_WIDTH = 480
"""The widest a problem's text makes the card, in pixels (it wraps)."""

MOST_CHARGES = 100
MOST_AREA = 40.0
"""The largest shield area offered, in square feet."""


class ItemForm(QWidget):
    """An inventory item's fields, for a new item of `kind` or one being edited."""

    changed = Signal()
    """A field changed (the item may now be complete, or not)."""

    def __init__(
        self,
        kind: ItemKind,
        dataset: DataSet,
        item: Item | None = None,
        dedicated_elsewhere: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        """A form for an item of `kind`, filled in from `item` if editing one;
        `dedicated_elsewhere`: another weapon is dedicated (only one can be)."""
        super().__init__(parent)
        self._kind = kind
        self._dataset = dataset
        self._covered = item.locations if isinstance(item, ArmourItem) else []
        self._approved = list(item.approved) if item is not None else []
        """An item edited keeps the warnings approved on it (as an event edited
        does); one no warning needs then is listed as not needed."""
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        self.kind_box: QComboBox | None = None
        self.material: QComboBox | None = None
        self.focus: QComboBox | None = None
        self.dedicated: QCheckBox | None = None
        self.covers: dict[BodyLocation, QCheckBox] = {}
        self.lower_dexterity: QSpinBox | None = None
        self.lower_casting: QSpinBox | None = None
        self.area: QDoubleSpinBox | None = None
        self.quality: QComboBox | None = None
        if kind is ItemKind.WEAPON:
            weapons = [w.name for w in dataset.weapons if w.name != CLAWS]
            self.kind_box = _combo("Weapon", weapons)  # claws: Claw Hand's only
            form.addRow("Weapon", self.kind_box)
        elif kind is ItemKind.ARMOUR:
            self.kind_box = _combo("Armour", [a.name for a in dataset.armours])
            form.addRow("Armour", self.kind_box)
        elif kind is ItemKind.SHIELD:
            self.area = QDoubleSpinBox()
            self.area.setAccessibleName("Area")
            self.area.setRange(0.5, MOST_AREA)
            self.area.setSingleStep(0.5)
            self.area.setDecimals(1)
            self.area.setSuffix(" sq ft")
            self.area.setValue(4.0)
            form.addRow("Area", self.area)

        self.name = QLineEdit()
        self.name.setAccessibleName("Name")
        self.name.setPlaceholderText(NAME_HINTS[kind])
        form.addRow("Name", self.name)
        if kind is not ItemKind.WORN:
            self.quality = _combo("Quality", list(Quality))
            form.addRow("Quality", self.quality)

        if kind is ItemKind.WEAPON:
            self.material = _combo("Material", [OWN_MATERIAL, *_materials()])
            form.addRow("Material", self.material)
            self.focus = _combo("Favoured or Chosen", list(FOCUS_NAMES.values()))
            form.addRow("Favoured or Chosen", self.focus)
            self.dedicated = QCheckBox("Dedicated (a Paladin's main weapon)")
            self.dedicated.setAccessibleName("Dedicated")
            if dedicated_elsewhere:
                self.dedicated.setEnabled(False)
                self.dedicated.setToolTip(
                    "Another weapon is dedicated: only one can be"
                )

            form.addRow("", self.dedicated)

        if kind is ItemKind.ARMOUR:
            form.addRow("Covers", self._covers_grid())
            self.lower_dexterity = _small_number("Lower Dexterity Penalty")
            self.lower_casting = _small_number("Lower Casting Penalty")
            form.addRow("Quality spent on", QLabel("(what isn't adds protection)"))
            form.addRow("Lower Dexterity Penalty", self.lower_dexterity)
            form.addRow("Lower Casting Penalty", self.lower_casting)

        self.castings = CastingsEditor(dataset)
        self.problem = QLabel()
        self.problem.setObjectName("problem")
        self.problem.setTextFormat(Qt.TextFormat.PlainText)
        self.problem.setWordWrap(True)
        self.problem.setMaximumWidth(PROBLEM_WIDTH)
        self.problem.hide()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(form)
        layout.addWidget(self.castings)
        layout.addWidget(self.problem)
        if item is not None:
            self._fill(item)

        self._connect()
        self._quality_changed()
        self.setFocusProxy(self.kind_box or self.area or self.name)

    def show_problem(self, problem: str | None) -> None:
        """Say why the item can't be kept as it is (None: it can)."""
        self.problem.setText(problem or "")
        self.problem.setVisible(problem is not None)

    def item_made(self) -> Item | None:
        """The item as filled in (None: incomplete, e.g. armour covering nothing,
        a worn item with no name or no casting)."""
        name = self.name.text().strip() or None
        castings = self.castings.castings()
        quality = Quality(self.quality.currentText()) if self.quality else None
        try:
            return self._made(name, castings, quality)
        except (ValidationError, ValueError):
            return None

    def _made(
        self, name: str | None, castings: list[ItemCasting], quality: Quality | None
    ) -> Item | None:
        """The item from the fields (a `ValidationError` for one the model refuses)."""
        common = {"name": name, "castings": castings, "approved": self._approved}
        if quality is not None:
            common["quality"] = quality

        if self._kind is ItemKind.WEAPON:
            assert self.kind_box and self.material and self.focus and self.dedicated
            material = self.material.currentText()
            return WeaponItem.model_validate(
                {
                    **common,
                    "weapon": self.kind_box.currentText(),
                    "material": Material.DEFAULT
                    if material == OWN_MATERIAL
                    else Material(material),
                    "focus": _focus(self.focus.currentText()),
                    "dedicated": self.dedicated.isChecked(),
                }
            )

        if self._kind is ItemKind.ARMOUR:
            assert self.kind_box and self.lower_dexterity and self.lower_casting
            return ArmourItem.model_validate(
                {
                    **common,
                    "armour": self.kind_box.currentText(),
                    "locations": self._locations(),
                    "lower_dexterity_penalty": self.lower_dexterity.value(),
                    "lower_casting_penalty": self.lower_casting.value(),
                }
            )

        if self._kind is ItemKind.SHIELD:
            assert self.area
            return ShieldItem.model_validate({**common, "area": self.area.value()})

        if name is None:
            return None

        return WornItem(name=name, castings=castings, approved=self._approved)

    def _locations(self) -> list[BodyLocation]:
        """The locations ticked: those of the piece being edited in its order (so an
        unchanged piece comes back the same), then any others."""
        ticked = {p for p, box in self.covers.items() if box.isChecked()}
        kept = [p for p in self._covered if p in ticked]
        return kept + [p for p in BodyLocation if p in ticked and p not in kept]

    def _covers_grid(self) -> QWidget:
        """A box to tick for each body location, laid out as the body."""
        grid = QWidget()
        layout = QGridLayout(grid)
        layout.setContentsMargins(0, 0, 0, 0)
        for location, (row, column) in BODY_PLACES.items():
            box = QCheckBox(location)
            box.setAccessibleName(f"Covers {location}")
            self.covers[location] = box
            layout.addWidget(box, row, column)

        return grid

    def _fill(self, item: Item) -> None:
        """Show an item being edited."""
        if not isinstance(item, WornItem):
            self.name.setText(item.name or "")
            if self.quality:
                self.quality.setCurrentText(item.quality)
        else:
            self.name.setText(item.name)

        if isinstance(item, WeaponItem):
            assert self.kind_box and self.material and self.focus and self.dedicated
            self.kind_box.setCurrentText(item.weapon)
            own = item.material is Material.DEFAULT
            self.material.setCurrentText(OWN_MATERIAL if own else item.material)
            self.focus.setCurrentText(FOCUS_NAMES[item.focus])
            self.dedicated.setChecked(item.dedicated)
        elif isinstance(item, ArmourItem):
            assert self.kind_box and self.lower_dexterity and self.lower_casting
            self.kind_box.setCurrentText(item.armour)
            for location, box in self.covers.items():
                box.setChecked(location in item.locations)

            self._quality_changed()
            self.lower_dexterity.setValue(item.lower_dexterity_penalty)
            self.lower_casting.setValue(item.lower_casting_penalty)
        elif isinstance(item, ShieldItem):
            assert self.area
            self.area.setValue(item.area)

        self.castings.show_castings(item.castings)

    def _connect(self) -> None:
        """Say when anything changes."""
        for box in (self.kind_box, self.material, self.focus, self.quality):
            if box is not None:
                box.currentIndexChanged.connect(self.changed)

        if self.quality is not None:
            self.quality.currentIndexChanged.connect(self._quality_changed)

        for check in [*self.covers.values(), self.dedicated]:
            if check is not None:
                check.toggled.connect(self.changed)

        for number in (self.lower_dexterity, self.lower_casting):
            if number is not None:
                number.valueChanged.connect(self.changed)

        if self.area is not None:
            self.area.valueChanged.connect(self.changed)

        self.name.textChanged.connect(self.changed)
        self.castings.changed.connect(self.changed)

    def _quality_changed(self) -> None:
        """Armour's quality bonus can be spent lowering its penalties: up to what
        its quality gives (none for Standard)."""
        if self.quality is None or self.lower_dexterity is None:
            return

        assert self.lower_casting
        bonus = self._dataset.quality.armour.get(Quality(self.quality.currentText()), 0)
        for number in (self.lower_dexterity, self.lower_casting):
            number.setMaximum(bonus)
            number.setEnabled(bonus > 0)


class CastingsEditor(QWidget):
    """The spells and miracles an item holds: each a list, an entry on it, how it's
    used (Permanent, Daily, Charged with its charges, Single Use)."""

    changed = Signal()

    def __init__(self, dataset: DataSet, parent: QWidget | None = None) -> None:
        """No castings yet."""
        super().__init__(parent)
        self._dataset = dataset
        self._lists = sorted(c.name for c in dataset.castings)
        self.rows: list[CastingRow] = []
        self._rows = QVBoxLayout()
        self._rows.setContentsMargins(0, 0, 0, 0)
        heading = QLabel("Castings held")
        heading.setObjectName("sectionTitle")
        self.add = QPushButton(f"Add casting{ELLIPSIS}")
        self.add.setAccessibleName("Add casting")
        self.add.clicked.connect(self.add_row)
        foot = QHBoxLayout()
        foot.addWidget(self.add)
        foot.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(heading)
        layout.addLayout(self._rows)
        layout.addLayout(foot)

    def castings(self) -> list[ItemCasting]:
        """The castings as filled in."""
        return [row.casting() for row in self.rows]

    def show_castings(self, castings: list[ItemCasting]) -> None:
        """Show an item's castings (for editing)."""
        for casting in castings:
            self.add_row().show_casting(casting)

    def add_row(self) -> CastingRow:
        """Add a row for another casting."""
        row = CastingRow(self._dataset, self._lists)
        row.changed.connect(self.changed)
        row.remove.clicked.connect(partial(self._remove, row))
        self.rows.append(row)
        self._rows.addWidget(row)
        self.changed.emit()
        return row

    def _remove(self, row: CastingRow) -> None:
        """Take a casting's row out."""
        self.rows.remove(row)
        row.setParent(None)
        row.deleteLater()
        self.changed.emit()


class CastingRow(QWidget):
    """One casting an item holds."""

    changed = Signal()

    def __init__(
        self, dataset: DataSet, lists: list[str], parent: QWidget | None = None
    ) -> None:
        """A row for a casting from one of `lists`."""
        super().__init__(parent)
        self._dataset = dataset
        self.casting_list = _combo("Casting list", lists)
        self.entry = QComboBox()
        self.entry.setAccessibleName("Casting")
        self.use = _combo("Use", list(ItemUse))
        self.charges = QSpinBox()
        self.charges.setAccessibleName("Charges")
        self.charges.setRange(0, MOST_CHARGES)
        self.charges.setPrefix("Charges ")
        self.remove = QPushButton("Remove")
        self.remove.setAccessibleName("Remove casting")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        for widget in (self.casting_list, self.entry, self.use, self.charges):
            layout.addWidget(widget)

        layout.addWidget(self.remove)
        self._list_picked()
        self._use_picked()
        self.casting_list.currentIndexChanged.connect(self._list_picked)
        self.use.currentIndexChanged.connect(self._use_picked)
        for box in (self.casting_list, self.entry, self.use):
            box.currentIndexChanged.connect(self.changed)

        self.charges.valueChanged.connect(self.changed)

    def casting(self) -> ItemCasting:
        """The casting as filled in."""
        use = ItemUse(self.use.currentText())
        return ItemCasting(
            casting_list=self.casting_list.currentText(),
            entry=self.entry.currentText(),
            use=use,
            charges=self.charges.value() if use is ItemUse.CHARGED else 0,
        )

    def show_casting(self, casting: ItemCasting) -> None:
        """Show a casting held (for editing)."""
        self.casting_list.setCurrentText(casting.casting_list)
        self.entry.setCurrentText(casting.entry)
        self.use.setCurrentText(casting.use)
        self.charges.setValue(casting.charges)

    def _list_picked(self) -> None:
        """Offer the entries of the list picked."""
        listed = self._dataset.casting_list(self.casting_list.currentText())
        self.entry.clear()
        self.entry.addItems([e.name for line in listed.lines for e in line.entries])

    def _use_picked(self) -> None:
        """Only a Charged casting has charges."""
        self.charges.setEnabled(self.use.currentText() == ItemUse.CHARGED)


def _combo(name: str, items: list[str]) -> QComboBox:
    """A list to pick from, named for screen readers."""
    box = QComboBox()
    box.setAccessibleName(name)
    box.addItems(items)
    return box


def _small_number(name: str) -> QSpinBox:
    """A number of quality bonus points (0 up to the quality's)."""
    box = QSpinBox()
    box.setAccessibleName(name)
    box.setRange(0, 0)
    return box


def _materials() -> list[str]:
    """The materials an item can be made of other than its kind's (not fists' and
    claws' Body)."""
    return [m for m in Material if m not in (Material.DEFAULT, Material.BODY)]


def _focus(text: str) -> WeaponFocus | None:
    """The focus picked, from its words."""
    return next(f for f, words in FOCUS_NAMES.items() if words == text)
