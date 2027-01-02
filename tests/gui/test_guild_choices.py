"""Guild choices made after joining, listed under the guild in Basics: on offer
or not yet, the picks made, and choosing, changing and removing them."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QSpinBox

from tests.helpers import ANIMAL_DRUIDS, GLADIATORS, casting, castings, play
from tl_character_creator.character import (
    Created,
    GuildJoining,
    MakeChoice,
    Replay,
    Replayer,
)
from tl_character_creator.engine import CostEngine
from tl_character_creator.engine.context import ChoiceValue
from tl_character_creator.gui.guild_choice_form import GuildChoiceForm
from tl_character_creator.gui.guild_choices import guild_choices, pick_text
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.window import MainWindow


def druid(cp: int, subtype: str = "Animal") -> Created:
    """A Human Priest, a Druid of this subtype from creation, with these CP
    earned."""
    joins = GuildJoining(guild="Druids", subtype=subtype)
    return Created(race="Human", classes=["Priest"], cp=cp, joins=joins)


def test_a_choice_waits_for_its_guild_rank(replayer: Replayer, engine: CostEngine):
    """A Druid's animal is chosen from Guild Rank 10: not on offer at Guild Rank
    2, and why; on offer at 30."""
    early = guild_choices(play(replayer, druid(20)), engine, 0)
    animal = next(c for c in early if c.id == "druid_animal")
    assert (animal.label, animal.offered, animal.why_not) == (
        "Animal",
        False,
        "from Guild Rank 10",
    )
    later = guild_choices(play(replayer, druid(300)), engine, 0)
    assert [c.id for c in later if c.offered] == ["druid_animal", "druid_claws"]


def test_only_the_subtypes_choices_are_listed(replayer: Replayer, engine: CostEngine):
    """An Animal Druid chooses an animal (and whether it has claws), a Seasonal
    Druid a season, a Tree Druid neither (user, 2026-12-29)."""

    def listed(subtype: str) -> list[str]:
        """The choices listed for a Druid of this subtype."""
        replay = play(replayer, druid(300, subtype))
        return [c.id for c in guild_choices(replay, engine, 0)]

    assert listed("Animal") == ["druid_animal", "druid_claws"]
    assert listed("Seasonal") == ["druid_season"]
    assert listed("Tree") == []


def test_a_class_sections_choices_are_listed(replayer: Replayer, engine: CostEngine):
    """An Amazon's class section stands in for a guild: its choices are listed,
    the one made on joining too (there's no guild card for it), before and after a
    pick (none were, so the Fabled Enemy and its picks couldn't be made)."""
    amazon = Created(race="Amazon", classes=["Outrider"], cp=200)
    choices = guild_choices(play(replayer, amazon), engine, 0)
    assert [(c.id, c.offered) for c in choices] == [
        ("amazon_fabled_enemy", True),
        ("amazon_fabled_immunity", True),
        ("amazon_fabled_ability", True),
    ]
    undead = MakeChoice(choice="amazon_fabled_enemy", option="Undead")
    picked = guild_choices(play(replayer, amazon, undead), engine, 0)
    assert [pick.text for pick in picked[0].picks] == ["Undead"]


def test_a_class_section_has_no_guild_rank_to_set(qapp: object, replayer: Replayer):
    """After a class section's pick (which makes it the membership), Guild Rank
    stays off: there's no joining to move CP across."""
    session = Session.new(replayer, "Ama", "Amazon", ["Outrider"])
    session.add(MakeChoice(choice="amazon_fabled_enemy", option="Undead"))
    window = MainWindow(session)
    assert not window.basics.guild_rank_edit.isEnabled()


def test_another_subtypes_choice_is_refused(replayer: Replayer, engine: CostEngine):
    """A Tree Druid's pick of an animal is blocked, and not recorded."""
    replay = play(
        replayer, druid(300, "Tree"), MakeChoice(choice="druid_animal", option="Bear")
    )
    messages = [f.message for f in replay.results[-1].findings]
    assert "choice 'druid_animal' is for Animal Druids only" in messages
    assert replay.state.guild is not None
    assert "druid_animal" not in replay.state.guild.choices


def test_picks_are_listed_with_their_events(replayer: Replayer, engine: CostEngine):
    """The animal chosen is the choice's pick, with the event that made it; a
    character in no guild has no choices."""
    replay = play(
        replayer, druid(300), MakeChoice(choice="druid_animal", option="Bear")
    )
    animal = next(c for c in guild_choices(replay, engine, 0) if c.id == "druid_animal")
    assert [(p.text, p.index) for p in animal.picks] == [("Bear", 1)]
    assert not animal.repeated
    alone = play(replayer, Created(race="Human", classes=["Priest"]))
    assert guild_choices(alone, engine, 0) == []


def test_a_pick_names_its_value():
    """A pick's text has its option and value (a chain with its list)."""
    chain = MakeChoice(
        choice="towers_specialised_chain",
        value=ChoiceValue(casting_list="Fire", chain="Fire Dart"),
    )
    assert pick_text(chain) == "Fire Dart (Fire)"
    vow = MakeChoice(
        choice="paladin_weapon_vow", option="Own vow", value=ChoiceValue(text="Mercy")
    )
    assert pick_text(vow) == "Own vow: Mercy"


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on an Animal Druid at Guild Rank 30."""
    session = Session.new(replayer, "Rowan", "Human", ["Priest"])
    session.set_cp_earned(300)
    session.join_guild(ANIMAL_DRUIDS, from_creation=True)
    return MainWindow(session)


def click(window: MainWindow, name: str) -> None:
    """Click a Basics button by its accessible name."""
    buttons = window.basics.findChildren(QPushButton)
    next(b for b in buttons if b.accessibleName() == name).click()


def choose(window: MainWindow, option: str) -> None:
    """Pick an option on the open card, and choose it."""
    assert window.dialog is not None
    form = window.dialog.findChild(GuildChoiceForm)
    assert form is not None and form.option is not None
    form.option.setCurrentText(option)
    window.dialog.button("Choose").click()


def test_a_choice_is_made_changed_and_removed(window: MainWindow):
    """Choose... adds the pick at the end; Change... puts a new pick in its place
    (the same event); Remove takes it off the timeline."""
    click(window, "Choose Animal")
    choose(window, "Bear")
    events = window.session.character.events
    index = len(events) - 1
    assert events[index] == MakeChoice(choice="druid_animal", option="Bear")
    click(window, "Change Animal")
    choose(window, "Snake")
    events = window.session.character.events
    assert len(events) == index + 1
    assert events[index] == MakeChoice(choice="druid_animal", option="Snake")
    click(window, "Remove Animal: Snake")
    assert len(window.session.character.events) == index


def test_a_chain_choice_offers_the_chains_known(qapp: object, replayer: Replayer):
    """The Towers' specialised chain names a chain the Mage knows."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    session.set_cp_earned(300)
    session.join_guild(GuildJoining(guild="Towers"), from_creation=True)
    session.add(casting("Fire", "Fire Dart 2"))
    window = MainWindow(session)
    click(window, "Choose Specialised chain")
    assert window.dialog is not None
    form = window.dialog.findChild(GuildChoiceForm)
    assert form is not None and form.values is not None
    assert form.values.itemText(0) == "Fire Dart (Fire)"
    window.dialog.button("Choose").click()
    last = window.session.character.events[-1]
    assert last == MakeChoice(
        choice="towers_specialised_chain",
        value=ChoiceValue(casting_list="Fire", chain="Fire Dart"),
    )


def test_replace_keeps_the_events_place(replayer: Replayer):
    """Replacing an event puts the new one where it was; the creation can't be
    replaced."""
    session = Session.new(replayer, "Rowan", "Human", ["Priest"])
    session.add(MakeChoice(choice="a", option="x"), MakeChoice(choice="b", option="y"))
    session.replace(1, MakeChoice(choice="a", option="z"))
    events = session.character.events
    assert events[1] == MakeChoice(choice="a", option="z")
    assert events[2] == MakeChoice(choice="b", option="y")
    with pytest.raises(ValueError, match="creation"):
        session.replace(0, MakeChoice(choice="a"))


@pytest.fixture
def paladin(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a Paladin at Guild Rank 30."""
    session = Session.new(replayer, "Hal", "Human", ["Warrior"])
    session.set_cp_earned(300)
    session.join_guild(GuildJoining(guild="Paladins"), from_creation=True)
    return MainWindow(session)


def test_choose_waits_for_a_complete_pick(paladin: MainWindow):
    """A vow's text must be typed: Choose is off until it is (it closed the card
    and chose nothing)."""
    click(paladin, "Choose Protection vow")
    sheet = paladin.dialog
    assert sheet is not None
    form = sheet.findChild(GuildChoiceForm)
    assert form is not None and form.text is not None
    assert not sheet.button("Choose").isEnabled()
    form.text.setText("Mercy")
    assert sheet.button("Choose").isEnabled()


def test_a_picks_text_is_shown_as_typed(paladin: MainWindow):
    """Text typed for a pick is shown as it is, not read as markup ("<Bear>" was
    dropped as a tag)."""
    vow = MakeChoice(
        choice="paladin_protection_vow",
        option="Own vow",
        value=ChoiceValue(text="<Bear> spirit"),
    )
    paladin.session.add(vow)
    paladin.refresh()
    labels = [
        label
        for label in paladin.basics.findChildren(QLabel)
        if label.text() == "Own vow: <Bear> spirit"
    ]
    assert labels
    assert labels[0].textFormat() is Qt.TextFormat.PlainText


POWER_ARMOUR = "gladiator_daily_power_armour"


def daily(level: int) -> MakeChoice:
    """A Daily Power Armour set to `level`."""
    return MakeChoice(choice=POWER_ARMOUR, value=ChoiceValue(level=level))


def test_too_much_daily_power_armour_is_a_warning(replayer: Replayer):
    """A Gladiator at Guild Rank 30 has 10 Gladiator Points; with no Willpower,
    Toughness or Dexterity each point of Daily Power Armour costs 4 (517): 2 costs
    8, fine; 3 costs 12, a warning (user, 2026-12-29)."""
    gladiator = Created(race="Human", classes=["Warrior"], cp=300, joins=GLADIATORS)
    fine = play(replayer, gladiator, daily(2))
    assert fine.results[-1].findings == []
    over = play(replayer, gladiator, daily(3))
    assert [(f.check, f.message) for f in over.results[-1].findings] == [
        ("gladiator_points", "Daily Power Armour 3 costs 12 Gladiator Points (has 10)")
    ]


@pytest.fixture
def gladiator(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a Gladiator at Guild Rank 30."""
    session = Session.new(replayer, "Max", "Human", ["Warrior"])
    session.set_cp_earned(300)
    session.join_guild(GLADIATORS, from_creation=True)
    return MainWindow(session)


def power_armour_box(window: MainWindow) -> QSpinBox:
    """Basics' Daily Power Armour number."""
    boxes = window.basics.findChildren(QSpinBox)
    return next(b for b in boxes if b.accessibleName() == "Daily power armour")


def settings(window: MainWindow) -> list[int | None]:
    """The Daily Power Armour settings on the timeline, oldest first."""
    return [
        e.value.level if e.value else None
        for e in window.session.character.events
        if isinstance(e, MakeChoice) and e.choice == POWER_ARMOUR
    ]


def test_daily_power_armour_is_a_number_to_set(gladiator: MainWindow):
    """Daily Power Armour is a number with its cost beside it; setting it again
    replaces the old setting (one on the timeline, at its end), Undo puts the old
    one back, and 0 means none."""
    assert power_armour_box(gladiator).value() == 0
    power_armour_box(gladiator).setValue(2)
    assert settings(gladiator) == [2]
    labels = [label.text() for label in gladiator.basics.findChildren(QLabel)]
    assert "costs 8 of 10 Gladiator Points" in labels
    power_armour_box(gladiator).setValue(3)
    assert settings(gladiator) == [3]
    last = gladiator.session.character.events[-1]
    assert isinstance(last, MakeChoice) and last.choice == POWER_ARMOUR
    gladiator.session.undo()
    gladiator.refresh()
    assert settings(gladiator) == [2]
    power_armour_box(gladiator).setValue(0)
    assert settings(gladiator) == []


def test_numbers_typed_are_taken_in_before_saving(gladiator: MainWindow):
    """Daily Power Armour and CP earned typed without Enter are both taken in (as
    before saving or closing): the Daily Power Armour was left out, and sending one
    number shows the others afresh, so each typed is noted first."""
    power = power_armour_box(gladiator)
    power.selectAll()
    QTest.keyClicks(power.lineEdit(), "2")
    earned = gladiator.basics.cp_earned_edit
    earned.selectAll()
    QTest.keyClicks(earned.lineEdit(), "310")
    assert settings(gladiator) == []
    gladiator.basics.commit()
    assert settings(gladiator) == [2]
    assert gladiator.session.character.created.cp == 310


def test_the_number_keeps_the_focus(gladiator: MainWindow):
    """Basics is rebuilt after each setting; the number being set keeps the focus,
    so its arrows can be clicked again and again."""
    gladiator.show()
    assert QTest.qWaitForWindowActive(gladiator)
    power_armour_box(gladiator).setFocus()
    power_armour_box(gladiator).setValue(1)
    QApplication.processEvents()
    focused = QApplication.focusWidget()
    assert focused is power_armour_box(gladiator)


def test_a_levelled_choice_asks_for_its_level(qapp: object, replayer: Replayer):
    """An Amazon's Fabled ability names a level as well as the ability, at most
    the Rank allows (Rank 40: 4): the card asks for it, so the pick isn't blocked
    for want of one (it only took text, and every pick was "say the level")."""
    session = Session.new(replayer, "Smyrna", "Amazon", ["Battlestrider"])
    session.set_cp_earned(400)
    window = MainWindow(session)
    click(window, "Choose Fabled ability")
    sheet = window.dialog
    assert sheet is not None
    form = sheet.findChild(GuildChoiceForm)
    assert form is not None and form.text is not None and form.level is not None
    assert (form.level.minimum(), form.level.maximum()) == (0, 4)
    form.text.setText("Camouflage")
    form.level.setValue(2)
    sheet.button("Choose").click()
    events = window.session.character.events
    assert events[-1] == MakeChoice(
        choice="amazon_fabled_ability", value=ChoiceValue(text="Camouflage", level=2)
    )
    assert window.session.replay.results[-1].findings == []


def test_the_mastered_chain_is_only_the_specialised_one(
    qapp: object, replayer: Replayer, engine: CostEngine
):
    """The Towers' mastered chain offers only the specialised chain (Flame Blade),
    not another chain known (Fire Dart), so a wrong pick can't be made; before
    specialising it offers none, and says why."""
    mage = Created(
        race="Human", classes=["Mage"], cp=2000, joins=GuildJoining(guild="Towers")
    )
    known = [
        *castings("Fire", *(f"Flame Blade {n}" for n in range(9))),
        casting("Fire", "Fire Dart 0"),
    ]
    specialise = MakeChoice(
        choice="towers_specialised_chain",
        value=ChoiceValue(casting_list="Fire", chain="Flame Blade"),
    )

    def mastery_offers(replay: Replay) -> GuildChoiceForm:
        """The form for the mastered chain, on this replay's character."""
        found = guild_choices(replay, engine, 0)
        mastered = next(c for c in found if c.id == "towers_mastered_chain")
        return GuildChoiceForm(mastered, replay.state, engine)

    form = mastery_offers(play(replayer, mage, *known, specialise))
    assert form.values is not None
    assert [form.values.itemText(i) for i in range(form.values.count())] == [
        "Flame Blade (Fire)"
    ]
    made = form.event_made()
    assert made is not None and made.value == specialise.value
    form = mastery_offers(play(replayer, mage, *known))
    assert form.values is not None and form.values.count() == 0
    assert form.values.placeholderText() == "Choose the Specialised chain first"
    assert form.event_made() is None
