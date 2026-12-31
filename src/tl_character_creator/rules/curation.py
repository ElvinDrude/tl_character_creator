"""The hand-curated overlay: machine-readable effects for each guild's text.

Layout (`data/curated/`, hand-written, never touched by the extractor):

- `skill_groups.yaml`: `SkillGroups`
- `guilds/<guild>.yaml`: `GuildCuration`, one per guild; or a list of them, for
  sections that share most of their text (the Amazon and Barbarian classes), with
  the shared items written once as YAML anchors and aliases
- `guild_groups/<group>.yaml`: `GroupCuration` (e.g. the Defender ranks)
- `adepts.yaml`: `AdeptCuration` per Adept skill: what the Skills page's Adept
  prerequisites mean (`adepts`)
- `hero_abilities.yaml`: `HeroAbilityCuration`, the known Hero Abilities: the example
  page's and any the Character Refs create (`hero_abilities`)

Each curated item quotes the site text it describes. `check_curation` compares
the overlay with the extracted guild data and reports:

- **stale**: curated text no longer on the site (review it after a rules change),
- **uncurated**: site text with no curated entry yet,
- **invalid**: effects naming skills, chains, groups or lists that don't exist.

Run `python -m tl_character_creator.rules` for the report.
"""

from __future__ import annotations

from collections.abc import Iterator
from enum import StrEnum
from pathlib import Path
from typing import Any, cast

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

from .adepts import AdeptCuration, check_adepts
from .casting_effects import CastingEffects, check_casting_effects
from .castings import CastingListKind
from .changelog import ChangedItem, RulesChange
from .dataset import DataSet
from .effects import (
    CastingListAccess,
    Choice,
    CostAsClass,
    CostMultiplier,
    DedicatedWeapon,
    Effect,
    ExtraCastings,
    FreeSkill,
    InBackground,
    OrderSurcharge,
    RequirePath,
    RequireRace,
    Title,
    TrainingFromGuild,
)
from .frozen import FrozenModel
from .guilds import Guild
from .hero_abilities import HeroAbilityCuration, check_hero_abilities
from .loading import BUNDLED_DATA_DIR, read_yaml
from .selectors import SkillGroups, resolve_castings, resolve_skills

BUNDLED_CURATION_DIR = BUNDLED_DATA_DIR / "curated"


class CuratedItem(FrozenModel):
    """The effects of one piece of site text (a bonus, training item, ...)."""

    text: str
    """The site text, exactly as extracted."""
    effects: list[Effect]
    note: str | None = None
    """Why it's curated this way (an interpretation, or "nothing to model")."""


class SubtypeCuration(FrozenModel):
    """Curated effects for a guild subtype and its named options."""

    bonuses: list[CuratedItem] = Field(default_factory=list[CuratedItem])
    options: dict[str, list[CuratedItem]] = Field(
        default_factory=dict[str, list[CuratedItem]]
    )


class GuildPart(StrEnum):
    """The parts of a guild page whose items are curated (`GuildCuration`'s
    fields)."""

    BONUSES = "bonuses"
    ADVANCED_TRAINING = "advanced_training"
    REQUIREMENTS = "requirements"
    RESTRICTIONS = "restrictions"


class GuildCuration(FrozenModel):
    """Curated effects for one guild."""

    guild: str
    bonuses: list[CuratedItem] = Field(default_factory=list[CuratedItem])
    advanced_training: list[CuratedItem] = Field(default_factory=list[CuratedItem])
    requirements: list[CuratedItem] = Field(default_factory=list[CuratedItem])
    restrictions: list[CuratedItem] = Field(default_factory=list[CuratedItem])
    subtypes: dict[str, SubtypeCuration] = Field(
        default_factory=dict[str, SubtypeCuration]
    )
    choices: list[Choice] = Field(default_factory=list[Choice])
    """Choices made once and referred to by several effects (`requires_choice`)."""

    def part(self, part: GuildPart) -> list[CuratedItem]:
        """The curated items of one part of the guild page."""
        parts = {
            GuildPart.BONUSES: self.bonuses,
            GuildPart.ADVANCED_TRAINING: self.advanced_training,
            GuildPart.REQUIREMENTS: self.requirements,
            GuildPart.RESTRICTIONS: self.restrictions,
        }
        return parts[part]

    def items(self) -> Iterator[tuple[str, CuratedItem]]:
        """Every curated item, with where it is ("Druids / Tree / Oak")."""
        for part in GuildPart:
            for item in self.part(part):
                yield f"{self.guild} / {part}", item

        for subtype_name, sub in self.subtypes.items():
            for item in sub.bonuses:
                yield f"{self.guild} / {subtype_name}", item

            for option_name, items in sub.options.items():
                for item in items:
                    yield f"{self.guild} / {subtype_name} / {option_name}", item

    def training_choices(self) -> dict[str, Choice]:
        """The choices in the guild's Advanced Training, by id (e.g. the Wardens'
        on-joining magic or miracle access): a guild given this one's Advanced Training
        (`TrainingFromGuild`, e.g. an Archer's other Branch) makes them too (R239)."""
        return {
            effect.id: effect
            for item in self.advanced_training
            for effect in all_effects(item.effects)
            if isinstance(effect, Choice)
        }

    def choices_by_id(self) -> dict[str, Choice]:
        """Every choice the guild offers (declared once, or inside any item), by id."""
        inline = [
            effect
            for _, item in self.items()
            for effect in all_effects(item.effects)
            if isinstance(effect, Choice)
        ]
        return {c.id: c for c in [*self.choices, *inline]}


