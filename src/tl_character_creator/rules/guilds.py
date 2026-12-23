"""Typed models for guilds: their joining rules, training and bonuses, as text.

This is the text extracted from the guild pages. Machine-readable effects of each
bonus (cost reductions, protections, ...) come from a hand-curated overlay, matched to
these bonuses by their text.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from .castings import Availability


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class BonusTag(StrEnum):
    """What happens to a bonus when the character leaves the guild."""

    KEEP = "keep"
    """Kept after leaving."""
    KEEP_BOUGHT = "keep_bought"
    """Skills already bought at the guild's price are kept; no new purchases at it."""
    KEEP_RESTRICTED = "keep_restricted"
    """Kept only while the character still follows the listed restrictions."""
    KEEP_GAINED = "keep_gained"
    """What has been gained so far is kept, but it stops improving."""
    LOSE = "lose"
    """Lost on leaving."""
    UNTAGGED = "untagged"
    """The site gives no tag."""


class GuildKind(StrEnum):
    """A guild, or an OutKingdom class section with guild-style bonuses."""

    GUILD = "guild"
    OUTKINGDOM_CLASS = "outkingdom_class"


class TextItem(_Model):
    """A bullet point, with any nested bullet points (e.g. "a choice of: ...")."""

    text: str
    items: list[TextItem] = Field(default_factory=list["TextItem"])


class GuildBonus(_Model):
    """One bonus of a guild, subtype or rank."""

    tag: BonusTag
    text: str
    """The bonus as written, without its tag."""
    kept_while: list[str] = Field(default_factory=list[str])
    """For ``KEEP_RESTRICTED``: the restrictions that must still be followed."""
    items: list[TextItem] = Field(default_factory=list[TextItem])
    """Nested points: options to choose from (e.g. the Artisan trades) or notes on the
    bonus (e.g. what the Paladin's Aura of Courage does not do)."""
    details: list[str] = Field(default_factory=list[str])
    """Explanatory paragraphs that follow the bonus (examples are not kept)."""


class GuildOption(_Model):
    """A named option within a subtype, e.g. the Bear choice for Animal Druids."""

    name: str
    bonuses: list[str]


class GuildSubtype(_Model):
    """A part of a guild with its own bonuses, e.g. Tree Druids."""

    name: str
    description: list[str] = Field(default_factory=list[str])
    bonuses: list[GuildBonus] = Field(default_factory=list[GuildBonus])
    options: list[GuildOption] = Field(default_factory=list[GuildOption])


class GuildRank(_Model):
    """A title within a guild group, gained at a guild rank, with its bonuses."""

    title: str
    track: str | None = None
    """The rank track, e.g. "Non Commissioned Officer (NCO) Ranks"."""
    gained: str | None = None
    """When it's gained, as written (e.g. "Usually gained at Guild Rank 20.")."""
    bonuses: list[GuildBonus] = Field(default_factory=list[GuildBonus])


class GuildGroup(_Model):
    """Guilds that share a page and, for the Defenders, a chain of command."""

    name: str
    ranks: list[GuildRank] = Field(default_factory=list[GuildRank])


class Guild(_Model):
    """A guild (or OutKingdom class section) and everything its page says about it."""

    name: str
    kind: GuildKind = GuildKind.GUILD
    availability: Availability = Availability.PLAYER
    group: str | None = None
    """The :class:`GuildGroup` this guild belongs to, if any (e.g. "Defenders")."""
    guildmaster: list[str] = Field(default_factory=list[str])
    joining: list[str] = Field(default_factory=list[str])
    leaving: list[str] = Field(default_factory=list[str])
    requirements: list[TextItem] = Field(default_factory=list[TextItem])
    restrictions: list[TextItem] = Field(default_factory=list[TextItem])
    tax: str | None = None
    advanced_training: list[TextItem] = Field(default_factory=list[TextItem])
    bonuses: list[GuildBonus] = Field(default_factory=list[GuildBonus])
    subtypes: list[GuildSubtype] = Field(default_factory=list[GuildSubtype])

    def subtype(self, name: str) -> GuildSubtype:
        """Look up a subtype by name."""
        for subtype in self.subtypes:
            if subtype.name == name:
                return subtype
        raise KeyError(f"{self.name} has no subtype {name!r}")
