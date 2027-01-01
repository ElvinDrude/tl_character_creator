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
mark it. Rows bought once per choice (Adepts, Favoured Weapons, traps, background
skills, Multicast ...) are listed with what's owned of them (`gui.choice_rows`).

The Magic and Religious tabs also offer castings, one school, Path or Sect at a
time (`CastingChoice`): its ritual and item skills by level, its Runes, and its
castings line by line, each line a ladder. A purchase from a list not in the order
yet is priced as the replay would price it, with the list added to the order.

No Qt here.
"""

from __future__ import annotations

import copy
from collections import Counter
from collections.abc import Sequence
from enum import StrEnum
from html import escape
from typing import NamedTuple

from pydantic import Field

from ..character import Buy, Created, FreeSource, GrantFree, Replay
from ..character.checks import GuildFree, guild_free_skill
from ..character.identity import buyable_again, normalise, trap_purchase
from ..character.purchases import order_findings, purchase_findings, unknown_name
from ..character.schools import order_list
from ..character.state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    FreeOrigin,
    block,
    purchase_name,
)
from ..engine import (
    ArmourDetail,
    CastingPurchase,
    Check,
    CombinedPurchase,
    CostEngine,
    Finding,
    NotPurchasableError,
    Purchase,
    Severity,
    SkillPurchase,
    StatPurchase,
    WeaponDetail,
)
from ..engine.details import Detail
from ..rules.castings import (
    RITUAL_SKILL,
    Availability,
    CastingKind,
    CastingLine,
    CastingList,
    CastingListKind,
)
from ..rules.effects import CastingListAccess
from ..rules.formulas import FormulaKind
from ..rules.frozen import FrozenModel
from ..rules.models import Race, SkillCost
from ..rules.names import MULTIPLIERS, chain_and_step, chain_title, skill_base_name
from ..rules.paths import NATURE, adjacent_paths, order_place, principles
from ..rules.skill_names import (
    ORDER_SKILLS,
    MasteryStep,
    SkillName,
)
from ..rules.stats import THRESHOLD_STATS, ThresholdStat
from ..rules.weapons import ARMOUR_CHAINS, weapon_types
from .choice_rows import ChoiceRow, Uses, choice_row, is_choice_row
from .glyphs import DASH, TIMES


class CastingSkills(NamedTuple):
    """The rows that buy one kind of casting and go with its lists."""

    learn: SkillName
    """Learn Spell / Learn Miracle: its category is the tab's."""
    levelled: tuple[SkillName, ...]
    """Bought by level for one list (Magic Ritual and Enchant Item; Religious
    Ceremony and Consecrate Item, for the Path or a Sect)."""
    runes: SkillName


CASTING_SKILLS = {
    CastingKind.SPELL: CastingSkills(
        SkillName.LEARN_SPELL,
        (SkillName.MAGIC_RITUAL, SkillName.ENCHANT_ITEM),
        SkillName.SCHOOL_RUNES,
    ),
    CastingKind.MIRACLE: CastingSkills(
        SkillName.LEARN_MIRACLE,
        (SkillName.RELIGIOUS_CEREMONY, SkillName.CONSECRATE_ITEM),
        SkillName.PATH_RUNES,
    ),
}
"""The rows the casting tabs offer list by list, by the kind of casting."""

CASTING_ROWS = frozenset(
    name
    for skills in CASTING_SKILLS.values()
    for name in (skills.learn, *skills.levelled, skills.runes)
)

