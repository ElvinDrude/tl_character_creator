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

    for change in changes:
        if change.item is item and change.matches(name, casting_list):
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
