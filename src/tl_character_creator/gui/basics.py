"""The Basics tab: who the character is (name, race, class, background, Path, guild,
Guild Rank, CP earned, the guild's choices and its group's ranks), and the card for
choosing a guild."""

from __future__ import annotations

from enum import StrEnum
from functools import partial

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QValidator
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFormLayout,
    QGridLayout,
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
from .combos import NO_PATH, path_box, picked_path, show_text
from .flow import flow_widget
from .glyphs import ELLIPSIS
from .group_ranks import GroupRanksView, OfficerStyle
from .guild_choices import MOST_AMOUNT, GuildChoice, choice_label
from .page_parts import discard
from .view import Summary, guild_label

NO_BACKGROUND = "None"
NO_GUILD = "No guild"
NO_STYLE = "Not chosen"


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
    pick = Signal(object, object)
    """A pick of a guild choice is asked for (its `GuildChoice`, and the index of
    the pick it changes, or None for a new one)."""
    remove_pick = Signal(int)
    """A guild choice's pick is to go (its event's index)."""
    set_amount = Signal(object, int)
    """A number set at any time is set anew (its `GuildChoice`, and the number:
    0 for none)."""
    rank_step = Signal(object)
    """A change of guild group title is asked for (its `RankStep`)."""
    officer_style = Signal(str, str)
    """An officer's style is picked (the choice's id, and the option)."""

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
        self._path = path_box(None)
        self._path.activated.connect(self._send_path)
        self._guild = QLabel()
        self._change = QPushButton(f"Change{ELLIPSIS}")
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
        self._choices_title = QLabel("Guild choices")
        self._choices_title.setObjectName("sectionTitle")
        self._choices = QGridLayout()
        self._choices.setHorizontalSpacing(12)
        self._choices.setColumnStretch(1, 1)
        layout.addWidget(self._choices_title)
        layout.addLayout(self._choices)
        self._ranks_title = QLabel()
        self._ranks_title.setObjectName("sectionTitle")
        self._ranks_note = QLabel()
        self._ranks_note.setObjectName("muted")
        self._ranks_note.setWordWrap(True)
        self._ranks = QGridLayout()
        self._ranks.setHorizontalSpacing(12)
        self._ranks.setColumnStretch(1, 1)
        layout.addWidget(self._ranks_title)
        layout.addWidget(self._ranks_note)
        layout.addLayout(self._ranks)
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
        """Send any edit still being typed (e.g. before saving or closing): CP
        earned, Guild Rank, a guild choice's number (e.g. Daily Power Armour), the
        name. Each number sent refreshes the page, which shows every number
        afresh (and rebuilds the choices'), so all those typed are noted first, and
        each box is found again by its name to send its number."""
        typed: list[tuple[str, int]] = []
        for box in self.findChildren(QSpinBox):
            text = box.cleanText()
            state, _, _ = box.validate(text, 0)
            if state is QValidator.State.Acceptable:
                value = box.valueFromText(text)
                if value != box.value():
                    typed.append((box.accessibleName(), value))

        for name, value in typed:
            boxes = self.findChildren(QSpinBox)
            box = next((b for b in boxes if b.accessibleName() == name), None)
            if box is not None:
                box.setValue(value)  # sends it, as Enter would

        self._send_name()

    def show_basics(
        self,
        shown: Summary,
        created: Created,
        least_cp: int,
        section: str | None,
        choices: list[GuildChoice],
        ranks: GroupRanksView | None = None,
    ) -> None:
        """Show the character's basics: CP earned can't go below `least_cp`; an
        OutKingdom character's class `section` stands in for a guild; `ranks`, the
        guild group's (None: a guild without them). A name being typed is left
        alone, unless the character's name has changed (e.g. by Undo)."""
        if shown.name != self._shown_name or not self._name.hasFocus():
            self._name.setText(shown.name)

        self._shown_name = shown.name
        self._race.setText(shown.race)
        self._classes.setText(" / ".join(shown.classes))
        show_text(self._background, created.background or NO_BACKGROUND)
        show_text(self._path, created.path or NO_PATH)
        if section is not None:
            self._guild.setText(f"{section} (OutKingdom class section)")
            self._change.setEnabled(False)
            self._change.setToolTip("OutKingdom characters can't join guilds.")
        else:
            self._guild.setText(shown.guild or NO_GUILD)
            self._change.setEnabled(True)
            self._change.setToolTip("Join another guild, or leave this one")

        _show_number(self._guild_rank, shown.guild_rank or 1, 1, max(1, shown.rank))
        # a class section's pick makes it a membership, but there's no joining
        self._guild_rank.setEnabled(shown.guild is not None and section is None)
        _show_number(self._earned, shown.cp_earned, least_cp, 100_000)
        self._show_choices(choices)
        self._show_ranks(ranks)

    def _show_ranks(self, ranks: GroupRanksView | None) -> None:
        """The guild group's ranks (a Defender's): the title held, with a button
        for each change offered (promote, transfer, buy, demote), and an
        officer's style."""
        while self._ranks.count():
            item = self._ranks.takeAt(0)
            widget = item.widget() if item else None
            if widget is not None:  # out of the page now
                discard(widget)

        self._ranks_title.setVisible(ranks is not None)
        self._ranks_note.setVisible(ranks is not None)
        if ranks is None:
            return

        self._ranks_title.setText(f"{ranks.group} ranks")
        self._ranks_note.setText(
            "Each change is added at the end of the timeline, at the Guild Rank "
            "now; one that reverses the last event takes it off instead. Bonus CP "
            f"from titles: {ranks.bonus_cp} (spent like CP earned; they don't count "
            "towards Rank)."
        )
        bonuses = ", ".join(ranks.bonuses) or "none"
        name = QLabel(f"Title<br><small>bonuses of: {bonuses}</small>")
        name.setObjectName("ladderName")
        title = QLabel(ranks.title)
        title.setAccessibleName("Defender title")
        parts: list[QWidget] = [title]
        for step in ranks.steps:
            button = QPushButton(step.label)
            button.setAccessibleName(step.label)
            if step.tip:
                button.setToolTip(step.tip)

            button.clicked.connect(lambda _=False, s=step: self.rank_step.emit(s))
            parts.append(button)

        self._ranks.addWidget(name, 0, 0)
        self._ranks.addWidget(flow_widget(parts, spacing=8), 0, 1)
        if ranks.style is not None:
            label = QLabel(
                "Officer style<br><small>changing it restarts its abilities</small>"
            )
            label.setObjectName("ladderName")
            self._ranks.addWidget(label, 1, 0)
            self._ranks.addWidget(self._style_box(ranks.style), 1, 1)

    def _style_box(self, style: OfficerStyle) -> QComboBox:
        """An officer's style: picking another adds a style change."""
        box = QComboBox()
        box.setAccessibleName("Officer style")
        if style.picked is None:
            box.addItem(NO_STYLE)

        box.addItems(style.options)
        box.setCurrentText(style.picked or NO_STYLE)

        def send(index: int) -> None:
            """Ask for the style picked, if it's a change."""
            option = box.currentText()
            if option not in (NO_STYLE, style.picked):
                self.officer_style.emit(style.id, option)

        box.activated.connect(send)
        return box

    def _show_choices(self, choices: list[GuildChoice]) -> None:
        """The guild's choices after joining: each with its picks (Change /
        Remove) and Choose... while it's on offer (once, or again and again)."""
        focused = QApplication.focusWidget()
        kept = (  # a number being set keeps the focus across the rebuild
            focused.accessibleName()
            if isinstance(focused, QSpinBox) and self.isAncestorOf(focused)
            else None
        )
        while self._choices.count():
            item = self._choices.takeAt(0)
            widget = item.widget() if item else None
            if widget is not None:  # out of the page now
                discard(widget)

        self._choices_title.setVisible(bool(choices))
        for row, choice in enumerate(choices):
            name = QLabel(f"{choice.label}<br><small>{choice.timing}</small>")
            name.setObjectName("ladderName")
            self._choices.addWidget(name, row, 0)
            self._choices.addWidget(self._choice_row(choice), row, 1)

        if kept is not None:
            for box in self.findChildren(QSpinBox):
                if box.accessibleName() == kept and box.parent() is not None:
                    box.setFocus(Qt.FocusReason.OtherFocusReason)

    def _choice_row(self, choice: GuildChoice) -> QWidget:
        """A guild choice's picks and buttons (or the number it sets)."""
        if choice.amount is not None:
            return self._amount_row(choice)

        parts: list[QWidget] = []
        for made in choice.picks:
            text = QLabel(made.text)
            text.setTextFormat(Qt.TextFormat.PlainText)  # typed: not markup
            parts.append(text)
            if not choice.repeated:
                change = QPushButton(f"Change{ELLIPSIS}")
                change.setAccessibleName(f"Change {choice.label}")
                change.clicked.connect(
                    lambda _=False, i=made.index: self.pick.emit(choice, i)
                )
                parts.append(change)

            remove = QPushButton("Remove")
            remove.setAccessibleName(f"Remove {choice.label}: {made.text}")
            remove.clicked.connect(
                lambda _=False, i=made.index: self.remove_pick.emit(i)
            )
            parts.append(remove)

        if not choice.offered:
            later = QLabel(f"Not yet: {choice.why_not}.")
            later.setObjectName("muted")
            parts.append(later)
        elif choice.repeated or not choice.picks:
            choose = QPushButton(f"Choose{ELLIPSIS}")
            choose.setAccessibleName(f"Choose {choice.label}")
            choose.clicked.connect(lambda: self.pick.emit(choice, None))
            parts.append(choose)

        return flow_widget(parts, spacing=8)

    def _send_background(self, index: int) -> None:
        """Ask for the background picked."""
        self.background.emit(_picked(self._background, NO_BACKGROUND))

    def _send_path(self, index: int) -> None:
        """Ask for the Path picked."""
        self.path.emit(picked_path(self._path))

    def _send_name(self) -> None:
        """Ask for the name typed, if it's new; a blank name puts the old one back."""
        name = self._name.text().strip()
        if not name:
            self._name.setText(self._shown_name)
        elif name != self._shown_name:
            self.rename.emit(name)

    def _amount_row(self, choice: GuildChoice) -> QWidget:
        """A number set at any time (a Gladiator's Daily Power Armour): the number
        set now, which setting replaces (old settings aren't kept), and what it
        costs."""
        box = QSpinBox()
        box.setRange(0, MOST_AMOUNT)
        box.setAccessibleName(choice.label)
        box.setKeyboardTracking(False)  # set on Enter, leaving it, or the arrows
        box.setValue(choice.amount or 0)
        box.setEnabled(choice.offered)
        box.valueChanged.connect(partial(self._send_amount, choice))
        parts: list[QWidget] = [box]
        if choice.amount_note:
            note = QLabel(choice.amount_note)
            note.setObjectName("muted")
            parts.append(note)

        if not choice.offered:
            later = QLabel(f"Not yet: {choice.why_not}.")
            later.setObjectName("muted")
            parts.append(later)

        return flow_widget(parts, spacing=8)

    def _send_amount(self, choice: GuildChoice, value: int) -> None:
        """Ask for a number set at any time to be set anew."""
        self.set_amount.emit(choice, value)


