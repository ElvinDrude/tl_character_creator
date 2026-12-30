"""Name handling shared by the rules data, the extractors and the cost engine.

Casting names on the site vary by level, range variant and multiplier ("Fire Dart 4",
"Destroy (R)", "Double Strength"). Skill steps follow the mastery chain
("Proficiency" ... "Legendary Mastery"). These helpers find the common name.
"""

from __future__ import annotations

import re
from functools import cache

from .skill_names import MasteryStep

MASTERY_STEPS: tuple[str, ...] = tuple(MasteryStep)
"""The steps of a weapon, armour or knowledge skill chain, lowest first."""

LONGEST_STEPS_FIRST = tuple(sorted(MasteryStep, key=len, reverse=True))
"""The steps, longest name first: for reading a name's step, so "Advanced Mastery"
isn't read as an "Advanced" chain's Mastery."""

PER_LEVEL_SUFFIX = " (per level)"
"""Suffix the race tables add to skills bought by level ("Toughness (per level)")."""

VARIANT = re.compile(r"\((?:[A-Z]|Single|Double)\)")
"""A range variant in a casting name: (S), (T), (R), ..."""

MULTIPLIERS = ("Single", "Double", "Triple", "Quadruple", "Quintuple")
"""Words that scale a casting or skill rather than rename it: Double Strength is
Strength's second level, Double Trip and Entangle a stronger Trip and Entangle."""

_MULTIPLIER = re.compile(rf"\b(?:{'|'.join(MULTIPLIERS)})\s+", re.I)
_MASTERY = re.compile(rf"\s+(?:{'|'.join(LONGEST_STEPS_FIRST)})$", re.I)


def chain_and_step(skill: str) -> tuple[str, MasteryStep] | None:
    """A chain step's chain and step: "1H Weapon Mastery" -> ("1H Weapon", Mastery);
    None if the skill isn't a step. Longest step names first, so "Advanced Mastery"
    isn't read as an "Advanced" chain's Mastery."""
    base = skill_base_name(skill)
    for step in LONGEST_STEPS_FIRST:
        if base.endswith(f" {step}"):
            return base.removesuffix(f" {step}"), step

    return None


_TRAILING_NUMBER = re.compile(r"(\d+)$")


def entry_number(entry: str) -> int | None:
    """The number a casting's name ends with, if any (e.g. Fire Dart 6: 6; Undead
    Servant 30: 30; Ignite: None)."""
    found = _TRAILING_NUMBER.search(entry)
    return int(found[1]) if found else None


@cache  # a pure function of a string, asked for every purchase
def chain_name(entry: str) -> str:
    """The name shared by every step of a chain, lower-cased, for matching (see
    `chain_title`): 'Fire Dart 4' -> 'fire dart'."""
    return chain_title(entry).lower()


@cache  # a pure function of a string, asked for every purchase
def chain_title(entry: str) -> str:
    """The name shared by every step of a chain, as written.

    Strips level numbers, range variants (anywhere in the name), "<n>", multipliers
    and mastery steps: 'Fire Dart 4' -> 'Fire Dart'; 'Tree Heal (S) 5' -> 'Tree Heal';
    'Destroy (T)/(R)' -> 'Destroy'; 'Double Strength' -> 'Strength';
    'Disable Trap Expertise' -> 'Disable Trap'.
    """
    name = VARIANT.sub("", entry).replace("/", " ")
    name = re.sub(r"\s*\d+$", "", name.strip())
    name = re.sub(r"<n>|\(n\)", "", name, flags=re.IGNORECASE)
    name = _MULTIPLIER.sub("", name.strip())
    name = _MASTERY.sub("", name.strip())
    return " ".join(name.split())


@cache  # a pure function of a string, asked for every purchase
def skill_base_name(skill: str) -> str:
    """A race-table skill name without its "(per level)" suffix.

    'Toughness (per level)' -> 'Toughness'; 'Ambidexterity' -> 'Ambidexterity'.
    """
    return skill.removesuffix(PER_LEVEL_SUFFIX)
