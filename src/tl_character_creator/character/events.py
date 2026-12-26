"""A character is a timeline of events (user requirement 1a).

A saved character stores *what* happened and in which order, never the CP paid:
replaying the events re-prices every purchase under the current rules (see `replay`).
Each event is applied in order, so a purchase is priced by the guild, Rank and school
order the character had at that point.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..engine import (
    Check,
    ChoiceValue,
    CreatedCasting,
    FavouredDetail,
    Purchase,
    SkillPurchase,
    ThresholdStat,
)
from ..rules.companions import CompanionAbility
from ..rules.equipment import BodyLocation
from .findings import CharacterCheck
from .inventory import ArmourItem, Item, WeaponItem


class EventType(StrEnum):
    """The kind of an event: the `type` field in saved data.

    Each event class types its field as `Literal[EventType.X]` (one member) rather
    than `EventType`, so that Pydantic can tell the classes apart by it.
    """

    CREATED = "created"
    EARN_CP = "earn_cp"
    SPEND_MP = "spend_mp"
    ADJUSTMENT = "adjustment"
    BUY = "buy"
    GRANT_FREE = "grant_free"
    JOIN_GUILD = "join_guild"
    LEAVE_GUILD = "leave_guild"
    MAKE_CHOICE = "make_choice"
    PROMOTED = "promoted"
    DEMOTED = "demoted"
    REFOCUS = "refocus"
    CHANGE_PATH = "change_path"
    REDUCE_SURCHARGE = "reduce_surcharge"
    SPEND_CP = "spend_cp"
    ADJUST_FAVOUR = "adjust_favour"
    SPEND_FAVOUR = "spend_favour"
    GAIN_HERO_ABILITY = "gain_hero_ability"
    GAIN_INFLUENCE = "gain_influence"
    USE_INFLUENCE = "use_influence"
    REMOVE_INFLUENCE = "remove_influence"
    CHANGE_STAT = "change_stat"
    CHOOSE_BACKGROUND = "choose_background"
    REMOVE_PURCHASES = "remove_purchases"
    IMPROVE_COMPANION = "improve_companion"
    CHANGE_SCHOOL = "change_school"
    NAME_TITLE = "name_title"
    GAIN_CREATED_CASTING = "gain_created_casting"


class _Boon(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class _Event(BaseModel):
    """What every timeline event has: a note, and the warnings approved for it."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    note: str | None = None
    """Why it happened, or anything else worth keeping."""
    approved: list[Check | CharacterCheck] = Field(
        default_factory=list[Check | CharacterCheck]
    )
    """Warnings approved for this event (by the Character Ref, or the player), by
    check name: "request", "not_taught", "not_enough_cp", "free_skill", ..."""


class GuildJoining(BaseModel):
    """A guild joined at creation: the guild, its subtype (a Druid's Sect) and the
    choices made on joining, as a `JoinGuild` names them."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    guild: str
    subtype: str | None = None
    choices: dict[str, list[str]] = Field(default_factory=dict[str, list[str]])


class Created(_Event):
    """The character's creation: always the first event."""

    type: Literal[EventType.CREATED] = EventType.CREATED
    race: str
    classes: list[str] = Field(min_length=1, max_length=2)
    """One class, or the two of a multi-class. Classes can't change later (the
    Changelog removed class changes)."""
    cp: int = Field(default=20, ge=0)
    """Starting CP (normally 20; MP spent at creation are a `SpendMP` event)."""
    background: str | None = None
    path: str | None = None
    """The Path, if chosen at creation. Otherwise it is set by the first miracle bought
    (a Principle's own list, or Nature for a Sect); a non-Principle Path (Justice,
    Freedom, Might, Balance) must be given here."""
    joins: GuildJoining | None = None
    """A guild joined at creation (its Guild Rank is then the character's Rank)."""


class EarnCP(_Event):
    """CP earned (from a game, or awarded): counts towards Rank."""

    type: Literal[EventType.EARN_CP] = EventType.EARN_CP
    cp: int = Field(ge=1)


