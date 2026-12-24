"""What pricing and access checks share: the guild effects in force for a character,
what a purchase is (its race-table row, level and casting), and selector matching.

Only the guild the character currently belongs to counts (user ruling). OutKingdom
characters can't join guilds; their class section (e.g. "Amazon Outrider") is curated
like a guild and is always in force for them.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from ..rules.castings import CastingKind, CastingList, CastingListKind
from ..rules.curation import CuratedItem, Curation, GuildCuration
from ..rules.dataset import DataSet
from ..rules.effects import CastingSelector, Choice, Effect, amount_value
from ..rules.guilds import GuildKind
from ..rules.models import Race, SkillCost
from ..rules.names import chain_name, skill_base_name
from ..rules.paths import principles
from ..rules.selectors import resolve_skills
from .context import (
    THRESHOLD_SKILLS,
    CastingPurchase,
    GuildMembership,
    PricingContext,
    Purchase,
    SkillPurchase,
    StatPurchase,
)
from .details import weapon_chain

ORDER_SKILLS = (
    "Magic Ritual",
    "Enchant Item",
    "Religious Ceremony",
    "Consecrate Item",
)
"""School / Sect dependent skills with a level, priced with the order surcharge. Read /
Write Runes is school-dependent too but has no level, so no surcharge (user ruling)."""

PRINCIPLE_SKILLS = ("Religious Ceremony", "Consecrate Item")
"""Skills priced `p x (n + l)`, p being the number of Principles of the Path they're
for (Religion page; a Sect counts as one). Learnt for the character's own Path or
Sect only (Skills (New))."""


@dataclass(frozen=True)
class ActiveEffect:
    """A guild effect in force for the character, with the site text it came from."""

    effect: Effect
    source: str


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

        _check_choices(curation, membership, context)
        return Section(curation, membership)

    def class_section(self, context: PricingContext) -> str | None:
        """An OutKingdom character's class section (e.g. "Barbarian Shamans")."""
        for guild in self._dataset.guilds:
            if (
                guild.kind is GuildKind.OUTKINGDOM_CLASS
                and guild.name.startswith(f"{context.race} ")
                and context.classes[0] in guild.name
            ):
                return guild.name

        return None

    def effects(
        self, context: PricingContext, sections: tuple[str, ...] = ("bonuses",)
    ) -> list[ActiveEffect]:
        """The effects in force from these parts of the guild ("bonuses",
        "advanced_training", "requirements", "restrictions"); a subtype's bonuses count
        as bonuses."""
        section = self.section(context)
        if section is None:
            return []

        return list(self._section_effects(section, context, sections))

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
            for effect in _unfold(item.effects, membership):
                if _applies_now(effect, context, membership):
                    yield ActiveEffect(effect, item.text)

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

    # The purchase ----------------------------------------------------------------

    def target(self, purchase: Purchase, race: Race) -> Target:
        """The race-table row and level a purchase is for."""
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
            )

        if isinstance(purchase, CastingPurchase):
            casting_list = self._dataset.casting_list(purchase.casting_list)
            entry = casting_list.entry(purchase.entry)
            skill = (
                "Learn Spell"
                if casting_list.casting_kind is CastingKind.SPELL
                else "Learn Miracle"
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

        if target.row.skill not in resolve_skills(
            skills, race, self._curation.skill_groups
        ):
            return False

        if castings is not None and castings.lists and target.order_list is not None:
            parent = self._dataset.casting_list(target.order_list)
            return bool(lists_of(parent) & set(castings.lists))

        return True


# Helpers -------------------------------------------------------------------------


def find_row(race: Race, skill: str) -> SkillCost:
    """A race-table row by name, with or without "(per level)"."""
    wanted = skill_base_name(skill)
    for row in race.skills:
        if skill_base_name(row.skill) == wanted:
            return row

    raise KeyError(f"{race.name} has no skill {skill!r}")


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


def _unfold(effects: list[Effect], membership: GuildMembership) -> Iterator[Effect]:
    """Effects with choices replaced by the effects of the options picked."""
    for effect in effects:
        if isinstance(effect, Choice):
            picked = membership.choices.get(effect.id, [])
            for option in effect.options:
                if option.label in picked:
                    yield from _unfold(option.effects, membership)
        else:
            yield effect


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
    curation: GuildCuration, membership: GuildMembership, context: PricingContext
) -> None:
    """Refuse picks the guild doesn't allow (unknown options, options for other
    classes, more picks than the choice's count), so a slip can't silently change a
    price."""
    declared = _declared_choices(curation)
    for choice_id, picks in membership.choices.items():
        choice = declared.get(choice_id)
        if choice is None:
            raise ValueError(f"{curation.guild} has no choice {choice_id!r}")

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

        allowed = amount_value(choice.count, membership.guild_rank, context.rank)
        if len(picks) > allowed:
            raise ValueError(
                f"{curation.guild} choice {choice_id!r} allows {allowed} pick(s) at "
                f"Guild Rank {membership.guild_rank}, not {len(picks)}"
            )
