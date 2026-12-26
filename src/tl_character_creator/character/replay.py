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
  Path. Later miracles must come from the Path or its Principles. Religious Ceremony
  and Consecrate Item are for the Path itself (or a Sect) only, except an Artificer's
  Consecrate Item for an adjacent Path (+1 surcharge); p must be the Path's number of
  Principles. Path Runes: the Path's own first, then those of the Paths beside it.
  Sect order works like school order; school Runes set the school order like any
  school-dependent skill.
- Multicast / Combined Prayer / Multitrap: the CP actually paid for the parts.
- Prerequisites: the earlier steps of a skill chain, the previous level of a level
  skill (not Adepts: each is one ability at its own level), the earlier entries in a
  casting's row, Recognise Tracks for a trap's level, Favoured Weapon before Chosen
  Weapon, and a combined casting's parts.
- Prerequisites stated in casting descriptions (`rules.prerequisites`) as well as the
  row chain.
- Path changes: +1 CP on every later class-based price per change; miracles (and
  ceremonies, consecrations, runes) for lists the new Path lacks are marked lost; until
  the new Principles are balanced, other purchases get a warning.
- Surcharge reductions (Circle / Druids): one per `every` Guild Ranks, for a list
  learnt before that Guild Rank, taken before the next step (warnings otherwise);
  they lower that list's surcharge for later purchases while in the guild.
- Barbarian companions (Fetch / Spirit Guide), a Witch Doctor's one school and school
  changes: see `companions`.
- Guild requirements, school balance, Principle alternation and free-skill
  entitlements: see `checks`; guild group ranks: see `ranks`. The character sheet's
  numbers: see `stats`.
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from ..engine import (
    CastingPurchase,
    CombinedPurchase,
    CostEngine,
    NotPurchasableError,
    Price,
    Purchase,
    Severity,
    SkillPurchase,
    StatPurchase,
)
from ..engine.base import ORDER_SKILLS, PRINCIPLE_SKILLS, find_row
from ..engine.details import BACKGROUND_ROW, BackgroundDetail
from ..rules.backgrounds import BACKGROUND_LEVELS
from ..rules.castings import CastingKind, CastingList, CastingListKind
from ..rules.changelog import ChangeKind
from ..rules.dataset import DataSet
from ..rules.effects import Choice, OrderSurchargeReduction, TrainingAccess
from ..rules.formulas import FormulaKind, Free
from ..rules.names import MASTERY_STEPS, skill_base_name
from ..rules.paths import (
    NATURE,
    PATHS,
    adjacent_paths,
    group_schools,
    learnt_together,
    opposite_school,
    principles,
)
from ..rules.prerequisites import CastingRequirement, stated_prerequisites
from ..rules.skill_names import MasteryStep, SkillChain, SkillName, chain_step
from .changes import change_stat, remove_purchases, servant_sacrifice
from .checks import (
    alternation_findings,
    barred_path_findings,
    choose_background,
    first_joining_choices,
    free_skill_findings,
    joining_findings,
    leaving_findings,
    membership_findings,
    path_balance_findings,
    path_restriction_findings,
    primary_only_findings,
    principle_counts,
    school_balance_findings,
)
from .choices import pick_findings
from .companions import (
    improve_companion,
    lose_old_school,
    one_school_findings,
    school_change_findings,
)
from .created import created_purchase_findings, gain_created_casting
from .events import (
    AdeptSkill,
    AdjustFavour,
    Adjustment,
    BackgroundApprenticeship,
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
    GiftOfWealth,
    GrantFree,
    HeroAbilityBoon,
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
    SpecialTuition,
    SpendCP,
    SpendFavour,
    SpendMP,
    ThresholdIncrease,
    Tuition,
    UseInfluence,
)
from .favour import (
    GIFT_MINIMUM_RANK,
    THRESHOLD_INCREASE,
    boon_favour,
    favour_balance,
    is_adept,
    record_spending,
    tuition_class,
    tuition_problems,
)
from .heroes import (
    difference_price,
    gain_hero_ability,
    gain_influence,
    remove_influence,
    use_influence,
)
from .identity import identity_findings, identity_prerequisites, normalise, refocus
from .outdated import find_outdated, renamed_purchase
from .ranks import change_style, demote, promote
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    FreeOrigin,
    Membership,
    Missing,
    Owned,
    block,
    note,
    purchase_name,
    unowned,
    warning,
)
from .titles import name_title


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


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


