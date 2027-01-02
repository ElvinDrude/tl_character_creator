"""The Basics tab: who the character is (name, race, class, background, Path, guild,
Guild Rank, CP earned, the guild's choices, its surcharge reductions and its group's
ranks, a Barbarian's companion, the player's notes), and the card for choosing a
guild."""

from __future__ import annotations

from enum import StrEnum
from functools import partial
from html import escape

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFocusEvent, QValidator
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..character import Created, GuildJoining
from ..engine import CostEngine
from ..rules.companions import CompanionAbility
from ..rules.stats import Stat
from .catalogue import cost_text
from .combos import NO_PATH, path_box, picked_path, show_text
from .companion import (
    CompanionChange,
    CompanionView,
    LevelLadder,
    LevelRung,
    PointsLine,
    SpellStore,
)
from .flow import flow_widget
from .glyphs import ELLIPSIS
from .group_ranks import GroupRanksView, OfficerStyle
from .guild_choices import MOST_AMOUNT, GuildChoice, choice_label
from .history_page import PAY_IN_LIFE, PAY_IN_THRESHOLD
from .page_parts import (
    empty_layout,
    heading,
    ladder_name,
    muted_label,
    plain_label,
    points_label,
    points_text,
    rows_grid,
    rung_status,
    stat_step,
)
from .reductions import ReductionsView
from .session import trimmed
from .skill_page import STAT_STEPS
from .step_button import StepButton
from .view import AdjustmentLine, ChangeLine, Summary, guild_label

MOST_CP = 100_000
"""The CP boxes' bound (CP earned, an adjustment): not a rule, just beyond any
character's."""
NO_BACKGROUND = "None"
NO_GUILD = "No guild"
NO_STYLE = "Not chosen"

COMPANION_STEPS: dict[CompanionAbility, tuple[int, ...]] = {
    CompanionAbility.LIFE: STAT_STEPS[Stat.LIFE],
    CompanionAbility.MANA: STAT_STEPS[Stat.MANA],
    CompanionAbility.STANDING: STAT_STEPS[Stat.STANDING],
}
"""How many points a companion's buttons buy or take off at once: as the
character's own stats."""


class NotesEdit(QPlainTextEdit):
    """A box of notes, several lines long, that says when it loses the focus to
    another part of the window (the notes are sent then, as the name is when its
    editing finishes); not to another window or a menu (e.g. its own right-click
    menu, or Alt-Tab to look at a paper sheet), as typing goes on after."""

    left = Signal()
    """It has lost the focus within the window."""

    def focusOutEvent(self, event: QFocusEvent) -> None:  # noqa: N802 (Qt's name)
        """Say the notes may have changed."""
        super().focusOutEvent(event)
        away = (Qt.FocusReason.PopupFocusReason, Qt.FocusReason.ActiveWindowFocusReason)
        if event.reason() not in away:
            self.left.emit()


