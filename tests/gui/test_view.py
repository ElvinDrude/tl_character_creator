"""The summary strip and the findings list, worked out from a replay."""

from tests.helpers import play, skill
from tl_character_creator.character import Created, EarnCP, Replayer
from tl_character_creator.engine import CostEngine, Severity
from tl_character_creator.gui.view import event_title, findings, summary

WARRIOR = Created(race="Human", classes=["Warrior"])


def test_the_summary_of_a_new_character(replayer: Replayer, engine: CostEngine):
    """A new Human Warrior: Rank 2, 20 CP unspent, Life 30, no guild."""
    shown = summary("Wren", play(replayer, WARRIOR), engine)
    assert (shown.name, shown.race, shown.classes) == ("Wren", "Human", ["Warrior"])
    assert shown.guild is None
    assert (shown.rank, shown.cp_spent, shown.cp_earned, shown.cp_left) == (
        2,
        0,
        20,
        20,
    )
    assert ("Life", 30) in shown.stats


def test_findings_are_sorted_most_serious_first(replayer: Replayer, engine: CostEngine):
    """A block (Dagger Specialisation without Proficiency) comes before a warning
    (overspending on Ambidexterity) that is earlier on the timeline."""
    replay = play(
        replayer,
        WARRIOR,
        skill("Strength"),  # all 20 CP
        skill("Ambidexterity"),
        skill("Dagger Specialisation"),
    )
    rows = findings(replay)
    assert rows[0].severity is Severity.BLOCK
    assert rows[0].event_title == "Bought Dagger Specialisation"
    overspent = [row for row in rows if row.check == "not_enough_cp"]
    assert overspent[0].index == 2
    assert rows.index(overspent[0]) > 0


def test_approved_warnings_are_left_out(replayer: Replayer, engine: CostEngine):
    """A warning approved on its event isn't a finding to look at."""
    overspent = skill("Strength", approved=["not_enough_cp"])  # pyright: ignore[reportArgumentType]
    assert findings(play(replayer, WARRIOR, overspent)) == []


def test_event_titles():
    """Events are described briefly."""
    assert event_title(WARRIOR) == "Created: Human Warrior"
    assert event_title(skill("Ambidexterity")) == "Bought Ambidexterity"
    assert event_title(EarnCP(cp=10)) == "Earn cp"
