"""The character sheet's Spells and Miracles tabs (the design, 2026-12-27): an
**Instant** view (each line known at its highest level, grouped by list, type or
level, filtered by type, searched, detailed or compact; a line's name shows it on
its skill tab) and a **Ritual** (Ceremony) view (each list a ritual level covers,
its lines' levels coloured by the casting damage a ritual of each does; R240,
R243, R244)."""

from __future__ import annotations

from functools import partial
from html import escape

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..engine import CastingPurchase
from ..rules.castings import CastingKind, CastingType
from .casting_sheet import (
    Band,
    CastingSheet,
    Grouping,
    KnownLine,
    RitualGroup,
    RitualLine,
    instant_groups,
    ritual_groups,
    type_counts,
)
from .flow import flow_widget
from .glyphs import DOT
from .sheet_page import SheetPage, heading, page_body, plain_label
from .style import muted

TITLES = {CastingKind.SPELL: "Spells", CastingKind.MIRACLE: "Miracles"}
RITUAL_NAMES = {CastingKind.SPELL: "Ritual", CastingKind.MIRACLE: "Ceremony"}
"""The Ritual view's name for each kind."""

GROUPINGS = {
    CastingKind.SPELL: {
        Grouping.LIST: "By School",
        Grouping.TYPE: "By type",
        Grouping.LEVEL: "By level",
    },
    CastingKind.MIRACLE: {
        Grouping.LIST: "By Path / Principle",
        Grouping.TYPE: "By type",
        Grouping.LEVEL: "By level",
    },
}

ALL_TYPES = "All"

BAND_COLOURS: dict[Band, tuple[str, str]] = {
    Band.SAFE: ("#d8efe0", "#1d4a30"),
    Band.EDGE: ("#fbeccb", "#5c4300"),
    Band.HURT: ("#f6d5d2", "#6b1a14"),
}
"""A level's background and text colours by its band (light backgrounds with dark
text read on the light and dark themes alike); the other bands are muted text."""


