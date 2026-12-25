"""Price a wish list for every race, class (or multi-class) and guild, as if bought
from scratch (M5; the plan's "Planner" decisions).

Each combination is a timeline replayed like a real character's: created in the guild,
given CP, then buying the wish list in a valid order (`character.ordering`). So
prerequisites, the Path, school order, Rank to learn and Guild Rank bonuses are checked
the same way everywhere.

- **CP**: just enough by default: the CP the list costs (at least the 20 starting CP),
  replayed again until it settles, so Rank and Guild Rank are what buying the list
  would give. Or a target Rank, when given: CP left over is shown, a shortfall is the
  replay's "not enough CP" warning.
- **Combinations**: every race and class, multi-classes where the race allows them, in
  no guild or each legal guild (a guild's subtypes each tried; proscribed guilds left
  out). Amazons and Barbarians have their class sections instead. A combination whose
  creation is blocked (the guild's race or Path requirement) isn't shown; a guild that
  needs one exact Path is tried with each such Path.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import combinations as pairs

from pydantic import BaseModel, ConfigDict, Field

from ..character import Buy, Character, Created, EarnCP, Event, Replay, Replayer
from ..character.ordering import buying_order
from ..character.state import purchase_name
from ..engine import CostEngine, GuildMembership, PricingContext, Purchase, Severity
from ..rules.castings import Availability
from ..rules.dataset import DataSet
from ..rules.effects import RequirePath
from ..rules.guilds import GuildKind

STARTING_CP = 20
"""A new character's CP (Characters page)."""

_SETTLE = 6
"""How many times "just enough" CP is replayed before taking what it reached."""


class Combination(BaseModel):
    """A race, its class or classes, and a guild (with its subtype) and Path."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    race: str
    classes: list[str]
    guild: str | None = None
    subtype: str | None = None
    path: str | None = None
    """Set when the guild needs one exact Path (a Temple); otherwise the wish list's
    first miracle sets it."""

    def label(self) -> str:
        """ "Human Warrior/Scout, Pathfinders"."""
        guild = self.guild or "no guild"
        if self.subtype:
            guild += f" ({self.subtype})"

        path = f", {self.path}" if self.path else ""
        return f"{self.race} {'/'.join(self.classes)}, {guild}{path}"


class PlanResult(BaseModel):
    """What the wish list costs one combination, and what the replay found."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    combination: Combination
    total_cp: int
    """CP spent on the wish list."""
    cp: int
    """The character's CP (just enough, or the target Rank's)."""
    rank: int
    guild_rank: int | None
    blocked: list[str] = Field(default_factory=list[str])
    """Hard-rule breaks, as "purchase: message"."""
    warnings: list[str] = Field(default_factory=list[str])
    notes: list[str] = Field(default_factory=list[str])

    @property
    def buyable(self) -> bool:
        """Whether every purchase on the list can be bought."""
        return not self.blocked


def plan(
    wish: Sequence[Purchase],
    dataset: DataSet,
    engine: CostEngine,
    *,
    rank: int | None = None,
) -> list[PlanResult]:
    """The wish list priced for every combination: buyable ones first, cheapest
    first. `rank`: a target Rank instead of just enough CP."""
    replayer = Replayer(dataset, engine)
    order = buying_order(wish, dataset)
    ordered = [wish[i] for i in order]
    results = [
        result
        for combination in combinations(dataset, engine)
        if (result := plan_one(ordered, combination, replayer, rank=rank)) is not None
    ]
    return sorted(results, key=lambda r: (not r.buyable, r.total_cp, len(r.warnings)))


def plan_one(
    ordered: Sequence[Purchase],
    combination: Combination,
    replayer: Replayer,
    *,
    rank: int | None = None,
) -> PlanResult | None:
    """One combination's result for a wish list already in buying order (None: the
    combination can't be created)."""
    cp = STARTING_CP if rank is None else max(STARTING_CP, rank * 10)
    replay = _replay(ordered, combination, replayer, cp)
    if replay.results[0].blocked:
        return None

    for _ in range(_SETTLE if rank is None else 0):
        needed = max(STARTING_CP, _spent(replay))
        if needed == cp:
            break

        cp = needed
        replay = _replay(ordered, combination, replayer, cp)

    if rank is None and _spent(replay) > cp:  # still short after settling
        cp = _spent(replay)
        replay = _replay(ordered, combination, replayer, cp)

    return _result(combination, replay, cp)


def combinations(dataset: DataSet, engine: CostEngine) -> list[Combination]:
    """Every race and class (or multi-class) in no guild or each legal guild."""
    guilds = [
        g
        for g in dataset.guilds
        if g.kind is GuildKind.GUILD and g.availability is Availability.PLAYER
    ]
    found: list[Combination] = []
    for race in dataset.races:
        classes = [[c] for c in race.classes]
        if race.can_multiclass:
            classes += [list(p) for p in pairs(race.classes, 2)]

        for chosen in classes:
            base = Combination(race=race.name, classes=chosen)
            if engine.class_section(_context(base)) is not None:
                found.append(base)  # OutKingdom: the class section, no guild
                continue

            found.append(base)
            for guild in guilds:
                subtypes = [s.name for s in guild.subtypes] or [None]
                for subtype in subtypes:
                    member = base.model_copy(
                        update={"guild": guild.name, "subtype": subtype}
                    )
                    found += _with_paths(member, engine)

    return found


def _with_paths(combination: Combination, engine: CostEngine) -> list[Combination]:
    """The combination, or one per Path if its guild needs one exact Path."""
    for active in engine.effects(_context(combination), ("requirements",)):
        effect = active.effect
        if isinstance(effect, RequirePath) and not effect.allow_no_path:
            return [combination.model_copy(update={"path": p}) for p in effect.paths]

    return [combination]


def _context(combination: Combination) -> PricingContext:
    """A pricing context for a combination (to read its guild's effects)."""
    guild = None
    if combination.guild is not None:
        guild = GuildMembership(guild=combination.guild, subtype=combination.subtype)

    return PricingContext(
        race=combination.race, classes=combination.classes, guild=guild
    )


def _replay(
    ordered: Sequence[Purchase], combination: Combination, replayer: Replayer, cp: int
) -> Replay:
    """Replay the combination buying the list with `cp` CP in all."""
    events: list[Event] = [
        Created(
            race=combination.race,
            classes=combination.classes,
            guild=combination.guild,
            guild_subtype=combination.subtype,
            path=combination.path,
        )
    ]
    if cp > STARTING_CP:
        events.append(EarnCP(cp=cp - STARTING_CP))

    events += [Buy(purchase=p) for p in ordered]
    return replayer.replay(Character(name=combination.label(), events=events))


def _spent(replay: Replay) -> int:
    """CP the purchases cost."""
    return sum(r.cost or 0 for r in replay.results if isinstance(r.event, Buy))


def _result(combination: Combination, replay: Replay, cp: int) -> PlanResult:
    """The plan result from a replay."""
    found: dict[Severity, list[str]] = {s: [] for s in Severity}
    for result in replay.results:
        event = result.event
        where = purchase_name(event.purchase) if isinstance(event, Buy) else "creation"
        for finding in result.findings:
            found[finding.severity].append(f"{where}: {finding.message}")

    state = replay.state
    return PlanResult(
        combination=combination,
        total_cp=_spent(replay),
        cp=cp,
        rank=state.rank,
        guild_rank=state.guild_rank,
        blocked=found[Severity.BLOCK],
        warnings=found[Severity.WARNING],
        notes=found[Severity.NOTE],
    )
