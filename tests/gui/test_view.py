"""The summary strip and the findings list, worked out from a replay."""

from tests.helpers import play, skill
from tl_character_creator.character import Created, EarnCP, Replayer
from tl_character_creator.character.state import EventFinding
from tl_character_creator.engine import CostEngine, Severity
from tl_character_creator.gui.view import approvals, event_title, findings, summary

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


def test_approved_warnings_are_listed_apart(replayer: Replayer, engine: CostEngine):
    """An approved warning is listed among the approvals, marked approved."""
    overspent = skill("Ambidexterity", approved=["not_enough_cp"])  # pyright: ignore[reportArgumentType]
    rows = approvals(play(replayer, WARRIOR, skill("Strength"), overspent))
    assert [(row.index, row.check, row.approved) for row in rows] == [
        (2, "not_enough_cp", True)
    ]


def test_findings_of_one_check_on_one_event_are_one_row(
    replayer: Replayer, engine: CostEngine
):
    """Two warnings with the same check on one event are approved together (an
    approval is saved per check), so they're one row with both messages."""
    replay = play(replayer, WARRIOR, skill("Ambidexterity"))
    twice = [
        EventFinding(check="request", severity=Severity.WARNING, message=text)
        for text in ("asked once", "asked again")
    ]
    replay.results[1] = replay.results[1].model_copy(update={"findings": twice})
    rows = findings(replay)
    assert [(row.check, row.message) for row in rows] == [
        ("request", "asked once\nasked again")
    ]


def test_an_approval_no_warning_needs_is_listed(replayer: Replayer, engine: CostEngine):
    """An overspend approved, then CP earned raised: the approval is still saved, so
    it's listed as not needed now (to withdraw)."""
    overspent = skill("Ambidexterity", approved=["not_enough_cp"])  # pyright: ignore[reportArgumentType]
    rich = Created(race="Human", classes=["Warrior"], cp=100)
    rows = approvals(play(replayer, rich, skill("Strength"), overspent))
    assert [(row.index, row.check, row.needed) for row in rows] == [
        (2, "not_enough_cp", False)
    ]
