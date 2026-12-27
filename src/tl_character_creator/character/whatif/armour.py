"""What a character's armour gives with the character's own castings on (the armour
what-if; M5b slice 2b-ii), at full strength and down-cast (1 hour, 4 hours, 16 hours).

- The castings, down-casting, stacking groups and guild casting modifiers are
  `character.whatif.castings`'s. Castings whose Type is Defensive or DR (R196) stack
  only from one School and one Principle / Sect ("Stacking Defensive
  Spells/Miracles"); every pairing the character has is tried, with each casting's
  options (Harden: Normal and Power, or Power only). Other castings that give
  armour or damage reduction (the Forms, "Non-stackable") go with any (R197).
- In each group, the Normal and Power protective values are its best casting's
  (R194); at each location the best of physical armour, guild armour that doesn't
  stack and the castings counts, and guild armour that stacks adds to it (R208).
  Only castings whose Type is Armouring (Iron / Bark / Fur Skin, Harden,
  Elemental Protection; not Mystic Armour or Eye of the Storm) give a Dexterity
  Penalty, of their Normal armour: the worse of it and the worn armour's is taken (at
  most the character's Dexterity for the Animal Druid's Fur Skin).
- Strengthen on armour is shown both ways (R195): one casting on each piece (<n> each),
  and one on the whole suit (<n/2>); it's on the armour, so it doesn't need to share a
  Principle with the defensive miracles (R199). A created Reinforce (R204) works the
  same way, but only one of them counts, the better: "there can only be one source of
  improvement to normal armour at a time" (R207).
- Toughness, Dexterity and Transcend Armour castings add to the skills, the best cast
  of each, whatever the groups ("they do stack with the character's skill"); a
  casting with options on the person is tried each way (Seasonal Enhancement: Spring's
  Dexterity, Winter's Toughness).
- Abilities in use (`whatif.abilities`), each in rows of its own, with and without
  castings: Toughness and Dexterity on top of the skill and castings (e.g. Greater
  Berserk Rage; the highest Sacrifice held, R230; all of Self Preservation's, R229).
- Innate armour castings (a Tree Druid's innate Bark Skin: R234) add to a cast of
  their chain; a casting a guild modifier lets be given as Power (Bark Skin, 2:1) is
  also shown converted, as far as it goes, its Dexterity Penalty that of the Normal
  left; and the innate alone is shown as Power in a row of its own.
- Gladiator Points' boosts, each in rows of its own: every point left after Daily
  Power Armour (R232) on Temporary Power Armour, which adds to the daily, or every
  point on Toughness. A Gladiator's only Power armour is Gladiator Points': castings
  give them none (R233).
- Damage reduction: the best of each type, adding where a casting says it stacks
  (Light Form with Displacement; Earth Form with Metal Immunity).
- Protection only against some attacks (Bless on a person, Elemental Protection, Life
  Shield) is listed as notes, not in the totals (R193); an Armouring one still gives
  its Dexterity Penalty (Elemental Protection as Normal armour: R213).

For each ability or pool boost in use (or none), each Strengthen way (or none), each
duration: the best castings for Normal protection (summed over the locations) and for
Power protection, side by side when they differ (as weapons: R174); damage reduction
breaks ties. Rows with an ability and no castings are shown once, with no duration.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from itertools import product

from pydantic import Field

from ...engine import CostEngine
from ...engine.base import casting_matches
from ...rules.casting_effects import (
    CastDamageReduction,
    CastingEffect,
    DexterityLevels,
    NormalArmour,
    PieceProtection,
    PowerArmour,
    ToughnessLevels,
    TranscendLevels,
)
from ...rules.castings import CastingType
from ...rules.effects import (
    PointBoostKind,
    Protection,
)
from ...rules.frozen import FrozenModel
from ...rules.stats import Stat
from ..armour import (
    ArmourBoost,
    ArmourSheet,
    DamageReduction,
    InnateUse,
    armour_sheet,
    innate_armour,
)
from ..gladiator_points import (
    gladiator_boosts,
    gladiator_points_left,
    only_gladiator_power_armour,
)
from ..inventory import ArmourItem
from ..lines import NO_LINE, ValueLine
from ..state import CharacterState
from .abilities import ARMOUR_STATS, abilities_in_use
from .castings import (
    WHAT_IF_DROPS,
    BestFor,
    Cast,
    Known,
    casts_at,
    duration_of,
    effects_of,
    options_of,
    permanent_castings,
    side_by_side,
    stackable,
    what_if_castings,
)

_PROTECTION = (NormalArmour, PowerArmour, CastDamageReduction)
"""Effects that protect the person."""

_PERSONAL = (ToughnessLevels, DexterityLevels, TranscendLevels)
"""Effects on the person's skills, whatever the groups."""