class BasicsPage(QWidget):
    """Who the character is. The name and CP earned are typed; background and Path
    are picked; the guild is changed on a card (`change_guild`), and Guild Rank set
    while in one."""

    rename = Signal(str)
    notes = Signal(object)
    """The character's notes as typed (`str | None`: None for none)."""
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
    remove_event = Signal(int)
    """An event is to go (its index): a guild choice's pick, a CP adjustment."""
    adjust_cp = Signal()
    """The card for a CP adjustment agreed with the Character Ref is asked for."""
    servant_payment = Signal(object, bool)
    """Summon Undead Servant levels are to be paid in Death Threshold (True) or Life
    (False): their events (`list[int]`: a lot's, R255), and which."""
    record_change = Signal()
    """The card for a lasting change to Death Threshold or Life is asked for."""
    set_amount = Signal(object, int)
    """A number set at any time is set anew (its `GuildChoice`, and the number:
    0 for none)."""
    rank_step = Signal(object)
    """A change of guild group title is asked for (its `RankStep`)."""
    officer_style = Signal(str, str)
    """An officer's style is picked (the choice's id, and the option)."""
    companion_change = Signal(object)
    """A change to the Fetch / Spirit Guide is asked for (its `CompanionChange`)."""
    change_title_name = Signal()
    """Ask for the name taken in the guild title (a Druid's tree)."""
    reduce_surcharge = Signal(int)
    """Ask for the School / Sect a surcharge reduction goes to: its Guild Rank."""
    remove_reduction = Signal(int)
    """Take a surcharge reduction off: its Guild Rank."""

    def __init__(self, backgrounds: list[str]) -> None:
        """An empty page offering these backgrounds."""
        super().__init__()
        self._name = QLineEdit()
        self._name.setAccessibleName("Name")
        self._name.setMinimumWidth(280)
        self._name.editingFinished.connect(self._send_name)
        self._shown_name = ""
        self._notes = NotesEdit()
        self._notes.setAccessibleName("Notes")
        self._notes.setPlaceholderText(
            "Anything about the character worth keeping (e.g. what the Character Ref "
            "agreed, or what the paper sheet says)."
        )
        self._notes.setMinimumHeight(140)
        self._notes.setTabChangesFocus(True)  # Tab moves on, as in every other field
        self._notes.left.connect(self._send_notes)
        self._shown_notes: str | None = None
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
        self._title = QLabel()
        self._title.setAccessibleName("Title")
        self._name_title = QPushButton(f"Name{ELLIPSIS}")
        self._name_title.setAccessibleName("Name in title")
        self._name_title.clicked.connect(self.change_title_name.emit)
        title_row = QHBoxLayout()
        title_row.addWidget(self._title)
        title_row.addWidget(self._name_title)
        title_row.addStretch(1)
        self._earned = _number("CP earned", self.cp_earned.emit, top=MOST_CP)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        form.addRow("Name", self._name)
        form.addRow("Race", self._race)
        form.addRow("Class", self._classes)
        form.addRow("Background", self._background)
        form.addRow("Path", self._path)
        form.addRow("Guild", guild_row)
        form.addRow("Guild Rank", self._guild_rank)
        form.addRow("Title", title_row)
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
        layout.addWidget(heading("CP adjustments"))
        layout.addWidget(
            muted_label(
                "Extra CP agreed with the Character Ref outside the rules (e.g. +7 "
                "Destiny from a game): bonus CP to spend, or towards Rank if they "
                "say so."
            )
        )
        self._adjustments = QGridLayout()
        self._adjustments.setHorizontalSpacing(12)
        self._adjustments.setColumnStretch(1, 1)
        layout.addLayout(self._adjustments)
        adjust = QPushButton(f"Adjust CP{ELLIPSIS}")
        adjust.setAccessibleName("Adjust CP")
        adjust.setToolTip("CP agreed with the Character Ref, and why")
        adjust.clicked.connect(self.adjust_cp)
        adjust_row = QHBoxLayout()
        adjust_row.addWidget(adjust)
        adjust_row.addStretch(1)
        layout.addLayout(adjust_row)
        layout.addWidget(heading("Lasting changes"))
        layout.addWidget(
            muted_label(
                "Changes to Death Threshold or maximum Life that last: -1 Death "
                "Threshold for each resurrection, and for each Talisman or Holy "
                "Symbol made after the second; Soul Rip and Soul Steal. Summon "
                "Undead Servant's Life is taken when it's bought."
            )
        )
        self._changes = QGridLayout()
        self._changes.setHorizontalSpacing(12)
        self._changes.setColumnStretch(1, 1)
        layout.addLayout(self._changes)
        record = QPushButton(f"Record a change{ELLIPSIS}")
        record.setAccessibleName("Record a lasting change")
        record.setToolTip("A lasting change to Death Threshold or maximum Life")
        record.clicked.connect(self.record_change)
        record_row = QHBoxLayout()
        record_row.addWidget(record)
        record_row.addStretch(1)
        layout.addLayout(record_row)
        self._choices_title = QLabel("Guild choices")
        self._choices_title.setObjectName("sectionTitle")
        self._choices = QGridLayout()
        self._choices.setHorizontalSpacing(12)
        self._choices.setColumnStretch(1, 1)
        layout.addWidget(self._choices_title)
        layout.addLayout(self._choices)
        self._reductions_title = QLabel("Surcharge reductions")
        self._reductions_title.setObjectName("sectionTitle")
        self._reductions_note = QLabel()
        self._reductions_note.setObjectName("muted")
        self._reductions_note.setWordWrap(True)
        self._reductions = QGridLayout()
        self._reductions.setHorizontalSpacing(12)
        self._reductions.setColumnStretch(1, 1)
        layout.addWidget(self._reductions_title)
        layout.addWidget(self._reductions_note)
        layout.addLayout(self._reductions)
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
        self._companion_title = QLabel()
        self._companion_title.setObjectName("sectionTitle")
        self._companion_note = QLabel()
        self._companion_note.setObjectName("muted")
        self._companion_note.setWordWrap(True)
        self._companion = QVBoxLayout()
        layout.addWidget(self._companion_title)
        layout.addWidget(self._companion_note)
        layout.addLayout(self._companion)
        self._slot_level = 0
        """The spell slot level last picked (kept as the page is rebuilt)."""
        notes_title = QLabel("Notes")
        notes_title.setObjectName("sectionTitle")
        layout.addWidget(notes_title)
        layout.addWidget(self._notes)
        layout.addStretch(1)

    @property
    def name_edit(self) -> QLineEdit:
        """The name field."""
        return self._name

    @property
    def notes_edit(self) -> QPlainTextEdit:
        """The notes box."""
        return self._notes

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
        self._send_notes()

    def reset(self) -> None:
        """Forget what was picked for the character shown (e.g. the spell slot
        level), as another one is to be shown."""
        self._slot_level = 0

    def show_basics(
        self,
        shown: Summary,
        created: Created,
        notes: str | None,
        least_cp: int,
        adjustments: list[AdjustmentLine],
        changes: list[ChangeLine],
        section: str | None,
        choices: list[GuildChoice],
        ranks: GroupRanksView | None = None,
        companion: CompanionView | None = None,
        reductions: ReductionsView | None = None,
    ) -> None:
        """Show the character's basics: CP earned can't go below `least_cp`; an
        OutKingdom character's class `section` stands in for a guild; `ranks`, the
        guild group's (None: a guild without them); `companion`, a Witch Doctor's
        Fetch or a Shaman's Spirit Guide; `reductions`, a Circle or Druid member's
        surcharge reductions. A name or notes being typed are left alone, unless
        the character's have changed (e.g. by Undo)."""
        if shown.name != self._shown_name or not self._name.hasFocus():
            self._name.setText(shown.name)

        self._shown_name = shown.name
        kept = trimmed(notes)
        typed = trimmed(self._notes.toPlainText())
        if kept != typed and (kept != self._shown_notes or not self._notes.hasFocus()):
            # (only if they differ: it moves the cursor and clears the box's undo)
            self._notes.setPlainText(notes or "")

        self._shown_notes = kept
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
        self._show_title(shown)
        # (not below 0: a negative adjustment towards Rank made it -50, Rank -1)
        _show_number(self._earned, shown.cp_earned, max(least_cp, 0), MOST_CP)
        self._show_adjustments(adjustments)
        self._show_changes(changes)
        self._show_choices(choices)
        self._show_reductions(reductions)
        self._show_ranks(ranks)
        self._show_companion(companion)

    def _show_title(self, shown: Summary) -> None:
        """The guild title held, with Name... (or Change..., once named) when it takes
        a name of the character's choosing (a Druid's tree: chosen once, R250)."""
        self._title.setText(shown.title or "None")
        self._name_title.setVisible(shown.title_takes_name)
        named = shown.title_name is not None
        self._name_title.setText(f"{'Change' if named else 'Name'}{ELLIPSIS}")
        self._name_title.setToolTip(
            "Correct the name taken in the title (it's chosen once)"
            if named
            else "Take a name in the title (e.g. a Druid's tree: Oak Druid)"
        )

    def _show_adjustments(self, adjustments: list[AdjustmentLine]) -> None:
        """The CP adjustments: each with what it gives, why, and Remove."""
        self._show_lines(
            self._adjustments,
            [(line.text, line.note, line.index, None) for line in adjustments],
            "adjustment",
        )

    def _show_changes(self, changes: list[ChangeLine]) -> None:
        """The lasting changes: each with why, and Remove (not those a purchase
        made, which go with it)."""
        self._show_lines(
            self._changes,
            [
                (line.text, line.note, line.index, _servant_swap(line))
                for line in changes
            ],
            "change",
        )

    def _show_lines(
        self,
        grid: QGridLayout,
        lines: list[tuple[str, str | None, int | None, tuple[list[int], bool] | None]],
        what: str,
    ) -> None:
        """Rows of what a line gives, its note, and Remove taking its event off
        (named "Remove <what> <n>, <text>: <note>", apart from any like it); a line
        with no event of its own goes with its purchase: a Summon Undead Servant
        level's offers to pay it the other way (its event, and whether it's paid in
        Death Threshold now)."""
        empty_layout(grid)
        for row, (text, note, index, swap) in enumerate(lines):
            grid.addWidget(plain_label(text), row, 0)
            grid.addWidget(muted_label(note or ""), row, 1)
            if index is None and swap is not None:
                events, in_threshold = swap
                label = PAY_IN_LIFE if in_threshold else PAY_IN_THRESHOLD
                button = QPushButton(label)
                button.setAccessibleName(f"{label} {row + 1}, {text}")
                button.clicked.connect(
                    partial(self.servant_payment.emit, events, not in_threshold)
                )
                grid.addWidget(button, row, 2)
                continue

            if index is None:
                grid.addWidget(muted_label("with its purchase"), row, 2)
                continue

            remove = QPushButton("Remove")
            named = text + (f": {note}" if note else "")
            remove.setAccessibleName(f"Remove {what} {row + 1}, {named}")
            remove.clicked.connect(partial(self.remove_event.emit, index))
            grid.addWidget(remove, row, 2)

    def _show_reductions(self, reductions: ReductionsView | None) -> None:
        """A Circle or Druid member's surcharge reductions: a row per 15 Guild Ranks
        reached, with the School / Sect it went to (Change... / Remove) or Reduce...
        (R251)."""
        empty_layout(self._reductions)
        shown = reductions is not None
        self._reductions_title.setVisible(shown)
        self._reductions_note.setVisible(shown)
        if reductions is None:
            return

        kind = reductions.kind
        self._reductions_note.setText(
            f"Every {reductions.every} Guild Ranks, a {kind} learnt from by then (in "
            f"play: the app takes your word for it) costs 1 level less to learn from "
            f"(to a minimum of +0), for purchases after the reduction. It can't be "
            f"delayed: one not taken at its Guild Rank is lost."
        )
        if not reductions.rows:
            first = QLabel(f"The first comes at Guild Rank {reductions.every}.")
            first.setObjectName("muted")
            self._reductions.addWidget(first, 0, 0, 1, 2)

        for row, reduction in enumerate(reductions.rows):
            name = QLabel(f"Guild Rank {reduction.guild_rank}")
            name.setObjectName("ladderName")
            self._reductions.addWidget(name, row, 0)
            parts: list[QWidget] = [QLabel(reduction.taken or "None taken")]
            rank = reduction.guild_rank
            ask = QPushButton(f"{'Change' if reduction.taken else 'Reduce'}{ELLIPSIS}")
            ask.setAccessibleName(f"Reduction at Guild Rank {rank}")
            ask.setToolTip(f"Choose the {kind} the Guild Rank {rank} reduction went to")
            ask.clicked.connect(partial(self.reduce_surcharge.emit, rank))
            parts.append(ask)
            if reduction.taken:
                remove = QPushButton("Remove")
                remove.setAccessibleName(f"Remove the Guild Rank {rank} reduction")
                remove.clicked.connect(partial(self.remove_reduction.emit, rank))
                parts.append(remove)

            self._reductions.addWidget(flow_widget(parts, spacing=8), row, 1)

    def _show_ranks(self, ranks: GroupRanksView | None) -> None:
        """The guild group's ranks (a Defender's): the title held, with a button
        for each change offered (promote, transfer, buy, demote), and an
        officer's style."""
        empty_layout(self._ranks)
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

    def _show_companion(self, companion: CompanionView | None) -> None:
        """A Barbarian's companion, in the skill tabs' styles: its points abilities
        as stat rows (- / + buttons), its levels as ladders, and a Fetch's spell
        store. Buying is off until the companion is called."""
        empty_layout(self._companion)
        self._companion_title.setVisible(companion is not None)
        self._companion_note.setVisible(companion is not None)
        if companion is None:
            self._slot_level = 0
            return

        self._companion_title.setText(companion.name)
        note = (
            f"Improved with the character's own CP, each change at the end of the "
            f"timeline. {companion.summary}."
        )
        if companion.waiting:
            note += " Not called yet: " + "; ".join(companion.waiting) + "."

        self._companion_note.setText(note)
        waiting = "; ".join(companion.waiting) or None
        points = self._points_rows(companion.name, companion.points, waiting)
        rows: list[tuple[QLabel, QWidget]] = [
            (
                ladder_name(line.ability, f"base {line.base}, {line.price} CP a point"),
                row,
            )
            for line, row in zip(companion.points, points, strict=True)
        ]
        rows += [
            (
                ladder_name(ladder.ability, ladder.note),
                self._level_ladder(companion.name, ladder, waiting),
            )
            for ladder in companion.ladders
        ]
        if companion.spells is not None:
            base = ", ".join(str(level) for level in companion.spells.base)
            rows.append(
                (
                    ladder_name(CompanionAbility.SPELLS, f"base levels {base}"),
                    self._spell_store(companion.name, companion.spells, waiting),
                )
            )

        holder = QWidget()
        holder.setLayout(rows_grid(rows))
        self._companion.addWidget(holder)

    def _points_rows(
        self, companion: str, lines: list[PointsLine], waiting: str | None
    ) -> list[QWidget]:
        """The points abilities as stat rows: take off points, the value, buy points
        (by the character's stats' steps, e.g. 1 or 3 for Life Points). The rows'
        values line up: every button is as wide as the widest, a row with fewer
        steps is padded before its - buttons, and the values are as wide as the
        widest."""
        rows = [self._points_parts(companion, line, waiting) for line in lines]
        buttons = [b for less, _, more in rows for b in [*less, *more]]
        values = [value for _, value, _ in rows]
        width = max((b.sizeHint().width() for b in buttons), default=0)
        height = max((b.sizeHint().height() for b in buttons), default=0)
        for button in buttons:
            button.setFixedWidth(width)

        value_width = max((v.sizeHint().width() for v in values), default=0)
        for value in values:
            value.setFixedWidth(value_width)

        most = max((len(less) for less, _, _ in rows), default=0)
        widgets: list[QWidget] = []
        for line, (less, value, more) in zip(lines, rows, strict=True):
            pads: list[QWidget] = []
            for _ in range(most - len(less)):
                pad = QWidget()
                pad.setFixedSize(width, height)
                pads.append(pad)

            note = QLabel(f"next point {line.price} CP")
            note.setObjectName("muted")
            widgets.append(flow_widget([*pads, *less, value, *more, note]))

        return widgets

    def _points_parts(
        self, companion: str, line: PointsLine, waiting: str | None
    ) -> tuple[list[QToolButton], QLabel, list[QToolButton]]:
        """A points ability's - buttons (most points first), its value, and its +
        buttons."""
        name = f"{companion} {line.ability}"
        steps = COMPANION_STEPS[line.ability]
        less_buttons: list[QToolButton] = []
        for count in reversed(steps):
            less = line.less(count)
            button = stat_step(-count, f"{name}: {count} less")
            button.setToolTip(f"Take off the last {points_text(count)} bought.")
            button.setEnabled(less is not None)
            if less is not None:
                self._sends(button, less)

            less_buttons.append(button)

        more_buttons: list[QToolButton] = []
        for count in steps:
            button = stat_step(count, f"{name}: {count} more")
            total = count * line.price
            button.setToolTip(waiting or f"Buy {points_text(count)}: {total} CP.")
            button.setEnabled(waiting is None)
            self._sends(button, line.more(count))
            more_buttons.append(button)

        value = points_label(line.value, f"{name}: value")
        return less_buttons, value, more_buttons

    def _level_ladder(
        self, companion: str, ladder: LevelLadder, waiting: str | None
    ) -> QWidget:
        """A levels ability as a ladder: its own levels owned, then each level to
        click (buying those below it too), or an owned one to take off (with
        those above it)."""
        owned = [r.owned for r in ladder.rungs]
        locked = [
            r.skipped or (waiting is not None and not r.owned) for r in ladder.rungs
        ]
        buttons: list[QWidget] = []
        for place, rung in enumerate(ladder.rungs):
            name = f"{companion} {ladder.ability} {rung.level}"
            cost = "base" if rung.base else cost_text(rung.cost)
            button = StepButton(str(rung.level), cost, "")
            button.setProperty("status", rung_status(owned, locked, place))
            button.setAccessibleName(name)
            lines = [f"<b>{escape(name)}</b>"]
            if rung.base:
                lines.append(f"The {companion}'s own level.")
            elif rung.index is not None:
                above = " and the levels above it" if len(rung.remove) > 1 else ""
                lines.append(
                    f"Owned (cost {rung.cost} CP). Click to take it off{above}."
                )
                change = CompanionChange(removed=rung.remove)
                self._sends(button, change)
            elif rung.skipped:
                held = max(r.level for r in ladder.rungs if r.owned)
                lines.append(
                    f"Below the level held ({held}): only the next level can be "
                    "bought, so take off the levels above it first."
                )
                button.setEnabled(False)
            elif waiting is not None:
                lines.append(f"Not called yet: {escape(waiting)}")
                button.setEnabled(False)
            else:
                lines.append(_buying(ladder, rung))
                change = CompanionChange(added=rung.buy)
                self._sends(button, change)

            button.setToolTip("<br>".join(lines))
            buttons.append(button)

        return flow_widget(buttons)

    def _sends(self, button: QAbstractButton, change: CompanionChange) -> None:
        """Make a click of `button` ask for a companion change."""
        button.clicked.connect(lambda _=False: self.companion_change.emit(change))

    def _spell_store(
        self, companion: str, store: SpellStore, waiting: str | None
    ) -> QWidget:
        """A Fetch's spell store: its slots' levels, a button taking each bought
        slot off, and a new slot of the level picked (with its price), or why none
        can be bought."""
        slots = QLabel(", ".join(str(level) for level in store.slots))
        slots.setObjectName("statPoints")
        slots.setAccessibleName(f"{companion} Spells: slots")
        widgets: list[QWidget] = [slots]
        for step in store.taken_off:
            button = QPushButton(step.label)
            button.setAccessibleName(step.name)
            self._sends(button, step.change)
            widgets.append(button)

        if not store.new:
            note = QLabel(store.note or "")
            note.setObjectName("muted")
            return flow_widget([*widgets, note], spacing=8)

        box = QComboBox()
        box.setAccessibleName(f"{companion} spell slot level")
        box.addItems([s.label for s in store.new])
        box.setCurrentIndex(min(self._slot_level, box.count() - 1))

        def keep(index: int) -> None:
            """Note the level picked, to show it again after a rebuild."""
            self._slot_level = index

        box.activated.connect(keep)
        buy = QPushButton("Buy a slot")
        buy.setAccessibleName(f"Buy a {companion} spell slot")
        if waiting is not None:
            buy.setEnabled(False)
            buy.setToolTip(waiting)

        buy.clicked.connect(
            lambda: self.companion_change.emit(store.new[box.currentIndex()].change)
        )
        return flow_widget([*widgets, box, buy], spacing=8)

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
        empty_layout(self._choices)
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
                lambda _=False, i=made.index: self.remove_event.emit(i)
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

    def _send_notes(self) -> None:
        """Ask for the notes typed, if they've changed (blank: none)."""
        notes = trimmed(self._notes.toPlainText())
        if notes != self._shown_notes:
            self._shown_notes = notes  # (sent: no refresh of the page follows)
            self.notes.emit(notes)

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


def _servant_swap(line: ChangeLine) -> tuple[list[int], bool] | None:
    """A Summon Undead Servant line's levels (a lot's, R255), and whether they're
    paid in Death Threshold (its line's stat), if the line is one's."""
    if not line.servants:
        return None

    return line.servants, line.stat is Stat.DEATH_THRESHOLD


def _buying(ladder: LevelLadder, rung: LevelRung) -> str:
    """What clicking a level not held buys, as a step's tooltip says it (e.g.
    "Click to buy 3 24 CP + 4 32 CP = 56 CP.")."""
    costs = {r.level: r.cost for r in ladder.rungs}
    wanted = [(e.level, costs[e.level]) for e in rung.buy]
    total = sum(cost for _, cost in wanted)
    if len(wanted) == 1:
        return f"Click to buy it: {total} CP."

    parts = " + ".join(f"{level} {cost} CP" for level, cost in wanted)
    return f"Click to buy {parts} = {total} CP."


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
