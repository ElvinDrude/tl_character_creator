"""Read the Barbarians page's companion tables: the Fetch's and the Spirit Guide's base
abilities and the CPs to improve them ("Ability | Base | CPs")."""

from __future__ import annotations

import re

from bs4 import Tag

from tl_character_creator.rules.companions import (
    Companion,
    CompanionAbility,
    CompanionKind,
    CompanionRow,
)
from tl_character_creator.rules.formulas import CostFormula, parse_formula

from .pages import SnapshotPages, cells, text

BARBARIANS_PAGE = "Barbarians"

SECTIONS = {
    "fetch": (CompanionKind.FETCH, "Witch Doctor"),
    "spirit": (CompanionKind.SPIRIT_GUIDE, "Shaman"),
}
"""Heading id of each companion's section -> the companion and the class calling it."""

_SLOTS = re.compile(r"^(\d+) level (\d+)$")


def extract_companions(pages: SnapshotPages) -> list[Companion]:
    """The Fetch and the Spirit Guide, each from the first table after its heading."""
    soup = pages.soup(BARBARIANS_PAGE)
    companions: list[Companion] = []
    for heading_id, (kind, class_name) in SECTIONS.items():
        heading = soup.find(id=heading_id)
        table = heading.find_next("table") if heading is not None else None
        if not isinstance(table, Tag):
            raise ValueError(f"{BARBARIANS_PAGE}: no {kind} table")

        companions.append(_companion(table, kind, class_name))

    return companions


def _companion(table: Tag, kind: CompanionKind, class_name: str) -> Companion:
    """One companion's table."""
    rows: list[CompanionRow] = []
    slots: list[int] = []
    spells: CostFormula | None = None
    for row in table.find_all("tr"):
        values = [text(c) for c in cells(row)]
        if len(values) != 3 or values[0] == "Ability" or not any(values):
            continue

        name, base, cost = values
        if not name:  # a further base spell slot ("1 level 1")
            slots += _slots(base, kind)
            continue

        ability = CompanionAbility(name)
        formula = _cost(cost, kind)
        if ability is CompanionAbility.SPELLS:
            slots += _slots(base, kind)
            spells = formula
            continue

        rows.append(CompanionRow(ability=ability, base=int(base), cost=formula))

    if spells is not None:
        spell_row = CompanionRow(
            ability=CompanionAbility.SPELLS, base=len(slots), cost=spells
        )
        rows.append(spell_row)

    return Companion(name=kind, class_name=class_name, rows=rows, spell_slots=slots)


def _cost(value: str, kind: CompanionKind) -> CostFormula:
    """A CPs cell as a cost formula, like a race table's."""
    try:
        return parse_formula(value)
    except ValueError:
        raise ValueError(
            f"{BARBARIANS_PAGE}: {kind}: unexpected CPs {value!r}"
        ) from None


def _slots(value: str, kind: CompanionKind) -> list[int]:
    """A Spells base cell ("1 level 0"): the slots' levels."""
    match = _SLOTS.match(value)
    if match is None:
        raise ValueError(f"{BARBARIANS_PAGE}: {kind}: unexpected spell slots {value!r}")

    return [int(match.group(2))] * int(match.group(1))
