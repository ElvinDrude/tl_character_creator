"""A character's statistics: what the character sheet shows.

- Life / Mana / Standing: the race's starting value (or a class section's, e.g. a
  Barbarian Berserker's Base Life 33) plus every point owned, plus guild bonuses.
- Death Threshold: the race's, plus guild bonuses.
- Willpower, Toughness, Dexterity, Manoeuvre in Armour: the highest level owned.
- Strength: the highest step owned (Strength 1 ... Quintuple Strength 5).
- Armour: Normal and Power armour from guild bonuses.

Guild bonuses come from the current guild (or an OutKingdom class section), and from
former guilds' bonuses tagged `[KEEP]`, `[KEEP GAINED]` or `[KEEP RESTRICTED]`, at
their value on leaving (user ruling); `[KEEP RESTRICTED]` ones only while the character
follows that guild's requirements. A bonus with a condition ("against Undead", "in
Furs") isn't added: it's listed in `conditional`.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from pydantic import Field

from ..engine import CostEngine, SkillPurchase
from ..engine.base import ActiveEffect
from ..engine.details import Detail
from ..rules.curation import GuildPart
from ..rules.effects import Armour, RaceStatChange, StatBonus, amount_value
from ..rules.frozen import FrozenModel
from ..rules.guilds import BonusTag
from ..rules.names import (
    MULTIPLIERS,
    chain_and_step,
    skill_base_name,
)
from ..rules.skill_names import (
    MasteryStep,
    SkillName,
)
from ..rules.stats import THRESHOLD_SKILLS, Stat
from .state import CharacterState

_LEVEL_STATS = {
    Stat.WILLPOWER: SkillName.WILLPOWER,
    Stat.TOUGHNESS: SkillName.TOUGHNESS,
    Stat.DEXTERITY: SkillName.DEXTERITY,
}
_STRENGTH_STEPS = (
    SkillName.STRENGTH,
    *(f"{word} {SkillName.STRENGTH}" for word in MULTIPLIERS[1:]),
)
"""Strength's levels: Strength, Double Strength ... Quintuple Strength."""
_KEPT_TAGS = {BonusTag.KEEP, BonusTag.KEEP_GAINED, BonusTag.KEEP_RESTRICTED}


class ConditionalBonus(FrozenModel):
    """A bonus that applies only in some circumstance (shown, not added)."""

    stat: str
    amount: int
    condition: str
    source: str


class CharacterStats(FrozenModel):
    """The numbers on the character sheet."""

    life: int
    mana: int
    standing: int
    death_threshold: int
    willpower: int
    toughness: int
    dexterity: int
    strength: int
    """Strength steps: 1 Strength, 2 Double Strength, ..."""
    manoeuvre: int
    """Manoeuvre in Armour level."""
    armour_normal: int
    armour_power: int
    conditional: list[ConditionalBonus] = Field(default_factory=list[ConditionalBonus])
    breakdown: dict[str, list[str]] = Field(default_factory=dict[str, list[str]])
    """Where each value comes from, for display."""


def character_stats(state: CharacterState, engine: CostEngine) -> CharacterStats:
    """The character's statistics now."""
    race = engine.dataset.race(state.race)
    bonuses = bonuses_in_force(state, engine)
    values: dict[str, int] = {}
    breakdown: dict[str, list[str]] = {}

    def add(stat: str, amount: int, why: str) -> None:
        """Add to a stat, noting why in its breakdown (if it changes anything)."""
        values[stat] = values.get(stat, 0) + amount
        if amount:
            breakdown.setdefault(stat, []).append(f"{why}: {amount:+d}")

    for stat in THRESHOLD_SKILLS:
        start = race.stat_block(stat).start
        for bonus in bonuses:
            effect = bonus.active.effect
            if isinstance(effect, RaceStatChange) and effect.stat is stat:
                start = effect.start if effect.start is not None else start

        add(stat, start, f"{race.name} start")
        add(stat, state.stat_points(stat, bought_only=False), "points owned")

    add(Stat.DEATH_THRESHOLD, race.death_threshold, f"{race.name}")
    for change in state.stat_changes:  # lasting changes (`changes`)
        add(change.stat, change.amount, change.reason.replace("_", " "))

    for stat, skill in _LEVEL_STATS.items():
        add(stat, highest_level(state, skill), skill)

    add(Stat.STRENGTH, _strength(state), "Strength skills")
    manoeuvre = highest_level(state, SkillName.MANOEUVRE_IN_ARMOUR)

    conditional: list[ConditionalBonus] = []
    armour = {"normal": 0, "power": 0}
    for bonus in bonuses:
        active, guild_rank, rank = bonus.active, bonus.guild_rank, bonus.rank
        effect = active.effect
        if isinstance(effect, StatBonus):
            amount = amount_value(effect.amount, guild_rank, rank)
            if effect.condition is None:
                add(effect.stat, amount, active.source)
            else:
                conditional.append(
                    ConditionalBonus(
                        stat=effect.stat.value,
                        amount=amount,
                        condition=effect.condition,
                        source=active.source,
                    )
                )
        elif isinstance(effect, Armour):
            for kind, value in (("normal", effect.normal), ("power", effect.power)):
                if value is None:
                    continue

                amount = amount_value(value, guild_rank, rank)
                if effect.condition is None:
                    armour[kind] += amount
                    breakdown.setdefault(f"armour_{kind}", []).append(
                        f"{active.source}: {amount:+d}"
                    )
                else:
                    conditional.append(
                        ConditionalBonus(
                            stat=f"{kind} armour",
                            amount=amount,
                            condition=effect.condition,
                            source=active.source,
                        )
                    )

    return CharacterStats(
        life=values.get(Stat.LIFE, 0),
        mana=values.get(Stat.MANA, 0),
        standing=values.get(Stat.STANDING, 0),
        death_threshold=values.get(Stat.DEATH_THRESHOLD, 0),
        willpower=values.get(Stat.WILLPOWER, 0),
        toughness=values.get(Stat.TOUGHNESS, 0),
        dexterity=values.get(Stat.DEXTERITY, 0),
        strength=values.get(Stat.STRENGTH, 0),
        manoeuvre=manoeuvre,
        armour_normal=armour["normal"],
        armour_power=armour["power"],
        conditional=conditional,
        breakdown=breakdown,
    )


