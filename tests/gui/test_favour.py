"""The Kingdom Favour tab (650; R128-R135): the ledger, Hero Abilities, what the
Tuitions offer, a boon's preview, and the cards that adjust Favour, spend it on any
of the eight boons, and record a GM's Hero Ability."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QCheckBox, QComboBox, QLabel, QLineEdit, QSpinBox

from tests.helpers import casting, play, skill
from tl_character_creator.character import (
    AdjustFavour,
    BackgroundApprenticeship,
    Character,
    Created,
    GainHeroAbility,
    GiftOfWealth,
    HeroAbility,
    HeroAbilityBoon,
    Replay,
    Replayer,
    SpecialTuition,
    SpendFavour,
    ThresholdIncrease,
    Tuition,
)
from tl_character_creator.character.state import CharacterState
from tl_character_creator.engine import CostEngine, SkillPurchase
from tl_character_creator.engine.context import ChoiceValue
from tl_character_creator.gui import boon_form
from tl_character_creator.gui.boon_form import OTHER_HERO, BoonForm, HeroForm
from tl_character_creator.gui.choice_form import ChoiceForm
from tl_character_creator.gui.favour import (
    TuitionOffer,
    TuitionSection,
    boon_preview,
    favour_view,
    preview,
    tuition_offers,
    tuition_sections,
)
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.view import event_title
from tl_character_creator.gui.window import PREVIEW_PAUSE_MS, MainWindow
from tl_character_creator.rules.favour import BoonKind, TuitionKind
from tl_character_creator.rules.stats import Stat

from .widgets import named_button

WARRIOR_40 = Created(race="Human", classes=["Warrior"], cp=400)
"""A Rank 40 Human Warrior: 2 Kingdom Favour due."""
MAGE_40 = Created(race="Human", classes=["Mage"], cp=400)
"""A Rank 40 Human Mage."""


def test_the_ledger_adds_up(replayer: Replayer) -> None:
    """Due from Rank (40 / 20 = 2), an adjustment given (with why), a boon spent,
    the balance; a GM's Hero Ability is held once, with its grant to take off (it
    was listed again as a grant)."""
    medic = HeroAbility(name="Battlefield Medic")
    replay = play(
        replayer,
        WARRIOR_40,
        AdjustFavour(amount=1, note="Defending the West Gate"),
        SpendFavour(boon=ThresholdIncrease(stat=Stat.LIFE)),
        GainHeroAbility(ability=medic, note="The Baron"),
    )
    shown = favour_view(replay)
    assert (shown.rank, shown.due, shown.balance) == (40, 2, 2)
    assert [(a.text, a.favour, a.note) for a in shown.adjustments] == [
        ("Given", 1, "Defending the West Gate")
    ]
    assert [(s.text, s.favour, s.index) for s in shown.spent] == [
        ("Life Threshold +9", 1, 2)
    ]
    assert [(h.name, h.source, h.granted) for h in shown.heroes] == [
        ("Battlefield Medic", "granted", 3)
    ]
    assert shown.influences == []


def test_the_tuitions_offer_their_categories_and_lists(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Battle Tuition: weapon, armour and shield skills; Scouting: knowledge and
    subterfuge; Arcane: every school or Path list the casting tabs offer. What's
    owned isn't offered again."""
    replay = play(
        replayer, MAGE_40, skill("Ambidexterity"), casting("Fire", "Ignite")
    )  # (a spell known opens the Magic Adept row)
    battle = tuition_sections(replay, engine, TuitionKind.BATTLE)
    assert [s.title for s in battle] == ["Weapons and Shields", "Armour"]
    scouting = tuition_sections(replay, engine, TuitionKind.SCOUTING)
    assert [s.title for s in scouting] == ["Knowledge", "Subterfuge"]
    arcane = tuition_sections(replay, engine, TuitionKind.ARCANE)
    titles = [s.title for s in arcane]
    assert titles[0] == "Magic skills" and "General" in titles
    assert "Miracles skills" in titles
    magic = [o.label for o in tuition_offers(replay, engine, arcane[0])]
    assert "Magic Adept\u2026" in magic
    labels = [o.label for o in tuition_offers(replay, engine, battle[0])]
    assert "Ambidexterity" not in labels
    assert "1H Weapon Proficiency (1H Sharp)" in labels
    general = next(s for s in arcane if s.title == "General")
    assert "Detect Magic" in [o.label for o in tuition_offers(replay, engine, general)]


