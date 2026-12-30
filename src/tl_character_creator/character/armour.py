"""Armour on the sheet: the Normal protection at each body location (The System page,
"Armour"; Skills page, "Armour").

At each location, each piece of armour worn there (a layer; at most two) gives:

- its kind's **base** protection (Chain 4), plus the part of its **quality** bonus not
  spent lowering a penalty (Superior +1, Master +2, Legendary +4);
- with the **armour skill** for that layer (Proficiency at least), Specialisation +1
  ... Legendary Mastery +5, "the total protection provided from the armour and this
  skill cannot exceed double the base Normal protection" (quality counts in the base:
  "a set of superior Fur ... If she learnt Fur Expertise, it would provide her with 4");
- without one, half its protection, rounded down (that piece only: R188).

Two pieces of one armour skill (Chain on Chain, or Fur and Leather: R21) take its two
layers (R119), the better way round; pieces of different skills each take layer 1.
Two layers add up, plus Combination's 1 when both layers' skills are at least
Expertise, or Enhanced Combination's 2 when both are at least Mastery and it's learnt
for that pair (R120).

Then guild armour, Normal and Power alike (Power on every location): added to the
best of the worn armour and castings if it stacks ("Spells, Miracles or physical armour
which provide armour have their effects added to this value": R208), the higher of
them if it doesn't (a Paladin's: R189, R208); and Toughness ("1 point of Normal
protection which is added to the Normal protection they gain from any physical
armour"). Guild armour with a condition ("against Undead") is in the
stats' conditional bonuses, not here. A Gladiator's only Power armour is Gladiator
Points': Daily Power Armour, with the what-if's Temporary Power Armour, which stacks
with it (R232, R233).

The **Dexterity Penalty** is "the average of his Normal armour on all locations
rounded up": each layer's armour points are its base and quality's protection bonus,
less any quality spent lowering the penalty (no skills: "Buying Specialisation,
Expertise etc. does not increase the Dexterity Penalty"), doubled without skill ("the
armour points are doubled when determining the Dexterity Penalty and Casting Penalty"),
but none if it gives no protection. Manoeuvre in Armour takes 1 off per level, and the
penalty comes off Dexterity. Guild armour that imposes one counts as "armouring":
its protective value, the worse penalty taken. The **Casting Penalty** is the same over
metal armour (R187, R190), less 1 per level of Transcend Armour.

**Damage reduction** from a material (Troll Skin, Magnetic Beast Alloy) needs it on
enough locations ("If 4/6 of your body locations are covered by Troll Skin"); damage
reduction of one type doesn't stack, so the best counts.

Castings (the what-if, `character.whatif.armour`) come in as an `ArmourBoost`: a
Strengthen or Reinforce on the armour pieces (only one: R207; at most each piece's
base, apart from its skill's: R191; halved with the rest if the piece is unskilled; not
counted for the penalties),
the best cast Normal and Power armour (the best of physical armour, castings and guild
armour that doesn't stack counts, and guild armour that stacks adds to it: R194,
R208), its armouring Dexterity Penalty (the worse taken),
Toughness, Dexterity and Transcend Armour added to the skills, and cast damage
reduction (the best of each type, with the worn armour's).

The numbers come from the Skills page (`DataSet.armour_skills`) and The System page
(`DataSet.armours`, `DataSet.quality`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from itertools import permutations
from math import ceil
from typing import NamedTuple

from ..engine import CostEngine
from ..engine.details import (
    ArmourDetail,
    ArmourPairDetail,
)
from ..rules.effects import (
    Armour,
    ArmourTrade,
    CastingSelector,
    amount_value,
)
from ..rules.equipment import BodyLocation
from ..rules.frozen import FrozenModel
from ..rules.skill_names import (
    MasteryStep,
    SkillName,
    chain_step,
)
from .gladiator_points import daily_power_armour, only_gladiator_power_armour
from .inventory import ArmourItem
from .lines import NO_LINE, ValueLine, capped_line
from .state import CharacterState
from .stats import (
    best_step,
    bonuses_in_force,
    character_stats,
    highest_level,
)


class ArmourLayer(FrozenModel):
    """One piece of armour's protection at a location, with how it's made up."""

    item: str
    """The piece's label."""
    layer: int
    """The armour skill's layer (copy) it uses."""
    step: MasteryStep | None
    """The armour skill step for that layer (None: no skill, so it's halved)."""
    protection: int
    lines: list[ValueLine]
    dexterity_points: int
    """Armour points for the Dexterity Penalty."""
    casting_points: int
    """Armour points for the Casting Penalty (0 for armour that isn't metal)."""


