"""Joining and leaving guilds: a non-starting character's Ranks with no guild or proof
test, guilds that can't be left, and choices made on first joining."""

import pytest

from tl_character_creator.character import (
    Character,
    CharacterCheck,
    Created,
    EarnCP,
    Event,
    JoinGuild,
    LeaveGuild,
    Replay,
    Replayer,
)
from tl_character_creator.engine import CostEngine, Severity
from tl_character_creator.rules import DataSet, load_curation
from tl_character_creator.rules.guilds import JoiningKind


@pytest.fixture(scope="module")
def replayer(data: DataSet) -> Replayer:
    return Replayer(data, CostEngine(data, load_curation()))


def play(replayer: Replayer, *events: Event) -> Replay:
    """Replay a timeline."""
    return replayer.replay(Character(name="Test", events=list(events)))


def joining(replay: Replay, index: int) -> list[str]:
    """One event's joining warnings' messages."""
    return [
        f.message
        for f in replay.results[index].findings
        if f.check == CharacterCheck.JOINING and f.severity is Severity.WARNING
    ]


def blocks(replay: Replay, index: int) -> list[str]:
    """One event's blocks, by check."""
    return [
        f.check for f in replay.results[index].findings if f.severity is Severity.BLOCK
    ]


HUMAN = Created(race="Human", classes=["Warrior"])  # Rank 2


def test_every_guilds_joining_field_is_read(data: DataSet) -> None:
    """Each Joining field fits one of the known forms; Bladesingers (and the
    proscribed Brethren / Dark Blades) can't be left."""
    rules = {g.name: g.joining_rule() for g in data.guilds}
    assert rules["Towers"].kind is JoiningKind.OPEN
    assert rules["Guards"].kind is JoiningKind.OPEN
    assert (rules["Temple of Life"].kind, rules["Temple of Life"].no_guild_ranks) == (
        JoiningKind.NO_GUILD,
        5,
    )
    for guild in ("Humacti", "Bounty Hunters", "Demon Hunters", "Artificers"):
        assert rules[guild].kind is JoiningKind.PROOF, guild

    assert all(rules[g].starting for g in ("Towers", "Paladins", "Humacti"))
    assert not rules["Brethren"].starting
    cannot_leave = {g.name for g in data.guilds if not g.can_leave}
    assert cannot_leave == {"Bladesingers", "Brethren", "Dark Blades"}


def test_a_starting_character_joins_immediately(replayer: Replayer) -> None:
    """R140: before any CP are earned, the character is a starting character."""
    starting = play(replayer, HUMAN, JoinGuild(guild="Paladins"))
    assert joining(starting, 1) == []
    later = play(replayer, HUMAN, EarnCP(cp=10), JoinGuild(guild="Paladins"))
    assert len(joining(later, 2)) == 1


def test_ranks_with_no_guild_are_counted_before_joining(replayer: Replayer) -> None:
    """R141 / R142: a warning to approve, counting the Ranks since leaving the last
    guild (or all of them, if the character never had one)."""
    never = play(replayer, HUMAN, EarnCP(cp=30), JoinGuild(guild="Temple of Life"))
    assert "(5 in all)" in joining(never, 2)[0]
    replay = play(
        replayer,
        HUMAN,
        JoinGuild(guild="Guards"),
        EarnCP(cp=50),  # Rank 7
        LeaveGuild(),
        EarnCP(cp=30),  # Rank 10
        JoinGuild(guild="Temple of Life", approved=["joining"]),
    )
    [message] = joining(replay, 5)
    assert "(3 since leaving Guards)" in message
    assert replay.unapproved == []


def test_proof_tests_and_open_guilds(replayer: Replayer) -> None:
    """R143: Humacti "must prove their worth"; Towers are open to all who qualify."""
    humacti = play(replayer, HUMAN, EarnCP(cp=10), JoinGuild(guild="Humacti"))
    assert "proof test" in joining(humacti, 2)[0]
    gladiators = play(replayer, HUMAN, EarnCP(cp=10), JoinGuild(guild="Gladiators"))
    assert joining(gladiators, 2) == []


def test_bladesingers_cannot_leave(replayer: Replayer) -> None:
    """87: "The only way to leave the Bladesingers is by permanent death": leaving, or
    joining another guild, is blocked."""
    bladesinger = Created(race="Elf", classes=["Warrior"], guild="Bladesingers")
    leaving = (CharacterCheck.LEAVING, Severity.BLOCK)

    def checks(replay: Replay, index: int) -> list[tuple[str, Severity]]:
        """One event's findings as (check, severity) pairs."""
        return [(f.check, f.severity) for f in replay.results[index].findings]

    assert leaving in checks(play(replayer, bladesinger, LeaveGuild()), 1)
    other = play(replayer, bladesinger, JoinGuild(guild="Guards"))
    assert leaving in checks(other, 1)


def test_the_wardens_choice_is_kept_from_first_joining(replayer: Replayer) -> None:
    """518: "The choice is made when the character first joins the Wardens and cannot
    be changed afterwards": carried over on rejoining, a change blocked."""
    weapon = {"warden_weapon_chain": ["2H Weapon"]}
    first = {**weapon, "warden_casting_bonus": ["Mage defensive"]}
    mage = Created(race="Human", classes=["Mage"], guild="Wardens", guild_choices=first)
    rejoined = play(
        replayer, mage, LeaveGuild(), JoinGuild(guild="Wardens", choices=weapon)
    )
    guild = rejoined.state.guild
    assert guild is not None
    assert guild.choices["warden_casting_bonus"] == ["Mage defensive"]
    changed = {**weapon, "warden_casting_bonus": ["Mage weapon enhancing"]}
    refused = play(
        replayer, mage, LeaveGuild(), JoinGuild(guild="Wardens", choices=changed)
    )
    assert any(
        f.check == CharacterCheck.GUILD and f.severity is Severity.BLOCK
        for f in refused.results[2].findings
    )


def test_a_refused_membership_is_blocked_not_kept(replayer: Replayer) -> None:
    """Nothing can be priced with a membership the cost engine refuses: an unknown
    guild isn't joined, and an unknown subtype or choice is dropped (the guild is
    kept). Either is a block, and the replay goes on."""
    unknown = play(replayer, HUMAN, JoinGuild(guild="Nope"))
    assert unknown.state.guild is None
    assert blocks(unknown, 1) == [CharacterCheck.GUILD]
    created = play(replayer, HUMAN.model_copy(update={"guild": "Nope"}))
    assert created.state.guild is None
    assert blocks(created, 0) == [CharacterCheck.GUILD]
    subtype = play(replayer, HUMAN, JoinGuild(guild="Guards", subtype="Nope"))
    assert subtype.state.guild is not None
    assert (subtype.state.guild.guild, subtype.state.guild.subtype) == ("Guards", None)
    assert blocks(subtype, 1) == [CharacterCheck.GUILD]
    choice = play(replayer, HUMAN, JoinGuild(guild="Wardens", choices={"nope": ["x"]}))
    assert choice.state.guild is not None
    assert choice.state.guild.choices == {}
    assert blocks(choice, 1) == [CharacterCheck.GUILD]
