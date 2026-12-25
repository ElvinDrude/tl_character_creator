"""What pricing and access checks share: the guild effects in force for a character,
what a purchase is (its race-table row, level and casting), and selector matching.

Only the guild the character currently belongs to counts (user ruling). OutKingdom
characters can't join guilds; their class section (e.g. "Amazon Outrider") is curated
like a guild and is always in force for them.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from ..rules.castings import (
    CastingEntry,
    CastingKind,
    CastingLine,
    CastingList,
    CastingListKind,
)
from ..rules.curation import CuratedItem, Curation, GuildCuration
from ..rules.dataset import DataSet
from ..rules.effects import (
    CastingSelector,
    Choice,
    ChoiceOption,
    Effect,
    SkillSelector,
    ValueKind,
    amount_value,
)
from ..rules.guilds import GuildKind
from ..rules.models import Race, SkillCost
from ..rules.names import chain_name, skill_base_name
from ..rules.paths import principles
from ..rules.selectors import resolve_skills
from ..rules.skill_names import SkillName
from .context import (
    THRESHOLD_SKILLS,
    CastingPurchase,
    ChoiceValue,
    GuildMembership,
    PricingContext,
    Purchase,
    SkillPurchase,
    StatPurchase,
)
from .details import AdeptDetail, BackgroundDetail, Detail, weapon_chain

ORDER_SKILLS = (
    SkillName.MAGIC_RITUAL,
    SkillName.ENCHANT_ITEM,
    SkillName.RELIGIOUS_CEREMONY,
    SkillName.CONSECRATE_ITEM,
)
"""School / Sect dependent skills with a level, priced with the order surcharge. Read /
Write Runes is school-dependent too but has no level, so no surcharge (user ruling)."""

PRINCIPLE_SKILLS = (SkillName.RELIGIOUS_CEREMONY, SkillName.CONSECRATE_ITEM)
"""Skills priced `p x (n + l)`, p being the number of Principles of the Path they're
for (Religion page; a Sect counts as one). Learnt for the character's own Path or
Sect only (Skills (New))."""


@dataclass(frozen=True)
class ActiveEffect:
    """A guild effect in force for the character, with the site text it came from."""

    effect: Effect
    source: str
    chosen: tuple[ChoiceValue, ...] = ()
    """For an effect of a choice: the values its pick named."""


@dataclass(frozen=True)
class Target:
    """What a purchase is: a race-table row at a level, maybe a casting."""

    row: SkillCost
    level: int
    """The skill's level, or the casting's own level (before any surcharge)."""
    principles: int | None = None
    weapon_chain: str | None = None
    order_list: str | None = None
    """The list whose order surcharge applies (None: no surcharge)."""
    casting: tuple[CastingList, str] | None = None
    """For a casting: its list and entry name."""
    detail: Detail | None = None
    """For a skill: what exactly is bought (`SkillPurchase.detail`)."""

    @property
    def name(self) -> str:
        """A readable name: the casting, or the skill (with its level, if any)."""
        if self.casting is not None:
            return self.casting[1]

        base = skill_base_name(self.row.skill)
        suffix = f" ({self.order_list})" if self.order_list else ""
        return f"{base}{suffix} {self.level}" if self.level else f"{base}{suffix}"


@dataclass(frozen=True)
class Section:
    """The guild (or OutKingdom class section) in force, with the character's
    membership details."""

    curation: GuildCuration
    membership: GuildMembership


class RulesView:
    """Rules data plus curated effects, looked at for one character."""

    def __init__(self, dataset: DataSet, curation: Curation) -> None:
        """Index the rules data."""
        self._dataset = dataset
        self._curation = curation
        self._guilds: dict[str, GuildCuration] = {g.guild: g for g in curation.guilds}
        self._resolved: dict[tuple[int, str], tuple[SkillSelector, frozenset[str]]] = {}
        """Resolved skill selectors by (selector id, race), with the selector itself
        (kept alive, so its id can't be reused by another object)."""
        self._checked_choices: set[str] = set()
        """Memberships (with Rank and classes) whose choices were found valid."""
        self._effects: dict[str, tuple[ActiveEffect, ...]] = {}
        """The effects in force, by what they depend on (race, classes, Rank, guild
        membership) and guild parts."""
        self._class_sections: dict[tuple[str, str], str | None] = {}
        """OutKingdom class sections by race and first class."""

    @property
    def dataset(self) -> DataSet:
        """The rules data."""
        return self._dataset

    @property
    def curation(self) -> Curation:
        """The curated guild effects."""
        return self._curation

    # The character -------------------------------------------------------------

    def race(self, context: PricingContext) -> Race:
        """The context's race, after checking its classes."""
        race = self._dataset.race(context.race)
        unknown = [c for c in context.classes if c not in race.classes]
        if unknown:
            raise ValueError(f"{race.name} has no class {unknown[0]!r}")

        if len(context.classes) == 2:
            if not race.can_multiclass:
                raise ValueError(f"{race.name} characters cannot multi-class")

            if context.classes[0] == context.classes[1]:
                raise ValueError("a multi-class needs two different classes")

        return race

    def section(self, context: PricingContext) -> Section | None:
        """The guild in force: the current guild, or an OutKingdom class section."""
        class_section = self.class_section(context)
        membership = context.guild
        if class_section is not None:
            if membership is not None and membership.guild != class_section:
                raise ValueError(
                    f"{context.race} characters can't join guilds "
                    f"(their class section is {class_section!r})"
                )

            membership = membership or GuildMembership(guild=class_section)

        if membership is None:
            return None

        curation = self._guilds.get(membership.guild)
        if curation is None:
            raise KeyError(f"no curated guild {membership.guild!r}")

        if (
            membership.subtype is not None
            and membership.subtype not in curation.subtypes
        ):
            raise KeyError(f"{membership.guild} has no subtype {membership.subtype!r}")

        key = f"{membership.model_dump_json()}|{context.rank}|{context.classes}"
        if key not in self._checked_choices:  # checked once: they don't change
            _check_choices(curation, membership, context, self._dataset)
            self._checked_choices.add(key)

        return Section(curation, membership)

    def skills_of(self, selector: SkillSelector, race: Race) -> frozenset[str]:
        """The race-table skills a selector covers (resolved once per selector and
        race: the same selectors are asked about for every purchase)."""
        key = (id(selector), race.name)
        cached = self._resolved.get(key)
        if cached is not None and cached[0] is selector:
            return cached[1]

        found = frozenset(resolve_skills(selector, race, self._curation.skill_groups))
        self._resolved[key] = (selector, found)
        return found

    def declared_choice(self, guild: str, choice: str) -> Choice | None:
        """A choice a guild offers, by id (None: none)."""
        curation = self._guilds.get(guild)
        return _declared_choices(curation).get(choice) if curation else None

    def declared_choices(self, guild: str) -> list[Choice]:
        """Every choice a guild offers."""
        curation = self._guilds.get(guild)
        return list(_declared_choices(curation).values()) if curation else []

    def class_section(self, context: PricingContext) -> str | None:
        """An OutKingdom character's class section (e.g. "Barbarian Shamans")."""
        key = (context.race, context.classes[0])
        if key not in self._class_sections:
            self._class_sections[key] = next(
                (
                    guild.name
                    for guild in self._dataset.guilds
                    if guild.kind is GuildKind.OUTKINGDOM_CLASS
                    and guild.name.startswith(f"{context.race} ")
                    and context.classes[0] in guild.name
                ),
                None,
            )

        return self._class_sections[key]

    def effects(
        self, context: PricingContext, sections: tuple[str, ...] = ("bonuses",)
    ) -> list[ActiveEffect]:
        """The effects in force from these parts of the guild ("bonuses",
        "advanced_training", "requirements", "restrictions"); a subtype's bonuses count
        as bonuses. Worked out once per context: every price and check asks."""
        # What the effects depend on: not CP spent, schools and the like, which
        # change with every purchase.
        guild = context.guild.model_dump_json() if context.guild else ""
        key = f"{context.race}|{context.classes}|{context.rank}|{guild}|{sections}"
        cached = self._effects.get(key)
        if cached is None:
            section = self.section(context)
            found = (
                ()
                if section is None
                else self._section_effects(section, context, sections)
            )
            cached = tuple(found)
            self._effects[key] = cached

        return list(cached)

    def _section_effects(
        self, section: Section, context: PricingContext, sections: tuple[str, ...]
    ) -> Iterator[ActiveEffect]:
        """The effects in force from one guild's chosen parts."""
        curation, membership = section.curation, section.membership
        items: list[CuratedItem] = []
        for name in sections:
            items += getattr(curation, name)

        if "bonuses" in sections and membership.subtype is not None:
            subtype = curation.subtypes[membership.subtype]
            items += subtype.bonuses
            for option_items in subtype.options.values():
                items += option_items  # each effect names its option (requires_choice)

        for item in items:
            for effect, chosen in _unfold(item.effects, membership):
                if _applies_now(effect, context, membership):
                    yield ActiveEffect(effect, item.text, chosen)

    def guild_effects(
        self,
        membership: GuildMembership,
        context: PricingContext,
        sections: tuple[str, ...],
    ) -> list[ActiveEffect]:
        """Another guild's effects as if the character belonged to it like this: e.g.
        the Advanced Training an Archer takes from another Branch, or the bonuses kept
        from a guild the character left (at the Guild Rank they left at)."""
        curation = self._guilds[membership.guild]
        section = Section(curation, membership)
        return list(self._section_effects(section, context, sections))

    def primary_school(self, context: PricingContext) -> str | None:
        """The school list with surcharge 0, if any."""
        for name, surcharge in context.casting_order.items():
            if surcharge == 0:
                casting_list = self._dataset.casting_list(name)
                if casting_list.list_kind is CastingListKind.SCHOOL:
                    return name

        return None

    def casting_list(self, name: str, context: PricingContext) -> CastingList:
        """A casting list with the character's player-created castings on it, each
        chain of them a line of its own."""
        casting_list = self._dataset.casting_list(name)
        created = [c for c in context.created_castings if c.casting_list == name]
        if not created:
            return casting_list

        lines = list(casting_list.lines)
        for casting in created:
            entry = CastingEntry(name=casting.name, level=casting.level)
            line = next(
                (
                    i
                    for i, line in enumerate(lines)
                    if any(e.name == casting.follows for e in line.entries)
                ),
                None,
            )
            if casting.follows is None or line is None:
                lines.append(CastingLine(entries=[entry]))
            else:
                lines[line] = CastingLine(entries=[*lines[line].entries, entry])

        return casting_list.model_copy(update={"lines": lines})

    # The purchase ----------------------------------------------------------------

    def target(self, purchase: Purchase, context: PricingContext) -> Target:
        """The race-table row and level a purchase is for."""
        race = self.race(context)
        if isinstance(purchase, SkillPurchase):
            row = find_row(race, purchase.skill)
            order_list = None
            if skill_base_name(row.skill) in ORDER_SKILLS:
                if purchase.casting_list is None:
                    raise ValueError(f"{row.skill} needs the casting_list it is for")

                self._dataset.casting_list(purchase.casting_list)  # must exist
                order_list = purchase.casting_list

            count = purchase.principles
            if count is None and order_list and row.skill in PRINCIPLE_SKILLS:
                count = len(principles(order_list))  # a Sect counts as one

            return Target(
                row=row,
                level=purchase.level,
                principles=count,
                weapon_chain=weapon_chain(purchase.detail),
                order_list=order_list,
                detail=purchase.detail,
            )

        if isinstance(purchase, CastingPurchase):
            casting_list = self.casting_list(purchase.casting_list, context)
            entry = casting_list.entry(purchase.entry)
            skill = (
                SkillName.LEARN_SPELL
                if casting_list.casting_kind is CastingKind.SPELL
                else SkillName.LEARN_MIRACLE
            )
            order_list = purchase.order_list or (
                casting_list.extends[0] if casting_list.extends else casting_list.name
            )
            return Target(
                row=find_row(race, skill),
                level=entry.level,
                order_list=order_list,
                casting=(casting_list, entry.name),
            )

        if isinstance(purchase, StatPurchase):
            return Target(row=find_row(race, THRESHOLD_SKILLS[purchase.stat]), level=0)

        return Target(row=find_row(race, purchase.skill), level=0)  # combined

    def covers(
        self, effect: Effect, target: Target, race: Race, context: PricingContext
    ) -> bool:
        """Whether an effect's skill / casting selectors cover a target (ignoring
        level caps, which depend on the effect type)."""
        skills = getattr(effect, "skills", None)
        castings: CastingSelector | None = getattr(effect, "castings", None)
        if target.casting is not None:
            return castings is not None and casting_matches(
                castings, *target.casting, primary_school=self.primary_school(context)
            )

        if skills is None:
            return False

        if target.row.skill not in self.skills_of(skills, race):
            return False

        if skills.max_level is not None and target.level > skills.max_level:
            return False

        if skills.details and detail_name(target.detail) not in skills.details:
            return False

        if skills.for_castings is not None and not self._for_castings(
            skills.for_castings, target, context
        ):
            return False

        if castings is not None and castings.lists and target.order_list is not None:
            parent = self._dataset.casting_list(target.order_list)
            return bool(lists_of(parent) & set(castings.lists))

        return True

    def _for_castings(
        self, selector: CastingSelector, target: Target, context: PricingContext
    ) -> bool:
        """Whether a skill purchase is for castings a selector covers: an Adept's
        chain, or a ritual / Runes skill's list (no chain: the whole list)."""
        primary = self.primary_school(context)
        detail = target.detail
        if isinstance(detail, AdeptDetail) and detail.casting_list and detail.chain:
            casting_list = self._dataset.casting_list(detail.casting_list)
            return casting_matches(
                selector, casting_list, detail.chain, primary_school=primary
            )

        if target.order_list is None or selector.chains:
            return False

        casting_list = self._dataset.casting_list(target.order_list)
        lists = lists_of(casting_list)
        if selector.lists:
            return bool(lists & set(selector.lists))

        return selector.own_primary_school and primary in lists


# Helpers -------------------------------------------------------------------------


def find_row(race: Race, skill: str) -> SkillCost:
    """A race-table row by name, with or without "(per level)"."""
    row = _rows(race).get(skill_base_name(skill))
    if row is None:
        raise KeyError(f"{race.name} has no skill {skill!r}")

    return row


_ROWS: dict[int, tuple[Race, dict[str, SkillCost]]] = {}
"""Each race table's rows by base name, by race id (with the race itself, kept alive
so its id can't be reused by another object)."""


def _rows(race: Race) -> dict[str, SkillCost]:
    """A race table's rows by base name (built once per race: rows are looked up for
    every purchase)."""
    cached = _ROWS.get(id(race))
    if cached is not None and cached[0] is race:
        return cached[1]

    rows: dict[str, SkillCost] = {}
    for row in race.skills:  # the first row of a name, as a scan would find
        rows.setdefault(skill_base_name(row.skill), row)

    _ROWS[id(race)] = (race, rows)
    return rows


def detail_name(detail: Detail | None) -> str | None:
    """The name a skill selector's `details` matches: a background skill's name, or
    an Adept ability."""
    if isinstance(detail, BackgroundDetail):
        return detail.name

    if isinstance(detail, AdeptDetail):
        return detail.ability

    return None


def lists_of(casting_list: CastingList) -> set[str]:
    """A list's name and the lists it extends (a guild list counts as part of them)."""
    return {casting_list.name, *casting_list.extends}


def casting_matches(
    selector: CastingSelector,
    casting_list: CastingList,
    entry: str,
    *,
    primary_school: str | None,
) -> bool:
    """Whether a casting selector covers one entry of a list."""
    lists = lists_of(casting_list)
    if (
        selector.casting_kind is not None
        and casting_list.casting_kind is not selector.casting_kind
    ):
        return False

    if selector.chains and chain_name(entry) not in {
        chain_name(c) for c in selector.chains
    }:
        return False

    if selector.lists:
        return bool(lists & set(selector.lists))

    if selector.own_primary_school:
        return primary_school is not None and primary_school in lists

    if selector.other_than_primary_school:
        return (
            casting_list.list_kind is CastingListKind.SCHOOL
            and primary_school not in lists
        )

    return bool(selector.chains)


def _unfold(
    effects: list[Effect], membership: GuildMembership
) -> Iterator[tuple[Effect, tuple[ChoiceValue, ...]]]:
    """Effects with choices replaced by the effects of each pick: its option's, and
    the choice's own, with the values the pick named."""
    for effect in effects:
        if not isinstance(effect, Choice):
            yield effect, ()
            continue

        for option, value in _picks(effect, membership):
            chosen = () if value is None else (value,)
            own = option.effects if option is not None else []
            for inner, inner_chosen in _unfold([*own, *effect.effects], membership):
                yield inner, inner_chosen or chosen


def _picks(
    choice: Choice, membership: GuildMembership
) -> list[tuple[ChoiceOption | None, ChoiceValue | None]]:
    """Each pick of a choice: its option (None for a choice with only a value) and
    its value (None for a choice without one)."""
    labels = membership.choices.get(choice.id, [])
    values = membership.values.get(choice.id, [])
    options = {o.label: o for o in choice.options}
    count = max(len(labels), len(values))
    return [
        (
            options.get(labels[i]) if i < len(labels) else None,
            values[i] if i < len(values) else None,
        )
        for i in range(count)
        if not (choice.options and (i >= len(labels) or labels[i] not in options))
    ]


def value_covers(value: ChoiceValue, target: Target) -> bool:
    """Whether a pick's value names this purchase: the skill (at the list and level,
    if given), or a casting of the chain or level, in the list. A chain is the chain
    itself, not its mass versions (R127)."""
    if target.casting is not None:
        casting_list, entry = target.casting
        lists = {casting_list.name, *casting_list.extends}
        return (
            value.skill is None
            and value.casting_list in lists
            and (value.chain is None or chain_name(entry) == chain_name(value.chain))
            and (value.level is None or target.level == value.level)
        )

    return (
        value.skill is not None
        and skill_base_name(target.row.skill) == skill_base_name(value.skill)
        and value.casting_list in (None, target.order_list)
        and value.level in (None, target.level)
    )


def _applies_now(
    effect: Effect, context: PricingContext, membership: GuildMembership
) -> bool:
    """Whether an effect's timing, class and choice conditions are met."""
    if (
        effect.from_guild_rank is not None
        and membership.guild_rank < effect.from_guild_rank
    ):
        return False

    if effect.from_rank is not None and context.rank < effect.from_rank:
        return False

    if effect.classes and not set(effect.classes) & set(context.classes):
        return False

    required = effect.requires_choice
    return required is None or required.option in membership.choices.get(
        required.id, []
    )


def _declared_choices(curation: GuildCuration) -> dict[str, Choice]:
    """Every choice a guild offers (declared once, or inside any item), by id."""

    def walk(effects: list[Effect]) -> Iterator[Choice]:
        """Every choice among the effects, and inside their options."""
        for effect in effects:
            if isinstance(effect, Choice):
                yield effect
                for option in effect.options:
                    yield from walk(option.effects)

    items = [
        *curation.bonuses,
        *curation.advanced_training,
        *curation.requirements,
        *curation.restrictions,
    ]
    for subtype in curation.subtypes.values():
        items += subtype.bonuses
        for option_items in subtype.options.values():
            items += option_items

    choices = [*curation.choices, *(c for i in items for c in walk(i.effects))]
    return {c.id: c for c in choices}


def _check_choices(
    curation: GuildCuration,
    membership: GuildMembership,
    context: PricingContext,
    dataset: DataSet,
) -> None:
    """Refuse picks the guild doesn't allow (unknown options, options for other
    classes, more picks than the choice's count), so a slip can't silently change a
    price."""
    declared = _declared_choices(curation)
    for choice_id in {*membership.choices, *membership.values}:
        choice = declared.get(choice_id)
        if choice is None:
            raise ValueError(f"{curation.guild} has no choice {choice_id!r}")

        picks = membership.choices.get(choice_id, [])
        values = membership.values.get(choice_id, [])
        _check_values(curation.guild, choice, picks, values, dataset)
        if (
            choice.from_guild_rank is not None
            and membership.guild_rank < choice.from_guild_rank
        ):
            raise ValueError(
                f"{curation.guild} choice {choice_id!r} is made from Guild Rank "
                f"{choice.from_guild_rank}"
            )

        if choice.from_rank is not None and context.rank < choice.from_rank:
            raise ValueError(
                f"{curation.guild} choice {choice_id!r} is made from Rank "
                f"{choice.from_rank}"
            )

        options = {o.label: o for o in choice.options}
        for pick in picks:
            option = options.get(pick)
            if option is None:
                raise ValueError(
                    f"{curation.guild} choice {choice_id!r} has no option {pick!r} "
                    f"(options: {sorted(options)})"
                )

            if option.classes and not set(option.classes) & set(context.classes):
                raise ValueError(
                    f"{curation.guild} option {pick!r} is only for {option.classes}"
                )

        made = max(len(picks), len(values))
        allowed = amount_value(choice.count, membership.guild_rank, context.rank)
        if choice.count_from is None and made > allowed:
            raise ValueError(
                f"{curation.guild} choice {choice_id!r} allows {allowed} pick(s) at "
                f"Guild Rank {membership.guild_rank}, not {made}"
            )


def _check_values(
    guild: str,
    choice: Choice,
    picks: list[str],
    values: list[ChoiceValue],
    dataset: DataSet,
) -> None:
    """Refuse values a choice doesn't take, or that don't say what it needs."""
    where = f"{guild} choice {choice.id!r}"
    if choice.value is None:
        if values:
            raise ValueError(f"{where} takes no value")

        return

    if choice.options and len(values) != len(picks):
        raise ValueError(f"{where}: each pick needs an option and a value")

    for value in values:
        problem = _value_problem(choice, value, dataset)
        if problem is not None:
            raise ValueError(f"{where}: {problem}")


def _value_problem(choice: Choice, value: ChoiceValue, dataset: DataSet) -> str | None:
    """What a value lacks for its choice's kind (None: nothing)."""
    if choice.level is not None and value.level is None:
        return "say the level"

    if choice.value is ValueKind.TEXT:
        return None if value.text else "say what is chosen"

    if value.casting_list is not None:
        try:
            casting_list = dataset.casting_list(value.casting_list)
        except KeyError:
            return f"no casting list {value.casting_list!r}"

        names = {
            chain_name(e.name) for line in casting_list.lines for e in line.entries
        }
        if value.chain is not None and chain_name(value.chain) not in names:
            return f"{value.casting_list} has no chain {value.chain!r}"

    if choice.value is ValueKind.CHAIN:
        if value.casting_list is None or value.chain is None:
            return "say the casting list and chain"

        return None

    if value.skill is None and value.casting_list is None:
        return "say the skill, chain or level"

    return None