_DEFENSIVE_TYPES = {CastingType.DEFENSIVE, CastingType.DR}
"""Types that put a casting in the one-School / one-Principle groups (R196)."""


class ArmourCase(FrozenModel):
    """The armour with castings on for one duration, and maybe an ability in use."""

    duration: str | None
    """How long the castings last (None: no castings, an ability alone)."""
    best_for: BestFor
    castings: list[str]
    """The castings cast, as cast ("Iron Skin 4", "Strengthen 4 on the suit")."""
    abilities: list[str] = Field(default_factory=list[str])
    """The ability in use, e.g. "Greater Berserk Rage (until no standing enemies are
    in sight): +2 Toughness"."""
    armour: ArmourSheet
    notes: list[str]
    """Protection only against some attacks: "Bless 3: 6 Normal armour against Undead
    attacks"."""


@dataclass(frozen=True)
class _Variant:
    """One way to use an ability: what it adds to the armour, and how it's shown."""

    boost: ArmourBoost
    """Only the ability fields (`toughness_bonus`, `dexterity_bonus`, `power_bonus`)
    are set."""
    label: str


@dataclass(frozen=True)
class _Piece:
    """A way to cast Strengthen on the armour: on each piece, or on the suit."""

    on_suit: bool

    def label(self) -> str:
        """How it's shown after the casting: "on each piece", "on the suit"."""
        return "on the suit" if self.on_suit else "on each piece"


@dataclass
class _Group:
    """What one School's or Principle's castings give: the best Normal and Power
    armour, damage reduction, and notes."""

    normal: ValueLine = NO_LINE
    """The best Normal armour, from its casting."""
    armouring: tuple[int, bool] = (0, False)
    """The worst Dexterity Penalty of the Armouring castings (their Normal armour),
    and whether it's at most the character's Dexterity."""
    power: ValueLine = NO_LINE
    reductions: list[tuple[CastDamageReduction, Cast]] = field(
        default_factory=list[tuple[CastDamageReduction, Cast]]
    )
    notes: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    """(note, casting)."""
    absorbed: bool = False
    """Whether a casting carries innate armour of its chain (R234)."""


def armour_what_if(state: CharacterState, engine: CostEngine) -> list[ArmourCase]:
    """The armour with the character's castings at full strength and down-cast: for
    each way of casting Strengthen on it (if known), the best for Normal and for
    Power protection; then with each ability in use, with and without castings.
    Items' Permanent castings are in every row; a row they alone make is the plain
    sheet's. Items' castings to activate are offered at full strength only (R236)."""
    known = what_if_castings(state, engine)
    strengthen = any(effects_of(k, PieceProtection) for k in known if _cast_on_all(k))
    ways = [_Piece(on_suit=False), _Piece(on_suit=True)] if strengthen else [None]
    variants = [
        _NO_ABILITY,
        *_abilities(state, engine),
        *_gladiator_points(state, engine),
        *_innate_as_power(state, engine),
    ]
    return [
        case
        for variant in variants
        for way in ways
        for dropped in WHAT_IF_DROPS
        for case in _cases(dropped, known, way, variant, state, engine)
    ]


_NO_ABILITY = _Variant(ArmourBoost(), "")
"""Rows with castings alone."""


def plain_armour(state: CharacterState, engine: CostEngine) -> ArmourSheet:
    """The armour with the inventory's Permanent castings, which are "always active":
    the best of them as the what-if combines castings (R237)."""
    known = permanent_castings(state, engine)
    cases = _cases(0, known, None, _NO_ABILITY, state, engine, plain=True)
    return cases[0].armour if cases else armour_sheet(state, engine)


def _abilities(state: CharacterState, engine: CostEngine) -> list[_Variant]:
    """Each ability in use that changes Toughness or Dexterity (e.g. Greater Berserk
    Rage, Noble Sacrifice, Self Preservation)."""
    found: list[_Variant] = []
    for ability in abilities_in_use(state, engine):
        if not any(ability.level(stat) for stat in ARMOUR_STATS):
            continue

        toughness = ability.level(Stat.TOUGHNESS)
        dexterity = ability.level(Stat.DEXTERITY)
        boost = ArmourBoost(
            toughness_bonus=ValueLine(source=ability.ability, amount=toughness),
            dexterity_bonus=ValueLine(source=ability.ability, amount=dexterity),
        )
        found.append(_Variant(boost, ability.label(ARMOUR_STATS)))

    return found