_PATH_RUNES = SkillName.PATH_RUNES
_RUNES = (SkillName.SCHOOL_RUNES, _PATH_RUNES)
"""Runes skills: bought for one school / Path / Sect, which they add to the order (and
the first Path Runes set the character's Path)."""


def conditional_cost(
    price: Price, confirmed: bool, findings: list[EventFinding]
) -> int:
    """The CP charged for a price with cheaper conditional offers (R152): the cheapest
    offer once the player confirms its condition, else the full price with a note
    offering each."""
    offers = sorted(price.conditional, key=lambda o: o.cost)
    if confirmed and offers:
        best = offers[0]
        message = f"{best.cost} CP, as confirmed: {best.condition}"
        findings.append(note(CharacterCheck.CONDITION, message))
        return best.cost

    if confirmed:
        message = "confirmed a condition, but no conditional price applies"
        findings.append(note(CharacterCheck.CONDITION, message))

    for offer in offers:
        message = f"{offer.cost} CP if confirmed: {offer.condition}"
        findings.append(note(CharacterCheck.CONDITION, message))

    return price.cost


def mp_rate(cp_total: int) -> int:
    """MP per CP at this many total CP (Rank 2.1-10: 1, 10.1-20: 2, ...)."""
    return max(1, -(-cp_total // 100))


def _unknown_path(path: str) -> list[EventFinding]:
    """A block if `path` is neither one of the Nine Paths nor Nature."""
    if path in (*PATHS, NATURE):
        return []

    return [block(CharacterCheck.PATH, f"no Path {path!r}")]


def _refs_approve(what: str) -> EventFinding:
    """A restricted boon: "must be requested from and approved by the Character
    Refs" (650)."""
    return warning(
        CharacterCheck.FAVOUR,
        f"{what} must be requested from and approved by the Character Refs",
    )


class Replayer:
    """Replays timelines against a data set and its curated guild effects."""

    def __init__(self, dataset: DataSet, engine: CostEngine) -> None:
        """Use this data set and the cost engine built from it."""
        self._dataset = dataset
        self._engine = engine

    @property
    def engine(self) -> CostEngine:
        """The cost engine replays use."""
        return self._engine

    def replay(self, character: Character) -> Replay:
        """Apply every event in order."""
        first = character.created

        state = CharacterState(
            race=first.race,
            classes=list(first.classes),
            inventory=list(character.inventory),
        )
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
            state.earned_cp = True
        elif isinstance(event, SpendMP):
            self._spend_mp(event, state, findings)
        elif isinstance(event, SpendCP):
            state.cp_spent += event.cp
            cost = event.cp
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
                findings.append(block(CharacterCheck.GUILD, "not in a guild"))

            findings += leaving_findings(state, self._engine)
            state.leave_guild()
        elif isinstance(event, Promoted):
            findings += promote(event, state, self._engine)
        elif isinstance(event, Demoted):
            findings += demote(event, state, self._engine)
        elif isinstance(event, Refocus):
            findings += refocus(event, state)
        elif isinstance(event, ChangePath):
            self._change_path(event, state, findings)
        elif isinstance(event, ReduceSurcharge):
            self._reduce_surcharge(event, state, findings)
        elif isinstance(event, AdjustFavour):
            state.favour_adjustment += event.amount
        elif isinstance(event, SpendFavour):
            cost = self._spend_favour(index, event, state, findings)
        elif isinstance(event, GainHeroAbility):
            findings += gain_hero_ability(
                event.ability, "granted", index, state, self._engine
            )
        elif isinstance(event, GainInfluence):
            findings += gain_influence(event, index, state, self._engine)
        elif isinstance(event, UseInfluence):
            findings += use_influence(event, state)
        elif isinstance(event, RemoveInfluence):
            findings += remove_influence(event.name, state)
        elif isinstance(event, ChooseBackground):
            findings += choose_background(event.background, state, self._engine)
        elif isinstance(event, ChangeStat):
            findings += change_stat(event, index, state, self._engine)
        elif isinstance(event, RemovePurchases):
            findings += remove_purchases(event, state, self._missing)
        elif isinstance(event, ImproveCompanion):
            cost, more = improve_companion(event, index, state, self._engine)
            findings += more
        elif isinstance(event, ChangeSchool):
            self._change_school(event, state, findings)
        elif isinstance(event, NameTitle):
            findings += name_title(event, state, self._engine)
        elif isinstance(event, GainCreatedCasting):
            findings += gain_created_casting(event, state, self._engine)
        else:
            self._choose(event, state, findings)

        approved = {str(a) for a in event.approved}
        findings = [
            f.model_copy(update={"approved": True})
            if f.severity is Severity.WARNING and f.check in approved
            else f
            for f in findings
        ]
        return EventResult(index=index, event=event, cost=cost, findings=findings)

    def _change_path(
        self, event: ChangePath, state: CharacterState, findings: list[EventFinding]
    ) -> None:
        """Change Path: later prices +1, lost lists' miracles marked lost. A character
        with no Path has none to change: the first miracle, ceremony, consecration or
        Runes bought sets it (Religion page)."""
        if state.path is None:
            message = "no Path to change: the first miracle, ceremony, consecration or "
            findings.append(block(CharacterCheck.PATH, message + "Runes sets it"))
            return

        unknown = _unknown_path(event.path)
        if unknown:
            findings += unknown
            return

        state.path = event.path
        state.path_changes += 1
        if event.path == NATURE:
            allowed = set(self._dataset.nature_sects)
        else:
            allowed = {event.path, *principles(event.path)}
            state.sects = []

        for owned in state.owned:
            casting_list = self._order_list(owned.purchase)
            if (
                casting_list is not None
                and casting_list.casting_kind is CastingKind.MIRACLE
                and casting_list.name not in allowed
            ):
                owned.lost = True

        counts = principle_counts(state, self._engine)
        state.rebalancing = len(set(counts.values())) > 1
        findings += membership_findings(state, self._engine)
        findings += barred_path_findings(state, self._engine)

    def _change_school(
        self, event: ChangeSchool, state: CharacterState, findings: list[EventFinding]
    ) -> None:
        """A Witch Doctor changing school: the old school's rituals and the Fetch's CP
        are lost, and the school order restarts from the new school (R138)."""
        refused = school_change_findings(event.school, state, self._engine)
        if refused:
            findings += refused
            return

        lost = lose_old_school(state, self._engine)
        state.schools = []
        state.closed_schools = set()
        findings += self._learn_school(event.school, state)
        if lost:
            findings.append(note(CharacterCheck.SCHOOL, f"lost: {', '.join(lost)}"))

    def _reduce_surcharge(
        self,
        event: ReduceSurcharge,
        state: CharacterState,
        findings: list[EventFinding],
    ) -> None:
        """Take a Circle / Druid surcharge reduction for a School / Sect."""
        if event.casting_list not in {c.name for c in self._dataset.castings}:
            message = f"no casting list {event.casting_list!r}"
            findings.append(block(CharacterCheck.UNKNOWN_NAME, message))
            return

        reduction = next(
            (
                e.effect
                for e in self._engine.effects(state.context())
                if isinstance(e.effect, OrderSurchargeReduction)
            ),
            None,
        )
        casting_list = self._dataset.casting_list(event.casting_list)
        if (
            state.guild is None
            or reduction is None
            or casting_list.list_kind is not reduction.list_kind
        ):
            findings.append(
                block(
                    CharacterCheck.SURCHARGE_REDUCTION,
                    f"no surcharge reduction for {event.casting_list} from the guild",
                )
            )
            return

        guild_rank = state.guild_rank or 1
        number = sum(state.guild.reductions.values()) + 1
        due = number * reduction.every
        if guild_rank < due:
            findings.append(
                warning(
                    CharacterCheck.SURCHARGE_REDUCTION,
                    f"reduction {number} comes at Guild Rank {due} "
                    f"(Guild Rank {guild_rank})",
                )
            )
        elif guild_rank >= due + reduction.every:
            findings.append(
                warning(
                    CharacterCheck.SURCHARGE_REDUCTION,
                    f"reduction {number} was due at Guild Rank {due}: it can't be "
                    "delayed",
                )
            )

        learnt_in_time = any(
            (o.guild_rank is None or o.guild_rank < due)
            and self._order_list(o.purchase) is casting_list
            for o in state.held()
        )
        if not learnt_in_time:
            findings.append(
                warning(
                    CharacterCheck.SURCHARGE_REDUCTION,
                    f"nothing was learnt from {event.casting_list} before Guild Rank "
                    f"{due}",
                )
            )

        reductions = state.guild.reductions
        reductions[event.casting_list] = reductions.get(event.casting_list, 0) + 1

    def _create(
        self, event: Created, state: CharacterState, findings: list[EventFinding]
    ) -> None:
        """Set up the new character."""
        state.cp_total = event.cp
        if event.background is not None:
            findings += choose_background(event.background, state, self._engine)

        if event.path is not None:
            unknown = _unknown_path(event.path)
            findings += unknown
            state.path = None if unknown else event.path

        if event.joins is not None:
            state.guild = Membership(
                guild=event.joins.guild,
                joined_at_rank=0,
                subtype=event.joins.subtype,
                choices={k: list(v) for k, v in event.joins.choices.items()},
            )

        race = self._engine.race(state.context())  # unknown races / classes raise
        for row in race.skills:  # skills free for the classes: known from creation
            if all(isinstance(row.costs[c], Free) for c in state.classes):
                purchase = normalise(SkillPurchase(skill=row.skill))
                state.owned.append(
                    Owned(purchase=purchase, cost=0, index=0, free=FreeOrigin.RACE)
                )

        self._settle_membership(state, findings)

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
                block(
                    CharacterCheck.GUILD,
                    f"still a member of {state.guild.guild}: leave it first",
                )
            )
            findings += leaving_findings(state, self._engine)
            state.leave_guild()

        if self._engine.class_section(state.context()) is not None:
            findings.append(
                block(
                    CharacterCheck.GUILD, f"{state.race} characters can't join guilds"
                )
            )
            return

        choices, kept = first_joining_choices(
            event.guild, event.choices, state, self._engine
        )
        findings += kept
        if event.guild in {g.name for g in self._dataset.guilds}:
            findings += joining_findings(event.guild, state, self._engine)

        state.guild = Membership(
            guild=event.guild,
            joined_at_rank=state.rank,
            subtype=event.subtype,
            choices=choices,
        )
        self._settle_membership(state, findings)

    def _choose(
        self, event: MakeChoice, state: CharacterState, findings: list[EventFinding]
    ) -> None:
        """Record a guild choice (an OutKingdom class section counts as the guild), or
        a choice the guild's group declares (a Defender officer's style), with the
        value it names. A pick the cost engine refuses isn't kept (no price could be
        worked out with it); the curated constraints are checked (`choices`)."""
        group_choice = self._group_choice(event.choice, state)
        if group_choice is not None:
            labels = [o.label for o in group_choice.options]
            if event.option is None or event.option not in labels:
                findings.append(
                    block(
                        CharacterCheck.GUILD,
                        f"choice {event.choice!r} has no option {event.option!r} "
                        f"(options: {labels})",
                    )
                )
                return

            change_style(event.choice, event.option, state, self._engine)
            return

        if state.guild is None:
            section = self._engine.section(state.context())
            if section is None:
                findings.append(block(CharacterCheck.GUILD, "not in a guild"))
                return

            state.guild = Membership(guild=section.curation.guild, joined_at_rank=0)

        guild = state.guild
        if event.option is not None:
            guild.choices.setdefault(event.choice, []).append(event.option)

        if event.value is not None:
            guild.values.setdefault(event.choice, []).append(event.value)

        problem = self._guild_problem(state)
        if problem is not None:  # the engine can't price with a refused pick
            findings.append(block(CharacterCheck.GUILD, problem))
            if event.option is not None:
                guild.choices[event.choice].pop()

            if event.value is not None:
                guild.values[event.choice].pop()

            return

        choice = self._engine.declared_choice(guild.guild, event.choice)
        if choice is not None:
            findings += pick_findings(choice, event.value, state, self._engine)

    def _group_choice(self, choice: str, state: CharacterState) -> Choice | None:
        """A choice declared by the current guild's group, if it is one."""
        if state.guild is None:
            return None

        group = self._dataset.guild(state.guild.guild).group
        curation = next(
            (g for g in self._engine.curation.groups if g.group == group), None
        )
        return (
            next((c for c in curation.choices if c.id == choice), None)
            if curation
            else None
        )

    def _guild_problem(self, state: CharacterState) -> str | None:
        """Why the cost engine refuses the character's guild, subtype or choices, if
        it does."""
        try:
            self._engine.section(state.context())
        except (KeyError, ValueError) as error:
            return str(error.args[0])

        return None

    def _settle_membership(
        self, state: CharacterState, findings: list[EventFinding]
    ) -> None:
        """Check a guild joined (at creation or later). Nothing can be priced with a
        membership the cost engine refuses (an unknown guild, subtype or choice), so
        it isn't joined: a block, until the event is fixed (R223)."""
        problem = self._guild_problem(state)
        if problem is None:
            findings += membership_findings(state, self._engine)
            return

        findings.append(block(CharacterCheck.GUILD, f"{problem}: not joined"))
        state.guild = None

    # Purchases -------------------------------------------------------------------

    def _purchase(
        self,
        index: int,
        event: Buy | GrantFree,
        state: CharacterState,
        findings: list[EventFinding],
        cost_as: str | None = None,
        free: FreeOrigin | None = None,
    ) -> int:
        """Price, check and add a purchase; return the CP it cost. `cost_as`: a
        Kingdom Favour tuition's class (its base cost, no guild reduction); `free`:
        where a purchase the replay grants itself comes from (Kingdom Favour)."""
        purchase = normalise(event.purchase)
        outdated = find_outdated(purchase, self._engine.curation.rules_changes)
        if outdated is not None:
            message = outdated.change.describe(outdated.name)
            findings.append(note(CharacterCheck.RULES_CHANGE, message))
            if outdated.change.change is not ChangeKind.RENAMED:
                return 0  # refunded: kept on the timeline, not owned (R156)

            purchase = renamed_purchase(purchase, outdated)
            if state.owns(purchase):  # two old chains merged into one (R160)
                message = f"already owned as {purchase_name(purchase)}: refunded"
                findings.append(note(CharacterCheck.RULES_CHANGE, message))
                return 0

        unknown = self._unknown_name(purchase, state)
        if unknown is not None:
            findings.append(block(CharacterCheck.UNKNOWN_NAME, unknown))
            return 0

        if isinstance(purchase, StatPurchase):
            purchase = purchase.model_copy(
                update={"bought_before": state.stat_points(purchase.stat)}
            )

        had_path = state.path is not None
        findings += path_balance_findings(purchase, state, self._engine)
        findings += alternation_findings(purchase, state, self._engine)
        findings += one_school_findings(purchase, state, self._engine)
        findings += self._order(purchase, state)
        if not had_path and state.path is not None:  # this purchase set the Path
            findings += membership_findings(state, self._engine)
            findings += barred_path_findings(state, self._engine)

        findings += identity_findings(purchase, state, self._engine)
        findings += primary_only_findings(purchase, state, self._engine)
        findings += created_purchase_findings(purchase, state)
        findings += path_restriction_findings(purchase, state, self._engine)
        findings += self._prerequisites(purchase, state)
        context = state.context()
        if cost_as is not None:
            context = context.model_copy(update={"cost_as": cost_as})

        if (
            isinstance(purchase, SkillPurchase)
            and purchase.casting_list is not None
            and purchase.casting_list not in context.casting_order
            and self._adjacent_access(purchase, state)
        ):  # an Artificer's Consecrate Item for an adjacent Path: +1 (user ruling)
            order = {**context.casting_order, purchase.casting_list: 1}
            context = context.model_copy(update={"casting_order": order})

        if isinstance(event, GrantFree):
            free = FreeOrigin(event.source.value)

        entitlement = None
        if free is not None:
            more, entitlement = free_skill_findings(purchase, free, state, self._engine)
            findings += more

        cost = 0
        blocked = any(f.severity is Severity.BLOCK for f in findings)
        if free is None and isinstance(event, Buy):
            try:
                price = self._engine.price(purchase, context)
                cost = conditional_cost(price, event.condition_met, findings)
                engine_findings = self._engine.check(purchase, context).findings
            except NotPurchasableError as error:
                findings.append(block(CharacterCheck.NOT_PURCHASABLE, str(error)))
                engine_findings = []
            except ValueError:
                if not blocked:  # e.g. a miracle outside the Path has no order
                    raise

                engine_findings = []

            if isinstance(purchase, CombinedPurchase):
                cost = self._paid_for_parts(purchase, state, cost)

            difference = difference_price(purchase, state, self._engine)
            if difference is not None and cost_as is None:
                cost, reason = difference
                findings.append(note(CharacterCheck.HERO_ABILITY, f"{reason}: {cost}"))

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

        state.owned.append(
            Owned(
                purchase=purchase,
                cost=cost,
                index=index,
                free=free,
                entitlement=entitlement,
                guild_rank=state.guild_rank,
            )
        )
        state.cp_spent += cost
        findings += servant_sacrifice(event, index, state, self._engine)
        if state.cp_available < 0:
            findings.append(
                warning(
                    CharacterCheck.NOT_ENOUGH_CP, f"{-state.cp_available} CP overspent"
                )
            )

        findings += school_balance_findings(state, self._engine)
        return cost

    def _unknown_name(self, purchase: Purchase, state: CharacterState) -> str | None:
        """What a purchase (or a combined one's part) names that the rules don't have,
        or a list it needs but doesn't name, if anything: nothing can be priced or
        checked with it, so a saved typo blocks rather than stopping the replay."""
        parts = purchase.parts if isinstance(purchase, CombinedPurchase) else [purchase]
        context = state.context()
        for part in parts:
            base = (
                skill_base_name(part.skill) if isinstance(part, SkillPurchase) else None
            )
            if (
                base in _RUNES
                and isinstance(part, SkillPurchase)
                and not part.casting_list
            ):
                return f"{base} needs the casting_list it is for"

            try:
                self._engine.target(part, context)
            except (KeyError, ValueError) as error:
                return str(error.args[0])

        return None

    def _paid_for_parts(
        self, purchase: CombinedPurchase, state: CharacterState, priced: int
    ) -> int:
        """A Multicast / Combined Prayer / Multitrap costs what was actually paid for
        its parts (user ruling), not their price now. If a part isn't owned (already
        blocked), the engine's price stands."""
        records = [state.find_owned(part) for part in purchase.parts]
        paid = [r.cost for r in records if r is not None]
        return sum(paid) if len(paid) == len(records) else priced

    # Kingdom Favour -------------------------------------------------------------

    def _spend_favour(
        self,
        index: int,
        event: SpendFavour,
        state: CharacterState,
        findings: list[EventFinding],
    ) -> int:
        """Spend Kingdom Favour on a boon (`favour`); return the CP it cost (a
        tuition's purchase)."""
        boon = event.boon
        cost = 0
        if favour_balance(state) < boon_favour(boon):
            findings.append(
                warning(
                    CharacterCheck.FAVOUR,
                    f"{boon_favour(boon)} Kingdom Favour spent with "
                    f"{favour_balance(state)} left",
                )
            )

        if isinstance(boon, ThresholdIncrease):
            gained = THRESHOLD_INCREASE[boon.stat]
            stat = boon.stat.value
            state.threshold_bonus[stat] = state.threshold_bonus.get(stat, 0) + gained
        elif isinstance(boon, AdeptSkill):
            if not is_adept(boon.purchase):
                findings.append(
                    block(CharacterCheck.FAVOUR, "Adept Skill is for an Adept")
                )
            else:
                findings.append(
                    note(
                        CharacterCheck.FAVOUR,
                        "a legal Kingdom guild must give access to the adept",
                    )
                )
                bought = Buy(purchase=boon.purchase)
                self._purchase(
                    index, bought, state, findings, free=FreeOrigin.KINGDOM_FAVOUR
                )
        elif isinstance(boon, GiftOfWealth):
            rank = GIFT_MINIMUM_RANK[min(boon.favour, max(GIFT_MINIMUM_RANK))]
            if boon.equipment and state.rank < rank:  # value has no Rank limit (R135)
                findings.append(
                    block(
                        CharacterCheck.FAVOUR,
                        f"Gift of Wealth equipment for {boon.favour} Favour needs "
                        f"Rank {rank}",
                    )
                )
        elif isinstance(boon, SpecialTuition):
            if boon.restricted:
                findings.append(
                    warning(
                        CharacterCheck.FAVOUR,
                        "Special Tuition (Restricted) must be requested from and "
                        "approved by the Character Refs",
                    )
                )
            elif len(boon.opens) > 1:
                findings.append(
                    block(CharacterCheck.FAVOUR, "Special Tuition opens one skill")
                )

            state.tuition += boon.opens
        elif isinstance(boon, Tuition):
            problems = tuition_problems(boon, state.race, self._engine)
            findings += [block(CharacterCheck.FAVOUR, p) for p in problems]
            for purchase in boon.purchases:
                unknown = self._unknown_name(purchase, state)
                if unknown is not None:
                    findings.append(block(CharacterCheck.UNKNOWN_NAME, unknown))
                    continue

                klass = tuition_class(boon, purchase, self._engine)
                buy = Buy(purchase=purchase)
                cost += self._purchase(index, buy, state, findings, cost_as=klass)
        elif isinstance(boon, BackgroundApprenticeship):
            detail = BackgroundDetail(name=boon.skill)
            for level in range(len(BACKGROUND_LEVELS)):  # every level to Mastery
                purchase = SkillPurchase(
                    skill=BACKGROUND_ROW, level=level, detail=detail
                )
                if not state.owns(purchase):
                    self._purchase(
                        index,
                        Buy(purchase=purchase),
                        state,
                        findings,
                        free=FreeOrigin.KINGDOM_FAVOUR,
                    )
        elif isinstance(boon, HeroAbilityBoon):
            findings.append(_refs_approve("a Hero Ability"))
            findings += gain_hero_ability(
                boon.ability, "Kingdom Favour", index, state, self._engine
            )
        else:
            findings.append(_refs_approve("Restoration of the Spirit"))
            findings += remove_influence(boon.influence, state)

        record_spending(index, boon, state)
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

        return self._follow(casting_list, purchase, state)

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
                block(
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
        self, casting_list: CastingList, purchase: Purchase, state: CharacterState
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

        path = state.path
        base = (
            skill_base_name(purchase.skill)
            if isinstance(purchase, SkillPurchase)
            else None
        )
        if name == path:
            return []

        if base in PRINCIPLE_SKILLS:
            if base == SkillName.CONSECRATE_ITEM and self._adjacent_access(
                purchase, state
            ):
                return []

            return [
                block(
                    CharacterCheck.NOT_YOUR_PATH,
                    f"{base} is learnt for the character's own Path ({path}), "
                    f"not {name}",
                )
            ]

        if base == _PATH_RUNES:
            if name not in adjacent_paths(path):
                return [
                    block(
                        CharacterCheck.NOT_YOUR_PATH,
                        f"{name} Path Runes aren't beside {path}",
                    )
                ]

            own = SkillPurchase(skill=_PATH_RUNES, casting_list=path)
            if state.owns(own):
                return []

            return [
                block(
                    CharacterCheck.PREREQUISITE, f"needs {_PATH_RUNES} ({path}) first"
                )
            ]

        if name in principles(path):
            return []

        return [
            block(
                CharacterCheck.NOT_YOUR_PATH,
                f"{name} miracles aren't open to a follower of {path}",
            )
        ]

    def _adjacent_access(self, purchase: Purchase, state: CharacterState) -> bool:
        """Whether the guild lets the character learn this skill for a Path adjacent
        to their own (Artificers' Consecrate Item)."""
        if not isinstance(purchase, SkillPurchase) or state.path is None:
            return False

        if purchase.casting_list not in adjacent_paths(state.path):
            return False

        context = state.context()
        race = self._engine.race(context)
        target = self._engine.target(purchase, context)
        return any(
            isinstance(e.effect, TrainingAccess)
            and e.effect.adjacent_paths
            and self._engine.covers(e.effect, target, race, context)
            for e in self._engine.effects(context)
        )

    def _missing(self, purchase: Purchase, state: CharacterState) -> list[str]:
        """What a purchase still owned lacks now (after some were removed)."""
        return [
            f.message.removeprefix("needs ").removesuffix(" first")
            for f in self._prerequisites(purchase, state)
        ]

    # Prerequisites ---------------------------------------------------------------

    def _prerequisites(
        self, purchase: Purchase, state: CharacterState
    ) -> list[EventFinding]:
        """Blocks for anything that must be owned first, each with the purchase that
        would provide it where there is one."""
        missing: list[Missing] = []
        if isinstance(purchase, SkillPurchase):
            missing = self._skill_prerequisites(purchase, state)
            missing += identity_prerequisites(purchase, state, self._engine)
        elif isinstance(purchase, CastingPurchase):
            casting_list = self._engine.casting_list(
                purchase.casting_list, state.context()
            )
            for entry in casting_list.line_of(purchase.entry).entries:
                if entry.name == purchase.entry:
                    break

                earlier = CastingPurchase(
                    casting_list=purchase.casting_list,
                    entry=entry.name,
                    instance=purchase.instance,
                )
                if not state.owns(earlier):
                    missing.append(Missing(entry.name, earlier))

            for need in stated_prerequisites(
                self._dataset, casting_list, purchase.entry
            ):
                if isinstance(need, CastingRequirement):
                    wanted = CastingPurchase(
                        casting_list=need.casting_list, entry=need.entry
                    )
                    if not state.owns(wanted):
                        missing.append(Missing(need.entry, wanted))
                elif not any(
                    isinstance(o.purchase, SkillPurchase)
                    and skill_base_name(o.purchase.skill).startswith(need.skill)
                    for o in state.held()
                ):
                    missing.append(Missing(need.skill))
        elif isinstance(purchase, CombinedPurchase):
            missing = [
                Missing(purchase_name(p), p)
                for p in purchase.parts
                if not state.owns(p)
            ]

        return [
            block(
                CharacterCheck.PREREQUISITE, f"needs {m.name} first", wanted=m.purchase
            )
            for m in missing
        ]

    def _skill_prerequisites(
        self, purchase: SkillPurchase, state: CharacterState
    ) -> list[Missing]:
        """What a skill step or level needs first."""
        race = self._dataset.race(state.race)
        base = skill_base_name(purchase.skill)
        # Longest step names first: "Advanced Mastery" isn't "Advanced" + "Mastery".
        for step in sorted(MASTERY_STEPS[1:], key=len, reverse=True):
            if base.endswith(f" {step}"):
                chain = base.removesuffix(f" {step}")
                previous = MASTERY_STEPS[MASTERY_STEPS.index(step) - 1]
                lower = SkillPurchase(
                    skill=chain_step(chain, previous), detail=purchase.detail
                )
                return unowned(state, lower)

        if base == SkillName.CHOSEN_WEAPON:
            favoured = SkillName.FAVOURED_WEAPON
            return unowned(state, SkillPurchase(skill=favoured, detail=purchase.detail))

        if base == SkillName.CREATE_TRAP:
            step = list(MasteryStep)[purchase.level]
            tracks = chain_step(SkillChain.RECOGNISE_TRACKS, step)
            return unowned(state, SkillPurchase(skill=tracks))

        kinds = {f.kind for f in find_row(race, purchase.skill).costs.values()}
        levelled = kinds & {
            FormulaKind.PER_LEVEL,
            FormulaKind.PLUS_LEVEL,
            FormulaKind.PRINCIPLES_TIMES_PLUS_LEVEL,
        }
        lowest = 0 if base in ORDER_SKILLS else 1
        # An Adept is one ability at its own level, learnt as often as wanted (Skills
        # page): no level chain.
        if levelled and purchase.level > lowest and not base.endswith(" Adept"):
            return unowned(
                state, purchase.model_copy(update={"level": purchase.level - 1})
            )

        return []
