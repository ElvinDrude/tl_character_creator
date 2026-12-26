"""A complete, versioned set of rules data: races, casting lists and guilds."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, model_validator

from .backgrounds import Background
from .castings import (
    CastingDescription,
    CastingKind,
    CastingList,
    CastingListKind,
    Downcasting,
    RankToLearn,
)
from .companions import Companion
from .equipment import ArmourKind, QualityBonuses, WeaponKind
from .guilds import Guild, GuildGroup
from .hero_abilities import HeroAbilityExample
from .models import Race
from .skill_rules import (
    AdeptAbility,
    ArmourSkillRules,
    PathRestriction,
    ShieldSkillRules,
    SkillPrerequisite,
    WeaponSkillRules,
)

DATA_SCHEMA_VERSION = 1
"""Bump when the shape of the data files changes incompatibly, once data sets are
distributed apart from the app. Until the first release the only data set is the one
regenerated with the code, so it stays 1 (user, 2026-12-25)."""


class DataSet(BaseModel):
    """A complete, versioned set of rules data."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: int = DATA_SCHEMA_VERSION
    rules_snapshot: date
    """Date the source rules were fetched from the website."""
    races: list[Race]
    castings: list[CastingList]
    nature_sects: list[str]
    """Names of the casting lists that are Sects of the Path of Nature (the Death Sect
    uses the Death Path list)."""
    casting_rank_to_learn: list[RankToLearn]
    """Minimum Rank to learn each spell/miracle level (the same for every list)."""
    guilds: list[Guild]
    guild_groups: list[GuildGroup]
    skill_prerequisites: list[SkillPrerequisite]
    """Prerequisites between skills stated on the Skills page."""
    adept_abilities: list[AdeptAbility]
    """The abilities each Adept skill can be bought as (Skills page)."""
    path_restrictions: list[PathRestriction]
    """Skills some Paths can't have, either way round (Skills page)."""
    traps: CastingList
    """The trap table (Scouting Lore): each trap is bought with Create Trap at its
    level."""
    hero_ability_examples: list[HeroAbilityExample]
    """The Example Hero Abilities page's names and costs (effects are curated)."""
    backgrounds: list[Background]
    """The backgrounds and the background skills each has access to."""
    companions: list[Companion]
    """The Barbarian companions: a Witch Doctor's Fetch, a Shaman's Spirit Guide."""
    weapons: list[WeaponKind]
    """The Normal Damage table: each weapon kind's base damage (The System page)."""
    quality: QualityBonuses
    """What each quality adds to a weapon, armour or a shield (The System page)."""
    downcasting: Downcasting
    """How dropping a casting's level extends it (the Castings page)."""
    created_examples: list[CastingDescription]
    """The Player-created Castings page's examples (Reinforce ...), described as
    castings are."""
    weapon_skills: WeaponSkillRules
    """The Skills page's damage numbers: weapon skill steps, Strength, Favoured /
    Chosen Weapon."""
    armours: list[ArmourKind]
    """The armour table: each armour kind's base protection (The System page)."""
    armour_skills: ArmourSkillRules
    """The Skills page's armour numbers: skill steps, their cap, Combination."""
    shield_breakage: int
    """A shield's base Breakage Value (The System page: "more than 12 points of Normal
    damage ... will break any shield")."""
    shield_skills: ShieldSkillRules
    """The Skills page's shield numbers: skill steps, sizes by area."""

    def background(self, name: str) -> Background:
        """Look up a background by name."""
        for background in self.backgrounds:
            if background.name == name:
                return background

        raise KeyError(f"no background {name!r}")

    def weapon(self, name: str) -> WeaponKind:
        """Look up a weapon kind by name ("1H Sword")."""
        for weapon in self.weapons:
            if weapon.name == name:
                return weapon

        raise KeyError(f"no weapon kind {name!r}")

    def armour(self, name: str) -> ArmourKind:
        """Look up an armour kind by name ("Chain")."""
        for armour in self.armours:
            if armour.name == name:
                return armour

        raise KeyError(f"no armour kind {name!r}")

    def created_example(self, title: str) -> CastingDescription:
        """Look up a Player-created Castings example by its title."""
        for example in self.created_examples:
            if example.title == title:
                return example

        raise KeyError(f"no player-created casting example {title!r}")

    def companion(self, class_name: str) -> Companion | None:
        """The companion a class calls, if any."""
        for companion in self.companions:
            if companion.class_name == class_name:
                return companion

        return None

    @property
    def background_skills(self) -> list[str]:
        """Every background skill, in the table's order."""
        found: list[str] = []
        for background in self.backgrounds:
            found += [s for s in background.skills if s not in found]

        return found

    @model_validator(mode="after")
    def _check_schema_version(self) -> DataSet:
        """Refuse data written for a different schema version."""
        if self.schema_version != DATA_SCHEMA_VERSION:
            raise ValueError(
                f"data schema version {self.schema_version} is not supported "
                f"(this app reads version {DATA_SCHEMA_VERSION})"
            )

        return self

    @model_validator(mode="after")
    def _check_casting_references(self) -> DataSet:
        """Casting list names are unique, and every list named elsewhere exists."""
        names = [c.name for c in self.castings]
        duplicates = {n for n in names if names.count(n) > 1}
        if duplicates:
            raise ValueError(f"duplicate casting lists: {sorted(duplicates)}")

        for casting_list in self.castings:
            for parent in casting_list.extends:
                if parent not in names:
                    raise ValueError(f"{casting_list.name} extends unknown {parent!r}")

        for sect in self.nature_sects:
            if sect not in names:
                raise ValueError(f"unknown Nature sect list {sect!r}")

        return self

    @model_validator(mode="after")
    def _check_guild_references(self) -> DataSet:
        """Guild names are unique, and every guild's group exists."""
        names = [g.name for g in self.guilds]
        duplicates = {n for n in names if names.count(n) > 1}
        if duplicates:
            raise ValueError(f"duplicate guilds: {sorted(duplicates)}")

        groups = {g.name for g in self.guild_groups}
        for guild in self.guilds:
            if guild.group is not None and guild.group not in groups:
                raise ValueError(f"{guild.name} is in unknown group {guild.group!r}")

        return self

    def race(self, name: str) -> Race:
        """Look up a race by name."""
        for race in self.races:
            if race.name == name:
                return race

        raise KeyError(f"no race {name!r}")

    def casting_list(self, name: str) -> CastingList:
        """Look up a casting list by name."""
        for casting_list in self.castings:
            if casting_list.name == name:
                return casting_list

        raise KeyError(f"no casting list {name!r}")

    def guild(self, name: str) -> Guild:
        """Look up a guild by name."""
        for guild in self.guilds:
            if guild.name == name:
                return guild

        raise KeyError(f"no guild {name!r}")

    def guild_group(self, name: str) -> GuildGroup:
        """Look up a guild group by name."""
        for group in self.guild_groups:
            if group.name == name:
                return group

        raise KeyError(f"no guild group {name!r}")

    def miracle_lists(self) -> list[CastingList]:
        """Every non-guild list of miracles (Paths and Sects)."""
        return [
            c
            for c in self.castings
            if c.casting_kind is CastingKind.MIRACLE
            and c.list_kind is not CastingListKind.GUILD
        ]