TAB_TITLES = {"Religious": "Miracles"}
"""Tab titles that aren't the race table's category name."""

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
    """Bought on the timeline, or taken there as a guild's free skill (it can be
    removed)."""
    FREE = "free"
    """Owned for nothing: the race's, Kingdom Favour's or another grant (not removed
    here)."""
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
    level: int | None = None
    """A casting's level (its label is its own name's part, e.g. "4" of "Fire Dart
    4")."""
    rank: int | None = None
    """The Rank it needs, if that's what blocks it (Rank to learn)."""
    free: GuildFree | None = None
    """The guild's free skill it would be taken as, if one covers it (e.g. a Warden's
    first Armour Proficiency): choosing it takes it free (`event`)."""
    bought_cost: int | None = None
    """For a step a free skill covers, what it costs bought (in a click of several
    steps, the free skill may be used up before it: `Ladder.events`)."""

    def paid(self, free: bool) -> int | None:
        """What it costs had as `free` says (a step a free skill covers, bought:
        its bought cost); None if it can't be bought."""
        if free:
            return 0

        return self.bought_cost if self.free is not None else self.cost

    @property
    def owned(self) -> bool:
        """Whether it's owned (bought or free)."""
        return self.status in (StepStatus.OWNED, StepStatus.FREE)

    @property
    def tag(self) -> str:
        """Its corner tag, the most serious first: "R40" (needs Rank 40), "LOCK"
        (blocked otherwise), "REF" (a request to the Character Ref), "!" (another
        warning to approve), or none (owned, or nothing to say)."""
        if self.owned:
            return ""

        if self.status is StepStatus.LOCKED:
            return f"R{self.rank}" if self.rank is not None else "LOCK"

        if self.request:
            return "REF"

        return "!" if self.warnings else ""

    def event(self) -> Buy | GrantFree:
        """The event that gets it: taken as the guild's free skill (a `GrantFree`
        from the guild), else bought."""
        if self.free is not None:
            return GrantFree(purchase=self.purchase, source=FreeSource.GUILD)

        return Buy(purchase=self.purchase)


class Taking(StrEnum):
    """How a step would be had, which decides its price and checks."""

    OFFERED = "offered"
    """As the guild's free skill if one covers it (`Step.free`), else bought."""
    BOUGHT = "bought"
    """Bought, even if the guild's free skill covers it (e.g. an earlier level on a
    card takes the last one)."""
    GRANTED = "granted"
    """Free another way (e.g. a free background level): checked as the replay checks
    a `GrantFree` (no price, no access checks)."""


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

    def events(self, index: int) -> list[Buy | GrantFree]:
        """The events choosing step `index` adds (`to_buy`): each step taken as the
        guild's free skill while that free skill has some left, else bought."""
        used: Counter[str] = Counter()
        events: list[Buy | GrantFree] = []
        for step in self.to_buy(index):
            free = step.free
            if free is not None and used[free.entitlement] < free.left:
                used[free.entitlement] += 1
                events.append(step.event())
            else:
                events.append(Buy(purchase=step.purchase))

        return events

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


class CastingChoice(FrozenModel):
    """A school, Path or Sect a casting tab can show."""

    name: str
    order: int | None
    """Its order surcharge (0: primary, or the Path's own list); None: not in the
    order yet."""
    blocks: list[str] = Field(default_factory=list[str])
    """Why its castings can't be bought (e.g. a school closed by its opposite, a
    miracle list outside the Path)."""
    place: str = ""
    """Where it stands in the order, in short, for its button (e.g. "Secondary",
    "Principle +1", "Not learnt", "Blocked")."""
    note: str = ""
    """Where it stands in the order (e.g. "Secondary (order +1)."), or that it's
    blocked."""
    ritual: int | None = None
    """Its highest Magic Ritual / Religious Ceremony level owned."""
    owned: int = 0
    """Purchases owned for it: castings, ritual and item levels, Runes."""


class Section(FrozenModel):
    """A heading over some ladders (e.g. a school's spells)."""

    title: str
    note: str | None = None
    ladders: list[Ladder]


class SkillTab(FrozenModel):
    """One category of the race's skill table. A casting tab also has the lists it
    can show (`lists`), and the one shown's ladders (`sections`)."""

    category: str
    ladders: list[Ladder]
    stats: list[StatRow] = Field(default_factory=list[StatRow])
    choice_rows: list[ChoiceRow] = Field(default_factory=list[ChoiceRow])
    """Rows bought once per choice (Adepts, Favoured Weapons, traps ...)."""
    elsewhere: list[str] = Field(default_factory=list[str])
    """Rows of this category not offered here (priced in a way the tabs don't
    handle; none at present)."""
    kind: CastingKind | None = None
    """The castings the tab offers, if any."""
    path: str | None = None
    """The character's Path (a miracle tab: it decides the lists)."""
    created_path: str | None = None
    """The Path set at creation, which the miracle tab's Path picker shows and sets
    (None: set by the first miracle; a later Path change leaves it)."""
    lists: list[CastingChoice] = Field(default_factory=list[CastingChoice])
    """A casting tab's lists to choose from (schools, the Path's lists, Sects)."""
    chosen: str | None = None
    """The list shown (one of `lists`)."""
    sections: list[Section] = Field(default_factory=list[Section])
    """The ladders of the list shown (and, for miracles, the Path's)."""

    @property
    def owned(self) -> int:
        """Steps owned (bought or free), with every list's purchases; stat points
        aren't counted."""
        steps = sum(s.owned for ladder in self.ladders for s in ladder.steps)
        listed = sum(choice.owned for choice in self.lists)
        if self.kind is None:  # a casting tab's sections are counted by its lists
            listed += sum(
                s.owned
                for section in self.sections
                for ladder in section.ladders
                for s in ladder.steps
            )

        return steps + listed + sum(len(row.bought) for row in self.choice_rows)


