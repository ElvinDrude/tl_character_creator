"""What the window shows, worked out from a replay: the summary strip and the
findings. No Qt here.
"""

from __future__ import annotations

from ..character import (
    Buy,
    Created,
    Event,
    GrantFree,
    JoinGuild,
    Replay,
    character_stats,
)
from ..character.state import purchase_name
from ..engine import CostEngine, Severity
from ..rules.characters import rank_shown
from ..rules.frozen import FrozenModel


class Summary(FrozenModel):
    """The summary strip: who the character is, and the headline numbers."""

    name: str
    race: str
    classes: list[str]
    guild: str | None
    guild_rank: int | None
    rank: int
    rank_shown: float
    """With its decimal place (e.g. 43.6)."""
    cp_spent: int
    cp_earned: int
    cp_bonus: int
    cp_left: int
    """CP left to spend (negative: overspent)."""
    stats: list[tuple[str, int]]
    """Life, Mana, Standing, Death Threshold, Willpower, Toughness, Dexterity."""


def summary(name: str, replay: Replay, engine: CostEngine) -> Summary:
    """The summary strip for a replayed character."""
    state = replay.state
    stats = character_stats(state, engine)
    return Summary(
        name=name,
        race=state.race,
        classes=list(state.classes),
        guild=state.guild.guild if state.guild else None,
        guild_rank=state.guild_rank,
        rank=state.rank,
        rank_shown=rank_shown(state.cp_total),
        cp_spent=state.cp_spent,
        cp_earned=state.cp_total,
        cp_bonus=state.cp_bonus,
        cp_left=state.cp_available,
        stats=[
            ("Life", stats.life),
            ("Mana", stats.mana),
            ("Standing", stats.standing),
            ("Death Threshold", stats.death_threshold),
            ("Willpower", stats.willpower),
            ("Toughness", stats.toughness),
            ("Dexterity", stats.dexterity),
        ],
    )


class FindingRow(FrozenModel):
    """One finding, with the event it's on."""

    severity: Severity
    message: str
    index: int
    """The index in the timeline of the event it's on (as `EventResult.index`)."""
    event_title: str
    check: str


def findings(replay: Replay) -> list[FindingRow]:
    """Every finding still to look at, most serious first (then in timeline order):
    blocks, warnings not yet approved, and notes."""
    rows = [
        FindingRow(
            severity=f.severity,
            message=f.message,
            index=result.index,
            event_title=event_title(result.event),
            check=f.check,
        )
        for result in replay.results
        for f in result.findings
        if not f.approved
    ]
    order = list(Severity)  # most serious first
    return sorted(rows, key=lambda r: (order.index(r.severity), r.index))


def event_title(event: Event) -> str:
    """A short description of an event (e.g. "Bought Staff Specialisation")."""
    match event:
        case Created():
            return f"Created: {event.race} {' / '.join(event.classes)}"
        case Buy():
            return f"Bought {purchase_name(event.purchase)}"
        case GrantFree():
            return f"Given {purchase_name(event.purchase)} ({event.source})"
        case JoinGuild():
            return f"Joined {event.guild}"
        case _:
            return event.type.replace("_", " ").capitalize()
