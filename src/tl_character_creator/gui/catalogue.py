"""The skill tabs: a race's skill table, category by category, as ladders of steps the
character owns, can buy, or can't (and why).

One tab per category of the race's table (Weapons and Shields, Armour, ...). Each
chain is a ladder: a weapon chain once per weapon type (1H Weapon for 1H Sharp, and
again for 1H Blunt), an armour chain once per layer (the second layer once the first
is started), a levelled skill (Willpower, Create Talisman) as its levels, Strength as
its steps, and any other skill as a ladder of one. Enhance Life, Enhance Mana and
Improve Standing are counted points instead (`StatRow`).

Prices are the cost engine's for the character as the timeline ends, step by step;
buying several steps at once is the sum of each step's price (a guild's cost
reduction can change between them only through events, so the sum is exact). Locks
are the engine's access blocks (Rank to learn, a cost of "-", ...); warnings that need
approval (not taught by the guild, a Character Ref request) don't lock a step, they
mark it. Rows the GUI doesn't offer here
yet (spells, rituals, Adepts, Favoured Weapons, traps, background skills, ...) are
listed in `SkillTab.elsewhere`.

No Qt here.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from ..character import Replay
from ..character.checks import path_restriction_findings
from ..character.identity import identity_findings, normalise
from ..character.prerequisites import prerequisite_findings
from ..character.state import CharacterState
from ..engine import (
    ArmourDetail,
    Check,
    CostEngine,
    NotPurchasableError,
    Purchase,
    Severity,
    SkillPurchase,
    StatPurchase,
    WeaponDetail,
)
from ..engine.details import Detail
from ..rules.formulas import FormulaKind
from ..rules.frozen import FrozenModel
from ..rules.models import Race, SkillCost
from ..rules.names import chain_and_step, chain_title, skill_base_name
from ..rules.skill_names import (
    ADEPT_ROWS,
    FAVOURED_ROWS,
    ORDER_SKILLS,
    SkillName,
)
from ..rules.stats import THRESHOLD_SKILLS, ThresholdStat
from ..rules.weapons import ARMOUR_CHAINS, weapon_types

ELSEWHERE = frozenset(
    {
        SkillName.LEARN_SPELL,
        SkillName.LEARN_MIRACLE,
        SkillName.MAGIC_RITUAL,
        SkillName.ENCHANT_ITEM,
        SkillName.RELIGIOUS_CEREMONY,
        SkillName.CONSECRATE_ITEM,
        SkillName.SCHOOL_RUNES,
        SkillName.PATH_RUNES,
        SkillName.MULTICAST,
        SkillName.COMBINED_PRAYER,
        SkillName.MULTITRAP,
        SkillName.CREATE_TRAP,
        SkillName.BACKGROUND_SKILLS,
        SkillName.ENHANCED_COMBINATION,
        SkillName.SUBDUE_PROFICIENCY,
        *ADEPT_ROWS,
        *FAVOURED_ROWS,
    }
)
"""Rows that need more than a ladder (a school or Path, a weapon or ability, a name):
offered by later GUI steps, listed for now."""

LEVELLED = frozenset(
    {
        FormulaKind.PER_LEVEL,
        FormulaKind.PLUS_LEVEL,
        FormulaKind.PRINCIPLES_TIMES_PLUS_LEVEL,
    }
)
"""Formulas priced by level: the row is bought level by level."""

NEXT_POINTS = 10
"""How many of a threshold stat's next points are priced (for buying several at
once)."""

SHOWN_LEVELS = 5
"""Levels shown for a levelled skill: at least this many, and always two beyond the
highest owned."""


class StepStatus(StrEnum):
    """Where a step stands for the character."""

    OWNED = "owned"
    """Bought on the timeline (it can be removed)."""
    FREE = "free"
    """Owned for nothing: the race's, a guild's or a grant (not removed here)."""
    AVAILABLE = "available"
    """Not owned, and nothing blocks it."""
    LOCKED = "locked"
    """Not owned, and blocked (Rank to learn, not available to the class ...)."""


class Step(FrozenModel):
    """One step of a ladder: a skill step or level, or one point of a stat."""

    label: str
    """Short, for the ladder (e.g. "Spec", "3", "Double")."""
    name: str
    """In full (e.g. "Staff Specialisation", "Willpower 3")."""
    purchase: Purchase
    status: StepStatus
    cost: int | None = None
    """What it costs now (for an owned step: what it cost); None if it can't be
    bought at all."""
    blocks: list[str] = Field(default_factory=list[str])
    """Why it can't be bought (the engine's blocks, or "not available")."""
    warnings: list[str] = Field(default_factory=list[str])
    """What buying it would need approved (not taught by the guild, a request to the
    Character Ref ...)."""
    request: bool = False
    """One of the warnings is a request to the Character Ref."""
    index: int | None = None
    """The index of the event that bought it (an owned step), as `Owned.index`."""

    @property
    def owned(self) -> bool:
        """Whether it's owned (bought or free)."""
        return self.status in (StepStatus.OWNED, StepStatus.FREE)


