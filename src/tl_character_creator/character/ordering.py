"""A valid order to buy a set of purchases in (the example sheets' timelines, the
planner's wish lists).

Purchases that need CP already spent (castings and rituals of level 5+, traps of level
3+, Creature / Forager Lore Mastery and above) come last, least demanding first, and
Chosen Weapon after Favoured Weapon. Otherwise the given order is kept (so chains stay
in order), except that a skill comes after the skills the Skills page says it needs
(Creature Lore after Recognise Creature).
"""

from __future__ import annotations

from collections.abc import Sequence

from ..engine import CastingPurchase, Purchase, SkillPurchase
from ..engine.access import LORE_CHAINS
from ..engine.details import chain_and_step
from ..rules.castings import TRAP_RANK_TO_LEARN
from ..rules.dataset import DataSet
from ..rules.names import MASTERY_STEPS, skill_base_name
from ..rules.skill_names import SkillName

HIGH_LEVEL = 5
"""Castings and rituals from this level need CP already spent (Castings page)."""


def buying_order(purchases: Sequence[Purchase], dataset: DataSet) -> list[int]:
    """The purchases' indexes in a valid buying order."""
    ordered = _prerequisites_first(purchases, dataset)
    return sorted(ordered, key=lambda i: _needs(purchases[i], dataset))


def spent_needed(purchase: Purchase, dataset: DataSet) -> int:
    """The CP that must already be spent before buying this (0: none)."""
    return _needs(purchase, dataset)[0]


def _prerequisites_first(purchases: Sequence[Purchase], dataset: DataSet) -> list[int]:
    """The indexes in the given order, except that a skill comes after the skills the
    Skills page says it needs. Steps of one chain keep their order."""
    needs: dict[str, set[str]] = {}
    for prerequisite in dataset.skill_prerequisites:
        needs.setdefault(prerequisite.skill, set()).add(prerequisite.needs)

    names = [
        skill_base_name(p.skill) if isinstance(p, SkillPurchase) else None
        for p in purchases
    ]
    chains = [_chain(n) for n in names]
    after: list[set[int]] = []
    for i, name in enumerate(names):
        wanted = needs.get(name or "", set())
        earlier_steps = {
            j for j in range(i) if chains[j] is not None and chains[j] == chains[i]
        }
        after.append({j for j, n in enumerate(names) if n in wanted} | earlier_steps)

    ordered: list[int] = []
    while len(ordered) < len(purchases):
        ready = next(
            i
            for i in range(len(purchases))
            if i not in ordered and after[i] <= set(ordered)
        )
        ordered.append(ready)

    return ordered


def _chain(name: str | None) -> str | None:
    """A skill's chain (the skill itself if it isn't a chain step)."""
    if name is None:
        return None

    step = chain_and_step(name)
    return step[0] if step else name


def _needs(purchase: Purchase, dataset: DataSet) -> tuple[int, int]:
    """Sort key: (CP that must already be spent, Chosen Weapon after the rest)."""
    table = {r.level: r for r in dataset.casting_rank_to_learn}
    spent = 0
    if isinstance(purchase, CastingPurchase):
        level = dataset.casting_list(purchase.casting_list).entry(purchase.entry).level
        rank = table[level].instant_cast if level in table else None
        if level >= HIGH_LEVEL and rank is not None:
            spent = rank * 10
    elif isinstance(purchase, SkillPurchase):
        base = skill_base_name(purchase.skill)
        if (
            base in (SkillName.MAGIC_RITUAL, SkillName.RELIGIOUS_CEREMONY)
            and purchase.level >= HIGH_LEVEL
        ):
            spent = table[purchase.level].ritual * 10 if purchase.level in table else 0
        elif base == SkillName.CREATE_TRAP:
            spent = TRAP_RANK_TO_LEARN.get(purchase.level, 0) * 10
        elif base.startswith(tuple(f"{c} " for c in LORE_CHAINS)):
            step = MASTERY_STEPS.index(base.split(" ", 2)[2])
            spent = TRAP_RANK_TO_LEARN.get(step, 0) * 10

        if base == SkillName.CHOSEN_WEAPON:
            return spent, 1

    return spent, 0
