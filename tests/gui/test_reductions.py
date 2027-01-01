"""A Circle or Druid member's surcharge reductions in Basics: the view (a row per 15
Guild Ranks, the lists each reduction can go to) and the section's buttons (R251)."""

import pytest
from PySide6.QtWidgets import QComboBox, QLabel

from tests.helpers import casting, circle_mage, member
from tl_character_creator.character import (
    Character,
    CharacterCheck,
    Event,
    ReduceSurcharge,
    Replayer,
)
from tl_character_creator.engine import CostEngine
from tl_character_creator.gui.reductions import reductions_view
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.window import MainWindow

from .widgets import named_button

LEARNT = [casting("Fire", "Ignite"), casting("General", "Spell Immunity 1")]
"""A Circle Mage's first spells: Fire (primary, +0) and General (+2)."""


def cerchio(replayer: Replayer, cp: int, *events: Event) -> Session:
    """A Human Circle Mage with `cp` CP (Guild Rank cp / 10) who has learnt Fire and
    General spells, then these events."""
    created = circle_mage(cp, race="Human")
    character = Character(name="Cerchio", events=[created, *LEARNT, *events])
    return Session(replayer, character)


def test_a_row_per_fifteen_guild_ranks_reached(
    replayer: Replayer, engine: CostEngine
) -> None:
    """At Guild Rank 45: rows for 15, 30 and 45 with what each went to; a reduction
    goes to a School learnt from whose surcharge isn't 0 (not Fire, the primary)."""
    session = cerchio(replayer, 450)
    session.set_reduction(30, "General")
    shown = reductions_view(session.replay, engine)
    assert shown is not None
    assert (shown.kind, shown.every) == ("School", 15)
    rows = [(row.guild_rank, row.taken, row.lists) for row in shown.rows]
    assert rows == [
        (15, None, ["General"]),
        (30, "General", ["General"]),
        (45, None, ["General"]),
    ]


