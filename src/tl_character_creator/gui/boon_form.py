"""The Kingdom Favour cards' forms (650; R128-R135): a boon to spend Favour on (one
form per boon, the card showing the one picked), and a Hero Ability (for the Hero
Ability boon, or granted by a GM). Each form says when what it would make changes.
"""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..character import (
    AdeptSkill,
    BackgroundApprenticeship,
    Boon,
    GiftOfWealth,
    HeroAbility,
    HeroAbilityBoon,
    Replay,
    RestorationOfTheSpirit,
    SpecialTuition,
    ThresholdIncrease,
    Tuition,
)
from ..character.abilities import describe_value
from ..character.state import CharacterState, purchase_name
from ..engine import CostEngine, Purchase, SkillPurchase
from ..engine.context import ChoiceValue
from ..rules.favour import (
    GIFT_GROATS,
    GIFT_MINIMUM_RANK,
    THRESHOLD_INCREASE,
    BoonKind,
    TuitionKind,
)
from ..rules.names import skill_base_name
from ..rules.skill_names import ADEPT_ROWS
from ..rules.stats import Stat, ThresholdStat
from .catalogue import Step, Taking, offer
from .choice_form import ChoiceForm
from .choice_rows import ChoiceRow, background_skills, choice_row
from .favour import (
    TuitionOffer,
    TuitionSection,
    points,
    tuition_offers,
    tuition_points,
    tuition_sections,
)
from .guild_choice_form import chain_values, skill_values
from .page_parts import discard, muted_label, scrolled

EXAMPLE_HEIGHT = 180
"""The most height a Hero Ability's example text takes on a card (it scrolls)."""
OTHER_HERO = "Other (not on the list)"
"""The Hero Ability picker's entry for one the Refs made up, named by hand (R130)."""
MOST_FAVOUR = 100
"""The spin boxes' bound on Kingdom Favour (a boon's, a Hero Ability's, an
adjustment's): not a rule, just well beyond any character's."""
NOTHING = "None"
"""A Special Tuition's second or third opening left empty."""


class HeroForm(QWidget):
    """A Hero Ability: a known one (with its parameters, e.g. Flexible Fighter's two
    weapon types, and what the example page says it does) or one named by hand, and
    the Kingdom Favour put into it (its tier; buying one held again makes it "more
    potent")."""

    changed = Signal()
    """The ability described changed."""

    def __init__(self, engine: CostEngine, parent: QWidget | None = None) -> None:
        """A form offering the known Hero Abilities (`hero_abilities.yaml`)."""
        super().__init__(parent)
        self._engine = engine
        self._form = QFormLayout(self)
        self._form.setContentsMargins(0, 0, 0, 0)
        self.name = QComboBox()
        self.name.setAccessibleName("Hero Ability")
        self.name.addItems([h.name for h in engine.curation.hero_abilities])
        self.name.addItem(OTHER_HERO)
        self.other = QLineEdit()
        self.other.setAccessibleName("Other Hero Ability")
        self.other.setPlaceholderText("Its name, as the Character Ref agreed it")
        self.text = QLineEdit()
        self.text.setAccessibleName("What it does")
        self.tier = QSpinBox()
        self.tier.setAccessibleName("Kingdom Favour")
        self.tier.setRange(1, MOST_FAVOUR)
        self._examples = {e.name: e for e in engine.dataset.hero_ability_examples}
        self.example = muted_label("")
        self.example.setAccessibleName("What the example says")
        self._example_area = scrolled(self.example)  # (some run to a dozen lines)
        self._example_area.setMaximumHeight(EXAMPLE_HEIGHT)
        self._parameters: dict[str, QLineEdit] = {}
        self._form.addRow("Hero Ability", self.name)
        self._form.addRow(self._example_area)
        self._form.addRow("Name", self.other)
        self._form.addRow("What it does", self.text)
        self._form.addRow("Kingdom Favour", self.tier)
        self.name.currentIndexChanged.connect(self._picked)
        for field in (self.other, self.text):
            field.textChanged.connect(self.changed)

        self.tier.valueChanged.connect(self.changed)
        self.setFocusProxy(self.name)
        self._picked()

    def ability(self) -> HeroAbility | None:
        """The Hero Ability described (None: one named by hand with no name)."""
        known = self.name.currentText() != OTHER_HERO
        name = self.name.currentText() if known else self.other.text().strip()
        if not name:
            return None

        curated = self._engine.curation.hero_ability(name)
        example = curated.parameters if curated else {}
        typed = {k: box.text().strip() for k, box in self._parameters.items()}
        return HeroAbility(
            name=name,
            tier=self.tier.value(),
            # only what differs from the example's: the character's change it (R130)
            parameters={k: v for k, v in typed.items() if v and v != example.get(k)},
            text=None if known else self.text.text().strip() or None,
        )

    def _picked(self) -> None:
        """Show what the ability picked takes: a known one its parameters (as the
        example has them), one named by hand its name and what it does."""
        for box in self._parameters.values():
            self._form.removeRow(box)

        self._parameters = {}
        curated = self._engine.curation.hero_ability(self.name.currentText())
        other = curated is None
        for widget in (self.other, self.text):
            self._form.setRowVisible(widget, other)

        example = self._examples.get(self.name.currentText())
        said = f"Cost: {example.cost}\n\n{example.effect}" if example else ""
        if curated is not None and curated.note:  # e.g. the curation's reading
            said = f"{said}\n\n{curated.note}" if said else curated.note

        self.example.setText(said)
        self._form.setRowVisible(self._example_area, bool(said))

        for key, value in (curated.parameters if curated else {}).items():
            box = QLineEdit(value)
            box.setAccessibleName(key)
            box.textChanged.connect(self.changed)
            self._form.addRow(key.replace("_", " ").capitalize(), box)
            self._parameters[key] = box

        self.changed.emit()


