"""The summary strip and the findings list, worked out from a replay."""

import pytest

from tests.helpers import play, skill
from tl_character_creator.character import (
    Buy,
    Created,
    EarnCP,
    Event,
    GuildJoining,
    JoinGuild,
    LeaveGuild,
    MakeChoice,
    NameTitle,
    ReduceSurcharge,
    Replayer,
    SpendCP,
)
from tl_character_creator.character.abilities import describe_value
from tl_character_creator.character.state import EventFinding
from tl_character_creator.engine import (
    CostEngine,
    Severity,
    SkillPurchase,
    StatPurchase,
)
from tl_character_creator.engine.context import ChoiceValue
from tl_character_creator.gui import view
from tl_character_creator.gui.view import (
    approvals,
    event_title,
    event_titles,
    findings,
    history_rows,
    summary,
)
from tl_character_creator.rules.stats import Stat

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


def test_the_summary_names_a_defender_branch_with_its_group(
    replayer: Replayer, engine: CostEngine
):
    """A Guard is shown as "Defender - Guards", as the guild list has it; another
    guild by its name (user, 2026-12-28)."""
    guards = WARRIOR.model_copy(update={"joins": GuildJoining(guild="Guards")})
    gladiators = WARRIOR.model_copy(update={"joins": GuildJoining(guild="Gladiators")})
    assert summary("Wren", play(replayer, guards), engine).guild == "Defender - Guards"
    assert summary("Wren", play(replayer, gladiators), engine).guild == "Gladiators"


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
    assert event_title(EarnCP(cp=10)) == "Earned 10 CP"
    assert event_title(SpendCP(cp=4, note="old skill")) == "Spent 4 CP: old skill"
    assert event_title(NameTitle(name="Oak")) == "Took the name Oak in the title"
    named = ReduceSurcharge(casting_list="General", guild_rank=15)
    assert event_title(named) == "Reduced the General surcharge (Guild Rank 15)"
    unnamed = ReduceSurcharge(casting_list="Tree")
    assert event_title(unnamed) == "Reduced the Tree surcharge"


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


def test_a_choice_is_titled_as_basics_lists_it():
    """A guild choice's title has the choice's label and the pick, value too (it
    had the choice's id and only the option: "Chose towers specialised chain")."""
    chain = MakeChoice(
        choice="towers_specialised_chain",
        value=ChoiceValue(casting_list="Fire", chain="Fire Dart"),
    )
    assert event_title(chain) == "Chose Specialised chain: Fire Dart (Fire)"


def test_a_value_alone_is_its_level():
    """A value that is only a level reads as the number ("None level 2")."""
    assert describe_value(ChoiceValue(level=2)) == "2"


def test_titles_name_the_guilds_joined_and_left():
    """The creation's title names the guild it joins; a leaving names the guild
    left (the last one joined), which the event itself doesn't record."""
    guards = Created(
        race="Human", classes=["Warrior"], joins=GuildJoining(guild="Guards")
    )
    titles = event_titles(
        [guards, LeaveGuild(), JoinGuild(guild="Wardens"), LeaveGuild()]
    )
    assert titles == [
        "Created: Human Warrior, in the Guards",
        "Left the Guards",
        "Joined the Wardens",
        "Left the Wardens",
    ]


def test_points_bought_one_after_another_share_a_history_row(replayer: Replayer):
    """Three Mana points in a row are one row (their CP added up); Mana bought
    again later is a row of its own, as is Life after it."""
    mana = Buy(purchase=StatPurchase(stat=Stat.MANA))
    life = Buy(purchase=StatPurchase(stat=Stat.LIFE))
    replay = play(
        replayer, WARRIOR, mana, mana, mana, skill("Ambidexterity"), mana, life, life
    )
    rows = history_rows(replay)
    assert [(row.indexes, row.title) for row in rows] == [
        ([0], "Created: Human Warrior"),
        ([1, 2, 3], "Bought 3 mana points"),
        ([4], "Bought Ambidexterity"),
        ([5], "Bought mana point"),
        ([6, 7], "Bought 2 life points"),
    ]
    assert rows[1].cost == sum(r.cost for r in replay.results[1:4])
    assert rows[-1].spent == replay.state.cp_spent


def test_points_with_different_notes_dont_share_a_history_row(replayer: Replayer):
    """A Mana point with a note of its own starts a row of its own, so the row's
    note is every point's (a run showed only its first point's note)."""
    mana = Buy(purchase=StatPurchase(stat=Stat.MANA))
    noted = mana.model_copy(update={"note": "Sacrificed to the Powers of Death"})
    rows = history_rows(play(replayer, WARRIOR, mana, noted, noted, mana))
    assert [(row.indexes, row.note) for row in rows] == [
        ([0], None),
        ([1], None),
        ([2, 3], "Sacrificed to the Powers of Death"),
        ([4], None),
    ]


def test_a_point_at_an_agreed_cost_has_a_row_of_its_own(replayer: Replayer):
    """A Mana point at an agreed cost doesn't join the run of points around it (its
    cost and title were hidden in it); a purchase can take an agreed cost, a run
    for its last point (none could be given one); a purchase the replay doesn't
    price (e.g. of an unknown name) can't (it would never apply). A skill agreed at
    0 CP can still be taken free."""
    mana = Buy(purchase=StatPurchase(stat=Stat.MANA))
    agreed = mana.model_copy(update={"cost_override": 0})
    rows = history_rows(play(replayer, WARRIOR, mana, mana, agreed, mana))
    assert [(row.indexes, row.can_agree_cost) for row in rows] == [
        ([0], False),
        ([1, 2], True),
        ([3], True),
        ([4], True),
    ]
    assert rows[2].title == "Bought mana point (agreed cost)"
    unknown = Buy(purchase=SkillPurchase(skill="Nonsense Proficiency"))
    zero = skill("Ambidexterity").model_copy(update={"cost_override": 0})
    rows = history_rows(play(replayer, WARRIOR, unknown, zero))
    assert [row.can_agree_cost for row in rows[1:]] == [False, True]
    assert rows[2].can_take_free


def test_a_runs_overspends_are_one_finding(replayer: Replayer):
    """Five Life points bought past the CP earned: one overspend finding for the
    run (on all five events), with the last point's message (the total overspent)
    and the run's title."""
    life = Buy(purchase=StatPurchase(stat=Stat.LIFE))
    replay = play(replayer, WARRIOR, skill("Strength"), *[life] * 5)
    rows = [row for row in findings(replay) if row.check == "not_enough_cp"]
    assert len(rows) == 1
    assert rows[0].indexes == [2, 3, 4, 5, 6]
    assert rows[0].event_title == "Bought 5 life points"
    last = replay.results[6].findings[0].message
    assert rows[0].message == last


def test_approvals_work_out_the_titles_once(
    replayer: Replayer, monkeypatch: pytest.MonkeyPatch
):
    """The approved warnings are worked out once for the whole timeline, not again
    for each event (with about 230 events that took about 72 ms a click)."""
    calls: list[int] = []
    titles = view.event_titles

    def counted(events: list[Event]) -> list[str]:
        """The titles, counting each time they're worked out."""
        calls.append(len(events))
        return titles(events)

    monkeypatch.setattr(view, "event_titles", counted)
    replay = play(replayer, WARRIOR, *(skill(name) for name in ("Ambidexterity",) * 5))
    view.approvals(replay)
    assert len(calls) == 1
