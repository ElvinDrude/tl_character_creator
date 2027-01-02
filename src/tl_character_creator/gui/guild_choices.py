"""The choices a character's guild offers after joining (a Paladin's vows, a
Druid's animal at a Guild Rank, each Temple of Freedom half-cost skill): each with
the picks made in the current membership and whether it's on offer now. Basics
lists them under the guild (user, 2026-12-29). No Qt here.
"""

from __future__ import annotations

from pydantic import Field

from ..character import MakeChoice, Replay
from ..character.abilities import describe_value
from ..character.choices import level_cap
from ..character.gladiator_points import daily_power_armour, gladiator_points
from ..engine import CostEngine
from ..rules.effects import Choice, ChoiceTiming, DailyPowerArmour, ValueKind
from ..rules.frozen import FrozenModel

MOST_AMOUNT = 100
"""The largest number a guild choice sets (e.g. Daily Power Armour, a level)."""

REPEATED = (ChoiceTiming.EACH_TIME, ChoiceTiming.ANY_TIME)
"""Choices picked again and again (each time a bonus comes round, or whenever it
changes), rather than once."""

TIMINGS = {
    ChoiceTiming.ON_GAINING: "chosen when gained",
    ChoiceTiming.EACH_TIME: "chosen each time",
    ChoiceTiming.ANY_TIME: "changed at any time (the latest choice counts)",
    ChoiceTiming.AT_GUILD_RANK: "chosen at a Guild Rank",
}
"""When a choice is made, in words."""


class Pick(FrozenModel):
    """A pick made, and the event that made it."""

    text: str
    """The option and value chosen (e.g. "Bear", "Enhance Mana")."""
    index: int


class GuildChoice(FrozenModel):
    """A choice the guild offers after joining."""

    id: str
    label: str
    """Its name, from its id (e.g. "druid_animal": "Animal")."""
    timing: str
    """When it's made, in words."""
    offered: bool
    """Whether it's on offer now (from its Guild Rank or Rank, for the class)."""
    why_not: str | None = None
    """Why it isn't on offer yet (e.g. "from Guild Rank 10")."""
    options: list[str] = Field(default_factory=list[str])
    """Its options open to the character's classes (none: only a value)."""
    value: ValueKind | None = None
    """What each pick also names, if anything."""
    repeated: bool = False
    """Picked again and again, rather than once (then changed)."""
    picks: list[Pick] = Field(default_factory=list[Pick])
    amount: int | None = None
    """For a number set at any time, the latest replacing the rest (a Gladiator's
    Daily Power Armour): the number set now (0: none). Basics shows it as a number
    to set, not a list of picks (user, 2026-12-29). None for other choices."""
    amount_note: str | None = None
    """What the number costs (e.g. "costs 5 of 8 Gladiator Points")."""
    level: int | None = None
    """For a choice whose picks name a level as well as their value (an Amazon's
    Fabled ability): the most it can be now. None for other choices."""
    same_as: str | None = None
    """The choice whose pick this one must name (e.g. the Towers' mastered chain: the
    specialised one): only that value is offered."""


def choice_label(choice: str) -> str:
    """A choice's id as a label (e.g. "pathfinder_weapon_chain": "Weapon chain")."""
    words = choice.split("_")[1:] or choice.split("_")
    return " ".join(words).capitalize()


def guild_choices(replay: Replay, engine: CostEngine, joined: int) -> list[GuildChoice]:
    """The choices the current guild offers after joining (none outside a
    guild), only those for the member's subtype (a Tree Druid has no animal to
    choose), with the picks made since it was joined (at event `joined`). An
    OutKingdom character's class section stands in for a guild, with its choices
    made on joining too (e.g. an Amazon's Fabled Enemy): it has no guild card,
    and the replay takes them as picks like the rest."""
    state = replay.state
    section = engine.class_section(state.context())
    if section is not None:
        guild, subtype, guild_rank = section, None, state.guild_rank or state.rank
    elif state.guild is not None:
        guild, subtype = state.guild.guild, state.guild.subtype
        guild_rank = state.guild_rank or 1
    else:
        return []

    classes = set(state.classes)
    found: list[GuildChoice] = []
    for choice in engine.declared_choices(guild):
        if choice.made.joining and section is None:
            continue  # made on the guild card

        if choice.subtypes and subtype not in choice.subtypes:
            continue  # another part of the guild's (e.g. an Animal Druid's animal)

        why_not = _why_not(choice, guild_rank, state.rank, classes)
        picks = _picks(replay, choice.id, joined)
        amount, note = _amount(choice, replay, engine, picks)
        found.append(
            GuildChoice(
                id=choice.id,
                label=choice_label(choice.id),
                timing=TIMINGS.get(choice.made, choice.made.value),
                offered=why_not is None,
                why_not=why_not,
                options=[o.label for o in choice.options if o.open_to(state.classes)],
                value=choice.value,
                repeated=choice.made in REPEATED,
                picks=picks,
                amount=amount,
                amount_note=note,
                level=level_cap(choice, state),
                same_as=choice.same_as,
            )
        )

    return found


def _amount(
    choice: Choice, replay: Replay, engine: CostEngine, picks: list[Pick]
) -> tuple[int | None, str | None]:
    """For a number set at any time (a level value, no options, the latest
    counting), the number set now and what it costs; else (None, None)."""
    if not (
        choice.made is ChoiceTiming.ANY_TIME
        and choice.value is ValueKind.LEVEL
        and not choice.options
    ):
        return None, None

    events = [replay.results[p.index].event for p in picks]
    levels = [
        e.value.level
        for e in events
        if isinstance(e, MakeChoice) and e.value and e.value.level is not None
    ]
    amount = levels[-1] if levels else 0
    if not any(isinstance(e, DailyPowerArmour) for e in choice.effects):
        return amount, None

    state = replay.state
    cost = daily_power_armour(state, engine).cost
    pool = gladiator_points(state, engine)
    return amount, f"costs {cost} of {pool} Gladiator Points"


def _why_not(
    choice: Choice, guild_rank: int, rank: int, classes: set[str]
) -> str | None:
    """Why a choice isn't on offer to the character now, if it isn't."""
    if choice.classes and not set(choice.classes) & classes:
        return f"for {' / '.join(choice.classes)} only"

    if choice.from_guild_rank is not None and guild_rank < choice.from_guild_rank:
        return f"from Guild Rank {choice.from_guild_rank}"

    if choice.from_rank is not None and rank < choice.from_rank:
        return f"from Rank {choice.from_rank}"

    return None


def _picks(replay: Replay, choice: str, joined: int) -> list[Pick]:
    """The picks of a choice made since the guild was joined."""
    return [
        Pick(text=pick_text(result.event), index=result.index)
        for result in replay.results
        if result.index > joined
        and isinstance(result.event, MakeChoice)
        and result.event.choice == choice
    ]


def pick_text(event: MakeChoice) -> str:
    """A pick's option and value in words (e.g. "Bear", "Fire Dart (Fire)")."""
    parts = [event.option] if event.option else []
    if event.value is not None:
        parts.append(describe_value(event.value))

    return ": ".join(parts) or "(nothing chosen)"
