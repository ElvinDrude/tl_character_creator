"""The Basics tab (background, Path, guild, Guild Rank) and the History tab."""

from pathlib import Path

import pytest
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QWidget,
)

from tests.helpers import PATHFINDERS, WARDENS, play, ritual, skill
from tl_character_creator.character import (
    Adjustment,
    Buy,
    ChangeReason,
    ChangeStat,
    Character,
    Created,
    EarnCP,
    FreeSource,
    GrantFree,
    GuildJoining,
    ImproveCompanion,
    JoinGuild,
    Promoted,
    Replayer,
    SpendCP,
)
from tl_character_creator.engine import CastingPurchase, StatPurchase
from tl_character_creator.gui.basics import NO_BACKGROUND, GuildForm
from tl_character_creator.gui.history_page import HistoryPage
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.view import adjustment_lines, change_lines, event_title
from tl_character_creator.gui.window import MainWindow
from tl_character_creator.rules import CompanionAbility
from tl_character_creator.rules.stats import Stat

from .widgets import named_button, named_labels, step_button


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a Human Warrior with 100 CP."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(100)
    return MainWindow(session)


def combo(window: MainWindow, name: str) -> QComboBox:
    """A combo box by its accessible name."""
    found = [c for c in window.findChildren(QComboBox) if c.accessibleName() == name]
    assert found, f"no {name!r}"
    return found[0]


def pick(box: QComboBox, text: str) -> None:
    """Pick an entry as the user would (sending `activated`)."""
    box.setCurrentText(text)
    box.activated.emit(box.currentIndex())


def guild_card(window: MainWindow) -> GuildForm:
    """Open the guild card, and return its form."""
    window.basics.change_guild.emit()
    assert window.dialog is not None
    form = window.dialog.findChild(GuildForm)
    assert form is not None
    return form


def join(window: MainWindow) -> None:
    """Choose Join on the open card."""
    assert window.dialog is not None
    window.dialog.button("Join").click()


def test_background_and_path_are_picked(window: MainWindow):
    """Picking a background and a Path sets them on the creation."""
    pick(combo(window, "Background"), "Nomad")
    pick(combo(window, "Path"), "Life")
    created = window.session.character.created
    assert (created.background, created.path) == ("Nomad", "Life")


def test_a_background_or_path_the_rules_lack_is_shown_as_saved(window: MainWindow):
    """A creation's background or Path the rules data doesn't have (e.g. in a file
    opened) is shown as it's saved: the lists kept showing the one before (here
    Nomad, Life). Once it's gone, so is its entry."""
    pick(combo(window, "Background"), "Nomad")
    pick(combo(window, "Path"), "Life")
    window.session.set_background("Hermit")
    window.session.set_path("Mercy")
    window.refresh()
    assert combo(window, "Background").currentText() == "Hermit"
    assert combo(window, "Path").currentText() == "Mercy"
    window.session.set_background(None)
    window.refresh()
    background = combo(window, "Background")
    assert background.currentText() == NO_BACKGROUND
    assert background.findText("Hermit") < 0


def test_the_guild_card_asks_for_the_joining_choices(window: MainWindow):
    """The Pathfinders card asks for their weapon chain; joining from creation makes
    it the creation's guild, with the choice."""
    form = guild_card(window)
    form.select("Pathfinders")
    assert list(form.choices) == ["pathfinder_weapon_chain"]
    form.choices["pathfinder_weapon_chain"].setCurrentText("Throwing")
    join(window)
    joins = window.session.character.created.joins
    assert joins is not None
    assert joins.guild == "Pathfinders"
    assert joins.choices == {"pathfinder_weapon_chain": ["Throwing"]}
    shown = [label.text() for label in window.basics.findChildren(QLabel)]
    assert "Defender - Pathfinders" in shown


def test_the_wardens_options_follow_the_class(qapp: object, replayer: Replayer):
    """A Priest is offered only the Wardens' Priest casting bonuses (a Warrior may
    take any of the four)."""
    window = MainWindow(Session.new(replayer, "Wren", "Human", ["Priest"]))
    form = guild_card(window)
    form.select("Wardens")
    box = form.choices["warden_casting_bonus"]
    options = [box.itemText(i) for i in range(box.count())]
    assert options == ["Priest healing", "Priest defensive"]


def test_a_guild_can_be_joined_from_now_on(window: MainWindow):
    """From now on, the guild is joined at the end of the timeline."""
    step_button(window, "Ambidexterity").click()
    form = guild_card(window)
    form.select("Guards")
    form.from_now.setChecked(True)
    join(window)
    assert isinstance(window.session.character.events[-1], JoinGuild)
    assert window.session.character.created.joins is None