class SpendMP(_Event):
    """MP converted into CP at the rate for the character's Rank (Characters page)."""

    type: Literal[EventType.SPEND_MP] = EventType.SPEND_MP
    mp: int = Field(ge=1)


class Adjustment(_Event):
    """An off-rules change agreed with the Character Ref, e.g. "+7 Destiny": extra CP
    to spend, which don't count towards Rank unless they say so."""

    type: Literal[EventType.ADJUSTMENT] = EventType.ADJUSTMENT
    cp: int
    counts_for_rank: bool = False


class _Gain(_Event):
    """An event that adds a purchase to the character."""

    purchase: Purchase
    """What was gained. A threshold stat's `bought_before` is worked out on replay."""


class SpendCP(_Event):
    """CP spent on something the app can't price (a skill since removed from the
    rules, ...); say what in `note`. It counts as CP
    spent. (Hero abilities never cost CP: they're bought with Kingdom Favour.)"""

    type: Literal[EventType.SPEND_CP] = EventType.SPEND_CP
    cp: int = Field(ge=0)


class Buy(_Gain):
    """A purchase with CP."""

    type: Literal[EventType.BUY] = EventType.BUY
    cost_override: int | None = None
    """An agreed cost instead of the rules' price (an off-rules adjustment, e.g. "half
    cost Double Strength from Baron's"); say why in `note`."""
    sacrifice_death_threshold: bool = False
    """Summon Undead Servant: pay its Life in Death Threshold instead, "each Death
    Threshold being equivalent to 250 Life Points" (R131)."""
    condition_met: bool = False
    """The player confirms the purchase meets a guild cost reduction's condition the
    app can't check (Temple of Chaos: "spells which destroy objects or cause damage
    directly"): the cheapest such price is charged (R152)."""


class FreeSource(StrEnum):
    """Where a free skill recorded on the timeline (`GrantFree`) comes from, which
    decides how it's checked. Skills the replay itself grants (the race's, Kingdom
    Favour's) aren't recorded so: see `state.FreeOrigin`."""

    GUILD = "guild"
    """A free skill from the guild's bonuses (or an OutKingdom class section's, e.g.
    an Amazon's armour proficiency): it must be one the guild gives, and no more of
    them than it gives."""
    BACKGROUND = "background"
    """A free background skill level: 4 up to Rank 10, then one more every 10 Ranks
    (Backgrounds page). Background levels bought with CP don't count."""
    OTHER = "other"
    """Anything else agreed with the Character Ref (not checked)."""


class GrantFree(_Gain):
    """A skill gained for nothing."""

    type: Literal[EventType.GRANT_FREE] = EventType.GRANT_FREE
    source: FreeSource


class JoinGuild(_Event):
    """Joining a guild (after leaving any other). Guild Rank counts from here."""

    type: Literal[EventType.JOIN_GUILD] = EventType.JOIN_GUILD
    guild: str
    subtype: str | None = None
    choices: dict[str, list[str]] = Field(default_factory=dict[str, list[str]])


class LeaveGuild(_Event):
    """Leaving the current guild. Its cost reductions no longer apply to new
    purchases, whatever their tag (user ruling)."""

    type: Literal[EventType.LEAVE_GUILD] = EventType.LEAVE_GUILD


class MakeChoice(_Event):
    """A guild choice made after joining (e.g. a Druid's animal at Guild Rank 10, or
    each Temple of Freedom half-cost pick). Some choices also name a value (the
    Towers' specialised chain, the skill a Freedom pick halves); some have only a
    value, and no option."""

    type: Literal[EventType.MAKE_CHOICE] = EventType.MAKE_CHOICE
    choice: str
    option: str | None = None
    value: ChoiceValue | None = None


class Promoted(_Event):
    """Gaining a guild group rank (a Defender's Corporal, Sergeant, ...), with its
    bonuses. Ranks are "usually" gained at a Guild Rank, or by appointment, so they
    are recorded rather than awarded automatically (user ruling)."""

    type: Literal[EventType.PROMOTED] = EventType.PROMOTED
    title: str
    bought: bool = False
    """Bought with Groats (a Defender commission): no superior equipment, and every
    later promotion on that track must be bought too."""


