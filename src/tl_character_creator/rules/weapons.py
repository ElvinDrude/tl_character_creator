"""Weapon types and armour chains (Skills page), as purchases name them.

The race tables have one row per weapon chain ("1H Weapon Proficiency"), but the Skills
page has skills learnt per weapon *type*: "1H (Sharp)" and "1H (Blunt)" are separate
chains bought at the 1H Weapon cost. Claw is a weapon type of its own, usually for
monsters; player characters use it for Weapon Adepts through the Claw Hand miracle
(R125).
"""

from __future__ import annotations

from enum import StrEnum

from .skill_names import SkillChain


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


WEAPON_CHAINS: dict[WeaponType, SkillChain | None] = {
    WeaponType.ONE_HANDED_SHARP: SkillChain.ONE_HANDED_WEAPON,
    WeaponType.ONE_HANDED_BLUNT: SkillChain.ONE_HANDED_WEAPON,
    WeaponType.TWO_HANDED_SHARP: SkillChain.TWO_HANDED_WEAPON,
    WeaponType.TWO_HANDED_BLUNT: SkillChain.TWO_HANDED_WEAPON,
    WeaponType.TWO_HANDED_POLEARM: SkillChain.TWO_HANDED_WEAPON,
    WeaponType.FIST: SkillChain.FIST,
    WeaponType.CLAW: None,
    WeaponType.DAGGER: SkillChain.DAGGER,
    WeaponType.STAFF: SkillChain.STAFF,
    WeaponType.THROWING_SHARP: SkillChain.THROWING,
    WeaponType.THROWING_BLUNT: SkillChain.THROWING,
    WeaponType.LONGBOW: SkillChain.LONGBOW,
    WeaponType.ONE_HANDED_CROSSBOW: SkillChain.ONE_HANDED_CROSSBOW,
    WeaponType.TWO_HANDED_CROSSBOW: SkillChain.TWO_HANDED_CROSSBOW,
}
"""Weapon type -> the race-table chain its skills are bought on (prices "As Weapon
Expertise" too). Player characters have no Claw chain: Claw is for Weapon Adepts
through the Claw Hand miracle (R125)."""

BACKSTAB_TYPES = (
    WeaponType.ONE_HANDED_SHARP,
    WeaponType.ONE_HANDED_BLUNT,
    WeaponType.DAGGER,
    WeaponType.FIST,
    WeaponType.CLAW,
)
"""The weapon types Backstab is for: "a One Handed Weapon (including Dagger) &
Fist/Claws" (Skills page). Sniping is for missile and thrown weapons."""

ARMOUR_CHAINS = (
    SkillChain.FURS_LEATHER,
    SkillChain.REINFORCED_LEATHER,
    SkillChain.CHAIN,
    SkillChain.BANDED,
    SkillChain.PLATE,
)
"""The armour chains (Furs/Leather is one skill for buying: R21)."""

ARMOUR_SKILLS = {
    "Fur": SkillChain.FURS_LEATHER,
    "Leather": SkillChain.FURS_LEATHER,
    "Scale": SkillChain.BANDED,
}
"""The armour table's Skill column entries bought on another chain: Fur and Leather are
one skill (R21); Scale counts as Banded (R165)."""


def weapon_types(chain: str) -> list[WeaponType]:
    """The weapon types bought on a chain ("1H Weapon": 1H Sharp, 1H Blunt)."""
    return [t for t, c in WEAPON_CHAINS.items() if c == chain]
