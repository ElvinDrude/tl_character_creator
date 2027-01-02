"""Lasting changes and refunds (`docs/KINGDOM_FAVOUR_DRAFT.md` sections 5 and 6; R131).

- **Death Threshold** = the race's + changes: -1 per resurrection or raise, -1 per
  Talisman / Holy Symbol made after the second, Soul Rip / Soul Steal. At 0 the
  character "can no longer be brought back from the dead" (a note); Soul Steal can't
  raise it above the race's maximum (a warning).
- **Maximum Life** lowered by sacrifices. Summon Undead Servant takes them
  automatically: <n> Life for "Summon Undead Servant <n>" (1 for the first level), or
  1 Death Threshold per 250 Life if the purchase says so (R131).
- **Removed purchases** (`RemovePurchases`) stay on the record, no longer owned, with
  what was paid refunded or not. Rebirth refunds one purchase, or up to 10 % of the
  character's CP ("10 % of a characters points or 1 skill, whichever is the
  greater"), with the Character Ref's approval. Purchases that needed a removed one
  are listed (a warning). A removal takes the latest matching purchase (the last
  bought is the one to undo; stat points are priced in the order bought): R224.
"""

from __future__ import annotations

import math

from ..engine import CastingPurchase, CostEngine, Purchase
from ..rules.castings import LIFE_PER_DEATH_THRESHOLD, UNDEAD_SERVANT
from ..rules.names import chain_name, entry_number
from ..rules.stats import Stat
from .events import (
    Buy,
    ChangeReason,
    ChangeStat,
    GrantFree,
    LastingStat,
    RemovalReason,
    RemovePurchases,
)
from .prerequisites import missing_prerequisites
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    Owned,
    ServantLot,
    StatChange,
    block,
    note,
    purchase_name,
    warning,
)

REBIRTH_SHARE = 10
"""Rebirth re-spends "10 % of a characters points" (or one skill)."""


def death_threshold(state: CharacterState, engine: CostEngine) -> int:
    """The race's Death Threshold plus lasting changes."""
    race = engine.dataset.race(state.race).death_threshold
    return race + sum(
        c.amount for c in state.stat_changes if c.stat is Stat.DEATH_THRESHOLD
    )


def _record(
    index: int,
    stat: LastingStat,
    amount: int,
    reason: ChangeReason,
    state: CharacterState,
) -> None:
    """Record a lasting change."""
    state.stat_changes.append(
        StatChange(index=index, stat=stat, amount=amount, reason=reason)
    )