def test_a_reduction_naming_no_guild_rank_shows_at_its_own(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A reduction naming no Guild Rank (save format 1) shows at the Guild Rank the
    replay counted it as, and can be changed and taken off there (it showed "None
    taken", and Reduce... added one the replay refused as taken already). Changed,
    it names that Guild Rank, so it's checked as the app's own are (the format 1
    check wanted General learnt below Guild Rank 15, and warned). A reduction the
    replay refuses isn't shown as taken."""
    session = cerchio(replayer, 150, ReduceSurcharge(casting_list="Light"))
    shown = reductions_view(session.replay, engine)
    assert shown is not None
    assert [(row.guild_rank, row.taken) for row in shown.rows] == [(15, "Light")]
    session.set_reduction(15, "General")
    changed = ReduceSurcharge(casting_list="General", guild_rank=15)
    assert session.character.events[-1] == changed
    assert session.replay.results[-1].findings == []
    session.set_reduction(15, None)
    assert not any(isinstance(e, ReduceSurcharge) for e in session.character.events)
    refused = cerchio(
        replayer,
        150,
        ReduceSurcharge(casting_list="General", guild_rank=15),
        ReduceSurcharge(casting_list="Light", guild_rank=15),  # taken already
    )
    shown = reductions_view(refused.replay, engine)
    assert shown is not None
    assert [(row.guild_rank, row.taken) for row in shown.rows] == [(15, "General")]


def test_taking_one_names_every_older_reduction(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A format 1 reduction at the end of the timeline counts as the one due there
    (Guild Rank 45). Taking the Guild Rank 15 one first names it for 45, so neither
    depends on where the other stands (e.g. unnamed after a named 45, it counted as
    60, with a warning)."""
    session = cerchio(replayer, 450, ReduceSurcharge(casting_list="General"))
    session.set_reduction(15, "General")
    assert session.character.events[3:] == [
        ReduceSurcharge(casting_list="General", guild_rank=45),
        ReduceSurcharge(casting_list="General", guild_rank=15),
    ]
    checks = {f.check for r in session.replay.results for f in r.findings}
    assert CharacterCheck.SURCHARGE_REDUCTION not in checks
    session.undo()
    assert session.character.events[3:] == [ReduceSurcharge(casting_list="General")]


def test_removing_a_guild_ranks_reduction_removes_every_one_of_it(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Two reductions of one Guild Rank: the replay refuses the second, so Basics
    shows the first. Remove takes both off (the refused one came back as taken);
    Change... keeps the first, with the new list, and drops the other."""
    twice = (
        ReduceSurcharge(casting_list="General", guild_rank=15),
        ReduceSurcharge(casting_list="Light", guild_rank=15),
    )
    session = cerchio(replayer, 150, *twice, casting("Light", "Dazzle 1"))
    session.set_reduction(15, None)
    assert not any(isinstance(e, ReduceSurcharge) for e in session.character.events)
    session.undo()
    session.set_reduction(15, "Air")
    reductions = [e for e in session.character.events if isinstance(e, ReduceSurcharge)]
    assert reductions == [ReduceSurcharge(casting_list="Air", guild_rank=15)]


def test_change_keeps_the_reduction_the_replay_counted(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A refused reduction of Guild Rank 15 (e.g. an unknown list) before a purchase,
    and the counted one after it: Change... keeps the counted one where it is, so
    the purchase between keeps its price (keeping the first moved the reduction
    before it)."""
    session = cerchio(
        replayer,
        150,
        ReduceSurcharge(casting_list="Nope", guild_rank=15),
        casting("General", "Detect Magic"),
        ReduceSurcharge(casting_list="General", guild_rank=15),
    )
    price = session.replay.results[4].cost
    session.set_reduction(15, "Light")
    assert session.character.events[3:] == [
        casting("General", "Detect Magic"),
        ReduceSurcharge(casting_list="Light", guild_rank=15),
    ]
    assert session.replay.results[3].cost == price


def test_a_reduction_taken_offers_only_lists_learnt_before_it(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A reduction taken stays where it is on the timeline, so it can only be changed
    to a School learnt before it (e.g. Light, learnt after, drew a false "nothing
    was learnt" warning); a new one goes at the end, so any School learnt so far."""
    session = cerchio(
        replayer,
        450,
        ReduceSurcharge(casting_list="General", guild_rank=15),
        casting("Light", "Dazzle 1"),
    )
    shown = reductions_view(session.replay, engine)
    assert shown is not None
    assert [row.lists for row in shown.rows] == [
        ["General"],
        ["General", "Light"],
        ["General", "Light"],
    ]


def test_druids_reduce_sects_and_others_none(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A Druid's reductions are of Sects; a guild without them shows none, nor does
    a character with no guild."""
    druid = Session(
        replayer,
        Character(
            name="Sy",
            events=[member("Druids", ["Priest"], cp=150, path="Nature")],
        ),
    )
    shown = reductions_view(druid.replay, engine)
    assert shown is not None and shown.kind == "Sect"
    towers = Session(
        replayer, Character(name="Wren", events=[member("Towers", ["Mage"])])
    )
    assert reductions_view(towers.replay, engine) is None
    alone = Session.new(replayer, "Wren", "Human", ["Mage"])
    assert reductions_view(alone.replay, engine) is None


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a Circle Mage at Guild Rank 15 who knows Fire and General
    spells."""
    return MainWindow(cerchio(replayer, 150))


def test_below_the_first_guild_rank_basics_says_when_it_comes(
    qapp: object, replayer: Replayer
) -> None:
    """At Guild Rank 10 there's no reduction yet: the section says when the first
    comes, rather than showing a title and note with nothing under them."""
    window = MainWindow(cerchio(replayer, 100))
    shown = [
        label.text()
        for label in window.basics.findChildren(QLabel)
        if label.parent() is not None
    ]
    assert "The first comes at Guild Rank 15." in shown


def test_a_circle_mage_takes_a_reduction_in_basics(window: MainWindow) -> None:
    """Reported: the Circle couldn't take their Guild Rank 15 reduction in the GUI.
    Basics lists it; Reduce... asks for the School, and Save takes it (named for
    Guild Rank 15), with no findings; Change... and Remove then act on it."""
    button = named_button(window.basics, "Reduction at Guild Rank 15")
    assert button.text() == "Reduce…"
    button.click()
    sheet = window.dialog
    assert sheet is not None
    box = sheet.findChild(QComboBox)
    assert box is not None
    assert [box.itemText(i) for i in range(box.count())] == ["General"]
    sheet.button("Save").click()
    last = window.session.character.events[-1]
    assert last == ReduceSurcharge(casting_list="General", guild_rank=15)
    assert window.session.replay.results[-1].findings == []
    shown = [
        label.text()
        for label in window.basics.findChildren(QLabel)
        if label.parent() is not None
    ]
    assert "General" in shown
    assert named_button(window.basics, "Reduction at Guild Rank 15").text() == (
        "Change…"
    )
    named_button(window.basics, "Remove the Guild Rank 15 reduction").click()
    assert not any(
        isinstance(e, ReduceSurcharge) for e in window.session.character.events
    )
