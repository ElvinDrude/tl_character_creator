"""A character's state part-way through its timeline, and the findings on events."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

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
from ..rules.characters import rank_of
from ..rules.companions import CompanionAbility
from ..rules.frozen import FrozenModel
from ..rules.names import skill_base_name
from ..rules.paths import (
    casting_order,
)
from ..rules.stats import ThresholdStat
from .events import (
    ChangeReason,
    FreeSource,
    GuildJoining,
    HeroAbility,
    Influence,
    LastingStat,
    RemovalReason,
)
from .findings import CharacterCheck
from .inventory import Item


class EventFinding(FrozenModel):
    """A block, warning or note on one event."""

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


def overspent(state: CharacterState) -> list[EventFinding]:
    """A warning if the character has spent more CP than they have."""
    if state.cp_available >= 0:
        return []

    return [
        warning(CharacterCheck.NOT_ENOUGH_CP, f"{-state.cp_available} CP overspent")
    ]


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


class HeroSource(StrEnum):
    """Where a Hero Ability came from."""

    KINGDOM_FAVOUR = "Kingdom Favour"
    """Bought with Kingdom Favour: buying it again adds to it."""
    GRANTED = "granted"
    """Given by a GM (`GainHeroAbility`)."""
    INFLUENCE = "influence"
    """With a Spiritual Influence: lost when it's removed."""


class FreeOrigin(StrEnum):
    """Where an owned free purchase came from: a `GrantFree` event's source, or one
    the replay grants itself."""

    GUILD = FreeSource.GUILD.value
    BACKGROUND = FreeSource.BACKGROUND.value
    OTHER = FreeSource.OTHER.value
    RACE = "race"
    """A skill the race's table gives free for the character's classes (Recognise
    Creature Proficiency): every character has it from creation (R8's rule, Skills
    page)."""
    KINGDOM_FAVOUR = "kingdom_favour"
    """Bought with Kingdom Favour (an Adept Skill, a Background Apprenticeship): not
    counted against any limit."""


@dataclass
class Owned:
    """A purchase the character has."""

    purchase: Purchase
    cost: int
    index: int
    """The event that bought it."""
    free: FreeOrigin | None = None
    """Where it came from, if it was free."""
    entitlement: str | None = None
    """For a guild's free skill: the bonus (and effect) it was granted under."""
    guild_rank: int | None = None
    """The character's Guild Rank when it was gained (None: not in a guild)."""
    lost: bool = False
    """Lost through a Path change, or removed: kept in the record, but no longer
    owned."""
    removed: RemovalReason | None = None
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
    reductions_taken: dict[int, int] = field(default_factory=dict[int, int])
    """The reductions taken, by the Guild Rank each counts as (one per `every`; one
    not taken when due lapses): the index of the event that took it."""
    title_name: str | None = None
    """The name taken in the guild title ("Oak" for Oak Druid; `NameTitle`)."""

    @classmethod
    def joining(
        cls,
        joins: GuildJoining,
        joined_at_rank: int,
        choices: dict[str, list[str]] | None = None,
    ) -> Membership:
        """Membership of a guild just joined (at creation, rank 0), with its choices
        (those given, unless `choices` says otherwise, e.g. with the choices made on
        first joining kept)."""
        picks = joins.choices if choices is None else choices
        return cls(
            guild=joins.guild,
            joined_at_rank=joined_at_rank,
            subtype=joins.subtype,
            choices={k: list(v) for k, v in picks.items()},
        )

    def priced(self, guild_rank: int) -> GuildMembership:
        """The membership as the cost engine sees it, at a Guild Rank (a copy: later
        changes to this one don't change it)."""
        return GuildMembership(
            guild=self.guild,
            guild_rank=guild_rank,
            subtype=self.subtype,
            choices=self.choices,
            values=self.values,
        )


@dataclass(frozen=True)
class FormerGuild:
    """A guild the character left, as it stood then: its kept bonuses stay at their
    value on leaving (user ruling)."""

    membership: GuildMembership
    """The membership on leaving (its Guild Rank then)."""
    rank: int
    """The character's Rank on leaving."""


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
    cp_bonus: int = 0
    """The bonus CP the titles have given (part of the character's `cp_bonus`)."""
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

    ability: HeroAbility
    """The ability, with the Favour put into it all told (`tier`) and its parameters:
    the known ability's, changed by the character's."""
    source: HeroSource
    index: int
    """The event it came from."""
    influence: str | None = None
    """The Spiritual Influence it comes with (`HeroSource.INFLUENCE`)."""

    def source_label(self) -> str:
        """Where it came from, as shown: "Kingdom Favour", "granted", "influence:
        <name>"."""
        if self.source is HeroSource.INFLUENCE:
            return f"{self.source}: {self.influence}"

        return self.source