def _gladiator_points(state: CharacterState, engine: CostEngine) -> list[_Variant]:
    """Gladiator Points' armour boosts, every point left after Daily Power Armour
    (R232) on one of them: Temporary Power Armour, or Toughness."""
    left = gladiator_points_left(state, engine)
    found: list[_Variant] = []
    for effect in gladiator_boosts(state, engine):
        units = effect.most_units(left)
        line = ValueLine(source=effect.ability, amount=units)
        if not units:
            continue

        if effect.boost is PointBoostKind.POWER_ARMOUR:
            boost, what = ArmourBoost(power_bonus=line), "Power armour"
        elif effect.boost is PointBoostKind.TOUGHNESS:
            boost, what = ArmourBoost(toughness_bonus=line), "Toughness"
        else:
            continue

        label = f"{effect.ability} ({effect.duration}): +{units} {what}"
        found.append(_Variant(boost, label))

    return found


def _innate_as_power(state: CharacterState, engine: CostEngine) -> list[_Variant]:
    """Innate armour given as Power at its ratio, with no casting (e.g. a Tree Druid's
    innate Bark Skin 2 as Power 1: "if you Concentrate ... for 30 seconds": R234)."""
    return [
        _Variant(
            ArmourBoost(innate=InnateUse.POWER),
            f"{innate.label()} as Power (Concentrate for 30 seconds)",
        )
        for innate in innate_armour(state, engine)
        if innate.trade is not None
        and innate.trade.gives is Protection.NORMAL
        and innate.trade.apply(innate.amount, 0)[1]
    ]


def _cases(
    dropped: int,
    known: list[Known],
    way: _Piece | None,
    variant: _Variant,
    state: CharacterState,
    engine: CostEngine,
    plain: bool = False,
) -> list[ArmourCase]:
    """The best castings at one duration, with the ability in use if any, for Normal
    and for Power protection (none if no casting of the character's own or ability
    applies, unless `plain`; an ability's row without castings only once, with no
    duration). An item's casting on itself counts only on an armour piece, and only
    for that piece."""
    every = casts_at(known, dropped)
    casts = [c for c in every if c.known.item is None]
    on_pieces = [c for c in every if isinstance(c.known.item, ArmourItem)]
    permanent = {c.label for c in every if c.known.permanent}
    protecting = [c for c in casts if effects_of(c.known, _PROTECTION)]
    defensive = [c for c in protecting if _DEFENSIVE_TYPES & set(c.known.types)]
    others = [c for c in protecting if c not in defensive]
    using = [variant.label] if variant.label else []
    cast_power = not only_gladiator_power_armour(state, engine)  # R233
    carried = (
        {}
        if variant.boost.innate is InnateUse.POWER
        else _carried(casts, state, engine)
    )
    scored: list[tuple[tuple[int, ...], tuple[int, ...], ArmourCase]] = []
    for person, person_used in _people(casts, on_pieces, way, variant):
        for grouped in stackable(defensive):
            chosen = [*grouped, *others]
            options = [options_of(c.known) for c in chosen]
            trades = (False, True) if any(c.known.trade for c in chosen) else (False,)
            for picks, trade in product(product(*options), trades):
                group = _group(chosen, picks, cast_power, carried, trade)
                boost, used = _boost(person, group)
                castings = list(dict.fromkeys([*used, *person_used]))
                cast = [c for c in castings if c not in permanent]
                sheet = armour_sheet(state, engine, boost)
                case = ArmourCase(
                    duration=duration_of(dropped, engine) if cast else None,
                    best_for=BestFor.BOTH,
                    castings=castings,
                    abilities=using,
                    armour=sheet,
                    notes=[note for note, _ in group.notes],
                )
                scored.append((*_scores(case), case))

    if not scored:
        return []

    return [
        case.model_copy(update={"best_for": best_for})
        for case, best_for in side_by_side(scored)
        if plain or _shown(case, permanent, dropped)
    ]


def _shown(case: ArmourCase, permanent: set[str], dropped: int) -> bool:
    """Whether a row adds anything to the sheet's plain armour (which has the
    Permanent castings): other castings, or (at full strength) an ability. Casting
    nothing competes with every row, so a casting that's worse than none (one
    bouncing or displacing a Permanent casting) isn't shown."""
    cast = [c for c in case.castings if c not in permanent]
    return bool(cast) or (bool(case.abilities) and not dropped)