class TrackRules(FrozenModel):
    """How promotion works on one track of a guild group's ranks (Defenders page)."""

    request: bool = False
    """Promotion must be requested from the Character Ref (Defender officers)."""
    purchasable: bool = False
    """A title can be bought with Groats: no superior equipment, and every later
    promotion on the track must be bought too."""
    style_choice: str | None = None
    """A choice whose abilities restart at the track's first title when it's changed
    (a Defender officer's Inspire / Self Preservation)."""


class GroupCuration(FrozenModel):
    """Curated effects for a guild group's ranks (rank title -> items)."""

    group: str
    untitled: str
    """The rank of a member with no title, which a demotion can go down to (the
    Defenders' Private; user ruling)."""
    ranks: dict[str, list[CuratedItem]]
    tracks: dict[str, TrackRules] = Field(default_factory=dict[str, TrackRules])
    """Track name (as on the site) -> its promotion rules."""
    choices: list[Choice] = Field(default_factory=list[Choice])
    """Choices made once and referred to by several effects (`requires_choice`),
    e.g. a Defender officer's Inspire or Self Preservation."""


class Curation(FrozenModel):
    """The whole overlay."""

    skill_groups: SkillGroups
    guilds: list[GuildCuration]
    groups: list[GroupCuration]
    adepts: list[AdeptCuration]
    hero_abilities: list[HeroAbilityCuration]
    rules_changes: list[RulesChange]
    """Things renamed or removed by rules changes (`changelog`)."""
    casting_effects: list[CastingEffects]
    """What castings do to combat values (`casting_effects`)."""
    _changes_by_name: dict[tuple[ChangedItem, str], list[RulesChange]] = PrivateAttr(
        default_factory=dict[tuple[ChangedItem, str], list[RulesChange]]
    )
    """The rules changes by (item, old name): every purchase is looked up."""

    def model_post_init(self, context: object, /) -> None:
        """Index the rules changes by (item, old name)."""
        for change in self.rules_changes:
            self._changes_by_name.setdefault((change.item, change.old), []).append(
                change
            )

    def changes_named(self, item: ChangedItem, old: str) -> list[RulesChange]:
        """The rules changes of something by its old name, in the map's order."""
        return self._changes_by_name.get((item, old), [])

    def guild(self, name: str) -> GuildCuration | None:
        """A guild's (or OutKingdom class section's) curated effects, if curated."""
        return next((g for g in self.guilds if g.guild == name), None)

    def group(self, name: str | None) -> GroupCuration | None:
        """A guild group's curation (e.g. the Defenders' ranks), if curated."""
        return next((g for g in self.groups if g.group == name), None)

    def adept(self, name: str) -> AdeptCuration | None:
        """An Adept skill's curated rules (e.g. Weapon Adept's abilities), if any."""
        return next((a for a in self.adepts if a.adept == name), None)

    def hero_ability(self, name: str) -> HeroAbilityCuration | None:
        """A known Hero Ability, by name (None: text only)."""
        return next((h for h in self.hero_abilities if h.name == name), None)

    def effects_of(self, casting_list: str, casting: str) -> CastingEffects | None:
        """A listed casting's curated effects, by its description's title on a list
        (not a player-created casting's), if any."""
        return next(
            (
                e
                for e in self.casting_effects
                if e.casting == casting and casting_list in e.lists and not e.created
            ),
            None,
        )


class CurationReport(BaseModel):
    """Differences between the overlay and the extracted guild text (built up by
    `check_curation`, so not frozen)."""

    model_config = ConfigDict(extra="forbid")

    stale: list[str] = Field(default_factory=list[str])
    uncurated: list[str] = Field(default_factory=list[str])
    invalid: list[str] = Field(default_factory=list[str])