class LocationArmour(FrozenModel):
    """The Normal and Power protection at one body location."""

    location: BodyLocation
    layers: list[ArmourLayer]
    normal: int
    lines: list[ValueLine]
    """How the Normal protection is made up beyond the layers: Combination, guild
    armour, Toughness."""
    power: int


class Penalty(FrozenModel):
    """The Dexterity or Casting Penalty: the armour points over all six locations,
    their average rounded up, and what a skill takes off."""

    armour_points: int
    from_armour: int
    """The average of the armour points over the locations, rounded up (or an
    armouring's, if worse)."""
    armouring: ValueLine = NO_LINE
    """The armouring that sets `from_armour`, if it's worse than the armour points
    (a guild's armour or a casting that counts as wearing armour, e.g. Iron Skin)."""
    offset: int
    """Taken off by Manoeuvre in Armour / Transcend Armour."""
    penalty: int


class DamageReduction(FrozenModel):
    """Damage reduction against a type of damage ("DR 1 [Power]"), and its source."""

    amount: int
    against: str
    source: str


class ArmourSheet(FrozenModel):
    """The protection at every body location, the penalties armour gives, damage
    reduction, and any problems with the armour."""

    locations: list[LocationArmour]
    dexterity_penalty: Penalty
    dexterity: int
    """Dexterity after the Dexterity Penalty (never below 0)."""
    dexterity_parts: list[ValueLine]
    """Dexterity before the penalty, as its parts: the character's, then any cast
    or ability's (e.g. a ring's Permanent Dexterity 2)."""
    casting_penalty: Penalty
    damage_reduction: list[DamageReduction]
    problems: list[str]
    """E.g. a piece's quality split spending more than its quality gives."""


class InnateUse(StrEnum):
    """How guild armour that's an innate casting (e.g. a Tree Druid's innate Bark
    Skin) is used (R234)."""

    WORN = "worn"
    """As guild armour, Normal (the plain sheet)."""
    CAST = "cast"
    """Added to its casting, cast: the casting's line carries it."""
    POWER = "power"
    """Given as Power at its ratio, alone."""


@dataclass(frozen=True)
class InnateArmour:
    """Guild armour that's an innate version of a casting: which castings, how much,
    and how it may be given as Power (None: it can't)."""

    castings: CastingSelector
    amount: int
    trade: ArmourTrade | None

    def label(self) -> str:
        """How it's shown: "Innate Bark Skin 2"."""
        return f"Innate {' / '.join(self.castings.chains)} {self.amount}"


@dataclass(frozen=True)
class ArmourBoost:
    """What castings and abilities in use add to the armour (the what-if,
    `character.whatif.armour`)."""

    piece: ValueLine = NO_LINE
    """A casting's Normal protection on each piece (Strengthen or Reinforce: only one
    counts, R207), at most the piece's base (R191)."""
    normal: ValueLine = NO_LINE
    """The best cast Normal armour on the person."""
    power: ValueLine = NO_LINE
    """The best cast Power armour on the person."""
    armouring: ValueLine = NO_LINE
    """The Dexterity Penalty of the cast armouring (its value), and its casting."""
    armouring_at_most_dexterity: bool = False
    """The armouring's penalty is at most the character's Dexterity (the Animal
    Druid's Fur Skin)."""
    toughness: ValueLine = NO_LINE
    dexterity: ValueLine = NO_LINE
    transcend: ValueLine = NO_LINE
    damage_reduction: tuple[DamageReduction, ...] = ()
    toughness_bonus: ValueLine = NO_LINE
    """Toughness levels from an ability in use (e.g. Greater Berserk Rage), on top of
    the skill and the castings."""
    dexterity_bonus: ValueLine = NO_LINE
    """Dexterity levels from an ability in use (e.g. Noble Sacrifice)."""
    power_bonus: ValueLine = NO_LINE
    """Gladiator Points' Temporary Power Armour, added to Daily Power Armour."""
    innate: InnateUse = InnateUse.WORN
    """How innate armour castings are used (R234)."""
    on_pieces: tuple[tuple[ArmourItem, ValueLine], ...] = ()
    """Castings on one piece each (e.g. a chain shirt's Permanent Strengthen): with
    `piece`, only the better counts on that piece (R207)."""

    def piece_line(self, item: ArmourItem) -> ValueLine:
        """The casting on this piece: the better of one on every piece and one on
        this piece alone (R207)."""
        own = [line for piece, line in self.on_pieces if piece is item]
        return max([self.piece, *own], key=lambda line: line.amount)


