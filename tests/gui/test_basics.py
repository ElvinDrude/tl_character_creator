"""The Basics tab (background, Path, guild, Guild Rank) and the History tab."""

import pytest
from PySide6.QtWidgets import QComboBox, QLabel, QPushButton

from tests.helpers import skill
from tl_character_creator.character import (
    Buy,
    EarnCP,
    FreeSource,
    GrantFree,
    JoinGuild,
    Replayer,
)
from tl_character_creator.gui.basics import GuildForm
from tl_character_creator.gui.history_page import HistoryPage
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.window import MainWindow

from .test_guild_changes import PATHFINDERS, WARDENS
from .widgets import step_button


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
    next(
        b for b in window.dialog.findChildren(QPushButton) if b.text() == "Join"
    ).click()


def test_background_and_path_are_picked(window: MainWindow):
    """Picking a background and a Path sets them on the creation."""
    pick(combo(window, "Background"), "Nomad")
    pick(combo(window, "Path"), "Life")
    created = window.session.character.created
    assert (created.background, created.path) == ("Nomad", "Life")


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
    }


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