def _read_guild_files(directory: Path) -> list[Any]:
    """The guild curations in a folder: one per file, or a list in one file."""
    guilds: list[Any] = []
    for path in sorted(directory.glob("*.yaml")):
        content = read_yaml(path)
        if isinstance(content, list):
            guilds += cast(list[Any], content)
        else:
            guilds.append(content)

    return guilds


def load_curation(directory: Path = BUNDLED_CURATION_DIR) -> Curation:
    """Load and validate the overlay directory."""
    return Curation.model_validate(
        {
            "skill_groups": read_yaml(directory / "skill_groups.yaml"),
            "guilds": _read_guild_files(directory / "guilds"),
            "groups": [
                read_yaml(p)
                for p in sorted((directory / "guild_groups").glob("*.yaml"))
            ],
            "adepts": read_yaml(directory / "adepts.yaml"),
            "hero_abilities": read_yaml(directory / "hero_abilities.yaml"),
            "rules_changes": read_yaml(directory / "rules_changes.yaml"),
            "casting_effects": read_yaml(directory / "casting_effects.yaml"),
        }
    )


def _compare(
    where: str, extracted: list[str], curated: list[CuratedItem], report: CurationReport
) -> None:
    """Record stale, uncurated and duplicated texts for one list of site text."""
    texts = [item.text for item in curated]
    for text in {t for t in texts if texts.count(t) > 1}:
        report.invalid.append(f"{where}: curated twice: {text!r}")

    report.stale.extend(f"{where}: {t!r}" for t in texts if t not in extracted)
    report.uncurated.extend(f"{where}: {t!r}" for t in extracted if t not in texts)


def _compare_guild(
    guild: Guild, curation: GuildCuration, report: CurationReport
) -> None:
    """Compare one guild's curated items with its extracted text."""
    name = guild.name
    _compare(
        f"{name} / bonuses", [b.text for b in guild.bonuses], curation.bonuses, report
    )
    for part in (
        GuildPart.ADVANCED_TRAINING,
        GuildPart.REQUIREMENTS,
        GuildPart.RESTRICTIONS,
    ):
        extracted: list[str] = [item.text for item in getattr(guild, part)]
        _compare(f"{name} / {part}", extracted, curation.part(part), report)

    subtypes = {s.name: s for s in guild.subtypes}
    for subtype_name, sub in curation.subtypes.items():
        if subtype_name not in subtypes:
            report.stale.append(f"{name}: no subtype {subtype_name!r}")
            continue

        subtype = subtypes[subtype_name]
        where = f"{name} / {subtype_name}"
        _compare(
            f"{where} / bonuses", [b.text for b in subtype.bonuses], sub.bonuses, report
        )
        options = {o.name: o for o in subtype.options}
        for option_name, items in sub.options.items():
            if option_name not in options:
                report.stale.append(f"{where}: no option {option_name!r}")
                continue

            _compare(
                f"{where} / {option_name}", options[option_name].bonuses, items, report
            )

    for subtype in guild.subtypes:
        if subtype.name not in curation.subtypes:
            report.uncurated.append(f"{name}: subtype {subtype.name!r}")


def all_effects(effects: list[Effect]) -> Iterator[Effect]:
    """Every effect, including those inside choices (each option's, and the choice's
    own, which come with any pick)."""
    for effect in effects:
        yield effect
        if isinstance(effect, Choice):
            yield from all_effects(effect.effects)
            for option in effect.options:
                yield from all_effects(option.effects)


