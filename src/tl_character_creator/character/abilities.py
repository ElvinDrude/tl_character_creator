"""What the character sheet lists besides numbers: titles, abilities, innate castings,
immunities, resistances and other bonuses, with their numbers worked out.

They come from the current guild (or an OutKingdom class section), from bonuses kept
from former guilds (at their value on leaving), and from guild group ranks: only
the title in force counts (see `ranks`), and a `[LOSE]` rank bonus needs membership of a
guild in that group.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from ..engine import ChoiceValue, CostEngine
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
from .ranks import display_title, rank_items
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
    chosen: str | None = None
    """What the guild pick behind it named (a chain, an immunity, a vow, ...)."""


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
            entry = _entry(
                effect, bonus.active.source, where, bonus.guild_rank, bonus.rank
            )
            if bonus.active.chosen:
                chosen = "; ".join(describe_value(v) for v in bonus.active.chosen)
                entry = entry.model_copy(update={"chosen": chosen})

            entries.append(entry)

    for rank_title, items in rank_items(state, engine):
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


def describe_value(value: ChoiceValue) -> str:
    """A pick's value in words: "Paralysis", "Fire: Fire Dart", "Magic Ritual (Fire)
    3", "Fire level 0", "Tree Recall 2"."""
    if value.chain is not None:
        return f"{value.casting_list}: {value.chain}"

    if value.text is not None:
        words = value.text
    elif value.skill is not None:
        where = f" ({value.casting_list})" if value.casting_list else ""
        words = f"{value.skill}{where}"
    else:
        words = f"{value.casting_list} level"

    return words if value.level is None else f"{words} {value.level}"


def _title(
    effect: Title, guild_rank: int, state: CharacterState, engine: CostEngine
) -> str | None:
    """The title a Title effect gives now."""
    if effect.from_group_ranks:
        highest = display_title(state, engine)
        if highest is None or state.guild is None:
            return None

        branch = state.guild.guild.removesuffix("s")
        return f"{branch} {highest}"

    steps = [t for t in effect.titles if t.from_guild_rank <= guild_rank]
    return steps[-1].title if steps else None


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
