"""Replaying a character's timeline: CP and Rank, prices, findings, school order.

Each event is applied in order to a `CharacterState`. A purchase is priced and checked
with the state as it stood just before it (Rank, CP already spent, guild and Guild
Rank, school / Path / Sect order), then added. Breaking a hard rule doesn't stop the
replay: the event is still applied and the result carries a block, so a saved record is
never silently changed (user ruling). Warnings can be approved on the event.

Rules applied here (user rulings in `rules/PLAN.md`):

- Rank = total CP / 10 (rounded down); adjustments count only if they say so.
- MP convert at the rate for the Rank at the time (1 MP per CP up to Rank 10, then 2,
  3, ... per CP), point by point, so a spend can cross a band.
- Guild Rank = Rank - the Rank at joining (minimum 1); a guild joined at creation
  counts from Rank 0.
- School order: the first school-dependent purchase for a school makes it the next
  school. The first elemental school makes both its neighbours the next schools
  together and closes its opposite; the first of Light / Dark closes the other.
- Path: set at creation, or by the first miracle, ceremony level, Consecrate Item
  level or Read/Write Path Runes bought (Religion page, user ruling): that list's Path,
  or Nature for a Sect. Runes name the Path itself, so they can set a non-Principle
  Path. Later miracles must come from the Path or its Principles. Sect order works like
  school order; school Runes set the school order like any school-dependent skill.
- Prerequisites: the earlier steps of a skill chain, the previous level of a level
  skill, the earlier entries in a casting's row, Recognise Tracks for a trap's level,
  Favoured Weapon before Chosen Weapon, and a combined casting's parts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from ..engine import (
    CastingPurchase,
    CombinedPurchase,
    CostEngine,
    GuildMembership,
    NotPurchasableError,
    PricingContext,
    Purchase,
    Severity,
    SkillPurchase,
    StatPurchase,
)
from ..engine.base import ORDER_SKILLS, find_row
from ..rules.castings import CastingKind, CastingList, CastingListKind
from ..rules.dataset import DataSet
from ..rules.effects import TrainingAccess
from ..rules.formulas import FormulaKind
from ..rules.names import MASTERY_STEPS, skill_base_name
from ..rules.paths import (
    NATURE,
    group_schools,
    learnt_together,
    opposite_school,
    principles,
)
from .events import (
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
    SpendMP,
)


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class CharacterCheck(StrEnum):
    """Checks made by the timeline (the engine's own are `engine.Check`)."""

    PREREQUISITE = "prerequisite"
    NOT_ENOUGH_CP = "not_enough_cp"
    OPPOSING_SCHOOL = "opposing_school"
    NOT_YOUR_PATH = "not_your_path"
    NOT_PURCHASABLE = "not_purchasable"
    GUILD = "guild"
    """Joining while in a guild, leaving or choosing with none, an invalid choice."""
    MP_LEFT_OVER = "mp_left_over"


class EventFinding(_Model):
    """A block, warning or note on one event."""

    check: str
    """An `engine.Check` or `CharacterCheck` value."""
    severity: Severity
    message: str
    source: str | None = None
    approved: bool = False
    """A warning approved on the event."""


class EventResult(_Model):
    """What replaying one event gave."""

    index: int
    event: Event
    cost: int | None = None
    """CP spent by this event (purchases only)."""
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
class Owned:
    """A purchase the character has."""

    purchase: Purchase
    cost: int
    free: bool
    index: int
    """The event that bought it."""


@dataclass
class Membership:
    """The character's current guild."""

    guild: str
    joined_at_rank: int
    subtype: str | None = None
    choices: dict[str, list[str]] = field(default_factory=dict[str, list[str]])


@dataclass
class CharacterState:
    """The character after some events (mutated by the replay)."""

    race: str
    classes: list[str]
    background: str | None = None
    path: str | None = None
    cp_total: int = 0
    """CP that count towards Rank."""
    cp_bonus: int = 0
    """Extra CP to spend that don't count towards Rank."""
    cp_spent: int = 0
    mp_spent: int = 0
    guild: Membership | None = None
    former_guilds: list[str] = field(default_factory=list[str])
    owned: list[Owned] = field(default_factory=list[Owned])
    schools: list[list[str]] = field(default_factory=list[list[str]])
    """School order: each step lists the schools learnt together."""
    closed_schools: set[str] = field(default_factory=set[str])
    sects: list[str] = field(default_factory=list[str])

    @property
    def rank(self) -> int:
        """Character Rank: total CP / 10, rounded down."""
        return self.cp_total // 10

    @property
    def cp_available(self) -> int:
        """CP left to spend (bonus CP included)."""
        return self.cp_total + self.cp_bonus - self.cp_spent

    @property
    def guild_rank(self) -> int | None:
        """Guild Rank in the current guild: Rank since joining, at least 1."""
        if self.guild is None:
            return None
        return max(1, self.rank - self.guild.joined_at_rank)

    def casting_order(self) -> dict[str, int]:
        """List name -> order surcharge, from the schools, Path and Sects."""
        order = {
            name: surcharge
            for surcharge, step in enumerate(self.schools)
            for name in step
        }
        order.update({name: surcharge for surcharge, name in enumerate(self.sects)})
        if self.path is not None and self.path != NATURE:
            order[self.path] = 0
            for principle in principles(self.path):
                order.setdefault(principle, 1)
        return order

    def context(self) -> PricingContext:
        """The engine context for the next purchase."""
        guild = None
        if self.guild is not None:
            guild = GuildMembership(
                guild=self.guild.guild,
                guild_rank=self.guild_rank or 1,
                subtype=self.guild.subtype,
                choices=self.guild.choices,
            )
        return PricingContext(
            race=self.race,
            classes=self.classes,
            rank=self.rank,
            cp_spent=self.cp_spent,
            guild=guild,
            casting_order=self.casting_order(),
        )

    def owns(self, wanted: Purchase) -> bool:
        """Whether the character has this purchase (or, for a skill, that step / level
        of it, whatever was given in brackets)."""
        for owned in self.owned:
            have = owned.purchase
            if isinstance(wanted, CastingPurchase) and isinstance(
                have, CastingPurchase
            ):
                if (have.casting_list, have.entry) == (
                    wanted.casting_list,
                    wanted.entry,
                ):
                    return True
            if isinstance(wanted, SkillPurchase) and isinstance(have, SkillPurchase):
                same = skill_base_name(have.skill) == skill_base_name(wanted.skill)
                if (
                    same
                    and have.level == wanted.level
                    and wanted.casting_list in (None, have.casting_list)
                    and wanted.weapon_chain in (None, have.weapon_chain)
                ):
                    return True
        return False

    def stat_points(self, stat: str) -> int:
        """Points of a threshold stat bought with CP."""
        return sum(
            1
            for o in self.owned
            if isinstance(o.purchase, StatPurchase)
            and o.purchase.stat == stat
            and not o.free
        )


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


_RUNES = ("Read/Write School Runes", "Read/Write Path Runes")
"""Runes skills: bought for one school / Path / Sect, which they add to the order (and
the first Path Runes set the character's Path)."""


def mp_rate(cp_total: int) -> int:
    """MP per CP at this many total CP (Rank 2.1-10: 1, 10.1-20: 2, ...)."""
    return max(1, -(-cp_total // 100))


class Replayer:
    """Replays timelines against a data set and its curated guild effects."""

    def __init__(self, dataset: DataSet, engine: CostEngine) -> None:
        """Use this data set and the cost engine built from it."""
        self._dataset = dataset
        self._engine = engine

    def replay(self, character: Character) -> Replay:
        """Apply every event in order."""
        first = character.events[0]
        if not isinstance(first, Created):
            raise ValueError("a character's first event must be 'created'")
        if any(isinstance(e, Created) for e in character.events[1:]):
            raise ValueError("a character can only be created once")
        state = CharacterState(race=first.race, classes=list(first.classes))
        results = [self._apply(i, e, state) for i, e in enumerate(character.events)]
        return Replay(results=results, state=state)

    # Events ----------------------------------------------------------------------

    def _apply(self, index: int, event: Event, state: CharacterState) -> EventResult:
        """Apply one event, returning its result."""
        findings: list[EventFinding] = []
        cost: int | None = None
        if isinstance(event, Created):
            self._create(event, state, findings)
        elif isinstance(event, EarnCP):
            state.cp_total += event.cp
        elif isinstance(event, SpendMP):
            self._spend_mp(event, state, findings)
        elif isinstance(event, Adjustment):
            if event.counts_for_rank:
                state.cp_total += event.cp
            else:
                state.cp_bonus += event.cp
        elif isinstance(event, Buy | GrantFree):
            cost = self._purchase(index, event, state, findings)
        elif isinstance(event, JoinGuild):
            self._join(event, state, findings)
        elif isinstance(event, LeaveGuild):
            if state.guild is None:
                findings.append(_block(CharacterCheck.GUILD, "not in a guild"))
            else:
                state.former_guilds.append(state.guild.guild)
                state.guild = None
        else:
            self._choose(event, state, findings)
        return EventResult(index=index, event=event, cost=cost, findings=findings)

    def _create(
        self, event: Created, state: CharacterState, findings: list[EventFinding]
    ) -> None:
        """Set up the new character."""
        state.cp_total = event.cp
        state.background = event.background
        state.path = event.path
        if event.guild is not None:
            state.guild = Membership(
                guild=event.guild,
                joined_at_rank=0,
                subtype=event.guild_subtype,
                choices={k: list(v) for k, v in event.guild_choices.items()},
            )
        self._engine.race(state.context())  # unknown race / class combinations raise
        self._check_guild(state, findings)

    def _spend_mp(
        self, event: SpendMP, state: CharacterState, findings: list[EventFinding]
    ) -> None:
        """Convert MP into CP, point by point at the current rate."""
        left = event.mp
        while left >= mp_rate(state.cp_total):
            left -= mp_rate(state.cp_total)
            state.cp_total += 1
        state.mp_spent += event.mp - left
        if left:
            findings.append(
                EventFinding(
                    check=CharacterCheck.MP_LEFT_OVER,
                    severity=Severity.NOTE,
                    message=f"{left} MP left over (the next CP costs "
                    f"{mp_rate(state.cp_total)} MP)",
                )
            )

    def _join(
        self, event: JoinGuild, state: CharacterState, findings: list[EventFinding]
    ) -> None:
        """Join a guild."""
        if state.guild is not None:
            findings.append(
                _block(
                    CharacterCheck.GUILD,
                    f"still a member of {state.guild.guild}: leave it first",
                )
            )
            state.former_guilds.append(state.guild.guild)
        state.guild = Membership(
            guild=event.guild,
            joined_at_rank=state.rank,
            subtype=event.subtype,
            choices={k: list(v) for k, v in event.choices.items()},
        )
        self._check_guild(state, findings)

    def _choose(
        self, event: MakeChoice, state: CharacterState, findings: list[EventFinding]
    ) -> None:
        """Record a guild choice (an OutKingdom class section counts as the guild)."""
        if state.guild is None:
            section = self._engine.section(state.context())
            if section is None:
                findings.append(_block(CharacterCheck.GUILD, "not in a guild"))
                return
            state.guild = Membership(guild=section.curation.guild, joined_at_rank=0)
        state.guild.choices.setdefault(event.choice, []).append(event.option)
        self._check_guild(state, findings)

    def _check_guild(self, state: CharacterState, findings: list[EventFinding]) -> None:
        """A block if the guild, subtype or choices aren't valid for the character."""
        try:
            self._engine.section(state.context())
        except (KeyError, ValueError) as error:
            findings.append(_block(CharacterCheck.GUILD, str(error.args[0])))

    # Purchases -------------------------------------------------------------------

    def _purchase(
        self,
        index: int,
        event: Buy | GrantFree,
        state: CharacterState,
        findings: list[EventFinding],
    ) -> int:
        """Price, check and add a purchase; return the CP it cost."""
        purchase = event.purchase
        if isinstance(purchase, StatPurchase):
            purchase = purchase.model_copy(
                update={"bought_before": state.stat_points(purchase.stat)}
            )
        findings += self._order(purchase, state)
        findings += self._prerequisites(purchase, state)
        context = state.context()
        free = isinstance(event, GrantFree)
        cost = 0
        blocked = any(f.severity is Severity.BLOCK for f in findings)
        if not free:
            try:
                cost = self._engine.price(purchase, context).cost
                engine_findings = self._engine.check(purchase, context).findings
            except NotPurchasableError as error:
                findings.append(_block(CharacterCheck.NOT_PURCHASABLE, str(error)))
                engine_findings = []
            except ValueError:
                if not blocked:  # e.g. a miracle outside the Path has no order
                    raise
                engine_findings = []
            if event.cost_override is not None:
                cost = event.cost_override
            for finding in engine_findings:
                findings.append(
                    EventFinding(
                        check=finding.check.value,
                        severity=finding.severity,
                        message=finding.message,
                        source=finding.source,
                    )
                )
        state.owned.append(Owned(purchase=purchase, cost=cost, free=free, index=index))
        state.cp_spent += cost
        if state.cp_available < 0:
            findings.append(
                EventFinding(
                    check=CharacterCheck.NOT_ENOUGH_CP,
                    severity=Severity.WARNING,
                    message=f"{-state.cp_available} CP overspent",
                )
            )
        if isinstance(event, Buy):
            approved = {str(a) for a in event.approved}
            findings[:] = [
                f.model_copy(update={"approved": True})
                if f.severity is Severity.WARNING and f.check in approved
                else f
                for f in findings
            ]
        return cost

    # School / Path / Sect order ----------------------------------------------------

    def _order(self, purchase: Purchase, state: CharacterState) -> list[EventFinding]:
        """Update the school / Path / Sect order for this purchase; findings if the
        list is closed to the character."""
        casting_list = self._order_list(purchase)
        if casting_list is None:
            return []
        if casting_list.casting_kind is CastingKind.SPELL:
            return self._learn_school(casting_list.name, state)
        return self._follow(casting_list, state)

    def _order_list(self, purchase: Purchase) -> CastingList | None:
        """The school / Path / Sect a purchase belongs to, if any."""
        name: str | None = None
        if isinstance(purchase, CastingPurchase):
            casting_list = self._dataset.casting_list(purchase.casting_list)
            name = purchase.order_list or (
                casting_list.extends[0] if casting_list.extends else casting_list.name
            )
        elif isinstance(purchase, SkillPurchase):
            base = skill_base_name(purchase.skill)
            if base in _RUNES and purchase.casting_list is None:
                raise ValueError(f"{base} needs the casting_list it is for")
            if base in ORDER_SKILLS or base in _RUNES:
                name = purchase.casting_list
        if name is None:
            return None
        casting_list = self._dataset.casting_list(name)
        if casting_list.list_kind is CastingListKind.GUILD:
            return None  # a guild list that extends nothing: no order
        return casting_list

    def _learn_school(self, school: str, state: CharacterState) -> list[EventFinding]:
        """Add a school to the order if it's new."""
        known = {s for step in state.schools for s in step}
        if school in known:
            return []
        findings: list[EventFinding] = []
        if school in state.closed_schools and not self._guild_teaches(school, state):
            findings.append(
                _block(
                    CharacterCheck.OPPOSING_SCHOOL,
                    f"{school} is closed: its opposite "
                    f"{opposite_school(school)} was learnt first",
                )
            )
        state.schools.append([school])
        group = group_schools(school)
        if group and not known & group:  # the first school of its group
            opposite = opposite_school(school)
            if opposite is not None:
                state.closed_schools.add(opposite)
            neighbours = [n for n in learnt_together(school) if n not in known]
            if neighbours:
                state.schools.append(neighbours)
        return findings

    def _guild_teaches(self, school: str, state: CharacterState) -> bool:
        """Whether the guild opens a closed school (the Circle's opposing Elemental
        School, from a Guild Rank)."""
        return any(
            isinstance(e.effect, TrainingAccess)
            and e.effect.castings is not None
            and school in e.effect.castings.lists
            for e in self._engine.effects(state.context())
        )

    def _follow(
        self, casting_list: CastingList, state: CharacterState
    ) -> list[EventFinding]:
        """Check (and set, the first time) the Path for a miracle list."""
        name = casting_list.name
        is_sect = name in self._dataset.nature_sects and (
            casting_list.list_kind is CastingListKind.SECT or state.path == NATURE
        )
        if state.path is None:
            state.path = NATURE if is_sect else name
        if is_sect and state.path == NATURE:
            if name not in state.sects:
                state.sects.append(name)
            return []
        if name in {state.path, *principles(state.path)}:
            return []
        return [
            _block(
                CharacterCheck.NOT_YOUR_PATH,
                f"{name} miracles aren't open to a follower of {state.path}",
            )
        ]

    # Prerequisites ---------------------------------------------------------------

    def _prerequisites(
        self, purchase: Purchase, state: CharacterState
    ) -> list[EventFinding]:
        """Blocks for anything that must be owned first."""
        missing: list[str] = []
        if isinstance(purchase, SkillPurchase):
            missing = self._skill_prerequisites(purchase, state)
        elif isinstance(purchase, CastingPurchase):
            line = self._dataset.casting_list(purchase.casting_list).line_of(
                purchase.entry
            )
            for entry in line.entries:
                if entry.name == purchase.entry:
                    break
                earlier = CastingPurchase(
                    casting_list=purchase.casting_list, entry=entry.name
                )
                if not state.owns(earlier):
                    missing.append(entry.name)
        elif isinstance(purchase, CombinedPurchase):
            missing = [_name(p) for p in purchase.parts if not state.owns(p)]
        return [
            _block(CharacterCheck.PREREQUISITE, f"needs {name} first")
            for name in missing
        ]

    def _skill_prerequisites(
        self, purchase: SkillPurchase, state: CharacterState
    ) -> list[str]:
        """What a skill step or level needs first."""
        race = self._dataset.race(state.race)
        base = skill_base_name(purchase.skill)
        for step in MASTERY_STEPS[1:]:
            if base.endswith(f" {step}"):
                chain = base.removesuffix(f" {step}")
                previous = MASTERY_STEPS[MASTERY_STEPS.index(step) - 1]
                wanted = SkillPurchase(skill=f"{chain} {previous}")
                return [] if state.owns(wanted) else [wanted.skill]
        if base == "Chosen Weapon":
            wanted = SkillPurchase(
                skill="Favoured Weapon", weapon_chain=purchase.weapon_chain
            )
            return [] if state.owns(wanted) else ["Favoured Weapon for the same weapon"]
        if base == "Create Trap":
            tracks = SkillPurchase(
                skill=f"Recognise Tracks {MASTERY_STEPS[purchase.level]}"
            )
            return [] if state.owns(tracks) else [tracks.skill]
        kinds = {f.kind for f in find_row(race, purchase.skill).costs.values()}
        levelled = kinds & {
            FormulaKind.PER_LEVEL,
            FormulaKind.PLUS_LEVEL,
            FormulaKind.PRINCIPLES_TIMES_PLUS_LEVEL,
        }
        lowest = 0 if base in ORDER_SKILLS else 1
        if levelled and purchase.level > lowest:
            wanted = purchase.model_copy(update={"level": purchase.level - 1})
            if not state.owns(wanted):
                return [f"{_name(wanted)}"]
        return []


# Helpers -----------------------------------------------------------------------------


def _block(check: CharacterCheck, message: str) -> EventFinding:
    """A hard-rule finding."""
    return EventFinding(check=check, severity=Severity.BLOCK, message=message)


def _name(purchase: Purchase) -> str:
    """A short readable name for a purchase."""
    if isinstance(purchase, CastingPurchase):
        return purchase.entry
    if isinstance(purchase, SkillPurchase):
        where = f" ({purchase.casting_list})" if purchase.casting_list else ""
        level = f" {purchase.level}" if purchase.level else ""
        return f"{skill_base_name(purchase.skill)}{where}{level}"
    if isinstance(purchase, StatPurchase):
        return f"{purchase.stat.value} point"
    return purchase.skill