def _people(
    casts: list[Cast], on_pieces: list[Cast], way: _Piece | None, variant: _Variant
) -> list[tuple[ArmourBoost, list[str]]]:
    """What's on the person and the armour, whatever the groups, once for each way of
    casting the castings on the person that have options (e.g. Seasonal Enhancement:
    Spring's Dexterity or Winter's Toughness): the best Toughness, Dexterity and
    Transcend Armour castings, the best casting on the armour (Strengthen or Reinforce,
    not both: R207) this way, and on single pieces (an item's casting on itself), and
    the ability in use (`variant`); and the castings that count."""
    personal = [c for c in casts if effects_of(c.known, _PERSONAL)]
    piece = _piece([c for c in casts if _cast_on_all(c.known)], way)
    single = _single_pieces(on_pieces)
    found: list[tuple[ArmourBoost, list[str]]] = []
    for picks in product(*(options_of(c.known) for c in personal)):
        chosen = list(zip(personal, picks, strict=True))
        toughness = _best(chosen, ToughnessLevels)
        dexterity = _best(chosen, DexterityLevels)
        transcend = _best(chosen, TranscendLevels)
        boost = replace(
            variant.boost,
            piece=piece,
            on_pieces=single,
            toughness=toughness,
            dexterity=dexterity,
            transcend=transcend,
        )
        lines = (piece, *(line for _, line in single), toughness, dexterity, transcend)
        found.append((boost, [line.source for line in lines if line.source]))

    return found


def _best(
    chosen: list[tuple[Cast, list[CastingEffect]]],
    kind: type[ToughnessLevels | DexterityLevels | TranscendLevels],
) -> ValueLine:
    """The best of one kind of effect among castings cast with these options."""
    return max(
        (
            ValueLine(source=cast.label, amount=effect.amount(cast.n))
            for cast, effects in chosen
            for effect in effects
            if isinstance(effect, kind)
        ),
        key=lambda line: line.amount,
        default=NO_LINE,
    )


def _piece(casts: list[Cast], way: _Piece | None) -> ValueLine:
    """The best casting on each piece of armour, or on the suit (none without a
    way)."""
    piece = NO_LINE
    for cast in casts:
        for effect in effects_of(cast.known, PieceProtection):
            assert isinstance(effect, PieceProtection)
            if way is None:
                continue

            amount = effect.amount(cast.n)
            if way.on_suit:
                amount //= effect.suit_divisor

            if amount > piece.amount:
                piece = ValueLine(source=f"{cast.label} {way.label()}", amount=amount)

    return piece


def _cast_on_all(known: Known) -> bool:
    """Whether a casting on armour can go on any piece or the suit: the character's
    own, or an item's to activate (not one fixed on an item, or a Permanent one on its
    user)."""
    return known.item is None and not known.permanent


def _single_pieces(on_pieces: list[Cast]) -> tuple[tuple[ArmourItem, ValueLine], ...]:
    """The best casting each armour piece holds on itself (e.g. a chain shirt's
    Permanent Strengthen 2)."""
    best: dict[int, tuple[ArmourItem, ValueLine]] = {}
    for cast in on_pieces:
        item = cast.known.item
        assert isinstance(item, ArmourItem)
        for effect in effects_of(cast.known, PieceProtection):
            assert isinstance(effect, PieceProtection)
            line = ValueLine(source=cast.label, amount=effect.amount(cast.n))
            if id(item) not in best or line.amount > best[id(item)][1].amount:
                best[id(item)] = (item, line)

    return tuple(best.values())


def _scores(case: ArmourCase) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """A row's scores for the most Normal and the most Power protection (summed over
    the locations), damage reduction and then notes (e.g. a Bless's protection
    against Undead) breaking ties."""
    sheet = case.armour
    normal = sum(location.normal for location in sheet.locations)
    power = sum(location.power for location in sheet.locations)
    reduction = sum(dr.amount for dr in sheet.damage_reduction)
    notes = len(case.notes)
    return (normal, power, reduction, notes), (power, normal, reduction, notes)


def _carried(
    casts: list[Cast], state: CharacterState, engine: CostEngine
) -> dict[str, int]:
    """The innate armour each cast carries, by its label: the innate armour castings
    whose selector covers it (e.g. a Tree Druid's innate Bark Skin 2 on a cast Bark
    Skin 4: R234)."""
    innate = innate_armour(state, engine)
    primary = engine.primary_school(state.context())
    carried: dict[str, int] = {}
    for cast in casts:
        added = sum(
            i.amount
            for i in innate
            if casting_matches(
                i.castings, cast.known.casting_list, cast.entry, primary_school=primary
            )
        )
        if added:
            carried[cast.label] = added

    return carried


