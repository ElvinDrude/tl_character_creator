"""Guild requirements and vows on equipment, checked against the inventory (the
`forbid_equipment` effect).

- **Heavy armour** (Pathfinders, Archers: "never wear heavy armour") and **large
  shields** ("never use any shield other than a small shield"): R60.
- **Metal armour** (Foresters, Druids, Dark Druids): heavy armour, and a note on
  Reinforced Leather pieces, which may be studded (R225).
- **Metal weapons** (Druids, Dark Druids): by the item's material, or its kind's in the
  Normal Damage table (R226).
- **Standard quality only** (the Paladins' Vow of Poverty), the dedicated weapon apart
  (R227).

Every item in the inventory counts as worn or used, as for the armour sheet.
"""

from __future__ import annotations

from typing import assert_never

from ..engine import CostEngine
from ..engine.base import ActiveEffect
from ..rules.curation import GuildPart
from ..rules.effects import ForbidEquipment
from ..rules.equipment import ArmourGroup, Quality, ShieldSize
from ..rules.frozen import FrozenModel
from ..rules.skill_names import SkillChain
from .inventory import ArmourItem, Item, ShieldItem, WeaponItem
from .shields import shield_size
from .state import CharacterState


class EquipmentCheck(FrozenModel):
    """Inventory items a guild requirement or vow bars, and items that break one only
    in a case the inventory can't tell."""

    problems: list[str]
    """E.g. 'Chain (Chest): heavy armour (Pathfinders: "never wear heavy armour.")'."""
    notes: list[str]
    """E.g. a Reinforced Leather piece for a Forester: barred if it's studded."""


def equipment_check(state: CharacterState, engine: CostEngine) -> EquipmentCheck:
    """Check every inventory item against the guild's equipment rules in force."""
    problems: list[str] = []
    notes: list[str] = []
    sections = (GuildPart.REQUIREMENTS, GuildPart.BONUSES)
    for active in engine.effects(state.context(), sections):
        effect = active.effect
        if not isinstance(effect, ForbidEquipment):
            continue

        rule = _rule(active, effect, state)
        for item in state.inventory:
            broken, maybe = _breaks(effect, item, engine)
            problems += [f"{item.label()}: {reason} ({rule})" for reason in broken]
            notes += [
                f"{item.label()}: barred if it's {case} ({rule})" for case in maybe
            ]

    return EquipmentCheck(problems=problems, notes=notes)


def _rule(active: ActiveEffect, effect: ForbidEquipment, state: CharacterState) -> str:
    """The rule as the sheet names it: 'Pathfinders: "never wear heavy armour."'."""
    text = effect.rule or f'"{active.source}"'
    return f"{state.guild.guild}: {text}" if state.guild else text


def _breaks(
    effect: ForbidEquipment, item: Item, engine: CostEngine
) -> tuple[list[str], list[str]]:
    """What about an item breaks the rule, and what would break it in a case the
    inventory can't tell (a Reinforced Leather piece that may be studded: R225)."""
    broken: list[str] = []
    maybe: list[str] = []
    match item:
        case ArmourItem():
            armour = engine.dataset.armour(item.armour)
            if effect.heavy_armour and armour.group is ArmourGroup.HEAVY:
                broken.append("heavy armour")
            elif effect.metal_armour and armour.metal:
                broken.append("metal armour")
            elif effect.metal_armour and armour.skill == SkillChain.REINFORCED_LEATHER:
                maybe.append("studded leather")

        case WeaponItem():
            material = item.made_of(engine.dataset.weapon(item.weapon))
            if effect.metal_weapons and material.metal:
                broken.append("a metal weapon")

        case ShieldItem():
            size = shield_size(item, engine)
            if effect.small_shields_only and size is not ShieldSize.SMALL:
                broken.append(f"a {size.lower()} shield")

        case _:
            assert_never(item)

    dedicated = isinstance(item, WeaponItem) and item.dedicated
    if effect.standard_quality_only and not dedicated:
        if item.quality is not Quality.STANDARD:
            broken.append(f"{item.quality} quality")

    return broken, maybe
