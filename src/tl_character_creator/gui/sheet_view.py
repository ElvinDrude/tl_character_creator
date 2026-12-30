"""What the character sheet's Defence and Weapons tabs show, worked out from a replay:
the protection at each body location, the stats and penalties that matter, each
weapon's damage, each shield's Breakage Value, the inventory's items, and the
what-ifs. No Qt here.

Each value is shown one way first (as worn or carried: with the items' Permanent
castings, which are always active), then each of the engine's what-if rows (the
character's own castings at a duration, abilities in use): a row picked is shown in
place of the first (user, 2026-12-29: rows, not a switch per casting).
"""

from __future__ import annotations

from ..character import Character, Replay, character_stats
from ..character.armour import ArmourSheet, Penalty
from ..character.combat import WeaponDamage
from ..character.inventory import (
    ArmourItem,
    ItemKind,
    ShieldItem,
    WeaponItem,
    unknown_kind,
)
from ..character.item_checks import item_findings
from ..character.lines import ValueLine
from ..character.shields import ShieldBreakage
from ..character.state import CharacterState
from ..character.whatif import (
    WeaponCase,
    WeaponWhatIf,
    armour_what_if,
    plain_armour,
    plain_shield,
    plain_weapon_damage,
    shield_what_if,
    weapon_what_if,
)
from ..character.whatif.castings import WhatIfCase
from ..engine import CostEngine
from ..rules.equipment import BodyLocation, DamageType
from ..rules.frozen import FrozenModel
from ..rules.skill_names import RITUAL_SKILLS, SkillName
from .glyphs import DASH

AS_WORN = "As worn"
"""The armour's first row: with the items' Permanent castings, nothing cast."""
AS_CARRIED = "As carried"
"""A weapon's or shield's first row, likewise."""

PENALTY_SKILLS = {
    "Casting Penalty": SkillName.TRANSCEND_ARMOUR,
    "Dexterity Penalty": SkillName.MANOEUVRE_IN_ARMOUR,
}
"""The skill that takes each penalty down, named in how it's worked out."""


class Part(FrozenModel):
    """One part of a value: where it comes from, and how much it adds."""

    source: str
    amount: int


class LocationShown(FrozenModel):
    """The protection at one body location."""

    location: BodyLocation
    normal: int
    power: int
    halved: bool
    """A piece there is worn without its armour skill (its protection halved)."""
    parts: list[Part]
    """How the Normal protection is made up: each layer, then Combination, guild
    armour and Toughness."""


class PenaltyShown(FrozenModel):
    """The Casting or Dexterity Penalty, and how it's worked out."""

    name: str
    value: int
    how: str
    """E.g. "14 armour points over 6 locations: 3, less 1 from skills"."""


class ArmourShown(FrozenModel):
    """The armour one way: as worn, or a what-if row."""

    label: str
    """What's cast and in use (e.g. "Iron Skin 4"), or `AS_WORN`."""
    duration: str | None
    """How long the castings last (None: as worn, or abilities alone)."""
    locations: list[LocationShown]
    penalties: list[PenaltyShown]
    """Those that matter to the character."""
    dexterity: int
    """Effective Dexterity: Dexterity after the Dexterity Penalty (which
    Manoeuvre in Armour lowers first), never below 0. E.g. a penalty of 4 with
    Manoeuvre in Armour 1 and Dexterity 4: 1 (user, 2026-12-29)."""
    dexterity_how: str
    """How it's worked out: "less the Dexterity Penalty of 3"."""
    reductions: list[str]
    """Damage reduction, e.g. "DR 1 [Power] (Tough Hide)"."""
    notes: list[str]
    """Protection only against some attacks (e.g. "Bless 3: 6 Normal armour against
    Undead attacks")."""
    summary: str
    """The row in short: "Normal 7-9 / Power 2"."""