def _group(
    chosen: list[Cast],
    picks: tuple[list[CastingEffect], ...],
    cast_power: bool,
    carried: dict[str, int],
    trade: bool,
) -> _Group:
    """What a set of castings (with these options) gives: the best unconditional
    Normal and Power armour (R194; no Power armour unless `cast_power`: a Gladiator's
    only Power armour is Gladiator Points', R233), the Armouring castings' worst
    Dexterity Penalty, damage reduction, and notes for protection only against some
    attacks (R193). A casting adds the innate armour it `carried` (e.g. a Tree
    Druid's Bark Skin: R234); if `trade`, a casting that may be given as the other
    kind of protection is, as far as it goes, its Dexterity Penalty that of the Normal
    left."""
    group = _Group()
    for cast, effects in zip(chosen, picks, strict=True):
        armouring = CastingType.ARMOURING in cast.known.types
        normal = power = 0
        for effect in effects:
            if not isinstance(effect, _PROTECTION):
                continue

            amount = effect.amount(cast.n)
            if amount <= 0 or (isinstance(effect, PowerArmour) and not cast_power):
                continue

            if effect.against is not None:
                if isinstance(effect, NormalArmour) and armouring:  # still (R213)
                    _armouring(group, amount, cast)

                group.notes.append((_note(effect, amount, cast), cast.label))
            elif isinstance(effect, NormalArmour):
                normal = max(normal, amount)
            elif isinstance(effect, PowerArmour):
                power = max(power, amount)
            else:
                group.reductions.append((effect, cast))

        label = cast.label
        added = carried.get(cast.label, 0) if normal else 0
        if added:
            normal += added
            label = f"{cast.label} (+{added} innate)"
            group.absorbed = True

        exchange = cast.known.trade
        if trade and exchange is not None and cast_power:
            normal, power = exchange.apply(normal, power)
            label = f"{label} as {exchange.gives.other().title()}"

        if armouring:
            _armouring(group, normal, cast)

        if normal > group.normal.amount:
            group.normal = ValueLine(source=label, amount=normal)

        if power > group.power.amount:
            group.power = ValueLine(source=label, amount=power)

    return group


def _armouring(group: _Group, amount: int, cast: Cast) -> None:
    """Take an Armouring casting's Dexterity Penalty (its Normal armour) if it's the
    worst so far."""
    if amount > group.armouring[0]:
        group.armouring = (amount, cast.known.penalty_at_most_dexterity)


def _note(effect: CastingEffect, amount: int, cast: Cast) -> str:
    """A note for protection only against some attacks: "Bless 3: 6 Normal armour
    against Undead attacks"."""
    if isinstance(effect, NormalArmour):
        what = f"{amount} Normal armour"
    elif isinstance(effect, PowerArmour):
        what = f"{amount} Power armour"
    else:
        assert isinstance(effect, CastDamageReduction)
        what = f"DR {amount}"

    against = getattr(effect, "against", None)
    return f"{cast.label}: {what} against {against}"


def _boost(person: ArmourBoost, group: _Group) -> tuple[ArmourBoost, list[str]]:
    """The castings' boost to the armour: the person's, with the group's best Normal
    and Power armour (Normal armour is armouring) and damage reduction; and the
    castings that count."""
    reductions = _reductions(group.reductions)
    used = [line.source for line in (group.normal, group.power) if line.source]
    used += [r.source for r in reductions]
    used += [casting for _, casting in group.notes]
    boost = replace(
        person,
        normal=group.normal,
        power=group.power,
        armouring=group.armouring[0],
        armouring_at_most_dexterity=group.armouring[1],
        damage_reduction=tuple(reductions),
        innate=InnateUse.CAST if group.absorbed else person.innate,
    )
    return boost, used


def _reductions(
    found: list[tuple[CastDamageReduction, Cast]],
) -> list[DamageReduction]:
    """Cast damage reduction: the best of each type, or two that say they stack
    added together (Light Form: "This stacks with DR from Displacement")."""
    best: dict[str, DamageReduction] = {}
    for effect, cast in found:
        for kind in effect.types:
            amount, source = effect.amount(cast.n), cast.label
            for other, other_cast in found:
                if other_cast.known.effects.casting in effect.stacks_with and (
                    kind in other.types
                ):
                    amount += other.amount(other_cast.n)
                    source = f"{cast.label} and {other_cast.label}"

            if kind not in best or amount > best[kind].amount:
                best[kind] = DamageReduction(amount=amount, against=kind, source=source)

    return list(best.values())
