"""What the engine is asked about: the character (`PricingContext`) and a purchase."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from ..rules.skill_names import SkillName
from .details import Detail


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ChoiceValue(_Model):
    """What a pick names besides its option, for choices whose options can't list it
    (`rules.effects.ValueKind`): free text, a spell chain, or a skill / casting level.

    - text: `{text: Potion}`
    - a chain: `{casting_list: Fire, chain: Fire Dart}`
    - a skill: `{skill: Enhance Mana}`; a ritual or Enchant Item level:
      `{skill: Magic Ritual, casting_list: Fire, level: 3}`
    - a level of a list's spells: `{casting_list: Fire, level: 0}`
    - with a level of its own (an Amazon's Fabled Enemy ability):
      `{text: Tree Recall, level: 2}`
    """

    text: str | None = None
    skill: str | None = None
    casting_list: str | None = None
    chain: str | None = None
    level: int | None = None


class GuildMembership(_Model):
    """The guild a character currently belongs to, and the choices made in it.

    OutKingdom characters can't join guilds; their class section works as their guild
    and is used automatically. They may still name it here to record its choices
    (e.g. an Amazon's Fabled Enemy).
    """

    guild: str
    guild_rank: int = Field(default=1, ge=1)
    subtype: str | None = None
    """e.g. "Tree" for a Tree Druid."""
    choices: dict[str, list[str]] = Field(default_factory=dict[str, list[str]])
    """Choice id -> the options picked (one per pick; a choice made several times,
    like the Temple of Freedom's, lists each pick)."""
    values: dict[str, list[ChoiceValue]] = Field(
        default_factory=dict[str, list[ChoiceValue]]
    )
    """Choice id -> the value each pick names, for choices that take one (in the same
    order as its options in `choices`, when it has options too)."""


class CreatedCasting(_Model):
    """A player-created spell or miracle the character can cast as a ritual (Castings
    page: "The player must describe the spell/miracle he wants to the Character Ref,
    and he will decide whether it's suitable, what level it is"). It is learnt as an
    instant cast like a listed one, at its level."""

    casting_list: str
    name: str
    level: int = Field(ge=0)
    """The level the Character Ref gave it."""
    follows: str | None = None
    """The created casting before it in its chain ("Sear Flesh 4" before "Sear Flesh
    9"), which must be learnt first."""


class PricingContext(_Model):
    """Everything about the character that a price or an access check depends on."""

    race: str
    classes: list[str] = Field(min_length=1, max_length=2)
    """One class, or the two classes of a multi-class."""
    rank: int = Field(default=2, ge=0)
    """Character Rank (total CP / 10; a new character's 20 CP make Rank 2)."""
    cp_spent: int = Field(default=0, ge=0)
    """CP already spent before this purchase: castings and rituals of level 5+ need
    this to reach their Rank to learn x 10 (Castings page)."""
    guild: GuildMembership | None = None
    path_changes: int = Field(default=0, ge=0)
    """Times the character has changed Path: each adds 1 CP to every class-based price
    (Religion page; on the final price, user ruling). Every race-table row is
    class-based."""
    threshold_bonus: dict[str, int] = Field(default_factory=dict[str, int])
    """Threshold stat (`ThresholdStat` value) -> extra threshold, from Kingdom Favour's
    Threshold Increase (Life +9, Mana / Standing +20 each; R128)."""
    tuition: list[ChoiceValue] = Field(default_factory=list[ChoiceValue])
    """What Kingdom Favour's Special Tuition opens: counts as Advanced Training."""
    cost_as: str | None = None
    """Kingdom Favour tuition: price at this class's base cost for the race, with no
    guild cost reductions (650: "This cannot be applied with other cost reductions from
    guild membership")."""
    casting_order: dict[str, int] = Field(default_factory=dict[str, int])
    """School / Path / Sect list name -> its order surcharge (primary 0, secondary 1,
    ...; a non-Principle Path's Principles are 1). The primary school is the school
    list with surcharge 0."""
    created_castings: list[CreatedCasting] = Field(default_factory=list[CreatedCasting])
    """The player-created castings the character knows, added to their lists."""


class PurchaseKind(StrEnum):
    """The kind of a purchase: the `kind` field in saved data.

    Each purchase class types its field as `Literal[PurchaseKind.X]` (one member)
    rather than `PurchaseKind`, so that Pydantic can tell the classes apart by it.
    """

    SKILL = "skill"
    CASTING = "casting"
    STAT = "stat"
    COMBINED = "combined"


class SkillPurchase(_Model):
    """One step of a race-table skill, e.g. "Dagger Mastery" or "Toughness" level 3."""

    kind: Literal[PurchaseKind.SKILL] = PurchaseKind.SKILL
    skill: str
    """The race-table name; "(per level)" may be left off."""
    level: int = 0
    """The level bought, for level-priced skills (Toughness 3, Magic Ritual 2,
    Create Trap 4)."""
    principles: int | None = None
    """p, for Religious Ceremony and Consecrate Item."""
    detail: Detail | None = None
    """What exactly is bought, for rows covering several things (`details`): a
    weapon type, an armour layer, an Adept ability, a Favoured Weapon, a background
    skill. Its weapon type prices skills priced "As Weapon ..." (Subdue, Favoured /
    Chosen Weapon)."""
    casting_list: str | None = None
    """For school / Sect dependent skills (Magic Ritual, Enchant Item, Religious
    Ceremony, Consecrate Item, Read/Write School / Path Runes): the list. It sets the
    order surcharge (not for Runes, which have no level) and the character's order."""


class CastingPurchase(_Model):
    """One spell or miracle, bought with Learn Spell / Learn Miracle."""

    kind: Literal[PurchaseKind.CASTING] = PurchaseKind.CASTING
    casting_list: str
    entry: str
    order_list: str | None = None
    """The list whose order surcharge applies, if not this one (a guild list uses the
    list it extends; Triage uses the list it's bought from)."""
    instance: int = Field(default=1, ge=1)
    """Which instance of a casting that may be learnt more than once (each Undead
    Servant is its own Summon Undead Servant chain)."""


class ThresholdStat(StrEnum):
    """The stats whose cost rises with the race's threshold."""

    LIFE = "life"
    MANA = "mana"
    STANDING = "standing"


THRESHOLD_SKILLS = {
    ThresholdStat.LIFE: SkillName.ENHANCE_LIFE,
    ThresholdStat.MANA: SkillName.ENHANCE_MANA,
    ThresholdStat.STANDING: SkillName.IMPROVE_STANDING,
}
"""The race-table skill that buys each threshold stat."""


class StatPurchase(_Model):
    """One point of Enhance Life, Enhance Mana or Improve Standing."""

    kind: Literal[PurchaseKind.STAT] = PurchaseKind.STAT
    stat: ThresholdStat
    bought_before: int = Field(default=0, ge=0)
    """Points of this stat already bought with CP (guild bonuses don't count)."""


class CombinedPurchase(_Model):
    """Multicast, Combined Prayer or Multitrap: costs the total of its parts' prices
    ("the total CPs for the relevant Learn Spell skills")."""

    kind: Literal[PurchaseKind.COMBINED] = PurchaseKind.COMBINED
    skill: str
    parts: list[CastingPurchase | SkillPurchase] = Field(min_length=2)


Purchase = Annotated[
    SkillPurchase | CastingPurchase | StatPurchase | CombinedPurchase,
    Field(discriminator="kind"),
]
"""Anything the engine can price or check (told apart by `kind` in saved data)."""