class Demoted(_Event):
    """Dropping to a lower title on a guild group's track (Defenders page). Its bonus
    CP aren't given again on a later re-promotion."""

    type: Literal[EventType.DEMOTED] = EventType.DEMOTED
    title: str


class Refocus(_Event):
    """Making a different weapon the Favoured (and Chosen) Weapon (Skills page). No
    CP are paid again (R17); the 3 games without the benefit aren't tracked."""

    type: Literal[EventType.REFOCUS] = EventType.REFOCUS
    old: FavouredDetail
    new: FavouredDetail


class AdjustFavour(_Event):
    """Kingdom Favour given or withheld beyond the default Rank / 20 (650: "This rate
    of gain can vary depending upon the behaviour of the character"); delayed Favour
    is an adjustment too (R133). The note says why."""

    type: Literal[EventType.ADJUST_FAVOUR] = EventType.ADJUST_FAVOUR
    amount: int


class BoonKind(StrEnum):
    """The Kingdom Favour boons (650): the `kind` field in saved data."""

    THRESHOLD_INCREASE = "threshold_increase"
    ADEPT_SKILL = "adept_skill"
    GIFT_OF_WEALTH = "gift_of_wealth"
    SPECIAL_TUITION = "special_tuition"
    TUITION = "tuition"
    BACKGROUND_APPRENTICESHIP = "background_apprenticeship"
    HERO_ABILITY = "hero_ability"
    RESTORATION_OF_THE_SPIRIT = "restoration_of_the_spirit"


class ThresholdIncrease(_Boon):
    """ "Increase their Life Threshold by 9, or their Mana/Standing Threshold by 20",
    for points bought after it; any number of times (R128)."""

    kind: Literal[BoonKind.THRESHOLD_INCREASE] = BoonKind.THRESHOLD_INCREASE
    stat: ThresholdStat


class AdeptSkill(_Boon):
    """ "A Weapon/Spell or Miracle Adept of a level equal to the number of Kingdom
    Favour points they exchange", owned for no CP."""

    kind: Literal[BoonKind.ADEPT_SKILL] = BoonKind.ADEPT_SKILL
    purchase: SkillPurchase


class GiftOfWealth(_Boon):
    """Wealth from the Kingdom's vaults: value of up to 21 groats per Favour, with no
    Rank limit, or requisitioned equipment of the page's table (superior / masterwork
    / legendary), which needs Rank 20 / 60 / 100 for 1 / 2 / 3 Favour (R135)."""

    kind: Literal[BoonKind.GIFT_OF_WEALTH] = BoonKind.GIFT_OF_WEALTH
    item: str
    favour: int = Field(default=1, ge=1)
    equipment: bool = False
    """Requisitioned equipment of the table (Rank limits), not just value."""


class SpecialTuition(_Boon):
    """Access to "1 skill that they would not normally have access to": what it opens
    counts as Advanced Training. The restricted version (Character Ref approval) opens
    a ritual level, one level of a school / Path, one chain to level 10, or three
    castings."""

    kind: Literal[BoonKind.SPECIAL_TUITION] = BoonKind.SPECIAL_TUITION
    opens: list[ChoiceValue] = Field(min_length=1, max_length=3)
    restricted: bool = False


class TuitionKind(StrEnum):
    """Which tuition: the class whose base cost it uses."""

    ARCANE = "arcane"
    """A spell at Mage cost, a miracle at Priest cost (R129); or 10 Mana / Standing."""
    BATTLE = "battle"
    """A weapon, armour or shield skill at Warrior cost; or 6 Life."""
    SCOUTING = "scouting"
    """A knowledge or subterfuge skill at Scout cost."""


class Tuition(_Boon):
    """Arcane / Battle / Scouting Tuition: one purchase (R129), or the stat points
    the page allows, at that class's base cost for the race, with no guild
    reduction. Bought (and paid in CP) as part of the event."""

    kind: Literal[BoonKind.TUITION] = BoonKind.TUITION
    tuition: TuitionKind
    purchases: list[Purchase] = Field(min_length=1)


