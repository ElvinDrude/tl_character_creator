"""Replaying a character's timeline: CP and Rank, prices, findings, school order.

Each event is applied in order to a `CharacterState`. A purchase is priced and checked
with the state as it stood just before it (Rank, CP already spent, guild and Guild
Rank, school / Path / Sect order), then added. Breaking a hard rule doesn't stop the
replay: the event is still applied and the result carries a block, so a saved record is
never silently changed (user ruling). Warnings can be approved on the event.

Each event has a handler with one shape, `(event, index, state, engine) -> findings`;
the CP an event spent is the change in CP spent it made (negative: a refund). The
handlers live by topic:

- here: creation, CP and MP (Rank = total CP / 10, rounded down; adjustments count
  only if they say so; MP convert at the rate for the Rank at the time, point by
  point, so a spend can cross a band);
- `purchases`: buying, with `prerequisites`, the school order (`schools`) and the
  Path (`paths`);
- `guilds`: joining, leaving and guild choices; `schools`: surcharge reductions and a
  Witch Doctor's change of school; `paths`: a change of Path;
- `favour`: Kingdom Favour's boons; `heroes`: Hero Abilities and Spiritual
  Influences; `changes`: lasting changes and removals; `companions`: Barbarian
  companions; `ranks` and `titles`: guild ranks and titles; `created`: created
  castings.

Guild requirements, school balance, Principle alternation and free-skill
entitlements: see `checks`. The character sheet's numbers: see `stats`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import assert_never

from pydantic import Field

from ..engine import (
    CostEngine,
    Severity,
    SkillPurchase,
)
from ..rules.characters import mp_rate
from ..rules.frozen import FrozenModel
from .changes import change_stat, remove_purchases
from .checks import (
    choose_background,
)
from .companions import (
    improve_companion,
)
from .created import gain_created_casting
from .events import (
    AdjustFavour,
    Adjustment,
    Buy,
    ChangePath,
    ChangeSchool,
    ChangeStat,
    Character,
    ChooseBackground,
    Created,
    Demoted,
    EarnCP,
    Event,
    GainCreatedCasting,
    GainHeroAbility,
    GainInfluence,
    GrantFree,
    ImproveCompanion,
    JoinGuild,
    LeaveGuild,
    MakeChoice,
    NameTitle,
    Promoted,
    ReduceSurcharge,
    Refocus,
    RemoveInfluence,
    RemovePurchases,
    SpendCP,
    SpendFavour,
    SpendMP,
    UseInfluence,
)
from .favour import (
    spend_favour,
)
from .guilds import join_guild, leave_guild, make_choice, settle_membership
from .heroes import (
    gain_hero_ability,
    gain_influence,
    remove_influence,
    use_influence,
)
from .identity import (
    normalise,
    refocus,
)
from .inventory import unknown_kind
from .paths import change_path, unknown_path
from .purchases import add_purchase
from .ranks import demote, promote
from .schools import change_school, reduce_surcharge
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    FreeOrigin,
    HeroSource,
    Membership,
    Owned,
    block,
    note,
)
from .titles import name_title


class EventResult(FrozenModel):
    """What replaying one event gave."""

    index: int
    event: Event
    rank: int = 0
    """The character's Rank just before the event."""
    cost: int = 0
    """CP spent by this event: the change in CP spent (negative: refunded)."""
    findings: list[EventFinding] = Field(default_factory=list[EventFinding])

    @property
    def blocked(self) -> bool:
        """Whether the event breaks a hard rule."""
        return any(f.severity is Severity.BLOCK for f in self.findings)

    @property
    def unapproved_warnings(self) -> list[EventFinding]:
        """Warnings still needing approval."""
        return [
            f
            for f in self.findings
            if f.severity is Severity.WARNING and not f.approved
        ]


@dataclass
class Replay:
    """The result of replaying a timeline."""

    results: list[EventResult]
    state: CharacterState

    @property
    def blocked(self) -> list[EventResult]:
        """Events that break a hard rule."""
        return [r for r in self.results if r.blocked]

    @property
    def unapproved(self) -> list[EventResult]:
        """Events with warnings still needing approval."""
        return [r for r in self.results if r.unapproved_warnings]


class Replayer:
    """Replays timelines with a cost engine (its data set and curated guild
    effects)."""

    def __init__(self, engine: CostEngine) -> None:
        """Replay with this cost engine."""
        self._engine = engine

    @property
    def engine(self) -> CostEngine:
        """The cost engine replays use."""
        return self._engine

    def replay(self, character: Character) -> Replay:
        """Apply every event in order."""
        first = character.created
        dataset = self._engine.dataset
        checked = [(item, unknown_kind(item, dataset)) for item in character.inventory]
        state = CharacterState(
            race=first.race,
            classes=list(first.classes),
            inventory=[item for item, problem in checked if problem is None],
            inventory_places=[
                place for place, (_, problem) in enumerate(checked) if problem is None
            ],
            unknown_items=[
                f"{item.label()}: {problem}"
                for item, problem in checked
                if problem is not None
            ],
        )
        results = [
            apply(index, event, state, self._engine)
            for index, event in enumerate(character.events)
        ]
        return Replay(results=results, state=state)


def apply(
    index: int, event: Event, state: CharacterState, engine: CostEngine
) -> EventResult:
    """Apply one event, returning its result: its findings (warnings approved on the
    event marked so) and the CP it spent (the change in CP spent)."""
    spent = state.cp_spent
    rank = state.rank
    findings = _approved(_handle(event, index, state, engine), event)
    cost = state.cp_spent - spent
    return EventResult(
        index=index, event=event, rank=rank, cost=cost, findings=findings
    )