def test_a_boons_preview_says_its_cost_and_findings(replayer: Replayer) -> None:
    """The preview says the Favour and what's left, a Tuition's CP, and its
    findings: overspending is a warning; Gift of Wealth equipment for 3 Favour
    below Rank 100 can't be had (R135)."""
    character = Character(name="Wren", events=[WARRIOR_40])
    tuition = Tuition(
        tuition=TuitionKind.BATTLE,
        purchases=[SkillPurchase(skill="Chain Proficiency")],
    )
    result = preview(replayer, character, SpendFavour(boon=tuition))
    told = boon_preview(result, 1, 2)
    assert told.lines == ["Costs 1 Kingdom Favour (1 left).", "Costs 4 CP."]
    assert not told.blocked
    gift = GiftOfWealth(item="a legendary sword", favour=3, equipment=True)
    result = preview(replayer, character, SpendFavour(boon=gift))
    told = boon_preview(result, 3, 2)
    assert told.lines[0] == "Costs 3 Kingdom Favour (1 more than you have)."
    assert told.blocked
    assert any(line.startswith("Needs approval: ") for line in told.lines)
    assert any("needs Rank 100" in line for line in told.lines)


def test_favour_events_have_titles() -> None:
    """History names Favour given or withheld, a boon, and a GM's grant."""
    assert event_title(AdjustFavour(amount=-1)) == "Withheld 1 Kingdom Favour"
    life = SpendFavour(boon=ThresholdIncrease(stat=Stat.LIFE))
    assert event_title(life) == "Spent 1 Kingdom Favour: Life Threshold +9"
    grant = GainHeroAbility(ability=HeroAbility(name="Natural Cure"))
    assert event_title(grant) == "Granted Hero Ability: Natural Cure"


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a Rank 40 Human Warrior (2 Kingdom Favour)."""
    return MainWindow(Session(replayer, Character(name="Wren", events=[WARRIOR_40])))


def boon_card(window: MainWindow, kind: BoonKind) -> BoonForm:
    """Open the Spend card and pick a boon (previewed)."""
    named_button(window.favour_page, "Spend Kingdom Favour").click()
    assert window.dialog is not None
    form = window.dialog.findChild(BoonForm)
    assert form is not None
    form.kind.setCurrentText(kind.label)
    previewed()
    return form


def previewed() -> None:
    """Let the Spend card preview the boon (it waits for typing to pause)."""
    QTest.qWait(PREVIEW_PAUSE_MS + 50)


def test_the_tab_adjusts_favour_and_takes_it_off(window: MainWindow) -> None:
    """Adjust... adds Favour withheld, with why; the ledger shows it, and Remove
    takes it off again."""
    named_button(window.favour_page, "Adjust Kingdom Favour").click()
    sheet = window.dialog
    assert sheet is not None
    amount = sheet.findChild(QSpinBox)
    why = sheet.findChild(QLineEdit)
    assert amount is not None and why is not None
    amount.setValue(-1)
    why.setText("A point delayed by 10 ranks")
    sheet.button("Add").click()
    events = window.session.character.events
    assert events[-1] == AdjustFavour(amount=-1, note="A point delayed by 10 ranks")
    named_button(
        window.favour_page, "Remove Withheld -1: A point delayed by 10 ranks"
    ).click()
    assert len(window.session.character.events) == 1


@pytest.mark.parametrize(
    ("kind", "typed", "boon"),
    [
        (BoonKind.THRESHOLD_INCREASE, None, ThresholdIncrease(stat=Stat.LIFE)),
        (
            BoonKind.GIFT_OF_WEALTH,
            "42 groats",
            GiftOfWealth(item="42 groats", favour=1),
        ),
        (
            BoonKind.BACKGROUND_APPRENTICESHIP,
            None,
            BackgroundApprenticeship(skill="Animal Husbandry"),
        ),
        (
            BoonKind.HERO_ABILITY,
            None,
            # the example's parameters, unchanged, aren't saved (R130)
            HeroAbilityBoon(ability=HeroAbility(name="Flexible Fighter")),
        ),
    ],
)
def test_a_boon_is_spent_from_the_card(
    window: MainWindow, kind: BoonKind, typed: str | None, boon: object
) -> None:
    """A boon picked on the Spend card (with its first choices, and any text typed)
    is spent at the end of the timeline, and the card says what it costs."""
    form = boon_card(window, kind)
    if typed is not None:
        field = next(f for f in form.findChildren(QLineEdit) if f.isVisibleTo(form))
        field.setText(typed)
        previewed()

    sheet = window.dialog
    assert sheet is not None
    said = next(
        label.text()
        for label in sheet.findChildren(QLabel)
        if label.accessibleName() == "What it would do"
    )
    assert said.startswith("Costs 1 Kingdom Favour")
    sheet.button("Spend").click()
    assert window.session.character.events[-1] == SpendFavour(boon=boon)  # pyright: ignore[reportArgumentType]
    assert window.session.replay.state.favour_spent


def test_a_tuition_buys_at_its_class_cost(qapp: object, replayer: Replayer) -> None:
    """A Mage's Battle Tuition buys an armour skill at Warrior cost (R129): the card
    offers the Armour skills, and the purchase costs CP."""
    mage = Session(replayer, Character(name="Wren", events=[MAGE_40]))
    window = MainWindow(mage)
    form = boon_card(window, BoonKind.TUITION)
    boxes = {box.accessibleName(): box for box in form.findChildren(QComboBox)}
    boxes["Tuition"].setCurrentText("Battle Tuition")
    boxes["From"].setCurrentText("Armour")
    boxes["Buys"].setCurrentText("Chain Proficiency")
    previewed()
    assert window.dialog is not None
    window.dialog.button("Spend").click()
    last = window.session.character.events[-1]
    assert isinstance(last, SpendFavour) and isinstance(last.boon, Tuition)
    assert last.boon.purchases == [SkillPurchase(skill="Chain Proficiency")]
    assert window.session.replay.results[-1].cost == 4


def test_points_and_an_adept_are_offered(window: MainWindow) -> None:
    """Battle Tuition can buy up to 6 Life points instead; an Adept Skill is an
    Adept row's card (its level the Favour spent)."""
    form = boon_card(window, BoonKind.TUITION)
    boxes = {box.accessibleName(): box for box in form.findChildren(QComboBox)}
    boxes["Tuition"].setCurrentText("Battle Tuition")
    boxes["From"].setCurrentText("Life points")
    boon = form.boon()
    assert isinstance(boon, Tuition) and len(boon.purchases) == 6
    form.kind.setCurrentText(BoonKind.ADEPT_SKILL.label)
    adept = form.boon()
    assert adept is not None and adept.kind is BoonKind.ADEPT_SKILL