def _swap_row_form(
    layout: QVBoxLayout,
    old: ChoiceForm | None,
    row: ChoiceRow,
    replay: Replay,
    engine: CostEngine,
    *,
    granted: bool,
) -> ChoiceForm:
    """A row's card fields (e.g. an Adept's ability and weapon type) in place of
    `old` at the end of `layout` (discarded: it drew over the new one until
    deleted), its purchase checked as `granted` (an Adept for Favour) or bought (a
    Tuition's). Its own price line is hidden: it would give the character's class
    price, and the card previews the boon's own; so is a background skill's "Free"
    box (a boon's purchase isn't one of the background's free levels)."""
    if old is not None:
        layout.removeWidget(old)
        discard(old)

    def price(
        purchase: Purchase,
        siblings: Sequence[Purchase] = (),
        *,
        taking: Taking = Taking.OFFERED,
    ) -> Step:
        """The row's purchase as a step, for its fields' checks."""
        name = purchase_name(purchase)
        how = Taking.GRANTED if granted else taking
        return offer(purchase, name, replay, engine, siblings, taking=how)

    fields = ChoiceForm(row, replay.state, engine, price)
    fields.summary.hide()
    if fields.free is not None:
        fields.free.setChecked(False)
        fields.free.hide()

    layout.addWidget(fields)
    return fields


class _BoonFields(QWidget):
    """One boon's fields: it says when the boon they describe changes."""

    changed = Signal()
    """The boon described changed."""

    def boon(self) -> Boon | None:
        """The boon described (None: not complete)."""
        raise NotImplementedError

    def why_not(self) -> str | None:
        """Why the boon can't be had at all (e.g. no Spiritual Influence to
        remove), if so."""
        return None

    def prepare(self) -> None:
        """Work out what the fields offer, when first shown (most do it at once)."""


class _ThresholdFields(_BoonFields):
    """Threshold Increase: "Life Threshold by 9, or their Mana/Standing Threshold by
    20", for points bought after it (R128)."""

    def __init__(self) -> None:
        """A stat to pick."""
        super().__init__()
        self._stat = QComboBox()
        self._stat.setAccessibleName("Threshold")
        self._stats: list[ThresholdStat] = [Stat.LIFE, Stat.MANA, Stat.STANDING]
        for stat in self._stats:
            self._stat.addItem(f"{stat.value.title()} (+{THRESHOLD_INCREASE[stat]})")

        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.addRow("Threshold", self._stat)
        self._stat.currentIndexChanged.connect(self.changed)
        self.setFocusProxy(self._stat)

    def boon(self) -> Boon | None:
        """The threshold picked."""
        return ThresholdIncrease(stat=self._stats[self._stat.currentIndex()])


