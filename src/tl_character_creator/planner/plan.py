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
- **Prerequisites**: a purchase the list needs first but leaves out (the lower chain
  steps, Dagger Proficiency for Lethal Strike, a use of Swift for Undodgeable) is added
  just before it, priced, and listed in `added`. Each is the purchase the replay asks
  for, so the planner follows the same rules. A need no single purchase meets
  ("Expertise in two armour skills") stays a block.
- **Guild choices**: each option of a choice made on joining, and picks naming a skill
  for each wish-list purchase they could cover, keeping whatever lowers the price
  (`planner.choices`); `PlanResult.choices` says what was assumed.
- **Combinations**: every race and class, multi-classes where the race allows them, in
  no guild or each legal guild (a guild's subtypes each tried; proscribed guilds left
  out). Amazons and Barbarians have their class sections instead. A combination whose
  creation is blocked (the guild's race or Path requirement) isn't shown; a guild that
  needs one exact Path is tried with each such Path.
- **Speed**: each race and class is planned first with no guild. A guild none of whose
  effects could change a purchase on the list (`_could_matter`) is then replayed just
  once, at that CP with that list (the prices can't differ, and its own warnings still
  show). Other guilds start from it too. Races and classes are planned in parallel
  (`workers`).
"""

from __future__ import annotations

from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import combinations as pairs

from pydantic import BaseModel, ConfigDict, Field

from ..character import Buy, Character, Created, EarnCP, Event, Replay, Replayer
from ..character.identity import REPEATABLE_ROWS, normalise
from ..character.ordering import buying_order
from ..character.state import CharacterCheck, purchase_name
from ..engine import (
    CostEngine,
    GuildMembership,
    NotPurchasableError,
    PricingContext,
    Purchase,
    Severity,
    SkillPurchase,
)
from ..engine.pricing import COST_EFFECTS
from ..rules.castings import Availability
from ..rules.curation import Curation
from ..rules.dataset import DataSet
from ..rules.effects import (
    RequirePath,
    amount_value,
)
from ..rules.guilds import GuildKind
from ..rules.names import skill_base_name
from .choices import JOINING, Picks, candidate_picks, tried_choices

STARTING_CP = 20
"""A new character's CP (Characters page)."""

_SETTLE = 6
"""How many times "just enough" CP is replayed before taking what it reached."""

_MOST_ADDED = 50
"""How many rounds of missing prerequisites are added before giving up (each round
adds one step of every chain still short)."""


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
    added: list[str] = Field(default_factory=list[str])
    """Prerequisites the wish list left out, added and priced."""
    choices: dict[str, list[str]] = Field(default_factory=dict[str, list[str]])
    """The guild choices assumed, by choice id."""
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
    workers: int | None = None,
) -> list[PlanResult]:
    """The wish list priced for every combination: buyable ones first, cheapest
    first. `rank`: a target Rank instead of just enough CP. `workers`: processes to
    plan races and classes in (default: one per CPU; 1: in this process)."""
    wish = [normalise(p) for p in wish]
    ordered = [wish[i] for i in buying_order(wish, dataset)]
    jobs = [_Job(ordered, wish, group, rank) for group in _groups(dataset, engine)]
    if workers == 1:
        replayer = Replayer(dataset, engine)
        planned = [job.plan(replayer) for job in jobs]
    else:
        with ProcessPoolExecutor(
            max_workers=workers,
            initializer=_start_worker,
            initargs=(dataset, engine.curation),
        ) as pool:
            planned = list(pool.map(_run_job, jobs))

    results = [result for group in planned for result in group]
    return sorted(results, key=lambda r: (not r.buyable, r.total_cp, len(r.warnings)))