def test_the_card_previews_once_typing_pauses(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Typing a Gift of Wealth's item replays the timeline once, when the typing
    pauses (it replayed once a key). Spend pressed before the pause (e.g. Enter
    right after typing) previews first, then spends (it was ignored). The preview
    is plain text (names typed aren't markup)."""
    form = boon_card(window, BoonKind.GIFT_OF_WEALTH)
    replays: list[object] = []
    replay = Replayer.replay

    def counted(self: Replayer, character: Character) -> Replay:
        """Replay, counting."""
        replays.append(character)
        return replay(self, character)

    monkeypatch.setattr(Replayer, "replay", counted)
    field = next(f for f in form.findChildren(QLineEdit) if f.isVisibleTo(form))
    for typed in ("4", "42", "42 g", "42 gr", "42 groats"):
        field.setText(typed)

    assert replays == []
    sheet = window.dialog
    assert sheet is not None
    said = next(
        label
        for label in sheet.findChildren(QLabel)
        if label.accessibleName() == "What it would do"
    )
    assert said.textFormat() is Qt.TextFormat.PlainText
    sheet.button("Spend").click()
    assert len(replays) == 2  # the preview, then the timeline with the boon
    assert window.session.character.events[-1] == SpendFavour(
        boon=GiftOfWealth(item="42 groats")
    )


def test_a_blocked_boon_pressed_before_its_preview_isnt_spent(
    window: MainWindow,
) -> None:
    """Equipment for 3 Favour needs Rank 100 (R135): ticked and spent before the
    preview, it isn't spent, and the card stays open saying why (it closed, and what
    was typed was lost)."""
    form = boon_card(window, BoonKind.GIFT_OF_WEALTH)
    field = next(f for f in form.findChildren(QLineEdit) if f.isVisibleTo(form))
    field.setText("a legendary sword")
    equipment = next(
        b for b in form.findChildren(QCheckBox) if b.text().startswith("Requisitioned")
    )
    equipment.setChecked(True)
    favour = next(b for b in form.findChildren(QSpinBox) if b.isVisibleTo(form))
    favour.setValue(3)
    assert window.dialog is not None
    sheet = window.dialog
    sheet.button("Spend").click()
    assert len(window.session.character.events) == 1
    assert window.dialog is sheet and sheet.flashes == 1
    said = next(
        label.text()
        for label in sheet.findChildren(QLabel)
        if label.accessibleName() == "What it would do"
    )
    assert "Can't: Gift of Wealth equipment for 3 Favour needs Rank 100." in said
    assert field.text() == "a legendary sword"


def test_a_closed_card_previews_nothing(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cancelled while a preview waits, the card replays nothing after (the timer
    went on, replaying for a card gone)."""
    form = boon_card(window, BoonKind.GIFT_OF_WEALTH)
    replays: list[object] = []
    replay = Replayer.replay

    def counted(self: Replayer, character: Character) -> Replay:
        """Replay, counting."""
        replays.append(character)
        return replay(self, character)

    monkeypatch.setattr(Replayer, "replay", counted)
    field = next(f for f in form.findChildren(QLineEdit) if f.isVisibleTo(form))
    field.setText("42 groats")
    assert window.dialog is not None
    window.dialog.button("Cancel").click()
    previewed()
    assert replays == []


def test_a_tuition_buys_an_adept_row(window: MainWindow) -> None:
    """R252: a Battle Tuition offers the Weapon Adept row; picked, its card's fields
    say which ability and weapon type, and Spend buys it."""
    form = boon_card(window, BoonKind.TUITION)
    boxes = {box.accessibleName(): box for box in form.findChildren(QComboBox)}
    boxes["Tuition"].setCurrentText("Battle Tuition")
    boxes["From"].setCurrentText("Weapons and Shields")
    boxes["Buys"].setCurrentText("Weapon Adept\u2026")
    boon = form.boon()
    assert isinstance(boon, Tuition)
    bought = boon.purchases[0]
    assert isinstance(bought, SkillPurchase) and bought.skill.startswith("Weapon Adept")
    previewed()
    assert window.dialog is not None
    window.dialog.button("Spend").click()
    assert window.session.character.events[-1] == SpendFavour(boon=boon)


def test_an_adept_not_to_be_had_yet_says_why(window: MainWindow) -> None:
    """A Warrior who knows no spell picking a Magic Adept for Favour: the card says
    why it can't be had (the reason was in the row's hidden price line)."""
    form = boon_card(window, BoonKind.ADEPT_SKILL)
    adept = next(
        b for b in form.findChildren(QComboBox) if b.accessibleName() == "Adept"
    )
    adept.setCurrentText("Magic Adept")
    assert form.boon() is None
    shown = [label.text() for label in form.findChildren(QLabel)]
    assert "needs a spell known first" in shown


def test_a_rows_fields_are_checked_as_the_boon_has_it(window: MainWindow) -> None:
    """An Adept for Favour is checked as granted (no CP); a Tuition's row as bought
    (priced: it was checked as granted too). A Tuition's background skill shows no
    "Free" box (it isn't one of the background's free levels)."""
    form = boon_card(window, BoonKind.ADEPT_SKILL)
    fields = form.findChild(ChoiceForm)
    assert fields is not None and fields.isVisibleTo(form)
    step = fields.step()
    assert step is not None and not step.cost
    form.kind.setCurrentText(BoonKind.TUITION.label)
    boxes = {box.accessibleName(): box for box in form.findChildren(QComboBox)}
    boxes["Tuition"].setCurrentText("Battle Tuition")
    boxes["From"].setCurrentText("Weapons and Shields")
    boxes["Buys"].setCurrentText("Weapon Adept\u2026")
    shown = [f for f in form.findChildren(ChoiceForm) if f.isVisibleTo(form)]
    step = shown[0].step()
    assert step is not None and step.cost
    boxes["Tuition"].setCurrentText("Scouting Tuition")
    boxes["From"].setCurrentText("Knowledge")
    boxes["Buys"].setCurrentText("Background Skills\u2026")
    shown = [f for f in form.findChildren(ChoiceForm) if f.isVisibleTo(form)]
    assert shown[0].free is not None and not shown[0].free.isVisibleTo(form)


def test_a_tuition_or_special_tuition_with_nothing_says_so(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A Tuition with no section to buy from, and a Special Tuition with nothing to
    open, say why rather than leaving an empty list (Spend off)."""

    def nowhere(
        replay: Replay, engine: CostEngine, kind: TuitionKind
    ) -> list[TuitionSection]:
        """No section."""
        return []

    def no_values(state: CharacterState, engine: CostEngine) -> list[ChoiceValue]:
        """No values."""
        return []

    monkeypatch.setattr(boon_form, "tuition_sections", nowhere)
    monkeypatch.setattr(boon_form, "skill_values", no_values)
    monkeypatch.setattr(boon_form, "chain_values", no_values)
    form = boon_card(window, BoonKind.TUITION)
    boxes = {box.accessibleName(): box for box in form.findChildren(QComboBox)}
    boxes["Tuition"].setCurrentText("Scouting Tuition")
    shown = [label.text() for label in form.findChildren(QLabel)]
    assert "The race's skill table has nothing this Tuition can buy." in shown
    form = boon_card(window, BoonKind.SPECIAL_TUITION)
    assert form.boon() is None
    shown = [label.text() for label in form.findChildren(QLabel)]
    assert "There's no skill or chain to open." in shown


def test_notes_show_on_the_tab(replayer: Replayer) -> None:
    """A boon's note and a GM's grant's note (why) show on the tab's lines."""
    medic = HeroAbility(name="Battlefield Medic")
    replay = play(
        replayer,
        WARRIOR_40,
        SpendFavour(boon=ThresholdIncrease(stat=Stat.LIFE), note="After the siege"),
        GainHeroAbility(ability=medic, note="The Baron"),
    )
    shown = favour_view(replay)
    assert [s.note for s in shown.spent] == ["After the siege"]
    assert [h.note for h in shown.heroes] == ["The Baron"]


def test_tuition_offers_wait_until_it_is_picked(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Opening the Spend card works out no Tuition offers (every opening paid for
    them); picking Tuition does, and a section with nothing left says so."""
    asked: list[object] = []
    offers = boon_form.tuition_offers

    def counted(
        replay: Replay, engine: CostEngine, section: TuitionSection
    ) -> list[TuitionOffer]:
        """Tuition offers, counting."""
        asked.append(section)
        return offers(replay, engine, section)

    monkeypatch.setattr(boon_form, "tuition_offers", counted)
    form = boon_card(window, BoonKind.THRESHOLD_INCREASE)
    assert asked == []
    form.kind.setCurrentText(BoonKind.TUITION.label)
    assert len(asked) == 1

    def none_left(
        replay: Replay, engine: CostEngine, section: TuitionSection
    ) -> list[TuitionOffer]:
        """Nothing left to buy."""
        return []

    monkeypatch.setattr(boon_form, "tuition_offers", none_left)
    boxes = {box.accessibleName(): box for box in form.findChildren(QComboBox)}
    boxes["Tuition"].setCurrentText("Scouting Tuition")
    assert form.boon() is None
    shown = [label.text() for label in form.findChildren(QLabel)]
    assert "Nothing left to buy from Knowledge." in shown


def test_a_special_tuition_opens_each_once(window: MainWindow) -> None:
    """A restricted Special Tuition's three openings picked the same open it once
    (it was saved three times over)."""
    form = boon_card(window, BoonKind.SPECIAL_TUITION)
    restricted = next(
        b for b in form.findChildren(QCheckBox) if b.text().startswith("Restricted")
    )
    restricted.setChecked(True)
    boxes = {box.accessibleName(): box for box in form.findChildren(QComboBox)}
    for name in ("Opens 1", "Opens 2", "Opens 3"):
        boxes[name].setCurrentText("Ambidexterity")

    boon = form.boon()
    assert isinstance(boon, SpecialTuition)
    assert boon.opens == [ChoiceValue(skill="Ambidexterity")]


def test_background_apprenticeship_needs_a_skill(
    qapp: object, replayer: Replayer, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no background skill to pick, Background Apprenticeship says so rather
    than spending Favour on a skill with no name."""

    def none(state: CharacterState, engine: CostEngine) -> list[str]:
        """No background skills."""
        return []

    monkeypatch.setattr(boon_form, "background_skills", none)
    replay = play(replayer, WARRIOR_40)
    form = BoonForm(replay, replayer.engine, [])
    form.kind.setCurrentText(BoonKind.BACKGROUND_APPRENTICESHIP.label)
    assert form.boon() is None


def test_an_overspent_balance_reads_as_a_number_over(window: MainWindow) -> None:
    """Three Favour spent of two: "Overspent 1" (it read "Overspent -1")."""
    for _ in range(3):
        window.session.add(SpendFavour(boon=ThresholdIncrease(stat=Stat.LIFE)))

    window.refresh()
    grid = window.favour_page.findChildren(QLabel)
    texts = [label.text() for label in grid if label.parent() is not None]
    at = texts.index("Overspent")
    assert texts[at + 1] == "1"


def test_restoration_needs_an_influence(window: MainWindow) -> None:
    """With no Spiritual Influence held, Restoration of the Spirit says so and
    can't be spent."""
    form = boon_card(window, BoonKind.RESTORATION_OF_THE_SPIRIT)
    assert form.boon() is None
    assert window.dialog is not None
    assert not window.dialog.button("Spend").isEnabled()
    shown = [label.text() for label in form.findChildren(QLabel)]
    assert "No Spiritual Influence to remove." in shown


def test_a_known_hero_ability_says_what_it_does(window: MainWindow) -> None:
    """Picking an example Hero Ability shows its cost and what the example page
    says it does; one named by hand shows nothing."""
    form = boon_card(window, BoonKind.HERO_ABILITY)
    hero = form.findChild(HeroForm)
    assert hero is not None
    hero.name.setCurrentText("Battlefield Medic")
    said = hero.example.text()
    assert said.startswith("Cost: 1 KF\n\nOnce per hour the character can use")
    assert hero.example.isVisibleTo(form)
    hero.name.setCurrentText(OTHER_HERO)
    assert not hero.example.isVisibleTo(form)


def test_a_gm_grants_a_hero_ability_named_by_hand(window: MainWindow) -> None:
    """A Hero Ability not on the list (R130) is named by hand, with what it does;
    the grant is held and can be taken off."""
    named_button(window.favour_page, "Hero Ability from a GM").click()
    sheet = window.dialog
    assert sheet is not None
    name = next(
        b for b in sheet.findChildren(QComboBox) if b.accessibleName() == "Hero Ability"
    )
    name.setCurrentText(OTHER_HERO)
    fields = {f.accessibleName(): f for f in sheet.findChildren(QLineEdit)}
    assert not sheet.button("Add").isEnabled()
    fields["Other Hero Ability"].setText("Oath of the West Gate")
    fields["What it does"].setText("Once a day, Resist Fear")
    fields["Why"].setText("The Baron")
    sheet.button("Add").click()
    grant = GainHeroAbility(
        ability=HeroAbility(
            name="Oath of the West Gate", text="Once a day, Resist Fear"
        ),
        note="The Baron",
    )
    assert window.session.character.events[-1] == grant
    named_button(window.favour_page, "Remove Oath of the West Gate").click()
    assert len(window.session.character.events) == 1


def test_history_shows_a_favour_event_on_its_tab(window: MainWindow) -> None:
    """Show on a Favour event goes to the Kingdom Favour tab."""
    window.session.add(AdjustFavour(amount=1))
    window.refresh()
    window.show_event(1)
    assert window.skill_tabs.tabText(window.skill_tabs.currentIndex()) == (
        "Kingdom Favour"
    )
