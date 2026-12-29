"""Rows bought once per choice, not as a ladder: each purchase names what it's
for (an Adept's ability and weapon or chain, a Favoured Weapon, a trap, a
background skill, the two armours of Enhanced Combination, the castings a
Multicast combines). A skill tab lists what's owned of such a row and offers an
"Add..." card (user, 2026-12-29); this module says what's owned and what the card
can offer. No Qt here.
"""

from __future__ import annotations

import re
from enum import StrEnum

from pydantic import Field

from ..character.identity import REPEATABLE_ROWS, armours_at, is_trap, normalise
from ..character.state import CharacterState, FreeOrigin, purchase_name
from ..engine import (
    CastingPurchase,
    CombinedPurchase,
    CostEngine,
    Purchase,
    SkillPurchase,
)
from ..engine.details import AdeptDetail, TrapDetail, WeaponDetail, describe
from ..rules.adepts import AdeptCuration
from ..rules.backgrounds import BACKGROUND_LEVELS, free_background_allowance
from ..rules.castings import CastingKind, CastingType
from ..rules.frozen import FrozenModel
from ..rules.models import SkillCost
from ..rules.names import chain_name, chain_title, skill_base_name
from ..rules.skill_names import MasteryStep, SkillName, chain_step
from ..rules.skill_rules import AdeptAbility
from ..rules.weapons import ARMOUR_CHAINS, WEAPON_CHAINS, WeaponType


class RowKind(StrEnum):
    """What a row's purchases name, which decides its card's form."""

    ADEPT = "adept"
    """An ability, and the weapon type or chain it's for (none for Armour)."""
    FAVOURED = "favoured"
    """A weapon style, and the weapon's name."""
    SUBDUE = "subdue"
    """A melee weapon type."""
    BACKGROUND = "background"
    """A background skill and its level."""
    ARMOUR_PAIR = "armour_pair"
    """Two armours (the same one twice: both its layers)."""
    COMBINED = "combined"
    """Two or more castings (or traps) owned, used together."""
    USE = "use"
    """Nothing to name: each purchase is one more use (Lethal Strike)."""


CHOICE_ROWS: dict[str, RowKind] = {
    SkillName.WEAPON_ADEPT: RowKind.ADEPT,
    SkillName.ARMOUR_ADEPT: RowKind.ADEPT,
    SkillName.MAGIC_ADEPT: RowKind.ADEPT,
    SkillName.MIRACLE_ADEPT: RowKind.ADEPT,
    SkillName.FAVOURED_WEAPON: RowKind.FAVOURED,
    SkillName.CHOSEN_WEAPON: RowKind.FAVOURED,
    SkillName.SUBDUE_PROFICIENCY: RowKind.SUBDUE,
    SkillName.BACKGROUND_SKILLS: RowKind.BACKGROUND,
    SkillName.ENHANCED_COMBINATION: RowKind.ARMOUR_PAIR,
    SkillName.MULTICAST: RowKind.COMBINED,
    SkillName.COMBINED_PRAYER: RowKind.COMBINED,
    SkillName.MULTITRAP: RowKind.COMBINED,
    SkillName.LETHAL_STRIKE: RowKind.USE,
}
"""The rows bought once per choice, by their base name."""

ADEPT_CHAINS: dict[str, CastingKind] = {
    SkillName.MAGIC_ADEPT: CastingKind.SPELL,
    SkillName.MIRACLE_ADEPT: CastingKind.MIRACLE,
}
"""The Adepts bought for a chain, and its kind (Weapon Adepts are for a weapon
type, Armour Adepts for neither)."""

COMBINED_PARTS: dict[str, CastingKind] = {
    SkillName.MULTICAST: CastingKind.SPELL,
    SkillName.COMBINED_PRAYER: CastingKind.MIRACLE,
    SkillName.MULTITRAP: CastingKind.TRAP,
}
"""What each combining row combines."""