def armour_sheet(
    state: CharacterState, engine: CostEngine, boost: ArmourBoost | None = None
) -> ArmourSheet:
    """The protection at each body location from the armour worn, guild armour and
    Toughness, with castings' boost if any."""
    boost = boost or ArmourBoost()
    worn = [item for item in state.inventory if isinstance(item, ArmourItem)]
    problems = [p for item in worn for p in split_problems(item, engine)]
    daily = daily_power_armour(state, engine)
    problems += daily.problems
    guild = _guild_armour(state, engine, boost.innate)
    stats = character_stats(state, engine)
    if only_gladiator_power_armour(state, engine):  # R233
        power = daily.power.amount + boost.power_bonus.amount  # they stack (517)
    else:
        power = guild.stacking_power + max(guild.alone_power, boost.power.amount)

    locations: list[LocationArmour] = []
    for location in BodyLocation:
        pieces = [item for item in worn if location in item.locations]
        layers = _layers(pieces, state, engine, boost)
        lines: list[ValueLine] = []
        combination = _combination(layers, pieces, state, engine)
        if combination is not None:
            lines.append(combination)

        physical = sum(layer.protection for layer in layers) + sum(
            line.amount for line in lines
        )
        normal, instead = physical, ""
        if guild.alone > normal:  # the higher (R189)
            normal, instead = guild.alone, "guild armour"

        if boost.normal.amount > normal:  # the best protective value (R194)
            normal, instead = boost.normal.amount, boost.normal.source

        if instead:
            lines.append(
                ValueLine(
                    source=f"{instead} (instead of the worn armour)",
                    amount=normal - physical,
                )
            )

        if guild.stacking:  # added to the best of the rest (R208)
            lines.append(ValueLine(source="guild armour", amount=guild.stacking))
            normal += guild.stacking

        toughness = ValueLine(source=SkillName.TOUGHNESS, amount=stats.toughness)
        for line in (toughness, boost.toughness, boost.toughness_bonus):
            if line.amount:
                lines.append(line)
                normal += line.amount

        locations.append(
            LocationArmour(
                location=location,
                layers=layers,
                normal=normal,
                lines=lines,
                power=power,
            )
        )

    rules = engine.dataset.armour_skills
    dexterity_parts = [
        ValueLine(source="Dexterity", amount=stats.dexterity),
        *(line for line in (boost.dexterity, boost.dexterity_bonus) if line.amount),
    ]
    dexterity = sum(line.amount for line in dexterity_parts)
    cast_armouring = boost.armouring
    if boost.armouring_at_most_dexterity:
        cast_armouring = capped_line(cast_armouring, dexterity, "Dexterity")

    dexterity_penalty = _penalty(
        sum(layer.dexterity_points for loc in locations for layer in loc.layers),
        stats.manoeuvre * rules.manoeuvre_per_level,
        max(guild.armouring, cast_armouring, key=lambda line: line.amount),  # worse
    )
    transcend = highest_level(state, SkillName.TRANSCEND_ARMOUR)
    transcend += boost.transcend.amount
    casting_penalty = _penalty(
        sum(layer.casting_points for loc in locations for layer in loc.layers),
        transcend * rules.transcend_per_level,
        NO_LINE,
    )
    reductions = [*_damage_reduction(worn, engine), *boost.damage_reduction]
    return ArmourSheet(
        locations=locations,
        dexterity_penalty=dexterity_penalty,
        dexterity=max(dexterity - dexterity_penalty.penalty, 0),
        dexterity_parts=dexterity_parts,
        casting_penalty=casting_penalty,
        damage_reduction=best_of_each_type(reductions),
        problems=problems,
    )


def _penalty(points: int, offset: int, armouring: ValueLine) -> Penalty:
    """A penalty from armour points: their average over the locations rounded up (or
    an armouring's value, if worse), less a skill's offset."""
    average = ceil(points / len(BodyLocation))
    worse = armouring if armouring.amount > average else NO_LINE
    from_armour = max(average, armouring.amount)
    return Penalty(
        armour_points=points,
        from_armour=from_armour,
        armouring=worse,
        offset=offset,
        penalty=max(from_armour - offset, 0),
    )


