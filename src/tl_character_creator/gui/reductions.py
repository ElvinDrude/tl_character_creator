"""A Circle or Druid member's order surcharge reductions as Basics shows them: one row
per 15 Guild Ranks reached ("Every 15 Guild Ranks, he can reduce the level increase
for learning spells from a School by 1"), each with the School or Sect it went to, or
none (it lapsed: "this bonus cannot be delayed"). A new reduction names its Guild
Rank (R251), as every event in the app happens at the character's full Guild Rank;
one that names none (save format 1) shows at the Guild Rank the replay counted it
as. No Qt here.
"""

from __future__ import annotations

from ..character import ReduceSurcharge, Replay
from ..character.schools import order_list, surcharge_reduction
from ..character.state import CharacterState
from ..engine import CostEngine
from ..rules.castings import CastingListKind
from ..rules.frozen import FrozenModel

LIST_KIND_NAMES = {CastingListKind.SCHOOL: "School", CastingListKind.SECT: "Sect"}
"""What a surcharge reduction applies to, by list kind, in words."""


class ReductionRow(FrozenModel):
    """The reduction of one Guild Rank (15, 30, ...)."""

    guild_rank: int
    taken: str | None
    """The list it went to (None: not taken)."""
    lists: list[str]
    """The lists it can go to: those of its kind whose surcharge isn't down to 0
    already ("to a minimum of 0"), learnt before the reduction if it's taken (it
    stays where it is on the timeline), else by now (a new one goes at the end)."""


class ReductionsView(FrozenModel):
    """The current guild's surcharge reductions."""

    kind: str
    """What each reduces: "School" (Circle) or "Sect" (Druids)."""
    every: int
    rows: list[ReductionRow]


def reductions_view(replay: Replay, engine: CostEngine) -> ReductionsView | None:
    """The current guild's surcharge reductions (None: it gives none): a row per
    Guild Rank reached, and any taken for a Guild Rank beyond it. A reduction the
    replay refused (e.g. one of a Guild Rank taken already) isn't among them."""
    state = replay.state
    reduction = surcharge_reduction(state, engine)
    if reduction is None or state.guild is None:
        return None

    taken = state.guild.reductions_taken
    every = reduction.every
    reached = (state.guild_rank or 1) // every * every
    rows: list[ReductionRow] = []
    for rank in range(every, max([reached, *taken]) + 1, every):
        index = taken.get(rank)
        event = replay.results[index].event if index is not None else None
        name = event.casting_list if isinstance(event, ReduceSurcharge) else None
        lists = _reducible(state, engine, reduction.list_kind, before=index)
        rows.append(
            ReductionRow(
                guild_rank=rank,
                taken=name,
                lists=sorted({*lists, *([name] if name is not None else [])}),
            )
        )

    kind = LIST_KIND_NAMES[reduction.list_kind]
    return ReductionsView(kind=kind, every=every, rows=rows)


def _reducible(
    state: CharacterState,
    engine: CostEngine,
    kind: CastingListKind,
    before: int | None,
) -> set[str]:
    """The lists of `kind` learnt from (by the event at index `before`, if given)
    whose surcharge isn't 0."""
    order = state.casting_order()
    learnt = {
        found.name
        for owned in state.held()
        if (before is None or owned.index < before)
        and (found := order_list(owned.purchase, engine)) is not None
        and found.list_kind is kind
    }
    return {name for name in learnt if order.get(name, 0) > 0}
