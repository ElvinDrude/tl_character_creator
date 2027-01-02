"""What the window shows, worked out from a replay: the summary strip and the
findings. No Qt here.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence

from ..character import (
    AdjustFavour,
    Adjustment,
    Buy,
    ChangeReason,
    ChangeStat,
    Character,
    Created,
    EarnCP,
    Event,
    GainHeroAbility,
    GrantFree,
    ImproveCompanion,
    JoinGuild,
    LastingStat,
    LeaveGuild,
    MakeChoice,
    NameTitle,
    ReduceSurcharge,
    Replay,
    SpendCP,
    SpendFavour,
    SpendMP,
    character_stats,
)
from ..character.changes import is_undead_servant
from ..character.favour import boon_favour, describe_boon
from ..character.item_checks import item_findings
from ..character.state import purchase_name
from ..character.titles import guild_title, title_takes_name
from ..engine import CostEngine, Severity, StatPurchase
from ..rules.characters import rank_shown
from ..rules.companions import POINT_ABILITIES, CompanionAbility
from ..rules.frozen import FrozenModel
from ..rules.guilds import DEFENDERS, Guild
from ..rules.stats import Stat, ThresholdStat
from .guild_choices import choice_label, pick_text
from .session import can_take_free, guilds_after, is_joining_cp


class Summary(FrozenModel):
    """The summary strip: who the character is, and the headline numbers."""

    name: str
    race: str
    classes: list[str]
    guild: str | None
    """As the guild list shows it (`guild_label`, e.g. "Defender - Guards")."""
    guild_rank: int | None
    title: str | None = None
    """The guild title held (e.g. "Oak Druid", "High Pyromancer"), if any."""
    title_name: str | None = None
    """The name taken in it (a Druid's "Oak"), if any."""
    title_takes_name: bool = False
    """The guild title takes a name of the character's choosing (Druids)."""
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


class AdjustmentLine(FrozenModel):
    """A CP adjustment agreed with the Character Ref (R1), as Basics lists it."""

    cp: int
    counts_for_rank: bool
    """Towards Rank, or bonus CP to spend (R214)."""
    note: str | None
    index: int
    """Its event, to take it off."""
    applied: bool
    """Applied: not blocked (e.g. towards Rank, it took CP earned below 0: R253)."""

    @property
    def text(self) -> str:
        """The adjustment in words (e.g. "+7 CP, bonus (not towards Rank)")."""
        kind = "towards Rank" if self.counts_for_rank else "bonus (not towards Rank)"
        return f"{self.cp:+d} CP, {kind}" + ("" if self.applied else ", not applied")


def adjustment_lines(replay: Replay) -> list[AdjustmentLine]:
    """The character's CP adjustments, in timeline order."""
    return [
        AdjustmentLine(
            cp=event.cp,
            counts_for_rank=event.counts_for_rank,
            note=event.note,
            index=result.index,
            applied=not result.blocked,
        )
        for result in replay.results
        if isinstance(event := result.event, Adjustment)
    ]


def capitalised(text: str) -> str:
    """Text with its first letter a capital, the rest as it is (`str.capitalize`
    lowered the rest: "Death threshold")."""
    return text[:1].upper() + text[1:]


REASON_NAMES = {
    ChangeReason.RESURRECTION: "resurrection",
    ChangeReason.TALISMAN: "Talisman / Holy Symbol",
    ChangeReason.SOUL_RIP: "Soul Rip",
    ChangeReason.SOUL_STEAL: "Soul Steal",
    ChangeReason.UNDEAD_SERVANT: "Summon Undead Servant",
    ChangeReason.OTHER: "other",
}
"""Why a lasting change happened, in words."""

LASTING_STAT_NAMES: dict[LastingStat, str] = {
    Stat.DEATH_THRESHOLD: "Death Threshold",
    Stat.LIFE: "maximum Life",
}
"""The stats a lasting change can be to, in words."""


class ChangeLine(FrozenModel):
    """A lasting change to Death Threshold or maximum Life, as Basics lists it."""

    stat: LastingStat
    amount: int
    reason: ChangeReason
    note: str | None
    index: int | None
    """Its event, to take it off (None: it goes with a purchase, e.g. Summon Undead
    Servant's Life, taken when it's bought)."""
    servants: list[int]
    """For a Summon Undead Servant line, the levels whose payment it switches: its
    level (Life), or every level of its lot paid in Death Threshold (R255); empty
    for anything else."""

    @property
    def text(self) -> str:
        """The change in words (e.g. "Death Threshold -1 (resurrection)")."""
        return change_text(self.stat, self.amount, self.reason)


def change_text(stat: LastingStat, amount: int, reason: ChangeReason) -> str:
    """A lasting change in words, as Basics and History say it (e.g. "Maximum Life -3
    (Summon Undead Servant)")."""
    name = capitalised(LASTING_STAT_NAMES[stat])
    return f"{name} {amount:+d} ({REASON_NAMES[reason]})"


def change_lines(replay: Replay) -> list[ChangeLine]:
    """The character's lasting changes, in timeline order: those recorded (which
    can be taken off), and those a purchase made (e.g. an Undead Servant's Life)."""
    lines: list[ChangeLine] = []
    for change in replay.state.stat_changes:
        event = replay.results[change.index].event
        recorded = isinstance(event, ChangeStat)
        paid = _servant_payment(event)
        servants = (
            []
            if paid is None
            else _lot_paid_in_threshold(replay, change.index)
            if paid
            else [change.index]
        )
        lines.append(
            ChangeLine(
                stat=change.stat,
                amount=change.amount,
                reason=change.reason,
                note=event.note if recorded else None,
                index=change.index if recorded else None,
                servants=servants,
            )
        )

    return lines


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
        title=guild_title(state, engine),
        title_name=state.guild.title_name if state.guild else None,
        title_takes_name=title_takes_name(state, engine),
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
    places = state.inventory_places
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
                message="\n".join(dict.fromkeys(messages)),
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
            _not_needed(check, item.label(), [], places[place])
            for check in item.approved
            if check not in warned
        ]

    return to_look_at, approved