def _check_effect(
    effect: Effect, dataset: DataSet, groups: SkillGroups, guild: Guild | None
) -> list[str]:
    """Problems with one effect: unknown skills, castings, lists or classes, or a
    title taken from group ranks when the guild's group has none."""
    race = dataset.races[0]  # every race has the same skill names
    list_names = {c.name for c in dataset.castings}
    class_names = {c for r in dataset.races for c in r.classes}
    problems: list[str] = []
    skill_selectors = [getattr(effect, "skills", None)]
    if isinstance(effect, FreeSkill) and effect.choose is not None:
        skill_selectors.append(effect.choose.skills)

    casting_selectors = [getattr(effect, "castings", None)]
    for selector in skill_selectors:
        if selector is not None:
            casting_selectors.append(selector.for_castings)
            try:
                resolve_skills(selector, race, groups)
            except ValueError as error:
                problems.append(str(error))

    for casting_selector in casting_selectors:
        if casting_selector is not None:
            try:
                resolve_castings(casting_selector, dataset.castings)
            except ValueError as error:
                problems.append(str(error))

    lists: list[str] = []
    if isinstance(effect, CastingListAccess | ExtraCastings | DedicatedWeapon):
        lists = [effect.casting_list]
    elif isinstance(effect, OrderSurcharge):
        lists = effect.lists
    elif isinstance(effect, FreeSkill) and effect.casting_list is not None:
        lists = [effect.casting_list]

    problems += [f"unknown casting list {n!r}" for n in lists if n not in list_names]
    backgrounds: list[str] = []
    if isinstance(effect, FreeSkill) and effect.background is not None:
        backgrounds = [effect.background.name]
    elif isinstance(effect, InBackground):
        backgrounds = effect.names

    problems += [
        f"unknown background skill {n!r}"
        for n in backgrounds
        if n not in dataset.background_skills
    ]
    classes = list(effect.classes)
    if isinstance(effect, CostAsClass):
        classes.append(effect.as_class)

    if isinstance(effect, CostMultiplier) and effect.floor_class is not None:
        classes.append(effect.floor_class)

    problems += [f"unknown class {c!r}" for c in classes if c not in class_names]
    if isinstance(effect, RequirePath):
        paths = {
            c.name for c in dataset.castings if c.list_kind is CastingListKind.PATH
        } | {"Nature"}
        problems += [f"unknown Path {p!r}" for p in effect.paths if p not in paths]

    if isinstance(effect, RequireRace):
        races = {r.name for r in dataset.races}
        problems += [f"unknown race {r!r}" for r in effect.races if r not in races]

    if isinstance(effect, TrainingFromGuild):
        if effect.guild not in {g.name for g in dataset.guilds}:
            problems.append(f"unknown guild {effect.guild!r}")

    if isinstance(effect, Title) and effect.from_group_ranks:
        group = guild.group if guild else None
        if group is None or not dataset.guild_group(group).ranks:
            problems.append(
                "title from group ranks, but the guild's group has no ranks"
            )

    return problems


def _group_items(curation: GroupCuration) -> Iterator[tuple[str, CuratedItem]]:
    """Every curated item of a guild group's ranks, with where it is."""
    for title, items in curation.ranks.items():
        for item in items:
            yield f"{curation.group} / {title}", item


def _compare_text(dataset: DataSet, curation: Curation, report: CurationReport) -> None:
    """First pass: curated text against site text (stale and uncurated entries)."""
    guilds = {g.name: g for g in dataset.guilds}
    for guild_curation in curation.guilds:
        guild = guilds.get(guild_curation.guild)
        if guild is None:
            report.stale.append(f"no guild {guild_curation.guild!r}")
        else:
            _compare_guild(guild, guild_curation, report)

    curated_guilds = {c.guild for c in curation.guilds}
    report.uncurated += [
        f"{g.name}: not curated" for g in dataset.guilds if g.name not in curated_guilds
    ]

    group_ranks = {g.name: {r.title: r for r in g.ranks} for g in dataset.guild_groups}
    for group_curation in curation.groups:
        ranks = group_ranks.get(group_curation.group)
        if ranks is None:
            report.stale.append(f"no guild group {group_curation.group!r}")
            continue

        for title, items in group_curation.ranks.items():
            if title not in ranks:
                report.stale.append(f"{group_curation.group}: no rank {title!r}")
                continue

            where = f"{group_curation.group} / {title}"
            _compare(where, [b.text for b in ranks[title].bonuses], items, report)

        report.uncurated += [
            f"{group_curation.group}: rank {title!r}"
            for title, rank in ranks.items()
            if rank.bonuses and title not in group_curation.ranks
        ]
        tracks = {r.track for r in ranks.values()}
        report.stale += [
            f"{group_curation.group}: no track {track!r}"
            for track in group_curation.tracks
            if track not in tracks
        ]
        choice_ids = {c.id for c in group_curation.choices}
        report.invalid += [
            f"{group_curation.group}: unknown style choice {rules.style_choice!r}"
            for rules in group_curation.tracks.values()
            if rules.style_choice is not None and rules.style_choice not in choice_ids
        ]

    curated_groups = {c.group for c in curation.groups}
    report.uncurated += [
        f"{name}: ranks not curated"
        for name, ranks in group_ranks.items()
        if name not in curated_groups and any(r.bonuses for r in ranks.values())
    ]


