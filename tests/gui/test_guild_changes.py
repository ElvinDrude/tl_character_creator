"""Changing guild part-way through a timeline, and re-ordering purchases across the
change: each purchase is priced by the guild the character is in when it's made.

A Human Warrior joins the Pathfinders with the half-cost Dagger chain, buys Dagger
Proficiency (1, not 2) and Specialisation (2, not 4), then leaves them for the
Wardens with the half-cost Staff chain, and buys Staff Proficiency (3, not 6),
Staff Specialisation (6, not 12) and Dagger Expertise (8: the Pathfinders'
reduction no longer applies once they're left, whatever its tag; user ruling).
"""

import pytest

from tests.helpers import skill
from tl_character_creator.character import Buy, GuildJoining, Replayer
from tl_character_creator.engine import SkillPurchase
from tl_character_creator.gui.session import Session

PATHFINDERS = GuildJoining(
    guild="Pathfinders", choices={"pathfinder_weapon_chain": ["Dagger"]}
)
WARDENS = GuildJoining(
    guild="Wardens",
    choices={
        "warden_weapon_chain": ["Staff"],
        "warden_training": ["Magic (primary school to any level)"],
    },
)


@pytest.fixture
def session(replayer: Replayer) -> Session:
    """The timeline described above: 0 Created (in the Pathfinders), 1-2 Dagger
    Proficiency and Specialisation, 3 left the Pathfinders, 4 joined the Wardens,
    5-6 Staff Proficiency and Specialisation, 7 Dagger Expertise."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(300)
    session.join_guild(PATHFINDERS, from_creation=True)
    session.add(skill("Dagger Proficiency"), skill("Dagger Specialisation"))
    session.join_guild(WARDENS, from_creation=False)
    session.add(
        skill("Staff Proficiency"),
        skill("Staff Specialisation"),
        skill("Dagger Expertise"),
    )
    return session


def costs(session: Session) -> dict[str, int]:
    """What each purchase cost, by skill."""
    return {
        result.event.purchase.skill: result.cost
        for result in session.replay.results
        if isinstance(result.event, Buy)
        and isinstance(result.event.purchase, SkillPurchase)
    }


def at(session: Session, name: str) -> int:
    """The index of the event that bought a skill."""
    return next(
        r.index
        for r in session.replay.results
        if isinstance(r.event, Buy)
        and isinstance(r.event.purchase, SkillPurchase)
        and r.event.purchase.skill == name
    )


def test_each_purchase_is_priced_by_the_guild_of_its_time(session: Session):
    """Dagger steps at the Pathfinders' half cost, Staff steps at the Wardens',
    Dagger Expertise (after leaving the Pathfinders) at full cost."""
    assert costs(session) == {
        "Dagger Proficiency": 1,
        "Dagger Specialisation": 2,
        "Staff Proficiency": 3,
        "Staff Specialisation": 6,
        "Dagger Expertise": 8,
    }
    assert session.replay.state.cp_spent == 20


def test_moving_a_purchase_back_before_the_change_reprices_it(session: Session):
    """Staff Proficiency moved to before leaving the Pathfinders is at full cost
    (they don't halve Staff); Staff Specialisation, still after joining the
    Wardens, stays at half cost."""
    session.move(at(session, "Staff Proficiency"), -2)
    assert at(session, "Staff Proficiency") == 3  # before leaving (now event 4)
    assert costs(session)["Staff Proficiency"] == 6
    assert costs(session)["Staff Specialisation"] == 6
    assert session.replay.state.cp_spent == 23


def test_moving_a_purchase_after_the_change_loses_the_old_reduction(
    session: Session,
):
    """Dagger Specialisation moved to after joining the Wardens is at full cost;
    Dagger Proficiency, still bought as a Pathfinder, stays at half cost."""
    session.move(at(session, "Dagger Specialisation"), 2)
    assert at(session, "Dagger Specialisation") == 4  # after joining the Wardens
    assert costs(session)["Dagger Specialisation"] == 4
    assert costs(session)["Dagger Proficiency"] == 1
    assert session.replay.state.cp_spent == 22


def test_moving_a_purchase_into_the_old_guild_gains_its_reduction(session: Session):
    """Dagger Expertise moved to just after Dagger Specialisation, while still a
    Pathfinder, is at half cost."""
    session.move(at(session, "Dagger Expertise"), -4)
    assert at(session, "Dagger Expertise") == 3
    assert costs(session)["Dagger Expertise"] == 4
    assert session.replay.state.cp_spent == 16


def test_moving_a_step_before_the_one_it_needs_is_a_block(session: Session):
    """Dagger Specialisation moved before Dagger Proficiency breaks its chain: the
    replay blocks it (and still prices it at the Pathfinders' half cost)."""
    session.move(at(session, "Dagger Specialisation"), -1)
    result = session.replay.results[at(session, "Dagger Specialisation")]
    assert result.blocked
    assert any(f.check == "prerequisite" for f in result.findings)
    assert result.cost == 2


def test_undo_puts_the_order_and_costs_back(session: Session):
    """Undoing a move restores the order, and with it the costs."""
    before = costs(session)
    session.move(at(session, "Staff Proficiency"), -2)
    session.undo()
    assert costs(session) == before