class CastingPage(SheetPage[CastingSheet]):
    """The Spells or Miracles tab."""

    show_casting = Signal(object)
    """Show a casting on its skill tab: its purchase (`CastingPurchase`)."""

    def __init__(self, kind: CastingKind, parent: QWidget | None = None) -> None:
        """An empty page for spells or miracles, until it's given what to show."""
        super().__init__(parent)
        self.kind = kind
        self.ritual = False
        """The Ritual view, not the Instant one."""
        self.query = ""
        self.grouping = Grouping.LIST
        self.wanted: CastingType | None = None
        """The type the Instant view shows (None: all)."""
        self.compact = False
        self.known_only = False
        """The Ritual view shows only lines known as instants."""
        self.search: QLineEdit | None = None
        self._results: QVBoxLayout | None = None
        self._sheet: CastingSheet | None = None
        self._targets: list[CastingPurchase] = []

    def build(self, view: CastingSheet) -> QWidget:
        """The tab's contents: the view's tools, then what they show."""
        self._sheet = view
        body, layout = page_body(TITLES[self.kind])
        instant = view.instant
        name, amount = instant.power
        summary = QLabel(
            f"{len(instant.lines)} lines {DOT} {instant.levels_known} levels known "
            f"{DOT} {name} {amount}"
        )
        summary.setObjectName("muted")
        layout.addWidget(summary)
        layout.addWidget(self._tools(view))
        results = QWidget()
        self._results = QVBoxLayout(results)
        self._results.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(results)
        layout.addStretch(1)
        self._fill()
        return body

    def _tools(self, view: CastingSheet) -> QWidget:
        """The view's tools: Instant / Ritual, search, and the view's own."""
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        for ritual, text in ((False, "Instant"), (True, RITUAL_NAMES[self.kind])):
            top.addWidget(
                _chip(text, self.ritual == ritual, partial(self._set_ritual, ritual))
            )

        self.search = QLineEdit(self.query)
        self.search.setAccessibleName("Search")
        self.search.setPlaceholderText(
            "Search line names" if self.ritual else "Search name or effect"
        )
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._searched)
        top.addWidget(self.search, 1)
        layout.addLayout(top)
        if self.ritual:
            scope = QCheckBox("Only lines known as instants")
            scope.setChecked(self.known_only)
            scope.toggled.connect(self._set_known_only)
            layout.addWidget(scope)
            layout.addWidget(_ritual_reference(view))
            return box

        row = QHBoxLayout()
        grouping = QComboBox()
        grouping.setAccessibleName("Group")
        for value, text in GROUPINGS[self.kind].items():
            grouping.addItem(text, value)

        grouping.setCurrentIndex(grouping.findData(self.grouping))
        grouping.currentIndexChanged.connect(
            lambda: self._set_grouping(Grouping(grouping.currentData()))
        )
        row.addWidget(grouping)
        compact = QCheckBox("Compact")
        compact.setChecked(self.compact)
        compact.toggled.connect(self._set_compact)
        row.addWidget(compact)
        row.addStretch(1)
        layout.addLayout(row)
        counts = type_counts(view.instant)
        if counts:
            chips = [
                _chip(
                    f"{ALL_TYPES} {len(view.instant.lines)}",
                    self.wanted is None,
                    partial(self._set_wanted, None),
                )
            ]
            chips += [
                _chip(f"{t} {n}", self.wanted is t, partial(self._set_wanted, t))
                for t, n in counts
            ]
            layout.addWidget(flow_widget(list(chips)))

        return box

    def _fill(self) -> None:
        """Show what the view's tools pick (only this, as a search is typed: the
        search box keeps the focus)."""
        if self._results is None or self._sheet is None:
            return

        while self._results.count():
            item = self._results.takeAt(0)
            old = item.widget() if item is not None else None
            if old is not None:  # hidden first: unparented, it showed as a window
                old.hide()  # (and took the focus from the search being typed)
                old.setParent(None)
                old.deleteLater()

        self._targets = []
        if self.ritual:
            self._fill_ritual(self._sheet)
        else:
            self._fill_instant(self._sheet)

    def _fill_instant(self, view: CastingSheet) -> None:
        """The Instant view's groups and lines."""
        assert self._results is not None
        instant = view.instant
        groups = instant_groups(instant, self.grouping, self.query, self.wanted)
        words = self.query.strip().lower()
        every_type = self.wanted is None  # a Multicast or an Adept has no type
        combined = [
            " + ".join(c.parts)
            for c in instant.combined
            if every_type and (not words or any(words in p.lower() for p in c.parts))
        ]
        elsewhere = instant.adepts_elsewhere if every_type and not words else []
        if not (groups or combined or elsewhere):
            known = instant.lines or instant.combined or instant.adepts_elsewhere
            text = "Nothing matches." if known else _none_yet(self.kind)
            self._results.addWidget(_muted(text))

        for title, lines in groups:
            self._results.addWidget(heading(f"{title} ({len(lines)})"))
            for line in lines:
                self._results.addWidget(self._known(line))

        if combined:
            name = f"{instant.combined_name}s"
            self._results.addWidget(heading(f"{name} ({len(combined)})"))
            for parts in combined:
                self._results.addWidget(
                    _row(parts, f"{instant.combined_name}: {parts}")
                )

        if elsewhere:
            self._results.addWidget(heading("Adept, for chains not shown"))
            for use in elsewhere:
                self._results.addWidget(_row(use, f"Adept: {use}"))

    def _known(self, line: KnownLine) -> QFrame:
        """A line known: its highest casting (a link to its skill tab), level, range
        and types; detailed, its effect and the lower castings known."""
        frame = QFrame()
        frame.setObjectName("castingRow")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(2)
        facts = [f"L{line.level}", *([line.range] if line.range else [])]
        facts += [", ".join(line.types)] if line.types else []
        name = escape(line.entry)
        if line.purchase is not None:
            self._targets.append(line.purchase)
            name = f'<a href="{len(self._targets) - 1}">{name}</a>'

        top = QLabel(f"<b>{name}</b> &nbsp;{escape(f' {DOT} '.join(facts))}")
        top.setWordWrap(True)
        top.setTextInteractionFlags(
            Qt.TextInteractionFlag.LinksAccessibleByMouse
            | Qt.TextInteractionFlag.LinksAccessibleByKeyboard
        )
        top.linkActivated.connect(self._show)
        top.setAccessibleName(line.entry)
        if line.purchase is not None:
            top.setToolTip(f"Show {line.entry} on its skill tab")

        layout.addWidget(top)
        if line.adepts:  # in compact too: what the line does differently
            layout.addWidget(plain_label(f"Adept: {', '.join(line.adepts)}"))

        if self.compact:
            return frame

        if line.effect:
            effect = _muted(line.effect.split("\n\n")[0])
            layout.addWidget(effect)

        if line.lower:
            layout.addWidget(_muted(f"Also {', '.join(line.lower)}"))

        if line.ritual_only:
            layout.addWidget(
                _muted("Researched: a ritual only (not bought as an instant cast)")
            )

        return frame

    def _fill_ritual(self, view: CastingSheet) -> None:
        """The Ritual view's groups and lines."""
        assert self._results is not None
        ritual = view.ritual
        if ritual.without:
            names = ", ".join(ritual.without)
            self._results.addWidget(_muted(f"No {_skill(self.kind)} yet in {names}."))

        groups = ritual_groups(ritual, self.query, self.known_only)
        if not ritual.groups and not ritual.without:
            self._results.addWidget(_muted(f"No {_skill(self.kind)} yet."))
        elif not groups and ritual.groups:
            self._results.addWidget(_muted("Nothing matches."))

        colour = muted(self.palette()).name()
        for group in groups:
            self._results.addWidget(_group_heading(group))
            for line in group.lines:
                self._results.addWidget(_ritual_row(line, group, ritual.power, colour))

    def _show(self, link: str) -> None:
        """Show a line's casting on its skill tab."""
        self.show_casting.emit(self._targets[int(link)])

    def _searched(self, text: str) -> None:
        """Show what matches the search typed."""
        self.query = text
        self._fill()

    def _set_ritual(self, ritual: bool) -> None:
        """Show the Instant or the Ritual view."""
        self._change(ritual=ritual)

    def _set_grouping(self, grouping: Grouping) -> None:
        """Group the Instant view another way."""
        self._change(grouping=grouping)

    def _set_wanted(self, wanted: CastingType | None) -> None:
        """Show only lines of this type (None: all)."""
        self._change(wanted=wanted)

    def _set_compact(self, compact: bool) -> None:
        """Show the Instant view compact, or detailed."""
        self._change(compact=compact)

    def _set_known_only(self, known_only: bool) -> None:
        """Show only lines known as instants in the Ritual view, or all."""
        self._change(known_only=known_only)

    def _change(self, **changes: object) -> None:
        """Change how the view shows, and show it so, the control used keeping the
        focus (it's built again)."""
        focused = QApplication.focusWidget()
        name = (
            focused.accessibleName() if focused and self.isAncestorOf(focused) else ""
        )
        for key, value in changes.items():
            setattr(self, key, value)

        self.rebuild()
        for widget in self.findChildren(QWidget):
            if name and widget.accessibleName() == name:
                widget.setFocus(Qt.FocusReason.OtherFocusReason)
                break


