"""Purchases naming something a rules change renamed or removed (`rules.changelog`):
a renamed one is replayed as the new name, a removed or rescaled one is refunded and
flagged for the player to edit (R5, R156-R158)."""

from __future__ import annotations

from dataclasses import dataclass

from ..engine import CastingPurchase, Purchase, SkillPurchase
from ..engine.details import TrapDetail, WeaponDetail
from ..rules.changelog import ChangedItem, RulesChange
from ..rules.curation import Curation


@dataclass(frozen=True)
class Outdated:
    """A purchase's match in the rules-change map."""

    change: RulesChange
    name: str
    """The old name the purchase used."""


def find_outdated(purchase: Purchase, curation: Curation) -> Outdated | None:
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
    candidates = [c for key in keys for c in curation.changes_named(item, key)]
    order = curation.rules_changes.index  # the map's order decides
    for change in sorted(candidates, key=order):
        if change.matches(name, casting_list):
            return Outdated(change, name)

    return None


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
