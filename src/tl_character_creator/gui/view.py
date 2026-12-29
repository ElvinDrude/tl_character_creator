"""What the window shows, worked out from a replay: the summary strip and the
findings. No Qt here.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

from ..character import (
    Adjustment,
    Buy,
    Character,
    Created,
    EarnCP,
    Event,
    GrantFree,
    JoinGuild,
    LeaveGuild,
    MakeChoice,
    Replay,
    SpendCP,
    SpendMP,
    character_stats,
)
from ..character.item_checks import item_findings
from ..character.state import purchase_name
from ..engine import CostEngine, Severity, SkillPurchase, StatPurchase
from ..rules.characters import rank_shown
from ..rules.frozen import FrozenModel
from ..rules.guilds import DEFENDERS, Guild
from ..rules.stats import ThresholdStat
from .sheet_view import state_places


class Summary(FrozenModel):
    """The summary strip: who the character is, and the headline numbers."""

    name: str
    race: str
    classes: list[str]
    guild: str | None
    """As the guild list shows it (`guild_label`, e.g. "Defender - Guards")."""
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


def guild_label(guild: Guild) -> str:
    """A guild as the window shows it: a Defender branch with its group (e.g.
    "Defender - Guards"), any other by its name."""
    if guild.group == DEFENDERS:
        return f"Defender - {guild.name}"

    return guild.name


def summary(name: str, replay: Replay, engine: CostEngine) -> Summary:
    """The summary strip for a replayed character."""
    state = replay.state
    stats = character_stats(state, engine)
    return Summary(
        name=name,
        race=state.race,
        classes=list(state.classes),
        guild=guild_label(engine.dataset.guild(state.guild.guild))
        if state.guild
        else None,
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
    """Their messages, one per line (for a run of stat points, the last point's)."""
    indexes: list[int]
    """The indexes in the timeline of the events it's on (as `EventResult.index`):
    one event, or a run of stat points (as the History tab merges them), whose
    findings of one check are one row."""
    event_title: str
    check: str
    approved: bool = False
    """A warning approved on its event."""
    needed: bool = True
    """Whether the approval answers a warning the replay still gives (an approval
    left on an event after its warning went away isn't, e.g. an overspend approved
    before CP earned were raised)."""
    item: int | None = None
    """For findings about an inventory item rather than events (`indexes` is then
    empty): the item's place in the inventory as saved. None: about events."""

    @property
    def index(self) -> int:
        """The (first) event it's on."""
        return self.indexes[0]


def _titles(replay: Replay) -> list[str]:
    """The titles of a replay's events, by index."""
    return event_titles([result.event for result in replay.results])


def findings(replay: Replay) -> list[FindingRow]:
    """Every finding still to look at, most serious first (then in timeline order):
    blocks, warnings not yet approved, and notes."""
    rows = _by_run(_rows(replay, approved=False), replay)
    order = list(Severity)  # most serious first
    return sorted(rows, key=lambda r: (order.index(r.severity), r.index))


def with_items(rows: list[FindingRow], items: list[FindingRow]) -> list[FindingRow]:
    """Findings about events (`findings`) and about items, most serious first: an
    item's after the events' of the same severity."""
    order = list(Severity)
    return sorted([*rows, *items], key=lambda r: order.index(r.severity))


def item_rows(
    character: Character, replay: Replay, engine: CostEngine
) -> tuple[list[FindingRow], list[FindingRow]]:
    """The findings about the inventory's items (`item_checks`), a row per item and
    check, in the inventory's order: those still to look at (warnings not approved,
    and notes), and the approved warnings, each item's followed by any approval it
    carries that no warning needs now."""
    state = replay.state
    places = state_places(character, engine)
    found = item_findings(state, engine)
    to_look_at: list[FindingRow] = []
    approved: list[FindingRow] = []
    for place, item in enumerate(state.inventory):
        grouped: dict[tuple[str, Severity, bool], list[str]] = {}
        for f in found:
            if f.place == place:
                grouped.setdefault((f.check, f.severity, f.approved), []).append(
                    f.message
                )

        rows = [
            FindingRow(
                severity=severity,
                message="\n".join(messages),
                indexes=[],
                event_title=item.label(),
                check=check,
                approved=is_approved,
                item=places[place],
            )
            for (check, severity, is_approved), messages in grouped.items()
        ]
        to_look_at += [r for r in rows if not r.approved]
        approved += [r for r in rows if r.approved]
        warned = {
            check for check, severity, _ in grouped if severity is Severity.WARNING
        }
        approved += [
            FindingRow(
                severity=Severity.WARNING,
                message=f"No {check.replace('_', ' ')} warning now",
                indexes=[],
                event_title=item.label(),
                check=str(check),
                approved=True,
                needed=False,
                item=places[place],
            )
            for check in item.approved
            if check not in warned
        ]

    return to_look_at, approved


def approvals(replay: Replay) -> list[FindingRow]:
    """The warnings approved on their events, in timeline order, and after each
    event's, any approval it carries that no warning needs now."""
    rows: list[FindingRow] = []
    titles = _titles(replay)
    for result in replay.results:
        answered = _rows(replay, approved=True, only=result.index)
        rows += answered
        rows += [
            FindingRow(
                severity=Severity.WARNING,
                message=f"No {str(check).replace('_', ' ')} warning now",
                indexes=[result.index],
                event_title=titles[result.index],
                check=str(check),
                approved=True,
                needed=False,
            )
            for check in result.event.approved
            if str(check) not in {row.check for row in answered}
        ]

    return _by_run(rows, replay)


def _by_run(rows: list[FindingRow], replay: Replay) -> list[FindingRow]:
    """Findings merged across a run of stat points (as the History tab merges
    them): one row per check for the run, on all its events, with the last
    event's message and the run's title. Other rows are left as they are."""
    runs = {i: row for row in history_rows(replay) for i in row.indexes}
    merged: dict[tuple[object, ...], FindingRow] = {}
    for row in rows:
        run = runs[row.index]
        key = (run.indexes[0], row.check, row.severity, row.approved, row.needed)
        known = merged.get(key)
        if known is None or len(run.indexes) == 1:
            merged[key if len(run.indexes) > 1 else (*key, row.index)] = row
            continue

        merged[key] = known.model_copy(
            update={
                "indexes": [*known.indexes, row.index],
                "message": row.message,
                "event_title": run.title,
            }
        )

    return list(merged.values())


def _rows(replay: Replay, approved: bool, only: int | None = None) -> list[FindingRow]:
    """The findings (approved ones, or the rest), a row per event and check, in
    timeline order (of event `only`, if given)."""
    rows: list[FindingRow] = []
    titles = _titles(replay)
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
                indexes=[result.index],
                event_title=titles[result.index],
                check=check,
                approved=approved,
            )
            for (check, severity), messages in grouped.items()
        ]

    return rows