def _chip(text: str, checked: bool, chosen: object) -> QToolButton:
    """A button for one of a set of choices (a view, a type), marked if chosen."""
    button = QToolButton()
    button.setText(text)
    button.setAccessibleName(text)
    button.setProperty("chip", True)
    button.setCheckable(True)
    button.setChecked(checked)
    button.clicked.connect(chosen)
    return button


def _row(text: str, name: str) -> QFrame:
    """A row of plain text (a Multicast, an Adept), named for screen readers."""
    frame = QFrame()
    frame.setObjectName("castingRow")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(8, 4, 8, 4)
    label = plain_label(text)
    label.setAccessibleName(name)
    layout.addWidget(label)
    return frame


def _muted(text: str) -> QLabel:
    """Plain, muted, wrapping text."""
    label = plain_label(text)
    label.setObjectName("muted")
    return label


def _skill(kind: CastingKind) -> str:
    """The ritual skill of a kind, in words."""
    return (
        "Magic Ritual level"
        if kind is CastingKind.SPELL
        else "Religious Ceremony level"
    )


def _none_yet(kind: CastingKind) -> str:
    """What the Instant view says with nothing known."""
    what = "spells" if kind is CastingKind.SPELL else "miracles"
    return f"No {what} known as instant casts yet."


def _ritual_reference(view: CastingSheet) -> QLabel:
    """What a ritual costs and the colours' meaning (Rituals, "Casting a Ritual",
    "Casting Damage"; no casting penalty: R241)."""
    power = view.ritual.power
    samples = " ".join(
        _span(band.value, *BAND_COLOURS[band])
        for band in (Band.SAFE, Band.EDGE, Band.HURT)
    )
    label = QLabel(
        f"A ritual of level L takes L + 1 minutes and L + 1 {power}. Casting damage at "
        f"ritual skill R: {samples}; above R only for a casting known as an instant, "
        f"up to 2R; <s>out of reach</s>; beyond 2R it can't be scripted. Armour adds "
        f"no levels to a ritual (R241). Bold: known as an instant."
    )
    label.setWordWrap(True)
    return label


