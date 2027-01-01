"""The character's title, gathered in one place:

- a guild's titles by Guild Rank ("Wizard up to Guild Rank 20, High Wizard up to Guild
  Rank 50 and Arch Wizard above Guild Rank 50"), with the Towers' mage name for the
  primary school ("High Pyromancer"; Magic page, Types of Mage);
- a Defender's branch and highest group title ("Guard Sergeant"; see `ranks`);
- a name the character takes in the title (Druids: "Oak Druid"), free text (R146),
  chosen once in a membership (R250).

Left out: Artisan titles until items are modelled (R147), and Knights of the Kingdom
and noble titles, which no character has achieved (R144).
"""

from __future__ import annotations

from ..engine import CostEngine
from ..rules.effects import MAGE_NAME, Title
from .events import NameTitle
from .ranks import display_title
from .state import CharacterCheck, CharacterState, EventFinding, block, warning
from .stats import bonuses_in_force


def guild_title(state: CharacterState, engine: CostEngine) -> str | None:
    """The title the current guild gives now, with any name taken in it (None: no
    title)."""
    effect = _title_effect(state, engine)
    if effect is None or state.guild is None:
        return None

    title = _title(effect, state, engine)
    name = state.guild.title_name
    if title is None or name is None:
        return title

    return f"{name} {title}"


def name_title(
    event: NameTitle, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Take a name in the guild title: blocked if the title takes none or one has
    been taken already in this membership (it's chosen once, R250), a warning to
    approve before the Guild Rank it's taken from."""
    effect = _title_effect(state, engine)
    if state.guild is None or effect is None or effect.named_from_guild_rank is None:
        return [block(CharacterCheck.TITLE, "the guild title takes no chosen name")]

    if state.guild.title_name is not None:
        message = f"the name in the title was chosen already ({state.guild.title_name})"
        return [block(CharacterCheck.TITLE, message)]

    state.guild.title_name = event.name
    guild_rank = state.guild_rank or 1
    if guild_rank < effect.named_from_guild_rank:
        message = (
            f"a name is taken in the title from Guild Rank "
            f"{effect.named_from_guild_rank} (Guild Rank {guild_rank})"
        )
        return [warning(CharacterCheck.TITLE, message)]

    return []


def title_takes_name(state: CharacterState, engine: CostEngine) -> bool:
    """Whether the current guild's title takes a name of the character's choosing
    (Druids: "Oak Druid"), at whatever Guild Rank."""
    effect = _title_effect(state, engine)
    return effect is not None and effect.named_from_guild_rank is not None


def _title_effect(state: CharacterState, engine: CostEngine) -> Title | None:
    """The current guild's Title effect, if it has one."""
    for bonus in bonuses_in_force(state, engine):
        effect = bonus.active.effect
        if isinstance(effect, Title) and not bonus.kept:
            return effect

    return None


def _title(effect: Title, state: CharacterState, engine: CostEngine) -> str | None:
    """The title a Title effect gives now: the branch and highest group title, or the
    last step reached by Guild Rank (with the mage name filled in)."""
    if effect.from_group_ranks:
        highest = display_title(state, engine)
        if highest is None or state.guild is None:
            return None

        branch = state.guild.guild.removesuffix("s")
        return f"{branch} {highest}"

    guild_rank = state.guild_rank or 1
    steps = [t for t in effect.titles if t.from_guild_rank <= guild_rank]
    if not steps:
        return None

    title = steps[-1].title
    if MAGE_NAME not in title:
        return title

    mage = _mage_name(state, engine)
    return None if mage is None else title.replace(MAGE_NAME, mage)


def _mage_name(state: CharacterState, engine: CostEngine) -> str | None:
    """What a mage of the character's primary school is called (None: no school
    yet)."""
    primary = engine.primary_school(state.context())
    if primary is None:
        return None

    return engine.dataset.casting_list(primary).mage_name
