"""Typed models for spell and miracle lists (schools, Paths, Sects and guild lists).

A casting page's tables are laid out by level (Low Level 0-4, High Level 5-10). Each
table row is a prerequisite chain: every entry needs the earlier entries in its row.
The Low and High sections are joined into one `CastingLine` per chain, linked by
name (Fire Dart 8 → Fire Dart 10).
"""

from __future__ import annotations

from collections.abc import Sequence
from enum import StrEnum
from typing import NamedTuple

from pydantic import Field

from .frozen import FrozenModel
from .lookup import named
from .models import Restriction
from .names import chain_and_step, chain_name
from .skill_names import LORE_CHAINS, RITUAL_SKILLS, MasteryStep, SkillName

UNDEAD_SERVANT = "summon undead servant"
"""The Summon Undead Servant chain (Death), as `names.chain_name` gives it."""

REPEATABLE_CASTINGS = (UNDEAD_SERVANT,)
"""Casting chains that may be learnt again for a new instance: "if a character has
only learnt this miracle once they cannot animate multiple corpses" (Death)."""

LIFE_PER_DEATH_THRESHOLD = 250
"""Summon Undead Servant: "each Death Threshold being equivalent to 250 Life Points"."""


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


DISABLE_TRAP = "Disable Trap"
"""The trap table's line that isn't a trap: "Disable Trap is not a trap, but a method
of disabling traps already put in place" (Scouting Lore), so a Multitrap can't
combine it."""

TRAP_RANK_TO_LEARN = {3: 20, 4: 40, 5: 70}
"""Minimum character Rank for trap levels (Scouting Lore's trap table); lower levels:
none. That Rank's CP must already be spent before the purchase (R43). The extractor
checks the page still says so."""

LORE_RANK_TO_LEARN = {
    MasteryStep.MASTERY: 20,
    MasteryStep.ADVANCED_MASTERY: 40,
    MasteryStep.LEGENDARY_MASTERY: 70,
}
"""Minimum character Rank for Creature and Forager Lore's higher steps (Scouting Lore
(New)), with that Rank's CP already spent, as for traps (R44)."""

MOST_REFINED = 10
"""A created casting can be refined into an instant cast up to this level ("You
cannot refine a spell/miracle that is greater than level 10", Castings (New))."""

RITUAL_SKILL = {
    CastingKind.SPELL: SkillName.MAGIC_RITUAL,
    CastingKind.MIRACLE: SkillName.RELIGIOUS_CEREMONY,
}
"""The ritual skill that casts (and creates) a kind of casting."""

ADEPT_KINDS: dict[str, CastingKind] = {
    SkillName.MAGIC_ADEPT: CastingKind.SPELL,
    SkillName.MIRACLE_ADEPT: CastingKind.MIRACLE,
}
"""The Adepts bought for a chain, and its kind (Weapon Adepts are for a weapon
type, Armour Adepts for neither)."""

COMBINED_KINDS: dict[str, CastingKind] = {
    SkillName.MULTICAST: CastingKind.SPELL,
    SkillName.COMBINED_PRAYER: CastingKind.MIRACLE,
    SkillName.MULTITRAP: CastingKind.TRAP,
}
"""What each combining row combines: "You CANNOT combine a spell and a miracle into
a Multicast" (Skills page)."""

HIGH_LEVEL = 5
"""Castings and rituals from this level need that Rank's CP already spent ("You have
to have already spent your CPs to take you up to these ranks", Castings (New))."""


class RankNeeded(NamedTuple):
    """The Rank a purchase needs before it can be learnt."""

    rank: int | None
    """None: it can't be learnt at this level (none in the table, or a casting with no
    instant cast at it)."""
    spent: bool
    """Whether the CP already spent must reach the Rank x 10, rather than the
    character's Rank reaching it."""