class BackgroundApprenticeship(_Boon):
    """ "A background skill at the Mastery level at no cost", outside the background
    limit and not restricted to the background's skills."""

    kind: Literal[BoonKind.BACKGROUND_APPRENTICESHIP] = (
        BoonKind.BACKGROUND_APPRENTICESHIP
    )
    skill: str


class HeroAbility(_Boon):
    """A Hero Ability (section 3 of the draft): a known one (`hero_abilities.yaml`)
    with its effects, or any other as text (R130). `parameters` change a known
    one's for a variant ("to: 2H Blunt")."""

    name: str
    tier: int = Field(default=1, ge=1)
    """How much Kingdom Favour has been put into it, which decides how strong it
    is: Flexible Fighter bought "For 1 KF" is tier 1, "For 2 KF" tier 2 (with the
    tier 1 effects too). Buying it again ("more potent") adds to it. A Hero Ability
    from a GM or a Spiritual Influence gives the tier it was granted at."""
    parameters: dict[str, str] = Field(default_factory=dict[str, str])
    text: str | None = None


class HeroAbilityBoon(_Boon):
    """The Hero Ability boon: a new Hero Ability, or more Favour on one held ("make an
    existing Hero Ability more potent"). Restricted: Character Ref approval. It costs
    the ability's `tier` in Favour: the Favour put into it, or added to it."""

    kind: Literal[BoonKind.HERO_ABILITY] = BoonKind.HERO_ABILITY
    ability: HeroAbility


class RestorationOfTheSpirit(_Boon):
    """Remove a Spiritual Influence (restricted: Character Ref approval)."""

    kind: Literal[BoonKind.RESTORATION_OF_THE_SPIRIT] = (
        BoonKind.RESTORATION_OF_THE_SPIRIT
    )
    influence: str


Boon = Annotated[
    ThresholdIncrease
    | AdeptSkill
    | GiftOfWealth
    | SpecialTuition
    | Tuition
    | BackgroundApprenticeship
    | HeroAbilityBoon
    | RestorationOfTheSpirit,
    Field(discriminator="kind"),
]
"""Any Kingdom Favour boon, told apart by `kind`."""


class SpendFavour(_Event):
    """Kingdom Favour spent on a boon (650; every boon costs 1 unless noted)."""

    type: Literal[EventType.SPEND_FAVOUR] = EventType.SPEND_FAVOUR
    boon: Boon


class GainHeroAbility(_Event):
    """A Hero Ability granted by a GM (the Baron's "immediately granted a point of
    Kingdom Favour in the form of his Hero Ability"), not bought with Favour."""

    type: Literal[EventType.GAIN_HERO_ABILITY] = EventType.GAIN_HERO_ABILITY
    ability: HeroAbility


class GainInfluence(_Event):
    """A Spiritual Influence (530: "A name, a path/school and a level"), maybe with a
    Hero Ability. It may last a fixed time, a fixed number of uses, or both (R134):
    `started` is when it began (chosen apart from when it's entered)."""

    type: Literal[EventType.GAIN_INFLUENCE] = EventType.GAIN_INFLUENCE
    name: str
    casting_list: str
    level: int = Field(ge=0)
    started: date
    ends: date | None = None
    uses: int | None = Field(default=None, ge=1)
    hero_ability: HeroAbility | None = None


class UseInfluence(_Event):
    """Uses of a Spiritual Influence that lasts a number of uses."""

    type: Literal[EventType.USE_INFLUENCE] = EventType.USE_INFLUENCE
    name: str
    times: int = Field(default=1, ge=1)


class RemoveInfluence(_Event):
    """A Spiritual Influence removed (by whatever granted it, or dispelled after a
    year and a day: 530); its Hero Ability goes with it."""

    type: Literal[EventType.REMOVE_INFLUENCE] = EventType.REMOVE_INFLUENCE
    name: str