@dataclass(frozen=True)
class _Job:
    """Planning one race and class (or multi-class): no guild first, then each
    guild."""

    ordered: Sequence[Purchase]
    wish: Sequence[Purchase]
    group: list[Combination]
    rank: int | None

    def plan(self, replayer: Replayer) -> list[PlanResult]:
        """The group's results (combinations that can't be created left out)."""
        first, *others = self.group
        asked = list(self.wish)
        base = _plan_full(_Run(self.ordered, first, replayer, self.rank), asked)
        if base is None:  # only a guild can block creation
            return [r for c in others if (r := self._plan_one(c, replayer)) is not None]

        result, priced = base
        found = [result]
        for combination in others:
            if not _could_matter(combination, priced, replayer.engine):
                replay = _replay(
                    priced.purchases, combination, replayer, priced.cp, Picks()
                )
                if replay.results[0].blocked:
                    continue

                if _spent(replay) == _spent(priced.replay) and not any(
                    _wanted(replay)
                ):  # the same prices, so the same CP and list
                    same = _Priced(priced.purchases, replay, priced.cp)
                    found.append(_result(combination, same, result.added, Picks()))
                    continue

            run = _Run(priced.purchases, combination, replayer, self.rank, priced.cp)
            planned = _plan_full(run, asked)
            found += [planned[0]] if planned else []

        return found

    def _plan_one(
        self, combination: Combination, replayer: Replayer
    ) -> PlanResult | None:
        """One combination planned on its own."""
        run = _Run(self.ordered, combination, replayer, self.rank)
        planned = _plan_full(run, list(self.wish))
        return planned[0] if planned else None


_WORKER: list[Replayer] = []
"""A worker process's replayer (`_start_worker`)."""


def _start_worker(dataset: DataSet, curation: Curation) -> None:
    """Set up a worker process: its own engine and replayer for the rules data."""
    _WORKER.append(Replayer(dataset, CostEngine(dataset, curation)))


def _run_job(job: _Job) -> list[PlanResult]:
    """Plan one job in a worker process."""
    return job.plan(_WORKER[0])


def _groups(dataset: DataSet, engine: CostEngine) -> list[list[Combination]]:
    """The combinations by race and class, no guild (or the class section) first."""
    groups: dict[tuple[str, tuple[str, ...]], list[Combination]] = {}
    for combination in combinations(dataset, engine):
        key = (combination.race, tuple(combination.classes))
        groups.setdefault(key, []).append(combination)

    return list(groups.values())


def _could_matter(combination: Combination, base: _Priced, engine: CostEngine) -> bool:
    """Whether the guild could change a purchase's price (one of its cost effects, at
    any Guild Rank, affects it as the pricer would see it, with the no-guild
    character's schools), needs an exact Path, or offers a choice worth trying. If
    not, the list should cost what it costs with no guild, so one replay gives the
    guild's result (checked: a different cost means planning it in full)."""
    if combination.path is not None:
        return True  # the Path decides which miracles can be bought at all

    purchases = base.purchases
    member = _context(combination, guild_rank=_ANY_RANK).guild
    context = base.replay.state.context().model_copy(
        update={"guild": member, "rank": _ANY_RANK}
    )
    race = engine.race(context)
    costs = [a for a in engine.effects(context) if isinstance(a.effect, COST_EFFECTS)]
    for purchase in purchases:
        try:
            target = engine.target(purchase, context)
        except (KeyError, ValueError, NotPurchasableError):
            return True  # can't tell: plan it in full

        if any(engine.affects(a, target, race, context) for a in costs):
            return True

    guild = combination.guild
    return guild is not None and bool(tried_choices(guild, context, purchases, engine))


_ANY_RANK = 1000
"""A Rank and Guild Rank past every bonus's, to see all of a guild's effects."""


def plan_one(
    ordered: Sequence[Purchase],
    combination: Combination,
    replayer: Replayer,
    *,
    rank: int | None = None,
    wish: Sequence[Purchase] | None = None,
) -> PlanResult | None:
    """One combination's result for a wish list already in buying order (None: the
    combination can't be created). Missing prerequisites are added and guild choices
    tried; `wish`: the list as asked for, to tell what was added (default:
    `ordered`)."""
    asked = [normalise(p) for p in (ordered if wish is None else wish)]
    planned = _plan_full(_Run(ordered, combination, replayer, rank), asked)
    return planned[0] if planned else None


