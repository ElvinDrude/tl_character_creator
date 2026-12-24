"""What the character sheet lists besides numbers: titles, abilities, innate castings,
immunities, resistances and other bonuses, with their numbers worked out.

They come from the current guild (or an OutKingdom class section), from bonuses kept
from former guilds (at their value on leaving), and from guild group ranks: on each
track (NCO / officer) only the highest rank held counts, since each rank's abilities
replace the previous rank's (user ruling); a `[LOSE]` rank bonus needs membership of a
guild in that group.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from ..engine import CostEngine
from ..rules.effects import (
    Ability,
    Amount,
    CastingModifier,
    Effect,
    Equipment,
    Immunity,
    InnateCasting,
    Narrative,
    Resistance,
    Title,
    TreatedAsHaving,
    amount_value,
)
from ..rules.guilds import BonusTag, GuildRank
from .state import CharacterState
from .stats import bonuses_in_force

_LISTED = (
    Ability,
    InnateCasting,
    Immunity,
    Resistance,
    CastingModifier,
    TreatedAsHaving,
    Equipment,
    Narrative,
)
"""Effect types the sheet lists (stats are in `stats`, costs and access elsewhere)."""


class SheetEntry(BaseModel):
    """One line of the character sheet's abilities."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: str
    """The effect type ("ability", "innate_casting", "immunity", ...)."""
    name: str
    text: str | None = None
    level: int | None = None
    uses_per_day: int | None = None
    pool: int | None = None
    condition: str | None = None
    source: str
    """The site text it comes from."""
    origin: str
    """The guild, rank or former guild it comes from."""


class CharacterSheet(BaseModel):
    """The character's title and listed abilities."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    title: str | None
    entries: list[SheetEntry]


def character_sheet(state: CharacterState, engine: CostEngine) -> CharacterSheet:
    """The character's title and abilities now."""
    entries: list[SheetEntry] = []
    title: str | None = None
    for bonus in bonuses_in_force(state, engine):
        effect = bonus.active.effect
        where = f"kept from {bonus.guild}" if bonus.kept else bonus.guild or ""
        if isinstance(effect, Title) and not bonus.kept:
            title = _title(effect, bonus.guild_rank, state, engine) or title
        elif isinstance(effect, _LISTED):
            entries.append(
                _entry(effect, bonus.active.source, where, bonus.guild_rank, bonus.rank)
            )
    for rank_title, items in _rank_items(state, engine):
        for item_text, effect in items:
            if isinstance(effect, _LISTED):
                entries.append(
                    _entry(
                        effect,
                        item_text,
                        rank_title,
                        state.guild_rank or 1,
                        state.rank,
                    )
                )
    return CharacterSheet(title=title, entries=entries)


def _title(
    effect: Title, guild_rank: int, state: CharacterState, engine: CostEngine
) -> str | None:
    """The title a Title effect gives now."""
    if effect.from_group_ranks:
        highest = _highest_titles(state, engine)
        if not highest or state.guild is None:
            return None
        branch = state.guild.guild.removesuffix("s")
        return f"{branch} {highest[-1].title}"
    steps = [t for t in effect.titles if t.from_guild_rank <= guild_rank]
    return steps[-1].title if steps else None


def _highest_titles(state: CharacterState, engine: CostEngine) -> list[GuildRank]:
    """The highest rank held on each track of the guild's group, lowest track first."""
    if state.guild is None:
        return []
    group_name = engine.dataset.guild(state.guild.guild).group
    if group_name is None:
        return []
    ranks = engine.dataset.guild_group(group_name).ranks
    highest: dict[str | None, GuildRank] = {}
    for rank in ranks:  # in the group's order, lowest first
        if rank.title in state.titles:
            highest[rank.track] = rank
    return sorted(highest.values(), key=ranks.index)


def _rank_items(
    state: CharacterState, engine: CostEngine
) -> list[tuple[str, list[tuple[str, Effect]]]]:
    """The effects of the highest rank held on each track (while in a guild of the
    group: rank abilities are [LOSE]), with their site text."""
    if state.guild is None:
        return []
    group_name = engine.dataset.guild(state.guild.guild).group
    curation = next((g for g in engine.curation.groups if g.group == group_name), None)
    if curation is None:
        return []
    found: list[tuple[str, list[tuple[str, Effect]]]] = []
    for rank in _highest_titles(state, engine):
        tags = {b.text: b.tag for b in rank.bonuses}
        items: list[tuple[str, Effect]] = []
        for item in curation.ranks.get(rank.title, []):
            if tags.get(item.text) is BonusTag.KEEP:
                continue  # bonus CP: already counted when promoted
            for effect in item.effects:
                required = effect.requires_choice
                if required is None or required.option in state.group_choices.get(
                    required.id, []
                ):
                    items.append((item.text, effect))
        found.append((f"{rank.title} ({rank.track})", items))
    return found


def _entry(
    effect: Effect, source: str, origin: str, guild_rank: int, rank: int
) -> SheetEntry:
    """A sheet line for one effect, with its numbers worked out."""

    def value(amount: Amount | None) -> int | None:
        return None if amount is None else amount_value(amount, guild_rank, rank)

    name, text = source, None
    level = uses = pool = None
    if isinstance(effect, Ability):
        name, text = effect.name, effect.text
        level, uses, pool = (
            value(effect.level),
            value(effect.uses_per_day),
            value(effect.pool),
        )
    elif isinstance(effect, InnateCasting):
        name, text = effect.casting, effect.target
        level, uses = value(effect.level), value(effect.uses_per_day)
    elif isinstance(effect, Immunity):
        name = f"Immune to {effect.to}"
    elif isinstance(effect, Resistance):
        name, level = f"{effect.against} Resistance", value(effect.amount)
    elif isinstance(effect, CastingModifier):
        name, text, level = "Casting modifier", effect.change, value(effect.level_bonus)
    elif isinstance(effect, TreatedAsHaving):
        name, text = effect.skill, effect.scope
    elif isinstance(effect, Equipment):
        name = f"{effect.quality} {' or '.join(effect.choose)}"
    elif isinstance(effect, Narrative):
        name, text = "Note", effect.text or source
    return SheetEntry(
        kind=effect.type.value,
        name=name,
        text=text,
        level=level,
        uses_per_day=uses,
        pool=pool,
        condition=effect.condition,
        source=source,
        origin=origin,
    )
