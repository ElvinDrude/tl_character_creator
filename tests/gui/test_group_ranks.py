"""A guild group's ranks as Basics shows them (`gui.group_ranks`)."""

from tests.helpers import GUARDS, play
from tl_character_creator.character import (
    Created,
    Demoted,
    EarnCP,
    Event,
    MakeChoice,
    Promoted,
    Replayer,
)
from tl_character_creator.gui.group_ranks import GroupRanksView, group_ranks

GUARD = Created(race="Human", classes=["Warrior"], cp=500, joins=GUARDS)
"""A Guard at Rank 50 (Guild Rank 50)."""


def shown(replayer: Replayer, *events: Event) -> GroupRanksView:
    """The ranks of a Guard after these events."""
    view = group_ranks(play(replayer, GUARD, *events), replayer.engine)
    assert view is not None
    return view


def steps(view: GroupRanksView) -> list[tuple[str, int | None]]:
    """The steps offered, as (label, index of the event each takes off)."""
    return [(s.label, s.undoes) for s in view.steps]


def test_only_a_defender_has_ranks(replayer: Replayer) -> None:
    """A character outside a guild with a group (e.g. no guild), or in a group
    without ranks (e.g. an Amazon's class section), has none to show."""
    loner = play(replayer, Created(race="Human", classes=["Warrior"]))
    assert group_ranks(loner, replayer.engine) is None
    amazon = play(
        replayer,
        Created(race="Amazon", classes=["Outrider"]),
        MakeChoice(choice="amazon_fabled_enemy", option="Undead"),
    )
    assert amazon.state.guild is not None  # the class section's membership
    assert group_ranks(amazon, replayer.engine) is None


def test_a_private_can_become_an_nco_or_an_officer(replayer: Replayer) -> None:
    """A new Guard is a Private: promotion to Lance Corporal, or to (or bought)
    Lieutenant, which must be requested; no demotion, no style."""
    view = shown(replayer)
    assert (view.title, view.bonuses, view.bonus_cp, view.style) == (
        "Private",
        [],
        0,
        None,
    )
    assert steps(view) == [
        ("Promote to Lance Corporal", None),
        ("Promote to Lieutenant", None),
        ("Buy Lieutenant", None),
    ]
    assert view.steps[1].tip == "Must be requested from the Character Ref"
    assert view.steps[2].event == Promoted(title="Lieutenant", bought=True)


def test_an_nco_is_promoted_transfers_or_is_demoted(replayer: Replayer) -> None:
    """A Sergeant: up to Lead Sergeant, transfer to (or buy) Lieutenant, down to
    Corporal; Demote right after the promotion takes it off instead (index 2), and
    the bonus CP given (5 + 10) are shown."""
    view = shown(replayer, Promoted(title="Corporal"), Promoted(title="Sergeant"))
    assert (view.title, view.bonuses, view.bonus_cp) == (
        "Sergeant (NCO)",
        ["Sergeant"],
        15,
    )
    assert steps(view) == [
        ("Promote to Lead Sergeant", None),
        ("Transfer to Lieutenant", None),
        ("Buy Lieutenant", None),
        ("Demote to Corporal", 2),
    ]


def test_a_promotion_right_after_a_demotion_takes_it_off(replayer: Replayer) -> None:
    """Promote after a demotion at the end takes the demotion off; once another
    event follows, it's a promotion of its own."""
    sergeant = [Promoted(title="Corporal"), Promoted(title="Sergeant")]
    down = [*sergeant, Demoted(title="Corporal")]
    assert steps(shown(replayer, *down))[0] == ("Promote to Sergeant", 3)
    later = [*down, EarnCP(cp=10)]
    assert steps(shown(replayer, *later))[0] == ("Promote to Sergeant", None)


def test_a_lance_corporal_is_demoted_to_private(replayer: Replayer) -> None:
    """The lowest NCO title goes down to Private; right after the promotion, the
    demotion takes it off."""
    view = shown(replayer, Promoted(title="Lance Corporal"))
    assert view.steps[-1].label == "Demote to Private"
    assert view.steps[-1].event == Demoted(title="Private")
    assert view.steps[-1].undoes == 1


def test_an_officer_stays_one(replayer: Replayer) -> None:
    """A transferred Sergeant, now a Lieutenant: only officer steps (no NCO ones),
    the Sergeant's bonuses kept alongside, the style offered; after a bought
    commission only Buy goes up; a demoted Lieutenant is a Private who can only
    be an officer again."""
    officer = [
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        Promoted(title="Lieutenant"),
        MakeChoice(choice="defender_officer_style", option="Inspire"),
    ]
    view = shown(replayer, *officer)
    assert (view.title, view.bonuses) == ("Lieutenant (CO)", ["Sergeant"])
    assert steps(view) == [
        ("Promote to Captain", None),
        ("Buy Captain", None),
        ("Demote to Private", None),
    ]
    assert view.style is not None
    assert (view.style.options, view.style.picked) == (
        ["Inspire", "Self Preservation"],
        "Inspire",
    )
    bought = shown(replayer, Promoted(title="Lieutenant", bought=True))
    assert [s.label for s in bought.steps] == ["Buy Captain", "Demote to Private"]
    private = shown(replayer, *officer, Demoted(title="Private"))
    assert (private.title, private.bonuses, private.style) == (
        "Private",
        ["Sergeant"],
        None,
    )
    assert [s.label for s in private.steps] == [
        "Promote to Lieutenant",
        "Buy Lieutenant",
    ]