def skill_tabs(replay: Replay, engine: CostEngine) -> list[SkillTab]:
    """The race's skill table, category by category, for the character as replayed."""
    race = engine.dataset.race(replay.state.race)
    return [skill_tab(replay, engine, category) for category in categories(race)]


def categories(race: Race) -> list[str]:
    """The categories of a race's skill table, in its order."""
    return list(dict.fromkeys(row.category for row in race.skills))


def skill_tab(
    replay: Replay, engine: CostEngine, category: str, chosen: str | None = None
) -> SkillTab:
    """One category of the race's skill table, for the character as replayed. A
    casting tab shows the list `chosen` (if it's one it offers; else its first)."""
    state = replay.state
    race = engine.dataset.race(state.race)
    tab = _tab(category, race, state, engine)
    kind = casting_kind(race, category)
    if kind is None:
        return tab

    created = replay.results[0].event
    path = created.path if isinstance(created, Created) else None
    casting = _casting_tab(tab, kind, chosen, race, state, engine)
    return casting.model_copy(update={"created_path": path})


def tab_title(category: str) -> str:
    """A category's tab title: its own name, but "Miracles" for Religious (user,
    2026-12-28)."""
    return TAB_TITLES.get(category, category)


def casting_kind(race: Race, category: str) -> CastingKind | None:
    """The kind of casting a category offers (its Learn Spell / Learn Miracle
    row's), if any."""
    for kind, skills in CASTING_SKILLS.items():
        if race.skill(skills.learn).category == category:
            return kind

    return None


def offer(
    purchase: Purchase,
    name: str,
    replay: Replay,
    engine: CostEngine,
    siblings: Sequence[Purchase] = (),
    *,
    taking: Taking = Taking.OFFERED,
) -> Step:
    """A purchase the character might make, as a step: owned already, or its
    price and any blocks and warnings, as the replay would find them (e.g. for a
    choice row's card). A purchase that may be owned again (an Adept's use, Lethal
    Strike, an unnamed Favoured Weapon) is never owned already: it's the next one,
    priced and checked as one (a second Through needs a second Piercing).
    `siblings`: bought with it, so not missing prerequisites (e.g. a background
    skill's lower levels); `taking`: how it would be had (e.g. as a free
    background level)."""
    again = buyable_again(purchase)
    others = [normalise(p) for p in siblings]
    return _step(
        Rung("", name, purchase),
        others,
        replay.state,
        engine,
        again=again,
        taking=taking,
    )


def casting_place(
    purchase: Purchase, replay: Replay, engine: CostEngine
) -> tuple[str, str] | None:
    """The casting tab (its category) and list a purchase is shown under, if
    any (e.g. Fire Dart 4: ("Magic", "Fire"))."""
    listed = list_of(purchase, engine)
    if listed is None:
        return None

    kind = engine.dataset.casting_list(listed).casting_kind
    race = engine.dataset.race(replay.state.race)
    return race.skill(CASTING_SKILLS[kind].learn).category, listed


def list_of(purchase: Purchase, engine: CostEngine) -> str | None:
    """The school, Path or Sect a purchase is shown under in a casting tab, if
    any (`order_list`: a guild list's, the list it extends)."""
    try:
        listed = order_list(purchase, engine)
    except (KeyError, ValueError):  # a name the rules don't have
        return None

    if listed is None or listed.casting_kind not in CASTING_SKILLS:
        return None

    return listed.name