class _AdeptFields(_BoonFields):
    """Adept Skill: "a Weapon/Spell or Miracle Adept of a level equal to the number
    of Kingdom Favour points they exchange", owned for no CP: an Adept row's card
    (`ChoiceForm`), its level the Favour spent."""

    def __init__(self, replay: Replay, engine: CostEngine) -> None:
        """The race's Adept rows, and the fields of the one picked."""
        super().__init__()
        self._replay = replay
        self._engine = engine
        state = replay.state
        race = engine.dataset.race(state.race)
        self._rows = [r for r in race.skills if skill_base_name(r.skill) in ADEPT_ROWS]
        self._row = QComboBox()
        self._row.setAccessibleName("Adept")
        self._row.addItems([skill_base_name(r.skill) for r in self._rows])
        self._fields: ChoiceForm | None = None
        self._row_shown: ChoiceRow | None = None
        """The Adept row picked, as the character has it (why it's closed, if so)."""
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        form = QFormLayout()
        form.addRow("Adept", self._row)
        self._layout.addLayout(form)
        self._row.currentIndexChanged.connect(self._show_row)
        self.setFocusProxy(self._row)
        if self._rows:
            self._show_row()

    def why_not(self) -> str | None:
        """No Adept on the race's table, or none of the one picked to be had yet
        (e.g. a Magic Adept with no spell known: its reason)."""
        if not self._rows:
            return "The race's skill table has no Adept."

        return self._row_shown.closed if self._row_shown else None

    def boon(self) -> Boon | None:
        """The Adept ability picked (its level: the Favour spent)."""
        purchase = self._fields.purchase() if self._fields else None
        if not isinstance(purchase, SkillPurchase):
            return None

        return AdeptSkill(purchase=purchase)

    def _show_row(self) -> None:
        """The Adept row's fields (its ability, and its weapon type or chain)."""
        row = choice_row(
            self._rows[self._row.currentIndex()], self._replay.state, self._engine
        )
        self._row_shown = row
        self._fields = _swap_row_form(
            self._layout, self._fields, row, self._replay, self._engine, granted=True
        )
        self._fields.changed.connect(self.changed)
        self.changed.emit()


class _GiftFields(_BoonFields):
    """Gift of Wealth: value of up to 21 groats per Favour (no Rank limit), or
    requisitioned equipment needing Rank 20 / 60 / 100 for 1 / 2 / 3 Favour (R135)."""

    def __init__(self) -> None:
        """What's given, the Favour spent, and whether it's equipment."""
        super().__init__()
        self._item = QLineEdit()
        self._item.setAccessibleName("Item")
        self._item.setPlaceholderText("e.g. a superior longsword, or 42 groats")
        self._favour = QSpinBox()
        self._favour.setAccessibleName("Kingdom Favour")
        self._favour.setRange(1, MOST_FAVOUR)
        self._equipment = QCheckBox(
            "Requisitioned equipment (needs Rank "
            + " / ".join(str(r) for r in GIFT_MINIMUM_RANK.values())
            + " for "
            + " / ".join(str(f) for f in GIFT_MINIMUM_RANK)
            + " Favour)"
        )
        self._worth = QLabel()
        self._worth.setObjectName("muted")
        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.addRow("Item", self._item)
        form.addRow("Kingdom Favour", self._favour)
        form.addRow(self._equipment)
        form.addRow(self._worth)
        self._item.textChanged.connect(self.changed)
        self._favour.valueChanged.connect(self._show_worth)
        self._equipment.toggled.connect(self._show_worth)
        self.setFocusProxy(self._item)
        self._show_worth()

    def boon(self) -> Boon | None:
        """The gift described (None: nothing named)."""
        item = self._item.text().strip()
        if not item:
            return None

        return GiftOfWealth(
            item=item,
            favour=self._favour.value(),
            equipment=self._equipment.isChecked(),
        )

    def _show_worth(self) -> None:
        """What the Favour is worth as value (equipment goes by the table)."""
        equipment = self._equipment.isChecked()
        self._favour.setMaximum(max(GIFT_MINIMUM_RANK) if equipment else MOST_FAVOUR)
        worth = f"Worth up to {GIFT_GROATS * self._favour.value()} groats."
        self._worth.setText("" if equipment else worth)
        self.changed.emit()


