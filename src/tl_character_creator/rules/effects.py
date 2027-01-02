"""The effect vocabulary: machine-readable meaning of guild bonuses.

Guild bonuses are prose on the site ("They can learn Shield skills at two-thirds
cost."). The hand-curated overlay (see `curation`) describes each one with the
effects defined here. Agreed with the user in `docs/GUILD_EFFECTS_DRAFT.md`.

Building blocks:

- `Factor`: a fraction such as `1/2`, written as text in YAML.
- `Scale`: a value that grows with guild rank or character Rank.
- `SkillSelector` / `CastingSelector`: which skills or castings an
  effect applies to.
- Timing and conditions, shared by every effect (`_EffectBase`).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from enum import StrEnum
from fractions import Fraction
from typing import Annotated, Literal

from pydantic import (
    Field,
    PlainSerializer,
    PlainValidator,
    model_validator,
)

from .casting_effects import CastingOption
from .castings import CastingKind, CastingListKind
from .equipment import Quality
from .favour import BoonKind
from .frozen import FrozenModel
from .skill_names import MasteryStep
from .stats import Stat, ThresholdStat


def _parse_factor(value: object) -> Fraction:
    """Read a cost factor written as `"1/2"` (or a number) in YAML."""
    if isinstance(value, Fraction):
        return value

    # bool is a subclass of int, so a YAML slip like "factor: yes" would read as 1.
    if isinstance(value, bool):
        raise ValueError(f"cannot read a factor from {value!r}")

    if isinstance(value, int | str):
        factor = Fraction(value)
        if factor <= 0:
            raise ValueError(f"factor must be positive, not {value!r}")

        return factor

    raise ValueError(f"cannot read a factor from {value!r}")


Factor = Annotated[Fraction, PlainValidator(_parse_factor), PlainSerializer(str)]
"""A cost factor such as 1/2, 2/3 or 3/4; written as "n/d" text in data files."""


class ScaleBasis(StrEnum):
    """What a `Scale` grows with."""

    GUILD_RANK = "guild_rank"
    RANK = "rank"
    """Character Rank (total CP / 10)."""


class Rounding(StrEnum):
    """How a `Scale` rounds a fractional step count."""

    DOWN = "down"
    UP = "up"


class Scale(FrozenModel):
    """A value that grows with rank.

    Value = 0 below `start`; otherwise `initial` plus one per `every` ranks above
    `start` (rounded down unless `round: up`). Examples:

    - "Guild Rank/10": `{per: guild_rank, every: 10}`
    - "Guild Rank/5 (rounded up)": `{per: guild_rank, every: 5, round: up}`
    - "equal to their Guild Rank": `{per: guild_rank, every: 1}`
    - "1 at Guild Rank 20, improving by 1 every 10 Guild Ranks":
      `{per: guild_rank, start: 20, every: 10, initial: 1}`
    - Paladin dedication "starts at level 0 ... increases by 1 every 10 Guild ranks to
      a maximum of level 10" (gained at Guild Rank 5):
      `{per: guild_rank, start: 5, every: 10, maximum: 10}`
    - Amazon ability levels 0-2 at Rank 20, 0-4 at Rank 40, ... to 10:
      `{per: rank, every: 20, step: 2, maximum: 10}`
    """

    per: ScaleBasis
    every: int = Field(default=1, ge=1)
    start: int = 0
    initial: int = 0
    step: int = Field(default=1, ge=1)
    """How much each `every` adds."""
    round: Rounding = Rounding.DOWN
    maximum: int | None = None
    """The value never goes above this."""

    def value(self, guild_rank: int, rank: int) -> int:
        """The value for a character at this guild rank and character Rank."""
        level = guild_rank if self.per is ScaleBasis.GUILD_RANK else rank
        if level < self.start:
            return 0

        steps = (level - self.start) / self.every
        rounded = math.ceil(steps) if self.round is Rounding.UP else math.floor(steps)
        value = self.initial + self.step * rounded
        return value if self.maximum is None else min(value, self.maximum)


Amount = int | Scale
"""A plain number, or a `Scale` that grows with rank."""


def amount_value(amount: Amount, guild_rank: int, rank: int) -> int:
    """Evaluate an `Amount` for a character."""
    return amount if isinstance(amount, int) else amount.value(guild_rank, rank)


class StepSet(StrEnum):
    """Named sets of steps within weapon skills."""

    BASIC = "basic"
    """Proficiency to Legendary Mastery, Subdue Proficiency, Favoured and Chosen Weapon
    (the site's "basic weapon skills")."""
    ALL = "all"
    """`basic` plus Weapon Adepts."""


class SkillSelector(FrozenModel):
    """Which skills an effect applies to. Every given field adds skills, except
    `up_to` / `steps` (which limit chain steps) and `exclude`.

    - `names`: exact skills ("Toughness"; the race tables' "(per level)" is optional)
    - `category`: race-table categories ("Medical", "Magic")
    - `group`: curated groups of chains ("melee_weapons", "armour")
    - `chain`: one chain ("Dagger", "Furs/Leather")
    - `steps`: which steps of the chains: a `StepSet` or a list of steps
    - `up_to`: highest step of the chains ("Mastery")
    - `include` / `exclude`: extra skills to add or remove
    - `details`: only purchases whose detail names one of these (a background skill,
      "Tanning"; an Adept ability, "Knockback")
    - `max_level`: only levels up to this ("Magic Ritual Level 0")
    - `for_castings`: only purchases for these castings: a ritual or Runes skill's
      list (Magic Ritual for the primary school), or an Adept's chain (the Healers'
      masteries in the healing castings). Unlike an effect's `castings`, it doesn't
      cover the castings themselves.
    """

    names: list[str] = Field(default_factory=list[str])
    category: list[str] = Field(default_factory=list[str])
    group: list[str] = Field(default_factory=list[str])
    chain: list[str] = Field(default_factory=list[str])
    steps: StepSet | list[MasteryStep] | None = None
    up_to: MasteryStep | None = None
    include: list[str] = Field(default_factory=list[str])
    exclude: list[str] = Field(default_factory=list[str])
    details: list[str] = Field(default_factory=list[str])
    max_level: int | None = None
    for_castings: CastingSelector | None = None

    @model_validator(mode="before")
    @classmethod
    def _single_values_as_lists(cls, data: object) -> object:
        """Allow `group: armour` as shorthand for `group: [armour]`."""
        if isinstance(data, dict):
            fields = (
                "names",
                "category",
                "group",
                "chain",
                "include",
                "exclude",
                "details",
            )
            return {
                key: [value] if key in fields and isinstance(value, str) else value
                for key, value in data.items()  # pyright: ignore[reportUnknownVariableType]
            }

        return data

    @model_validator(mode="after")
    def _selects_something(self) -> SkillSelector:
        """A selector must name at least one source of skills."""
        if not (
            self.names or self.category or self.group or self.chain or self.include
        ):
            raise ValueError("a skill selector needs names, category, group or chain")

        return self


class CastingSelector(FrozenModel):
    """Which spells/miracles an effect applies to.

    - `lists`: every casting in these lists ("Order")
    - `chains`: casting chains ("Detect Undead"); in any list, or only in `lists` when
      both are given
    - `casting_kind`: only spells or only miracles ("spells which repair or mend")
    - `own_primary_school`: the character's primary school (resolved per character)
    - `other_than_primary_school`: every school except the character's primary one
      (resolved per character; Towers need a petition for these)
    """

    lists: list[str] = Field(default_factory=list[str])
    chains: list[str] = Field(default_factory=list[str])
    casting_kind: CastingKind | None = None
    own_primary_school: bool = False
    other_than_primary_school: bool = False

    @model_validator(mode="after")
    def _selects_something(self) -> CastingSelector:
        """A selector must name at least one source of castings."""
        if not (
            self.lists
            or self.chains
            or self.own_primary_school
            or self.other_than_primary_school
        ):
            raise ValueError(
                "a casting selector needs lists, chains or own_primary_school"
            )

        return self


class EffectType(StrEnum):
    """The kind of an effect: the `type` field in data files.

    Each effect class types its field as `Literal[EffectType.X]` (one member of this
    enum) rather than `EffectType`: `Effect` is a discriminated union, and
    Pydantic picks the class by matching `type`, which needs each class to accept
    exactly one value.
    """

    COST_MULTIPLIER = "cost_multiplier"
    LEVEL_SHIFT = "level_shift"
    ORDER_SURCHARGE = "order_surcharge"
    ORDER_SURCHARGE_REDUCTION = "order_surcharge_reduction"
    COST_AS_CLASS = "cost_as_class"
    FREE_SKILL = "free_skill"
    BONUS_CP = "bonus_cp"
    TEMPORARY_SKILLS = "temporary_skills"
    TRAINING_ACCESS = "training_access"
    TRAINING_FROM_GUILD = "training_from_guild"
    CASTING_LIST_ACCESS = "casting_list_access"
    EXTRA_CASTINGS = "extra_castings"
    FORBID_SKILLS = "forbid_skills"
    REQUEST_SKILLS = "request_skills"
    FORBID_EQUIPMENT = "forbid_equipment"
    FORBID_BOONS = "forbid_boons"
    RESTRICTED = "restricted"
    REQUIRE_PATH = "require_path"
    REQUIRE_RACE = "require_race"
    SCHOOL_BALANCE = "school_balance"
    REQUIREMENT = "requirement"
    STAT_BONUS = "stat_bonus"
    RACE_STAT_CHANGE = "race_stat_change"
    ARMOUR = "armour"
    RESISTANCE = "resistance"
    IMMUNITY = "immunity"
    INNATE_CASTING = "innate_casting"
    CASTING_MODIFIER = "casting_modifier"
    ABILITY = "ability"
    DEDICATED_WEAPON = "dedicated_weapon"
    POINT_BOOST = "point_boost"
    DAILY_POWER_ARMOUR = "daily_power_armour"
    OWN_POWER_ARMOUR_ONLY = "own_power_armour_only"
    STAT_WHILE = "stat_while"
    TREATED_AS_HAVING = "treated_as_having"
    IN_BACKGROUND = "in_background"
    EQUIPMENT = "equipment"
    TITLE = "title"
    NARRATIVE = "narrative"
    CHOICE = "choice"


class ChoiceRequirement(FrozenModel):
    """An effect that applies only when a declared `Choice` took one option."""

    id: str
    option: str

    def met_by(self, choices: Mapping[str, Sequence[str]]) -> bool:
        """Whether choices made (by choice id) took its option."""
        return self.option in choices.get(self.id, [])


class _EffectBase(FrozenModel):
    """Timing and conditions that any effect may have."""

    from_guild_rank: int | None = None
    """Applies only from this guild rank."""
    from_rank: int | None = None
    """Applies only from this character Rank."""
    condition: str | None = None
    """A circumstance, shown to the player but not enforced ("against Undead")."""
    classes: list[str] = Field(default_factory=list[str])
    """Applies only to these classes (and multi-classes that include one of them)."""
    requires_choice: ChoiceRequirement | None = None
    """Applies only if the character made this choice (declared once in the guild's
    or group's `choices`), e.g. Defender officers who chose Inspire."""


class _TargetsSkillsOrCastings(_EffectBase):
    """An effect aimed at skills, castings, or both."""

    skills: SkillSelector | None = None
    castings: CastingSelector | None = None

    @model_validator(mode="after")
    def _has_a_target(self) -> _TargetsSkillsOrCastings:
        """At least one of `skills` and `castings` must be given."""
        if self.skills is None and self.castings is None:
            raise ValueError(f"{type(self).__name__} needs skills or castings")

        return self


# Costs and purchases ---------------------------------------------------------------


class CostMultiplier(_TargetsSkillsOrCastings):
    """Learn some skills/castings at a fraction of the cost (rounded down, min 1)."""

    type: Literal[EffectType.COST_MULTIPLIER] = EffectType.COST_MULTIPLIER
    factor: Factor
    floor_class: str | None = None
    """The cost can't go below this class's cost for the character's own race
    ("This cannot take the cost below Warrior cost")."""
    only_chosen: bool = False
    """Inside a choice: applies only to what the pick's value names (the Temple of
    Freedom's "one skill ... at half the normal cost")."""


class LevelZero(StrEnum):
    """What a level shift does to level 0 castings (which can't go lower)."""

    HALF_COST = "half_cost"


class LevelShift(_TargetsSkillsOrCastings):
    """Learn castings (or traps) as if they were `shift` levels different."""

    type: Literal[EffectType.LEVEL_SHIFT] = EffectType.LEVEL_SHIFT
    shift: int
    level_zero: LevelZero = LevelZero.HALF_COST


class OrderSurcharge(_EffectBase):
    """Change the school/path order surcharge for some lists ("this cancels out the
    effective level increase")."""

    type: Literal[EffectType.ORDER_SURCHARGE] = EffectType.ORDER_SURCHARGE
    lists: list[str]
    shift: int


class OrderSurchargeReduction(_EffectBase):
    """Every `every` guild ranks, reduce one school's/sect's surcharge by 1 (a choice
    each time, only for lists already learnt, minimum 0)."""

    type: Literal[EffectType.ORDER_SURCHARGE_REDUCTION] = (
        EffectType.ORDER_SURCHARGE_REDUCTION
    )
    every: int
    list_kind: CastingListKind


class CostAsClass(_EffectBase):
    """Buy some skills at another class's cost for the character's own race."""

    type: Literal[EffectType.COST_AS_CLASS] = EffectType.COST_AS_CLASS
    skills: SkillSelector
    as_class: str


class ChooseSkills(FrozenModel):
    """Choose `count` skills from those selected."""

    count: int = Field(ge=1)
    skills: SkillSelector


class BackgroundSkill(FrozenModel):
    """One background skill at one level (e.g. Hunter-gatherer at Proficiency)."""

    name: str
    level: int = 0
    """0 Proficiency, 1 Expertise, 2 Mastery (`BACKGROUND_LEVELS`)."""


class FreeSkill(_EffectBase):
    """Gain skills for free: named ones, or a choice of some."""

    type: Literal[EffectType.FREE_SKILL] = EffectType.FREE_SKILL
    skills: SkillSelector | None = None
    choose: ChooseSkills | None = None
    when_bought: str | None = None
    """Only granted when the character buys this skill ("Weapon Specialisation")."""
    background: BackgroundSkill | None = None
    """For Background Skills, the one background skill and level it is (e.g. the
    Amazons' Hunter-gatherer at Proficiency); none: any."""
    casting_list: str | None = None
    """For a skill bought for a list (e.g. Read/Write Path Runes), the list it's free
    for (the Temple of Freedom's Freedom Runes); none: any."""

    @model_validator(mode="after")
    def _skills_or_choice(self) -> FreeSkill:
        """Exactly one of `skills` and `choose`."""
        if (self.skills is None) == (self.choose is None):
            raise ValueError("free_skill needs exactly one of skills and choose")

        return self


class BonusCp(_EffectBase):
    """Extra CP to spend. They don't count towards the character's Rank."""

    type: Literal[EffectType.BONUS_CP] = EffectType.BONUS_CP
    amount: Amount


class TemporarySkills(_EffectBase):
    """Learn skills temporarily at a fraction of the cost (Temple of Chaos)."""

    type: Literal[EffectType.TEMPORARY_SKILLS] = EffectType.TEMPORARY_SKILLS
    count: Amount
    factor: Factor


# Access and restrictions -----------------------------------------------------------


class TrainingAccess(_TargetsSkillsOrCastings):
    """Advanced Training: may learn restricted skills/castings (up to a level)."""

    type: Literal[EffectType.TRAINING_ACCESS] = EffectType.TRAINING_ACCESS
    up_to: int | None = None
    """Highest casting / ritual / ceremony level ("to level 5"). Skill chains are
    capped by the skill selector's own `up_to` ("to Advanced Mastery")."""
    adjacent_paths: bool = False
    """The skills may also be learnt for the Paths adjacent to the character's own
    (Artificers' Consecrate Item), at an order surcharge of 1 (user ruling)."""


class TrainingFromGuild(_EffectBase):
    """Another guild's whole Advanced Training (Archers: "Advanced Training from one
    other Branch of the Defenders")."""

    type: Literal[EffectType.TRAINING_FROM_GUILD] = EffectType.TRAINING_FROM_GUILD
    guild: str


class CastingListAccess(_EffectBase):
    """May learn from a casting list that is otherwise closed (Spellsword)."""

    type: Literal[EffectType.CASTING_LIST_ACCESS] = EffectType.CASTING_LIST_ACCESS
    casting_list: str


class ExtraCastings(_EffectBase):
    """The guild's own extra castings (a guild casting list in the data)."""

    type: Literal[EffectType.EXTRA_CASTINGS] = EffectType.EXTRA_CASTINGS
    casting_list: str


class ForbidSkills(_TargetsSkillsOrCastings):
    """A guild requirement never to learn some skills: a warning on the character."""

    type: Literal[EffectType.FORBID_SKILLS] = EffectType.FORBID_SKILLS


class RequestSkills(_TargetsSkillsOrCastings):
    """Skills/castings a guild member must ask the Character Ref for, like the race
    tables' `[REQUEST]` marker but needing no Advanced Training (e.g. the Towers'
    petition to learn another school's spells, Magic Ritual or Enchant Item: R256)."""

    type: Literal[EffectType.REQUEST_SKILLS] = EffectType.REQUEST_SKILLS


class ForbidEquipment(_EffectBase):
    """A guild requirement or vow never to wear or use some equipment, checked against
    the inventory: a problem on the character sheet, or a note where the inventory
    can't tell (`character.equipment_rules`)."""

    type: Literal[EffectType.FORBID_EQUIPMENT] = EffectType.FORBID_EQUIPMENT
    rule: str | None = None
    """What the sheet calls the rule (e.g. "Vow of Poverty"; default: the curated
    text)."""
    heavy_armour: bool = False
    """Heavy armour: Pathfinders and Archers "never wear heavy armour" (R60)."""
    metal_armour: bool = False
    """Metal armour: heavy armour, with a note on Reinforced Leather pieces, which may
    be studded ("not wear metal armour (this includes studded leather)": R225)."""
    metal_weapons: bool = False
    """Metal weapons, by the item's material or its kind's (R226)."""
    small_shields_only: bool = False
    """"Never use any shield other than a small shield" (R60)."""
    mundane_only: bool = False
    """Only mundane items: Standard quality, holding no spells or miracles, the
    dedicated weapon apart (the Vow of Poverty's "use only mundane quality equipment
    (except their Paladin Weapon)": R227)."""


class ForbidBoons(_EffectBase):
    """Kingdom Favour boons the character may not choose: a warning on spending
    Favour on one (the Vow of Poverty: "They may not choose the 'Gift of Wealth'
    Kingdom Favour option", R227)."""

    type: Literal[EffectType.FORBID_BOONS] = EffectType.FORBID_BOONS
    rule: str
    """What the warning calls the rule (e.g. "Vow of Poverty")."""
    boons: list[BoonKind] = Field(min_length=1)


class Restricted(_TargetsSkillsOrCastings):
    """Skills/castings that need Advanced Training, like the race tables'
    `[RESTRICTED]` marker: a `training_access` effect lifts it.

    The OutKingdom classes can't join guilds; their class section lists what the
    race "does not have access to" (these) and what each class "has access to" (its
    Advanced Training).
    """

    type: Literal[EffectType.RESTRICTED] = EffectType.RESTRICTED
    above: int | None = None
    """Only levels above this ("Nature Miracles above level 4", "Traps above Level
    3"). Skill chains are limited by the skill selector's `steps` instead."""


class RequirePath(_EffectBase):
    """Membership needs the character to follow one of these Paths, or none yet: a
    hard block. "You may only join that guild if you follow that Path(s) OR you have no
    Path" (Guilds page; R210): the first miracle, ceremony, consecration or Runes must
    then be for one of them. "Nature" names the Path of Nature (its Sects are the data
    set's `nature_sects`).
    """

    type: Literal[EffectType.REQUIRE_PATH] = EffectType.REQUIRE_PATH
    paths: list[str]


class RequireRace(_EffectBase):
    """Membership needs the character to be one of these races ("be an Elf")."""

    type: Literal[EffectType.REQUIRE_RACE] = EffectType.REQUIRE_RACE
    races: list[str]


class BalanceMeasure(StrEnum):
    """What a `SchoolBalance` rule counts in each school."""

    SPELL_LEVELS = "spell_levels"
    """Each spell counts its level + 1 (Towers / Circle pages)."""
    RITUAL_LEVELS = "ritual_levels"
    """Magic Ritual levels bought for the school."""


class BalanceRule(StrEnum):
    """How a school's total must compare with all the other schools combined."""

    PRIMARY_AT_LEAST = "primary_at_least"
    """The primary school's total is at least `ratio` times the others (Towers)."""
    NONE_ABOVE = "none_above"
    """No school's total exceeds `ratio` times the others (Circle)."""


class SchoolBalance(_EffectBase):
    """A guild rule on how spell / ritual levels are spread over the schools.

    Breaking it gives a warning on the character, not a block (user ruling).
    """

    type: Literal[EffectType.SCHOOL_BALANCE] = EffectType.SCHOOL_BALANCE
    measure: BalanceMeasure
    rule: BalanceRule
    ratio: int = Field(ge=1)


class Requirement(_EffectBase):
    """A requirement shown to the player but not enforced (the entry's text says it)."""

    type: Literal[EffectType.REQUIREMENT] = EffectType.REQUIREMENT


# Stats and protection --------------------------------------------------------------


class StatBonus(_EffectBase):
    """Add to a statistic (Strength counts steps: 1 Strength, 2 Double Strength)."""

    type: Literal[EffectType.STAT_BONUS] = EffectType.STAT_BONUS
    stat: Stat
    amount: Amount


class RaceStatChange(_EffectBase):
    """Replace a race's starting value and/or threshold for a stat."""

    type: Literal[EffectType.RACE_STAT_CHANGE] = EffectType.RACE_STAT_CHANGE
    stat: ThresholdStat
    start: int | None = None
    threshold: int | None = None


class Protection(StrEnum):
    """The two kinds of protection armour gives."""

    NORMAL = "normal"
    POWER = "power"

    def other(self) -> Protection:
        """The other kind."""
        return Protection.POWER if self is Protection.NORMAL else Protection.NORMAL


class ArmourTrade(FrozenModel):
    """Protection given as the other kind instead, as far as it goes: every `ratio`
    points of what it `gives` become 1 of the other (e.g. a Tree Druid's Bark Skin:
    Normal to Power at 2:1; a Bladesinger's Mystic Armour: "increase Normal protection
    by 1 by reducing its Power protection by 1")."""

    gives: Protection
    ratio: int = Field(default=1, ge=1)

    def apply(self, normal: int, power: int) -> tuple[int, int]:
        """The Normal and Power protection after trading as much as goes."""
        if self.gives is Protection.NORMAL:
            moved = normal // self.ratio
            return normal - moved * self.ratio, power + moved

        moved = power // self.ratio
        return normal + moved, power - moved * self.ratio


class Armour(_EffectBase):
    """Normal and/or Power armour. "This is armour" on the site."""

    type: Literal[EffectType.ARMOUR] = EffectType.ARMOUR
    normal: Amount | None = None
    power: Amount | None = None
    stacks_with_castings: bool = True
    """Whether spells/miracles/physical armour add to it."""
    dexterity_penalty: bool = False
    castings: CastingSelector | None = None
    """The castings this is an innate version of, added to one when it's cast (e.g. a
    Tree Druid's "Innate Bark Skin equal to Guild Rank/20 ... This stacks with the
    Bark Skin miracle": R234)."""
    trade: ArmourTrade | None = None
    """Its protection may be given as the other kind instead (e.g. "This normal
    protection can be converted to power protection the same as the Bark Skin
    miracle": 2:1)."""


class Resistance(_EffectBase):
    """Resistance to castings from a source (works like Path/School resistance)."""

    type: Literal[EffectType.RESISTANCE] = EffectType.RESISTANCE
    against: str
    amount: Amount


class Immunity(_EffectBase):
    """Immune to an effect."""

    type: Literal[EffectType.IMMUNITY] = EffectType.IMMUNITY
    to: str


# Abilities and castings ------------------------------------------------------------


class InnateCasting(_EffectBase):
    """Cast a spell/miracle innately (no Mana/Standing), at a level and uses per day."""

    type: Literal[EffectType.INNATE_CASTING] = EffectType.INNATE_CASTING
    casting: str
    level: Amount | None = None
    uses_per_day: Amount | None = None
    natural: bool = False
    target: str | None = None


class CastingModifier(_EffectBase):
    """Changes how a casting works when cast by or on the character."""

    type: Literal[EffectType.CASTING_MODIFIER] = EffectType.CASTING_MODIFIER
    castings: CastingSelector | None = None
    change: str
    level_bonus: Amount | None = None
    """Cast this many levels higher ("<n+1>"); in the weapon what-if, the highest bonus
    that covers a casting counts."""
    option: CastingOption | None = None
    """Another way the casting works on a weapon or the person, for the what-if (the
    Bladesinger's Mystic Blade traded for Normal damage)."""
    penalty_at_most_dexterity: bool = False
    """Its armouring Dexterity Penalty is at most the character's Dexterity (the Animal
    Druid's Fur Skin: "the minimum of (Normal armour provided by the Fur Skin, Your
    Dexterity)")."""
    trade: ArmourTrade | None = None
    """Its protection may be given as the other kind, its Dexterity Penalty then that
    of the Normal protection left (e.g. the Tree Druid's Barkskin bonus: "assign some
    of the defensive bonus as Power protection on a 2:1 basis"; the Bladesinger's
    Mystic Armour)."""


class Ability(_EffectBase):
    """A bespoke ability: its numbers as data, the rest as text."""

    type: Literal[EffectType.ABILITY] = EffectType.ABILITY
    name: str
    level: Amount | None = None
    uses_per_day: Amount | None = None
    pool: Amount | None = None
    text: str | None = None


class QualityStep(FrozenModel):
    """An item's quality from a level of an ability (a Paladin's dedicated weapon is
    Superior, then Master at level 5)."""

    from_level: int = 0
    quality: Quality


class DedicatedWeapon(_EffectBase):
    """A weapon dedicated by the character (a Paladin's main weapon): at least a
    quality, with a permanent casting on it, both from the level of an `Ability` of the
    character's (named `ability`). The weapon is marked in the inventory."""

    type: Literal[EffectType.DEDICATED_WEAPON] = EffectType.DEDICATED_WEAPON
    ability: str
    casting_list: str
    casting: str
    """The casting's description title ("Strengthen <n>"), with curated effects
    (`data/curated/casting_effects.yaml`)."""
    plus: int = 0
    """The casting's number is the ability's level plus this ("Strengthen 0 or
    Bless 1" at level 0)."""
    qualities: list[QualityStep]


class PointBoostKind(StrEnum):
    """What a `PointBoost` boosts."""

    NORMAL_DAMAGE = "normal_damage"
    """+1 base Normal damage per unit: not capped by the base (R175), and raising the
    Strength limit (R176)."""
    POWER_DAMAGE = "power_damage"
    """+1 Power damage per unit, with its call."""
    STRENGTH = "strength"
    """+1 Strength level per unit, on the skill."""
    POWER_ARMOUR = "power_armour"
    """+1 Power armour per unit (Temporary Power Armour), adding to Daily Power
    Armour."""
    TOUGHNESS = "toughness"
    """+1 Toughness level per unit, on the skill and castings."""


class PointBoost(_EffectBase):
    """Spending an ability's pool on a combat boost for a while (Gladiator Points:
    "For 1 point the Gladiator can boost his base Normal damage by 1"). Each unit costs
    `cost`; past `overuse` units, each unit costs 1 more, and 1 more again past each
    further `overuse` ("To do 11 Power Damage it would cost 12 Gladiator Points, 20
    Power Damage 30 Gladiator Points, 21 Power Damage 33")."""

    type: Literal[EffectType.POINT_BOOST] = EffectType.POINT_BOOST
    ability: str
    """The `Ability` whose pool pays."""
    boost: PointBoostKind
    cost: int = Field(ge=1)
    overuse: int = Field(ge=1)
    call: str | None = None
    """The Power damage call (Power damage only)."""
    duration: str

    @model_validator(mode="after")
    def _call_for_power(self) -> PointBoost:
        """Power damage needs its call; nothing else has one."""
        if (self.call is None) == (self.boost is PointBoostKind.POWER_DAMAGE):
            raise ValueError(f"{self.ability}: a call goes with Power damage only")

        return self

    def units_cost(self, units: int) -> int:
        """Points for this many units, with overuse."""
        return sum(self.cost + i // self.overuse for i in range(units))

    def most_units(self, points: int) -> int:
        """The most units these points buy."""
        units = 0
        while self.units_cost(units + 1) <= points:
            units += 1

        return units


PhysicalStat = Literal[Stat.WILLPOWER, Stat.TOUGHNESS, Stat.DEXTERITY]
"""The physical stats whose levels set Daily Power Armour's thresholds."""


class DailyPowerArmour(_EffectBase):
    """Points of an ability's pool set aside for the day as Power protection (Gladiator
    Points: "For 1 point the Gladiator can have 1 point of Power Protection. This is a
    permanent effect. The amount may be changed at dawn or during trancing"). Each
    point costs more past thresholds of the character's physical stats, highest first:
    1 each up to the first, 2 up to the second, 3 up to the third, then `beyond` (e.g.
    "Nightshade has 5 Dexterity, 2 Willpower and 1 Toughness. He has a first Daily
    Power Armour threshold of 5 (at 1 GP per point), a second of 2 (at 2 GP per
    point), and a third of 1 (at 3 GP per point). All further Daily Power Armour above
    8 is 4 GP per point"). The amount is a guild pick, made again when it changes
    (R232)."""

    type: Literal[EffectType.DAILY_POWER_ARMOUR] = EffectType.DAILY_POWER_ARMOUR
    ability: str
    """The `Ability` whose pool pays."""
    stats: list[PhysicalStat] = Field(min_length=1)
    beyond: int = Field(ge=1)
    """Points per point past the last threshold."""

    def cost(self, amount: int, levels: list[int]) -> int:
        """The points this much Power protection costs, with these stat levels."""
        total, left = 0, amount
        for price, size in enumerate(sorted(levels, reverse=True), start=1):
            used = min(left, size)
            total += used * price
            left -= used

        return total + left * self.beyond


class OwnPowerArmourOnly(_EffectBase):
    """The character's only Power armour is this ability's: castings and other
    armour give them none (Gladiators: "Never allow spells or miracles which enhance
    their natural fighting abilities to be cast on them": R233)."""

    type: Literal[EffectType.OWN_POWER_ARMOUR_ONLY] = EffectType.OWN_POWER_ARMOUR_ONLY
    ability: str


BoostedStat = Literal[Stat.STRENGTH, Stat.TOUGHNESS, Stat.DEXTERITY]
"""The stats an ability in use adds levels to, as the what-if shows them."""


class StatWhile(_EffectBase):
    """Levels added to a stat while an ability is in use (e.g. Berserk Rage: "A
    Strength increase of 1 category"; Greater Berserk Rage: "An effective Toughness
    increase of 2 (this stacks with spell/miracle bonus Toughness)"). Toughness and
    Dexterity add to the skill and castings; Strength to the skill only, as a cast
    Strength still doesn't add (R177). A `minimum` sets the stat instead."""

    type: Literal[EffectType.STAT_WHILE] = EffectType.STAT_WHILE
    ability: str
    stat: BoostedStat
    levels: int = Field(ge=1)
    duration: str
    supersedes: list[str] = Field(default_factory=list[str])
    """Abilities this one improves on, not offered while it's in force (e.g. "the
    Noble Sacrifice ability improves to Heroic Sacrifice")."""
    minimum: bool = False
    """The stat is `levels` while in use, not raised by them: it counts only if it's
    higher than the character's own (e.g. Noble Sacrifice's "Double Strength": R231)."""


class TreatedAsHaving(_EffectBase):
    """Treated as having a skill within a scope ("with other members of a Tower")."""

    type: Literal[EffectType.TREATED_AS_HAVING] = EffectType.TREATED_AS_HAVING
    skill: str
    scope: str


class InBackground(_EffectBase):
    """Background skills that count as the character's background's for free
    background skill levels, whatever the background (the Amazons' and Barbarians'
    Hunter-gatherer)."""

    type: Literal[EffectType.IN_BACKGROUND] = EffectType.IN_BACKGROUND
    names: list[str]


class Equipment(_EffectBase):
    """An item granted by the guild (Defender officers)."""

    type: Literal[EffectType.EQUIPMENT] = EffectType.EQUIPMENT
    quality: Quality
    choose: list[str]


MAGE_NAME = "{mage}"
"""Stands in a title for the mage name of the character's primary school ("High
{mage}": "High Pyromancer"; Towers)."""


class TitleStep(FrozenModel):
    """A title, held from a guild rank (it may hold `MAGE_NAME`)."""

    title: str
    from_guild_rank: int = 0


class Title(_EffectBase):
    """Titles by guild rank, or "appropriate to their Guild Rank" from group ranks."""

    type: Literal[EffectType.TITLE] = EffectType.TITLE
    titles: list[TitleStep] = Field(default_factory=list[TitleStep])
    from_group_ranks: bool = False
    named_from_guild_rank: int | None = None
    """The Guild Rank from which the character may take a name of their choosing in
    the title (Druids: "taking the name of the tree in their title (e.g. Oak
    Druid)")."""


class Narrative(_EffectBase):
    """No mechanical effect worth modelling; the text is shown."""

    type: Literal[EffectType.NARRATIVE] = EffectType.NARRATIVE
    text: str | None = None


# Choices ---------------------------------------------------------------------------


class ChoiceTiming(StrEnum):
    """When a choice is made."""

    ON_JOINING = "on_joining"
    """When joining the guild (Pathfinders' weapon chain)."""
    ON_FIRST_JOINING = "on_first_joining"
    """When the character first joins the guild, kept if they rejoin: "The choice is
    made when the character first joins the Wardens and cannot be changed
    afterwards"."""
    ON_GAINING = "on_gaining"
    """When the bonus is first gained (Defender officers: Inspire or Self Preservation
    at their first officer rank)."""
    EACH_TIME = "each_time"
    """Every time the bonus comes round (Circle / Druid surcharge reductions)."""
    ANY_TIME = "any_time"
    """Made again whenever it changes, the latest pick replacing the earlier (e.g.
    Daily Power Armour: "The amount may be changed at dawn or during trancing")."""
    AT_GUILD_RANK = "at_guild_rank"

    @property
    def joining(self) -> bool:
        """Whether it's made on joining (asked for with the joining, not later)."""
        return self in (ChoiceTiming.ON_JOINING, ChoiceTiming.ON_FIRST_JOINING)


class ChoiceOption(FrozenModel):
    """One option of a `Choice`."""

    label: str
    classes: list[str] = Field(default_factory=list[str])
    """Only characters of these classes (or multi-classes including one) may take this
    option (e.g. the Wardens' Priest options); empty means anyone."""
    effects: list[Effect] = Field(default_factory=list["Effect"])
    """Effects of taking this option. May be empty when other effects refer to the
    option through `requires_choice` instead."""

    def open_to(self, classes: Sequence[str]) -> bool:
        """Whether a character of these classes may take it."""
        return not self.classes or bool(set(self.classes) & set(classes))


class ValueKind(StrEnum):
    """What a pick names besides its option (`Choice.value`)."""

    TEXT = "text"
    """Free text: an item type, a vow, an immunity, an ability."""
    CHAIN = "chain"
    """A spell / miracle chain: a casting list and a chain name (Towers)."""
    LEVEL = "level"
    """A number alone (e.g. the Daily Power Armour a Gladiator sets)."""
    SKILL = "skill"
    """A race-table skill (with a list and level for rituals / Enchant Item), a spell
    chain, or a level of a list's spells (Temple of Freedom's half-cost picks)."""


class SkillLevels(FrozenModel):
    """A count that grows with levels bought: one per `every` levels of these skills,
    summed over all their lists (Artificers: "for every 5 levels that he gains in
    Enchant Item and Consecrate Item")."""

    skills: list[str]
    every: int = Field(ge=1)


class Choice(_EffectBase):
    """A choice between options, saved on the character under `id`. Some choices
    also need a value the options can't list (`value`): a chain, a skill, free text.
    A choice may have only a value and no options (the Towers' specialised chain)."""

    type: Literal[EffectType.CHOICE] = EffectType.CHOICE
    id: str
    made: ChoiceTiming
    count: Amount = 1
    """How many times the choice is made, e.g. "one skill ... for every 10 Guild Ranks"
    (Temple of Freedom). Each pick may take a different option."""
    count_from: SkillLevels | None = None
    """The count comes from levels bought instead (checked by the character model)."""
    options: list[ChoiceOption] = Field(default_factory=list[ChoiceOption])
    subtypes: list[str] = Field(default_factory=list[str])
    """Only members of these parts of the guild make it (e.g. a Druid's animal:
    Animal Druids); empty means any member."""
    value: ValueKind | None = None
    """Each pick also names a value of this kind."""
    effects: list[Effect] = Field(default_factory=list["Effect"])
    """Effects of each pick made, whatever its option (shown with its value)."""
    level: Amount | None = None
    """Each pick names a level, at most this when it's made ("The level of the ability
    is determined by the Rank at which the Amazon chooses the ability")."""
    chain_known_to: int | None = None
    """A picked chain must be known up to this level (Towers: 4, then 8)."""
    primary_school: bool = False
    """A picked chain must be of the character's primary school."""
    same_as: str | None = None
    """A pick must name the same value as this other choice's (the Towers' mastered
    chain is the specialised one)."""

    @model_validator(mode="after")
    def _check_shape(self) -> Choice:
        """A choice needs two or more options, or a value; only a chain's value can
        be the same as another choice's (the GUI matches chains only)."""
        if self.value is None and len(self.options) < 2:
            raise ValueError(f"choice {self.id!r} needs two options or a value")

        if self.same_as is not None and self.value is not ValueKind.CHAIN:
            raise ValueError(f"choice {self.id!r}: same_as needs a chain value")

        return self


Effect = Annotated[
    CostMultiplier
    | LevelShift
    | OrderSurcharge
    | OrderSurchargeReduction
    | CostAsClass
    | FreeSkill
    | BonusCp
    | TemporarySkills
    | TrainingAccess
    | TrainingFromGuild
    | CastingListAccess
    | ExtraCastings
    | ForbidSkills
    | RequestSkills
    | ForbidEquipment
    | ForbidBoons
    | Restricted
    | RequirePath
    | RequireRace
    | SchoolBalance
    | Requirement
    | StatBonus
    | RaceStatChange
    | Armour
    | Resistance
    | Immunity
    | InnateCasting
    | CastingModifier
    | Ability
    | DedicatedWeapon
    | PointBoost
    | DailyPowerArmour
    | OwnPowerArmourOnly
    | StatWhile
    | TreatedAsHaving
    | InBackground
    | Equipment
    | Title
    | Narrative
    | Choice,
    Field(discriminator="type"),
]
"""Any effect, told apart by its `type` field."""

ChoiceOption.model_rebuild()
Choice.model_rebuild()
