"""The Basics tab: who the character is (name, race, class, background, Path, guild,
Guild Rank, CP earned), and the card for choosing a guild."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..character import Created, GuildJoining
from ..engine import CostEngine
from ..rules.castings import Availability
from ..rules.effects import ChoiceTiming
from ..rules.guilds import DEFENDERS, Guild, GuildKind
from ..rules.paths import NATURE, PATHS
from .view import Summary

NO_BACKGROUND = "None"
NO_PATH = "None yet (set by the first miracle)"
NO_GUILD = "No guild"
JOINING_TIMES = (ChoiceTiming.ON_JOINING, ChoiceTiming.ON_FIRST_JOINING)
"""Guild choices made on joining, so asked for on the guild card (the rest are made
later, as events of their own)."""


class BasicsPage(QWidget):
    """Who the character is. The name and CP earned are typed; background and Path
    are picked; the guild is changed on a card (`change_guild`), and Guild Rank set
    while in one."""

    rename = Signal(str)
    cp_earned = Signal(int)
    """The CP earned asked for (see `Session.set_cp_earned`)."""
    background = Signal(object)
    """The background picked (`str | None`)."""
    path = Signal(object)
    """The Path picked (`str | None`)."""
    change_guild = Signal()
    """The guild card is asked for."""
    guild_rank = Signal(int)
    """The Guild Rank asked for (see `Session.set_guild_rank`)."""

    def __init__(self, backgrounds: list[str]) -> None:
        """An empty page offering these backgrounds."""
        super().__init__()
        self._name = QLineEdit()
        self._name.setAccessibleName("Name")
        self._name.setMinimumWidth(280)
        self._name.editingFinished.connect(self._send_name)
        self._shown_name = ""
        self._race = QLabel()
        self._classes = QLabel()
        self._background = QComboBox()
        self._background.setAccessibleName("Background")
        self._background.addItems([NO_BACKGROUND, *backgrounds])
        self._background.activated.connect(self._send_background)
        self._path = QComboBox()
        self._path.setAccessibleName("Path")
        self._path.addItems([NO_PATH, *PATHS, NATURE])
        self._path.activated.connect(self._send_path)
        self._guild = QLabel()
        self._change = QPushButton("Change…")
        self._change.setAccessibleName("Change guild")
        self._change.clicked.connect(self.change_guild.emit)
        guild_row = QHBoxLayout()
        guild_row.addWidget(self._guild)
        guild_row.addWidget(self._change)
        guild_row.addStretch(1)
        self._guild_rank = _number("Guild Rank", self.guild_rank.emit)
        self._earned = _number("CP earned", self.cp_earned.emit, top=100_000)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        form.addRow("Name", self._name)
        form.addRow("Race", self._race)
        form.addRow("Class", self._classes)
        form.addRow("Background", self._background)
        form.addRow("Path", self._path)
        form.addRow("Guild", guild_row)
        form.addRow("Guild Rank", self._guild_rank)
        form.addRow("CP earned", self._earned)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 16)
        title = QLabel("Basics")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        note = QLabel(
            "Race and class are fixed at creation. CP earned are the character's from "
            "creation, so every purchase is checked against them; so are the "
            "background and Path. A guild can be joined from creation or from now on."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addLayout(form)
        layout.addStretch(1)

    @property
    def name_edit(self) -> QLineEdit:
        """The name field."""
        return self._name

    @property
    def cp_earned_edit(self) -> QSpinBox:
        """The CP earned field."""
        return self._earned

    @property
    def guild_rank_edit(self) -> QSpinBox:
        """The Guild Rank field."""
        return self._guild_rank

    def commit(self) -> None:
        """Send any edit still being typed (e.g. before saving or closing)."""
        self._earned.interpretText()  # sends `cp_earned` if the number changed
        self._guild_rank.interpretText()
        self._send_name()

    def show_basics(
        self,
        shown: Summary,
        created: Created,
        least_cp: int,
        section: str | None,
    ) -> None:
        """Show the character's basics: CP earned can't go below `least_cp`; an
        OutKingdom character's class `section` stands in for a guild. A name being
        typed is left alone, unless the character's name has changed (e.g. by
        Undo)."""
        if shown.name != self._shown_name or not self._name.hasFocus():
            self._name.setText(shown.name)

        self._shown_name = shown.name
        self._race.setText(shown.race)
        self._classes.setText(" / ".join(shown.classes))
        self._background.setCurrentText(created.background or NO_BACKGROUND)
        self._path.setCurrentText(created.path or NO_PATH)
        if section is not None:
            self._guild.setText(f"{section} (OutKingdom class section)")
            self._change.setEnabled(False)
            self._change.setToolTip("OutKingdom characters can't join guilds.")
        else:
            self._guild.setText(shown.guild or NO_GUILD)
            self._change.setEnabled(True)
            self._change.setToolTip("Join another guild, or leave this one")

        _show_number(self._guild_rank, shown.guild_rank or 1, 1, max(1, shown.rank))
        self._guild_rank.setEnabled(shown.guild is not None)
        _show_number(self._earned, shown.cp_earned, least_cp, 100_000)

    def _send_background(self, index: int) -> None:
        """Ask for the background picked."""
        self.background.emit(_picked(self._background, NO_BACKGROUND))

    def _send_path(self, index: int) -> None:
        """Ask for the Path picked."""
        self.path.emit(_picked(self._path, NO_PATH))

    def _send_name(self) -> None:
        """Ask for the name typed, if it's new; a blank name puts the old one back."""
        name = self._name.text().strip()
        if not name:
            self._name.setText(self._shown_name)
        elif name != self._shown_name:
            self.rename.emit(name)