def _damage_reduction(
    worn: list[ArmourItem], engine: CostEngine
) -> list[DamageReduction]:
    """Damage reduction from materials covering enough locations: the best of each
    type (it "does not stack with other sources of damage reduction of the same
    type")."""
    reductions: list[DamageReduction] = []
    materials = {
        dr.material: dr
        for item in worn
        if (dr := engine.dataset.armour(item.armour).coverage_dr) is not None
    }
    for material, dr in materials.items():
        covered = {
            location
            for item in worn
            if (found := engine.dataset.armour(item.armour).coverage_dr) is not None
            and found.material == material
            for location in item.locations
        }
        if len(covered) < dr.locations:
            continue

        reductions.append(
            DamageReduction(amount=dr.amount, against=dr.against, source=material)
        )

    return best_of_each_type(reductions)


def best_of_each_type(reductions: Sequence[DamageReduction]) -> list[DamageReduction]:
    """The best damage reduction of each type (it "does not stack with other
    sources of damage reduction of the same type"), the first of equals."""
    best: dict[str, DamageReduction] = {}
    for reduction in reductions:
        current = best.get(reduction.against)
        if current is None or reduction.amount > current.amount:
            best[reduction.against] = reduction

    return list(best.values())


def split_problems(item: ArmourItem, engine: CostEngine) -> list[str]:
    """A piece whose quality split spends more than its quality gives, or lowers the
    Casting Penalty of armour that isn't metal."""
    bonus = engine.dataset.quality.armour[item.quality]
    spent = item.lower_dexterity_penalty + item.lower_casting_penalty
    problems: list[str] = []
    if spent > bonus:
        problems.append(f"{item.label()}: spends {spent} of its quality's {bonus}")

    if item.lower_casting_penalty and not engine.dataset.armour(item.armour).metal:
        problems.append(f"{item.label()}: no Casting Penalty to lower (not metal)")

    return problems


def _layers(
    pieces: list[ArmourItem],
    state: CharacterState,
    engine: CostEngine,
    boost: ArmourBoost,
) -> list[ArmourLayer]:
    """The pieces at a location as layers: two of one armour skill take its layers 1
    and 2, the better way round; otherwise each takes layer 1."""
    skills = [engine.dataset.armour(p.armour).skill for p in pieces]
    if len(pieces) < 2 or skills[0] != skills[1]:
        return [_layer(p, 1, state, engine, boost) for p in pieces]

    ways = [
        [
            _layer(p, layer, state, engine, boost)
            for layer, p in enumerate(order, start=1)
        ]
        for order in permutations(pieces)
    ]
    return max(ways, key=lambda way: sum(layer.protection for layer in way))


def _layer(
    item: ArmourItem,
    layer: int,
    state: CharacterState,
    engine: CostEngine,
    boost: ArmourBoost,
) -> ArmourLayer:
    """A piece's protection using an armour skill layer: base and quality's
    protection, plus the skill step (at most double the base) and a Strengthen (at most
    the base: R191), or all halved without skill (R188)."""
    kind = engine.dataset.armour(item.armour)
    rules = engine.dataset.armour_skills
    lines = [ValueLine(source=f"{kind.name} base", amount=kind.normal)]
    bonus = engine.dataset.quality.armour[item.quality]
    quality = max(bonus - item.lower_dexterity_penalty - item.lower_casting_penalty, 0)
    if quality:
        lines.append(ValueLine(source=f"{item.quality} quality", amount=quality))

    base = kind.normal + quality
    dexterity_points = max(base - item.lower_dexterity_penalty, 0)
    casting_points = max(base - item.lower_casting_penalty, 0) if kind.metal else 0
    step = best_step(
        state,
        kind.skill,
        lambda d: isinstance(d, ArmourDetail) and d.layer == layer,
    )
    added = 0
    if step is not None:
        line = capped_line(
            ValueLine(
                source=chain_step(kind.skill, step), amount=rules.step_protection[step]
            ),
            base * rules.cap_multiple - base,
            limit="double the base",
        )
        if line.amount:
            lines.append(line)

        added = line.amount

    # at most the base, apart from the skill (R191)
    line = capped_line(boost.piece_line(item), base)
    if line.amount:
        lines.append(line)

    piece = line.amount

    protection = base + added + piece
    if step is None:
        halved = protection // 2
        lines.append(ValueLine(source="no skill: halved", amount=halved - protection))
        protection = halved

    if step is None:  # doubled; none if it gives no protection
        double = 2 if protection else 0
        dexterity_points, casting_points = (
            dexterity_points * double,
            casting_points * double,
        )

    return ArmourLayer(
        item=item.label(),
        layer=layer,
        step=step,
        protection=protection,
        lines=lines,
        dexterity_points=dexterity_points,
        casting_points=casting_points,
    )


