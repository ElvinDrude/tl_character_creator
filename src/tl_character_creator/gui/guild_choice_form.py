"""The card for a guild choice made after joining: its option (if it has options)
and the value it names (free text, a number, a chain, a skill), as a `MakeChoice`
event."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QFormLayout, QLineEdit, QSpinBox, QWidget

from ..character import MakeChoice
from ..character.abilities import describe_value
from ..character.choices import same_chain
from ..character.state import CharacterState
from ..engine import CostEngine
from ..engine.context import ChoiceValue
from ..rules.castings import CastingKind
from ..rules.effects import ValueKind
from ..rules.names import skill_base_name
from .choice_rows import known_chains
from .guild_choices import MOST_AMOUNT, GuildChoice, choice_label


class GuildChoiceForm(QWidget):
    """A guild choice's option and value."""

    changed = Signal()
    """The pick changed (it may now be complete, or not)."""

    def __init__(
        self,
        choice: GuildChoice,
        state: CharacterState,
        engine: CostEngine,
        parent: QWidget | None = None,
    ) -> None:
        """A form for a pick of `choice`."""
        super().__init__(parent)
        self._choice = choice
        self.option: QComboBox | None = None
        self.text: QLineEdit | None = None
        self.number: QSpinBox | None = None
        self.level: QSpinBox | None = None
        self.values: QComboBox | None = None
        self._values: list[ChoiceValue] = []
        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        if choice.options:
            self.option = QComboBox()
            self.option.setAccessibleName("Option")
            self.option.addItems(choice.options)
            form.addRow("Option", self.option)

        kind = choice.value
        if kind is ValueKind.TEXT:
            self.text = QLineEdit()
            self.text.setAccessibleName("Value")
            form.addRow("Value", self.text)
        elif kind is ValueKind.LEVEL:
            self.number = QSpinBox()
            self.number.setRange(0, MOST_AMOUNT)
            self.number.setAccessibleName("Value")
            form.addRow("Value", self.number)
        elif kind in (ValueKind.CHAIN, ValueKind.SKILL):
            self._values = chain_values(state, engine)
            if kind is ValueKind.SKILL:
                self._values = skill_values(state, engine) + self._values

            self.values = QComboBox()
            self.values.setAccessibleName("Value")
            if choice.same_as is not None:
                self._values = _same_as_values(self._values, choice.same_as, state)
                if not self._values:  # (a placeholder would unset a value's pick)
                    first = choice_label(choice.same_as)
                    self.values.setPlaceholderText(f"Choose the {first} first")

            self.values.addItems([describe_value(v) for v in self._values])
            form.addRow("Chain" if kind is ValueKind.CHAIN else "Skill", self.values)

        if choice.level is not None and kind is not ValueKind.LEVEL:
            self.level = QSpinBox()
            self.level.setRange(0, max(choice.level, 0))
            self.level.setValue(self.level.maximum())
            self.level.setAccessibleName("Level")
            form.addRow("Level", self.level)

        for box in (self.option, self.values):
            if box is not None:
                box.currentIndexChanged.connect(self.changed)

        if self.text is not None:
            self.text.textChanged.connect(self.changed)

        for spin in (self.number, self.level):
            if spin is not None:
                spin.valueChanged.connect(self.changed)

        first: Any = self.option or self.text or self.number or self.values
        if first is not None:
            self.setFocusProxy(first)

    def event_made(self) -> MakeChoice | None:
        """The pick as an event (None: incomplete, e.g. no text typed)."""
        option = self.option.currentText() if self.option else None
        value: ChoiceValue | None = None
        if self.text is not None:
            typed = self.text.text().strip()
            if not typed:
                return None

            value = ChoiceValue(text=typed)
        elif self.number is not None:
            value = ChoiceValue(level=self.number.value())
        elif self.values is not None:
            index = self.values.currentIndex()
            if not 0 <= index < len(self._values):
                return None

            value = self._values[index]

        if self.level is not None and value is not None:
            value = value.model_copy(update={"level": self.level.value()})

        return MakeChoice(choice=self._choice.id, option=option, value=value)


def _same_as_values(
    values: list[ChoiceValue], same_as: str, state: CharacterState
) -> list[ChoiceValue]:
    """The values that name what choice `same_as` picked (e.g. the Towers'
    mastered chain: only the specialised chain; none before it's picked)."""
    earlier = state.guild.values.get(same_as, []) if state.guild else []
    return [v for v in values if any(same_chain(v, e) for e in earlier)]


def skill_values(state: CharacterState, engine: CostEngine) -> list[ChoiceValue]:
    """The race table's skills, by name, as values."""
    race = engine.dataset.race(state.race)
    names = dict.fromkeys(skill_base_name(row.skill) for row in race.skills)
    return [ChoiceValue(skill=name) for name in names]


def chain_values(state: CharacterState, engine: CostEngine) -> list[ChoiceValue]:
    """The spell and miracle chains the character knows, as values."""
    return [
        ChoiceValue(casting_list=listed, chain=chain)
        for kind in (CastingKind.SPELL, CastingKind.MIRACLE)
        for listed, chain in known_chains(state, engine, kind)
    ]
