"""Editing a character: events added and removed, undo and redo, saving and opening."""

from pathlib import Path

import pytest

from tests.helpers import (
    ANIMAL_DRUIDS,
    GLADIATORS,
    GUARDS,
    PATHFINDERS,
    WARDENS,
    armour_skill,
    casting,
    skill,
    weapon_skill,
)
from tl_character_creator.character import (
    Buy,
    Character,
    CharacterCheck,
    EarnCP,
    FreeSource,
    GrantFree,
    GuildJoining,
    LeaveGuild,
    MakeChoice,
    Promoted,
    ReduceSurcharge,
    Replay,
    Replayer,
)
from tl_character_creator.engine import Check
from tl_character_creator.engine.context import ChoiceValue
from tl_character_creator.engine.details import BackgroundDetail
from tl_character_creator.gui.session import JOINING_CP, Session, check_named
from tl_character_creator.gui.view import event_title, findings, history_rows
from tl_character_creator.rules.skill_names import SkillChain
from tl_character_creator.rules.weapons import WeaponType


def test_a_new_character_is_created_with_the_starting_cp(replayer: Replayer):
    """A new character has one event, its creation, and 20 CP to spend."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    assert session.character.name == "Wren"
    assert len(session.character.events) == 1
    assert session.replay.state.cp_available == 20
    assert not session.modified
    assert not session.can_undo


def test_added_events_are_replayed_and_can_be_undone_and_redone(replayer: Replayer):
    """Buying replays the timeline; undo goes back to before it, redo again."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(*weapon_skill(SkillChain.DAGGER, WeaponType.DAGGER, 2))
    assert session.replay.state.cp_spent == 2 + 4  # Dagger Proficiency, Specialisation
    assert session.modified
    session.undo()
    assert session.replay.state.cp_spent == 0
    assert session.can_redo
    session.redo()
    assert session.replay.state.cp_spent == 6
    assert not session.can_redo


def test_a_new_change_clears_what_could_be_redone(replayer: Replayer):
    """After an undo, a different change can't be followed by a redo."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(EarnCP(cp=10))
    session.undo()
    session.add(EarnCP(cp=5))
    assert not session.can_redo
    assert session.replay.state.cp_total == 25


def test_removing_events_keeps_the_rest_in_order(replayer: Replayer):
    """Removing a purchase re-prices what's left: here nothing else changes."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(EarnCP(cp=10), skill("Ambidexterity"), skill("Set Broken Bone"))
    session.remove([2])
    names = [type(e).__name__ for e in session.character.events]
    assert names == ["Created", "EarnCP", "Buy"]
    assert session.replay.state.cp_spent == 9  # Set Broken Bone, Human Warrior


def test_the_creation_cannot_be_removed(replayer: Replayer):
    """Event 0 is the character's creation: removing it is refused."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    with pytest.raises(ValueError, match="creation"):
        session.remove([0])


def test_an_amendment_is_one_change(replayer: Replayer):
    """Events taken out, put in place of others and added are one change (one
    Undo); the creation can't be taken out or replaced, nor an event replaced
    that is taken out or isn't in the timeline."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(EarnCP(cp=10), EarnCP(cp=20), EarnCP(cp=30))
    before = session.character.events
    session.amend([2], {3: EarnCP(cp=3)}, [EarnCP(cp=4)])
    assert session.character.events[1:] == [
        EarnCP(cp=10),
        EarnCP(cp=3),
        EarnCP(cp=4),
    ]
    session.undo()
    assert session.character.events == before
    with pytest.raises(ValueError, match="creation"):
        session.amend([], {0: EarnCP(cp=1)}, [])

    for removed, replaced in (([2], {2: EarnCP(cp=1)}), ([], {9: EarnCP(cp=1)})):
        with pytest.raises(ValueError, match="in the timeline, not removed"):
            session.amend(removed, replaced, [])