def _group_heading(group: RitualGroup) -> QLabel:
    """A list's heading: its name, place, the ritual skill and how many lines."""
    label = heading(
        f"{group.casting_list} ({group.place}) {DOT} {group.skill} {group.level} "
        f"{DOT} {len(group.lines)} lines"
    )
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label


def _ritual_row(
    line: RitualLine, group: RitualGroup, power: str, colour: str
) -> QLabel:
    """A line as rituals: its name and range, then its levels coloured by band
    (each level's time, cost and damage in the tooltip)."""
    chips: list[str] = []
    tips: list[str] = []
    for level in line.levels:
        text = escape(level.label)
        if level.known:
            text = f"<b>{text}</b>"

        if level.band in BAND_COLOURS:
            chips.append(_span(text, *BAND_COLOURS[level.band]))
        elif level.band is Band.OUT:
            chips.append(f"<s style='color:{colour}'>&nbsp;{text}&nbsp;</s>")
        else:
            chips.append(f"<span style='color:{colour}'>&nbsp;{text}&nbsp;</span>")

        n = level.level
        tips.append(
            f"{level.entry} (level {n}): {n + 1} minutes, {n + 1} {power}, "
            f"{level.damage}"
        )

    where = (
        f" <span style='color:{colour}'>{escape(line.range)}</span>"
        if line.range
        else ""
    )
    created = f" <span style='color:{colour}'>researched</span>" if line.created else ""
    best = line.summary
    label = QLabel(
        f"<b>{escape(line.title)}</b>{where}{created}<br>{' '.join(chips)} "
        f"<span style='color:{colour}'>{escape(best)}</span>"
    )
    label.setWordWrap(True)
    label.setToolTip("\n".join(tips))
    label.setAccessibleName(f"{line.title}: {best}")
    return label


def _span(text: str, background: str, foreground: str) -> str:
    """Text on a coloured background (a level's band)."""
    return (
        f"<span style='background-color:{background}; color:{foreground}'>"
        f"&nbsp;{text}&nbsp;</span>"
    )
