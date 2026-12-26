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
stats' conditional bonuses, not here.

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

from dataclasses import dataclass
from itertools import permutations
from math import ceil
from typing import NamedTuple

from pydantic import BaseModel, ConfigDict

from ..engine import CostEngine, SkillPurchase
from ..engine.details import ArmourDetail, ArmourPairDetail, chain_and_step
from ..rules.effects import Armour, amount_value
from ..rules.equipment import BodyLocation
from ..rules.skill_names import MasteryStep, SkillName
from .combat import DamageLine
from .inventory import ArmourItem
from .state import CharacterState
from .stats import bonuses_in_force, character_stats, highest_level


class ArmourLayer(BaseModel):
    """One piece of armour's protection at a location, with how it's made up."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    item: str
    """The piece's label."""
    layer: int
    """The armour skill's layer (copy) it uses."""
    step: MasteryStep | None
    """The armour skill step for that layer (None: no skill, so it's halved)."""
    protection: int
    lines: list[DamageLine]
    dexterity_points: int
    """Armour points for the Dexterity Penalty."""
    casting_points: int
    """Armour points for the Casting Penalty (0 for armour that isn't metal)."""


class LocationArmour(BaseModel):
    """The Normal and Power protection at one body location."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    location: BodyLocation
    layers: list[ArmourLayer]
    normal: int
    lines: list[DamageLine]
    """How the Normal protection is made up beyond the layers: Combination, guild
    armour, Toughness."""
    power: int


class Penalty(BaseModel):
    """The Dexterity or Casting Penalty: the armour points over all six locations,
    their average rounded up, and what a skill takes off."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    armour_points: int
    from_armour: int
    """The average of the armour points over the locations, rounded up (or an
    armouring guild bonus's, if worse)."""
    offset: int
    """Taken off by Manoeuvre in Armour / Transcend Armour."""
    penalty: int


class DamageReduction(BaseModel):
    """Damage reduction against a type of damage ("DR 1 [Power]"), and its source."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    amount: int
    against: str
    source: str


class ArmourSheet(BaseModel):
    """The protection at every body location, the penalties armour gives, damage
    reduction, and any problems with the armour."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    locations: list[LocationArmour]
    dexterity_penalty: Penalty
    dexterity: int
    """Dexterity after the Dexterity Penalty (never below 0)."""
    casting_penalty: Penalty
    damage_reduction: list[DamageReduction]
    problems: list[str]
    """E.g. a piece's quality split spending more than its quality gives."""


@dataclass(frozen=True)
class ArmourBoost:
    """What castings add to the armour (the what-if, `character.whatif.armour`)."""

    piece: int = 0
    """A casting's Normal protection on each piece (Strengthen or Reinforce: only one
    counts, R207), at most the piece's base (R191)."""
    piece_source: str = ""
    normal: int = 0
    """The best cast Normal armour on the person."""
    normal_source: str = ""
    power: int = 0
    """The best cast Power armour on the person."""
    power_source: str = ""
    armouring: int = 0
    """The Dexterity Penalty of the cast armouring (its value)."""
    armouring_at_most_dexterity: bool = False
    """The armouring's penalty is at most the character's Dexterity (the Animal
    Druid's Fur Skin)."""
    toughness: int = 0
    toughness_source: str = ""
    dexterity: int = 0
    dexterity_source: str = ""
    transcend: int = 0
    transcend_source: str = ""
    damage_reduction: tuple[DamageReduction, ...] = ()


