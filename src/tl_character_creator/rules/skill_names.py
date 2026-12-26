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

    DAGGER = "Dagger"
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


def chain_step(chain: str, step: str) -> str:
    """A chain's step (a `MasteryStep`) as a race-table skill name: "Dagger
    Proficiency"."""
    return f"{chain} {step}"
