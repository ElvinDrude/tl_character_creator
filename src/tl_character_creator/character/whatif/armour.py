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
  of each, whatever the groups ("they do stack with the character's skill").
- Damage reduction: the best of each type, adding where a casting says it stacks
  (Light Form with Displacement; Earth Form with Metal Immunity).
- Protection only against some attacks (Bless on a person, Elemental Protection, Life
  Shield) is listed as notes, not in the totals (R193); an Armouring one still gives
  its Dexterity Penalty (Elemental Protection as Normal armour: R213).

For each Strengthen way (or none), each duration: the best castings for Normal
protection (summed over the locations) and for Power protection, side by side when they
differ (as weapons: R174); damage reduction breaks ties.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product

from pydantic import BaseModel, ConfigDict

from ...engine import CostEngine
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
from ..armour import ArmourBoost, ArmourSheet, DamageReduction, armour_sheet
from ..state import CharacterState
from .castings import (
    WHAT_IF_DROPS,
    BestFor,
    Cast,
    Known,
    cast_at,
    duration_of,
    effects_of,
    known_castings,
    options_of,
    stackable,
)

_PROTECTION = (NormalArmour, PowerArmour, CastDamageReduction)
"""Effects that protect the person."""

_DEFENSIVE_TYPES = {CastingType.DEFENSIVE, CastingType.DR}
"""Types that put a casting in the one-School / one-Principle groups (R196)."""


class ArmourCase(BaseModel):
    """The armour with castings on for one duration."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    duration: str
    best_for: BestFor
    castings: list[str]
    """The castings cast, as cast ("Iron Skin 4", "Strengthen 4 on the suit")."""
    armour: ArmourSheet
    notes: list[str]
    """Protection only against some attacks: "Bless 3: 6 Normal armour against Undead
    attacks"."""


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

    normal: tuple[int, str] = (0, "")
    """The best Normal armour, and its casting."""
    armouring: tuple[int, bool] = (0, False)
    """The worst Dexterity Penalty of the Armouring castings (their Normal armour),
    and whether it's at most the character's Dexterity."""
    power: tuple[int, str] = (0, "")
    reductions: list[tuple[CastDamageReduction, Cast]] = field(
        default_factory=list[tuple[CastDamageReduction, Cast]]
    )
    notes: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    """(note, casting)."""


def armour_what_if(state: CharacterState, engine: CostEngine) -> list[ArmourCase]:
    """The armour with the character's castings at full strength and down-cast: for
    each way of casting Strengthen on it (if known), the best for Normal and for
    Power protection."""
    known = known_castings(state, engine)
    strengthen = any(effects_of(k, PieceProtection) for k in known)
    ways = [_Piece(on_suit=False), _Piece(on_suit=True)] if strengthen else [None]
    return [
        case
        for way in ways
        for dropped in WHAT_IF_DROPS
        for case in _cases(dropped, known, way, state, engine)
    ]


def _cases(
    dropped: int,
    known: list[Known],
    way: _Piece | None,
    state: CharacterState,
    engine: CostEngine,
) -> list[ArmourCase]:
    """The best castings at one duration, for Normal and for Power protection (none
    if no casting applies)."""
    casts = [c for k in known if (c := cast_at(k, dropped)) is not None]
    person = _person(casts, way)
    person_labels = [label for label in person[1] if label]
    protecting = [c for c in casts if effects_of(c.known, _PROTECTION)]
    defensive = [c for c in protecting if _DEFENSIVE_TYPES & set(c.known.types)]
    others = [c for c in protecting if c not in defensive]
    scored: list[tuple[int, int, int, ArmourCase]] = []
    for grouped in stackable(defensive):
        chosen = [*grouped, *others]
        options = [options_of(c.known) for c in chosen]
        for picks in product(*options):
            group = _group(chosen, picks)
            boost, used = _boost(person[0], group)
            castings = list(dict.fromkeys([*used, *person_labels]))
            if not castings:
                continue

            sheet = armour_sheet(state, engine, boost)
            case = ArmourCase(
                duration=duration_of(dropped, engine),
                best_for=BestFor.BOTH,
                castings=castings,
                armour=sheet,
                notes=[note for note, _ in group.notes],
            )
            normal = sum(location.normal for location in sheet.locations)
            power = sum(location.power for location in sheet.locations)
            reduction = sum(dr.amount for dr in sheet.damage_reduction)
            scored.append((normal, power, reduction, case))

    if not scored:
        return []

    normal = max(scored, key=lambda s: (s[0], s[1], s[2]))[3]
    power = max(scored, key=lambda s: (s[1], s[0], s[2]))[3]
    if normal == power:
        return [normal]

    return [
        normal.model_copy(update={"best_for": BestFor.NORMAL}),
        power.model_copy(update={"best_for": BestFor.POWER}),
    ]


