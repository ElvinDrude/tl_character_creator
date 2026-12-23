"""Name handling shared by the rules data, the extractors and the cost engine.

Casting names on the site vary by level, range variant and multiplier ("Fire Dart 4",
"Destroy (R)", "Double Strength"). Skill steps follow the mastery chain
("Proficiency" ... "Legendary Mastery"). These helpers find the common name.
"""

from __future__ import annotations

import re

MASTERY_STEPS = (
    "Proficiency",
    "Specialisation",
    "Expertise",
    "Mastery",
    "Advanced Mastery",
    "Legendary Mastery",
)
"""The steps of a weapon, armour or knowledge skill chain, lowest first."""

PER_LEVEL_SUFFIX = " (per level)"
"""Suffix the race tables add to skills bought by level ("Toughness (per level)")."""

VARIANT = re.compile(r"\((?:[A-Z]|Single|Double)\)")
"""A range variant in a casting name: (S), (T), (R), ..."""

_MULTIPLIER = re.compile(r"\b(?:Single|Double|Triple|Quadruple|Quintuple)\s+", re.I)
_MASTERY = re.compile(
    r"\s+(?:Proficiency|Specialisation|Expertise|(?:Advanced |Legendary )?Mastery)$",
    re.IGNORECASE,
)


def chain_name(entry: str) -> str:
    """The name shared by every step of a chain, lower-cased.

    Strips level numbers, range variants (anywhere in the name), "<n>", multipliers
    and mastery steps: 'Fire Dart 4' -> 'fire dart'; 'Tree Heal (S) 5' -> 'tree heal';
    'Destroy (T)/(R)' -> 'destroy'; 'Double Strength' -> 'strength';
    'Disable Trap Expertise' -> 'disable trap'.
    """
    name = VARIANT.sub("", entry).replace("/", " ")
    name = re.sub(r"\s*\d+$", "", name.strip())
    name = re.sub(r"<n>|\(n\)", "", name, flags=re.IGNORECASE)
    name = _MULTIPLIER.sub("", name.strip())
    name = _MASTERY.sub("", name.strip())
    return " ".join(name.split()).lower()


def skill_base_name(skill: str) -> str:
    """A race-table skill name without its "(per level)" suffix.

    'Toughness (per level)' -> 'Toughness'; 'Ambidexterity' -> 'Ambidexterity'.
    """
    return skill.removesuffix(PER_LEVEL_SUFFIX)
