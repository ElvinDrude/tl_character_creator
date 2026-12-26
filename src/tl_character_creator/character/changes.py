"""Lasting changes and refunds (`rules/KINGDOM_FAVOUR_DRAFT.md` sections 5 and 6; R131).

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
  are listed (a warning). Removing a stat point removes the latest one: points are
  priced in the order bought, so the latest is the one to undo.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable

from ..engine import CastingPurchase, CostEngine, Purchase, StatPurchase
from ..rules.names import chain_name
from .events import (
    Buy,
    ChangeReason,
    ChangeStat,
    GrantFree,
    LastingStat,
    RemovalReason,
    RemovePurchases,
)
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    Owned,
    StatChange,
    block,
    note,
    purchase_name,
    warning,
)

LIFE_PER_DEATH_THRESHOLD = 250
"""Summon Undead Servant: "each Death Threshold being equivalent to 250 Life Points"."""

_SERVANT = "summon undead servant"
_TRAILING_NUMBER = re.compile(r"(\d+)$")

REBIRTH_SHARE = 10
"""Rebirth re-spends "10 % of a characters points" (or one skill)."""


def death_threshold(state: CharacterState, engine: CostEngine) -> int:
    """The race's Death Threshold plus lasting changes."""
    race = engine.dataset.race(state.race).death_threshold
    return race + sum(
        c.amount for c in state.stat_changes if c.stat == LastingStat.DEATH_THRESHOLD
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
        StatChange(index=index, stat=stat.value, amount=amount, reason=reason.value)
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


def servant_sacrifice(
    event: Buy | GrantFree, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Take Summon Undead Servant's Life (or Death Threshold) when a level is bought:
    "the character must sacrifice a further <n> Life Points" (R131)."""
    purchase = event.purchase
    if not isinstance(purchase, CastingPurchase):
        return []

    if chain_name(purchase.entry) != _SERVANT:
        return []

    number = _TRAILING_NUMBER.search(purchase.entry)
    life = int(number.group(1)) if number else 1
    if isinstance(event, Buy) and event.sacrifice_death_threshold:
        thresholds = math.ceil(life / LIFE_PER_DEATH_THRESHOLD)
        _record(
            index,
            LastingStat.DEATH_THRESHOLD,
            -thresholds,
            ChangeReason.UNDEAD_SERVANT,
            state,
        )
        return [
            note(
                CharacterCheck.STAT_CHANGE,
                f"{thresholds} Death Threshold sacrificed for {purchase.entry}",
            ),
            *_threshold_findings(state, engine),
        ]

    _record(index, LastingStat.LIFE, -life, ChangeReason.UNDEAD_SERVANT, state)
    return [
        note(CharacterCheck.STAT_CHANGE, f"{life} Life sacrificed for {purchase.entry}")
    ]


def remove_purchases(
    event: RemovePurchases,
    state: CharacterState,
    missing: Callable[[Purchase, CharacterState], list[str]],
) -> list[EventFinding]:
    """Remove purchases (refunding what was paid, if so); `missing` lists what a
    purchase still owned lacks, to warn about those this removal leaves lacking."""
    findings: list[EventFinding] = []
    before = {id(owned): set(missing(owned.purchase, state)) for owned in state.held()}
    refunded = 0
    removed: list[str] = []
    for purchase in event.purchases:
        owned = _to_remove(purchase, state)
        if owned is None:
            findings.append(
                block(CharacterCheck.REMOVAL, f"{purchase_name(purchase)} isn't owned")
            )
            continue

        owned.lost = True
        owned.removed = event.reason.value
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
            for m in missing(owned.purchase, state)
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
    """The owned purchase a removal takes: the first that matches, or for a stat
    point the latest (see the module docstring)."""
    matching = state.all_owned(purchase)
    if isinstance(purchase, StatPurchase):
        return matching[-1] if matching else None

    return next(iter(matching), None)