class Bought(FrozenModel):
    """One purchase of a choice row."""

    label: str
    """What it's for, in short (e.g. "Swift, 1H Sharp")."""
    name: str
    """In full (e.g. "Weapon Adept (Swift, 1H Sharp)")."""
    purchase: Purchase
    cost: int
    index: int
    """The event that bought it (`Owned.index`)."""
    free: bool = False
    """Owned for nothing (a grant)."""
    removable: bool = True
    """Removed here: bought, or a free background level or guild's free skill
    (chosen here too); not another grant (the race's, Kingdom Favour's)."""


class Uses(FrozenModel):
    """The uses owned of one thing a row bought again and again is for (e.g.
    three Disarms for 1H Sharp), and what one more would cost."""

    label: str
    name: str
    purchase: Purchase
    count: int
    cost: int
    """What they cost together."""
    removable: list[int]
    """The events that bought them with CP, oldest first (grants aren't removed
    here)."""
    next_cost: int | None = None
    """What one more costs (None: it can't be bought)."""
    next_blocks: list[str] = Field(default_factory=list[str])
    """Why one more can't be bought (e.g. a Through needing a Piercing first)."""
    next_warnings: list[str] = Field(default_factory=list[str])
    """What one more would need approved."""


class ChoiceRow(FrozenModel):
    """A row bought once per choice (or once per use): what's owned of it."""

    title: str
    """Its base name (e.g. "Weapon Adept")."""
    skill: str
    """Its race-table name (e.g. "Weapon Adept (per level)")."""
    kind: RowKind
    note: str | None = None
    """Its cost formula for the character's class (e.g. "10 x level")."""
    bought: list[Bought]
    closed: str | None = None
    """Why nothing can be added yet (its card would have nothing to offer, e.g.
    Subdue with no melee Weapon Proficiency): its Add... is off."""
    uses: list[Uses] = Field(default_factory=list[Uses])
    """A row bought again and again (Adepts, Lethal Strike): what's owned, one
    entry per thing it's for, each with its count (user, 2026-12-29: a row of a
    button per use grew too long). Empty for other rows."""

    @property
    def repeated(self) -> bool:
        """Whether it's bought again and again, each purchase a use."""
        return self.title in REPEATABLE_ROWS


def is_choice_row(row: SkillCost) -> bool:
    """Whether a race-table row is bought once per choice."""
    return skill_base_name(row.skill) in CHOICE_ROWS


def choice_row(row: SkillCost, state: CharacterState, engine: CostEngine) -> ChoiceRow:
    """A choice row, what the character owns of it, and why nothing can be
    added yet, if so."""
    base = skill_base_name(row.skill)
    bought = [
        Bought(
            label=_label(held.purchase),
            name=purchase_name(held.purchase),
            purchase=held.purchase,
            cost=held.cost,
            index=held.index,
            free=held.free is not None,
            removable=held.free in (None, FreeOrigin.BACKGROUND, FreeOrigin.GUILD),
        )
        for held in state.held()
        if _row_of(held.purchase) == base
    ]
    formula = row.costs.get(state.classes[0])
    return ChoiceRow(
        title=base,
        skill=row.skill,
        kind=CHOICE_ROWS[base],
        note=str(formula) if formula else None,
        bought=bought,
        closed=_closed(base, state, engine),
        uses=_uses(bought) if base in REPEATABLE_ROWS else [],
    )


def _closed(base: str, state: CharacterState, engine: CostEngine) -> str | None:
    """Why a row's card would have nothing to offer, if so: Subdue with no melee
    Weapon Proficiency (it needs one: Skills), a Magic / Miracle Adept with no
    chain known, Enhanced Combination with fewer than two armour skills at Mastery
    (R120), a combining row with fewer than two things to combine."""
    if base == SkillName.SUBDUE_PROFICIENCY and not subdue_weapon_types(state, engine):
        return "needs a melee Weapon Proficiency first"

    if base in ADEPT_CHAINS and not known_chains(state, engine, ADEPT_CHAINS[base]):
        return f"needs a {ADEPT_CHAINS[base].value} known first"

    if base == SkillName.ENHANCED_COMBINATION and len(armours(state)) < 2:
        return "needs Mastery in two armour skills first"

    if base in COMBINED_PARTS and len(combinable(state, engine, base)) < 2:
        return f"needs two {COMBINED_PARTS[base].value}s owned to combine"

    return None