def test_the_current_guild_is_changed_where_it_was_joined(window: MainWindow):
    """Picking the current guild again (e.g. for another joining choice) offers,
    and picks, changing it where it was joined: the choice changes, Guild Rank
    stays (it went back to Rank, the guild joined from creation again). Another
    guild doesn't offer it."""
    form = guild_card(window)
    form.select("Wardens")
    form.choices["warden_weapon_chain"].setCurrentText("Dagger")
    join(window)
    window.basics.guild_rank_edit.setValue(3)
    form = guild_card(window)
    assert not form.in_place.isHidden() and form.in_place.isChecked()
    form.choices["warden_weapon_chain"].setCurrentText("2H Weapon")
    join(window)
    state = window.session.replay.state
    assert state.guild is not None
    assert state.guild.choices["warden_weapon_chain"] == ["2H Weapon"]
    assert state.guild_rank == 3
    form = guild_card(window)
    form.select("Guards")
    assert form.in_place.isHidden() and form.from_creation.isChecked()


def test_guild_rank_is_set_in_basics(window: MainWindow):
    """Once in a guild, the Guild Rank field sets it (it's off without a guild)."""
    rank = window.basics.guild_rank_edit
    assert not rank.isEnabled()
    form = guild_card(window)
    form.select("Guards")
    join(window)
    assert rank.isEnabled()
    assert rank.value() == 10
    rank.setValue(3)
    assert window.session.replay.state.guild_rank == 3


def test_an_outkingdom_character_cant_change_guild(qapp: object, replayer: Replayer):
    """An Amazon's class section stands in for a guild: no guild card."""
    window = MainWindow(Session.new(replayer, "Hild", "Amazon", ["Battlestrider"]))
    change = next(
        b
        for b in window.basics.findChildren(QPushButton)
        if b.accessibleName() == "Change guild"
    )
    assert not change.isEnabled()


def test_the_history_moves_and_removes_events(window: MainWindow):
    """The History tab lists every event; Move up and Remove act on the one
    selected."""
    window.session.add(EarnCP(cp=5))
    step_button(window, "Ambidexterity").click()
    history = window.findChild(HistoryPage)
    assert history is not None
    history.select(2)  # Ambidexterity
    buttons = {b.text(): b for b in history.findChildren(QPushButton)}
    buttons["Move up"].click()
    names = [type(e).__name__ for e in window.session.character.events]
    assert names == ["Created", "Buy", "EarnCP"]
    assert history.selected() == 1
    buttons["Remove"].click()
    assert [type(e).__name__ for e in window.session.character.events] == [
        "Created",
        "EarnCP",
    ]


def test_a_wardens_armour_proficiency_is_taken_free(window: MainWindow):
    """A Warden's first Armour Proficiency step says it's free, and a click takes
    it as the guild's free skill: no CP (testing: it was always bought)."""
    window.session.join_guild(WARDENS, from_creation=True)
    window.refresh()
    button = step_button(window, "Chain Proficiency")
    assert "free from the Wardens" in button.toolTip()
    button.click()
    last = window.session.character.events[-1]
    assert isinstance(last, GrantFree) and last.source is FreeSource.GUILD
    assert window.session.replay.results[-1].cost == 0
    assert (
        "free from the Wardens"
        not in step_button(window, "Plate Proficiency").toolTip()
    )


def test_history_takes_a_bought_skill_free(window: MainWindow):
    """History's Take free makes a Warden's Armour Proficiency bought with CP the
    Wardens' free skill; on a skill they don't give free, it says why in the status
    bar and changes nothing."""
    window.session.join_guild(WARDENS, from_creation=True)
    window.session.add(skill("Chain Proficiency"), skill("Ambidexterity"))
    window.refresh()
    history = window.findChild(HistoryPage)
    assert history is not None
    buttons = {b.text(): b for b in history.findChildren(QPushButton)}
    history.select(2)  # Ambidexterity
    buttons["Take free"].click()
    assert "Wardens gives no (more) free" in window.statusBar().currentMessage()
    assert isinstance(window.session.character.events[2], Buy)
    history.select(1)  # Chain Proficiency
    buttons["Take free"].click()
    assert isinstance(window.session.character.events[1], GrantFree)
    assert history.column("CP")[1] == ""
    assert not buttons["Take free"].isEnabled()  # it's free now


def test_the_creation_cant_be_moved_or_removed(window: MainWindow):
    """With the creation selected, only Show is offered."""
    history = window.findChild(HistoryPage)
    assert history is not None
    history.select(0)
    buttons = {b.text(): b.isEnabled() for b in history.findChildren(QPushButton)}
    assert buttons == {
        "Show": True,
        "Move up": False,
        "Move down": False,
        "Remove": False,
        "Take free": False,
        "Agreed cost\u2026": False,
        "Pay in Death Threshold": False,
        "Note\u2026": True,
    }


