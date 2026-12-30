"""A complete, versioned set of rules data: races, casting lists and guilds."""

from __future__ import annotations

from datetime import date

from pydantic import model_validator

from .backgrounds import Background
from .castings import (
    Availability,
    CastingDescription,
    CastingKind,
    CastingList,
    CastingListKind,
    Downcasting,
    RankToLearn,
)
from .companions import Companion
from .equipment import ArmourKind, QualityBonuses, WeaponKind
from .frozen import FrozenModel
from .guilds import Guild, GuildGroup, GuildKind
from .hero_abilities import HeroAbilityExample
from .lookup import named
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


class DataSet(FrozenModel):
    """A complete, versioned set of rules data."""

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
        return named(self.backgrounds, name, "background", lambda x: x.name)

    def weapon(self, name: str) -> WeaponKind:
        """Look up a weapon kind by name ("1H Sword")."""
        return named(self.weapons, name, "weapon kind", lambda x: x.name)

    def armour(self, name: str) -> ArmourKind:
        """Look up an armour kind by name ("Chain")."""
        return named(self.armours, name, "armour kind", lambda x: x.name)

    def created_example(self, title: str) -> CastingDescription:
        """Look up a Player-created Castings example by its title."""
        return named(
            self.created_examples,
            title,
            "player-created casting example",
            lambda x: x.title,
        )

    def adept_ability(self, adept: str, name: str) -> AdeptAbility | None:
        """An Adept skill's ability by name (e.g. Weapon Adept's Swift), if it has
        it."""
        return next(
            (a for a in self.adept_abilities if a.adept == adept and a.name == name),
            None,
        )

    def companion(self, class_name: str) -> Companion | None:
        """The companion a class calls, if any."""
        return next((c for c in self.companions if c.class_name == class_name), None)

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
        return named(self.races, name, "race", lambda x: x.name)

    def casting_list(self, name: str) -> CastingList:
        """Look up a casting list by name."""
        return named(self.castings, name, "casting list", lambda x: x.name)

    def guild(self, name: str) -> Guild:
        """Look up a guild by name."""
        return named(self.guilds, name, "guild", lambda x: x.name)

    def player_guilds(self) -> list[Guild]:
        """The guilds a player character may join (not OutKingdom class sections,
        and not those for monsters only)."""
        return [
            g
            for g in self.guilds
            if g.kind is GuildKind.GUILD and g.availability is Availability.PLAYER
        ]

    def guild_group(self, name: str) -> GuildGroup:
        """Look up a guild group by name."""
        return named(self.guild_groups, name, "guild group", lambda x: x.name)

    def miracle_lists(self) -> list[CastingList]:
        """Every non-guild list of miracles (Paths and Sects)."""
        return [
            c
            for c in self.castings
            if c.casting_kind is CastingKind.MIRACLE
            and c.list_kind is not CastingListKind.GUILD
        ]