def test_notes_are_set_trimmed_and_can_be_undone(replayer: Replayer):
    """Notes are a change like the name: trimmed, blank for none, and the same notes
    again change nothing."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_notes("  Sheet says 295 CP spent.\nAsk the Ref.  ")
    assert session.character.notes == "Sheet says 295 CP spent.\nAsk the Ref."
    depth = len(session._undo)  # pyright: ignore[reportPrivateUsage]
    session.set_notes("Sheet says 295 CP spent.\nAsk the Ref.")
    assert len(session._undo) == depth  # pyright: ignore[reportPrivateUsage]
    session.set_notes("   ")
    assert session.character.notes is None
    session.undo()
    assert session.character.notes == "Sheet says 295 CP spent.\nAsk the Ref."


def test_notes_loaded_with_a_newline_are_the_same_notes(
    replayer: Replayer, monkeypatch: pytest.MonkeyPatch
):
    """Notes saved as a YAML block load with a trailing newline: the same notes
    trimmed are no change (opening a golden save and closing it asked to save).
    New notes price nothing, so the timeline isn't replayed."""
    created = Session.new(replayer, "Wren", "Human", ["Warrior"]).character
    loaded = created.model_copy(update={"notes": "From the paper sheet.\n"})
    session = Session(replayer, loaded)
    replays: list[object] = []
    replay = Replayer.replay

    def counted(self: Replayer, character: Character) -> Replay:
        """Replay, counting."""
        replays.append(character)
        return replay(self, character)

    monkeypatch.setattr(Replayer, "replay", counted)
    session.set_notes("From the paper sheet.")
    assert not session.modified and not session.can_undo
    session.set_notes("Other notes.")
    assert session.character.notes == "Other notes."
    assert replays == []