def rank_to_learn(
    skill: str | None, level: int, table: Sequence[RankToLearn]
) -> RankNeeded | None:
    """The Rank needed to learn a casting (`skill` None) or a skill at a level (None:
    no Rank). Castings use the Castings page's instant-cast column, Magic Ritual and
    Religious Ceremony its ritual column (R33); traps and Lore steps their own tables.
    From level 5, and for traps and Lore, the Rank's CP must already be spent."""
    if skill == SkillName.CREATE_TRAP:
        rank = TRAP_RANK_TO_LEARN.get(level)
        return None if rank is None else RankNeeded(rank, spent=True)

    step = chain_and_step(skill) if skill is not None else None
    if step is not None and step[0] in LORE_CHAINS:
        rank = LORE_RANK_TO_LEARN.get(step[1])
        return None if rank is None else RankNeeded(rank, spent=True)

    if skill is not None and skill not in RITUAL_SKILLS:
        return None

    row = next((r for r in table if r.level == level), None)
    rank = None if row is None else row.instant_cast if skill is None else row.ritual
    return RankNeeded(rank, spent=level >= HIGH_LEVEL)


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


class CastingDescription(FrozenModel):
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


class CastingEntry(FrozenModel):
    """One learnable casting at one level, e.g. "Fire Dart 4" (level 1)."""

    name: str
    level: int
    restrictions: list[Restriction] = Field(default_factory=list[Restriction])
    description: str | None = None
    """Title of this entry's `CastingDescription` in the same list, if any."""


class CastingLine(FrozenModel):
    """A prerequisite chain: each entry needs every earlier entry in the line."""

    entries: list[CastingEntry]


class Downcasting(FrozenModel):
    """The Castings page's down-casting table: "Spells and miracles with a 15 minute
    duration can be extended by dropping the level of effect as follows"."""

    from_duration: str
    """The duration a casting must have to be extended ("15 minutes")."""
    durations: dict[int, str]
    """Levels dropped -> the duration it then lasts (1: "1 hour", 2: "4 hours", ...)."""


class RankToLearn(FrozenModel):
    """Minimum character Rank to learn spells/miracles of one level (Castings page).

    The character must already have *spent* enough CP to reach that Rank.
    """

    level: int
    instant_cast: int | None
    """Minimum Rank for an instant-cast spell/miracle of this level (None: there are
    no instant casts at this level)."""
    ritual: int
    """Minimum Rank for a ritual of this level."""


class CastingList(FrozenModel):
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

    def taught_by(self, guild: str | None, subtype: str | None) -> bool:
        """Whether a guild list is taught to a member of `guild` (of `subtype`): its
        guild's, and its part of it if it has one (e.g. Animal Druids')."""
        return (
            guild is not None
            and self.guild == guild
            and self.guild_subtype in (None, subtype)
        )

    @property
    def lists(self) -> set[str]:
        """Its name and the lists it extends (a guild list counts as part of them)."""
        return {self.name, *self.extends}

    @property
    def base_list(self) -> str:
        """The School, Path or Sect the list's castings belong to: a guild list's
        first extended list, else the list itself."""
        return self.extends[0] if self.extends else self.name

    @property
    def entries(self) -> list[CastingEntry]:
        """Every entry, line by line."""
        return [entry for line in self.lines for entry in line.entries]

    def has(self, name: str) -> bool:
        """Whether the list has an entry of this name."""
        return any(entry.name == name for entry in self.entries)

    def has_chain(self, chain: str) -> bool:
        """Whether the list has a chain of this name (e.g. "Fire Dart" for "Fire Dart
        2")."""
        wanted = chain_name(chain)
        return any(chain_name(entry.name) == wanted for entry in self.entries)

    def locate(self, name: str) -> tuple[CastingLine, int]:
        """The line (prerequisite chain) holding the named entry, and its place in
        it."""
        for line in self.lines:
            for index, entry in enumerate(line.entries):
                if entry.name == name:
                    return line, index

        raise KeyError(f"{self.name} has no casting {name!r}")

    def entry(self, name: str) -> CastingEntry:
        """Look up an entry by name."""
        line, index = self.locate(name)
        return line.entries[index]

    def line_of(self, name: str) -> CastingLine:
        """The line (prerequisite chain) containing the named entry."""
        return self.locate(name)[0]

    def description(self, title: str) -> CastingDescription:
        """Look up a description by its title."""
        what = f"{self.name} description"
        return named(self.descriptions, title, what, lambda x: x.title)