class Ladder(FrozenModel):
    """A chain of steps, lowest first."""

    title: str
    note: str | None = None
    """e.g. the cost formula of a levelled skill: "6 x level"."""
    steps: list[Step]

    def to_buy(self, index: int) -> list[Step]:
        """The steps bought by choosing step `index`: it and every step below it not
        owned yet (empty if any of them is locked)."""
        wanted = [s for s in self.steps[: index + 1] if not s.owned]
        if any(s.status is StepStatus.LOCKED for s in wanted):
            return []

        return wanted

    def to_remove(self, index: int) -> list[int]:
        """The events removed by choosing owned step `index`: it and every bought
        step above it."""
        return [
            s.index
            for s in self.steps[index:]
            if s.status is StepStatus.OWNED and s.index is not None
        ]


class StatRow(FrozenModel):
    """A threshold stat bought point by point (Enhance Life, Enhance Mana, Improve
    Standing)."""

    title: str
    stat: ThresholdStat
    points: int
    """Points bought."""
    next_costs: list[int]
    """The prices of the next `NEXT_POINTS` points, in order (each threshold block
    bought raises them); empty if the stat can't be bought."""
    indexes: list[int]
    """The indexes of the events that bought points, oldest first (removing one
    removes a point)."""

    @property
    def cost(self) -> int | None:
        """The next point's price (None: can't be bought)."""
        return self.next_costs[0] if self.next_costs else None

    def cost_of(self, count: int) -> int | None:
        """What the next `count` points cost together (None: not priced that far,
        or can't be bought)."""
        if count > len(self.next_costs):
            return None

        return sum(self.next_costs[:count])

    def purchase(self) -> StatPurchase:
        """A point of the stat, to buy."""
        return StatPurchase(stat=self.stat)


class SkillTab(FrozenModel):
    """One category of the race's skill table."""

    category: str
    ladders: list[Ladder]
    stats: list[StatRow] = Field(default_factory=list[StatRow])
    elsewhere: list[str] = Field(default_factory=list[str])
    """Rows of this category not offered as ladders yet."""

    @property
    def owned(self) -> int:
        """Steps owned (bought or free); stat points aren't counted."""
        return sum(s.owned for ladder in self.ladders for s in ladder.steps)


def skill_tabs(replay: Replay, engine: CostEngine) -> list[SkillTab]:
    """The race's skill table, category by category, for the character as replayed."""
    race = engine.dataset.race(replay.state.race)
    return [skill_tab(replay, engine, category) for category in categories(race)]


def categories(race: Race) -> list[str]:
    """The categories of a race's skill table, in its order."""
    return list(dict.fromkeys(row.category for row in race.skills))


def skill_tab(replay: Replay, engine: CostEngine, category: str) -> SkillTab:
    """One category of the race's skill table, for the character as replayed."""
    state = replay.state
    return _tab(category, engine.dataset.race(state.race), state, engine)


def owned_counts(replay: Replay, engine: CostEngine) -> dict[str, int]:
    """The steps owned in each category (what `SkillTab.owned` counts), worked out
    from what the character holds, without pricing anything: for the tab labels of
    tabs not built yet."""
    state = replay.state
    race = engine.dataset.race(state.race)
    counts = dict.fromkeys(categories(race), 0)
    for held in state.held():
        purchase = held.purchase
        if not isinstance(purchase, SkillPurchase):
            continue

        try:
            row = race.skill(purchase.skill)
        except KeyError:  # a name the rules don't have (a block on its event)
            continue

        if not _offered_elsewhere(row):
            counts[row.category] += 1

    return counts