class LastingStat(StrEnum):
    """A statistic that can change for good (draft section 5)."""

    DEATH_THRESHOLD = "death_threshold"
    LIFE = "life"
    """Maximum Life (e.g. sacrificed to the Powers of Death)."""


class ChangeReason(StrEnum):
    """Why a lasting change happened, for the sheet."""

    RESURRECTION = "resurrection"
    """Brought back from the dead: "the character's Death Threshold is permanently
    lowered by 1"."""
    TALISMAN = "talisman"
    """A Talisman or Holy Symbol made after the second (Skills page)."""
    SOUL_RIP = "soul_rip"
    SOUL_STEAL = "soul_steal"
    """Lost to, or gained by, Soul Steal (a gain can't pass the race's maximum)."""
    UNDEAD_SERVANT = "undead_servant"
    """Sacrificed for Summon Undead Servant (taken automatically when bought)."""
    OTHER = "other"


class ChangeStat(_Event):
    """A lasting change to Death Threshold or maximum Life; the note says when and
    how."""

    type: Literal[EventType.CHANGE_STAT] = EventType.CHANGE_STAT
    stat: LastingStat
    amount: int
    reason: ChangeReason


class RemovalReason(StrEnum):
    """Why purchases are removed (`RemovePurchases`)."""

    REBIRTH = "rebirth"
    """Rebirth / True Rebirth: "10 % of a characters points or 1 skill, whichever is
    the greater, subject to Character Ref's approval" (Seasonal)."""
    SCHOOL_CHANGE = "school_change"
    """A Witch Doctor changing school (`ChangeSchool`) loses the old school's Magic
    Ritual and Enchant Item levels (R138)."""
    OTHER = "other"


class RemovePurchases(_Event):
    """Purchases no longer owned: kept on the record, marked removed (like miracles
    lost to a Path change), with what was paid refunded to spend again, or not."""

    type: Literal[EventType.REMOVE_PURCHASES] = EventType.REMOVE_PURCHASES
    purchases: list[Purchase] = Field(min_length=1)
    refund: bool = True
    reason: RemovalReason


class ChooseBackground(_Event):
    """Choosing the character's background later than creation: "A character may
    choose their Background at any time, but it may not be changed once chosen"."""

    type: Literal[EventType.CHOOSE_BACKGROUND] = EventType.CHOOSE_BACKGROUND
    background: str


class ChangePath(_Event):
    """Changing Path (Religion page): every later class-based price is 1 CP more (per
    change), and miracles from Principles the new Path lacks are lost. Until the new
    Path's Principles are balanced, new CP should go on its miracles."""

    type: Literal[EventType.CHANGE_PATH] = EventType.CHANGE_PATH
    path: str


class ReduceSurcharge(_Event):
    """A Circle / Druid reduction of one School's / Sect's order surcharge by 1 (one
    every 15 Guild Ranks; only for lists already learnt; it can't be delayed). It
    applies to later purchases while in the guild."""

    type: Literal[EventType.REDUCE_SURCHARGE] = EventType.REDUCE_SURCHARGE
    casting_list: str


class ImproveCompanion(_Event):
    """CP transferred to a Witch Doctor's Fetch or a Shaman's Spirit Guide (Barbarians
    page), improving one ability. They still count for Rank.

    `level` is the number of points bought (Life Points, Mana, Standing), the new level
    (Dexterity, Willpower, Toughness: "To buy the next level of skill, costs the next
    level"), or the level of a new spell slot (Spells)."""

    type: Literal[EventType.IMPROVE_COMPANION] = EventType.IMPROVE_COMPANION
    ability: CompanionAbility
    level: int = Field(ge=0)


class ChangeSchool(_Event):
    """A Witch Doctor changing school (Barbarians page): "loses their Fetch from their
    previous School (and any CPs spent on it) and gains a basic Fetch for the new
    School", and "loses their ability to cast rituals from the previous School" (its
    Magic Ritual and Enchant Item levels are removed with no refund; R138)."""

    type: Literal[EventType.CHANGE_SCHOOL] = EventType.CHANGE_SCHOOL
    school: str