def _combination(
    layers: list[ArmourLayer],
    pieces: list[ArmourItem],
    state: CharacterState,
    engine: CostEngine,
) -> ValueLine | None:
    """Combination's bonus for two layers whose skills are both at least Expertise,
    or Enhanced Combination's if both are at least Mastery and it's learnt for the
    pair (R120); None if neither applies."""
    if len(layers) < 2:
        return None

    rules = engine.dataset.armour_skills
    reached = [layer.step.position if layer.step else -1 for layer in layers]
    pair = sorted(engine.dataset.armour(p.armour).skill for p in pieces)
    owned = _combination_skills(state)
    enhanced = min(reached) >= rules.enhanced_combination_step.position
    if enhanced and pair in owned[SkillName.ENHANCED_COMBINATION]:
        return ValueLine(
            source=SkillName.ENHANCED_COMBINATION, amount=rules.enhanced_combination
        )

    combination = min(reached) >= rules.combination_step.position
    if combination and owned[SkillName.COMBINATION]:
        return ValueLine(source=SkillName.COMBINATION, amount=rules.combination)

    return None


def _combination_skills(state: CharacterState) -> dict[str, list[list[str]]]:
    """Combination (owned: a list with one empty pair) and the armour pairs
    Enhanced Combination is learnt for, each sorted."""
    found: dict[str, list[list[str]]] = {
        SkillName.COMBINATION: [],
        SkillName.ENHANCED_COMBINATION: [],
    }
    for purchase in state.skills():
        if purchase.skill == SkillName.COMBINATION:
            found[SkillName.COMBINATION].append([])
        elif purchase.skill == SkillName.ENHANCED_COMBINATION and isinstance(
            purchase.detail, ArmourPairDetail
        ):
            found[SkillName.ENHANCED_COMBINATION].append(
                sorted(purchase.detail.armours)
            )

    return found


class _GuildArmour(NamedTuple):
    """The guild armour in force (unconditional only)."""

    stacking: int
    """Normal armour that worn armour and castings add to."""
    alone: int
    """Normal armour that doesn't stack: the higher of it and the rest counts."""
    stacking_power: int
    alone_power: int
    armouring: ValueLine
    """The Dexterity Penalty of armouring guild armour: its value ("the Dexterity
    Penalty is the same as the protective value"), and where it's from."""


def _guild_armour(
    state: CharacterState, engine: CostEngine, innate: InnateUse = InnateUse.WORN
) -> _GuildArmour:
    """The guild armour in force, Normal and Power, by whether it stacks (R189,
    R208); innate armour castings used this way (R234)."""
    stacking = alone = stacking_power = alone_power = 0
    armouring = NO_LINE
    for bonus in bonuses_in_force(state, engine):
        effect = bonus.active.effect
        if not isinstance(effect, Armour) or effect.condition is not None:
            continue

        if effect.castings is not None and innate is InnateUse.CAST:
            continue  # the casting's line carries it

        if effect.normal is not None:
            normal = amount_value(effect.normal, bonus.guild_rank, bonus.rank)
            if effect.castings is not None and innate is InnateUse.POWER:
                if effect.trade is not None:
                    normal, power = effect.trade.apply(normal, 0)
                    alone_power = max(alone_power, power)

            if effect.stacks_with_castings:
                stacking += normal
            else:
                alone = max(alone, normal)

            if effect.dexterity_penalty and normal > armouring.amount:
                armouring = ValueLine(source=bonus.active.source, amount=normal)

        if effect.power is not None:
            power = amount_value(effect.power, bonus.guild_rank, bonus.rank)
            if effect.stacks_with_castings:
                stacking_power += power
            else:
                alone_power = max(alone_power, power)

    return _GuildArmour(stacking, alone, stacking_power, alone_power, armouring)


def innate_armour(state: CharacterState, engine: CostEngine) -> list[InnateArmour]:
    """Guild armour that's an innate version of a casting (e.g. a Tree Druid's innate
    Bark Skin), with its amount now."""
    return [
        InnateArmour(
            castings=effect.castings,
            amount=amount_value(effect.normal, bonus.guild_rank, bonus.rank),
            trade=effect.trade,
        )
        for bonus in bonuses_in_force(state, engine)
        if isinstance(effect := bonus.active.effect, Armour)
        and effect.castings is not None
        and effect.normal is not None
        and effect.condition is None
    ]