def _approved(findings: list[EventFinding], event: Event) -> list[EventFinding]:
    """The findings with the warnings the event approves marked approved (and only
    those: an approval withdrawn unmarks its warnings)."""
    approved = {str(a) for a in event.approved}
    return [
        f.model_copy(
            update={"approved": f.severity is Severity.WARNING and f.check in approved}
        )
        for f in findings
    ]


def with_approvals(replay: Replay, character: Character) -> Replay:
    """A replay of `character`, whose timeline is the replay's but for the warnings
    its events approve and their notes: these change no price or state, so the
    findings are marked again rather than the timeline replayed (an Approve click
    replayed it all)."""
    events = character.events
    if len(events) != len(replay.results):
        raise ValueError("not the replay's timeline: it has other events")

    results = [
        result.model_copy(
            update={"event": event, "findings": _approved(result.findings, event)}
        )
        for result, event in zip(replay.results, events, strict=True)
    ]
    return Replay(results=results, state=replay.state)


def _handle(
    event: Event, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Apply one event to the state, returning its findings."""
    match event:
        case Created():
            return create(event, index, state, engine)
        case EarnCP():
            return earn_cp(event, index, state, engine)
        case SpendMP():
            return spend_mp(event, index, state, engine)
        case SpendCP():
            return spend_cp(event, index, state, engine)
        case Adjustment():
            return adjust(event, index, state, engine)
        case Buy() | GrantFree():
            return add_purchase(event, index, state, engine)
        case JoinGuild():
            return join_guild(event, index, state, engine)
        case LeaveGuild():
            return leave_guild(event, index, state, engine)
        case Promoted():
            return promote(event, state, engine)
        case Demoted():
            return demote(event, state, engine)
        case Refocus():
            return refocus(event, state)
        case ChangePath():
            return change_path(event, index, state, engine)
        case ReduceSurcharge():
            return reduce_surcharge(event, index, state, engine)
        case AdjustFavour():
            return adjust_favour(event, index, state, engine)
        case SpendFavour():
            return spend_favour(event, index, state, engine)
        case GainHeroAbility():
            return gain_hero_ability(
                event.ability, HeroSource.GRANTED, index, state, engine
            )
        case GainInfluence():
            return gain_influence(event, index, state, engine)
        case UseInfluence():
            return use_influence(event, state)
        case RemoveInfluence():
            return remove_influence(event.name, state)
        case ChooseBackground():
            return choose_background(event.background, state, engine)
        case ChangeStat():
            return change_stat(event, index, state, engine)
        case RemovePurchases():
            return remove_purchases(event, state, engine)
        case ImproveCompanion():
            return improve_companion(event, index, state, engine)
        case ChangeSchool():
            return change_school(event, index, state, engine)
        case NameTitle():
            return name_title(event, state, engine)
        case GainCreatedCasting():
            return gain_created_casting(event, state, engine)
        case MakeChoice():
            return make_choice(event, index, state, engine)
        case _:
            assert_never(event)


def earn_cp(
    event: EarnCP, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """CP earned in play."""
    state.cp_total += event.cp
    state.earned_cp = True
    return []


def spend_cp(
    event: SpendCP, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """CP spent on something the app can't price."""
    state.cp_spent += event.cp
    return []


def adjust(
    event: Adjustment, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """CP given by a Character Ref: towards Rank if it says so, else bonus CP. One
    towards Rank that would take CP earned below 0 is blocked and not applied (a
    negative Rank can't be priced)."""
    if event.counts_for_rank and state.cp_total + event.cp < 0:
        message = (
            f"CP earned can't go below 0 ({state.cp_total} earned, {event.cp:+d} CP)"
        )
        return [block(CharacterCheck.ADJUSTMENT, message)]

    if event.counts_for_rank:
        state.cp_total += event.cp
    else:
        state.cp_bonus += event.cp

    return []


def adjust_favour(
    event: AdjustFavour, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Kingdom Favour given or taken by a Character Ref."""
    state.favour_adjustment += event.amount
    return []


def create(
    event: Created, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Set up the new character."""
    findings: list[EventFinding] = []
    state.cp_total = event.cp
    if event.background is not None:
        findings += choose_background(event.background, state, engine)

    if event.path is not None:
        unknown = unknown_path(event.path)
        findings += unknown
        state.path = None if unknown else event.path

    if event.joins is not None:
        state.guild = Membership.joining(event.joins, 0)

    race = engine.race(state.context())  # unknown races / classes raise
    for row in race.free_rows(state.classes):  # known from creation
        purchase = normalise(SkillPurchase(skill=row.skill))
        state.owned.append(
            Owned(purchase=purchase, cost=0, index=0, free=FreeOrigin.RACE)
        )

    findings += settle_membership(state, engine)
    return findings


def spend_mp(
    event: SpendMP, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Convert MP into CP, point by point at the current rate."""
    findings: list[EventFinding] = []
    left = event.mp
    while left >= mp_rate(state.cp_total):
        left -= mp_rate(state.cp_total)
        state.cp_total += 1

    state.mp_spent += event.mp - left
    if left:
        message = (
            f"{left} MP left over (the next CP costs {mp_rate(state.cp_total)} MP)"
        )
        findings.append(note(CharacterCheck.MP_LEFT_OVER, message))

    return findings
