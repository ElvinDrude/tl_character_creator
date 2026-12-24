"""Turn a character sheet into a timeline, for replaying (and later importing).

A sheet lists what a character has, not when it was bought. The timeline creates the
character with all the sheet's CP, records the CP spent on things the app can't price
(the sheet's costed `other:` lines) first, then buys everything in an order that is
valid where possible: purchases that need CP already spent (castings and rituals of
level 5+, traps of level 3+, Creature / Forager Lore Mastery and above) come last,
least demanding first, and Chosen Weapon after Favoured Weapon. Otherwise the sheet's
order is kept (so chains stay in order).
"""

from __future__ import annotations

from ..character import (
    Adjustment,
    Buy,
    Character,
    Created,
    Event,
    FreeSource,
    GrantFree,
    SpendCP,
)
from ..engine import CastingPurchase, Purchase, SkillPurchase
from ..engine.access import LORE_CHAINS, TRAP_RANK_TO_LEARN
from ..rules.dataset import DataSet
from ..rules.names import MASTERY_STEPS, skill_base_name
from .sheet import Sheet, casting_purchase, skill_purchases

_HIGH_LEVEL = 5
"""Castings and rituals from this level need CP already spent (Castings page)."""


def sheet_to_character(sheet: Sheet, dataset: DataSet) -> Character:
    """A timeline that buys everything on the sheet."""
    race = dataset.race(sheet.race)
    created = Created(
        race=sheet.race,
        classes=sheet.classes,
        cp=sheet.cp or 20,
        path=sheet.path,
        guild=sheet.guild,
        guild_subtype=sheet.guild_subtype,
        guild_choices={
            k: [v] if isinstance(v, str) else v for k, v in sheet.guild_choices.items()
        },
    )
    gains: list[tuple[Purchase, bool]] = []
    for line in sheet.skills:
        gains += [(p, line.free) for p in skill_purchases(line.text, sheet, race)]

    for lists in (sheet.spells, sheet.miracles):
        for list_name, lines in lists.items():
            gains += [
                (casting_purchase(list_name, line.text, dataset), line.free)
                for line in lines
            ]

    ordered = sorted(gains, key=lambda gain: _needs(gain[0], dataset))
    events: list[Event] = [created]
    if sheet.bonus_cp:
        events.append(Adjustment(cp=sheet.bonus_cp, note="bonus CP on the sheet"))

    events += [
        SpendCP(cp=line.cost, note=line.text)
        for line in sheet.other
        if line.cost and not line.free
    ]
    for purchase, free in ordered:
        if free:
            events.append(GrantFree(purchase=purchase, source=FreeSource.OTHER))
        else:
            events.append(Buy(purchase=purchase))

    return Character(name=sheet.name, notes=sheet.notes, events=events)


def _needs(purchase: Purchase, dataset: DataSet) -> tuple[int, int]:
    """Sort key: (CP that must already be spent, Chosen Weapon after the rest)."""
    table = {r.level: r for r in dataset.casting_rank_to_learn}
    spent = 0
    if isinstance(purchase, CastingPurchase):
        level = dataset.casting_list(purchase.casting_list).entry(purchase.entry).level
        rank = table[level].instant_cast if level in table else None
        if level >= _HIGH_LEVEL and rank is not None:
            spent = rank * 10
    elif isinstance(purchase, SkillPurchase):
        base = skill_base_name(purchase.skill)
        if (
            base in ("Magic Ritual", "Religious Ceremony")
            and purchase.level >= _HIGH_LEVEL
        ):
            spent = table[purchase.level].ritual * 10 if purchase.level in table else 0
        elif base == "Create Trap":
            spent = TRAP_RANK_TO_LEARN.get(purchase.level, 0) * 10
        elif base.startswith(tuple(f"{c} " for c in LORE_CHAINS)):
            step = MASTERY_STEPS.index(base.split(" ", 2)[2])
            spent = TRAP_RANK_TO_LEARN.get(step, 0) * 10

        if base == "Chosen Weapon":
            return spent, 1

    return spent, 0