def armour_sheet(
    state: CharacterState, engine: CostEngine, boost: ArmourBoost | None = None
) -> ArmourSheet:
    """The protection at each body location from the armour worn, guild armour and
    Toughness, with castings' boost if any."""
    boost = boost or ArmourBoost()
    worn = [item for item in state.inventory if isinstance(item, ArmourItem)]
    problems = [p for item in worn for p in _split_problems(item, engine)]
    guild = _guild_armour(state, engine)
    stats = character_stats(state, engine)
    power = guild.stacking_power + max(guild.alone_power, boost.power)  # R208
    locations: list[LocationArmour] = []
    for location in BodyLocation:
        pieces = [item for item in worn if location in item.locations]
        layers = _layers(pieces, state, engine, boost)
        lines: list[DamageLine] = []
        combination = _combination(layers, pieces, state, engine)
        if combination is not None:
            lines.append(combination)

        physical = sum(layer.protection for layer in layers) + sum(
            line.amount for line in lines
        )
        normal, instead = physical, ""
        if guild.alone > normal:  # the higher (R189)
            normal, instead = guild.alone, "guild armour"

        if boost.normal > normal:  # the best protective value (R194)
            normal, instead = boost.normal, boost.normal_source

        if instead:
            lines.append(
                DamageLine(
                    source=f"{instead} (instead of the worn armour)",
                    amount=normal - physical,
                )
            )

        if guild.stacking:  # added to the best of the rest (R208)
            lines.append(DamageLine(source="guild armour", amount=guild.stacking))
            normal += guild.stacking

        for source, amount in (
            (SkillName.TOUGHNESS, stats.toughness),
            (boost.toughness_source, boost.toughness),
        ):
            if amount:
                lines.append(DamageLine(source=source, amount=amount))
                normal += amount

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
    dexterity = stats.dexterity + boost.dexterity
    cast_armouring = boost.armouring
    if boost.armouring_at_most_dexterity:
        cast_armouring = min(cast_armouring, dexterity)

    dexterity_penalty = _penalty(
        sum(layer.dexterity_points for loc in locations for layer in loc.layers),
        stats.manoeuvre * rules.manoeuvre_per_level,
        max(guild.armouring, cast_armouring),  # the worse
    )
    transcend = highest_level(state, SkillName.TRANSCEND_ARMOUR) + boost.transcend
    casting_penalty = _penalty(
        sum(layer.casting_points for loc in locations for layer in loc.layers),
        transcend * rules.transcend_per_level,
        0,
    )
    reductions = [*_damage_reduction(worn, engine), *boost.damage_reduction]
    best: dict[str, DamageReduction] = {}
    for reduction in reductions:  # the best of each type
        current = best.get(reduction.against)
        if current is None or reduction.amount > current.amount:
            best[reduction.against] = reduction

    return ArmourSheet(
        locations=locations,
        dexterity_penalty=dexterity_penalty,
        dexterity=max(dexterity - dexterity_penalty.penalty, 0),
        casting_penalty=casting_penalty,
        damage_reduction=list(best.values()),
        problems=problems,
    )


def _penalty(points: int, offset: int, armouring: int) -> Penalty:
    """A penalty from armour points: their average over the locations rounded up (or
    an armouring bonus's value, if worse), less a skill's offset."""
    from_armour = max(ceil(points / len(BodyLocation)), armouring)
    return Penalty(
        armour_points=points,
        from_armour=from_armour,
        offset=offset,
        penalty=max(from_armour - offset, 0),
    )


def _damage_reduction(
    worn: list[ArmourItem], engine: CostEngine
) -> list[DamageReduction]:
    """Damage reduction from materials covering enough locations: the best of each
    type (it "does not stack with other sources of damage reduction of the same
    type")."""
    best: dict[str, DamageReduction] = {}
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

        reduction = DamageReduction(
            amount=dr.amount, against=dr.against, source=material
        )
        if dr.against not in best or dr.amount > best[dr.against].amount:
            best[dr.against] = reduction

    return list(best.values())


def _split_problems(item: ArmourItem, engine: CostEngine) -> list[str]:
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
    lines = [DamageLine(source=f"{kind.name} base", amount=kind.normal)]
    bonus = engine.dataset.quality.armour[item.quality]
    quality = max(bonus - item.lower_dexterity_penalty - item.lower_casting_penalty, 0)
    if quality:
        lines.append(DamageLine(source=f"{item.quality} quality", amount=quality))

    base = kind.normal + quality
    dexterity_points = max(base - item.lower_dexterity_penalty, 0)
    casting_points = max(base - item.lower_casting_penalty, 0) if kind.metal else 0
    step = _armour_step(kind.skill, layer, state)
    added = 0
    if step is not None:
        wanted = rules.step_protection[step]
        added = min(wanted, base * rules.cap_multiple - base)
        if added:
            limited = f" (limited to double the base, {base})" if added < wanted else ""
            lines.append(
                DamageLine(source=f"{kind.skill} {step}{limited}", amount=added)
            )

    piece = min(boost.piece, base)  # at most the base, apart from the skill (R191)
    if piece:
        limited = f" (limited to the base, {base})" if piece < boost.piece else ""
        lines.append(DamageLine(source=f"{boost.piece_source}{limited}", amount=piece))

    protection = base + added + piece
    if step is None:
        halved = protection // 2
        lines.append(DamageLine(source="no skill: halved", amount=halved - protection))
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


