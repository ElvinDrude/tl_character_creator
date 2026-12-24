"""A character's state part-way through its timeline, and the findings on events."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from ..engine import (
    CastingPurchase,
    GuildMembership,
    PricingContext,
    Purchase,
    Severity,
    SkillPurchase,
    StatPurchase,
)
from ..rules.names import skill_base_name
from ..rules.paths import NATURE, principles
from .events import FreeSource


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


def block(
    check: CharacterCheck, message: str, source: str | None = None
) -> EventFinding:
    """A hard-rule finding."""
    return EventFinding(
        check=check, severity=Severity.BLOCK, message=message, source=source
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
    """Lost through a Path change: kept in the record, but no longer owned."""


@dataclass
class Membership:
    """The character's current guild."""

    guild: str
    joined_at_rank: int
    subtype: str | None = None
    choices: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    reductions: dict[str, int] = field(default_factory=dict[str, int])
    """Order surcharge reductions taken in this guild (Circle / Druids), by list."""


@dataclass(frozen=True)
class FormerGuild:
    """A guild the character left, as it stood then: its kept bonuses stay at their
    value on leaving (user ruling)."""

    guild: str
    subtype: str | None
    choices: dict[str, list[str]]
    guild_rank: int
    rank: int

    def membership(self) -> GuildMembership:
        """The membership as it was on leaving."""
        return GuildMembership(
            guild=self.guild,
            guild_rank=self.guild_rank,
            subtype=self.subtype,
            choices=self.choices,
        )


@dataclass
class CharacterState:
    """The character after some events (mutated by the replay)."""

    race: str
    classes: list[str]
    background: str | None = None
    path: str | None = None
    cp_total: int = 0
    """CP that count towards Rank."""
    cp_bonus: int = 0
    """Extra CP to spend that don't count towards Rank."""
    cp_spent: int = 0
    mp_spent: int = 0
    guild: Membership | None = None
    former_guilds: list[FormerGuild] = field(default_factory=list[FormerGuild])
    titles: list[str] = field(default_factory=list[str])
    """Guild group ranks gained (a Defender's Corporal, ...); kept when changing
    Defender branch."""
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
            casting_order=self.casting_order(),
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
                guild_rank=self.guild_rank or 1,
                rank=self.rank,
            )
        )
        self.guild = None

    def owns(self, wanted: Purchase) -> bool:
        """Whether the character has this purchase (or, for a skill, that step / level
        of it, whatever was given in brackets)."""
        for owned in self.owned:
            if owned.lost:
                continue
            have = owned.purchase
            if isinstance(wanted, CastingPurchase) and isinstance(
                have, CastingPurchase
            ):
                if (have.casting_list, have.entry) == (
                    wanted.casting_list,
                    wanted.entry,
                ):
                    return True
            if isinstance(wanted, SkillPurchase) and isinstance(have, SkillPurchase):
                same = skill_base_name(have.skill) == skill_base_name(wanted.skill)
                if (
                    same
                    and have.level == wanted.level
                    and wanted.casting_list in (None, have.casting_list)
                    and wanted.weapon_chain in (None, have.weapon_chain)
                ):
                    return True
        return False

    def stat_points(self, stat: str, *, bought_only: bool = True) -> int:
        """Points of a threshold stat owned (only those bought with CP, by default:
        they're what counts towards the threshold)."""
        return sum(
            1
            for o in self.owned
            if isinstance(o.purchase, StatPurchase)
            and o.purchase.stat == stat
            and not (bought_only and o.free)
        )


def purchase_name(purchase: Purchase) -> str:
    """A short readable name for a purchase."""
    if isinstance(purchase, CastingPurchase):
        return purchase.entry
    if isinstance(purchase, SkillPurchase):
        where = f" ({purchase.casting_list})" if purchase.casting_list else ""
        level = f" {purchase.level}" if purchase.level else ""
        return f"{skill_base_name(purchase.skill)}{where}{level}"
    if isinstance(purchase, StatPurchase):
        return f"{purchase.stat.value} point"
    return purchase.skill
