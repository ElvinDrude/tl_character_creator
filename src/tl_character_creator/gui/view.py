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
    """The findings of one check on one event: an approval is saved per event and
    check, so they are approved (and withdrawn) together."""

    severity: Severity
    message: str
    """Their messages, one per line."""
    index: int
    """The index in the timeline of the event it's on (as `EventResult.index`)."""
    event_title: str
    check: str
    approved: bool = False
    """A warning approved on its event."""
    needed: bool = True
    """Whether the approval answers a warning the replay still gives (an approval
    left on an event after its warning went away isn't, e.g. an overspend approved
    before CP earned were raised)."""


def findings(replay: Replay) -> list[FindingRow]:
    """Every finding still to look at, most serious first (then in timeline order):
    blocks, warnings not yet approved, and notes."""
    rows = _rows(replay, approved=False)
    order = list(Severity)  # most serious first
    return sorted(rows, key=lambda r: (order.index(r.severity), r.index))


def approvals(replay: Replay) -> list[FindingRow]:
    """The warnings approved on their events, in timeline order, and after each
    event's, any approval it carries that no warning needs now."""
    rows: list[FindingRow] = []
    for result in replay.results:
        answered = _rows(replay, approved=True, only=result.index)
        rows += answered
        rows += [
            FindingRow(
                severity=Severity.WARNING,
                message=f"No {str(check).replace('_', ' ')} warning now",
                index=result.index,
                event_title=event_title(result.event),
                check=str(check),
                approved=True,
                needed=False,
            )
            for check in result.event.approved
            if str(check) not in {row.check for row in answered}
        ]

    return rows


def _rows(replay: Replay, approved: bool, only: int | None = None) -> list[FindingRow]:
    """The findings (approved ones, or the rest), a row per event and check, in
    timeline order (of event `only`, if given)."""
    rows: list[FindingRow] = []
    for result in replay.results:
        if only is not None and result.index != only:
            continue

        grouped: dict[tuple[str, Severity], list[str]] = {}
        for f in result.findings:
            if f.approved == approved:
                grouped.setdefault((f.check, f.severity), []).append(f.message)

        rows += [
            FindingRow(
                severity=severity,
                message="\n".join(dict.fromkeys(messages)),
                index=result.index,
                event_title=event_title(result.event),
                check=check,
                approved=approved,
            )
            for (check, severity), messages in grouped.items()
        ]

    return rows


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
