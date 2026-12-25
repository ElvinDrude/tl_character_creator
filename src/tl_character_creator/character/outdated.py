"""Purchases naming something a rules change renamed or removed (`rules.changelog`):
a renamed one is replayed as the new name, a removed or rescaled one is refunded and
flagged for the player to edit (R5, R156-R158)."""

from __future__ import annotations

from dataclasses import dataclass

from ..engine import CastingPurchase, Purchase, SkillPurchase
from ..engine.details import TrapDetail, WeaponDetail
from ..rules.changelog import ChangedItem, RulesChange


@dataclass(frozen=True)
class Outdated:
    """A purchase's match in the rules-change map."""

    change: RulesChange
    name: str
    """The old name the purchase used."""


def find_outdated(purchase: Purchase, changes: list[RulesChange]) -> Outdated | None:
    """The rules change a purchase's skill, casting or trap name matches, if any."""
    if isinstance(purchase, CastingPurchase):
        name, casting_list = purchase.entry, purchase.casting_list
        item = ChangedItem.CASTING
    elif isinstance(purchase, SkillPurchase) and isinstance(
        purchase.detail, TrapDetail
    ):
        name, casting_list, item = purchase.detail.trap, None, ChangedItem.TRAP
    elif isinstance(purchase, SkillPurchase):
        name, casting_list, item = purchase.skill, None, ChangedItem.SKILL
    else:
        return None

    words = name.split(" ")
    # The name itself, and its leading words for prefixes: "Medium", "Medium Shield".
    keys = [name, *(" ".join(words[:n]) for n in range(1, len(words)))]
    index = _index(changes)
    candidates = [c for key in keys for c in index.get((item, key), [])]

    for change in sorted(candidates, key=changes.index):  # the map's order decides
        if change.matches(name, casting_list):
            return Outdated(change, name)

    return None


_Index = dict[tuple[ChangedItem, str], list[RulesChange]]
"""The rules-change map by (item, old name)."""

_INDEXES: dict[int, tuple[list[RulesChange], _Index]] = {}
"""The rules-change map by (item, old name), by map id (with the map kept alive, so
its id can't be reused by another object)."""


def _index(changes: list[RulesChange]) -> _Index:
    """The map by (item, old name), built once: every purchase is looked up."""
    cached = _INDEXES.get(id(changes))
    if cached is not None and cached[0] is changes:
        return cached[1]

    index: _Index = {}
    for change in changes:
        index.setdefault((change.item, change.old), []).append(change)

    _INDEXES[id(changes)] = (changes, index)
    return index


def renamed_purchase(purchase: Purchase, outdated: Outdated) -> Purchase:
    """The purchase under the thing's new name."""
    new = outdated.change.renamed(outdated.name)
    if isinstance(purchase, CastingPurchase):
        return purchase.model_copy(update={"entry": new})

    if isinstance(purchase, SkillPurchase) and isinstance(purchase.detail, TrapDetail):
        detail = purchase.detail.model_copy(update={"trap": new})
        return purchase.model_copy(update={"detail": detail})

    if isinstance(purchase, SkillPurchase):
        weapon = outdated.change.weapon_type
        detail = purchase.detail if weapon is None else WeaponDetail(type=weapon)
        return purchase.model_copy(update={"skill": new, "detail": detail})

    return purchase