class HistoryRow(FrozenModel):
    """A row of the History tab: one event, or a run of points of one stat bought
    one after another (e.g. 12 points of Mana), which would otherwise take a row
    each."""

    indexes: list[int]
    """The events' indexes in the timeline, in order."""
    title: str
    cost: int
    """CP spent by the row's events."""
    spent: int
    """CP spent up to and including the row."""
    counts: dict[Severity, int]
    """Findings not yet approved, by severity."""
    note: str | None = None
    can_take_free: bool = False
    """A skill bought with CP, which may be one of its guild's free skills (`Session.
    take_free` checks)."""


def history_rows(replay: Replay) -> list[HistoryRow]:
    """The timeline as the History tab shows it: a row per event, except that
    points of the same stat bought one after another share a row."""
    titles = _titles(replay)
    rows: list[HistoryRow] = []
    spent = 0
    for result in replay.results:
        spent += result.cost
        counts = Counter(f.severity for f in result.findings if not f.approved)
        stat = _stat_bought(result.event)
        last = rows[-1] if rows else None
        if stat is not None and last is not None and _row_stat(last, replay) == stat:
            points = len(last.indexes) + 1
            rows[-1] = last.model_copy(
                update={
                    "indexes": [*last.indexes, result.index],
                    "title": f"Bought {points} {stat.value} points",
                    "cost": last.cost + result.cost,
                    "spent": spent,
                    "counts": dict(Counter(last.counts) + counts),
                }
            )
            continue

        rows.append(
            HistoryRow(
                indexes=[result.index],
                title=titles[result.index],
                cost=result.cost,
                spent=spent,
                counts=dict(counts),
                note=result.event.note,
                can_take_free=isinstance(result.event, Buy)
                and isinstance(result.event.purchase, SkillPurchase)
                and result.cost > 0,
            )
        )

    return rows


def _stat_bought(event: Event) -> ThresholdStat | None:
    """The stat a point of which the event buys, if it buys one."""
    if isinstance(event, Buy) and isinstance(event.purchase, StatPurchase):
        return event.purchase.stat

    return None


def _row_stat(row: HistoryRow, replay: Replay) -> ThresholdStat | None:
    """The stat a row's points are of, if it's a row of stat points."""
    return _stat_bought(replay.results[row.indexes[-1]].event)


def event_titles(events: Sequence[Event]) -> list[str]:
    """Each event's title (`event_title`), a leaving naming the guild it leaves: the
    last one joined, which the event itself doesn't record."""
    titles: list[str] = []
    guild: str | None = None
    for event in events:
        title = event_title(event)
        if isinstance(event, Created):
            guild = event.joins.guild if event.joins else None
        elif isinstance(event, JoinGuild):
            guild = event.guild
        elif isinstance(event, LeaveGuild):
            title = f"Left the {guild}" if guild else title
            guild = None

        titles.append(title)

    return titles


def event_title(event: Event) -> str:
    """A short description of an event (e.g. "Bought Staff Specialisation")."""
    match event:
        case Created():
            guild = f", in the {event.joins.guild}" if event.joins else ""
            return f"Created: {event.race} {' / '.join(event.classes)}{guild}"
        case Buy():
            return f"Bought {purchase_name(event.purchase)}"
        case GrantFree():
            return f"Given {purchase_name(event.purchase)} ({event.source})"
        case JoinGuild():
            return f"Joined the {event.guild}"
        case LeaveGuild():
            return "Left the guild"  # `event_titles` names it
        case EarnCP():
            return f"Earned {event.cp} CP"
        case SpendMP():
            return f"Spent {event.mp} MP"
        case SpendCP():
            return f"Spent {event.cp} CP" + (f": {event.note}" if event.note else "")
        case Adjustment():
            return f"Adjustment: {event.cp:+d} CP"
        case MakeChoice():
            picked = event.option or ""
            return f"Chose {event.choice.replace('_', ' ')}: {picked}".rstrip(": ")
        case _:
            return event.type.replace("_", " ").capitalize()
