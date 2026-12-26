"""Barbarian companions (Barbarians page): a Witch Doctor's Fetch and a Shaman's Spirit
Guide.

"At Rank 5, the Witch Doctor can call for a Fetch" (the Shaman a Spirit Guide). Each has
base abilities, improved with the character's own CP by the table on the page: "To buy
the next level of skill, costs the next level of the skill" (Dexterity 3 costs 24 CP).
"You cannot spend CPs on your Fetch until you have called your Fetch (i.e. are at
least a Rank 5 Witchdoctor and so your first 50 CPs spent must be on your character".
The CP still count for Rank.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from .formulas import Formula
from .frozen import FrozenModel
from .skill_names import SkillName

COMPANION_RANK = 5
"""The Rank a companion is called at."""

MAX_SPELL_SLOT = 10
""""You cannot buy a spell slot greater than level 10 for your Fetch" (Barbarians)."""

CHARACTER_CP_FIRST = 50
""""your first 50 CPs spent must be on your character, not your Fetch"."""

ONE_SCHOOL_CLASS = "Witch Doctor"
"""The class whose rituals come from one school (Barbarians page; R137), and who loses
the Fetch's CP on changing school (R138)."""

ONE_SCHOOL_SKILLS = (SkillName.MAGIC_RITUAL, SkillName.ENCHANT_ITEM)
"""The skills limited to the Witch Doctor's school (R137)."""


class CompanionKind(StrEnum):
    """The two companions."""

    FETCH = "Fetch"
    SPIRIT_GUIDE = "Spirit Guide"


class CompanionAbility(StrEnum):
    """A row of a companion's table (the names as on the page)."""

    LIFE = "Life Points"
    MANA = "Mana"
    STANDING = "Standing"
    DEXTERITY = "Dexterity"
    WILLPOWER = "Willpower"
    TOUGHNESS = "Toughness"
    SPELLS = "Spells"


POINT_ABILITIES = (
    CompanionAbility.LIFE,
    CompanionAbility.MANA,
    CompanionAbility.STANDING,
)
"""Abilities bought by the point (their cost is per point); the others are bought a
level at a time (Spells: a slot of a level)."""


class CompanionRow(FrozenModel):
    """One ability: its base value and the CPs to improve it, a cost formula as in
    the race tables ("2", "8 x level", "2 x (l + 1)")."""

    ability: CompanionAbility
    base: int = Field(ge=0)
    """The base value (for Spells, the number of base slots: see `Companion`)."""
    cost: Formula

    def price(self, level: int) -> int:
        """The CP for `level`: the points bought (Life Points, Mana, Standing), the
        new level, or the new spell slot's level."""
        if self.ability in POINT_ABILITIES:
            return self.cost.step_cost() * level

        return self.cost.step_cost(level)


class Companion(FrozenModel):
    """A companion's table."""

    name: CompanionKind
    class_name: str
    """The class that calls it ("Witch Doctor", "Shaman")."""
    rows: list[CompanionRow]
    spell_slots: list[int] = Field(default_factory=list[int])
    """The levels of the base spell slots ("1 level 0", "1 level 1")."""

    def row(self, ability: CompanionAbility) -> CompanionRow | None:
        """The row for an ability, if the companion has it."""
        for row in self.rows:
            if row.ability is ability:
                return row

        return None