def _armour_step(chain: str, layer: int, state: CharacterState) -> MasteryStep | None:
    """The best step owned of an armour skill's layer (None: no skill)."""
    steps = list(MasteryStep)
    best: MasteryStep | None = None
    for owned in state.held():
        purchase = owned.purchase
        if not isinstance(purchase, SkillPurchase):
            continue

        where = chain_and_step(purchase.skill)
        detail = purchase.detail
        if (
            where is not None
            and where[0] == chain
            and isinstance(detail, ArmourDetail)
            and detail.layer == layer
        ):
            step = MasteryStep(where[1])
            if best is None or steps.index(step) > steps.index(best):
                best = step

    return best


def _combination(
    layers: list[ArmourLayer],
    pieces: list[ArmourItem],
    state: CharacterState,
    engine: CostEngine,
) -> DamageLine | None:
    """Combination's bonus for two layers whose skills are both at least Expertise,
    or Enhanced Combination's if both are at least Mastery and it's learnt for the
    pair (R120); None if neither applies."""
    if len(layers) < 2:
        return None

    rules = engine.dataset.armour_skills
    steps = list(MasteryStep)
    reached = [steps.index(layer.step) if layer.step else -1 for layer in layers]
    pair = sorted(engine.dataset.armour(p.armour).skill for p in pieces)
    owned = _combination_skills(state)
    enhanced = min(reached) >= steps.index(rules.enhanced_combination_step)
    if enhanced and pair in owned[SkillName.ENHANCED_COMBINATION]:
        return DamageLine(
            source=SkillName.ENHANCED_COMBINATION, amount=rules.enhanced_combination
        )

    combination = min(reached) >= steps.index(rules.combination_step)
    if combination and owned[SkillName.COMBINATION]:
        return DamageLine(source=SkillName.COMBINATION, amount=rules.combination)

    return None


def _combination_skills(state: CharacterState) -> dict[str, list[list[str]]]:
    """Combination (owned: a list with one empty pair) and the armour pairs
    Enhanced Combination is learnt for, each sorted."""
    found: dict[str, list[list[str]]] = {
        SkillName.COMBINATION: [],
        SkillName.ENHANCED_COMBINATION: [],
    }
    for owned in state.held():
        purchase = owned.purchase
        if not isinstance(purchase, SkillPurchase):
            continue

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
    armouring: int
    """The Dexterity Penalty of armouring guild armour: its value ("the Dexterity
    Penalty is the same as the protective value")."""


def _guild_armour(state: CharacterState, engine: CostEngine) -> _GuildArmour:
    """The guild armour in force, Normal and Power, by whether it stacks (R189,
    R208)."""
    stacking = alone = stacking_power = alone_power = armouring = 0
    for bonus in bonuses_in_force(state, engine):
        effect = bonus.active.effect
        if not isinstance(effect, Armour) or effect.condition is not None:
            continue

        if effect.normal is not None:
            normal = amount_value(effect.normal, bonus.guild_rank, bonus.rank)
            if effect.stacks_with_castings:
                stacking += normal
            else:
                alone = max(alone, normal)

            if effect.dexterity_penalty:
                armouring = max(armouring, normal)

        if effect.power is not None:
            power = amount_value(effect.power, bonus.guild_rank, bonus.rank)
            if effect.stacks_with_castings:
                stacking_power += power
            else:
                alone_power = max(alone_power, power)

    return _GuildArmour(stacking, alone, stacking_power, alone_power, armouring)