@dataclass(frozen=True)
class BonusInForce:
    """A guild bonus effect in force, with what to scale it by and where it's from."""

    active: ActiveEffect
    guild_rank: int
    rank: int
    guild: str | None
    """The guild (or class section) it comes from."""
    kept: bool = False
    """Kept from a guild the character left."""


def bonuses_in_force(state: CharacterState, engine: CostEngine) -> list[BonusInForce]:
    """Bonus effects in force: the current guild's (or class section's) now, and former
    guilds' kept bonuses as on leaving."""
    context = state.context()
    section = engine.section(context)
    guild = section.curation.guild if section else None
    found = [
        BonusInForce(active, state.guild_rank or 1, state.rank, guild)
        for active in engine.effects(context)
    ]
    for former in state.former_guilds:
        tags = _bonus_tags(engine, former.guild)
        past = context.model_copy(update={"guild": None, "rank": former.rank})
        for active in engine.guild_effects(
            former.membership(), past, (GuildPart.BONUSES,)
        ):
            tag = tags.get(active.source)
            if tag not in _KEPT_TAGS:
                continue

            if tag is BonusTag.KEEP_RESTRICTED:
                active = _while_restricted(active, former.guild)

            found.append(
                BonusInForce(
                    active, former.guild_rank, former.rank, former.guild, kept=True
                )
            )

    return found


def _bonus_tags(engine: CostEngine, guild: str) -> dict[str, BonusTag]:
    """Bonus text -> tag, for a guild and its subtypes."""
    data = engine.dataset.guild(guild)
    bonuses = [*data.bonuses, *(b for s in data.subtypes for b in s.bonuses)]
    return {b.text: b.tag for b in bonuses}


def _while_restricted(active: ActiveEffect, guild: str) -> ActiveEffect:
    """A [KEEP RESTRICTED] bonus: conditional on following the guild's requirements."""
    condition = f"while following the {guild} requirements"
    if active.effect.condition:
        condition = f"{active.effect.condition}; {condition}"

    effect = active.effect.model_copy(update={"condition": condition})
    return ActiveEffect(effect, active.source, active.chosen)


def best_step(
    state: CharacterState,
    chain: str,
    fits: Callable[[Detail | None], bool] = lambda _: True,
) -> MasteryStep | None:
    """The best step owned of a chain ("Small Shield"), among the purchases whose
    detail `fits` (a weapon type, an armour layer); None if none."""
    steps = [
        where[1]
        for owned in state.held()
        if isinstance(owned.purchase, SkillPurchase)
        and (where := chain_and_step(owned.purchase.skill)) is not None
        and where[0] == chain
        and fits(owned.purchase.detail)
    ]
    return max(steps, key=lambda step: step.position, default=None)


def highest_level(state: CharacterState, skill: str) -> int:
    """The highest level owned of a per-level skill."""
    return max(
        (
            o.purchase.level
            for o in state.held()
            if isinstance(o.purchase, SkillPurchase)
            and skill_base_name(o.purchase.skill) == skill
        ),
        default=0,
    )


def _strength(state: CharacterState) -> int:
    """The highest Strength step owned."""
    owned = {
        skill_base_name(o.purchase.skill)
        for o in state.held()
        if isinstance(o.purchase, SkillPurchase)
    }
    return max(
        (n for n, step in enumerate(_STRENGTH_STEPS, start=1) if step in owned),
        default=0,
    )
