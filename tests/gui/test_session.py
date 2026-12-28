"""Editing a character: events added and removed, undo and redo, saving and opening."""

from pathlib import Path

import pytest

from tests.helpers import skill, weapon_skill
from tl_character_creator.character import CharacterCheck, EarnCP, Replayer
from tl_character_creator.engine import Check
from tl_character_creator.gui.session import Session, check_named
from tl_character_creator.gui.view import findings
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


def test_renaming_can_be_undone(replayer: Replayer):
    """A new name is a change like any other."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.rename("Robin")
    assert session.character.name == "Robin"
    session.undo()
    assert session.character.name == "Wren"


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
    session.approve(2, "not_enough_cp")
    assert session.character.events[2].approved == ["not_enough_cp"]
    assert not any(f.check == "not_enough_cp" for f in findings(session.replay))
    path = tmp_path / "wren.yaml"
    session.save(path)
    assert Session.open(replayer, path).character.events[2].approved == [
        "not_enough_cp"
    ]
    session.withdraw(2, "not_enough_cp")
    assert session.character.events[2].approved == []
    session.undo()
    assert session.character.events[2].approved == ["not_enough_cp"]


def test_a_check_is_named_by_its_value():
    """Findings name their check by value: an engine check or the timeline's own."""
    assert check_named("request") is Check.REQUEST
    assert check_named("not_enough_cp") is CharacterCheck.NOT_ENOUGH_CP
    with pytest.raises(ValueError, match="nonsense"):
        check_named("nonsense")
