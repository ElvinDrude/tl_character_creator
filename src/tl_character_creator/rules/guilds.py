"""Typed models for guilds: their joining rules, training and bonuses, as text.

This is the text extracted from the guild pages. Machine-readable effects of each
bonus (cost reductions, protections, ...) come from a hand-curated overlay, matched to
these bonuses by their text.
"""

from __future__ import annotations

import re
from enum import StrEnum

from pydantic import Field

from .castings import Availability
from .frozen import FrozenModel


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


class TextItem(FrozenModel):
    """A bullet point, with any nested bullet points (e.g. "a choice of: ...")."""

    text: str
    items: list[TextItem] = Field(default_factory=list["TextItem"])


class GuildBonus(FrozenModel):
    """One bonus of a guild, subtype or rank."""

    tag: BonusTag
    text: str
    """The bonus as written, without its tag."""
    kept_while: list[str] = Field(default_factory=list[str])
    """For `KEEP_RESTRICTED`: the restrictions that must still be followed."""
    items: list[TextItem] = Field(default_factory=list[TextItem])
    """Nested points: options to choose from (e.g. the Artisan trades) or notes on the
    bonus (e.g. what the Paladin's Aura of Courage does not do)."""
    details: list[str] = Field(default_factory=list[str])
    """Explanatory paragraphs that follow the bonus (examples are not kept)."""


class GuildOption(FrozenModel):
    """A named option within a subtype, e.g. the Bear choice for Animal Druids."""

    name: str
    bonuses: list[str]


class GuildSubtype(FrozenModel):
    """A part of a guild with its own bonuses, e.g. Tree Druids."""

    name: str
    description: list[str] = Field(default_factory=list[str])
    bonuses: list[GuildBonus] = Field(default_factory=list[GuildBonus])
    options: list[GuildOption] = Field(default_factory=list[GuildOption])


class GuildRank(FrozenModel):
    """A title within a guild group, gained at a guild rank, with its bonuses."""

    title: str
    track: str | None = None
    """The rank track, e.g. "Non Commissioned Officer (NCO) Ranks"."""
    gained: str | None = None
    """When it's gained, as written (e.g. "Usually gained at Guild Rank 20.")."""
    bonuses: list[GuildBonus] = Field(default_factory=list[GuildBonus])


class GuildGroup(FrozenModel):
    """Guilds that share a page and, for the Defenders, a chain of command."""

    name: str
    ranks: list[GuildRank] = Field(default_factory=list[GuildRank])


class JoiningKind(StrEnum):
    """What a non-starting character needs to join a guild (its Joining field)."""

    OPEN = "open"
    """"A non-starting character can join the guild immediately" (or the page says
    nothing)."""
    NO_GUILD = "no_guild"
    """"this will take a minimum of 5 ranks where they must have no guild affiliation.
    The Character Ref will decide if/when they are ready" (R141)."""
    PROOF = "proof"
    """A proof test: "must prove their worth", or "must prove they can construct a
    magical/miraculous item" (R143)."""


class JoiningRule(FrozenModel):
    """A guild's Joining field, read."""

    kind: JoiningKind
    starting: bool
    """"A starting character can join the guild immediately"."""
    no_guild_ranks: int = 0
    """The Ranks with no guild a `NO_GUILD` join needs."""
    text: str
    """The Joining field, as written."""


_STARTING = "A starting character can join the guild immediately"
_OPEN = re.compile(r"non-starting character can join the guild immediately")
_NO_GUILD = re.compile(
    r"a minimum of (\d+) ranks where they must have no guild affiliation"
)
_PROOF = re.compile(r"must prove (?:their worth|they can)")
_NO_LEAVING = re.compile(
    r"only way to leave .+ is by permanent death|cannot leave", re.IGNORECASE
)


DEFENDERS = "Defenders"
"""The group of the Defender branches (Guards, Pathfinders, Wardens, Archers)."""


class Guild(FrozenModel):
    """A guild (or OutKingdom class section) and everything its page says about it."""

    name: str
    kind: GuildKind = GuildKind.GUILD
    availability: Availability = Availability.PLAYER
    group: str | None = None
    """The `GuildGroup` this guild belongs to, if any (e.g. "Defenders")."""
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

    def joining_rule(self) -> JoiningRule:
        """What its Joining field asks of a non-starting character. A field that fits
        none of the known forms is an error, so a reworded page is noticed."""
        text = " ".join(self.joining)
        starting = _STARTING in text
        no_guild = _NO_GUILD.search(text)
        if no_guild:  # before the proof test: it also says "must prove they can adhere"
            ranks = int(no_guild[1])
            kind = JoiningKind.NO_GUILD
            return JoiningRule(
                kind=kind, starting=starting, no_guild_ranks=ranks, text=text
            )

        if not text or _OPEN.search(text):
            return JoiningRule(kind=JoiningKind.OPEN, starting=starting, text=text)

        if _PROOF.search(text):
            return JoiningRule(kind=JoiningKind.PROOF, starting=starting, text=text)

        raise ValueError(f"{self.name}: unrecognised Joining field {text!r}")

    @property
    def can_leave(self) -> bool:
        """False for a guild "The only way to leave ... is by permanent death"."""
        return _NO_LEAVING.search(" ".join(self.leaving)) is None
