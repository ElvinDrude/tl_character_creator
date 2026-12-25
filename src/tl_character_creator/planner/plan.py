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
"""

from __future__ import annotations

from collections.abc import Sequence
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
    PricingContext,
    Purchase,
    Severity,
    SkillPurchase,
)
from ..rules.castings import Availability
from ..rules.dataset import DataSet
from ..rules.effects import RequirePath, amount_value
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
) -> list[PlanResult]:
    """The wish list priced for every combination: buyable ones first, cheapest
    first. `rank`: a target Rank instead of just enough CP."""
    replayer = Replayer(dataset, engine)
    found = combinations(dataset, engine)
    wish = [normalise(p) for p in wish]
    ordered = [wish[i] for i in buying_order(wish, dataset)]
    # Most prerequisites don't depend on the combination: add them once up front.
    ordered = _with_prerequisites(ordered, found[0], replayer, STARTING_CP)[0]
    results = [
        result
        for combination in found
        if (result := plan_one(ordered, combination, replayer, rank=rank, wish=wish))
        is not None
    ]
    return sorted(results, key=lambda r: (not r.buyable, r.total_cp, len(r.warnings)))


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
    run = _Run(ordered, combination, replayer, rank)
    best = run.priced(Picks())
    if best.replay.results[0].blocked:
        return None

    picks, best = _choose(run, best)
    asked = [normalise(p) for p in (ordered if wish is None else wish)]
    return _result(combination, best, _added(best.purchases, asked), picks)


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

    def priced(self, picks: Picks) -> _Priced:
        """The list priced with these guild choices: prerequisites added, and just
        enough CP (replayed until it settles) or the target Rank's."""
        rank = self.rank
        cp = STARTING_CP if rank is None else max(STARTING_CP, rank * 10)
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


def _context(combination: Combination) -> PricingContext:
    """A pricing context for a combination (to read its guild's effects)."""
    guild = None
    if combination.guild is not None:
        guild = GuildMembership(guild=combination.guild, subtype=combination.subtype)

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