def _not_needed(
    check: str, title: str, indexes: list[int], item: int | None = None
) -> FindingRow:
    """An approval no warning needs now (e.g. an overspend approved, then CP
    raised), to withdraw: on events (`indexes`), or on inventory item `item`."""
    return FindingRow(
        severity=Severity.WARNING,
        message=f"No {check.replace('_', ' ')} warning now",
        indexes=indexes,
        event_title=title,
        check=check,
        approved=True,
        needed=False,
        item=item,
    )


def approvals(replay: Replay) -> list[FindingRow]:
    """The warnings approved on their events, in timeline order, and after each
    event's, any approval it carries that no warning needs now."""
    titles = _titles(replay)
    by_event: dict[int, list[FindingRow]] = {}
    for row in _rows(replay, approved=True, titles=titles):
        by_event.setdefault(row.index, []).append(row)

    rows: list[FindingRow] = []
    for result in replay.results:
        answered = by_event.get(result.index, [])
        rows += answered
        rows += [
            _not_needed(str(check), titles[result.index], [result.index])
            for check in result.event.approved
            if str(check) not in {row.check for row in answered}
        ]

    return _by_run(rows, replay, titles)


def _by_run(
    rows: list[FindingRow], replay: Replay, titles: list[str] | None = None
) -> list[FindingRow]:
    """Findings merged across a run of stat points (as the History tab merges
    them): one row per check for the run, on all its events, with the last
    event's message and the run's title. Other rows are left as they are
    (`titles`: the events', if worked out already)."""
    runs = {i: row for row in history_rows(replay, titles) for i in row.indexes}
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


def _rows(
    replay: Replay, approved: bool, titles: list[str] | None = None
) -> list[FindingRow]:
    """The findings (approved ones, or the rest), a row per event and check, in
    timeline order (`titles`: the events', if worked out already)."""
    rows: list[FindingRow] = []
    titles = titles if titles is not None else _titles(replay)
    for result in replay.results:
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
    one after another with the same note (e.g. 12 points of Mana), which would
    otherwise take a row each."""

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
    """A skill bought with CP, or granted free for another reason, which may be one
    of its guild's free skills (`Session.take_free` checks)."""
    can_agree_cost: bool = False
    """A purchase bought with CP and priced (not refunded by a rules change, nor of
    an unknown name), which may be at a cost agreed with the Character Ref
    (`Buy.cost_override`, R1); a run of points offers its last."""
    servant_paid_in_threshold: bool | None
    """For a Summon Undead Servant level, whether its Life is paid in Death
    Threshold (R131, R254); None for anything else."""
    can_note: bool = True
    """Its note can be changed: not the Guild Rank's CP earned since joining, which
    their note tells apart (`Session.set_note`)."""


def counts_text(counts: Mapping[Severity, int]) -> str:
    """Findings counted by severity, most serious first (e.g. "2 blocks, 1
    warning"); empty for none."""
    return ", ".join(
        f"{counts[s]} {s.value}{'s' if counts[s] != 1 else ''}"
        for s in Severity
        if counts.get(s)
    )


