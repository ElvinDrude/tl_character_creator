"""Checks on a guild pick when it's made, beyond what the cost engine can check
without the character's purchases (`Choice` in `rules.effects`):

- a level within the choice's cap at the time ("The level of the ability is
  determined by the Rank at which the Amazon chooses the ability");
- a chain known up to a level (the Towers' specialisation: the chain itself, not its
  mass versions, R126), of the primary school, or the same as another choice's (the
  Towers' mastered chain is the specialised one);
- a count from levels bought (Artificers: one pick per 5 levels of Enchant Item and
  Consecrate Item, all lists together, as in the Ylevn example).
"""

from __future__ import annotations

from ..engine import CastingPurchase, ChoiceValue, CostEngine
from ..rules.effects import Choice, amount_value
from ..rules.names import chain_name
from .state import CharacterCheck, CharacterState, EventFinding, block


def level_cap(choice: Choice, state: CharacterState) -> int | None:
    """The most a pick's level can be now, for a choice whose picks name a level
    (e.g. an Amazon's Fabled ability: 2 per 20 Ranks); None for other choices."""
    if choice.level is None:
        return None

    return amount_value(choice.level, state.guild_rank or 1, state.rank)


def pick_findings(
    choice: Choice, value: ChoiceValue | None, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Blocks for a pick (already recorded on `state`) that breaks its choice's
    curated constraints."""
    findings: list[EventFinding] = []
    if state.guild is None:
        return findings

    if choice.count_from is not None:
        levels = len(state.skills(choice.count_from.skills))
        allowed = levels // choice.count_from.every
        made = len(state.guild.values.get(choice.id, [])) or len(
            state.guild.choices.get(choice.id, [])
        )
        if made > allowed:
            skills = " and ".join(choice.count_from.skills)
            findings.append(
                block(
                    CharacterCheck.GUILD,
                    f"{levels} levels of {skills} allow {allowed} pick(s), not {made}",
                )
            )

    if value is None:
        return findings

    cap = level_cap(choice, state)
    if cap is not None and value.level is not None:
        if value.level > cap:
            findings.append(
                block(CharacterCheck.GUILD, f"level {value.level} is above {cap} now")
            )

    if choice.chain_known_to is not None and value.casting_list and value.chain:
        missing = _unknown_entries(value, choice.chain_known_to, state, engine)
        if missing:
            findings.append(
                block(CharacterCheck.PREREQUISITE, f"needs {', '.join(missing)} first")
            )

    if choice.primary_school and value.casting_list is not None:
        primary = engine.primary_school(state.context())
        if value.casting_list != primary:
            findings.append(
                block(
                    CharacterCheck.GUILD,
                    f"{value.casting_list} isn't the primary school ({primary})",
                )
            )

    if choice.same_as is not None:
        earlier = state.guild.values.get(choice.same_as, [])
        if not any(_same_chain(value, other) for other in earlier):
            findings.append(
                block(CharacterCheck.GUILD, f"must be the {choice.same_as} pick")
            )

    return findings


def _unknown_entries(
    value: ChoiceValue, level: int, state: CharacterState, engine: CostEngine
) -> list[str]:
    """The chain's entries up to `level` the character doesn't know (the chain
    itself: its mass versions are other rows, R126)."""
    assert value.casting_list is not None and value.chain is not None
    casting_list = engine.dataset.casting_list(value.casting_list)
    wanted = chain_name(value.chain)
    return [
        entry.name
        for entry in casting_list.entries
        if chain_name(entry.name) == wanted
        and entry.level <= level
        and not state.owns(
            CastingPurchase(casting_list=value.casting_list, entry=entry.name)
        )
    ]


def _same_chain(value: ChoiceValue, other: ChoiceValue) -> bool:
    """Whether two values name the same chain of the same list."""
    return (
        value.casting_list == other.casting_list
        and value.chain is not None
        and other.chain is not None
        and chain_name(value.chain) == chain_name(other.chain)
    )
