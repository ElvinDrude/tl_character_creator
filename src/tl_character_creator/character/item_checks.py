"""Warnings about the items in the inventory, checked against the character as they
stand now (the inventory isn't on the timeline): an armour piece's quality split
spending too much, an item a guild requirement or vow bars or holding a casting it
can't, a shield the character can't use. A warning can be approved, as one on an
event can: saved on the item (`approved`), so it no longer waits to be looked at
(user, 2026-12-29: "there's no way to Accept these issues")."""

from __future__ import annotations

from ..engine import CostEngine, Severity
from ..rules.frozen import FrozenModel
from .armour import split_problems
from .equipment_rules import item_equipment
from .findings import CharacterCheck
from .inventory import ArmourItem, Item, ShieldItem
from .state import CharacterState
from .whatif import plain_shield


class ItemFinding(FrozenModel):
    """A warning (or a note) about one inventory item."""

    place: int
    """The item's place in the replayed inventory (`CharacterState.inventory`)."""
    check: CharacterCheck
    severity: Severity
    message: str
    approved: bool
    """A warning approved on the item."""


def item_findings(state: CharacterState, engine: CostEngine) -> list[ItemFinding]:
    """The warnings and notes about each item in the inventory, in its order."""
    found: list[ItemFinding] = []
    for place, item in enumerate(state.inventory):
        said: list[tuple[CharacterCheck, Severity, str]] = []
        if isinstance(item, ArmourItem):
            said += [
                (CharacterCheck.ARMOUR_QUALITY, Severity.WARNING, problem)
                for problem in split_problems(item, engine)
            ]

        equipment = item_equipment(item, state, engine)
        said += [
            (CharacterCheck.EQUIPMENT, Severity.WARNING, problem)
            for problem in equipment.problems
        ]
        said += [
            (CharacterCheck.EQUIPMENT, Severity.NOTE, note) for note in equipment.notes
        ]
        if isinstance(item, ShieldItem):
            said += [
                (CharacterCheck.SHIELD, Severity.WARNING, problem)
                for problem in plain_shield(item, state, engine).problems
            ]

        found += [
            ItemFinding(
                place=place,
                check=check,
                severity=severity,
                message=message,
                approved=_approved(item, check, severity),
            )
            for check, severity, message in said
        ]

    return found


def _approved(item: Item, check: CharacterCheck, severity: Severity) -> bool:
    """Whether a warning of this check is approved on the item (a note needs no
    approval)."""
    return severity is Severity.WARNING and check in item.approved