def _tab(
    category: str, race: Race, state: CharacterState, engine: CostEngine
) -> SkillTab:
    """One category's ladders, stat rows and rows offered elsewhere."""
    rows = [row for row in race.skills if row.category == category]
    ladders: list[Ladder] = []
    stats: list[StatRow] = []
    elsewhere: list[str] = []
    grouped: dict[str, list[SkillCost]] = {}
    for row in rows:
        base = skill_base_name(row.skill)
        stat = _threshold_stat(base)
        if stat is not None:
            stats.append(_stat_row(row, stat, state, engine))
        elif _offered_elsewhere(row):
            elsewhere.append(base)
        else:
            grouped.setdefault(_group(row), []).append(row)

    for group in grouped.values():
        ladders += _ladders(group, race, state, engine)

    return SkillTab(
        category=category, ladders=ladders, stats=stats, elsewhere=elsewhere
    )


def _threshold_stat(base: str) -> ThresholdStat | None:
    """The threshold stat a row buys (e.g. Enhance Mana: Mana), if it buys one."""
    for stat, skill in THRESHOLD_SKILLS.items():
        if skill == base:
            return stat

    return None


def _offered_elsewhere(row: SkillCost) -> bool:
    """Whether a row needs more than a ladder (see `ELSEWHERE`)."""
    base = skill_base_name(row.skill)
    kinds = {formula.kind for formula in row.costs.values()}
    odd = {FormulaKind.VARIABLE, FormulaKind.AS_SKILL, FormulaKind.TIMES_LEVEL_PLUS}
    return base in ELSEWHERE or bool(kinds & odd)


def _group(row: SkillCost) -> str:
    """The ladder a row belongs to: its chain (e.g. Dagger, Strength), or itself."""
    base = skill_base_name(row.skill)
    split = chain_and_step(base)
    return split[0] if split is not None else chain_title(base)


def _ladders(
    rows: list[SkillCost], race: Race, state: CharacterState, engine: CostEngine
) -> list[Ladder]:
    """The ladders of one group of rows: a chain per weapon type or armour layer, a
    levelled skill's levels, or the rows as steps."""
    first = skill_base_name(rows[0].skill)
    split = chain_and_step(first)
    if split is not None:
        chain = split[0]
        types = weapon_types(chain)
        if len(types) > 1:
            return [
                _chain(f"{chain} ({t})", rows, WeaponDetail(type=t), state, engine)
                for t in types
            ]

        if chain in ARMOUR_CHAINS:  # the first layer is implied (saved without it)
            layers = [_chain(chain, rows, None, state, engine)]
            second = _chain(
                f"{chain} (second layer)", rows, ArmourDetail(layer=2), state, engine
            )
            if any(s.owned for s in layers[0].steps + second.steps):
                layers.append(second)

            return layers

        return [_chain(chain, rows, None, state, engine)]  # a sole type is implied

    if len(rows) == 1 and _levelled(rows[0]):
        return [_levels(rows[0], state, engine)]

    title = chain_title(first) if len(rows) > 1 else first
    rungs = [
        (
            _multiplied(row.skill, title) if len(rows) > 1 else "",
            skill_base_name(row.skill),
            SkillPurchase(skill=row.skill),
        )
        for row in rows
    ]
    return [_ladder(title, None, rungs, state, engine)]


def _multiplied(skill: str, title: str) -> str:
    """A multiplied step's short label (e.g. "Double Strength" -> "Double"; the
    first step keeps its name)."""
    return skill.removesuffix(f" {title}") or skill


def _chain(
    title: str,
    rows: list[SkillCost],
    detail: Detail | None,
    state: CharacterState,
    engine: CostEngine,
) -> Ladder:
    """A mastery chain's steps for one weapon type or armour layer."""
    rungs: list[Rung] = []
    for row in rows:
        split = chain_and_step(row.skill)
        assert split is not None  # grouped by chain
        purchase = SkillPurchase(skill=row.skill, detail=detail)
        rungs.append((split[1].short, row.skill, purchase))

    return _ladder(title, None, rungs, state, engine)