def owned_counts(replay: Replay, engine: CostEngine) -> dict[str, int]:
    """The steps owned in each category (what `SkillTab.owned` counts), worked out
    from what the character holds, without pricing anything: for the tab labels of
    tabs not built yet."""
    state = replay.state
    race = engine.dataset.race(state.race)
    counts = dict.fromkeys(categories(race), 0)
    for held in state.held():
        purchase = held.purchase
        listed = list_of(purchase, engine)
        if listed is not None:
            kind = engine.dataset.casting_list(listed).casting_kind
            counts[race.skill(CASTING_SKILLS[kind].learn).category] += 1
            continue

        if not isinstance(purchase, SkillPurchase | CombinedPurchase):
            continue

        try:
            row = race.skill(purchase.skill)
        except KeyError:  # a name the rules don't have (a block on its event)
            continue

        trap = skill_base_name(row.skill) == SkillName.CREATE_TRAP
        shown = trap or is_choice_row(row) or not _offered_elsewhere(row)
        if shown and skill_base_name(row.skill) not in CASTING_ROWS:
            counts[row.category] += 1

    return counts


def _tab(
    category: str, race: Race, state: CharacterState, engine: CostEngine
) -> SkillTab:
    """One category's ladders, stat rows, rows bought once per choice, and any
    rows offered elsewhere."""
    rows = [row for row in race.skills if row.category == category]
    ladders: list[Ladder] = []
    stats: list[StatRow] = []
    choices: list[ChoiceRow] = []
    sections: list[Section] = []
    elsewhere: list[str] = []
    grouped: dict[str, list[SkillCost]] = {}
    for row in rows:
        base = skill_base_name(row.skill)
        stat = THRESHOLD_STATS.get(base)
        if stat is not None:
            stats.append(_stat_row(row, stat, state, engine))
        elif base in CASTING_ROWS:
            continue  # the casting tab's lists offer it
        elif is_choice_row(row):
            choices.append(_priced_uses(choice_row(row, state, engine), state, engine))
        elif base == SkillName.CREATE_TRAP:
            sections.append(_traps(row, state, engine))
        elif _offered_elsewhere(row):
            elsewhere.append(base)
        else:
            grouped.setdefault(_group(row), []).append(row)

    for group in grouped.values():
        ladders += _ladders(group, race, state, engine)

    return SkillTab(
        category=category,
        ladders=ladders,
        stats=stats,
        choice_rows=choices,
        sections=sections,
        elsewhere=elsewhere,
    )


def _traps(row: SkillCost, state: CharacterState, engine: CostEngine) -> Section:
    """Create Trap as the trap table, line by line, as castings are shown (too
    many for a list to choose from; user, 2026-12-29): each trap at its level."""
    ladders: list[Ladder] = []
    traps = engine.dataset.traps
    for line in traps.lines:
        title, labels = line_labels(traps, line)
        rungs = [
            Rung(label, entry.name, trap_purchase(entry.name, engine), entry.level)
            for label, entry in zip(labels, line.entries, strict=True)
        ]
        ladders.append(_ladder(title, None, rungs, state, engine))

    return Section(title="Traps", note=row.cost_text(state.classes), ladders=ladders)


def _priced_uses(
    row: ChoiceRow, state: CharacterState, engine: CostEngine
) -> ChoiceRow:
    """A row bought again and again, with what one more of each use would cost
    (or why it can't be bought: a second Through needs a second Piercing)."""
    if not row.uses:
        return row

    priced: list[Uses] = []
    for uses in row.uses:
        rung = Rung("", uses.name, uses.purchase)  # "+" buys one more, never free
        step = _step(rung, [], state, engine, again=True, taking=Taking.BOUGHT)
        priced.append(
            uses.model_copy(
                update={
                    "next_cost": step.cost if not step.blocks else None,
                    "next_blocks": step.blocks,
                    "next_warnings": step.warnings,
                }
            )
        )

    return row.model_copy(update={"uses": priced})


