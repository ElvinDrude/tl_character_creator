"""Weapon types and armour chains (Skills page), as purchases name them.

The race tables have one row per weapon chain ("1H Weapon Proficiency"), but the Skills
page has skills learnt per weapon *type*: "1H (Sharp)" and "1H (Blunt)" are separate
chains bought at the 1H Weapon cost. Claw is a weapon type of its own, usually for
monsters; player characters use it for Weapon Adepts through the Claw Hand miracle
(R125).
"""

from __future__ import annotations

from enum import StrEnum


class WeaponType(StrEnum):
    """The weapon types skills are learnt for (Skills page's lists; Claw: R125)."""

    ONE_HANDED_SHARP = "1H Sharp"
    ONE_HANDED_BLUNT = "1H Blunt"
    TWO_HANDED_SHARP = "2H Sharp"
    TWO_HANDED_BLUNT = "2H Blunt"
    TWO_HANDED_POLEARM = "2H Polearm"
    FIST = "Fist"
    CLAW = "Claw"
    DAGGER = "Dagger"
    STAFF = "Staff"
    THROWING_SHARP = "Throwing Sharp"
    THROWING_BLUNT = "Throwing Blunt"
    LONGBOW = "Longbow"
    ONE_HANDED_CROSSBOW = "1H Crossbow"
    TWO_HANDED_CROSSBOW = "2H Crossbow"


WEAPON_CHAINS: dict[WeaponType, str | None] = {
    WeaponType.ONE_HANDED_SHARP: "1H Weapon",
    WeaponType.ONE_HANDED_BLUNT: "1H Weapon",
    WeaponType.TWO_HANDED_SHARP: "2H Weapon",
    WeaponType.TWO_HANDED_BLUNT: "2H Weapon",
    WeaponType.TWO_HANDED_POLEARM: "2H Weapon",
    WeaponType.FIST: "Fist",
    WeaponType.CLAW: None,
    WeaponType.DAGGER: "Dagger",
    WeaponType.STAFF: "Staff",
    WeaponType.THROWING_SHARP: "Throwing",
    WeaponType.THROWING_BLUNT: "Throwing",
    WeaponType.LONGBOW: "Longbow",
    WeaponType.ONE_HANDED_CROSSBOW: "1H Crossbow",
    WeaponType.TWO_HANDED_CROSSBOW: "2H Crossbow",
}
"""Weapon type -> the race-table chain its skills are bought on (prices "As Weapon
Expertise" too). Player characters have no Claw chain: Claw is for Weapon Adepts
through the Claw Hand miracle (R125)."""

ARMOUR_CHAINS = ("Furs/Leather", "Reinforced Leather", "Chain", "Banded", "Plate")
"""The armour chains (Furs/Leather is one skill for buying: R21)."""

ARMOUR_SKILLS = {"Fur": "Furs/Leather", "Leather": "Furs/Leather", "Scale": "Banded"}
"""The armour table's Skill column entries bought on another chain: Fur and Leather are
one skill (R21); Scale counts as Banded (R165)."""


def weapon_types(chain: str) -> list[WeaponType]:
    """The weapon types bought on a chain ("1H Weapon": 1H Sharp, 1H Blunt)."""
    return [t for t, c in WEAPON_CHAINS.items() if c == chain]