class GuildForm(QWidget):
    """A guild (or none), its subtype and the choices made on joining it, and
    whether the character joins it from creation or from now on."""

    def __init__(
        self,
        engine: CostEngine,
        classes: list[str],
        current: GuildJoining | None,
        parent: QWidget | None = None,
    ) -> None:
        """Choose among the player guilds, starting from `current`."""
        super().__init__(parent)
        self._engine = engine
        self._classes = classes
        self._current = current
        self.guild = QComboBox()
        self.guild.setAccessibleName("Guild")
        offered = sorted(
            (guild_label(g), g.name)
            for g in engine.dataset.guilds
            if g.kind is GuildKind.GUILD and g.availability is Availability.PLAYER
        )
        self.guild.addItem(NO_GUILD, None)
        for label, name in offered:
            self.guild.addItem(label, name)

        self.select(current.guild if current else None)
        self.guild.currentIndexChanged.connect(self._guild_picked)
        self.from_creation = QRadioButton("From creation: re-price every purchase")
        self.from_now = QRadioButton("From now on: purchases so far keep their prices")
        self.from_creation.setChecked(True)
        self._form = QFormLayout()
        self._form.addRow("Guild", self.guild)
        self._details: list[QWidget] = []
        self.subtype: QComboBox | None = None
        self.choices: dict[str, QComboBox] = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self._form)
        layout.addWidget(self.from_creation)
        layout.addWidget(self.from_now)
        self._show_guild()
        self.setFocusProxy(self.guild)

    def select(self, guild: str | None) -> None:
        """Pick a guild by its name (None: no guild)."""
        self.guild.setCurrentIndex(max(0, self.guild.findData(guild)))

    def choice(self) -> tuple[GuildJoining | None, bool]:
        """The guild chosen (None: no guild) with its subtype and choices, and
        whether it's from creation."""
        name = self._picked()
        if name is None:
            return None, self.from_creation.isChecked()

        joining = GuildJoining(
            guild=name,
            subtype=self.subtype.currentText() if self.subtype else None,
            choices={k: [box.currentText()] for k, box in self.choices.items()},
        )
        return joining, self.from_creation.isChecked()

    def _guild_picked(self, index: int) -> None:
        """Another guild was picked: ask for its subtype and choices."""
        self._show_guild()

    def _picked(self) -> str | None:
        """The guild picked, by its name (None: no guild)."""
        data: object = self.guild.currentData()
        return data if isinstance(data, str) else None

    def _show_guild(self) -> None:
        """Ask for the guild's subtype and joining choices (as the current
        membership had them, if it's the same guild)."""
        for widget in self._details:
            self._form.removeRow(widget)

        self._details = []
        self.subtype = None
        self.choices = {}
        name = self._picked()
        if name is None:
            return

        same = self._current if self._current and self._current.guild == name else None
        guild = self._engine.dataset.guild(name)
        if guild.subtypes:
            self.subtype = QComboBox()
            self.subtype.setAccessibleName("Subtype")
            self.subtype.addItems([s.name for s in guild.subtypes])
            if same and same.subtype:
                self.subtype.setCurrentText(same.subtype)

            self._form.addRow("Subtype", self.subtype)
            self._details.append(self.subtype)

        for declared in self._engine.declared_choices(name):
            options = [
                o.label
                for o in declared.options
                if not o.classes or set(o.classes) & set(self._classes)
            ]
            if declared.made not in JOINING_TIMES or len(options) < 2:
                continue

            box = QComboBox()
            box.setAccessibleName(declared.id)
            box.addItems(options)
            picked = same.choices.get(declared.id) if same else None
            if picked:
                box.setCurrentText(picked[0])

            self._form.addRow(_choice_label(declared.id), box)
            self._details.append(box)
            self.choices[declared.id] = box


def guild_label(guild: Guild) -> str:
    """A guild as the guild list shows it: a Defender branch with its group (e.g.
    "Defender - Guards"), any other by its name."""
    if guild.group == DEFENDERS:
        return f"Defender - {guild.name}"

    return guild.name


def _choice_label(choice: str) -> str:
    """A choice's id as a label (e.g. "pathfinder_weapon_chain": "Weapon chain")."""
    words = choice.split("_")[1:] or choice.split("_")
    return " ".join(words).capitalize()


def _picked(box: QComboBox, none: str) -> str | None:
    """A combo box's pick, None for its "none" entry."""
    text = box.currentText()
    return None if text == none else text


def _number(name: str, send: object, top: int = 1) -> QSpinBox:
    """A number field that sends its value on Enter, on leaving it, or on the
    arrows (not on every digit typed)."""
    box = QSpinBox()
    box.setRange(1, top)
    box.setAccessibleName(name)
    box.setKeyboardTracking(False)
    box.valueChanged.connect(send)
    return box


def _show_number(box: QSpinBox, value: int, low: int, high: int) -> None:
    """Show a number and its range without sending it (it's shown, not asked)."""
    box.blockSignals(True)
    box.setRange(low, high)
    box.setValue(value)
    box.blockSignals(False)