class _SpecialTuitionFields(_BoonFields):
    """Special Tuition: "1 skill that they would not normally have access to",
    counted as Advanced Training; restricted (Character Ref approval): a ritual
    level, one level of a school / Path, one chain to level 10, or three castings,
    so up to three."""

    def __init__(self, state: CharacterState, engine: CostEngine) -> None:
        """What it opens: a race-table skill, or a spell / miracle chain known."""
        super().__init__()
        self._values = skill_values(state, engine) + chain_values(state, engine)
        self._restricted = QCheckBox("Restricted (Character Ref approval)")
        self._opens = [QComboBox() for _ in range(3)]
        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.addRow(self._restricted)
        for number, box in enumerate(self._opens):
            box.setAccessibleName(f"Opens {number + 1}")
            if number:
                box.addItem(NOTHING)

            box.addItems([describe_value(v) for v in self._values])
            box.currentIndexChanged.connect(self.changed)
            form.addRow("Opens" if number == 0 else "and", box)

        self._form = form
        self._restricted.toggled.connect(self._show_opens)
        self.setFocusProxy(self._restricted)
        self._show_opens()

    def why_not(self) -> str | None:
        """Nothing to open."""
        return None if self._values else "There's no skill or chain to open."

    def boon(self) -> Boon | None:
        """What the tuition opens (one, or up to three restricted)."""
        opened: list[ChoiceValue] = []
        for number, box in enumerate(self._opens):
            if number and not self._restricted.isChecked():
                break

            at = box.currentIndex() - (1 if number else 0)
            if 0 <= at < len(self._values) and self._values[at] not in opened:
                opened.append(self._values[at])  # (the same one twice opens it once)

        if not opened:
            return None

        return SpecialTuition(opens=opened, restricted=self._restricted.isChecked())

    def _show_opens(self) -> None:
        """Three openings for a restricted tuition, one otherwise."""
        for box in self._opens[1:]:
            self._form.setRowVisible(box, self._restricted.isChecked())

        self.changed.emit()