def _declared_choices(curation: Curation) -> tuple[dict[str, set[str]], list[str]]:
    """Every choice in the overlay (declared in `choices` or inline as an effect):
    id -> option labels, plus any ids given two different definitions.

    The same definition may appear more than once, where class sections share their
    curation through YAML aliases (the Amazon classes' Fabled Enemy).
    """
    choices: list[Choice] = [c for g in curation.guilds for c in g.choices]
    choices += [c for g in curation.groups for c in g.choices]
    items = [i for g in curation.guilds for _, i in g.items()]
    items += [i for g in curation.groups for _, i in _group_items(g)]
    choices += [
        e for item in items for e in all_effects(item.effects) if isinstance(e, Choice)
    ]
    by_id: dict[str, list[Choice]] = {}
    for choice in choices:
        by_id.setdefault(choice.id, []).append(choice)

    repeated = sorted(i for i, same in by_id.items() if any(c != same[0] for c in same))
    return {c.id: {o.label for o in c.options} for c in choices}, repeated


def _dedication_problem(effect: Effect, curation: Curation) -> str | None:
    """A dedicated weapon's casting with no curated effects, if it is one: the weapon
    damage needs them."""
    if not isinstance(effect, DedicatedWeapon) or curation.effects_of(
        effect.casting_list, effect.casting
    ):
        return None

    return f"{effect.casting!r} on {effect.casting_list} has no curated casting effects"


def _choice_problem(effect: Effect, declared: dict[str, set[str]]) -> str | None:
    """A `requires_choice` naming an undeclared choice or option, if any."""
    needed = effect.requires_choice
    if needed is None:
        return None

    if needed.id not in declared:
        return f"requires undeclared choice {needed.id!r}"

    if needed.option not in declared[needed.id]:
        return f"choice {needed.id!r} has no option {needed.option!r}"

    return None


_PATH_REQUIREMENT = "follower of the Path"
"""Requirement wording that must be curated as a `require_path` (a hard block)."""


def _missing_path_requirements(curation: Curation) -> list[str]:
    """Requirements saying "be a follower of the Path of ..." without `require_path`."""
    return [
        f"{c.guild} / requirements: {item.text!r}: needs a require_path effect"
        for c in curation.guilds
        for item in c.requirements
        if _PATH_REQUIREMENT in item.text
        and not any(isinstance(e, RequirePath) for e in item.effects)
    ]


def check_curation(dataset: DataSet, curation: Curation) -> CurationReport:
    """Compare the overlay with the extracted guild data (see module docstring)."""
    report = CurationReport()
    _compare_text(dataset, curation, report)
    stale, uncurated, invalid = check_adepts(
        dataset, curation.adepts, curation.skill_groups
    )
    report.stale += stale
    report.uncurated += uncurated
    report.invalid += invalid
    stale, uncurated, invalid = check_hero_abilities(
        dataset.hero_ability_examples,
        curation.hero_abilities,
        {a.adept for a in dataset.adept_abilities},
    )
    report.stale += stale
    report.uncurated += uncurated
    report.invalid += invalid
    stale, uncurated, invalid = check_casting_effects(dataset, curation.casting_effects)
    report.stale += stale
    report.uncurated += uncurated
    report.invalid += invalid
    report.invalid += _missing_path_requirements(curation)

    declared, repeated = _declared_choices(curation)
    report.invalid += [f"choice id defined differently twice: {i!r}" for i in repeated]
    guilds = {g.name: g for g in dataset.guilds}
    located: list[tuple[str, CuratedItem, Guild | None]] = [
        (where, item, guilds.get(g.guild))
        for g in curation.guilds
        for where, item in g.items()
    ]
    located += [(w, i, None) for g in curation.groups for w, i in _group_items(g)]
    for where, item, guild in located:
        for effect in all_effects(item.effects):
            problems = _check_effect(effect, dataset, curation.skill_groups, guild)
            problems += [
                problem
                for problem in (
                    _choice_problem(effect, declared),
                    _dedication_problem(effect, curation),
                )
                if problem is not None
            ]

            report.invalid += [f"{where}: {item.text!r}: {p}" for p in problems]

    declarations = [c for g in curation.guilds for c in g.choices]
    declarations += [c for g in curation.groups for c in g.choices]
    class_names = {c for r in dataset.races for c in r.classes}
    inline = [e for _, i, _ in located for e in all_effects(i.effects)]
    for choice in [*declarations, *(e for e in inline if isinstance(e, Choice))]:
        for option in choice.options:
            report.invalid += [
                f"choice {choice.id!r} option {option.label!r}: unknown class {c!r}"
                for c in option.classes
                if c not in class_names
            ]

    for choice in declarations:
        for effect in all_effects([choice]):
            problems = _check_effect(effect, dataset, curation.skill_groups, None)
            report.invalid += [f"choice {choice.id!r}: {p}" for p in problems]

    return report