class JoinWhen(StrEnum):
    """When the guild chosen on the guild card is joined."""

    IN_PLACE = "in place"
    """It's the current guild: its joining stays where it is, with the subtype and
    choices changed (Guild Rank and later events as they were)."""
    FROM_CREATION = "from creation"
    """In it all along: every purchase re-priced (`Session.join_guild`)."""
    FROM_NOW = "from now on"
    """Joined at the end of the timeline (after leaving any other)."""


class GuildForm(QWidget):
    """A guild (or none), its subtype and the choices made on joining it, and
    when it's joined: from creation, from now on, or (the current guild) where it
    was joined."""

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
            (guild_label(g), g.name) for g in engine.dataset.player_guilds()
        )
        self.guild.addItem(NO_GUILD, None)
        for label, name in offered:
            self.guild.addItem(label, name)

        self.select(current.guild if current else None)
        self.guild.currentIndexChanged.connect(self._guild_picked)
        self.in_place = QRadioButton(
            "Where it was joined: only its subtype and choices change"
        )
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
        layout.addWidget(self.in_place)
        layout.addWidget(self.from_creation)
        layout.addWidget(self.from_now)
        self._show_guild()
        self.setFocusProxy(self.guild)

    def select(self, guild: str | None) -> None:
        """Pick a guild by its name (None: no guild)."""
        self.guild.setCurrentIndex(max(0, self.guild.findData(guild)))

    def choice(self) -> tuple[GuildJoining | None, JoinWhen]:
        """The guild chosen (None: no guild) with its subtype and choices, and
        when it's joined."""
        name = self._picked()
        joining = (
            None
            if name is None
            else GuildJoining(
                guild=name,
                subtype=self.subtype.currentText() if self.subtype else None,
                choices={k: [box.currentText()] for k, box in self.choices.items()},
            )
        )
        if self.in_place.isChecked() and not self.in_place.isHidden():
            return joining, JoinWhen.IN_PLACE

        if self.from_creation.isChecked():
            return joining, JoinWhen.FROM_CREATION

        return joining, JoinWhen.FROM_NOW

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
        same = self._current if self._current and self._current.guild == name else None
        self.in_place.setHidden(same is None)  # the current guild: in place first
        if same is not None:
            self.in_place.setChecked(True)
        elif self.in_place.isChecked():
            self.from_creation.setChecked(True)

        if name is None:
            return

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
            options = [o.label for o in declared.options if o.open_to(self._classes)]
            if not declared.made.joining or len(options) < 2:
                continue

            box = QComboBox()
            box.setAccessibleName(declared.id)
            box.addItems(options)
            picked = same.choices.get(declared.id) if same else None
            if picked:
                box.setCurrentText(picked[0])

            self._form.addRow(choice_label(declared.id), box)
            self._details.append(box)
            self.choices[declared.id] = box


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