def _uses(bought: list[Bought]) -> list[Uses]:
    """Purchases of the same thing together, with their count, in the order first
    bought (one more is priced by the catalogue)."""
    groups: dict[str, list[Bought]] = {}
    for one in bought:
        groups.setdefault(_same(one.purchase), []).append(one)

    return [
        Uses(
            label=same[0].label,
            name=same[0].name,
            purchase=same[0].purchase,
            count=len(same),
            cost=sum(one.cost for one in same),
            removable=[one.index for one in same if not one.free],
        )
        for same in groups.values()
    ]


def _same(purchase: Purchase) -> str:
    """What makes purchases the same thing (their row by its base name, level and
    detail), whatever name the row was saved under ("Weapon Adept" or "Weapon
    Adept (per level)")."""
    if isinstance(purchase, SkillPurchase):
        detail = purchase.detail.model_dump_json() if purchase.detail else ""
        return f"{skill_base_name(purchase.skill)}|{purchase.level}|{detail}"

    return purchase.model_dump_json()


def _row_of(purchase: Purchase) -> str | None:
    """The base name of the row a purchase is of (a skill or combined one)."""
    if isinstance(purchase, SkillPurchase | CombinedPurchase):
        return skill_base_name(purchase.skill)

    return None


def _label(purchase: Purchase) -> str:
    """What a choice row's purchase is for, in short: its detail (e.g. "Swift, 1H
    Sharp"), or a combined purchase's parts (e.g. "Fire Dart 2 + Ignite")."""
    if isinstance(purchase, CombinedPurchase):
        return " + ".join(_part_name(part) for part in purchase.parts)

    if isinstance(purchase, SkillPurchase) and purchase.detail is not None:
        label = describe(purchase.detail)
        if skill_base_name(purchase.skill) == SkillName.BACKGROUND_SKILLS:
            return f"{label} {BACKGROUND_LEVELS[purchase.level].short}"

        return label

    return purchase_name(purchase)


def _part_name(part: CastingPurchase | SkillPurchase) -> str:
    """A combined purchase's part: a casting's entry, a trap's name."""
    if isinstance(part, CastingPurchase):
        return part.entry

    if isinstance(part.detail, TrapDetail):
        return part.detail.trap

    return purchase_name(part)


# What a row's card can offer ------------------------------------------------------


def adept_abilities(engine: CostEngine, adept: str) -> list[AdeptAbility]:
    """An Adept's abilities, lowest level first."""
    found = [a for a in engine.dataset.adept_abilities if a.adept == adept]
    return sorted(found, key=lambda a: (a.level, a.name))


def adept_weapon_types(engine: CostEngine, ability: str) -> list[WeaponType]:
    """The weapon types a Weapon Adept ability can be bought for (all but those
    its rules exclude, e.g. Disarm isn't for Fist or Claw)."""
    curation: AdeptCuration | None = engine.curation.adept(SkillName.WEAPON_ADEPT)
    excluded = curation.not_for.get(ability) if curation else None
    barred: set[WeaponType] = set(excluded.types) if excluded else set()
    return [t for t in WeaponType if t not in barred]


def subdue_weapon_types(state: CharacterState, engine: CostEngine) -> list[WeaponType]:
    """The weapon types Subdue Proficiency can be bought for: melee weapons the
    character has the Weapon Proficiency of ("A character must have the
    appropriate Weapon Proficiency before they can take this skill", Skills)."""
    melee = engine.curation.skill_groups.groups["subdue_weapons"]
    return [
        t
        for t in WeaponType
        if (chain := WEAPON_CHAINS[t]) in melee  # never None: not a melee chain
        and state.owns(normalise(_proficiency(str(chain), t)))
    ]


