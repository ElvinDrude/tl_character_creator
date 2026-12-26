"""Assemble the complete rules data set from the snapshot."""

from __future__ import annotations

from pathlib import Path

from tl_character_creator.rules.dataset import DataSet

from .backgrounds_page import extract_backgrounds
from .casting_tables import (
    NATURE_SECTS,
    extract_castings,
    extract_created_examples,
    extract_downcasting,
    extract_rank_to_learn,
    extract_traps,
)
from .companions_page import extract_companions
from .guild_pages import extract_guilds
from .hero_abilities_page import extract_hero_abilities
from .pages import SnapshotPages
from .race_tables import extract_races
from .skills_page import extract_skill_rules
from .system_page import (
    extract_armours,
    extract_quality,
    extract_shield_breakage,
    extract_weapons,
)


def extract_dataset(rules_dir: Path) -> DataSet:
    """Build a `DataSet` (races, castings, guilds, skill rules) from the snapshot."""
    pages = SnapshotPages(rules_dir)
    rank_to_learn = extract_rank_to_learn(pages)
    guilds, guild_groups = extract_guilds(pages)
    races = extract_races(pages)
    skill_rules = extract_skill_rules(pages, races[0])
    return DataSet(
        rules_snapshot=pages.snapshot,
        races=races,
        castings=extract_castings(pages, rank_to_learn),
        nature_sects=NATURE_SECTS,
        casting_rank_to_learn=rank_to_learn,
        guilds=guilds,
        guild_groups=guild_groups,
        skill_prerequisites=skill_rules.prerequisites,
        adept_abilities=skill_rules.adept_abilities,
        path_restrictions=skill_rules.path_restrictions,
        traps=extract_traps(pages),
        hero_ability_examples=extract_hero_abilities(pages),
        backgrounds=extract_backgrounds(pages),
        companions=extract_companions(pages),
        weapons=extract_weapons(pages),
        weapon_skills=skill_rules.weapons,
        armours=extract_armours(pages),
        armour_skills=skill_rules.armours,
        shield_breakage=extract_shield_breakage(pages),
        shield_skills=skill_rules.shields,
        downcasting=extract_downcasting(pages),
        created_examples=extract_created_examples(pages),
        quality=extract_quality(pages),
    )