class _TuitionFields(_BoonFields):
    """Arcane / Battle / Scouting Tuition: one purchase at the Mage or Priest /
    Warrior / Scout base cost for the race, with no guild reduction, or 10 Mana /
    Standing (Arcane) or 6 Life (Battle) points (R129)."""

    def __init__(self, replay: Replay, engine: CostEngine) -> None:
        """Which tuition, where to look (a category, a school or Path, or points),
        and what to buy there."""
        super().__init__()
        self._replay = replay
        self._engine = engine
        self._kind = QComboBox()
        self._kind.setAccessibleName("Tuition")
        self._kinds = list(TuitionKind)
        self._kind.addItems([f"{k.value.title()} Tuition" for k in self._kinds])
        self._section = QComboBox()
        self._section.setAccessibleName("From")
        self._offer = QComboBox()
        self._offer.setAccessibleName("Buys")
        self._count = QSpinBox()
        self._count.setAccessibleName("Points")
        self._sections: list[TuitionSection | ThresholdStat] = []
        """Each section, by position: where to buy from, or a stat for points."""
        self._offers: list[TuitionOffer] = []
        self._row_fields: ChoiceForm | None = None
        """The card fields of a row picked (e.g. a Weapon Adept's ability)."""
        form = QFormLayout()
        form.addRow("Tuition", self._kind)
        form.addRow("From", self._section)
        form.addRow("Buys", self._offer)
        form.addRow("Points", self._count)
        self._form = form
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.addLayout(form)
        self._kind.currentIndexChanged.connect(self._show_sections)
        self._section.currentIndexChanged.connect(self._show_offers)
        self._offer.currentIndexChanged.connect(self._show_offer)
        self._count.valueChanged.connect(self.changed)
        self.setFocusProxy(self._kind)
        self._prepared = False

    def prepare(self) -> None:
        """Work out the first tuition's sections and offers, the first time the
        Tuition boon is picked (not each time the card opens)."""
        if not self._prepared:
            self._prepared = True
            self._show_sections()

    def why_not(self) -> str | None:
        """No section to buy from, or one with nothing left."""
        if self._prepared and not self._sections:
            return "The race's skill table has nothing this Tuition can buy."

        picked = self._picked_section()
        if isinstance(picked, TuitionSection) and not self._offers:
            return f"Nothing left to buy from {picked.title}."

        return None

    def boon(self) -> Boon | None:
        """The tuition and what it buys."""
        kind = self._kinds[self._kind.currentIndex()]
        picked = self._picked_section()
        purchases: list[Purchase] = []
        if isinstance(picked, Stat):  # a stat's points
            purchases = points(picked, self._count.value())
        elif 0 <= self._offer.currentIndex() < len(self._offers):
            buys = self._offers[self._offer.currentIndex()].buys
            if not isinstance(buys, ChoiceRow):
                purchases = [buys]
            elif (chosen := self._row_picked()) is not None:
                purchases = [chosen]

        if not purchases:
            return None

        return Tuition(tuition=kind, purchases=purchases)

    def _picked_section(self) -> TuitionSection | ThresholdStat | None:
        """The section picked: where to buy from, a stat for points, or None."""
        at = self._section.currentIndex()
        return self._sections[at] if 0 <= at < len(self._sections) else None

    def _show_sections(self) -> None:
        """Where the tuition picked can buy from, and the points it may buy."""
        kind = self._kinds[self._kind.currentIndex()]
        sections = tuition_sections(self._replay, self._engine, kind)
        stats, most = tuition_points(kind)
        self._sections = [*sections, *stats]
        self._section.blockSignals(True)
        self._section.clear()
        self._section.addItems([s.title for s in sections])
        self._section.addItems([f"{stat.value.title()} points" for stat in stats])
        self._section.blockSignals(False)
        self._count.setRange(1, max(most, 1))
        self._count.setValue(max(most, 1))
        self._show_offers()

    def _show_offers(self) -> None:
        """What the section picked offers (worked out now: every list's at once
        was slow), or how many points."""
        picked = self._picked_section()
        points_picked = isinstance(picked, Stat)
        self._form.setRowVisible(self._offer, not points_picked)
        self._form.setRowVisible(self._count, points_picked)
        self._offers = []
        if isinstance(picked, TuitionSection):
            self._offers = tuition_offers(self._replay, self._engine, picked)

        self._offer.blockSignals(True)
        self._offer.clear()
        self._offer.addItems([o.label for o in self._offers])
        self._offer.blockSignals(False)
        self._show_offer()

    def _show_offer(self) -> None:
        """The card fields of a row picked (an Adept, a Favoured Weapon ...), or
        none for a step."""
        at = self._offer.currentIndex()
        buys = self._offers[at].buys if 0 <= at < len(self._offers) else None
        if isinstance(buys, ChoiceRow):
            self._row_fields = _swap_row_form(
                self._layout,
                self._row_fields,
                buys,
                self._replay,
                self._engine,
                granted=False,
            )
            self._row_fields.changed.connect(self.changed)
        elif self._row_fields is not None:
            self._layout.removeWidget(self._row_fields)
            discard(self._row_fields)
            self._row_fields = None

        self.changed.emit()

    def _row_picked(self) -> Purchase | None:
        """What the row's fields describe (None: not complete)."""
        return self._row_fields.purchase() if self._row_fields else None


class _BackgroundFields(_BoonFields):
    """Background Apprenticeship: "a background skill at the Mastery level at no
    cost", outside the background limit."""

    def __init__(self, state: CharacterState, engine: CostEngine) -> None:
        """The background skills (the character's background's first)."""
        super().__init__()
        self._skill = QComboBox()
        self._skill.setAccessibleName("Background skill")
        self._skill.addItems(background_skills(state, engine))
        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.addRow("Background skill", self._skill)
        self._skill.currentIndexChanged.connect(self.changed)
        self.setFocusProxy(self._skill)

    def why_not(self) -> str | None:
        """No background skill to pick."""
        return None if self._skill.count() else "There's no background skill to pick."

    def boon(self) -> Boon | None:
        """The background skill picked."""
        return BackgroundApprenticeship(skill=self._skill.currentText())