def _person(casts: list[Cast], way: _Piece | None) -> tuple[ArmourBoost, list[str]]:
    """What's cast on the person and the armour, whatever the groups: the best
    Toughness, Dexterity and Transcend Armour castings, and the best casting on the
    armour (Strengthen or Reinforce, not both: R207), this way."""
    best: dict[type, tuple[int, str]] = {}
    for kind in (ToughnessLevels, DexterityLevels, TranscendLevels, PieceProtection):
        for cast in casts:
            for effect in effects_of(cast.known, kind):
                assert isinstance(effect, kind)
                amount = effect.amount(cast.n)
                label = cast.label
                if isinstance(effect, PieceProtection):
                    if way is None:
                        continue

                    if way.on_suit:
                        amount //= effect.suit_divisor

                    label = f"{cast.label} {way.label()}"

                if amount > best.get(kind, (0, ""))[0]:
                    best[kind] = (amount, label)

    toughness = best.get(ToughnessLevels, (0, ""))
    dexterity = best.get(DexterityLevels, (0, ""))
    transcend = best.get(TranscendLevels, (0, ""))
    piece = best.get(PieceProtection, (0, ""))
    boost = ArmourBoost(
        piece=piece[0],
        piece_source=piece[1],
        toughness=toughness[0],
        toughness_source=toughness[1],
        dexterity=dexterity[0],
        dexterity_source=dexterity[1],
        transcend=transcend[0],
        transcend_source=transcend[1],
    )
    labels = [found[1] for found in (piece, toughness, dexterity, transcend)]
    return boost, labels


def _group(chosen: list[Cast], picks: tuple[list[CastingEffect], ...]) -> _Group:
    """What a set of castings (with these options) gives: the best unconditional
    Normal and Power armour (R194), the Armouring castings' worst Dexterity Penalty,
    damage reduction, and notes for protection only against some attacks (R193)."""
    group = _Group()
    for cast, effects in zip(chosen, picks, strict=True):
        for effect in effects:
            if not isinstance(effect, _PROTECTION):
                continue

            amount = effect.amount(cast.n)
            if amount <= 0:
                continue

            armouring = CastingType.ARMOURING in cast.known.types
            if isinstance(effect, NormalArmour) and armouring:  # even if a note (R213)
                if amount > group.armouring[0]:
                    capped = cast.known.penalty_at_most_dexterity
                    group.armouring = (amount, capped)

            if effect.against is not None:
                group.notes.append((_note(effect, amount, cast), cast.label))
            elif isinstance(effect, NormalArmour):
                if amount > group.normal[0]:
                    group.normal = (amount, cast.label)
            elif isinstance(effect, PowerArmour) and amount > group.power[0]:
                group.power = (amount, cast.label)
            elif isinstance(effect, CastDamageReduction):
                group.reductions.append((effect, cast))

    return group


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
    used = [label for label in (group.normal[1], group.power[1]) if label]
    used += [r.source for r in reductions]
    used += [casting for _, casting in group.notes]
    boost = ArmourBoost(
        piece=person.piece,
        piece_source=person.piece_source,
        normal=group.normal[0],
        normal_source=group.normal[1],
        power=group.power[0],
        power_source=group.power[1],
        armouring=group.armouring[0],
        armouring_at_most_dexterity=group.armouring[1],
        toughness=person.toughness,
        toughness_source=person.toughness_source,
        dexterity=person.dexterity,
        dexterity_source=person.dexterity_source,
        transcend=person.transcend,
        transcend_source=person.transcend_source,
        damage_reduction=tuple(reductions),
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