class GainCreatedCasting(_Event):
    """A player-created spell or miracle, castable as a ritual: researched by the
    character ("must have the appropriate Ritual Magic/Religious Ceremony skill at that
    level (or higher)"; R148) or taught by its creator (R151). Learning it as an
    instant cast is a `Buy` of a `CastingPurchase` naming it."""

    type: Literal[EventType.GAIN_CREATED_CASTING] = EventType.GAIN_CREATED_CASTING
    casting: CreatedCasting
    effect: str | None = None
    """What it does, as the Character Ref agreed it."""
    taught_by: str | None = None
    """Who taught it (None: the character researched it)."""


class NameTitle(_Event):
    """Taking a name of the character's choosing in their guild title (Druids: "Above
    Guild Rank 10, they can choose a particular tree, taking the name of the tree in
    their title (e.g. Oak Druid, Elm Druid)"). Free text (R146)."""

    type: Literal[EventType.NAME_TITLE] = EventType.NAME_TITLE
    name: str


Event = Annotated[
    Created
    | EarnCP
    | SpendMP
    | Adjustment
    | Buy
    | GrantFree
    | JoinGuild
    | LeaveGuild
    | MakeChoice
    | Promoted
    | Demoted
    | Refocus
    | ChangePath
    | ReduceSurcharge
    | SpendCP
    | AdjustFavour
    | SpendFavour
    | GainHeroAbility
    | GainInfluence
    | UseInfluence
    | RemoveInfluence
    | ChangeStat
    | RemovePurchases
    | ChooseBackground
    | ImproveCompanion
    | ChangeSchool
    | NameTitle
    | GainCreatedCasting,
    Field(discriminator="type"),
]
"""Any timeline event, told apart by `type`."""


class Character(BaseModel):
    """A character: a name and its timeline."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    notes: str | None = None
    events: list[Event] = Field(min_length=1)
    inventory: list[Item] = Field(default_factory=list[Item])
    """What the character owns now (weapons; not timeline events)."""

    @property
    def created(self) -> Created:
        """The character's creation, the first event."""
        first = self.events[0]
        assert isinstance(first, Created)  # checked on loading
        return first

    @model_validator(mode="after")
    def _created_first_and_once(self) -> Character:
        """The first event is the character's creation, and there's no other."""
        if not isinstance(self.events[0], Created):
            raise ValueError("a character's first event must be 'created'")

        if any(isinstance(e, Created) for e in self.events[1:]):
            raise ValueError("a character can only be created once")

        return self

    @model_validator(mode="after")
    def _one_dedicated_weapon(self) -> Character:
        """A character has at most one dedicated weapon ("The Paladin's main weapon is
        dedicated", Paladins)."""
        dedicated = [
            item.label()
            for item in self.inventory
            if isinstance(item, WeaponItem) and item.dedicated
        ]
        if len(dedicated) > 1:
            raise ValueError(f"only one weapon can be dedicated: {dedicated}")

        return self

    @model_validator(mode="after")
    def _two_focus_weapons_at_most(self) -> Character:
        """A character has at most two Favoured Weapons ("A character can only have up
        to two Favoured Weapons", Skills page), a Chosen Weapon among them."""
        marked = [
            item.label()
            for item in self.inventory
            if isinstance(item, WeaponItem) and item.focus is not None
        ]
        if len(marked) > 2:
            raise ValueError(f"at most two Favoured / Chosen Weapons: {marked}")

        return self

    @model_validator(mode="after")
    def _two_layers_at_most(self) -> Character:
        """At most two pieces of armour on a location ("You cannot wear more than 2
        layers!": The System page, "Armour")."""
        worn = [item for item in self.inventory if isinstance(item, ArmourItem)]
        for location in BodyLocation:
            pieces = [item.label() for item in worn if location in item.locations]
            if len(pieces) > 2:
                raise ValueError(f"more than 2 layers on the {location}: {pieces}")

        return self
