"""The checks the timeline makes on events, apart from the cost engine's
(`engine.Check`): what a finding is about, and what a saved approval names."""

from __future__ import annotations

from enum import StrEnum


class CharacterCheck(StrEnum):
    """Checks made by the timeline (the engine's own are `engine.Check`)."""

    PREREQUISITE = "prerequisite"
    NOT_ENOUGH_CP = "not_enough_cp"
    OPPOSING_SCHOOL = "opposing_school"
    NOT_YOUR_PATH = "not_your_path"
    NOT_PURCHASABLE = "not_purchasable"
    UNKNOWN_NAME = "unknown_name"
    """An event naming a skill, casting or list the rules don't have (a typo in a
    saved file), or not naming a list it needs: nothing is added."""
    GUILD = "guild"
    """Joining while in a guild, leaving or choosing with none, an invalid choice or
    rank."""
    MEMBERSHIP = "membership"
    """The guild's race or Path requirement isn't met."""
    GLADIATOR_POINTS = "gladiator_points"
    """A Gladiator's Daily Power Armour costs more Gladiator Points than they have
    (R232)."""
    SCHOOL_BALANCE = "school_balance"
    PRINCIPLE_ALTERNATION = "principle_alternation"
    FREE_SKILL = "free_skill"
    """A free skill the character isn't entitled to."""
    MP_LEFT_OVER = "mp_left_over"
    RANK_DUE = "rank_due"
    """A guild rank gained before the Guild Rank it's usually gained at."""
    PATH = "path"
    """An unknown Path to change to."""
    PATH_BALANCE = "path_balance"
    """After a Path change, new CP not spent on balancing the new Principles."""
    SURCHARGE_REDUCTION = "surcharge_reduction"
    RANK_REQUEST = "rank_request"
    """A guild group promotion that must be requested from the Character Ref."""
    FAVOUR = "favour"
    """Kingdom Favour overspent, or a boon that doesn't fit its rules."""
    HERO_ABILITY = "hero_ability"
    """A Hero Ability that isn't a known one (text only), or its refunds."""
    INFLUENCE = "influence"
    """A Spiritual Influence missing, used up, or already held."""
    BACKGROUND = "background"
    """An unknown background, or changing it once chosen."""
    STAT_CHANGE = "stat_change"
    """Death Threshold at 0, or raised above the race's maximum."""
    REMOVAL = "removal"
    """Removed purchases: not owned, over the Rebirth limit, or needed by others."""
    BOUGHT_RANK = "bought_rank"
    """A promotion that should have been bought (after a bought commission)."""
    DETAIL = "detail"
    """A purchase's detail is missing, of the wrong kind, or doesn't fit its row."""
    DUPLICATE = "duplicate"
    """A purchase owned already, or more of a row than allowed."""
    COMPANION = "companion"
    """A Fetch / Spirit Guide improvement before it's called, by a class without one,
    or that doesn't fit its table."""
    SCHOOL = "school"
    """A Witch Doctor's Magic Ritual or Enchant Item outside their one school, or a
    school change that doesn't fit."""
    PRIMARY_ONLY = "primary_only"
    """A Form learnt when its School / Sect isn't the character's primary one."""
    JOINING = "joining"
    """A later join that needs Ranks with no guild or a proof test (the Character Ref
    decides)."""
    LEAVING = "leaving"
    """Leaving a guild that can't be left (Bladesingers: "by permanent death")."""
    CREATED_CASTING = "created_casting"
    """A player-created casting researched without the ritual level for it, already
    known, following one that isn't known, or learnt as an instant cast above level
    10."""
    REFINED = "refined"
    """A player-created casting learnt as an instant cast: approve once it has been
    refined (R149)."""
    RULES_CHANGE = "rules_change"
    """A purchase naming something a rules change renamed (replayed as the new name)
    or removed (refunded, for the player to edit)."""
    ADJUSTMENT = "adjustment"
    """A CP adjustment that can't be applied (towards Rank, it took CP earned below
    0)."""
    CONDITION = "condition"
    """A cheaper guild price with a condition: offered, or charged once confirmed."""
    TITLE = "title"
    """A name taken in a title that takes none, or before its Guild Rank."""
    PATH_RESTRICTION = "path_restriction"
    """A skill the character's Path bars (Lethal Strike for Life), or a Path barred by
    a skill the character has."""
    ARMOUR_QUALITY = "armour_quality"
    """An inventory armour piece whose quality split spends more than its quality
    gives, or lowers the Casting Penalty of armour that isn't metal."""
    EQUIPMENT = "equipment"
    """An inventory item a guild requirement or vow bars, or holding a casting it
    can't (a note when it's barred only in a case the inventory can't tell)."""
    SHIELD = "shield"
    """An inventory shield the character can't use: no Proficiency for its size, or
    too little Strength for its area."""
