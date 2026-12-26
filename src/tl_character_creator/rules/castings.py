"""Typed models for spell and miracle lists (schools, Paths, Sects and guild lists).

A casting page's tables are laid out by level (Low Level 0-4, High Level 5-10). Each
table row is a prerequisite chain: every entry needs the earlier entries in its row.
The Low and High sections are joined into one `CastingLine` per chain, linked by
name (Fire Dart 8 → Fire Dart 10).
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from .models import Restriction


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class CastingKind(StrEnum):
    """What a list holds: spells (Learn Spell), miracles (Learn Miracle), or traps
    (Create Trap, at the trap's level)."""

    SPELL = "spell"
    MIRACLE = "miracle"
    TRAP = "trap"


class CastingListKind(StrEnum):
    """What a casting list is, which decides how its order surcharge works."""

    SCHOOL = "school"
    """A school of magic (primary / secondary / tertiary school order)."""
    PATH = "path"
    """A religious Path (a non-Principle Path draws on its adjacent Principles)."""
    SECT = "sect"
    """A Sect of the Path of Nature (primary / secondary / tertiary sect order)."""
    GUILD = "guild"
    """Extra castings a guild teaches, which form part of other lists (`extends`)."""
    TRAPS = "traps"
    """The trap table (Scouting Lore): no order surcharge."""


TRAP_RANK_TO_LEARN = {3: 20, 4: 40, 5: 70}
"""Minimum character Rank for trap levels (Scouting Lore's trap table); lower levels:
none. That Rank's CP must already be spent before the purchase (user ruling). The
extractor checks the page still says so."""


class Availability(StrEnum):
    """Who may learn from a casting list."""

    PLAYER = "player"
    """Any player character."""
    GUILD_ONLY = "guild_only"
    """Only members of the list's guild."""
    NOT_FOR_PCS = "not_for_pcs"
    """Proscribed / GM-only; kept for monsters."""


class CastingType(StrEnum):
    """A casting's Type (Castings page, "Types"), as its description's Type field gives
    it."""

    OFFENSIVE = "Offensive"
    DEFENSIVE = "Defensive"
    """"This spell/miracle protects the target from direct harm": defensive castings
    stack only from one School / Principle ("Stacking Defensive Spells/Miracles")."""
    DODGE = "Dodge"
    ARMOURING = "Armouring"
    """"This defensive spell/miracle counts as wearing armour for the purposes of
    calculating a character's Dexterity": a Dexterity Penalty."""
    DR = "DR"
    """"Provides Damage Reduction defensive bonus" (DR <n>[Normal]): defensive for
    stacking (R196)."""
    MENTAL = "Mental"
    INFORMATIONAL = "Informational"
    PROTECTIVE = "Protective"
    """Protects an item; "Protective (Weapon)" too."""
    OPTIONAL = "Optional"
    NOT_STACKABLE = "Not Stackable"
    """Also written "Non-stackable"."""
    ELEMENTAL = "Elemental"
    RITUAL_ONLY = "Ritual Only"
    OBVIOUS = "Obvious"
    SIGHT = "Sight"
    """Not defined on the Castings page (Blindness)."""


class CastingDescription(_Model):
    """A casting's description: its header fields and Effect text."""

    title: str
    """The description heading, e.g. "Fire Dart <n>" or "Destroy (T)/(R)"."""
    range: str | None = None
    duration: str | None = None
    type: str | None = None
    """The Type field as written."""
    types: list[CastingType] = Field(default_factory=list[CastingType])
    """The Type field read as types; for "see Effect", the types the Effect gives in
    brackets (Bless: "[Defensive]" on a person, "[Protective]" on a weapon)."""
    target: str | None = None
    resisted_by: str | None = None
    power: str | None = None
    prerequisite: str | None = None
    """Stated prerequisite, as written (from a "Prerequisite:" line or "must first
    learn …" prose)."""
    primary_only: str | None = None
    """The School / Sect that must be the caster's primary one to learn it: "Fire Form
    can only be learnt and cast if Fire is the primary School of the caster"."""
    effect: str | None = None
    """The Effect text, paragraphs separated by blank lines (struck-out text left
    out); None if the description has no "Effect:" field."""


class CastingEntry(_Model):
    """One learnable casting at one level, e.g. "Fire Dart 4" (level 1)."""

    name: str
    level: int
    restrictions: list[Restriction] = Field(default_factory=list[Restriction])
    description: str | None = None
    """Title of this entry's `CastingDescription` in the same list, if any."""


class CastingLine(_Model):
    """A prerequisite chain: each entry needs every earlier entry in the line."""

    entries: list[CastingEntry]


class Downcasting(_Model):
    """The Castings page's down-casting table: "Spells and miracles with a 15 minute
    duration can be extended by dropping the level of effect as follows"."""

    from_duration: str
    """The duration a casting must have to be extended ("15 minutes")."""
    durations: dict[int, str]
    """Levels dropped -> the duration it then lasts (1: "1 hour", 2: "4 hours", ...)."""


class RankToLearn(_Model):
    """Minimum character Rank to learn spells/miracles of one level (Castings page).

    The character must already have *spent* enough CP to reach that Rank.
    """

    level: int
    instant_cast: int | None
    """Minimum Rank for an instant-cast spell/miracle of this level (None: there are
    no instant casts at this level)."""
    ritual: int
    """Minimum Rank for a ritual of this level."""


class CastingList(_Model):
    """A school, Path, Sect or guild list of castings."""

    name: str
    casting_kind: CastingKind
    list_kind: CastingListKind
    availability: Availability = Availability.PLAYER
    guild: str | None = None
    """The guild that teaches this list, for guild-only lists."""
    guild_subtype: str | None = None
    """The part of the guild that teaches it, if not the whole guild (e.g. "Tree" for
    Tree Druids)."""
    extends: list[str] = Field(default_factory=list[str])
    """For guild lists: the lists whose castings these count as part of."""
    mage_name: str | None = None
    """For schools: what a mage with it as Primary School is called ("Pyromancer";
    Magic page, Types of Mage)."""
    lines: list[CastingLine]
    descriptions: list[CastingDescription] = Field(
        default_factory=list[CastingDescription]
    )

    def entry(self, name: str) -> CastingEntry:
        """Look up an entry by name."""
        for line in self.lines:
            for entry in line.entries:
                if entry.name == name:
                    return entry

        raise KeyError(f"{self.name} has no casting {name!r}")

    def line_of(self, name: str) -> CastingLine:
        """The line (prerequisite chain) containing the named entry."""
        for line in self.lines:
            if any(entry.name == name for entry in line.entries):
                return line

        raise KeyError(f"{self.name} has no casting {name!r}")

    def description(self, title: str) -> CastingDescription:
        """Look up a description by its title."""
        for description in self.descriptions:
            if description.title == title:
                return description

        raise KeyError(f"{self.name} has no description {title!r}")
