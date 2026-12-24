"""A character is a timeline of events (user requirement 1a).

A saved character stores *what* happened and in which order, never the CP paid:
replaying the events re-prices every purchase under the current rules (see `replay`).
Each event is applied in order, so a purchase is priced by the guild, Rank and school
order the character had at that point.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from ..engine import Check, Purchase


class EventType(StrEnum):
    """The kind of an event: the `type` field in saved data.

    Each event class types its field as `Literal[EventType.X]` (one member) rather
    than `EventType`, so that Pydantic can tell the classes apart by it.
    """

    CREATED = "created"
    EARN_CP = "earn_cp"
    SPEND_MP = "spend_mp"
    ADJUSTMENT = "adjustment"
    BUY = "buy"
    GRANT_FREE = "grant_free"
    JOIN_GUILD = "join_guild"
    LEAVE_GUILD = "leave_guild"
    MAKE_CHOICE = "make_choice"


class _Event(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    note: str | None = None
    """Why it happened, or anything else worth keeping."""


class Created(_Event):
    """The character's creation: always the first event."""

    type: Literal[EventType.CREATED] = EventType.CREATED
    race: str
    classes: list[str] = Field(min_length=1, max_length=2)
    """One class, or the two of a multi-class. Classes can't change later (the
    Changelog removed class changes)."""
    cp: int = Field(default=20, ge=0)
    """Starting CP (normally 20; MP spent at creation are a `SpendMP` event)."""
    background: str | None = None
    path: str | None = None
    """The Path, if chosen at creation. Otherwise it is set by the first miracle bought
    (a Principle's own list, or Nature for a Sect); a non-Principle Path (Justice,
    Freedom, Might, Balance) must be given here."""
    guild: str | None = None
    """A guild joined at creation (its Guild Rank is then the character's Rank)."""
    guild_subtype: str | None = None
    guild_choices: dict[str, list[str]] = Field(default_factory=dict[str, list[str]])


class EarnCP(_Event):
    """CP earned (from a game, or awarded): counts towards Rank."""

    type: Literal[EventType.EARN_CP] = EventType.EARN_CP
    cp: int = Field(ge=1)


class SpendMP(_Event):
    """MP converted into CP at the rate for the character's Rank (Characters page)."""

    type: Literal[EventType.SPEND_MP] = EventType.SPEND_MP
    mp: int = Field(ge=1)


class Adjustment(_Event):
    """An off-rules change agreed with the Character Ref, e.g. "+7 Destiny": extra CP
    to spend, which don't count towards Rank unless they say so."""

    type: Literal[EventType.ADJUSTMENT] = EventType.ADJUSTMENT
    cp: int
    counts_for_rank: bool = False


class Buy(_Event):
    """A purchase with CP."""

    type: Literal[EventType.BUY] = EventType.BUY
    purchase: Purchase
    """What was bought. A threshold stat's `bought_before` is worked out on replay."""
    approved: list[Check | str] = Field(default_factory=list[Check | str])
    """Warnings approved for this purchase (by the Character Ref, or the player), by
    check name: "request", "not_taught", "not_enough_cp", ..."""
    cost_override: int | None = None
    """An agreed cost instead of the rules' price (an off-rules adjustment, e.g. "half
    cost Double Strength from Baron's"); say why in `note`."""


class GrantFree(_Event):
    """A skill gained for nothing: a guild's free skill, a race's or class's free
    skill (an Amazon's armour proficiency), or a free background skill."""

    type: Literal[EventType.GRANT_FREE] = EventType.GRANT_FREE
    purchase: Purchase
    reason: str


class JoinGuild(_Event):
    """Joining a guild (after leaving any other). Guild Rank counts from here."""

    type: Literal[EventType.JOIN_GUILD] = EventType.JOIN_GUILD
    guild: str
    subtype: str | None = None
    choices: dict[str, list[str]] = Field(default_factory=dict[str, list[str]])


class LeaveGuild(_Event):
    """Leaving the current guild. Its cost reductions no longer apply to new
    purchases, whatever their tag (user ruling)."""

    type: Literal[EventType.LEAVE_GUILD] = EventType.LEAVE_GUILD


class MakeChoice(_Event):
    """A guild choice made after joining (e.g. a Druid's animal at Guild Rank 10, or
    each Temple of Freedom half-cost pick)."""

    type: Literal[EventType.MAKE_CHOICE] = EventType.MAKE_CHOICE
    choice: str
    option: str


Event = Annotated[
    Created
    | EarnCP
    | SpendMP
    | Adjustment
    | Buy
    | GrantFree
    | JoinGuild
    | LeaveGuild
    | MakeChoice,
    Field(discriminator="type"),
]
"""Any timeline event, told apart by `type`."""


class Character(BaseModel):
    """A character: a name and its timeline."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    notes: str | None = None
    events: list[Event] = Field(min_length=1)