class ItemShown(FrozenModel):
    """An inventory item as listed."""

    index: int
    """Its place in the character's inventory (as saved)."""
    kind: ItemKind
    label: str
    castings: list[str]
    """The castings it holds (e.g. "Permanent Flame Blade 4")."""
    problems: list[str]
    """Warnings about it not yet approved (e.g. a guild's "never wear heavy
    armour"), and notes; they're in the findings too."""
    approved: list[str]
    """Warnings about it approved."""


class BreakageShown(FrozenModel):
    """A shield's Breakage Value one way: as carried, or a what-if row."""

    label: str
    duration: str | None
    breakage: int
    parts: list[Part]


class ShieldShown(FrozenModel):
    """A shield, with its Breakage Value each way."""

    item: ItemShown
    size: str
    step: str | None
    """The shield skill step for its size (None: no Proficiency)."""
    cases: list[BreakageShown]
    """As carried first, then the what-if rows."""


class DefenceView(FrozenModel):
    """The Defence tab."""

    stats: list[tuple[str, int]]
    """Life, Death Threshold, Willpower, Toughness, Dexterity (as bought)."""
    armour: list[ArmourShown]
    """As worn first, then the what-if rows."""
    pieces: list[ItemShown]
    shields: list[ShieldShown]
    worn: list[ItemShown]
    """Items worn for their castings (e.g. a ring)."""
    unknown: list[ItemShown]
    """Items of a kind the rules data doesn't have (left out of every value)."""
    problems: list[str]
    """About the armour as a whole, not one piece (e.g. Daily Power Armour costing
    more Gladiator Points than there are)."""


class DamageShown(FrozenModel):
    """A weapon's damage used one way, as carried or with a what-if row."""

    label: str
    duration: str | None
    damage: int
    soft: bool
    power: list[str]
    """Power damage calls, e.g. "Holy 2 (against Undead)"."""
    surprise: str | None
    """A surprise attack's damage, e.g. "Backstab +4: 13"."""
    parts: list[Part]


class ModeShown(FrozenModel):
    """A weapon used one way (a 2H Spear: Sharp with the head, Blunt with the haft),
    as carried first (if it can be used as it is), then the what-if rows."""

    damage_type: DamageType
    cases: list[DamageShown]


class WeaponCard(FrozenModel):
    """A weapon's card."""

    item: ItemShown | None
    """The inventory item (None: claws from Claw Hand, which only a casting
    gives)."""
    title: str
    modes: list[ModeShown]


class WeaponsView(FrozenModel):
    """The Weapons tab."""

    cards: list[WeaponCard]


def defence_view(
    character: Character, replay: Replay, engine: CostEngine
) -> DefenceView:
    """The Defence tab for a character (its inventory as saved) and its replay."""
    state = replay.state
    stats = character_stats(state, engine)
    items = _items(character, state, engine)
    by_state = state.inventory_places
    pieces = [i for i in items if i.kind is ItemKind.ARMOUR]
    worn = [i for i in items if i.kind is ItemKind.WORN]
    shields = _shields(state, engine, items, by_state)
    plain = plain_armour(state, engine)
    said = {p for item in items for p in [*item.problems, *item.approved]}
    armour = [_armour(AS_WORN, None, plain, [], state)]
    armour += [
        _armour(_label(case), case.duration, case.armour, case.notes, state)
        for case in armour_what_if(state, engine)
    ]
    unknown = [
        ItemShown(
            index=index,
            kind=item.kind,
            label=item.label(),
            castings=[],
            problems=[problem],
            approved=[],
        )
        for index, item in enumerate(character.inventory)
        if (problem := unknown_kind(item, engine.dataset)) is not None
    ]
    return DefenceView(
        stats=[
            ("Life", stats.life),
            ("Death Threshold", stats.death_threshold),
            ("Willpower", stats.willpower),
            ("Toughness", stats.toughness),
            ("Dexterity", stats.dexterity),
        ],
        armour=armour,
        pieces=pieces,
        shields=shields,
        worn=worn,
        unknown=unknown,
        problems=[p for p in plain.problems if p not in said],
    )