def _plan_full(run: _Run, asked: list[Purchase]) -> tuple[PlanResult, _Priced] | None:
    """A combination planned in full: prerequisites, CP and guild choices (None: it
    can't be created)."""
    best = run.priced(Picks())
    if best.replay.results[0].blocked:
        return None

    picks, best = _choose(run, best)
    result = _result(run.combination, best, _added(best.purchases, asked), picks)
    return result, best


@dataclass(frozen=True)
class _Priced:
    """A replay of the list (with its prerequisites added) at some CP."""

    purchases: list[Purchase]
    replay: Replay
    cp: int

    def score(self) -> tuple[int, int, int]:
        """Lower is better: blocks, then CP spent, then warnings to approve."""
        return (
            len(self.replay.blocked),
            _spent(self.replay),
            len(self.replay.unapproved),
        )


@dataclass(frozen=True)
class _Run:
    """One combination's planning: the list, and how to price it with some picks."""

    ordered: Sequence[Purchase]
    combination: Combination
    replayer: Replayer
    rank: int | None
    start_cp: int = STARTING_CP
    """Where "just enough" CP starts (another combination's, to settle sooner)."""

    def priced(self, picks: Picks) -> _Priced:
        """The list priced with these guild choices: prerequisites added, and just
        enough CP (replayed until it settles) or the target Rank's."""
        rank = self.rank
        cp = self.start_cp if rank is None else max(STARTING_CP, rank * 10)
        purchases, replay = self.with_prerequisites(self.ordered, cp, picks)
        for _ in range(_SETTLE if rank is None else 0):
            needed = max(STARTING_CP, _spent(replay))
            if needed == cp or replay.results[0].blocked:
                break

            cp = needed
            purchases, replay = self.with_prerequisites(purchases, cp, picks)

        if rank is None and _spent(replay) > cp:  # still short after settling
            cp = _spent(replay)
            purchases, replay = self.with_prerequisites(purchases, cp, picks)

        return _Priced(purchases, replay, cp)

    def with_prerequisites(
        self, ordered: Sequence[Purchase], cp: int, picks: Picks
    ) -> tuple[list[Purchase], Replay]:
        """The purchases with every missing prerequisite the replay names added just
        before the purchase needing it, and the final replay."""
        return _with_prerequisites(ordered, self.combination, self.replayer, cp, picks)


def _choose(run: _Run, best: _Priced) -> tuple[Picks, _Priced]:
    """The guild choices that make the list cheapest, one choice (or pick) at a
    time, and the list priced with them."""
    combination = run.combination
    engine = run.replayer.engine
    picks = Picks()
    guild = combination.guild or engine.class_section(_context(combination))
    if guild is None:
        return picks, best

    state = best.replay.state
    membership = GuildMembership(
        guild=guild, subtype=combination.subtype, guild_rank=state.guild_rank or 1
    )
    context = _context(combination).model_copy(update={"guild": membership})
    for choice in tried_choices(guild, context, best.purchases, engine):
        if choice.made in JOINING:
            for option in choice.options:
                trial = picks.with_joining(choice.id, option.label)
                priced = run.priced(trial)
                if priced.score() < best.score():
                    picks, best = trial, priced

            continue

        slots = amount_value(choice.count, state.guild_rank or 1, state.rank)
        for _ in range(slots):  # one pick at a time, each against the picks so far
            before = picks
            for pick in candidate_picks(
                choice, before, context, best.purchases, engine
            ):
                trial = before.with_pick(pick)
                priced = run.priced(trial)
                if priced.score() < best.score():
                    picks, best = trial, priced

            if picks is before:
                break

    return picks, best