def test_the_history_sets_a_rows_note(window: MainWindow):
    """Note... asks for the selected row's note, showing the one it has; Save puts
    the text written on the row's events, and the Note column shows it."""
    window.session.add(EarnCP(cp=5, note="Won at cards"))
    window.refresh()
    history = window.findChild(HistoryPage)
    assert history is not None
    history.select(1)
    buttons = {b.text(): b for b in history.findChildren(QPushButton)}
    buttons["Note\u2026"].click()
    sheet = window.dialog
    assert sheet is not None
    field = sheet.findChild(QLineEdit)
    assert field is not None and field.text() == "Won at cards"
    field.setText("Won at cards, agreed by the Ref")
    sheet.button("Save").click()
    assert window.session.character.events[1].note == "Won at cards, agreed by the Ref"
    assert history.column("Note") == ["", "Won at cards, agreed by the Ref"]


def test_a_note_keeps_its_event_selected_as_a_run_joins(window: MainWindow):
    """A Mana point given the note of the run above it joins that run: the row
    holding it stays selected, not the event now on its row number (a Remove
    there would take the wrong one)."""
    mana = Buy(purchase=StatPurchase(stat=Stat.MANA))
    noted = mana.model_copy(update={"note": "Sacrificed"})
    window.session.add(noted, mana, skill("Ambidexterity"))
    window.refresh()
    history = window.findChild(HistoryPage)
    assert history is not None
    history.select(2)  # the Mana point with no note
    buttons = {b.text(): b for b in history.findChildren(QPushButton)}
    buttons["Note\u2026"].click()
    sheet = window.dialog
    assert sheet is not None
    field = sheet.findChild(QLineEdit)
    assert field is not None
    field.setText("Sacrificed")
    sheet.button("Save").click()
    assert history.column("Event")[1:] == [
        "Bought 2 mana points",
        "Bought Ambidexterity",
    ]
    assert history.selected() == 1


def test_the_cp_earned_since_joining_offer_no_note(window: MainWindow):
    """The Guild Rank's CP earned since joining keep their note (it tells them
    apart), so Note... is off on their row."""
    window.session.join_guild(GuildJoining(guild="Guards"), from_creation=True)
    window.session.set_guild_rank(5)
    window.refresh()
    history = window.findChild(HistoryPage)
    assert history is not None
    buttons = {b.text(): b for b in history.findChildren(QPushButton)}
    history.select(2)
    assert history.column("Event")[2].startswith("Earned")
    assert not buttons["Note\u2026"].isEnabled()
    history.select(1)
    assert buttons["Note\u2026"].isEnabled()


def test_basics_shows_the_title_and_names_a_druids(window: MainWindow):
    """The Title row shows the guild title held; a Druid's takes a name, so Name...
    asks for it and the title shows it, after which the button corrects it
    (Change...). The Towers' title takes none: no button."""
    window.session.set_path("Nature")
    window.session.set_cp_earned(110)
    window.session.join_guild(GuildJoining(guild="Druids"), from_creation=True)
    window.refresh()
    labels = named_labels(window.basics)
    assert labels["Title"].text() == "Druid"  # from Guild Rank 11
    button = named_button(window.basics, "Name in title")
    assert not button.isHidden() and button.text() == "Name\u2026"
    button.click()
    sheet = window.dialog
    assert sheet is not None
    field = sheet.findChild(QLineEdit)
    assert field is not None
    field.setText("Oak")
    sheet.button("Save").click()
    assert named_labels(window.basics)["Title"].text() == "Oak Druid"
    assert named_button(window.basics, "Name in title").text() == "Change\u2026"
    window.session.join_guild(GuildJoining(guild="Towers"), from_creation=True)
    window.refresh()
    assert named_button(window.basics, "Name in title").isHidden()


def test_cp_adjustments_are_added_listed_and_removed(window: MainWindow):
    """Adjust CP... adds CP agreed with the Character Ref (R1): bonus CP to spend by
    default, or towards Rank when ticked (R214), each listed with why. The card
    starts at 0, with Add off (Enter added a +1 nobody chose); Remove takes one
    off."""
    named_button(window.basics, "Adjust CP").click()
    sheet = window.dialog
    assert sheet is not None
    cp = sheet.findChild(QSpinBox)
    why = sheet.findChild(QLineEdit)
    towards = sheet.findChild(QCheckBox)
    assert cp is not None and why is not None and towards is not None
    assert cp.value() == 0 and not sheet.button("Add").isEnabled()
    cp.setValue(7)
    why.setText("+7 Destiny, Midsummer")
    sheet.button("Add").click()
    assert window.session.character.events[-1] == Adjustment(
        cp=7, note="+7 Destiny, Midsummer"
    )
    state = window.session.replay.state
    assert (state.cp_bonus, state.cp_total) == (7, 100)
    named_button(window.basics, "Adjust CP").click()
    sheet = window.dialog
    assert sheet is not None
    towards = sheet.findChild(QCheckBox)
    cp = sheet.findChild(QSpinBox)
    assert towards is not None and cp is not None
    towards.setChecked(True)
    cp.setValue(1)
    sheet.button("Add").click()  # +1, towards Rank
    assert window.session.replay.state.cp_total == 101
    shown = [x.text() for x in window.basics.findChildren(QLabel) if x.parent()]
    assert "+7 CP, bonus (not towards Rank)" in shown
    named_button(
        window.basics,
        "Remove adjustment 1, +7 CP, bonus (not towards Rank): +7 Destiny, Midsummer",
    ).click()
    assert window.session.replay.state.cp_bonus == 0