def _proficiency(chain: str, weapon_type: WeaponType) -> SkillPurchase:
    """A weapon chain's Proficiency for one weapon type."""
    skill = chain_step(chain, MasteryStep.PROFICIENCY)
    return SkillPurchase(skill=skill, detail=WeaponDetail(type=weapon_type))


def favoured_weapon_types() -> list[WeaponType]:
    """The weapon styles a Favoured / Chosen Weapon can be priced as (those with a
    chain)."""
    return [t for t in WeaponType if WEAPON_CHAINS[t] is not None]


def known_chains(
    state: CharacterState, engine: CostEngine, kind: CastingKind
) -> list[tuple[str, str]]:
    """The chains of this kind the character knows a casting of, as (list, chain
    name) pairs (e.g. ("Fire", "Fire Dart")), in the order first bought. A guild
    list's chain keeps its own list (e.g. ("Illuminati", "Sun Dart")): the list it
    extends doesn't have it."""
    found: dict[tuple[str, str], None] = {}
    for held in state.held():
        purchase = held.purchase
        if not isinstance(purchase, CastingPurchase):
            continue

        try:
            listed = engine.dataset.casting_list(purchase.casting_list)
        except KeyError:  # a name the rules don't have (a block on its event)
            continue

        if listed.casting_kind is kind:
            found[(listed.name, chain_title(purchase.entry))] = None

    return list(found)


SELF, TOUCH, RANGED = "Self", "Touch", "20'"
"""How far a casting reaches, from its description's range ("Touch/20'")."""

SELF_TO_TOUCH = "Self To Touch"
TOUCH_TO_RANGE = "Touch to Range"
EXTEND_RANGE = "Extend Range"
DODGEABLE = ("Swift", "Undodgeable")
"""The Magic / Miracle Adept abilities limited to some chains (the rest, e.g.
Instant Cast, apply to any instant cast)."""


def adept_chains(
    state: CharacterState, engine: CostEngine, adept: str, ability: str
) -> list[tuple[str, str]]:
    """The chains known that a Magic / Miracle Adept ability can apply to
    (Skills): Self To Touch "turn a self only spell into a touch spell"; Touch to
    Range a touch spell (or a self only one, with Self To Touch bought for the
    chain: they're used together); Extend Range "must already have a 20' range"
    (or reach it by those); Swift and Undodgeable "only useful for offensive,
    dodgeable spells (not including area of effect)": taken as offensive at 20'
    (the data doesn't mark dodgeable: to revisit). Ritual Only castings never count
    ("can only be applied to instant cast spells")."""
    return [
        (listed, chain)
        for listed, chain in known_chains(state, engine, ADEPT_CHAINS[adept])
        if _applies(
            ability, _castings(engine, listed, chain), _bought(state, adept, chain)
        )
    ]


def _applies(
    ability: str, castings: list[tuple[set[str], bool]], bought: set[str]
) -> bool:
    """Whether an ability can apply to a chain of these castings (each how far it
    reaches, and whether it's offensive), given the abilities `bought` for it."""
    for reach, offensive in castings:
        self_only, touch_only = reach == {SELF}, reach == {TOUCH}
        if ability == SELF_TO_TOUCH and self_only:
            return True

        if ability == TOUCH_TO_RANGE and (
            touch_only or (self_only and SELF_TO_TOUCH in bought)
        ):
            return True

        if ability == EXTEND_RANGE and (
            RANGED in reach
            or (touch_only and TOUCH_TO_RANGE in bought)
            or (self_only and {SELF_TO_TOUCH, TOUCH_TO_RANGE} <= bought)
        ):
            return True

        if ability in DODGEABLE and offensive and RANGED in reach:
            return True

        if ability not in (SELF_TO_TOUCH, TOUCH_TO_RANGE, EXTEND_RANGE, *DODGEABLE):
            return True

    return False


def _bought(state: CharacterState, adept: str, chain: str) -> set[str]:
    """The abilities of an Adept owned for a chain."""
    return {
        held.purchase.detail.ability
        for held in state.held()
        if isinstance(held.purchase, SkillPurchase)
        and skill_base_name(held.purchase.skill) == adept
        and isinstance(held.purchase.detail, AdeptDetail)
        and held.purchase.detail.chain == chain
    }


