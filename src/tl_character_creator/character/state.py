"""A character's state part-way through its timeline, and the findings on events."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from ..engine import (
    CastingPurchase,
    ChoiceValue,
    CombinedPurchase,
    CreatedCasting,
    GuildMembership,
    PricingContext,
    Purchase,
    Severity,
    SkillPurchase,
    StatPurchase,
)
from ..engine.details import describe, identity
from ..rules.names import skill_base_name
from ..rules.paths import NATURE, principles
from .events import FreeSource
from .inventory import Item


class CharacterCheck(StrEnum):
    """Checks made by the timeline (the engine's own are `engine.Check`)."""

    PREREQUISITE = "prerequisite"
    NOT_ENOUGH_CP = "not_enough_cp"
    OPPOSING_SCHOOL = "opposing_school"
    NOT_YOUR_PATH = "not_your_path"
    NOT_PURCHASABLE = "not_purchasable"
    GUILD = "guild"
    """Joining while in a guild, leaving or choosing with none, an invalid choice or
    rank."""
    MEMBERSHIP = "membership"
    """The guild's race or Path requirement isn't met."""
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
    CONDITION = "condition"
    """A cheaper guild price with a condition: offered, or charged once confirmed."""
    TITLE = "title"
    """A name taken in a title that takes none, or before its Guild Rank."""
    PATH_RESTRICTION = "path_restriction"
    """A skill the character's Path bars (Lethal Strike for Life), or a Path barred by
    a skill the character has."""


class EventFinding(BaseModel):
    """A block, warning or note on one event."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    check: str
    """An `engine.Check` or `CharacterCheck` value."""
    severity: Severity
    message: str
    source: str | None = None
    approved: bool = False
    """A warning approved on the event."""
    wanted: Purchase | None = None
    """For a missing prerequisite: the purchase that would provide it (the planner adds
    it)."""


@dataclass(frozen=True)
class Missing:
    """Something a purchase needs first: its name, and the purchase that would provide
    it (None when no single purchase does, e.g. "Expertise in two armour skills")."""

    name: str
    purchase: Purchase | None = None


def unowned(state: CharacterState, purchase: Purchase) -> list[Missing]:
    """The purchase as a missing prerequisite, unless the character owns it."""
    if state.owns(purchase):
        return []

    return [Missing(purchase_name(purchase), purchase)]


def block(
    check: CharacterCheck,
    message: str,
    source: str | None = None,
    wanted: Purchase | None = None,
) -> EventFinding:
    """A hard-rule finding."""
    return EventFinding(
        check=check,
        severity=Severity.BLOCK,
        message=message,
        source=source,
        wanted=wanted,
    )


def warning(
    check: CharacterCheck, message: str, source: str | None = None
) -> EventFinding:
    """A finding that can be approved."""
    return EventFinding(
        check=check, severity=Severity.WARNING, message=message, source=source
    )


def note(check: CharacterCheck, message: str) -> EventFinding:
    """A finding that is only shown."""
    return EventFinding(check=check, severity=Severity.NOTE, message=message)


@dataclass
class Owned:
    """A purchase the character has."""

    purchase: Purchase
    cost: int
    index: int
    """The event that bought it."""
    free: FreeSource | None = None
    """Where it came from, if it was free."""
    entitlement: str | None = None
    """For a guild's free skill: the bonus (and effect) it was granted under."""
    guild_rank: int | None = None
    """The character's Guild Rank when it was gained (None: not in a guild)."""
    lost: bool = False
    """Lost through a Path change, or removed: kept in the record, but no longer
    owned."""
    removed: str | None = None
    """Why it was removed (`RemovePurchases`), if it was."""


@dataclass
class Membership:
    """The character's current guild."""

    guild: str
    joined_at_rank: int
    subtype: str | None = None
    choices: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    values: dict[str, list[ChoiceValue]] = field(
        default_factory=dict[str, list[ChoiceValue]]
    )
    """The values picks named, by choice id (`GuildMembership.values`)."""
    reductions: dict[str, int] = field(default_factory=dict[str, int])
    """Order surcharge reductions taken in this guild (Circle / Druids), by list."""
    title_name: str | None = None
    """The name taken in the guild title ("Oak" for Oak Druid; `NameTitle`)."""


@dataclass(frozen=True)
class FormerGuild:
    """A guild the character left, as it stood then: its kept bonuses stay at their
    value on leaving (user ruling)."""

    guild: str
    subtype: str | None
    choices: dict[str, list[str]]
    values: dict[str, list[ChoiceValue]]
    guild_rank: int
    rank: int

    def membership(self) -> GuildMembership:
        """The membership as it was on leaving."""
        return GuildMembership(
            guild=self.guild,
            guild_rank=self.guild_rank,
            subtype=self.subtype,
            choices=self.choices,
            values=self.values,
        )


@dataclass
class GroupRanks:
    """A character's guild group ranks (Defender NCO / officer titles).

    Each track's bonuses come from one title on it ("the first they receive",
    Defenders page). A track whose bonuses started after another track's lags one
    title, for good: Kelvor, a Sergeant, becomes a Lieutenant and gains nothing; as a
    Captain he gains the Lieutenant's bonuses, as an Overcaptain the Captain's, and he
    keeps the Sergeant's alongside (user rulings).
    """

    gained: list[str] = field(default_factory=list[str])
    """Every title gained, in order."""
    held: dict[str | None, str] = field(default_factory=dict[str | None, str])
    """Track -> the title held on it now."""
    bonus: dict[str | None, str] = field(default_factory=dict[str | None, str])
    """Track -> the title whose bonuses are in force on it."""
    lagging: set[str | None] = field(default_factory=set[str | None])
    """Tracks whose bonuses come one title late."""
    pending: dict[str | None, str] = field(default_factory=dict[str | None, str])
    """Lagging track -> the title held whose bonuses arrive with its next promotion."""
    equipment: list[str] = field(default_factory=list[str])
    """Titles whose equipment gift the character has (gifts add up; user ruling)."""
    cp_given: set[str] = field(default_factory=set[str])
    """Titles whose bonus CP have been given (once per title, even after a demotion)."""
    bought_tracks: set[str | None] = field(default_factory=set[str | None])
    """Tracks where a title was bought: every later promotion there must be bought."""
    style_changes: int = 0
    """Times an officer has changed style (Inspire / Self Preservation)."""
    style_steps: int = 0
    """Promotions on the style's track since the last style change."""


@dataclass(frozen=True)
class FavourSpent:
    """Kingdom Favour spent on a boon."""

    index: int
    """The event that spent it."""
    boon: str
    favour: int
    what: str
    """What it bought, in words."""


@dataclass
class HeroAbilityHeld:
    """A Hero Ability the character has."""

    name: str
    tier: int
    """How much Kingdom Favour has been put into it, which decides how strong it
    is: Flexible Fighter bought "For 1 KF" is tier 1, "For 2 KF" tier 2 (with the
    tier 1 effects too). Buying it again ("more potent") adds to it. A Hero Ability
    from a GM or a Spiritual Influence gives the tier it was granted at."""
    parameters: dict[str, str]
    """Its parameters: the known ability's, changed by the character's."""
    text: str | None
    source: str
    """"Kingdom Favour", "granted", or "influence: <name>"."""
    index: int
    """The event it came from."""


@dataclass(frozen=True)
class StatChange:
    """A lasting change to Death Threshold or maximum Life."""

    index: int
    stat: str
    amount: int
    reason: str


@dataclass
class CompanionImprovement:
    """CP transferred to the character's Fetch / Spirit Guide (`ImproveCompanion`)."""

    index: int
    ability: str
    level: int
    """Points bought, the new level, or the new spell slot's level."""
    cost: int
    lost: bool = False
    """Lost with the Fetch when a Witch Doctor changes school: the CP stay spent."""


@dataclass
class InfluenceHeld:
    """A Spiritual Influence the character has (or had: `removed`)."""

    name: str
    casting_list: str
    level: int
    started: date
    ends: date | None
    uses: int | None
    used: int = 0
    removed: bool = False

    def ended(self, today: date) -> bool:
        """Whether it has run out: removed, past its end date, or its uses used."""
        if self.removed:
            return True

        if self.ends is not None and today > self.ends:
            return True

        return self.uses is not None and self.used >= self.uses


@dataclass
class CharacterState:
    """The character after some events (mutated by the replay)."""

    race: str
    classes: list[str]
    inventory: list[Item] = field(default_factory=list[Item])
    """What the character owns now (from the character, not the timeline)."""
    background: str | None = None
    path: str | None = None
    cp_total: int = 0
    """CP that count towards Rank."""
    cp_bonus: int = 0
    """Extra CP to spend that don't count towards Rank."""
    cp_spent: int = 0
    mp_spent: int = 0
    earned_cp: bool = False
    """Whether the character has earned CP (`EarnCP`): before that, a guild may be
    joined as a starting character (R140)."""
    guild: Membership | None = None
    former_guilds: list[FormerGuild] = field(default_factory=list[FormerGuild])
    ranks: GroupRanks = field(default_factory=GroupRanks)
    """Guild group ranks (a Defender's Corporal, ...); kept when changing Defender
    branch."""
    group_choices: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    """Choices declared by a guild group (a Defender officer's Inspire or Self
    Preservation), by choice id."""
    owned: list[Owned] = field(default_factory=list[Owned])
    schools: list[list[str]] = field(default_factory=list[list[str]])
    """School order: each step lists the schools learnt together."""
    closed_schools: set[str] = field(default_factory=set[str])
    sects: list[str] = field(default_factory=list[str])
    path_changes: int = 0
    rebalancing: bool = False
    """After a Path change, until the new Path's Principles are balanced."""
    favour_adjustment: int = 0
    """Kingdom Favour given or withheld beyond the default (`AdjustFavour`)."""
    favour_spent: list[FavourSpent] = field(default_factory=list["FavourSpent"])
    threshold_bonus: dict[str, int] = field(default_factory=dict[str, int])
    """Threshold stat -> extra threshold from Kingdom Favour (`PricingContext`)."""
    tuition: list[ChoiceValue] = field(default_factory=list[ChoiceValue])
    """What Kingdom Favour's Special Tuition has opened (`PricingContext`)."""
    created_castings: list[CreatedCasting] = field(default_factory=list[CreatedCasting])
    """Player-created castings researched or taught (`PricingContext`)."""
    hero_abilities: list[HeroAbilityHeld] = field(
        default_factory=list["HeroAbilityHeld"]
    )
    influences: list[InfluenceHeld] = field(default_factory=list["InfluenceHeld"])
    stat_changes: list[StatChange] = field(default_factory=list["StatChange"])
    companion: list[CompanionImprovement] = field(
        default_factory=list["CompanionImprovement"]
    )

    @property
    def rank(self) -> int:
        """Character Rank: total CP / 10, rounded down."""
        return self.cp_total // 10

    @property
    def cp_available(self) -> int:
        """CP left to spend (bonus CP included)."""
        return self.cp_total + self.cp_bonus - self.cp_spent

    @property
    def guild_rank(self) -> int | None:
        """Guild Rank in the current guild: Rank since joining, at least 1."""
        if self.guild is None:
            return None

        return max(1, self.rank - self.guild.joined_at_rank)

    def casting_order(self) -> dict[str, int]:
        """List name -> order surcharge, from the schools, Path and Sects."""
        order = {
            name: surcharge
            for surcharge, step in enumerate(self.schools)
            for name in step
        }
        order.update({name: surcharge for surcharge, name in enumerate(self.sects)})
        if self.path is not None and self.path != NATURE:
            order[self.path] = 0
            for principle in principles(self.path):
                order.setdefault(principle, 1)

        if self.guild is not None:  # reductions apply only while in the guild
            for name, taken in self.guild.reductions.items():
                if name in order:
                    order[name] = max(0, order[name] - taken)

        return order

    def membership(self) -> GuildMembership | None:
        """The current guild as the engine sees it."""
        if self.guild is None:
            return None

        return GuildMembership(
            guild=self.guild.guild,
            guild_rank=self.guild_rank or 1,
            subtype=self.guild.subtype,
            choices=self.guild.choices,
            values=self.guild.values,
        )

    def context(self) -> PricingContext:
        """The engine context for the next purchase."""
        return PricingContext(
            race=self.race,
            classes=self.classes,
            rank=self.rank,
            cp_spent=self.cp_spent,
            guild=self.membership(),
            path_changes=self.path_changes,
            threshold_bonus=dict(self.threshold_bonus),
            tuition=list(self.tuition),
            casting_order=self.casting_order(),
            created_castings=list(self.created_castings),
        )

    def leave_guild(self) -> None:
        """Leave the current guild, remembering it as it stood."""
        if self.guild is None:
            return

        self.former_guilds.append(
            FormerGuild(
                guild=self.guild.guild,
                subtype=self.guild.subtype,
                choices={k: list(v) for k, v in self.guild.choices.items()},
                values={k: list(v) for k, v in self.guild.values.items()},
                guild_rank=self.guild_rank or 1,
                rank=self.rank,
            )
        )
        self.guild = None

    def held(self) -> list[Owned]:
        """The purchases the character still has: every one owned, less those lost
        through a Path change or removed."""
        return [o for o in self.owned if not o.lost]

    def owns(self, wanted: Purchase) -> bool:
        """Whether the character has this purchase (or, for a skill, that step / level
        of it, whatever was given in brackets)."""
        return self.find_owned(wanted) is not None

    def find_owned(self, wanted: Purchase) -> Owned | None:
        """The record of an owned purchase matching `wanted` (see `owns`)."""
        return next(iter(self.all_owned(wanted)), None)

    def all_owned(self, wanted: Purchase) -> list[Owned]:
        """Every owned purchase matching `wanted`: the same row and level (or
        casting and instance), and whatever list or detail `wanted` gives (an Adept
        bought three times matches three times)."""
        return [o for o in self.held() if matches(wanted, o.purchase)]

    def stat_points(self, stat: str, *, bought_only: bool = True) -> int:
        """Points of a threshold stat owned (only those bought with CP, by default:
        they're what counts towards the threshold)."""
        return sum(
            1
            for o in self.held()
            if isinstance(o.purchase, StatPurchase)
            and o.purchase.stat == stat
            and not (bought_only and o.free)
        )


def matches(wanted: Purchase, have: Purchase) -> bool:
    """Whether an owned purchase is the one wanted: the same casting and instance;
    the same skill row and level with the list and detail `wanted` gives (none:
    any); a point of the same stat; or the same combined skill with matching parts,
    in any order."""
    if isinstance(wanted, CastingPurchase) and isinstance(have, CastingPurchase):
        return (have.casting_list, have.entry, have.instance) == (
            wanted.casting_list,
            wanted.entry,
            wanted.instance,
        )

    if isinstance(wanted, SkillPurchase) and isinstance(have, SkillPurchase):
        return (
            skill_base_name(have.skill) == skill_base_name(wanted.skill)
            and have.level == wanted.level
            and wanted.casting_list in (None, have.casting_list)
            and (
                wanted.detail is None
                or identity(wanted.detail) == identity(have.detail)
            )
        )

    if isinstance(wanted, StatPurchase) and isinstance(have, StatPurchase):
        return wanted.stat == have.stat

    if isinstance(wanted, CombinedPurchase) and isinstance(have, CombinedPurchase):
        return skill_base_name(wanted.skill) == skill_base_name(
            have.skill
        ) and _parts_match(wanted.parts, have.parts)

    return False


def _parts_match(wanted: Sequence[Purchase], have: Sequence[Purchase]) -> bool:
    """Whether each wanted part matches a different owned part, in any order."""
    if len(wanted) != len(have):
        return False

    unused = list(have)
    for part in wanted:
        found = next((h for h in unused if matches(part, h)), None)
        if found is None:
            return False

        unused.remove(found)

    return True


def purchase_name(purchase: Purchase) -> str:
    """A short readable name for a purchase, with its detail or instance."""
    if isinstance(purchase, CastingPurchase):
        instance = f" (instance {purchase.instance})" if purchase.instance > 1 else ""
        return f"{purchase.entry}{instance}"

    if isinstance(purchase, SkillPurchase):
        where = f" ({purchase.casting_list})" if purchase.casting_list else ""
        level = f" {purchase.level}" if purchase.level else ""
        detail = f" ({describe(purchase.detail)})" if purchase.detail else ""
        return f"{skill_base_name(purchase.skill)}{where}{level}{detail}"

    if isinstance(purchase, StatPurchase):
        return f"{purchase.stat.value} point"

    return purchase.skill