def test_a_negative_adjustment_keeps_cp_earned_and_rank_at_0_or_more(
    window: MainWindow,
):
    """A negative adjustment towards Rank can't take CP earned below 0 (Rank went
    negative), nor can the CP earned box; a negative bonus reads "- 2 bonus" on
    the sheet (it read "+ -2 bonus")."""
    named_button(window.basics, "Adjust CP").click()
    sheet = window.dialog
    assert sheet is not None
    cp = sheet.findChild(QSpinBox)
    towards = sheet.findChild(QCheckBox)
    assert cp is not None and towards is not None
    towards.setChecked(True)
    cp.setValue(-101)
    assert not sheet.button("Add").isEnabled()
    cp.setValue(-100)
    assert sheet.button("Add").isEnabled()
    towards.setChecked(False)
    cp.setValue(-2)
    sheet.button("Add").click()
    totals = next(x for x in window.findChildren(QLabel) if x.objectName() == "totals")
    assert "- 2 bonus" in totals.text() and "+ -2" not in totals.text()
    window.session.add(Adjustment(cp=-150, counts_for_rank=True))
    window.refresh()
    assert window.basics.cp_earned_edit.minimum() == 0


def test_adjustment_lines_say_what_each_gives(replayer: Replayer):
    """Each adjustment's line: its CP, towards Rank or bonus, its note and event."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(
        Adjustment(cp=7, note="Destiny"), Adjustment(cp=-2, counts_for_rank=True)
    )
    lines = adjustment_lines(session.replay)
    assert [(line.text, line.note, line.index) for line in lines] == [
        ("+7 CP, bonus (not towards Rank)", "Destiny", 1),
        ("-2 CP, towards Rank", None, 2),
    ]


def test_lasting_changes_list_those_recorded_and_a_purchases(replayer: Replayer):
    """Basics lists each lasting change: one recorded can be taken off (its event),
    an Undead Servant's Life goes with its purchase (no event of its own). History
    names a recorded one."""
    priest = Created(race="Human", classes=["Priest"], cp=300, path="Death")
    servant = CastingPurchase(casting_list="Death", entry="Summon Undead Servant 1")
    raised = ChangeStat(
        stat=Stat.DEATH_THRESHOLD,
        amount=-1,
        reason=ChangeReason.RESURRECTION,
        note="Raised at the spring game",
    )
    replay = play(replayer, priest, Buy(purchase=servant), raised)
    lines = change_lines(replay)
    assert [(line.text, line.note, line.index) for line in lines] == [
        ("Maximum Life -1 (Summon Undead Servant)", None, None),
        ("Death Threshold -1 (resurrection)", "Raised at the spring game", 2),
    ]
    assert event_title(raised) == "Death Threshold -1 (resurrection)"


def test_the_card_fills_in_minus_one_only_where_the_pages_say(window: MainWindow):
    """Resurrection and Talisman are -1 Death Threshold (filled in); Soul Steal
    varies (it may gain), so nothing is filled in; an amount already entered stays
    (it was reset to -1)."""
    named_button(window.basics, "Record a lasting change").click()
    sheet = window.dialog
    assert sheet is not None
    boxes = {b.accessibleName(): b for b in sheet.findChildren(QComboBox)}
    amount = sheet.findChild(QSpinBox)
    assert amount is not None
    boxes["Reason"].setCurrentText("Soul Steal")
    assert amount.value() == 0 and not sheet.button("Add").isEnabled()
    amount.setValue(1)
    boxes["Reason"].setCurrentText("Talisman / Holy Symbol")
    assert amount.value() == 1


def test_cp_earned_that_would_block_an_adjustment_is_refused(
    window: MainWindow, replayer: Replayer
):
    """R253: created with 100 CP, -80 towards Rank, then 50 earned (70 in all).
    Setting CP earned to 10 would create the character with 40, so the -80 would
    take it below 0 where it stands: refused (it was silently blocked, and CP
    earned read 90). 80 is fine (created with 110). Basics marks a blocked
    adjustment "not applied"."""
    session = window.session
    session.add(Adjustment(cp=-80, counts_for_rank=True), EarnCP(cp=50))
    with pytest.raises(ValueError, match="not be applied"):
        session.set_cp_earned(10)

    assert session.replay.state.cp_total == 70
    session.set_cp_earned(80)
    assert session.replay.state.cp_total == 80
    warrior = Created(race="Human", classes=["Warrior"])  # 20 CP
    blocked = play(replayer, warrior, Adjustment(cp=-21, counts_for_rank=True))
    line = adjustment_lines(blocked)[0]
    assert not line.applied
    assert line.text == "-21 CP, towards Rank, not applied"


def test_a_lasting_change_is_recorded_and_removed(window: MainWindow):
    """Record a change... starts with no reason (Add off: Enter records nothing
    unchosen); Resurrection fills in Death Threshold -1; Add records it, listed with
    its note, and Remove takes it off."""
    named_button(window.basics, "Record a lasting change").click()
    sheet = window.dialog
    assert sheet is not None
    boxes = {b.accessibleName(): b for b in sheet.findChildren(QComboBox)}
    amount = sheet.findChild(QSpinBox)
    why = sheet.findChild(QLineEdit)
    assert amount is not None and why is not None
    assert boxes["Reason"].currentIndex() == -1
    assert not sheet.button("Add").isEnabled()
    boxes["Reason"].setCurrentText("Resurrection")
    assert boxes["Stat"].currentText() == "Death Threshold"
    assert amount.value() == -1 and sheet.button("Add").isEnabled()
    why.setText("Raised at the spring game")
    sheet.button("Add").click()
    assert window.session.character.events[-1] == ChangeStat(
        stat=Stat.DEATH_THRESHOLD,
        amount=-1,
        reason=ChangeReason.RESURRECTION,
        note="Raised at the spring game",
    )
    named_button(
        window.basics,
        "Remove change 1, Death Threshold -1 (resurrection): Raised at the spring game",
    ).click()
    assert window.session.replay.state.stat_changes == []


def test_history_sets_and_clears_an_agreed_cost(window: MainWindow):
    """Agreed cost... on a purchase shows the rules' price, sets the agreed one and
    why (R1), and Use the rules' price takes it off; the CP column and the title
    follow."""
    step_button(window, "Ambidexterity").click()
    history = window.findChild(HistoryPage)
    assert history is not None
    history.select(1)
    buttons = {b.text(): b for b in history.findChildren(QPushButton)}
    assert buttons["Agreed cost\u2026"].isEnabled()
    buttons["Agreed cost\u2026"].click()
    sheet = window.dialog
    assert sheet is not None
    said = [x.text() for x in sheet.findChildren(QLabel)]
    assert any(t.startswith("By the rules, it costs 10 CP here.") for t in said)
    assert not sheet.button("Use the rules' price").isEnabled()
    cost = sheet.findChild(QSpinBox)
    why = sheet.findChild(QLineEdit)
    assert cost is not None and why is not None and cost.value() == 10
    sheet.button("Save").click()  # the rules' price: no agreed cost
    assert history.column("Event")[1] == "Bought Ambidexterity"
    buttons["Agreed cost\u2026"].click()
    sheet = window.dialog
    assert sheet is not None
    cost = sheet.findChild(QSpinBox)
    why = sheet.findChild(QLineEdit)
    assert cost is not None and why is not None
    cost.setValue(5)
    why.setText("Half cost, from the Baron")
    sheet.button("Save").click()
    assert history.column("CP")[1] == "5"
    assert history.column("Event")[1] == "Bought Ambidexterity (agreed cost)"
    buttons["Agreed cost\u2026"].click()
    sheet = window.dialog
    assert sheet is not None
    sheet.button("Use the rules' price").click()
    assert history.column("CP")[1] == "10"
    assert window.session.character.events[1].note == "Half cost, from the Baron"


def test_an_agreed_cost_keeps_its_event_selected(window: MainWindow):
    """Use the rules' price on a Mana point at an agreed cost joins it to the run
    before it: that run stays selected, not the event now on its row number (a
    Remove there took the wrong one). A run of points offers its last point."""
    mana = Buy(purchase=StatPurchase(stat=Stat.MANA))
    agreed = mana.model_copy(update={"cost_override": 0})
    window.session.add(mana, mana, agreed, skill("Ambidexterity"))
    window.refresh()
    history = window.findChild(HistoryPage)
    assert history is not None
    buttons = {b.text(): b for b in history.findChildren(QPushButton)}
    history.select(2)  # the agreed point
    buttons["Agreed cost\u2026"].click()
    sheet = window.dialog
    assert sheet is not None
    sheet.button("Use the rules' price").click()
    assert history.column("Event")[1] == "Bought 3 mana points"
    assert history.selected() == 1
    buttons["Agreed cost\u2026"].click()  # the run: its last point
    sheet = window.dialog
    assert sheet is not None
    assert sheet.title == "Agreed cost: mana point"
    cost = sheet.findChild(QSpinBox)
    assert cost is not None
    cost.setValue(1)
    sheet.button("Save").click()
    events = window.session.character.events
    assert isinstance(events[3], Buy) and events[3].cost_override == 1


def test_a_servant_level_is_paid_in_death_threshold_from_history_or_basics(
    qapp: object, replayer: Replayer
):
    """A Summon Undead Servant level, bought (its Life taken), can be paid in Death
    Threshold from History, and back in Life from its line in Basics' lasting
    changes (R131); levels paid so one after another share it (R254)."""
    priest = Created(race="Human", classes=["Priest"], cp=300, path="Death")
    servant = CastingPurchase(casting_list="Death", entry="Summon Undead Servant 1")
    window = MainWindow(Session(replayer, Character(name="Mort", events=[priest])))
    window.session.add(Buy(purchase=servant))
    window.refresh()
    history = window.findChild(HistoryPage)
    assert history is not None
    history.select(1)
    buttons = {b.text(): b for b in history.findChildren(QPushButton)}
    pay = buttons["Pay in Death Threshold"]
    assert pay.isEnabled()
    pay.click()
    events = window.session.character.events
    assert isinstance(events[1], Buy) and events[1].sacrifice_death_threshold
    assert history.column("Event")[1].endswith("(paid in Death Threshold)")
    assert pay.text() == "Pay in Life" and history.selected() == 1
    back = named_button(
        window.basics, "Pay in Life 1, Death Threshold -1 (Summon Undead Servant)"
    )
    back.click()
    events = window.session.character.events
    assert isinstance(events[1], Buy) and not events[1].sacrifice_death_threshold
    with pytest.raises(ValueError, match="isn't a Summon Undead Servant level"):
        window.session.set_servant_payment([0], True)


def test_a_lots_line_pays_the_whole_lot_in_life(qapp: object, replayer: Replayer):
    """Levels 1, 2 and 4 paid in Death Threshold one after another are one lot: one
    "Death Threshold -1" line in Basics, whose Pay in Life pays every level in Life
    (it paid only the first, and the rest still cost 1 Death Threshold: R255)."""
    priest = Created(race="Human", classes=["Priest"], cp=300, path="Death")
    levels = [
        Buy(
            purchase=CastingPurchase(
                casting_list="Death", entry=f"Summon Undead Servant {n}"
            ),
            sacrifice_death_threshold=True,
        )
        for n in (1, 2, 4)
    ]
    session = Session(replayer, Character(name="Mort", events=[priest, *levels]))
    window = MainWindow(session)
    lines = change_lines(session.replay)
    assert [(line.text, line.servants) for line in lines] == [
        ("Death Threshold -1 (Summon Undead Servant)", [1, 2, 3])
    ]
    named_button(
        window.basics, "Pay in Life 1, Death Threshold -1 (Summon Undead Servant)"
    ).click()
    events = window.session.character.events[1:]
    assert not any(isinstance(e, Buy) and e.sacrifice_death_threshold for e in events)
    stats = window.session.replay.state.stat_changes
    assert [(c.stat, c.amount) for c in stats] == [
        (Stat.LIFE, -1),
        (Stat.LIFE, -2),
        (Stat.LIFE, -4),
    ]


def test_the_guilds_are_listed_alphabetically_with_defender_branches_named(
    window: MainWindow,
):
    """The Defender branches read "Defender - Guards" and so on, and the guilds
    are in alphabetical order after "No guild"."""
    box = guild_card(window).guild
    labels = [box.itemText(i) for i in range(box.count())]
    assert labels[0] == "No guild"
    assert labels[1:] == sorted(labels[1:])
    assert "Defender - Guards" in labels
    assert "Guards" not in labels
    assert "Temple of Life" in labels
    box.setCurrentText("Defender - Wardens")
    assert box.currentData() == "Wardens"


def test_the_history_shows_the_cp_spent_so_far(window: MainWindow):
    """Each event shows its cost and the CP spent up to and including it."""
    step_button(window, "Ambidexterity").click()
    step_button(window, "Set Broken Bone").click()
    history = window.findChild(HistoryPage)
    assert history is not None
    assert history.column("CP") == ["", "10", "9"]
    assert history.column("Spent so far") == ["0", "10", "19"]


def test_reordering_in_the_history_reprices_across_a_guild_change(
    qapp: object, replayer: Replayer
):
    """In the History tab, moving Staff Proficiency up past joining the Wardens and
    leaving the Pathfinders re-prices it at full cost (6, not the Wardens' 3), and
    the CP spent so far follows."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(300)
    session.join_guild(PATHFINDERS, from_creation=True)
    session.add(skill("Dagger Proficiency"), skill("Dagger Specialisation"))
    session.join_guild(WARDENS, from_creation=False)
    session.add(skill("Staff Proficiency"), skill("Staff Specialisation"))
    window = MainWindow(session)
    history = window.history
    assert history.column("CP") == ["", "1", "2", "", "", "3", "6"]
    history.select(5)  # Staff Proficiency
    buttons = {b.text(): b for b in history.findChildren(QPushButton)}
    buttons["Move up"].click()
    buttons["Move up"].click()
    assert history.column("Event")[3] == "Bought Staff Proficiency"
    assert history.column("Event")[4] == "Left the Pathfinders"
    assert history.column("CP") == ["", "1", "2", "6", "", "", "6"]
    assert history.column("Spent so far")[-1] == "15"


def test_a_row_moved_into_a_run_stays_selected(window: MainWindow):
    """Moving a stat point up next to a run of the same stat merges the rows: the
    merged row is selected (the row number before the merge was, Ambidexterity's),
    and after Remove nothing is (the next row was, so a second click removed it)."""
    step_button(window, "Enhance Life: 1 more").click()
    step_button(window, "Enhance Life: 1 more").click()
    step_button(window, "Ambidexterity").click()
    step_button(window, "Enhance Life: 1 more").click()
    history = window.history
    history.select(3)
    buttons = {b.text(): b for b in history.findChildren(QPushButton)}
    buttons["Move up"].click()
    assert history.column("Event") == [
        "Created: Human Warrior",
        "Bought 3 life points",
        "Bought Ambidexterity",
    ]
    assert history.selected() == 1
    buttons["Remove"].click()
    assert history.selected() == -1


def test_a_run_of_points_is_one_history_row_that_moves_and_goes_whole(
    window: MainWindow,
):
    """Five Life points bought with +1 then +3 and +1 are one row; Move down takes
    all five past the next purchase, and Remove takes all five off."""
    step_button(window, "Enhance Life: 1 more").click()
    step_button(window, "Enhance Life: 3 more").click()
    step_button(window, "Enhance Life: 1 more").click()
    step_button(window, "Ambidexterity").click()
    history = window.history
    assert history.column("Event") == [
        "Created: Human Warrior",
        "Bought 5 life points",
        "Bought Ambidexterity",
    ]
    assert history.column("#") == ["0", "1", "2"]  # rows, not event ranges
    history.select(1)
    buttons = {b.text(): b for b in history.findChildren(QPushButton)}
    buttons["Move down"].click()
    assert history.column("Event")[1:] == [
        "Bought Ambidexterity",
        "Bought 5 life points",
    ]
    assert history.selected() == 2
    buttons["Remove"].click()
    assert history.column("Event") == ["Created: Human Warrior", "Bought Ambidexterity"]


def test_a_defender_is_promoted_and_demoted_in_basics(window: MainWindow):
    """A Guard's title is under the guild, with a button for each change: Promote
    adds a promotion at the end, Demote right after takes it off, a transfer to
    Lieutenant ends the NCO title, and the officer style is then picked; a Warrior
    outside the Defenders has no title shown."""

    assert "Defender title" not in named_labels(window.basics)
    form = guild_card(window)
    form.select("Guards")
    join(window)
    assert named_labels(window.basics)["Defender title"].text() == "Private"
    named_button(window.basics, "Promote to Lance Corporal").click()
    named_button(window.basics, "Promote to Corporal").click()
    events = window.session.character.events
    assert events[-2:] == [Promoted(title="Lance Corporal"), Promoted(title="Corporal")]
    assert named_labels(window.basics)["Defender title"].text() == "Corporal (NCO)"
    texts = [label.text() for label in window.basics.findChildren(QLabel)]
    assert any("Bonus CP from titles: 5" in text for text in texts)
    before = len(window.session.character.events)
    named_button(
        window.basics, "Demote to Lance Corporal"
    ).click()  # reverses the promotion: it goes
    assert len(window.session.character.events) == before - 1
    named_button(window.basics, "Transfer to Lieutenant").click()
    assert window.session.character.events[-1] == Promoted(title="Lieutenant")
    assert named_labels(window.basics)["Defender title"].text() == "Lieutenant (CO)"
    pick(combo(window, "Officer style"), "Self Preservation")
    assert window.session.replay.state.group_choices == {
        "defender_officer_style": ["Self Preservation"]
    }


def test_a_witch_doctors_fetch_is_improved_in_basics(
    qapp: object, replayer: Replayer, tmp_path: Path
):
    """A Witch Doctor's Fetch is under the guild, in the skill tabs' styles: buying
    waits for the first 50 CP on the character; Life Points' +3 then +1 are one
    event of 4 points, and -3 leaves 1; Dexterity's ladder buys 3 and 4 at a click
    of 4, and a click of 3 takes both off; a spell slot of the level picked is
    bought, the level staying picked until another character is opened; a Warrior
    has no companion shown."""
    warrior = MainWindow(Session.new(replayer, "Wren", "Human", ["Warrior"]))
    assert "Fetch Life Points: value" not in named_labels(warrior.basics)
    session = Session.new(replayer, "Fazer", "Barbarian", ["Witch Doctor"])
    session.set_cp_earned(300)
    window = MainWindow(session)
    more_life = named_button(window.basics, "Fetch Life Points: 3 more")
    assert not more_life.isEnabled()
    assert "first 50 CP" in more_life.toolTip()
    assert not named_button(window.basics, "Fetch Dexterity 3").isEnabled()
    session.add(SpendCP(cp=50), ritual("Fire", 0), ritual("Fire", 1))
    window.refresh()
    named_button(window.basics, "Fetch Life Points: 3 more").click()
    named_button(window.basics, "Fetch Life Points: 1 more").click()
    life = CompanionAbility.LIFE
    assert session.character.events[4:] == [ImproveCompanion(ability=life, level=4)]
    assert named_labels(window.basics)["Fetch Life Points: value"].text() == "19"
    named_button(window.basics, "Fetch Life Points: 3 less").click()
    assert session.character.events[4:] == [ImproveCompanion(ability=life, level=1)]
    session.undo()  # one change: back to 4 points
    window.refresh()
    assert session.character.events[4:] == [ImproveCompanion(ability=life, level=4)]
    dexterity = CompanionAbility.DEXTERITY
    named_button(window.basics, "Fetch Dexterity 4").click()
    assert session.character.events[5:] == [
        ImproveCompanion(ability=dexterity, level=3),
        ImproveCompanion(ability=dexterity, level=4),
    ]
    assert (
        named_button(window.basics, "Fetch Dexterity 4").property("status") == "owned"
    )
    named_button(window.basics, "Fetch Dexterity 3").click()
    assert len(session.character.events) == 5
    assert named_button(window.basics, "Fetch Dexterity 3").property("status") == "next"
    pick(combo(window, "Fetch spell slot level"), "Level 1 (4 CP)")
    named_button(window.basics, "Buy a Fetch spell slot").click()
    spells = CompanionAbility.SPELLS
    assert session.character.events[-1] == ImproveCompanion(ability=spells, level=1)
    assert named_labels(window.basics)["Fetch Spells: slots"].text() == "0, 1, 1"
    assert combo(window, "Fetch spell slot level").currentText() == "Level 1 (4 CP)"
    assert window.history.column("Event")[-1] == (
        "Improved the companion: a level 1 spell slot"
    )
    path = tmp_path / "fazer.yaml"
    session.save(path)
    window.open_file(path)  # another character: the level picked is forgotten
    assert combo(window, "Fetch spell slot level").currentText() == "Level 0 (2 CP)"


def test_a_level_skipped_on_the_timeline_cant_be_clicked(
    qapp: object, replayer: Replayer
):
    """Dexterity 4 bought without 3 (blocked by the replay): the Fetch's 3 is
    below the level held, so it's off, saying why, rather than buying nothing."""
    session = Session.new(replayer, "Fazer", "Barbarian", ["Witch Doctor"])
    session.set_cp_earned(300)
    dexterity = CompanionAbility.DEXTERITY
    session.add(SpendCP(cp=50), ImproveCompanion(ability=dexterity, level=4))
    window = MainWindow(session)
    skipped = named_button(window.basics, "Fetch Dexterity 3")
    assert not skipped.isEnabled()
    assert skipped.property("status") == "locked"
    assert "Below the level held (4)" in skipped.toolTip()


def test_a_spirit_guides_points_line_up(qapp: QApplication, replayer: Replayer):
    """The Spirit Guide's Life Points (-3 -1) and Standing (-10 -5 -1) rows have
    their values, and their +1 buttons, one above the other."""
    session = Session.new(replayer, "Morrigan", "Barbarian", ["Shaman"])
    window = MainWindow(session)
    window.resize(1200, 800)
    window.show()
    qapp.processEvents()

    def left(widget: QWidget) -> int:
        """Where a widget starts across the window."""
        return widget.mapTo(window, QPoint(0, 0)).x()

    labels = named_labels(window.basics)
    life, standing = "Spirit Guide Life Points", "Spirit Guide Standing"
    assert left(labels[f"{life}: value"]) == left(labels[f"{standing}: value"])
    assert left(named_button(window.basics, f"{life}: 1 more")) == left(
        named_button(window.basics, f"{standing}: 1 more")
    )
    window.close()