def test_an_agreed_cost_is_set_and_the_rules_price_known(replayer: Replayer):
    """An agreed cost replaces a purchase's price (R1); the rules' price is still
    known; None goes back to it; only a purchase takes one."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(100)
    session.add(skill("Ambidexterity"))
    session.set_agreed_cost(1, 5, "  From the Baron ")
    assert session.replay.results[1].cost == 5
    assert session.character.events[1].note == "From the Baron"
    assert session.rules_price(1) == 10
    session.set_agreed_cost(1, None, "From the Baron")
    assert session.replay.results[1].cost == 10
    session.set_agreed_cost(1, 10, None)  # agreed at the rules' price: kept
    kept = session.character.events[1]
    assert isinstance(kept, Buy) and kept.cost_override == 10
    with pytest.raises(ValueError, match="isn't a purchase"):
        session.set_agreed_cost(0, 5, None)


def test_an_agreed_costs_note_alone_isnt_replayed(
    replayer: Replayer, monkeypatch: pytest.MonkeyPatch
):
    """Changing only why a cost was agreed prices nothing, so the timeline isn't
    replayed (as a note's change)."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(100)
    session.add(skill("Ambidexterity"))
    session.set_agreed_cost(1, 5, "From the Baron")
    replays: list[object] = []
    replay = Replayer.replay

    def counted(self: Replayer, character: Character) -> Replay:
        """Replay, counting."""
        replays.append(character)
        return replay(self, character)

    monkeypatch.setattr(Replayer, "replay", counted)
    session.set_agreed_cost(1, 5, "Half cost, from the Baron")
    assert replays == []
    assert session.character.events[1].note == "Half cost, from the Baron"


def test_renaming_can_be_undone(replayer: Replayer):
    """A new name is a change like any other."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.rename("Robin")
    assert session.character.name == "Robin"
    session.undo()
    assert session.character.name == "Wren"


def test_a_note_is_set_on_a_rows_events_and_can_be_undone(replayer: Replayer):
    """A note goes on every event given (e.g. a run of stat points), blank takes it
    off, and each is a change that can be undone; the same note again changes
    nothing."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(EarnCP(cp=10), skill("Ambidexterity"))
    session.set_note([1, 2], "  From the Midsummer game ")
    assert [e.note for e in session.character.events] == [
        None,
        "From the Midsummer game",
        "From the Midsummer game",
    ]
    session.set_note([2], "From the Midsummer game")
    session.undo()
    assert session.character.events[2].note is None
    session.redo()
    session.set_note([1], "   ")
    assert session.character.events[1].note is None
    assert session.character.events[2].note == "From the Midsummer game"


def test_a_note_keeps_the_replay_without_replaying_it(
    replayer: Replayer, monkeypatch: pytest.MonkeyPatch
):
    """A note changes no price or finding, so the session keeps its replay's
    results (with the noted event) rather than replaying the timeline; the result
    is what a replay gives."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(skill("Strength"), skill("Ambidexterity"))  # 30 of 20 CP
    replays: list[object] = []
    replay = Replayer.replay

    def counted(self: Replayer, character: Character) -> Replay:
        """Replay, counting."""
        replays.append(character)
        return replay(self, character)

    monkeypatch.setattr(Replayer, "replay", counted)
    session.set_note([2], "Taught by Brother Aldo")
    assert replays == []
    assert session.replay.results == replay(replayer, session.character).results


def test_the_cp_earned_since_joining_keep_their_note(replayer: Replayer):
    """The Guild Rank's CP earned since joining are told apart by their note, so it
    can't be changed (the next Guild Rank would count them twice), nor another
    event's note made it."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(200)
    session.join_guild(GuildJoining(guild="Guards"), from_creation=True)
    session.set_guild_rank(5)
    session.add(EarnCP(cp=5))
    before = session.character
    with pytest.raises(ValueError, match="keep their note"):
        session.set_note([2], "Joined at Midsummer")

    with pytest.raises(ValueError, match="kept for the CP earned since joining"):
        session.set_note([3], f" {JOINING_CP} ")

    assert session.character == before
    session.set_guild_rank(6)
    assert session.replay.state.cp_total == 205


def test_the_name_in_the_title_is_taken_once_and_corrected_in_place(
    replayer: Replayer,
):
    """A Druid's name in the title is taken at the end of the timeline; chosen once
    (R250), a new name corrects it where it is, the same one changes nothing, and
    blank takes it off. A name taken in an earlier membership isn't the current
    one's."""
    session = Session.new(replayer, "Wren", "Human", ["Priest"])
    session.set_path("Nature")
    session.set_cp_earned(200)
    session.join_guild(GuildJoining(guild="Druids"), from_creation=True)
    session.set_title_name(" Oak ")
    session.add(EarnCP(cp=5))
    assert session.title_named_at == 1
    session.set_title_name("Elm")
    assert [type(e).__name__ for e in session.character.events] == [
        "Created",
        "NameTitle",
        "EarnCP",
    ]
    assert session.replay.state.guild is not None
    assert session.replay.state.guild.title_name == "Elm"
    undo_depth = len(session._undo)  # pyright: ignore[reportPrivateUsage]
    session.set_title_name("Elm")
    assert len(session._undo) == undo_depth  # pyright: ignore[reportPrivateUsage]
    session.join_guild(GuildJoining(guild="Druids"), from_creation=False)
    assert session.title_named_at is None
    session.set_title_name("Ash")
    assert session.title_named_at == len(session.character.events) - 1
    session.set_title_name("  ")
    assert session.title_named_at is None
    assert session.replay.state.guild is not None
    assert session.replay.state.guild.title_name is None


def test_a_reduction_names_its_guild_rank_and_is_changed_in_place(
    replayer: Replayer,
):
    """A Circle reduction names its Guild Rank (R251): taken at the end of the
    timeline, changed where it is, the same pick changes nothing, None takes it off;
    outside a guild there's none to take."""
    session = Session.new(replayer, "Cerchio", "Human", ["Mage"])
    with pytest.raises(ValueError, match="not in a guild"):
        session.set_reduction(15, "General")

    session.set_cp_earned(450)
    session.join_guild(GuildJoining(guild="Circle"), from_creation=True)
    session.add(casting("Fire", "Ignite"), casting("General", "Spell Immunity 1"))
    session.set_reduction(15, "General")
    session.set_reduction(30, "Fire")
    session.add(EarnCP(cp=5))
    session.set_reduction(30, "General")
    events = session.character.events
    assert events[3:5] == [
        ReduceSurcharge(casting_list="General", guild_rank=15),
        ReduceSurcharge(casting_list="General", guild_rank=30),
    ]
    depth = len(session._undo)  # pyright: ignore[reportPrivateUsage]
    session.set_reduction(30, "General")
    assert len(session._undo) == depth  # pyright: ignore[reportPrivateUsage]
    session.set_reduction(15, None)
    names = [type(e).__name__ for e in session.character.events]
    assert names == ["Created", "Buy", "Buy", "ReduceSurcharge", "EarnCP"]
    assert session.replay.state.casting_order()["General"] == 1  # +2, one taken


def test_saving_then_opening_gives_the_same_character(
    replayer: Replayer, tmp_path: Path
):
    """A saved character opens unchanged, and saving clears the modified flag."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(EarnCP(cp=10), skill("Ambidexterity"))
    with pytest.raises(ValueError, match="no file"):
        session.save()

    path = tmp_path / "wren.yaml"
    session.save(path)
    assert not session.modified
    assert session.path == path
    opened = Session.open(replayer, path)
    assert opened.character == session.character
    assert opened.load_changes == []
    assert opened.replay.state.cp_spent == session.replay.state.cp_spent


def test_setting_cp_earned_re_checks_every_purchase(replayer: Replayer):
    """Raising CP earned clears an overspend: the CP are the creation's, so the
    purchases are checked against them (CP earned at the end of the timeline would
    leave the purchases before it overspent)."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(skill("Strength"), skill("Ambidexterity"))  # 20 + 10 of 20 CP
    assert any(f.check == "not_enough_cp" for f in findings(session.replay))
    session.set_cp_earned(30)
    assert session.replay.state.cp_total == 30
    assert not any(f.check == "not_enough_cp" for f in findings(session.replay))
    assert len(session.character.events) == 3  # no event added


def test_cp_earned_later_still_counts(replayer: Replayer):
    """With 10 CP earned in play, setting 50 gives the creation 40, and CP earned
    can't be set below the 10 earned later."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(EarnCP(cp=10))
    session.set_cp_earned(50)
    assert session.character.created.cp == 40
    assert session.minimum_cp_earned == 10
    with pytest.raises(ValueError, match="at least 10"):
        session.set_cp_earned(5)


def test_approving_a_warning_saves_it_on_the_event(replayer: Replayer, tmp_path: Path):
    """Approving the overspend on a purchase puts the check on its event (so it's
    saved); withdrawing it, or undoing, takes it off."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(skill("Strength"), skill("Ambidexterity"))  # 30 of 20 CP
    session.approve([2], "not_enough_cp")
    assert session.character.events[2].approved == ["not_enough_cp"]
    assert not any(f.check == "not_enough_cp" for f in findings(session.replay))
    path = tmp_path / "wren.yaml"
    session.save(path)
    assert Session.open(replayer, path).character.events[2].approved == [
        "not_enough_cp"
    ]
    session.withdraw([2], "not_enough_cp")
    assert session.character.events[2].approved == []
    session.undo()
    assert session.character.events[2].approved == ["not_enough_cp"]


def test_approving_marks_the_replay_without_replaying_it(
    replayer: Replayer, monkeypatch: pytest.MonkeyPatch
):
    """An approval changes only which warnings are approved, so the session marks
    its replay's findings again rather than replaying the timeline (an Approve
    click replayed it all); the result is what a replay gives, approving and
    withdrawing."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(skill("Strength"), skill("Ambidexterity"))  # 30 of 20 CP
    replays: list[object] = []
    replay = Replayer.replay

    def counted(self: Replayer, character: Character) -> Replay:
        """Replay, counting."""
        replays.append(character)
        return replay(self, character)

    monkeypatch.setattr(Replayer, "replay", counted)
    for change in (session.approve, session.withdraw):
        change([2], "not_enough_cp")
        assert replays == []
        fresh = replay(replayer, session.character)
        assert session.replay.results == fresh.results


def test_a_check_is_named_by_its_value():
    """Findings name their check by value: an engine check or the timeline's own."""
    assert check_named("request") is Check.REQUEST
    assert check_named("not_enough_cp") is CharacterCheck.NOT_ENOUGH_CP
    with pytest.raises(ValueError, match="nonsense"):
        check_named("nonsense")


def test_background_and_path_are_the_creations(replayer: Replayer):
    """Background and Path are set on the creation (and can be undone)."""
    session = Session.new(replayer, "Wren", "Human", ["Priest"])
    session.set_background("Villager")
    session.set_path("Justice")
    created = session.character.created
    assert (created.background, created.path) == ("Villager", "Justice")
    assert session.replay.state.path == "Justice"
    session.undo()
    assert session.character.created.path is None


def dagger_cost(session: Session) -> int:
    """What the character's Dagger Proficiency cost."""
    return next(r.cost for r in session.replay.results if isinstance(r.event, Buy))


def test_a_guild_joined_from_creation_reprices_everything(replayer: Replayer):
    """From creation, the guild is the creation's: Dagger Proficiency bought before
    is re-priced at the Pathfinders' half cost, and later joinings go."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(skill("Dagger Proficiency"))
    session.join_guild(GuildJoining(guild="Guards"), from_creation=False)
    session.join_guild(PATHFINDERS, from_creation=True)
    assert session.character.created.joins == PATHFINDERS
    assert [type(e).__name__ for e in session.character.events] == ["Created", "Buy"]
    assert dagger_cost(session) == 1  # 2 for a Human Warrior, halved


def test_a_guild_joined_from_now_on_leaves_earlier_prices(replayer: Replayer):
    """From now on, the current guild is left and the new one joined at the end:
    the Dagger Proficiency bought before keeps its price."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.join_guild(GuildJoining(guild="Guards"), from_creation=True)
    session.add(skill("Dagger Proficiency"))
    session.join_guild(PATHFINDERS, from_creation=False)
    names = [type(e).__name__ for e in session.character.events]
    assert names == ["Created", "Buy", "LeaveGuild", "JoinGuild"]
    assert dagger_cost(session) == 2
    assert session.replay.state.guild is not None
    assert session.replay.state.guild.guild == "Pathfinders"


def test_guild_rank_can_be_set_below_rank(replayer: Replayer):
    """Guild Rank 5 at Rank 20: the guild is joined after creation, with the CP
    earned since joining after it; purchases still see all 200 CP. Setting CP
    earned keeps the Guild Rank."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(200)
    session.join_guild(GuildJoining(guild="Guards"), from_creation=True)
    session.add(skill("Ambidexterity"))
    session.set_guild_rank(5)
    state = session.replay.state
    assert (state.rank, state.guild_rank, state.cp_total) == (20, 5, 200)
    names = [type(e).__name__ for e in session.character.events]
    assert names == ["Created", "JoinGuild", "EarnCP", "Buy"]
    session.set_cp_earned(300)
    assert session.replay.state.guild_rank == 5
    with pytest.raises(ValueError, match="from 1 to 30"):
        session.set_guild_rank(31)


def test_guild_rank_in_a_guild_joined_later(replayer: Replayer):
    """A guild joined from now on starts at Guild Rank 1; setting it higher takes
    CP from before its joining, the earlier guild's CP since joining included."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(200)
    session.join_guild(GuildJoining(guild="Guards"), from_creation=True)
    session.set_guild_rank(20)  # all 200 CP after joining the Guards
    session.join_guild(GuildJoining(guild="Wardens"), from_creation=False)
    assert session.replay.state.guild_rank == 1
    session.set_guild_rank(4)
    state = session.replay.state
    assert (state.rank, state.guild_rank, state.cp_total) == (20, 4, 200)


def test_joining_from_creation_keeps_the_cp_earned_since_joining(
    replayer: Replayer,
):
    """CP earned since joining (set by Guild Rank) go back to the creation when a
    guild is joined from creation (e.g. the same guild again, for another joining
    choice): CP earned stays 200 (it fell to 150)."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(200)
    session.join_guild(GuildJoining(guild="Guards"), from_creation=True)
    session.set_guild_rank(5)
    session.join_guild(GuildJoining(guild="Guards"), from_creation=True)
    state = session.replay.state
    assert (state.cp_total, state.rank, state.guild_rank) == (200, 20, 20)
    assert session.character.created.cp == 200


def test_events_can_be_moved_but_not_before_the_creation(replayer: Replayer):
    """An event moves earlier or later; the creation stays first."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(skill("Ambidexterity"), EarnCP(cp=10))
    session.move(2, -1)
    assert [type(e).__name__ for e in session.character.events] == [
        "Created",
        "EarnCP",
        "Buy",
    ]
    with pytest.raises(ValueError, match="creation stays first"):
        session.move(1, -1)


def test_events_can_be_reordered_all_at_once(replayer: Replayer):
    """A new order of the events' indexes puts them in that order; the creation
    stays first, and every event must be there once."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(skill("Ambidexterity"), EarnCP(cp=10), skill("Set Broken Bone"))
    session.reorder([0, 3, 1, 2])
    titles = [event_title(e) for e in session.character.events]
    assert titles == [
        "Created: Human Warrior",
        "Bought Set Broken Bone",
        "Bought Ambidexterity",
        "Earned 10 CP",
    ]
    for wrong in ([1, 0, 2, 3], [0, 1, 2], [0, 1, 1, 2]):
        with pytest.raises(ValueError, match="creation stays first"):
            session.reorder(wrong)


def test_a_warning_is_approved_on_every_event_of_a_run_at_once(replayer: Replayer):
    """Approving one check on several events is one change (one Undo)."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.add(skill("Strength"), skill("Ambidexterity"), skill("Set Broken Bone"))
    session.approve([2, 3], "not_enough_cp")
    assert [e.approved for e in session.character.events[2:]] == [
        ["not_enough_cp"],
        ["not_enough_cp"],
    ]
    session.undo()
    assert [e.approved for e in session.character.events[2:]] == [[], []]


POWER_ARMOUR = MakeChoice(
    choice="gladiator_daily_power_armour", value=ChoiceValue(level=2)
)
BEAR = MakeChoice(choice="druid_animal", option="Bear")


def guild_events(session: Session) -> list[object]:
    """The guild choices and free skills on the timeline."""
    return [
        e for e in session.character.events if isinstance(e, MakeChoice | GrantFree)
    ]


def test_another_guild_from_creation_drops_the_old_guilds_events(replayer: Replayer):
    """A Gladiator with Daily Power Armour (and a guild free skill) joins the
    Pathfinders from creation: what belonged to the Gladiators goes; a background's
    free level stays (user, 2026-12-29)."""
    session = Session.new(replayer, "Max", "Human", ["Warrior"])
    session.set_cp_earned(300)
    session.join_guild(GLADIATORS, from_creation=True)
    background = GrantFree(
        purchase=skill(
            "Background Skills", detail=BackgroundDetail(name="Climbing")
        ).purchase,
        source=FreeSource.BACKGROUND,
    )
    guild_free = GrantFree(
        purchase=skill("Dagger Proficiency").purchase, source=FreeSource.GUILD
    )
    session.add(POWER_ARMOUR, guild_free, background)
    session.join_guild(PATHFINDERS, from_creation=True)
    assert guild_events(session) == [background]


def test_the_same_guild_from_creation_keeps_its_events(replayer: Replayer):
    """Joining the Druids again from creation (e.g. to change its joining choices)
    keeps the animal chosen."""
    session = Session.new(replayer, "Rowan", "Human", ["Priest"])
    session.set_cp_earned(300)
    session.join_guild(ANIMAL_DRUIDS, from_creation=True)
    session.add(BEAR)
    session.join_guild(ANIMAL_DRUIDS, from_creation=True)
    assert guild_events(session) == [BEAR]


def test_from_now_on_keeps_the_old_guilds_events(replayer: Replayer):
    """Leaving the Gladiators for the Pathfinders from now on keeps the Daily Power
    Armour set while a Gladiator (it applied then)."""
    session = Session.new(replayer, "Max", "Human", ["Warrior"])
    session.set_cp_earned(300)
    session.join_guild(GLADIATORS, from_creation=True)
    session.add(POWER_ARMOUR)
    session.join_guild(PATHFINDERS, from_creation=False)
    assert guild_events(session) == [POWER_ARMOUR]


def test_from_creation_keeps_only_the_new_guilds_events(replayer: Replayer):
    """A Druid who chose a bear, then a Gladiator (from now on) who set Daily Power
    Armour, becomes a Gladiator from creation: the armour stays, the bear goes."""
    session = Session.new(replayer, "Rowan", "Human", ["Priest"])
    session.set_cp_earned(300)
    session.join_guild(ANIMAL_DRUIDS, from_creation=True)
    session.add(BEAR)
    session.join_guild(GLADIATORS, from_creation=False)
    session.add(POWER_ARMOUR)
    session.join_guild(GLADIATORS, from_creation=True)
    assert guild_events(session) == [POWER_ARMOUR]


def test_a_groups_promotions_carry_over(replayer: Replayer):
    """A Guard promoted to Corporal, with an officer's style chosen, becomes a
    Warden from creation: both Defenders, so the promotion and the Defenders'
    choice stay; a Guards' own pick wouldn't (user, 2026-12-29)."""
    session = Session.new(replayer, "Max", "Human", ["Warrior"])
    session.set_cp_earned(300)
    session.join_guild(GUARDS, from_creation=True)
    promoted = Promoted(title="Corporal")
    style = MakeChoice(choice="defender_officer_style", option="Inspire")
    session.add(promoted, style, POWER_ARMOUR)  # the armour: not a Defenders' choice
    session.join_guild(WARDENS, from_creation=True)
    events = session.character.events
    assert promoted in events and style in events
    assert POWER_ARMOUR not in events
    session.join_guild(GLADIATORS, from_creation=True)  # not a Defender: they go
    assert promoted not in session.character.events


def test_a_skill_bought_in_a_guild_can_be_taken_as_its_free_skill(replayer: Replayer):
    """A Warden who bought an Armour Proficiency with CP (e.g. before the app
    offered it free), and has since left, can make it the Wardens' free skill in
    its place: no CP, undone like any change. Not a second one (the Wardens give
    one), nor a skill they don't give free: those are left as they were, saying
    why."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(300)
    session.join_guild(GuildJoining(guild="Wardens"), from_creation=True)
    chain, plate = armour_skill(SkillChain.CHAIN, 2), armour_skill(SkillChain.PLATE, 1)
    session.add(*chain, *plate, skill("Dagger Proficiency"), LeaveGuild())
    spent = session.replay.state.cp_spent
    assert session.take_free(1) is None
    assert session.character.events[1] == GrantFree(
        purchase=chain[0].purchase, source=FreeSource.GUILD
    )
    assert session.replay.results[1].cost == 0
    assert session.replay.state.cp_spent < spent
    for index in (3, 4):  # Plate Proficiency, Dagger Proficiency
        before = session.character
        refused = session.take_free(index)
        assert refused is not None and "Wardens gives no (more) free" in refused
        assert session.character is before

    session.undo()
    assert session.character.events[1] == chain[0]


def test_a_skill_granted_otherwise_can_be_taken_as_the_guilds(replayer: Replayer):
    """A skill granted free for another reason (as files made before the guild's
    free skills were offered record it) can be made the guild's free skill, so the
    guild's isn't offered again (only skills bought with CP could be)."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(300)
    session.join_guild(GuildJoining(guild="Wardens"), from_creation=True)
    chain = armour_skill(SkillChain.CHAIN, 1)[0].purchase
    session.add(GrantFree(purchase=chain, source=FreeSource.OTHER))
    assert history_rows(session.replay)[1].can_take_free
    assert session.take_free(1) is None
    assert session.character.events[1] == GrantFree(
        purchase=chain, source=FreeSource.GUILD
    )


def test_a_skill_isnt_taken_free_from_a_later_one(replayer: Replayer):
    """Taking an earlier bought skill free mustn't take the free skill a later one
    uses (e.g. the Wardens' one Armour Proficiency, already Plate's): it's refused,
    naming the skill that has it (it gave the event's index, which History doesn't
    show), and nothing changes."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(300)
    session.join_guild(GuildJoining(guild="Wardens"), from_creation=True)
    chain, plate = armour_skill(SkillChain.CHAIN, 1), armour_skill(SkillChain.PLATE, 1)
    session.add(*chain, GrantFree(purchase=plate[0].purchase, source=FreeSource.GUILD))
    before = session.character
    refused = session.take_free(1)
    assert refused == "Plate Proficiency (layer 1), later, is that free skill already"
    assert session.character is before
