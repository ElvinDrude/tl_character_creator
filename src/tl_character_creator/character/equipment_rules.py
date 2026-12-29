"""Guild requirements and vows on equipment, checked against the inventory (the
`forbid_equipment` effect).

- **Heavy armour** (Pathfinders, Archers: "never wear heavy armour") and **large
  shields** ("never use any shield other than a small shield"): R60.
- **Metal armour** (Foresters, Druids, Dark Druids): heavy armour, and a note on
  Reinforced Leather pieces, which may be studded (R225).
- **Metal weapons** (Druids, Dark Druids): by the item's material, or its kind's in the
  Normal Damage table (R226).
- **Mundane only** (the Paladins' Vow of Poverty): Standard quality and no spells or
  miracles, the dedicated weapon apart (R227).
- **Item castings:** a casting the rules don't have; any on a dedicated weapon.

Every item in the inventory counts as worn or used, as for the armour sheet.
"""

from __future__ import annotations

from typing import assert_never

from ..engine import CostEngine
from ..engine.base import ActiveEffect
from ..rules.castings import CastingEntry, CastingList
from ..rules.curation import GuildPart
from ..rules.effects import ForbidEquipment
from ..rules.equipment import ArmourGroup, Quality, ShieldSize
from ..rules.frozen import FrozenModel
from ..rules.skill_names import SkillChain
from .inventory import (
    Acts,
    ArmourItem,
    Item,
    ItemCasting,
    ShieldItem,
    WeaponItem,
    WornItem,
    where_it_acts,
)
from .shields import shield_size
from .state import CharacterState


class EquipmentCheck(FrozenModel):
    """Inventory items of a kind the rules don't have, a guild requirement or vow
    bars, or holding a spell or miracle they can't, and items that break a requirement
    only in a case the inventory can't tell."""

    problems: list[str]
    """E.g. 'Chain (Chest): heavy armour (Pathfinders: "never wear heavy armour.")'."""
    notes: list[str]
    """E.g. a Reinforced Leather piece for a Forester: barred if it's studded."""


def equipment_check(state: CharacterState, engine: CostEngine) -> EquipmentCheck:
    """Check every inventory item against the guild's equipment rules in force, and
    the spells and miracles items hold."""
    problems: list[str] = []
    notes: list[str] = []
    for active, effect in _forbidding(state, engine):
        for item in state.inventory:
            broken, maybe = _rule_breaks(active, effect, item, state, engine)
            problems += broken
            notes += maybe

    problems += casting_problems(state, engine)
    return EquipmentCheck(problems=state.unknown_items + problems, notes=notes)


def item_equipment(
    item: Item, state: CharacterState, engine: CostEngine
) -> EquipmentCheck:
    """What the guild's equipment rules in force, and the castings it holds, say
    against one inventory item (as `equipment_check` says them)."""
    problems: list[str] = []
    notes: list[str] = []
    for active, effect in _forbidding(state, engine):
        broken, maybe = _rule_breaks(active, effect, item, state, engine)
        problems += broken
        notes += maybe

    return EquipmentCheck(problems=problems + _held_problems(item, engine), notes=notes)


def _forbidding(
    state: CharacterState, engine: CostEngine
) -> list[tuple[ActiveEffect, ForbidEquipment]]:
    """The guild's equipment rules in force (requirements and vows)."""
    sections = (GuildPart.REQUIREMENTS, GuildPart.BONUSES)
    return [
        (active, active.effect)
        for active in engine.effects(state.context(), sections)
        if isinstance(active.effect, ForbidEquipment)
    ]


def _rule_breaks(
    active: ActiveEffect,
    effect: ForbidEquipment,
    item: Item,
    state: CharacterState,
    engine: CostEngine,
) -> tuple[list[str], list[str]]:
    """How an item breaks a rule, as problems, and as notes for a case the inventory
    can't tell."""
    rule = _rule(active, effect, state)
    broken, maybe = _breaks(effect, item, engine)
    return (
        [f"{item.label()}: {reason} ({rule})" for reason in broken],
        [f"{item.label()}: barred if it's {case} ({rule})" for case in maybe],
    )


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

        case WornItem():
            pass

        case _:
            assert_never(item)

    dedicated = isinstance(item, WeaponItem) and item.dedicated
    if effect.mundane_only and not dedicated:
        broken += _not_mundane(item)

    return broken, maybe


def _not_mundane(item: Item) -> list[str]:
    """What makes an item more than mundane: its quality, or the spells and miracles it
    holds (R227)."""
    reasons: list[str] = []
    quality = Quality.STANDARD if isinstance(item, WornItem) else item.quality
    if quality is not Quality.STANDARD:
        reasons.append(f"{quality} quality")

    if item.castings:
        reasons.append("magic or miraculous")

    return reasons


def casting_problems(state: CharacterState, engine: CostEngine) -> list[str]:
    """Spells and miracles in the inventory that can't be there: a casting the rules
    don't have, or any on a dedicated weapon ("can never be enchanted/consecrated to
    hold a spell/miracle", Paladins)."""
    return [p for item in state.inventory for p in _held_problems(item, engine)]


def _held_problems(item: Item, engine: CostEngine) -> list[str]:
    """The spells and miracles an item holds that can't be there (see
    `casting_problems`)."""
    problems: list[str] = []
    if isinstance(item, WeaponItem) and item.dedicated and item.castings:
        problems.append(
            f"{item.label()}: a dedicated weapon can never hold a spell or miracle"
        )

    for casting in item.castings:
        entry = _entry(casting, engine)
        if entry is None:
            problems.append(
                f"{item.label()}: {casting.casting_list} has no {casting.entry!r}"
            )
            continue

        casting_list, found = entry
        title = found.description
        target = casting_list.description(title).target if title else None
        if where_it_acts(item, target, casting.use) is Acts.NOWHERE:
            problems.append(
                f"{item.label()}: a {casting.label()} can't be embedded in it "
                f"(Target: {target}; Creating Items)"
            )

    return problems


def _entry(
    casting: ItemCasting, engine: CostEngine
) -> tuple[CastingList, CastingEntry] | None:
    """The list and entry of an item's casting (None: the rules don't have it)."""
    try:
        casting_list = engine.dataset.casting_list(casting.casting_list)
    except KeyError:
        return None

    if not casting_list.has(casting.entry):
        return None

    return casting_list, casting_list.entry(casting.entry)