def change_stat(
    event: ChangeStat, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Apply a lasting change, with a note at Death Threshold 0 and a warning above
    the race's maximum."""
    _record(index, event.stat, event.amount, event.reason, state)
    return _threshold_findings(state, engine)


def _threshold_findings(
    state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """A note at Death Threshold 0, a warning above the race's maximum."""
    value = death_threshold(state, engine)
    maximum = engine.dataset.race(state.race).death_threshold
    if value <= 0:
        return [
            note(
                CharacterCheck.STAT_CHANGE,
                "Death Threshold 0: the character can no longer be brought back from "
                "the dead",
            )
        ]

    if value > maximum:
        return [
            warning(
                CharacterCheck.STAT_CHANGE,
                f"Death Threshold {value} is above the race's maximum ({maximum})",
            )
        ]

    return []


def is_undead_servant(purchase: Purchase) -> bool:
    """Whether a purchase is a level of Summon Undead Servant (it takes Life, or
    Death Threshold, when bought: R131)."""
    return (
        isinstance(purchase, CastingPurchase)
        and chain_name(purchase.entry) == UNDEAD_SERVANT
    )


def servant_sacrifice(
    event: Buy | GrantFree,
    purchase: Purchase,
    index: int,
    state: CharacterState,
    engine: CostEngine,
) -> list[EventFinding]:
    """Take Summon Undead Servant's Life (or Death Threshold) when a level is bought:
    "the character must sacrifice a further <n> Life Points" (R131). `purchase` is
    the one owned (e.g. renamed by a rules change), not as saved. Levels bought one
    after another are bought at once (R254): those paid in Death Threshold share it,
    whatever the levels among them are paid in (R255)."""
    if not isinstance(purchase, CastingPurchase) or not is_undead_servant(purchase):
        return []

    number = entry_number(purchase.entry)
    life = number if number is not None else 1
    lot = state.servant_lot
    if lot is None or lot.last != index - 1:  # (anything else in between: a new lot)
        lot = ServantLot(last=index, life=0, thresholds=0)

    if isinstance(event, Buy) and event.sacrifice_death_threshold:
        return _paid_in_threshold(purchase.entry, life, index, lot, state, engine)

    state.servant_lot = ServantLot(last=index, life=lot.life, thresholds=lot.thresholds)
    _record(index, Stat.LIFE, -life, ChangeReason.UNDEAD_SERVANT, state)
    return [
        note(CharacterCheck.STAT_CHANGE, f"{life} Life sacrificed for {purchase.entry}")
    ]


def _paid_in_threshold(
    entry: str,
    life: int,
    index: int,
    lot: ServantLot,
    state: CharacterState,
    engine: CostEngine,
) -> list[EventFinding]:
    """Pay a Summon Undead Servant level's Life in Death Threshold, 1 per 250 Life,
    with the rest of its `lot` (the levels bought with it, R254): only the Death
    Threshold the lot now needs more is taken, and what's left over of it is lost to
    a later purchase."""
    total = lot.life + life
    needed = math.ceil(total / LIFE_PER_DEATH_THRESHOLD)
    more = needed - lot.thresholds
    state.servant_lot = ServantLot(last=index, life=total, thresholds=needed)
    if more == 0:
        message = (
            f"{entry}'s Life paid with the Death Threshold sacrificed for the levels "
            f"bought with it ({total} Life in all)"
        )
        return [note(CharacterCheck.STAT_CHANGE, message)]

    _record(index, Stat.DEATH_THRESHOLD, -more, ChangeReason.UNDEAD_SERVANT, state)
    message = f"{more} Death Threshold sacrificed for {entry}"
    return [
        note(CharacterCheck.STAT_CHANGE, message),
        *_threshold_findings(state, engine),
    ]


def _lacking(purchase: Purchase, state: CharacterState, engine: CostEngine) -> set[str]:
    """The prerequisites an owned purchase lacks now, by name."""
    return {m.name for m in missing_prerequisites(purchase, state, engine)}


def remove_purchases(
    event: RemovePurchases,
    state: CharacterState,
    engine: CostEngine,
) -> list[EventFinding]:
    """Remove purchases (refunding what was paid, if so), warning about purchases
    still owned that this leaves lacking a prerequisite."""
    findings: list[EventFinding] = []
    before = {
        id(owned): _lacking(owned.purchase, state, engine) for owned in state.held()
    }
    refunded = 0
    removed: list[str] = []
    for purchase in event.purchases:
        owned = _to_remove(purchase, state)
        if owned is None:
            findings.append(
                block(CharacterCheck.REMOVAL, f"{purchase_name(purchase)} isn't owned")
            )
            continue

        if event.reason is RemovalReason.REBIRTH and owned.free is not None:
            name = purchase_name(owned.purchase)
            message = f"{name} was free: a Rebirth can't re-spend it (R238)"
            findings.append(block(CharacterCheck.REMOVAL, message))
            continue

        owned.lost = True
        owned.removed = event.reason
        removed.append(purchase_name(owned.purchase))
        if event.refund:
            refunded += owned.cost
            state.cp_spent -= owned.cost

    if event.reason is RemovalReason.REBIRTH:
        findings.append(
            warning(
                CharacterCheck.REMOVAL,
                "a Rebirth re-spend is subject to the Character Ref's approval",
            )
        )
        share = state.cp_total * REBIRTH_SHARE // 100
        if len(removed) > 1 and refunded > share:
            findings.append(
                block(
                    CharacterCheck.REMOVAL,
                    f"a Rebirth re-spends one skill or {REBIRTH_SHARE} % of the "
                    f"character's points ({share} CP), not {refunded} CP",
                )
            )

    for owned in state.held():
        lacking = [
            m
            for m in _lacking(owned.purchase, state, engine)
            if m not in before.get(id(owned), set())
        ]
        if lacking:
            findings.append(
                warning(
                    CharacterCheck.REMOVAL,
                    f"{purchase_name(owned.purchase)} needed {', '.join(lacking)}",
                )
            )

    return findings


def _to_remove(purchase: Purchase, state: CharacterState) -> Owned | None:
    """The owned purchase a removal takes: the latest that matches (R224)."""
    matching = state.all_owned(purchase)
    return matching[-1] if matching else None