def _offered_elsewhere(row: SkillCost) -> bool:
    """Whether a row is priced in a way a ladder can't show (a variable cost, "as"
    another skill, per level of what it's for); the choice rows and the casting
    rows are such rows, offered their own way."""
    kinds = {formula.kind for formula in row.costs.values()}
    odd = {FormulaKind.VARIABLE, FormulaKind.AS_SKILL, FormulaKind.TIMES_LEVEL_PLUS}
    return bool(kinds & odd)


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
        Rung(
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
    """A mastery chain's steps for one weapon type or armour layer, each named
    with its type or layer if it has one (e.g. "1H Weapon Proficiency (1H Blunt)",
    not the 1H Sharp step's name too)."""
    rungs: list[Rung] = []
    for row in rows:
        split = chain_and_step(row.skill)
        assert split is not None  # grouped by chain
        purchase = SkillPurchase(skill=row.skill, detail=detail)
        rungs.append(Rung(split[1].short, purchase_name(purchase), purchase))

    return _ladder(title, None, rungs, state, engine)


def _levelled(row: SkillCost) -> bool:
    """Whether a row is bought level by level (e.g. Willpower, Create Talisman)."""
    return any(formula.kind in LEVELLED for formula in row.costs.values())


def _levels(
    row: SkillCost,
    state: CharacterState,
    engine: CostEngine,
    casting_list: str | None = None,
) -> Ladder:
    """A levelled skill's levels (for `casting_list`, e.g. Magic Ritual for Fire):
    from its lowest (0 for school / Path skills, else 1) to two beyond the highest
    owned, at least `SHOWN_LEVELS` of them."""
    base = skill_base_name(row.skill)
    lowest = 0 if base in ORDER_SKILLS else 1
    highest = state.highest_level(base, casting_list) or 0
    top = max(lowest + SHOWN_LEVELS - 1, highest + 2)
    named = f"{base} ({casting_list})" if casting_list else base
    rungs = [
        Rung(
            str(level),
            f"{named} {level}",
            SkillPurchase(skill=row.skill, level=level, casting_list=casting_list),
        )
        for level in range(lowest, top + 1)
    ]
    return _ladder(base, row.cost_text(state.classes), rungs, state, engine)


class Rung(NamedTuple):
    """A ladder step to be."""

    label: str
    name: str
    purchase: Purchase
    level: int | None = None
    """A casting's level."""


def _ladder(
    title: str,
    note: str | None,
    rungs: list[Rung],
    state: CharacterState,
    engine: CostEngine,
) -> Ladder:
    """A ladder of these steps, as the character stands."""
    siblings = [normalise(rung.purchase) for rung in rungs]
    steps = [_step(rung, siblings, state, engine) for rung in rungs]
    return Ladder(title=title, note=note, steps=steps)


def _step(
    rung: Rung,
    siblings: list[Purchase],
    state: CharacterState,
    engine: CostEngine,
    *,
    again: bool = False,
    taking: Taking = Taking.OFFERED,
) -> Step:
    """One step as the character stands: owned (and how), or its price and any
    blocks and warnings: the cost engine's, and the replay's own checks made before
    pricing (`purchase_findings`, on a copy of the state: the order, Forms, the
    Principles' alternation ...). A prerequisite that is another step of the same
    ladder (`siblings`) isn't one: choosing a step buys the steps below it. A step
    one of the guild's free skills covers (e.g. a Warden's first Armour Proficiency)
    costs nothing (`Step.free`), and is checked as the replay checks a `GrantFree`:
    no price and no access checks (training, requests).
    `again`: priced as one more use even if owned (`repeatable`); `taking`: how it
    would be had."""
    label, name, purchase, level = rung
    held = None if again else state.find_owned(normalise(purchase))
    if held is not None and not held.lost:
        on_timeline = held.free in (None, FreeOrigin.GUILD)
        status = StepStatus.OWNED if on_timeline else StepStatus.FREE
        return Step(
            label=label,
            name=name,
            purchase=purchase,
            status=status,
            cost=held.cost,
            index=held.index,
            level=level,
        )

    wanted = normalise(purchase)
    state = _trial(state)
    checked = _checked(wanted, state, engine)
    free = guild_free_skill(wanted, state, engine) if taking is Taking.OFFERED else None
    findings: list[Finding] = []
    cost = 0
    if free is None and taking is not Taking.GRANTED:
        context = state.context()
        try:
            cost = engine.price(purchase, context).cost
        except (NotPurchasableError, ValueError) as error:  # ValueError: no order
            refused = [f.message for f in checked if f.severity is Severity.BLOCK]
            return Step(
                label=label,
                name=name,
                purchase=purchase,
                status=StepStatus.LOCKED,
                blocks=refused or [str(error)],
                level=level,
            )

        findings = engine.check(purchase, context).findings

    bought_cost = None
    if free is not None:  # priced too, in case the free skill is used up first
        try:
            bought_cost = engine.price(purchase, state.context()).cost
        except (NotPurchasableError, ValueError):
            bought_cost = None

    replayed = [
        f for f in checked if f.wanted is None or normalise(f.wanted) not in siblings
    ]
    every = [(f.severity, f.message) for f in [*findings, *replayed]]
    blocks = [message for severity, message in every if severity is Severity.BLOCK]
    warnings = [message for severity, message in every if severity is Severity.WARNING]
    ranks = [f.rank for f in findings if f.check is Check.RANK_TO_LEARN and f.rank]
    return Step(
        label=label,
        name=name,
        purchase=purchase,
        status=StepStatus.LOCKED if blocks else StepStatus.AVAILABLE,
        cost=cost,
        blocks=blocks,
        warnings=warnings,
        request=any(f.check is Check.REQUEST for f in findings),
        level=level,
        rank=max(ranks) if ranks else None,
        free=free,
        bought_cost=bought_cost,
    )


def _trial(state: CharacterState) -> CharacterState:
    """A copy of the state for checking a purchase on: everything the checks
    before pricing change (`purchase_findings`: the school order, the Sects, the
    Path, the Principles' rebalancing) is its own."""
    trial = copy.copy(state)
    trial.schools = [list(step) for step in state.schools]
    trial.closed_schools = set(state.closed_schools)
    trial.sects = list(state.sects)
    return trial


def _checked(
    purchase: Purchase, trial: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """The replay's checks of `purchase` before pricing (`purchase_findings`),
    made on `trial` (a copy: `_trial`), which they leave as the replay would price
    it in (e.g. with its school added to the order); a block for a name the rules
    don't have, as the replay's."""
    unknown = unknown_name(purchase, trial, engine)
    if unknown is not None:
        return [block(CharacterCheck.UNKNOWN_NAME, unknown)]

    return purchase_findings(purchase, trial, engine)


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


def _casting_tab(
    tab: SkillTab,
    kind: CastingKind,
    chosen: str | None,
    race: Race,
    state: CharacterState,
    engine: CostEngine,
) -> SkillTab:
    """A casting tab: the category's other rows (`tab`), the lists it can show, and
    the ladders of the one `chosen` (else the first)."""
    choices = casting_choices(kind, state, engine)
    names = [choice.name for choice in choices]
    shown = chosen if chosen in names else (names[0] if names else None)
    skills = CASTING_SKILLS[kind]
    rows = {skill_base_name(row.skill): row for row in race.skills}
    sections: list[Section] = []
    path = state.path if kind is CastingKind.MIRACLE else None
    own = shown if kind is CastingKind.SPELL or path == NATURE else path
    if own is not None:  # a school's or Sect's skills, or the Path's
        ladders = [
            _levels(rows[name], state, engine, own)
            for name in skills.levelled
            if name in rows
        ]
        runes = [own]
        if kind is CastingKind.MIRACLE and path != NATURE:
            runes += adjacent_paths(own)  # each needs the Path's own Runes first

        if skills.runes in rows:
            ladders += [
                _runes(rows[skills.runes], name, state, engine) for name in runes
            ]

        sections.append(Section(title=f"{own}: {_skills_title(kind)}", ladders=ladders))

    if shown is not None:
        casting_list = engine.dataset.casting_list(shown)
        title = f"{shown} {'spells' if kind is CastingKind.SPELL else 'miracles'}"
        sections.append(
            Section(
                title=title,
                note=choices[names.index(shown)].note,
                ladders=_castings(casting_list, state, engine),
            )
        )

    return tab.model_copy(
        update={
            "kind": kind,
            "path": path,
            "lists": choices,
            "chosen": shown,
            "sections": sections,
        }
    )


def _skills_title(kind: CastingKind) -> str:
    """The heading over a list's own skills."""
    if kind is CastingKind.SPELL:
        return "ritual level, enchanting and runes"

    return "ceremony level, consecrating and runes"


def _order_place(order: int | None, blocks: list[str], path: str | None) -> str:
    """Where a list stands in the order, in short (see `CastingChoice.place`)."""
    if blocks:
        return "Blocked"

    if order is None:
        return "Not learnt"

    if path not in (None, NATURE):
        return "The Path" if order == 0 else f"Principle +{order}"

    return order_place(order)


def _order_note(order: int | None, blocks: list[str], path: str | None) -> str:
    """Where a list stands in the order (its surcharge, `order`), which adds to
    what its castings cost; or that it's blocked."""
    if blocks:
        return f"Blocked: {'; '.join(blocks)}."

    if order is None:
        return "Not learnt yet: the first purchase adds it to the order."

    if path not in (None, NATURE):
        if order == 0:
            return "The Path's own list."

        return f"A Principle of {path}: learnt {order} level higher."

    return f"{order_place(order)} (order +{order})."


def casting_choices(
    kind: CastingKind, state: CharacterState, engine: CostEngine
) -> list[CastingChoice]:
    """The lists a casting tab can show: schools (or a Path's lists, or Sects) in
    their order, then those not learnt yet that are open to the character, then any
    other with purchases (e.g. a miracle bought outside the Path)."""
    data = engine.dataset
    if kind is CastingKind.SPELL:
        names = [school for step in state.schools for school in step]
        names += [
            c.name
            for c in data.castings
            if c.casting_kind is kind
            and c.list_kind is CastingListKind.SCHOOL
            and _open(c, state, engine)
        ]
    elif state.path == NATURE:
        names = [
            *state.sects,
            *(
                c.name
                for c in data.castings
                if c.list_kind is CastingListKind.SECT and _open(c, state, engine)
            ),
        ]
    elif state.path is not None:
        names = [state.path, *principles(state.path)]
    else:
        names = []

    owned = Counter(list_of(held.purchase, engine) for held in state.held())
    names += [
        name
        for name in owned
        if name is not None and data.casting_list(name).casting_kind is kind
    ]
    order = state.casting_order()
    ritual = RITUAL_SKILL[kind]
    path = state.path if kind is CastingKind.MIRACLE else None
    chosen: list[CastingChoice] = []
    for name in dict.fromkeys(names):
        blocks = _list_blocks(data.casting_list(name), state, engine)
        chosen.append(
            CastingChoice(
                name=name,
                order=order.get(name),
                blocks=blocks,
                place=_order_place(order.get(name), blocks, path),
                note=_order_note(order.get(name), blocks, path),
                ritual=state.highest_level(ritual, name),
                owned=owned[name],
            )
        )

    return chosen


def _list_blocks(
    casting_list: CastingList, state: CharacterState, engine: CostEngine
) -> list[str]:
    """Why a list's castings can't be bought, whatever the casting: the replay's
    order findings on its first casting (e.g. "Water is closed: its opposite Fire
    was learnt first")."""
    if not casting_list.entries:
        return []

    first = CastingPurchase(
        casting_list=casting_list.name, entry=casting_list.entries[0].name
    )
    findings = order_findings(first, _trial(state), engine)
    return [f.message for f in findings if f.severity is Severity.BLOCK]


def _open(casting_list: CastingList, state: CharacterState, engine: CostEngine) -> bool:
    """Whether a list is open to the character: a player list, or a guild's while
    in that guild (`_in_guild`) or granted by the guild (`CastingListAccess`, as
    the engine allows it)."""
    if casting_list.availability is Availability.PLAYER:
        return True

    if casting_list.availability is not Availability.GUILD_ONLY:
        return False

    return _in_guild(casting_list, state) or any(
        isinstance(active.effect, CastingListAccess)
        and active.effect.casting_list == casting_list.name
        for active in engine.effects(state.context())
    )


def _runes(
    row: SkillCost, casting_list: str, state: CharacterState, engine: CostEngine
) -> Ladder:
    """Read / Write Runes for one list, as a ladder of one."""
    base = skill_base_name(row.skill)
    name = f"{base} ({casting_list})"
    purchase = SkillPurchase(skill=row.skill, casting_list=casting_list)
    return _ladder(name, None, [Rung("", name, purchase)], state, engine)


def _castings(
    casting_list: CastingList, state: CharacterState, engine: CostEngine
) -> list[Ladder]:
    """A list's castings, line by line, then those of guild lists that extend it
    (while in the guild)."""
    ladders = [
        _line(casting_list, line, None, state, engine) for line in casting_list.lines
    ]
    for extra in extending(casting_list, state, engine):
        order = casting_list.name if len(extra.extends) > 1 else None
        ladders += [_line(extra, line, order, state, engine) for line in extra.lines]

    return ladders


def extending(
    casting_list: CastingList, state: CharacterState, engine: CostEngine
) -> list[CastingList]:
    """The guild lists extending a list, while the character is in the guild (or
    the part of it) teaching them."""
    return [
        extra
        for extra in engine.dataset.castings
        if extra.list_kind is CastingListKind.GUILD
        and casting_list.name in extra.extends
        and _in_guild(extra, state)
    ]


def _in_guild(casting_list: CastingList, state: CharacterState) -> bool:
    """Whether the character is in the guild (or the part of it) teaching a guild
    list."""
    guild = state.guild
    return guild is not None and casting_list.taught_by(guild.guild, guild.subtype)


_STEP_NAMES = {step.value: step.short for step in MasteryStep}
"""Mastery steps' short labels, by their names (e.g. "Proficiency": "Prof")."""


def _casting_label(name: str, chains: list[str], multiplied: bool) -> str:
    """A casting's label in its line: in a line of one chain, its name without the
    chain's words (e.g. "2" of "Fire Dart 2", "(T)" of "Grip (T)"), else its whole
    name; a multiplier as a factor (e.g. "Double Grip (T)": "x2 (T)", with
    `TIMES`), and the plain step of a `multiplied` line "x1" (e.g. Strength, before
    Double
    Strength)."""
    label = name
    if len(chains) == 1:
        chain = chains[0].split()
        rest = " ".join(word for word in name.split() if word not in chain)
        label = rest or (f"{TIMES}1" if multiplied else name)

    if label in _STEP_NAMES:  # a mastery step (e.g. Disable Trap Proficiency)
        return _STEP_NAMES[label]

    first, _, rest = label.partition(" ")
    if first in MULTIPLIERS:
        return f"{TIMES}{MULTIPLIERS.index(first) + 1} {rest}".strip()

    return label


def _line(
    casting_list: CastingList,
    line: CastingLine,
    order: str | None,
    state: CharacterState,
    engine: CostEngine,
) -> Ladder:
    """One line of castings (each needs those before it) as a ladder. A line of
    one chain is titled by it, its steps labelled by the rest of their names (e.g.
    "Fire Dart", "2", "4" ...); a line of several chains is titled by them all
    (e.g. "Ignite / Combust"), its steps by their full names (`_casting_label`).
    A guild list's line names the list. `order`: the list whose surcharge
    applies (a guild list extending several)."""
    title, labels = line_labels(casting_list, line)
    rungs = [
        Rung(
            label,
            entry.name,
            CastingPurchase(
                casting_list=casting_list.name, entry=entry.name, order_list=order
            ),
            entry.level,
        )
        for entry, label in zip(line.entries, labels, strict=True)
    ]
    return _ladder(title, None, rungs, state, engine)


def cost_text(cost: int | None) -> str:
    """A price in words: "5 CP", or a dash for one that can't be bought."""
    return DASH if cost is None else f"{cost} CP"


def finding_lines(blocks: Sequence[str], warnings: Sequence[str]) -> list[str]:
    """Why something can't be bought, and what buying it needs approved, as lines
    of rich text (escaped: a message may hold "<")."""
    return [
        *(f"Blocked: {escape(b)}" for b in blocks),
        *(f"Needs approval: {escape(w)}" for w in warnings),
    ]


def line_labels(casting_list: CastingList, line: CastingLine) -> tuple[str, list[str]]:
    """A line's title and its castings' labels (see `_line`): "Fire Dart" with "2",
    "4" ...; "Ignite / Combust" with the full names; a guild list's line names the
    list."""
    chains = list(dict.fromkeys(chain_title(entry.name) for entry in line.entries))
    title = " / ".join(chains)
    if casting_list.list_kind is CastingListKind.GUILD:
        title = f"{title} ({casting_list.name})"

    multiplied = any(entry.name.split()[0] in MULTIPLIERS for entry in line.entries)
    labels = [_casting_label(e.name, chains, multiplied) for e in line.entries]
    return title, labels
