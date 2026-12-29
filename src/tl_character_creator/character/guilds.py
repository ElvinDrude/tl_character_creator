"""Guild membership events: joining (at creation or later), leaving, and the
choices made in a guild (or an OutKingdom class section, or the guild's group).
A membership the cost engine refuses isn't joined (R223); Guild Rank = Rank -
the Rank at joining (minimum 1)."""

from __future__ import annotations

from ..engine import (
    ChoiceValue,
    CostEngine,
)
from ..rules.effects import (
    Choice,
    ChoiceTiming,
    DailyPowerArmour,
)
from .checks import (
    first_joining_choices,
    joining_findings,
    leaving_findings,
    membership_findings,
)
from .choices import pick_findings
from .events import (
    GuildJoining,
    JoinGuild,
    LeaveGuild,
    MakeChoice,
)
from .gladiator_points import daily_power_armour
from .ranks import change_style
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    Membership,
    block,
    warning,
)


def join_guild(
    event: JoinGuild, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Join a guild."""
    findings: list[EventFinding] = []
    if state.guild is not None:
        findings.append(
            block(
                CharacterCheck.GUILD,
                f"still a member of {state.guild.guild}: leave it first",
            )
        )
        findings += leaving_findings(state, engine)
        state.leave_guild()

    if engine.class_section(state.context()) is not None:
        findings.append(
            block(CharacterCheck.GUILD, f"{state.race} characters can't join guilds")
        )
        return findings

    choices, kept = first_joining_choices(event.guild, event.choices, state, engine)
    findings += kept
    if event.guild in {g.name for g in engine.dataset.guilds}:
        findings += joining_findings(event.guild, state, engine)

    state.guild = Membership.joining(event, state.rank, choices)
    findings += settle_membership(state, engine)
    return findings


def leave_guild(
    event: LeaveGuild, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Leave the guild (a block if not in one)."""
    findings: list[EventFinding] = []
    if state.guild is None:
        findings.append(block(CharacterCheck.GUILD, "not in a guild"))

    findings += leaving_findings(state, engine)
    state.leave_guild()
    return findings


def make_choice(
    event: MakeChoice, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Record a guild choice (an OutKingdom class section counts as the guild), or
    a choice the guild's group declares (a Defender officer's style), with the
    value it names. A pick the cost engine refuses isn't kept (no price could be
    worked out with it); the curated constraints are checked (`choices`)."""
    findings: list[EventFinding] = []
    group_choice = _group_choice(event.choice, state, engine)
    if group_choice is not None:
        labels = [o.label for o in group_choice.options]
        if event.option is None or event.option not in labels:
            findings.append(
                block(
                    CharacterCheck.GUILD,
                    f"choice {event.choice!r} has no option {event.option!r} "
                    f"(options: {labels})",
                )
            )
            return findings

        change_style(event.choice, event.option, state, engine)
        return findings

    if state.guild is None:
        section = engine.section(state.context())
        if section is None:
            findings.append(block(CharacterCheck.GUILD, "not in a guild"))
            return findings

        state.guild = Membership.joining(GuildJoining(guild=section.curation.guild), 0)

    guild = state.guild
    declared = engine.declared_choice(guild.guild, event.choice)
    if (
        declared is not None
        and declared.subtypes
        and guild.subtype not in declared.subtypes
    ):
        findings.append(
            block(
                CharacterCheck.GUILD,
                f"choice {event.choice!r} is for {' / '.join(declared.subtypes)} "
                f"{guild.guild} only",
            )
        )
        return findings

    earlier = (guild.choices.get(event.choice), guild.values.get(event.choice))
    if declared is not None and declared.made is ChoiceTiming.ANY_TIME:
        guild.choices.pop(event.choice, None)  # the latest pick replaces the earlier
        guild.values.pop(event.choice, None)

    if event.option is not None:
        guild.choices.setdefault(event.choice, []).append(event.option)

    if event.value is not None:
        guild.values.setdefault(event.choice, []).append(event.value)

    problem = guild_problem(state, engine)
    if problem is not None:  # the engine can't price with a refused pick
        findings.append(block(CharacterCheck.GUILD, problem))
        if event.option is not None:
            guild.choices[event.choice].pop()

        if event.value is not None:
            guild.values[event.choice].pop()

        _restore(guild, event.choice, earlier)
        return findings

    if declared is not None:
        findings += pick_findings(declared, event.value, state, engine)
        if any(isinstance(e, DailyPowerArmour) for e in declared.effects):
            findings += [  # set beyond the pool, with the stats as they are (R232)
                warning(CharacterCheck.GLADIATOR_POINTS, problem)
                for problem in daily_power_armour(state, engine).problems
            ]

    return findings


def _restore(
    guild: Membership,
    choice: str,
    earlier: tuple[list[str] | None, list[ChoiceValue] | None],
) -> None:
    """Put back the picks a refused any-time pick replaced (left as they are
    otherwise), and forget a choice left with no picks (e.g. one the guild doesn't
    have: the engine refuses any choice it doesn't know, picked or not)."""
    options, values = earlier
    if options and not guild.choices.get(choice):
        guild.choices[choice] = options

    if values and not guild.values.get(choice):
        guild.values[choice] = values

    if not guild.choices.get(choice):
        guild.choices.pop(choice, None)

    if not guild.values.get(choice):
        guild.values.pop(choice, None)


def _group_choice(
    choice: str, state: CharacterState, engine: CostEngine
) -> Choice | None:
    """A choice declared by the current guild's group, if it is one."""
    if state.guild is None:
        return None

    group = engine.dataset.guild(state.guild.guild).group
    curation = engine.curation.group(group)
    return (
        next((c for c in curation.choices if c.id == choice), None)
        if curation
        else None
    )


def guild_problem(state: CharacterState, engine: CostEngine) -> str | None:
    """Why the cost engine refuses the character's guild, subtype or choices, if
    it does."""
    try:
        engine.section(state.context())
    except (KeyError, ValueError) as error:
        return str(error.args[0])

    return None


def settle_membership(state: CharacterState, engine: CostEngine) -> list[EventFinding]:
    """Check a guild joined (at creation or later). Nothing can be priced with a
    membership the cost engine refuses (an unknown guild, subtype or choice), so
    it isn't joined: a block, until the event is fixed (R223)."""
    findings: list[EventFinding] = []
    problem = guild_problem(state, engine)
    if problem is None:
        findings += membership_findings(state, engine)
        return findings

    findings.append(block(CharacterCheck.GUILD, f"{problem}: not joined"))
    state.guild = None
    return findings
