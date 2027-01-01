"""The school order: the first school-dependent purchase for a school makes it
the next school. The first elemental school makes both its neighbours the next
schools together and closes its opposite; the first of Light / Dark closes the
other. School Runes set the order like any school-dependent skill. Also the
Circle / Druid surcharge reductions (one per `every` Guild Ranks, for a list
learnt before that Guild Rank; one not taken when due lapses) and a Witch Doctor's
change of school (R138)."""

from __future__ import annotations

from collections.abc import Mapping

from ..engine import (
    CastingPurchase,
    CostEngine,
    Purchase,
    Severity,
    SkillPurchase,
)
from ..rules.castings import CastingList, CastingListKind
from ..rules.effects import OrderSurchargeReduction, TrainingAccess
from ..rules.names import skill_base_name
from ..rules.paths import (
    group_schools,
    learnt_together,
    opposite_school,
)
from ..rules.skill_names import (
    ORDER_SKILLS,
    RUNE_SKILLS,
)
from .companions import (
    lose_old_school,
    school_change_findings,
)
from .events import (
    ChangeSchool,
    ReduceSurcharge,
)
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    block,
    note,
    warning,
)


def order_list(purchase: Purchase, engine: CostEngine) -> CastingList | None:
    """The school / Path / Sect a purchase belongs to, if any."""
    name: str | None = None
    if isinstance(purchase, CastingPurchase):
        casting_list = engine.dataset.casting_list(purchase.casting_list)
        name = purchase.order(casting_list)
    elif isinstance(purchase, SkillPurchase):
        base = skill_base_name(purchase.skill)
        if base in RUNE_SKILLS and purchase.casting_list is None:
            raise ValueError(f"{base} needs the casting_list it is for")

        if base in ORDER_SKILLS or base in RUNE_SKILLS:
            name = purchase.casting_list

    if name is None:
        return None

    casting_list = engine.dataset.casting_list(name)
    if casting_list.list_kind is CastingListKind.GUILD:
        return None  # a guild list that extends nothing: no order

    return casting_list


def learn_school(
    school: str, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Add a school to the order if it's new."""
    known = {s for step in state.schools for s in step}
    if school in known:
        return []

    findings: list[EventFinding] = []
    if school in state.closed_schools and not _guild_teaches(school, state, engine):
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


def _guild_teaches(school: str, state: CharacterState, engine: CostEngine) -> bool:
    """Whether the guild opens a closed school (the Circle's opposing Elemental
    School, from a Guild Rank)."""
    return any(
        isinstance(e.effect, TrainingAccess)
        and e.effect.castings is not None
        and school in e.effect.castings.lists
        for e in engine.effects(state.context())
    )


def change_school(
    event: ChangeSchool, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """A Witch Doctor changing school: the old school's rituals and the Fetch's CP
    are lost, and the school order restarts from the new school (R138)."""
    findings: list[EventFinding] = []
    refused = school_change_findings(event.school, state, engine)
    if refused:
        findings += refused
        return findings

    lost = lose_old_school(state, engine)
    state.schools = []
    state.closed_schools = set()
    findings += learn_school(event.school, state, engine)
    if lost:
        findings.append(note(CharacterCheck.SCHOOL, f"lost: {', '.join(lost)}"))

    return findings


def surcharge_reduction(
    state: CharacterState, engine: CostEngine
) -> OrderSurchargeReduction | None:
    """The current guild's order surcharge reduction (Circle: a School, Druids: a
    Sect, every 15 Guild Ranks), if it has one."""
    return next(
        (
            e.effect
            for e in engine.effects(state.context())
            if isinstance(e.effect, OrderSurchargeReduction)
        ),
        None,
    )


def reduce_surcharge(
    event: ReduceSurcharge, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Take a Circle / Druid surcharge reduction for a School / Sect."""
    findings: list[EventFinding] = []
    if event.casting_list not in {c.name for c in engine.dataset.castings}:
        message = f"no casting list {event.casting_list!r}"
        findings.append(block(CharacterCheck.UNKNOWN_NAME, message))
        return findings

    reduction = surcharge_reduction(state, engine)
    casting_list = engine.dataset.casting_list(event.casting_list)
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
        return findings

    guild_rank = state.guild_rank or 1
    taken = state.guild.reductions_taken
    if event.guild_rank is not None:  # the one it names (R251)
        due = event.guild_rank
        wrong = _named_reduction(due, reduction.every, guild_rank, taken)
        if wrong is not None:
            findings.append(wrong)
            if wrong.severity is Severity.BLOCK:
                return findings

        # whether it was learnt before then is the player's word (no game dates)
        learnt = any(
            order_list(o.purchase, engine) is casting_list for o in state.held()
        )
        missing = f"nothing was learnt from {event.casting_list}"
    else:
        # The reduction is the one due at this Guild Rank: one not taken when due
        # lapses ("this bonus cannot be delayed"; Sy's example, Druids).
        due = guild_rank // reduction.every * reduction.every
        if due in taken or due == 0:
            due = max(taken, default=0) + reduction.every
            findings.append(
                warning(
                    CharacterCheck.SURCHARGE_REDUCTION,
                    f"the next reduction comes at Guild Rank {due} "
                    f"(Guild Rank {guild_rank})",
                )
            )

        learnt = any(
            (o.guild_rank is None or o.guild_rank < due)
            and order_list(o.purchase, engine) is casting_list
            for o in state.held()
        )
        missing = (
            f"nothing was learnt from {event.casting_list} before Guild Rank {due}"
        )

    if not learnt:
        findings.append(warning(CharacterCheck.SURCHARGE_REDUCTION, missing))

    reductions = state.guild.reductions
    reductions[event.casting_list] = reductions.get(event.casting_list, 0) + 1
    taken[due] = index
    return findings


def _named_reduction(
    named: int, every: int, guild_rank: int, taken: Mapping[int, int]
) -> EventFinding | None:
    """What's wrong with taking the reduction of Guild Rank `named` (R251), if
    anything: not a Guild Rank one comes at, or one taken already, is a block; one not
    reached yet, a warning."""
    if named < every or named % every:
        message = f"reductions come every {every} Guild Ranks, not at {named}"
        return block(CharacterCheck.SURCHARGE_REDUCTION, message)

    if named in taken:
        message = f"the Guild Rank {named} reduction was taken already"
        return block(CharacterCheck.SURCHARGE_REDUCTION, message)

    if named > guild_rank:
        message = (
            f"the Guild Rank {named} reduction comes at Guild Rank {named} "
            f"(Guild Rank {guild_rank})"
        )
        return warning(CharacterCheck.SURCHARGE_REDUCTION, message)

    return None
