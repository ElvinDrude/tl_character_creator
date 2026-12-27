"""The character's own castings, for the what-if values (weapons:
`character.whatif.weapons`; armour: `character.whatif.armour`): the highest entry
known in each chain with curated effects (`data/curated/casting_effects.yaml`), cast at
full strength or down-cast, with the guild casting modifiers that cover it, and the
sets that can stack.

- The character's highest entry in each chain is cast, or an entry one, two or three
  steps down the chain (which needn't be known): the Castings page's down-casting.
- Weapon and defensive castings stack only from one School (spells) and one Principle /
  Sect (miracles) (Castings page, "Stacking Spells/Miracles").
- A created casting (no description of its own) gets a Player-created Castings
  example's effects if it's of that example's chain, on its list (Reinforce: R204).
- Guild casting modifiers count: a level bonus ("<n+1>": the clawed Animal Druid's
  Claw Hand, R178; the Towers' specialised chain), the highest that covers a casting
  (R184); another way to cast it (the Bladesinger's Mystic Blade as Normal damage); a
  Dexterity Penalty at most the character's Dexterity (the Animal Druid's Fur Skin).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from itertools import product
from typing import Generic, TypeVar

from pydantic import Field

from ...engine import CastingPurchase, CostEngine
from ...engine.base import value_covers
from ...rules.casting_effects import (
    CastingEffect,
    CastingEffects,
    CastingOption,
    Scaled,
)
from ...rules.castings import CastingKind, CastingLine, CastingList, CastingType
from ...rules.effects import (
    ArmourTrade,
    CastingModifier,
    amount_value,
)
from ...rules.equipment import ItemUse
from ...rules.frozen import FrozenModel
from ...rules.names import chain_name
from ...rules.skill_names import MasteryStep, step_number
from ..inventory import Acts, Item, where_it_acts
from ..lines import NO_LINE, ValueLine
from ..state import CharacterState
from ..stats import BonusInForce, bonuses_in_force

WHAT_IF_DROPS = (0, 1, 2, 3)
"""Levels dropped shown in the what-if: full strength, then 1 hour, 4 hours, 16 hours
(the user's choice)."""


_NUMBER = re.compile(r"(\d+)$")


class BestFor(StrEnum):
    """What a row is the best for (Normal or Power damage on a weapon, protection on
    armour), when castings that can't stack (Blade Sharp or Ice Blade), or an
    ability's choices (Gladiator Points), force a choice: both options are shown side
    by side."""

    BOTH = "Normal and Power"
    NORMAL = "Normal"
    POWER = "Power"


@dataclass(frozen=True)
class Known:
    """A chain of a casting the character knows, with its curated effects; or a
    casting an item in their inventory holds (`use`)."""

    casting_list: CastingList
    line: CastingLine
    index: int
    """The highest entry known in the line."""
    effects: CastingEffects
    extendable: bool
    """Whether it lasts 15 minutes, so it can be down-cast."""
    bonus: int
    """Levels added by a guild's casting modifier ("<n+1>")."""
    extra: tuple[CastingOption, ...]
    """Other ways to cast it on a weapon or the person, from guild casting
    modifiers."""
    penalty_at_most_dexterity: bool
    """Its armouring Dexterity Penalty is at most the character's Dexterity (a guild
    casting modifier: the Animal Druid's Fur Skin)."""
    types: tuple[CastingType, ...]
    """Its description's types (Defensive, Armouring ...)."""
    trade: ArmourTrade | None = None
    """Its protection may be given as the other kind (a guild casting modifier: e.g.
    the Tree Druid's Bark Skin, Normal to Power at 2:1; the Bladesinger's Mystic
    Armour, Power to Normal at 1:1)."""
    use: ItemUse | None = None
    """How the item holding it uses it (None: the character's own casting)."""
    holder: str = ""
    """The item holding it, as shown ("1H Sword")."""
    item: Item | None = None
    """The item it acts on, if it acts on the item holding it rather than its user
    (e.g. a sword's Permanent Flame Blade): only that item gets it."""

    @property
    def permanent(self) -> bool:
        """Whether it's an item's Permanent casting: "always active"."""
        return self.use is ItemUse.PERMANENT

    @property
    def on_person(self) -> bool:
        """Whether it's on the character (cast by them, or an item's acting on its
        user) rather than on one item."""
        return self.item is None

    def applies_to(self, item: Item) -> bool:
        """Whether it can be on this item: anything the character casts it on, or the
        item holding it (`where_it_acts`)."""
        return self.item is None or self.item is item

    def cast(self, dropped: int) -> tuple[str, int] | None:
        """The entry cast with `dropped` levels dropped, and its number (n), with any
        level bonus: added to a numbered entry's number ("<n+1>"; "a specialised Flame
        Blade 10 would act as a Flame Blade 11"); for an unnumbered one, the highest
        entry at most that many levels higher (Towers: "if the gaps are only one
        level, such as for the Earth spell Strength, the mastered spell will be cast at
        the next highest effect"). None if the chain is too short or it can't be
        down-cast. An item's Permanent casting is always at full strength."""
        if self.permanent:
            dropped = 0

        if dropped and not self.extendable:
            return None

        index = self.index - dropped
        if index < 0:
            return None

        entries = self.line.entries
        name = entries[index].name
        number = _NUMBER.search(name)
        if number:
            return name, int(number[1]) + self.bonus

        reach = entries[index].level + self.bonus
        return name, max(i for i, e in enumerate(entries) if e.level <= reach) + 1

    def group(self) -> tuple[CastingKind, str]:
        """What it stacks with: its School (spells) or Principle / Sect (miracles)."""
        listed = self.casting_list
        return listed.casting_kind, listed.base_list


@dataclass(frozen=True)
class Cast:
    """One known casting cast at one level."""

    known: Known
    entry: str
    n: int
    label: str


def stackable(casts: list[Cast]) -> list[list[Cast]]:
    """Every set of weapon (or defensive) castings that can be on a weapon (or a
    person) together: the spells of one School and the miracles of one Principle /
    Sect, or none of either ("Any spell from a different School will bounce",
    Castings). An item's Permanent casting is always on, so a set always has it: a
    casting of another School / Principle bounces. One of the same chain displaces it
    while it lasts (e.g. Cedric's Bless 3 and his mace's Permanent Bless 1,
    Castings), so each such casting is tried cast and not."""
    permanent = [c for c in casts if c.known.permanent]

    def groups(kind: CastingKind) -> list[str | None]:
        """The Schools (or Principles / Sects) a set may take: the Permanent
        castings' if any (none can be left out), else any, or none."""
        fixed = {c.known.group()[1] for c in permanent if c.known.group()[0] is kind}
        found = {c.known.group()[1] for c in casts if c.known.group()[0] is kind}
        return [*sorted(fixed)] if fixed else [None, *sorted(found)]

    sets: list[list[Cast]] = []
    for school in groups(CastingKind.SPELL):
        for principle in groups(CastingKind.MIRACLE):
            members = [c for c in casts if c.known.group()[1] in (school, principle)]
            for chosen in _displacements(members):
                if chosen not in sets:
                    sets.append(chosen)

    return sets


def _displacements(casts: list[Cast]) -> list[list[Cast]]:
    """The ways to cast a set's castings when some are of the same chain as an item's
    Permanent casting, which a cast one displaces: each such casting cast (the
    Permanent one off while it lasts) or not."""
    permanent = [c for c in casts if c.known.permanent]
    chains = {_chain(c) for c in permanent}
    displacing = [c for c in casts if not c.known.permanent and _chain(c) in chains]
    found: list[list[Cast]] = []
    for cast in product((False, True), repeat=len(displacing)):
        on = [c for c, chosen in zip(displacing, cast, strict=True) if chosen]
        gone = {_chain(c) for c in on}
        found.append(
            [
                c
                for c in casts
                if (c.known.permanent and _chain(c) not in gone)
                or (not c.known.permanent and (c in on or c not in displacing))
            ]
        )

    return found


def _chain(cast: Cast) -> tuple[str, str]:
    """A casting's list and chain (its line's first entry)."""
    return cast.known.casting_list.name, cast.known.line.entries[0].name


def options_of(known: Known) -> list[list[CastingEffect]]:
    """A casting's alternatives: its options' effects (or its one set of effects),
    and any a guild adds."""
    effects = known.effects
    own = [o.effects for o in effects.options] if effects.options else [effects.effects]
    return [list(o) for o in own] + [list(o.effects) for o in known.extra]


def effects_of(known: Known, kind: type | tuple[type, ...]) -> list[CastingEffect]:
    """A casting's effects of one type (or of any of several)."""
    return [e for option in options_of(known) for e in option if isinstance(e, kind)]


def cast_at(known: Known, dropped: int) -> Cast | None:
    """A known casting cast with `dropped` levels dropped (None: it can't be)."""
    cast = known.cast(dropped)
    if cast is None:
        return None

    entry, n = cast
    highest = known.line.entries[known.index].name
    label = entry if not dropped or known.permanent else f"{highest} as {entry}"
    if known.use is not None:
        label = f"{label} ({known.use}, {known.holder})"

    if known.bonus:
        label += f" (+{known.bonus})"

    return Cast(known, entry, n, label)


class WhatIfCase(FrozenModel):
    """A what-if row: castings on for one duration, maybe abilities in use."""

    duration: str | None
    """How long the castings last (None: no castings, abilities alone)."""
    best_for: BestFor = BestFor.BOTH
    castings: list[str]
    """The castings cast, as cast: "Blade Sharp 3", or down-cast "Blade Sharp 4 as
    Blade Sharp 3"; with a level bonus, "Claw Hand 6 (+1)"."""
    abilities: list[str] = Field(default_factory=list[str])
    """Abilities in use, with how long they last, e.g. "Berserk Rage (until no
    standing enemies are in sight)"."""


B = TypeVar("B")
"""What an ability adds (a weapon's `Boost` or the armour's `ArmourBoost`)."""


@dataclass(frozen=True)
class Variant(Generic[B]):
    """One way to use an ability: what it adds, and how it's shown ("" for none)."""

    boost: B
    label: str


C = TypeVar("C", bound=WhatIfCase)
"""A what-if row (weapon, armour or shield)."""


def casts_at(known: list[Known], dropped: int) -> list[Cast]:
    """The known castings that can be cast with `dropped` levels dropped, as cast."""
    return [cast for k in known if (cast := cast_at(k, dropped)) is not None]


def best_line(
    chosen: Iterable[tuple[Cast, Sequence[CastingEffect]]],
    kind: type,
    fits: Callable[[CastingEffect], bool] | None = None,
) -> ValueLine | None:
    """The cast giving the most of one kind of effect (that `fits`, if given) among
    castings with these effects (e.g. the options picked), as a line: its label and
    the amount (a skill step or Strength: its number); None if none gives any."""
    found = [
        ValueLine(
            source=cast.label,
            amount=effect.amount(cast.n) if isinstance(effect, Scaled) else cast.n,
        )
        for cast, effects in chosen
        for effect in effects
        if isinstance(effect, kind) and (fits is None or fits(effect))
    ]
    return max(found, key=lambda line: line.amount, default=None)


def best_cast(
    casts: list[Cast],
    kind: type,
    fits: Callable[[CastingEffect], bool] | None = None,
) -> ValueLine | None:
    """The cast giving the most of one kind of effect (any of its options'), as a
    line; None if none gives any."""
    return best_line(((c, effects_of(c.known, kind)) for c in casts), kind, fits)


def cast_step(
    casts: list[Cast],
    kind: type,
    fits: Callable[[CastingEffect], bool],
    own: MasteryStep | None,
) -> ValueLine:
    """The best cast skill step (e.g. a Spellsword's "1H Weapon Specialisation") by
    number, if it's higher than the character's own step; NO_LINE otherwise ("the
    higher of the cast and the character's own step counts")."""
    best = best_cast(casts, kind, fits) or NO_LINE
    return best if best.amount > step_number(own) else NO_LINE


def side_by_side(
    scored: list[tuple[tuple[int, ...], tuple[int, ...], C]],
) -> list[tuple[C, BestFor]]:
    """The best case for Normal and the best for Power (each by its own score), side
    by side when they differ (R174), else one case best for both."""
    normal = max(scored, key=lambda s: s[0])[2]
    power = max(scored, key=lambda s: s[1])[2]
    if normal == power:
        return [(normal, BestFor.BOTH)]

    return [(normal, BestFor.NORMAL), (power, BestFor.POWER)]


def ranked(
    scored: list[tuple[tuple[int, ...], tuple[int, ...], C]],
    permanent: set[str],
    dropped: int,
    plain: bool = False,
) -> list[C]:
    """The rows to show at one duration: the best for Normal and the best for Power
    (side by side when they differ), each only if it adds anything to the plain
    sheet, which has the Permanent castings (unless `plain`): other castings, or (at
    full strength) abilities. Casting nothing competes with every row, so a casting
    that's worse than none (e.g. one displacing a stronger Permanent casting) isn't
    shown."""
    if not scored:
        return []

    return [
        case.model_copy(update={"best_for": best_for})
        for case, best_for in side_by_side(scored)
        if plain or _adds(case, permanent, dropped)
    ]


def _adds(case: WhatIfCase, permanent: set[str], dropped: int) -> bool:
    """Whether a row adds anything to the plain sheet: castings beyond the Permanent
    ones, or (at full strength) abilities."""
    cast = [c for c in case.castings if c not in permanent]
    return bool(cast) or (bool(case.abilities) and not dropped)


def row_duration(
    castings: list[str], permanent: set[str], dropped: int, engine: CostEngine
) -> str | None:
    """A row's duration: its castings' (with `dropped` levels dropped), or None if
    it has none beyond the Permanent ones."""
    cast = [c for c in castings if c not in permanent]
    return duration_of(dropped, engine) if cast else None


def duration_of(dropped: int, engine: CostEngine) -> str:
    """How long a casting lasts with `dropped` levels dropped."""
    downcasting = engine.dataset.downcasting
    return downcasting.durations[dropped] if dropped else downcasting.from_duration


def known_castings(state: CharacterState, engine: CostEngine) -> list[Known]:
    """The character's castings with curated effects: the highest entry known in each
    chain (line), with the guild casting modifiers that cover it."""
    curated = {
        (list_name, e.casting): e
        for e in engine.curation.casting_effects
        for list_name in e.lists
        if (e.effects or e.options) and not e.created
    }
    created = {
        (list_name, chain_name(e.casting)): e
        for e in engine.curation.casting_effects
        for list_name in e.lists
        if e.created
    }
    context = state.context()
    modifiers = [
        b
        for b in bonuses_in_force(state, engine)
        if isinstance(b.active.effect, CastingModifier)
        and (
            b.active.effect.level_bonus is not None
            or b.active.effect.option
            or b.active.effect.penalty_at_most_dexterity
            or b.active.effect.trade
        )
    ]
    highest: dict[tuple[str, str], Known] = {}
    for owned in state.held():
        purchase = owned.purchase
        if not isinstance(purchase, CastingPurchase):
            continue

        casting_list = engine.casting_list(purchase.casting_list, context)
        line = casting_list.line_of(purchase.entry)
        index = [e.name for e in line.entries].index(purchase.entry)
        title = line.entries[index].description
        if title is None:  # a created casting: an example of its chain, if any
            effects = created.get((casting_list.name, chain_name(purchase.entry)))
        else:
            effects = curated.get((casting_list.name, title))

        if effects is None:
            continue

        description = (
            engine.dataset.created_example(effects.casting)
            if effects.created
            else casting_list.description(effects.casting)
        )
        key = (casting_list.name, line.entries[0].name)
        if key not in highest or index > highest[key].index:
            extendable = (
                description.duration == engine.dataset.downcasting.from_duration
            )
            covering = [b for b in modifiers if _covers(b, purchase, engine, state)]
            highest[key] = Known(
                casting_list,
                line,
                index,
                effects,
                extendable,
                max((_level_bonus(b) for b in covering), default=0),
                tuple(o for b in covering if (o := _option(b)) is not None),
                any(_caps_penalty(b) for b in covering),
                tuple(description.types),
                next((t for b in covering if (t := _trade(b)) is not None), None),
            )

    return list(highest.values())


def item_castings(
    state: CharacterState, engine: CostEngine, uses: tuple[ItemUse, ...]
) -> list[Known]:
    """The castings the inventory's items hold, used these ways, with curated effects:
    each on the item holding it or on its user (`where_it_acts`); a Permanent one an
    item can't hold is left out. No guild casting modifier covers them (e.g. "The
    modification cannot be done on permanent items", Bladesingers), and only the lead
    embedder could down-cast one (R236)."""
    curated = {
        (list_name, e.casting): e
        for e in engine.curation.casting_effects
        for list_name in e.lists
        if (e.effects or e.options) and not e.created
    }
    found: list[Known] = []
    for item in state.inventory:
        for held in item.castings:
            if held.use not in uses:
                continue

            if held.use is ItemUse.CHARGED and not held.charges:
                continue  # no charges left to use

            try:
                casting_list = engine.dataset.casting_list(held.casting_list)
                line = casting_list.line_of(held.entry)
            except KeyError:
                continue  # a problem on the sheet (`equipment_rules`)

            index = [e.name for e in line.entries].index(held.entry)
            title = line.entries[index].description
            effects = curated.get((casting_list.name, title or ""))
            if effects is None:
                continue

            description = casting_list.description(effects.casting)
            acts = where_it_acts(item, description.target, held.use)
            if acts is Acts.NOWHERE:
                continue  # a problem on the sheet (`equipment_rules`)

            found.append(
                Known(
                    casting_list,
                    line,
                    index,
                    effects,
                    extendable=False,
                    bonus=0,
                    extra=(),
                    penalty_at_most_dexterity=False,
                    types=tuple(description.types),
                    use=held.use,
                    holder=item.label(),
                    item=item if acts is Acts.ITEM else None,
                )
            )

    return found


def permanent_castings(state: CharacterState, engine: CostEngine) -> list[Known]:
    """The inventory's Permanent castings: "always active"."""
    return item_castings(state, engine, (ItemUse.PERMANENT,))


def what_if_castings(state: CharacterState, engine: CostEngine) -> list[Known]:
    """Every casting the what-if may use: the character's own, the inventory's
    Permanent ones (always on), and those its items can activate (Daily, Charged with
    a charge left, Single Use: at full strength only, R236)."""
    return [
        *known_castings(state, engine),
        *item_castings(state, engine, tuple(ItemUse)),
    ]


def _covers(
    bonus: BonusInForce,
    purchase: CastingPurchase,
    engine: CostEngine,
    state: CharacterState,
) -> bool:
    """Whether a guild casting modifier covers a casting: by its selector, or by the
    chain its choice named (the Towers' specialised chain)."""
    context = state.context()
    target = engine.target(purchase, context)
    effect = bonus.active.effect
    if getattr(effect, "castings", None) is not None:
        return engine.covers(effect, target, engine.race(context), context)

    return any(value_covers(v, target) for v in bonus.active.chosen)


def _level_bonus(bonus: BonusInForce) -> int:
    """A casting modifier's level bonus at the character's Guild Rank and Rank."""
    effect = bonus.active.effect
    if not isinstance(effect, CastingModifier) or effect.level_bonus is None:
        return 0

    return amount_value(effect.level_bonus, bonus.guild_rank, bonus.rank)


def _trade(bonus: BonusInForce) -> ArmourTrade | None:
    """How a guild casting modifier lets protection be given as the other kind."""
    effect = bonus.active.effect
    assert isinstance(effect, CastingModifier)
    return effect.trade


def _caps_penalty(bonus: BonusInForce) -> bool:
    """Whether a casting modifier caps the casting's Dexterity Penalty at the
    character's Dexterity."""
    effect = bonus.active.effect
    return isinstance(effect, CastingModifier) and effect.penalty_at_most_dexterity


def _option(bonus: BonusInForce) -> CastingOption | None:
    """Another way a casting modifier lets a casting work on a weapon."""
    effect = bonus.active.effect
    return effect.option if isinstance(effect, CastingModifier) else None