def weapons_view(
    character: Character, replay: Replay, engine: CostEngine
) -> WeaponsView:
    """The Weapons tab for a character (its inventory as saved) and its replay."""
    state = replay.state
    items = _items(character, state, engine)
    by_state = state.inventory_places
    shown = {i.index: i for i in items}
    what_ifs = weapon_what_if(state, engine)
    cards: list[WeaponCard] = []
    for place, item in enumerate(state.inventory):
        if not isinstance(item, WeaponItem):
            continue

        plain = plain_weapon_damage(item, state, engine)
        modes = [
            ModeShown(
                damage_type=damage.damage_type,
                cases=[
                    _damage(AS_CARRIED, None, damage),
                    *_damage_rows(what_ifs, place, damage.damage_type),
                ],
            )
            for damage in plain
        ]
        cards.append(
            WeaponCard(item=shown[by_state[place]], title=item.label(), modes=modes)
        )

    claws = [w for w in what_ifs if w.index is None]
    if claws:
        modes = [
            ModeShown(
                damage_type=w.cases[0].damage.damage_type,
                cases=[_damage(_label(c), c.duration, c.damage, c) for c in w.cases],
            )
            for w in claws
        ]
        cards.append(WeaponCard(item=None, title="Claws (Claw Hand)", modes=modes))

    return WeaponsView(cards=cards)


def has_castings(state: CharacterState) -> bool:
    """Whether the character has spells, miracles or ritual levels (the Casting
    Penalty matters to them)."""
    return bool(state.castings() or state.skills(RITUAL_SKILLS))


def _items(
    character: Character, state: CharacterState, engine: CostEngine
) -> list[ItemShown]:
    """The items the replay kept, each with the warnings and notes about it."""
    findings = item_findings(state, engine)
    places = state.inventory_places
    return [
        ItemShown(
            index=places[place],
            kind=item.kind,
            label=item.label(),
            castings=[c.label() for c in item.castings],
            problems=[
                f.message for f in findings if f.place == place and not f.approved
            ],
            approved=[f.message for f in findings if f.place == place and f.approved],
        )
        for place, item in enumerate(state.inventory)
    ]


def _shields(
    state: CharacterState,
    engine: CostEngine,
    items: list[ItemShown],
    places: list[int],
) -> list[ShieldShown]:
    """Each shield with its Breakage Value as carried, then with castings."""
    shown = {i.index: i for i in items}
    what_ifs = {w.index: w for w in shield_what_if(state, engine)}
    found: list[ShieldShown] = []
    for place, item in enumerate(state.inventory):
        if not isinstance(item, ShieldItem):
            continue

        plain = plain_shield(item, state, engine)
        rows = what_ifs[place].cases if place in what_ifs else []
        found.append(
            ShieldShown(
                item=shown[places[place]],
                size=plain.size,
                step=plain.step,
                cases=[
                    _breakage(AS_CARRIED, None, plain),
                    *(_breakage(_label(c), c.duration, c.shield) for c in rows),
                ],
            )
        )

    return found


def _breakage(
    label: str, duration: str | None, shield: ShieldBreakage
) -> BreakageShown:
    """A shield's Breakage Value one way."""
    return BreakageShown(
        label=label,
        duration=duration,
        breakage=shield.breakage,
        parts=_parts(shield.lines),
    )


def _armour(
    label: str,
    duration: str | None,
    armour: ArmourSheet,
    notes: list[str],
    state: CharacterState,
) -> ArmourShown:
    """The armour one way, with the penalties that matter to the character. A
    location's make-up names each piece without the locations it covers (it's
    there)."""
    pieces = {
        item.label(): item.piece_label()
        for item in state.inventory
        if isinstance(item, ArmourItem)
    }
    locations = [
        LocationShown(
            location=at.location,
            normal=at.normal,
            power=at.power,
            halved=any(layer.step is None for layer in at.layers),
            parts=[
                Part(
                    source=f"{pieces.get(layer.item, layer.item)}, "
                    f"layer {layer.layer}: "
                    f"{layer.step or 'no skill, halved'}",
                    amount=layer.protection,
                )
                for layer in at.layers
            ]
            + _parts(at.lines),
        )
        for at in armour.locations
    ]
    penalties: list[PenaltyShown] = []
    if has_castings(state):
        penalties.append(_penalty("Casting Penalty", armour.casting_penalty))

    penalties.append(_penalty("Dexterity Penalty", armour.dexterity_penalty))

    return ArmourShown(
        label=label,
        duration=duration,
        locations=locations,
        penalties=penalties,
        dexterity=armour.dexterity,
        dexterity_how=_effective(armour),
        reductions=[
            f"DR {r.amount} [{r.against}] ({r.source})" for r in armour.damage_reduction
        ],
        notes=notes,
        summary=_summary(locations),
    )