def _with_prerequisites(
    ordered: Sequence[Purchase],
    combination: Combination,
    replayer: Replayer,
    cp: int,
    picks: Picks | None = None,
) -> tuple[list[Purchase], Replay]:
    """The purchases with every missing prerequisite the replay names added just
    before the purchase needing it, and the final replay."""
    picks = picks or Picks()
    purchases = [normalise(p) for p in ordered]
    replay = _replay(purchases, combination, replayer, cp, picks)
    for _ in range(_MOST_ADDED):
        if replay.results[0].blocked:
            break

        wanted = _wanted(replay)
        if not any(wanted):
            break

        updated: list[Purchase] = []
        for purchase, needs in zip(purchases, wanted, strict=True):
            updated += [n for n in needs if n not in updated or _repeatable(n)]
            updated.append(purchase)

        purchases = _first_only(updated, purchases)
        replay = _replay(purchases, combination, replayer, cp, picks)

    return purchases, replay


def _repeatable(purchase: Purchase) -> bool:
    """Whether a purchase may be owned more than once (each Adept purchase is one use
    per hour), so one round may add it for two purchases."""
    return (
        isinstance(purchase, SkillPurchase)
        and skill_base_name(purchase.skill) in REPEATABLE_ROWS
    )


def _wanted(replay: Replay) -> list[list[Purchase]]:
    """For each purchase in a replay, the missing prerequisites it names (with the
    details their rows imply, as the replay fills them in)."""
    return [
        [
            normalise(f.wanted)
            for f in result.findings
            if f.check == CharacterCheck.PREREQUISITE and f.wanted is not None
        ]
        for result in replay.results
        if isinstance(result.event, Buy)
    ]


def _first_only(updated: list[Purchase], before: list[Purchase]) -> list[Purchase]:
    """The list with a purchase moved earlier as a prerequisite dropped from its old,
    later place (repeatable purchases, such as Adept uses, keep their copies)."""
    kept: list[Purchase] = []
    for purchase in updated:
        if purchase in kept and kept.count(purchase) >= before.count(purchase) > 0:
            continue

        kept.append(purchase)

    return kept


def _added(purchases: list[Purchase], wish: Sequence[Purchase]) -> list[str]:
    """The purchases not on the wish list (each copy beyond those asked for)."""
    remaining = list(wish)
    added: list[str] = []
    for purchase in purchases:
        if purchase in remaining:
            remaining.remove(purchase)
        else:
            added.append(purchase_name(purchase))

    return added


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


def _context(combination: Combination, guild_rank: int = 1) -> PricingContext:
    """A pricing context for a combination (to read its guild's effects)."""
    guild = None
    if combination.guild is not None:
        guild = GuildMembership(
            guild=combination.guild, subtype=combination.subtype, guild_rank=guild_rank
        )

    return PricingContext(
        race=combination.race, classes=combination.classes, guild=guild
    )


def _replay(
    ordered: Sequence[Purchase],
    combination: Combination,
    replayer: Replayer,
    cp: int,
    picks: Picks,
) -> Replay:
    """Replay the combination buying the list with `cp` CP in all, making these guild
    choices (on joining, and the later picks once the CP are earned)."""
    events: list[Event] = [
        Created(
            race=combination.race,
            classes=combination.classes,
            guild=combination.guild,
            guild_subtype=combination.subtype,
            path=combination.path,
            guild_choices=picks.joining,
        )
    ]
    if cp > STARTING_CP:
        events.append(EarnCP(cp=cp - STARTING_CP))

    events += [pick.event() for pick in picks.later]

    events += [Buy(purchase=p) for p in ordered]
    return replayer.replay(Character(name=combination.label(), events=events))


def _spent(replay: Replay) -> int:
    """CP the purchases cost."""
    return sum(r.cost or 0 for r in replay.results if isinstance(r.event, Buy))


def _result(
    combination: Combination, priced: _Priced, added: list[str], picks: Picks
) -> PlanResult:
    """The plan result from the chosen replay."""
    replay = priced.replay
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
        cp=priced.cp,
        rank=state.rank,
        guild_rank=state.guild_rank,
        added=added,
        choices=picks.describe(),
        blocked=found[Severity.BLOCK],
        warnings=found[Severity.WARNING],
        notes=found[Severity.NOTE],
    )