def _castings(
    engine: CostEngine, listed: str, chain: str
) -> list[tuple[set[str], bool]]:
    """A chain's instant castings (in its list, or a guild list extending it):
    how far each reaches, and whether it's offensive."""
    wanted = chain_name(chain)
    found: list[tuple[set[str], bool]] = []
    for casting_list in engine.dataset.castings:
        if listed not in (casting_list.name, casting_list.base_list):
            continue

        for entry in casting_list.entries:
            if chain_name(entry.name) != wanted or entry.description is None:
                continue

            described = casting_list.description(entry.description)
            if CastingType.RITUAL_ONLY in described.types:
                continue

            offensive = CastingType.OFFENSIVE in described.types
            found.append((_reach(described.range), offensive))

    return found


def _reach(written: str | None) -> set[str]:
    """How far a casting reaches, from its range ("Touch/20'", "Self/Touch",
    "Touch (weapon)/Self (protection)")."""
    found: set[str] = set()
    for part in re.split(r"[/,]", written or ""):
        word = part.strip()
        if word.startswith(SELF):
            found.add(SELF)
        elif word.startswith(TOUCH):
            found.add(TOUCH)
        elif word.startswith("20"):
            found.add(RANGED)

    return found


def background_skills(state: CharacterState, engine: CostEngine) -> list[str]:
    """The background skills, the character's background's first (those its free
    levels can be: Backgrounds)."""
    every = engine.dataset.background_skills
    if state.background is None:
        return list(every)

    own = engine.dataset.background(state.background).skills
    return [*own, *(name for name in every if name not in own)]


def free_background_levels(state: CharacterState) -> tuple[int, int]:
    """The free background skill levels left, and how many the character's Rank
    allows (4 up to Rank 10, one more every 10 Ranks: Backgrounds)."""
    allowed = free_background_allowance(state.rank)
    used = sum(1 for held in state.held() if held.free is FreeOrigin.BACKGROUND)
    return max(0, allowed - used), allowed


def why_not_free(state: CharacterState, engine: CostEngine, name: str) -> str | None:
    """Why a level of this background skill can't be one of the free ones, if it
    can't ("Free background skills ... must be ones their background has access
    to", and only so many: Backgrounds)."""
    if state.background is None:
        return "choose the background in Basics first"

    if name not in engine.dataset.background(state.background).skills:
        return f"{name} isn't a {state.background} background skill"

    left, allowed = free_background_levels(state)
    if not left:
        return f"all {allowed} free levels for Rank {state.rank} are used"

    return None


def armours(state: CharacterState) -> list[str]:
    """The armours Enhanced Combination can be learnt for: those the character
    has at Mastery, once per layer (one armour twice: both its layers, R120)."""
    held = armours_at(state, MasteryStep.MASTERY)
    return [armour for armour in ARMOUR_CHAINS for a, _ in sorted(held) if a == armour]


def combinable(
    state: CharacterState, engine: CostEngine, row: str
) -> list[tuple[str, CastingPurchase | SkillPurchase]]:
    """What a combining row can combine: the castings (Multicast: spells, Combined
    Prayer: miracles) or traps (Multitrap) the character owns, as (name, purchase)
    pairs."""
    kind = COMBINED_PARTS[row]
    found: list[tuple[str, CastingPurchase | SkillPurchase]] = []
    for held in state.held():
        purchase = held.purchase
        if kind is CastingKind.TRAP:
            if (
                isinstance(purchase, SkillPurchase)
                and isinstance(purchase.detail, TrapDetail)
                and is_trap(purchase.detail.trap)  # not Disable Trap
            ):
                found.append((purchase.detail.trap, purchase))

            continue

        if not isinstance(purchase, CastingPurchase):
            continue

        try:
            listed = engine.dataset.casting_list(purchase.casting_list)
        except KeyError:
            continue

        if listed.casting_kind is kind:
            found.append((purchase.entry, purchase))

    return found