def _levelled(row: SkillCost) -> bool:
    """Whether a row is bought level by level (e.g. Willpower, Create Talisman)."""
    return any(formula.kind in LEVELLED for formula in row.costs.values())


def _levels(row: SkillCost, state: CharacterState, engine: CostEngine) -> Ladder:
    """A levelled skill's levels: from its lowest (0 for school / Path skills, else
    1) to two beyond the highest owned, at least `SHOWN_LEVELS` of them."""
    base = skill_base_name(row.skill)
    lowest = 0 if base in ORDER_SKILLS else 1
    highest = state.highest_level(base) or 0
    top = max(lowest + SHOWN_LEVELS - 1, highest + 2)
    rungs = [
        (str(level), f"{base} {level}", SkillPurchase(skill=row.skill, level=level))
        for level in range(lowest, top + 1)
    ]
    formula = row.costs.get(state.classes[0])
    note = str(formula) if formula else None
    return _ladder(base, note, rungs, state, engine)


Rung = tuple[str, str, SkillPurchase]
"""A ladder step to be: its short label, its full name, and its purchase."""


def _ladder(
    title: str,
    note: str | None,
    rungs: list[Rung],
    state: CharacterState,
    engine: CostEngine,
) -> Ladder:
    """A ladder of these steps, as the character stands."""
    siblings = [normalise(purchase) for _, _, purchase in rungs]
    steps = [
        _step(label, name, purchase, siblings, state, engine)
        for label, name, purchase in rungs
    ]
    return Ladder(title=title, note=note, steps=steps)


def _step(
    label: str,
    name: str,
    purchase: SkillPurchase,
    siblings: list[Purchase],
    state: CharacterState,
    engine: CostEngine,
) -> Step:
    """One step as the character stands: owned (and how), or its price and any
    blocks and warnings: the cost engine's, and the replay's own checks that don't
    change the state (identity and limits, Path restrictions, prerequisites). A
    prerequisite that is another step of the same ladder (`siblings`) isn't one:
    choosing a step buys the steps below it."""
    held = state.find_owned(normalise(purchase))
    if held is not None and not held.lost:
        status = StepStatus.FREE if held.free is not None else StepStatus.OWNED
        return Step(
            label=label,
            name=name,
            purchase=purchase,
            status=status,
            cost=held.cost,
            index=held.index,
        )

    context = state.context()
    try:
        cost = engine.price(purchase, context).cost
    except NotPurchasableError as error:
        return Step(
            label=label,
            name=name,
            purchase=purchase,
            status=StepStatus.LOCKED,
            blocks=[str(error)],
        )

    findings = engine.check(purchase, context).findings
    wanted = normalise(purchase)
    replayed = [
        f
        for f in [
            *identity_findings(wanted, state, engine),
            *path_restriction_findings(wanted, state, engine),
            *prerequisite_findings(wanted, state, engine),
        ]
        if f.wanted is None or normalise(f.wanted) not in siblings
    ]
    every = [(f.severity, f.message) for f in [*findings, *replayed]]
    blocks = [message for severity, message in every if severity is Severity.BLOCK]
    warnings = [message for severity, message in every if severity is Severity.WARNING]
    return Step(
        label=label,
        name=name,
        purchase=purchase,
        status=StepStatus.LOCKED if blocks else StepStatus.AVAILABLE,
        cost=cost,
        blocks=blocks,
        warnings=warnings,
        request=any(f.check is Check.REQUEST for f in findings),
    )


def _stat_row(
    row: SkillCost, stat: ThresholdStat, state: CharacterState, engine: CostEngine
) -> StatRow:
    """A threshold stat: points bought, the next points' prices, and the events that
    bought them."""
    bought = [
        o
        for o in state.held()
        if isinstance(o.purchase, StatPurchase)
        and o.purchase.stat == stat
        and o.free is None
    ]
    before = state.stat_points(stat)
    context = state.context()
    try:
        costs = [
            engine.price(
                StatPurchase(stat=stat, bought_before=before + i), context
            ).cost
            for i in range(NEXT_POINTS)
        ]
    except NotPurchasableError:
        costs = []

    return StatRow(
        title=skill_base_name(row.skill),
        stat=stat,
        points=len(bought),
        next_costs=costs,
        indexes=[o.index for o in bought],
    )
