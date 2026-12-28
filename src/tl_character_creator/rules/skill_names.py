"""Race-table skills the code refers to by name, so a rules change that renames one is
caught in one place (a test checks each is a row of every race table).

Names are base names, without the race tables' "(per level)". Chain steps are built
from a chain and a step: `chain_step(SkillChain.DAGGER, MasteryStep.PROFICIENCY)` is
"Dagger Proficiency".
"""

from __future__ import annotations

from enum import StrEnum


class SkillName(StrEnum):
    """A race-table skill named in the rules code."""

    LEARN_SPELL = "Learn Spell"
    LEARN_MIRACLE = "Learn Miracle"
    MAGIC_RITUAL = "Magic Ritual"
    ENCHANT_ITEM = "Enchant Item"
    RELIGIOUS_CEREMONY = "Religious Ceremony"
    CONSECRATE_ITEM = "Consecrate Item"
    SCHOOL_RUNES = "Read/Write School Runes"
    PATH_RUNES = "Read/Write Path Runes"
    MULTICAST = "Multicast"
    COMBINED_PRAYER = "Combined Prayer"
    MULTITRAP = "Multitrap"
    WEAPON_ADEPT = "Weapon Adept"
    ARMOUR_ADEPT = "Armour Adept"
    MAGIC_ADEPT = "Magic Adept"
    MIRACLE_ADEPT = "Miracle Adept"
    FAVOURED_WEAPON = "Favoured Weapon"
    CHOSEN_WEAPON = "Chosen Weapon"
    SUBDUE_PROFICIENCY = "Subdue Proficiency"
    LETHAL_STRIKE = "Lethal Strike"
    COMBINATION = "Combination"
    ENHANCED_COMBINATION = "Enhanced Combination"
    CREATE_TRAP = "Create Trap"
    BACKGROUND_SKILLS = "Background Skills"
    ENHANCE_LIFE = "Enhance Life"
    ENHANCE_MANA = "Enhance Mana"
    IMPROVE_STANDING = "Improve Standing"
    TOUGHNESS = "Toughness"
    WILLPOWER = "Willpower"
    DEXTERITY = "Dexterity"
    STRENGTH = "Strength"
    MANOEUVRE_IN_ARMOUR = "Manoeuvre in Armour"
    TRANSCEND_ARMOUR = "Transcend Armour"


class SkillChain(StrEnum):
    """A chain of steps (Proficiency ... Legendary Mastery) named in the rules code."""

    ONE_HANDED_WEAPON = "1H Weapon"
    TWO_HANDED_WEAPON = "2H Weapon"
    FIST = "Fist"
    DAGGER = "Dagger"
    STAFF = "Staff"
    THROWING = "Throwing"
    LONGBOW = "Longbow"
    ONE_HANDED_CROSSBOW = "1H Crossbow"
    TWO_HANDED_CROSSBOW = "2H Crossbow"
    FURS_LEATHER = "Furs/Leather"
    REINFORCED_LEATHER = "Reinforced Leather"
    CHAIN = "Chain"
    BANDED = "Banded"
    PLATE = "Plate"
    SMALL_SHIELD = "Small Shield"
    LARGE_SHIELD = "Large Shield"
    BACKSTAB = "Backstab"
    SNIPING = "Sniping"
    RECOGNISE_TRACKS = "Recognise Tracks"
    CREATURE_LORE = "Creature Lore"
    FORAGER_LORE = "Forager Lore"


class MasteryStep(StrEnum):
    """The steps of a weapon, armour or knowledge skill chain, lowest first."""

    PROFICIENCY = "Proficiency"
    SPECIALISATION = "Specialisation"
    EXPERTISE = "Expertise"
    MASTERY = "Mastery"
    ADVANCED_MASTERY = "Advanced Mastery"
    LEGENDARY_MASTERY = "Legendary Mastery"

    @property
    def position(self) -> int:
        """Its place in the chain: Proficiency 0 ... Legendary Mastery 5."""
        return list(MasteryStep).index(self)

    @property
    def number(self) -> int:
        """Its number, counting from 1: Proficiency 1 ... Legendary Mastery 6 (e.g. a
        cast "1H Weapon Specialisation" is numbered 2)."""
        return self.position + 1

    @property
    def short(self) -> str:
        """Its short label, e.g. for a skill ladder's buttons: "Prof", "Spec", "Exp",
        "Mastery", "Adv", "Legend"."""
        return _SHORT_STEPS[self]

    @classmethod
    def numbered(cls, number: int) -> MasteryStep:
        """The step with this number (1: Proficiency)."""
        return list(cls)[number - 1]


_SHORT_STEPS = {
    MasteryStep.PROFICIENCY: "Prof",
    MasteryStep.SPECIALISATION: "Spec",
    MasteryStep.EXPERTISE: "Exp",
    MasteryStep.MASTERY: "Mastery",
    MasteryStep.ADVANCED_MASTERY: "Adv",
    MasteryStep.LEGENDARY_MASTERY: "Legend",
}


def step_number(step: MasteryStep | None) -> int:
    """A step's number (Proficiency 1), or 0 for none (no skill)."""
    return 0 if step is None else step.number


ORDER_SKILLS = (
    SkillName.MAGIC_RITUAL,
    SkillName.ENCHANT_ITEM,
    SkillName.RELIGIOUS_CEREMONY,
    SkillName.CONSECRATE_ITEM,
)
"""School / Sect dependent skills with a level, priced with the order surcharge. Read /
Write Runes is school-dependent too but has no level, so no surcharge (R30)."""

PRINCIPLE_SKILLS = (SkillName.RELIGIOUS_CEREMONY, SkillName.CONSECRATE_ITEM)
"""Skills priced `p x (n + l)`, p being the number of Principles of the Path they're
for (Religion page; a Sect counts as one). Learnt for the character's own Path or
Sect only (Skills (New))."""

RITUAL_SKILLS = (SkillName.MAGIC_RITUAL, SkillName.RELIGIOUS_CEREMONY)
"""Skills that use the ritual column of Rank to learn (R33: not Enchant Item or
Consecrate Item)."""

RUNE_SKILLS = (SkillName.SCHOOL_RUNES, SkillName.PATH_RUNES)
"""Runes skills: bought for one school / Path / Sect, which they add to the order (and
the first Path Runes set the character's Path)."""

ADEPT_ROWS = (
    SkillName.WEAPON_ADEPT,
    SkillName.ARMOUR_ADEPT,
    SkillName.MAGIC_ADEPT,
    SkillName.MIRACLE_ADEPT,
)
"""The Adept skills: each purchase is one use of an ability."""

FAVOURED_ROWS = (SkillName.FAVOURED_WEAPON, SkillName.CHOSEN_WEAPON)
"""Favoured and Chosen Weapon: each for a weapon, priced "As Weapon ..."."""

MOST_FAVOURED = 2
"""At most two Favoured Weapons ("A character can only have up to two Favoured
Weapons"), a Chosen Weapon among them (Chosen Weapon "may be purchased twice")."""

LORE_CHAINS = (SkillChain.CREATURE_LORE, SkillChain.FORAGER_LORE)
"""Chains whose higher steps have a Rank to learn (`castings.LORE_RANK_TO_LEARN`)."""


def chain_step(chain: str, step: str) -> str:
    """A chain's step (a `MasteryStep`) as a race-table skill name: "Dagger
    Proficiency"."""
    return f"{chain} {step}"