def history_rows(replay: Replay, titles: list[str] | None = None) -> list[HistoryRow]:
    """The timeline as the History tab shows it: a row per event, except that
    points of the same stat bought one after another with the same note share a
    row (`titles`: the events', if worked out already)."""
    titles = titles if titles is not None else _titles(replay)
    priced = {owned.index for owned in replay.state.owned}
    """The events whose purchase the replay priced and owns (not refunded by a
    rules change, nor of an unknown name: an agreed cost wouldn't apply)."""
    rows: list[HistoryRow] = []
    spent = 0
    for result in replay.results:
        spent += result.cost
        counts = Counter(f.severity for f in result.findings if not f.approved)
        stat = _stat_bought(result.event)
        last = rows[-1] if rows else None
        if (
            stat is not None
            and last is not None
            and _row_stat(last, replay) == stat
            and last.note == result.event.note  # a run hides no note
        ):
            points = len(last.indexes) + 1
            rows[-1] = last.model_copy(
                update={
                    "indexes": [*last.indexes, result.index],
                    "title": f"Bought {points} {stat.value} points",
                    "cost": last.cost + result.cost,
                    "spent": spent,
                    "counts": dict(Counter(last.counts) + counts),
                    "can_agree_cost": result.index in priced,  # (its last point)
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
                can_take_free=can_take_free(result.event)
                and (result.cost > 0 or _free_or_agreed(result.event)),
                can_note=not is_joining_cp(result.event),
                can_agree_cost=isinstance(result.event, Buy) and result.index in priced,
                servant_paid_in_threshold=_servant_payment(result.event),
            )
        )

    return rows


def _stat_bought(event: Event) -> ThresholdStat | None:
    """The stat a point of which the event buys, if it buys one (at the rules'
    price: a point at an agreed cost has a row of its own, not hidden in a run)."""
    if (
        isinstance(event, Buy)
        and isinstance(event.purchase, StatPurchase)
        and event.cost_override is None
    ):
        return event.purchase.stat

    return None


def _lot_paid_in_threshold(replay: Replay, index: int) -> list[int]:
    """The Summon Undead Servant levels bought at once with level `index` (the run
    of levels one after another around it: R254) paid in Death Threshold."""
    events = [result.event for result in replay.results]
    first, last = index, index
    while first > 0 and _servant_payment(events[first - 1]) is not None:
        first -= 1

    while last + 1 < len(events) and _servant_payment(events[last + 1]) is not None:
        last += 1

    return [at for at in range(first, last + 1) if _servant_payment(events[at])]


def _servant_payment(event: Event) -> bool | None:
    """Whether a Summon Undead Servant level is paid in Death Threshold (None: not
    one)."""
    if isinstance(event, Buy) and is_undead_servant(event.purchase):
        return event.sacrifice_death_threshold

    return None


def _free_or_agreed(event: Event) -> bool:
    """A free skill, or one bought at an agreed cost (e.g. 0 CP): either may still
    be taken as the guild's free skill, whatever it cost."""
    return isinstance(event, GrantFree) or (
        isinstance(event, Buy) and event.cost_override is not None
    )


def _row_stat(row: HistoryRow, replay: Replay) -> ThresholdStat | None:
    """The stat a row's points are of, if it's a row of stat points."""
    return _stat_bought(replay.results[row.indexes[-1]].event)


def _improvement(event: ImproveCompanion) -> str:
    """What a companion improvement bought (e.g. "3 Life Points", "Willpower 2",
    "a level 0 spell slot")."""
    if event.ability in POINT_ABILITIES:
        return f"{event.level} {event.ability}"

    if event.ability is CompanionAbility.SPELLS:
        return f"a level {event.level} spell slot"

    return f"{event.ability} {event.level}"


def event_titles(events: Sequence[Event]) -> list[str]:
    """Each event's title (`event_title`), a leaving naming the guild it leaves: the
    last one joined, which the event itself doesn't record."""
    before = [None, *guilds_after(events)]  # the guild just before each event
    return [
        f"Left the {before[n]}"
        if isinstance(event, LeaveGuild) and before[n]
        else event_title(event)
        for n, event in enumerate(events)
    ]


def event_title(event: Event) -> str:
    """A short description of an event (e.g. "Bought Staff Specialisation")."""
    match event:
        case Created():
            guild = f", in the {event.joins.guild}" if event.joins else ""
            return f"Created: {event.race} {' / '.join(event.classes)}{guild}"
        case Buy():
            agreed = " (agreed cost)" if event.cost_override is not None else ""
            paid = (
                " (paid in Death Threshold)" if event.sacrifice_death_threshold else ""
            )
            return f"Bought {purchase_name(event.purchase)}{agreed}{paid}"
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
        case MakeChoice():  # as Basics lists it (e.g. "Chose Weapon chain: Staff")
            return f"Chose {choice_label(event.choice)}: {pick_text(event)}"
        case ImproveCompanion():
            return f"Improved the companion: {_improvement(event)}"
        case NameTitle():
            return f"Took the name {event.name} in the title"
        case AdjustFavour():
            given = "Given" if event.amount > 0 else "Withheld"
            return f"{given} {abs(event.amount)} Kingdom Favour"
        case SpendFavour():
            spent = boon_favour(event.boon)
            return f"Spent {spent} Kingdom Favour: {describe_boon(event.boon)}"
        case GainHeroAbility():
            return f"Granted Hero Ability: {event.ability.name}"
        case ChangeStat():
            return change_text(event.stat, event.amount, event.reason)
        case ReduceSurcharge():
            at = f" (Guild Rank {event.guild_rank})" if event.guild_rank else ""
            return f"Reduced the {event.casting_list} surcharge{at}"
        case _:
            return event.type.replace("_", " ").capitalize()