@dataclass(frozen=True)
class StatChange:
    """A lasting change to Death Threshold or maximum Life."""

    index: int
    stat: LastingStat
    amount: int
    reason: ChangeReason


@dataclass
class ServantLot:
    """Summon Undead Servant levels paid in Death Threshold and bought at once (one
    after another on the timeline: R254): the Life they've needed so far, and the
    Death Threshold paid for it."""

    last: int
    """The event of the lot's last level (the next event joins it, or ends it)."""
    life: int
    thresholds: int


@dataclass
class CompanionImprovement:
    """CP transferred to the character's Fetch / Spirit Guide (`ImproveCompanion`)."""

    index: int
    ability: CompanionAbility
    level: int
    """Points bought, the new level, or the new spell slot's level."""
    cost: int
    lost: bool = False
    """Lost with the Fetch when a Witch Doctor changes school: the CP stay spent."""


@dataclass
class InfluenceHeld:
    """A Spiritual Influence the character has (or had: `removed`)."""

    influence: Influence
    used: int = 0
    removed: bool = False

    def ended(self, today: date) -> bool:
        """Whether it has run out: removed, past its end date, or its uses used."""
        if self.removed:
            return True

        ends, uses = self.influence.ends, self.influence.uses
        if ends is not None and today > ends:
            return True

        return uses is not None and self.used >= uses


@dataclass
class CharacterState:
    """The character after some events (mutated by the replay)."""

    race: str
    classes: list[str]
    inventory: list[Item] = field(default_factory=list[Item])
    """What the character owns now (from the character, not the timeline), leaving
    out items of a kind the rules don't have."""
    unknown_items: list[str] = field(default_factory=list[str])
    """The items left out, as problems: e.g. "Dagger: no weapon kind 'Dagger'"."""
    inventory_places: list[int] = field(default_factory=list[int])
    """Each item kept's place in the saved inventory (the items after one left out
    are one further on there)."""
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
    threshold_bonus: dict[ThresholdStat, int] = field(
        default_factory=dict[ThresholdStat, int]
    )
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
    servant_lot: ServantLot | None = None
    """The Summon Undead Servant levels last paid in Death Threshold together
    (R254)."""
    companion: list[CompanionImprovement] = field(
        default_factory=list["CompanionImprovement"]
    )

    @property
    def rank(self) -> int:
        """Character Rank: total CP / 10, rounded down."""
        return rank_of(self.cp_total)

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
        order = casting_order(self.schools, [[s] for s in self.sects], self.path)

        if self.guild is not None:  # reductions apply only while in the guild
            for name, taken in self.guild.reductions.items():
                if name in order:
                    order[name] = max(0, order[name] - taken)

        return order

    def membership(self) -> GuildMembership | None:
        """The current guild as the engine sees it."""
        if self.guild is None:
            return None

        return self.guild.priced(self.guild_rank or 1)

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

        membership = self.guild.priced(self.guild_rank or 1)
        self.former_guilds.append(FormerGuild(membership, self.rank))
        self.guild = None

    def held(self) -> list[Owned]:
        """The purchases the character still has: every one owned, less those lost
        through a Path change or removed."""
        return [o for o in self.owned if not o.lost]

    def skills(
        self, names: Collection[str] | None = None, casting_list: str | None = None
    ) -> list[SkillPurchase]:
        """The skill purchases the character still has, of these rows (by base name;
        every skill if None), and for this list if given (e.g. Magic Ritual for
        Fire)."""
        return [
            o.purchase
            for o in self.held()
            if isinstance(o.purchase, SkillPurchase)
            and (names is None or skill_base_name(o.purchase.skill) in names)
            and (casting_list is None or o.purchase.casting_list == casting_list)
        ]

    def castings(self) -> list[CastingPurchase]:
        """The spells and miracles (and created castings) the character still has,
        in the order bought."""
        return [
            o.purchase for o in self.held() if isinstance(o.purchase, CastingPurchase)
        ]

    def highest_level(self, skill: str, casting_list: str | None = None) -> int | None:
        """The highest level held of a skill bought by level (for this list if given,
        e.g. Magic Ritual for Fire), if any."""
        return max(
            (p.level for p in self.skills([skill], casting_list)),
            default=None,
        )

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

    def stat_points(self, stat: ThresholdStat, *, bought_only: bool = True) -> int:
        """Points of a threshold stat owned (only those bought with CP, by default:
        they're what counts towards the threshold)."""
        return sum(
            1
            for o in self.held()
            if isinstance(o.purchase, StatPurchase)
            and o.purchase.stat is stat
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