class _HeroFields(_BoonFields):
    """The Hero Ability boon: a new Hero Ability, or more Favour on one held ("make
    an existing Hero Ability more potent"); restricted (Character Ref approval)."""

    def __init__(self, engine: CostEngine) -> None:
        """A Hero Ability form."""
        super().__init__()
        self.hero = HeroForm(engine)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.hero)
        self.hero.changed.connect(self.changed)
        self.setFocusProxy(self.hero)

    def boon(self) -> Boon | None:
        """The Hero Ability described."""
        ability = self.hero.ability()
        return None if ability is None else HeroAbilityBoon(ability=ability)


class _RestorationFields(_BoonFields):
    """Restoration of the Spirit: remove a Spiritual Influence (restricted:
    Character Ref approval)."""

    def __init__(self, influences: list[str]) -> None:
        """The Spiritual Influences held."""
        super().__init__()
        self._influence = QComboBox()
        self._influence.setAccessibleName("Spiritual Influence")
        self._influence.addItems(influences)
        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.addRow("Spiritual Influence", self._influence)
        self._influence.currentIndexChanged.connect(self.changed)
        self.setFocusProxy(self._influence)

    def why_not(self) -> str | None:
        """No Spiritual Influence held."""
        return None if self._influence.count() else "No Spiritual Influence to remove."

    def boon(self) -> Boon | None:
        """The Spiritual Influence picked."""
        name = self._influence.currentText()
        return RestorationOfTheSpirit(influence=name) if name else None


class BoonForm(QWidget):
    """A boon to spend Kingdom Favour on: which, and its fields."""

    changed = Signal()
    """The boon described changed."""

    def __init__(
        self,
        replay: Replay,
        engine: CostEngine,
        influences: list[str],
        parent: QWidget | None = None,
    ) -> None:
        """The eight boons (650), for the character as replayed (`influences`: the
        Spiritual Influences held)."""
        super().__init__(parent)
        state = replay.state
        self._fields: dict[BoonKind, _BoonFields] = {
            BoonKind.THRESHOLD_INCREASE: _ThresholdFields(),
            BoonKind.ADEPT_SKILL: _AdeptFields(replay, engine),
            BoonKind.GIFT_OF_WEALTH: _GiftFields(),
            BoonKind.SPECIAL_TUITION: _SpecialTuitionFields(state, engine),
            BoonKind.TUITION: _TuitionFields(replay, engine),
            BoonKind.BACKGROUND_APPRENTICESHIP: _BackgroundFields(state, engine),
            BoonKind.HERO_ABILITY: _HeroFields(engine),
            BoonKind.RESTORATION_OF_THE_SPIRIT: _RestorationFields(influences),
        }
        self.kind = QComboBox()
        self.kind.setAccessibleName("Boon")
        self._kinds = list(self._fields)
        self.kind.addItems([kind.label for kind in self._kinds])
        self._stack = QStackedWidget()
        for fields in self._fields.values():
            self._stack.addWidget(fields)
            fields.changed.connect(self._show_why_not)

        self._why_not = QLabel()
        self._why_not.setObjectName("muted")
        self._why_not.setWordWrap(True)
        form = QFormLayout()
        form.addRow("Boon", self.kind)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(form)
        layout.addWidget(self._stack)
        layout.addWidget(self._why_not)
        self.kind.currentIndexChanged.connect(self._show_kind)
        self.setFocusProxy(self.kind)
        self._show_kind()

    def boon(self) -> Boon | None:
        """The boon described (None: not complete)."""
        fields = self._fields[self._kinds[self.kind.currentIndex()]]
        return None if fields.why_not() else fields.boon()

    def _show_kind(self) -> None:
        """The fields of the boon picked, or why it can't be had."""
        fields = self._fields[self._kinds[self.kind.currentIndex()]]
        fields.prepare()
        self._stack.setCurrentWidget(fields)
        self._show_why_not()

    def _show_why_not(self) -> None:
        """Why the boon picked can't be had, if so (it may change with its fields,
        e.g. a Tuition's section with nothing left)."""
        fields = self._fields[self._kinds[self.kind.currentIndex()]]
        why_not = fields.why_not()
        self._why_not.setText(why_not or "")
        self._why_not.setVisible(why_not is not None)
        self.changed.emit()