def _effective(armour: ArmourSheet) -> str:
    """How effective Dexterity is worked out: Dexterity, anything cast or an
    ability adds (e.g. "+2 Ring of Dexterity"), less the Dexterity Penalty."""
    penalty = armour.dexterity_penalty.penalty
    added = [f"+{line.amount} {line.source}" for line in armour.dexterity_parts[1:]]
    if not added and not penalty:
        return ""  # Dexterity as it is: nothing to explain

    how = ", ".join([*added, f"less the Dexterity Penalty of {penalty}"])
    return how + (" (never below 0)" if armour.dexterity == 0 and penalty else "")


def _penalty(name: str, penalty: Penalty) -> PenaltyShown:
    """A penalty and how it's worked out: the armour points' average, or an
    armouring that's worse (e.g. "Iron Skin 4's armouring: 4"), less a skill."""
    if not (penalty.armour_points or penalty.armouring.amount or penalty.offset):
        return PenaltyShown(name=name, value=penalty.penalty, how="")  # no armour

    how = f"{penalty.armour_points} armour points over 6 locations"
    if penalty.armouring.amount:
        how += f", but {penalty.armouring.source}'s armouring: {penalty.from_armour}"
    else:
        how += f": {penalty.from_armour}"

    if penalty.offset:
        how += f", less {penalty.offset} for {PENALTY_SKILLS[name]}"

    return PenaltyShown(name=name, value=penalty.penalty, how=how)


def _summary(locations: list[LocationShown]) -> str:
    """The protection in short, as a range over the locations ("Normal 7-9 / Power
    2")."""

    def span(values: list[int]) -> str:
        """The lowest and highest, or one number if they're the same."""
        low, high = min(values), max(values)
        return str(low) if low == high else f"{low}{DASH}{high}"

    text = f"Normal {span([at.normal for at in locations])}"
    powers = [at.power for at in locations]
    return text + (f" / Power {span(powers)}" if any(powers) else "")


def _damage_rows(
    what_ifs: list[WeaponWhatIf], place: int, damage_type: DamageType
) -> list[DamageShown]:
    """The what-if rows of the weapon at this place in the replay's inventory, used
    this way."""
    return [
        _damage(_label(case), case.duration, case.damage, case)
        for w in what_ifs
        if w.index == place
        for case in w.cases
        if case.damage.damage_type is damage_type
    ]


def _damage(
    label: str,
    duration: str | None,
    damage: WeaponDamage,
    case: WeaponCase | None = None,
) -> DamageShown:
    """A weapon's damage one way (a what-if row's Power calls are its own)."""
    calls = case.power if case is not None else damage.power
    surprise = damage.surprise
    return DamageShown(
        label=label,
        duration=duration,
        damage=damage.damage,
        soft=damage.soft,
        power=[call.label() for call in calls],
        surprise=f"{surprise.source} +{surprise.amount}: {damage.with_surprise}"
        if surprise.amount
        else None,
        parts=_parts(damage.lines),
    )


def _label(case: WhatIfCase) -> str:
    """A what-if row's castings and abilities, as one line."""
    return ", ".join([*case.castings, *case.abilities])


def _parts(lines: list[ValueLine]) -> list[Part]:
    """Value lines as parts (those adding nothing left out)."""
    return [
        Part(source=line.source, amount=line.amount) for line in lines if line.source
    ]
