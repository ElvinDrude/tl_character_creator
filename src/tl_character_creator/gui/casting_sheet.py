"""What the character sheet's Spells and Miracles tabs show, worked out from a
replay (no Qt):

- the **Instant** view: each line the character knows as instant casts, at its
  highest level known, with its range, types and effect (and the player-created
  castings known, which are rituals only until bought as instant casts);
- the **Ritual** (Ceremony) view: for each list a ritual level covers, every line's
  levels by the casting damage a ritual of that level does at the ritual skill R
  (Rituals, "Casting Damage"): none below R, 20 Life at R, and above R, for a casting
  known as an instant, more Life and Death Threshold up to 2R (R243); other levels
  above R out of reach, and above 2R no script. Magic Ritual (School) covers the
  School's list, Religious Ceremony (Path) the Path's and its Principles' (Nature:
  each Sect's own), and a guild list extending one while in the guild (R240, R244).
  No casting penalty in rituals (R241).
"""

from __future__ import annotations

from collections import Counter
from enum import StrEnum
from typing import NamedTuple

from ..character import Replay, character_stats
from ..character.state import CharacterState, purchase_name
from ..engine import CastingPurchase, CombinedPurchase, CostEngine
from ..engine.details import AdeptDetail
from ..rules.castings import (
    CastingDescription,
    CastingKind,
    CastingLine,
    CastingList,
    CastingListKind,
    CastingType,
)
from ..rules.frozen import FrozenModel
from ..rules.names import chain_name, chain_title, skill_base_name
from ..rules.paths import NATURE, casting_order, order_place, principles
from ..rules.skill_names import SkillName
from .catalogue import line_labels
from .glyphs import TIMES

POWER = {CastingKind.SPELL: "Mana", CastingKind.MIRACLE: "Standing"}
"""What a ritual of each kind costs."""

ADEPT = {
    CastingKind.SPELL: SkillName.MAGIC_ADEPT,
    CastingKind.MIRACLE: SkillName.MIRACLE_ADEPT,
}
COMBINED = {
    CastingKind.SPELL: SkillName.MULTICAST,
    CastingKind.MIRACLE: SkillName.COMBINED_PRAYER,
}
"""Each kind's Adept, and the skill casting several at once (user, 2026-12-29:
both belong on the sheet)."""

RITUAL_SKILL = {
    CastingKind.SPELL: SkillName.MAGIC_RITUAL,
    CastingKind.MIRACLE: SkillName.RELIGIOUS_CEREMONY,
}
"""The ritual skill of each kind."""

LIFE_PER_LEVEL = 20
"""Casting damage: 20 Life at the ritual skill's level, 20 more for each level
above it (Rituals, "Casting Damage")."""


class Grouping(StrEnum):
    """How the Instant view groups its lines."""

    LIST = "list"
    """By School (Path or Principle, Sect), in the order they were learnt."""
    TYPE = "type"
    LEVEL = "level"


class KnownLine(FrozenModel):
    """A line known as instant casts (or a player-created casting known)."""

    casting_list: str
    title: str
    """The line's title (e.g. "Fire Dart", "Ignite / Combust")."""
    entry: str
    """Its highest casting known (e.g. "Fire Dart 8")."""
    level: int
    lower: list[str]
    """The line's other castings known, lowest first."""
    range: str | None
    types: list[CastingType]
    effect: str | None
    ritual_only: bool
    """A player-created casting not bought as an instant cast: a ritual only."""
    purchase: CastingPurchase | None
    """Its highest casting as bought, with the list it's priced under (a guild
    list extending several): what its skill tab shows. None: a ritual only."""
    adepts: list[str]
    """The Magic / Miracle Adept abilities bought for the line's chain, with how
    many uses (e.g. "Swift x2", with `TIMES`), in the order first bought."""


class Combined(FrozenModel):
    """A Multicast (Combined Prayer): the castings it casts together."""

    parts: list[str]


class InstantView(FrozenModel):
    """The Instant view."""

    kind: CastingKind
    lines: list[KnownLine]
    """In the order of their lists (as learnt), then line by line."""
    list_order: list[str]
    levels_known: int
    """Castings known as instants, every level counted."""
    power: tuple[str, int]
    """The character's Mana or Standing."""
    adepts_elsewhere: list[str]
    """Adept abilities for a chain no line known shows (e.g. "Swift (Fire Dart,
    Fire)")."""
    combined: list[Combined]
    """Multicasts (Combined Prayers) bought."""
    combined_name: str
    """"Multicast" or "Combined Prayer"."""


class Band(StrEnum):
    """What a ritual of one level does at the ritual skill (R243)."""

    SAFE = "no damage"
    """Below the ritual skill."""
    EDGE = "20 Life"
    """At the ritual skill."""
    HURT = "Life and Death Threshold"
    """Above it, up to twice it, for a casting known as an instant."""
    OUT = "out of reach"
    """Above it, up to twice it, not known as an instant."""
    UNSCRIPTED = "can't be scripted"
    """More than twice the ritual skill."""


class RitualLevel(FrozenModel):
    """One casting of a line, as a ritual."""

    label: str
    """Its label in the line (e.g. "8" of "Fire Dart 8")."""
    entry: str
    level: int
    band: Band
    known: bool
    """Known as an instant cast."""
    damage: str
    """E.g. "no damage", "20 Life", "60 Life, 2 Death Threshold"."""


class RitualLine(FrozenModel):
    """A line's castings as rituals."""

    title: str
    range: str | None
    levels: list[RitualLevel]
    created: bool
    """A player-created casting (researched: a ritual only)."""

    @property
    def known(self) -> bool:
        """Whether any of it is known as an instant (or it's player-created)."""
        return self.created or any(level.known for level in self.levels)

    @property
    def summary(self) -> str:
        """The line in short: "no damage up to Fire Dart 4", "every level does
        damage" (all within reach do), or "out of reach"."""
        safe = [level.entry for level in self.levels if level.band is Band.SAFE]
        if safe:
            return f"no damage up to {safe[-1]}"

        reach = any(level.band in (Band.EDGE, Band.HURT) for level in self.levels)
        return "every level does damage" if reach else "out of reach"


class RitualGroup(FrozenModel):
    """A list a ritual level covers, with its lines."""

    casting_list: str
    place: str
    """Where it stands: "Primary", "The Path", "Principle", "Sect"."""
    skill: str
    """The ritual skill covering it (e.g. "Magic Ritual (Fire)")."""
    level: int
    lines: list[RitualLine]


class RitualView(FrozenModel):
    """The Ritual (Ceremony) view."""

    kind: CastingKind
    groups: list[RitualGroup]
    without: list[str]
    """Lists with castings known but no ritual level (no rituals: unskilled ones
    are left out)."""
    power: str
    """"Mana" or "Standing"."""


class CastingSheet(FrozenModel):
    """A casting tab: both views."""

    instant: InstantView
    ritual: RitualView


def casting_sheet(
    replay: Replay, engine: CostEngine, kind: CastingKind
) -> CastingSheet:
    """The Spells (or Miracles) tab of a replayed character."""
    return CastingSheet(
        instant=instant_view(replay, engine, kind),
        ritual=ritual_view(replay, engine, kind),
    )


def instant_view(replay: Replay, engine: CostEngine, kind: CastingKind) -> InstantView:
    """Each line known as instant casts, at its highest level known."""
    state = replay.state
    data = engine.dataset
    bought = [
        held.purchase
        for held in state.held()
        if isinstance(held.purchase, CastingPurchase)
    ]
    order = _list_order(state, kind, bought, engine)
    adepts = _adepts(state, kind)
    shown: set[tuple[str, str]] = set()
    lines: list[KnownLine] = []
    for name in order:
        casting_list = data.casting_list(name)
        names = {p.entry for p in bought if p.casting_list == name}
        for line in casting_list.lines:
            known = [e for e in line.entries if e.name in names]
            if not known:
                continue

            top = known[-1]
            title, _ = line_labels(casting_list, line)
            chains = dict.fromkeys(chain_name(e.name) for e in line.entries)
            mine = [(name, c) for c in chains if (name, c) in adepts]
            shown.update(mine)
            uses = sorted(use for key in mine for use in adepts[key])
            described = _described(casting_list, top.description)
            lines.append(
                KnownLine(
                    casting_list=name,
                    title=title,
                    entry=top.name,
                    level=top.level,
                    lower=[e.name for e in known[:-1]],
                    range=described.range if described else None,
                    types=described.types if described else [],
                    effect=described.effect if described else None,
                    ritual_only=False,
                    purchase=next(
                        p
                        for p in bought
                        if p.casting_list == name and p.entry == top.name
                    ),
                    adepts=_uses([use.ability for use in uses]),
                )
            )

        lines += [
            KnownLine(
                casting_list=name,
                title=created.name,
                entry=created.name,
                level=created.level,
                lower=[],
                range=None,
                types=[CastingType.RITUAL_ONLY] if created.name not in names else [],
                effect=None,
                ritual_only=created.name not in names,
                purchase=next(
                    (
                        p
                        for p in bought
                        if (p.casting_list, p.entry) == (name, created.name)
                    ),
                    None,
                ),
                adepts=[],
            )
            for created in state.created_castings
            if created.casting_list == name
        ]

    stats = character_stats(state, engine)
    power = stats.mana if kind is CastingKind.SPELL else stats.standing
    return InstantView(
        kind=kind,
        lines=lines,
        list_order=order,
        levels_known=sum(1 for p in bought if _kind(p.casting_list, engine) is kind),
        power=(POWER[kind], power),
        adepts_elsewhere=[
            f"{use} ({chain_title(uses[0].chain)}, {key[0]})"
            for key, uses in adepts.items()
            if key not in shown
            for use in _uses([u.ability for u in uses])
        ],
        combined=[
            Combined(parts=[purchase_name(part) for part in p.parts])
            for held in state.held()
            if isinstance(p := held.purchase, CombinedPurchase)
            and skill_base_name(p.skill) == COMBINED[kind]
        ],
        combined_name=COMBINED[kind],
    )


class _AdeptUse(NamedTuple):
    """One Adept use bought: when (its place among them), the ability, and the
    chain as its detail writes it (e.g. "Fire Dart")."""

    place: int
    ability: str
    chain: str


def _adepts(
    state: CharacterState, kind: CastingKind
) -> dict[tuple[str, str], list[_AdeptUse]]:
    """The kind's Adept uses bought, in the order bought, by the list and chain
    (its matching name, `chain_name`) they're for."""
    found: dict[tuple[str, str], list[_AdeptUse]] = {}
    for place, purchase in enumerate(state.skills([ADEPT[kind]])):
        detail = purchase.detail
        if (
            isinstance(detail, AdeptDetail)
            and detail.casting_list is not None
            and detail.chain is not None
        ):
            key = (detail.casting_list, chain_name(detail.chain))
            use = _AdeptUse(place, detail.ability, detail.chain)
            found.setdefault(key, []).append(use)

    return found


def _kind(name: str, engine: CostEngine) -> CastingKind | None:
    """A list's kind (None: a list the rules don't have, e.g. a typo in a saved
    file: its event is blocked, but the purchase is still held)."""
    try:
        return engine.dataset.casting_list(name).casting_kind
    except KeyError:
        return None


def _uses(abilities: list[str]) -> list[str]:
    """Abilities with how many uses, in the order first bought: "Swift x2" (with
    `TIMES`), "Self To Touch"."""
    counts = Counter(abilities)
    return [f"{a} {TIMES}{n}" if n > 1 else a for a, n in counts.items()]


def instant_groups(
    view: InstantView,
    grouping: Grouping,
    query: str = "",
    wanted: CastingType | None = None,
) -> list[tuple[str, list[KnownLine]]]:
    """The lines shown, under their group headings: matching `query` (in a name or
    the effect, any case) and of the `wanted` type, if given. By type, a line of
    several types is under each."""
    words = query.strip().lower()
    shown = [
        line
        for line in view.lines
        if (wanted is None or wanted in line.types)
        and (
            not words
            or words in line.entry.lower()
            or words in line.title.lower()
            or words in (line.effect or "").lower()
        )
    ]
    if grouping is Grouping.LIST:
        groups = [
            (name, [x for x in shown if x.casting_list == name])
            for name in view.list_order
        ]
    elif grouping is Grouping.TYPE:
        types = [t for t in CastingType if any(t in x.types for x in shown)]
        groups = [(str(t), [x for x in shown if t in x.types]) for t in types]
        untyped = [x for x in shown if not x.types]
        groups.append(("No type given", untyped))
    else:
        levels = sorted({x.level for x in shown}, reverse=True)
        groups = [(f"Level {n}", [x for x in shown if x.level == n]) for n in levels]

    return [(title, lines) for title, lines in groups if lines]


def type_counts(view: InstantView) -> list[tuple[CastingType, int]]:
    """The types of the lines known, with how many lines have each (for the type
    filter), in the Castings page's order."""
    return [
        (t, n)
        for t in CastingType
        if (n := sum(t in line.types for line in view.lines))
    ]


def ritual_view(replay: Replay, engine: CostEngine, kind: CastingKind) -> RitualView:
    """Each list a ritual level covers, its lines as rituals (R240, R243, R244)."""
    state = replay.state
    data = engine.dataset
    skill = RITUAL_SKILL[kind]
    groups: list[RitualGroup] = []
    without: list[str] = []
    known = {
        held.purchase.casting_list
        for held in state.held()
        if isinstance(held.purchase, CastingPurchase)
    }
    for name, place, ritual_list in _covered(state, kind):
        level = state.highest_level(skill, ritual_list)
        if level is None:
            if ritual_list == name and name in known:  # (a Principle: the Path's)
                without.append(name)

            continue

        casting_list = data.casting_list(name)
        lists = [casting_list, *_extending(casting_list, state, engine)]
        lines = [
            _ritual_line(listed, line, level, state)
            for listed in lists
            for line in listed.lines
        ]
        lines += [
            RitualLine(
                title=created.name,
                range=None,
                levels=[
                    _ritual_level(
                        created.name, created.name, created.level, level, True
                    )
                ],
                created=True,
            )
            for created in state.created_castings
            if created.casting_list == name
        ]
        groups.append(
            RitualGroup(
                casting_list=name,
                place=place,
                skill=f"{skill} ({ritual_list})",
                level=level,
                lines=lines,
            )
        )

    return RitualView(kind=kind, groups=groups, without=without, power=POWER[kind])


def ritual_groups(
    view: RitualView, query: str = "", known_only: bool = False
) -> list[RitualGroup]:
    """The groups shown: lines whose title matches `query` (any case), and only
    those known as instants (or player-created) if `known_only`."""
    words = query.strip().lower()
    groups = [
        group.model_copy(
            update={
                "lines": [
                    line
                    for line in group.lines
                    if (not known_only or line.known)
                    and (not words or words in line.title.lower())
                ]
            }
        )
        for group in view.groups
    ]
    return [group for group in groups if group.lines]


def casting_damage(level: int, skill: int) -> tuple[int, int]:
    """The Life and temporary Death Threshold a ritual of `level` costs its caster
    at ritual skill `skill` (Rituals, "Casting Damage": 20 Life at the skill's level,
    none below it; 20 more and 1 Death Threshold for each level above)."""
    short = level - skill
    if short < 0:
        return 0, 0

    return LIFE_PER_LEVEL * (short + 1), short


def damage_text(level: int, skill: int) -> str:
    """A ritual's casting damage in words: "no damage", "20 Life", "60 Life, 2
    Death Threshold"."""
    life, threshold = casting_damage(level, skill)
    if not life:
        return "no damage"

    return f"{life} Life" + (f", {threshold} Death Threshold" if threshold else "")


def _ritual_line(
    casting_list: CastingList, line: CastingLine, skill: int, state: CharacterState
) -> RitualLine:
    """A line's castings as rituals at ritual skill `skill`."""
    title, labels = line_labels(casting_list, line)
    top = line.entries[-1]
    described = _described(casting_list, top.description)
    return RitualLine(
        title=title,
        range=described.range if described else None,
        levels=[
            _ritual_level(
                label,
                entry.name,
                entry.level,
                skill,
                state.owns(
                    CastingPurchase(casting_list=casting_list.name, entry=entry.name)
                ),
            )
            for entry, label in zip(line.entries, labels, strict=True)
        ],
        created=False,
    )


def _ritual_level(
    label: str, entry: str, level: int, skill: int, known: bool
) -> RitualLevel:
    """One casting as a ritual: its band (R243) and casting damage."""
    if level < skill:
        band = Band.SAFE
    elif level == skill:
        band = Band.EDGE
    elif level > 2 * skill:
        band = Band.UNSCRIPTED
    else:
        band = Band.HURT if known else Band.OUT

    reach = band not in (Band.OUT, Band.UNSCRIPTED)
    return RitualLevel(
        label=label,
        entry=entry,
        level=level,
        band=band,
        known=known,
        damage=damage_text(level, skill) if reach else band.value,
    )


def _covered(state: CharacterState, kind: CastingKind) -> list[tuple[str, str, str]]:
    """The lists a ritual level can cover, each with its place and the list whose
    ritual skill covers it (R244): the Schools in order; the Path's list and its
    Principles' (the Path's ceremony); for Nature, each Sect (its own)."""
    if kind is CastingKind.SPELL:
        return [  # Schools taken together share a place (Magic: "Fire Primary,
            (school, order_place(place), school)  # Air & Earth Secondary")
            for place, step in enumerate(state.schools)
            for school in step
        ]

    if state.path == NATURE:
        return [(sect, "Sect", sect) for sect in state.sects]

    if state.path is None:
        return []

    path = state.path
    return [(path, "The Path", path)] + [  # a Principle's own Path is itself
        (p, "Principle", path) for p in principles(path) if p != path
    ]


def _extending(
    casting_list: CastingList, state: CharacterState, engine: CostEngine
) -> list[CastingList]:
    """The guild lists extending a list, while the character is in the guild (or
    the part of it) teaching them."""
    guild = state.guild
    if guild is None:
        return []

    return [
        extra
        for extra in engine.dataset.castings
        if extra.list_kind is CastingListKind.GUILD
        and casting_list.name in extra.extends
        and extra.guild == guild.guild
        and extra.guild_subtype in (None, guild.subtype)
    ]


def _list_order(
    state: CharacterState,
    kind: CastingKind,
    bought: list[CastingPurchase],
    engine: CostEngine,
) -> list[str]:
    """The lists of this kind with castings known, in the order they were learnt
    (not as a guild's surcharge reductions leave it), then any other (e.g. a guild
    list, or one bought outside the Path); none the rules don't have."""
    order = casting_order(state.schools, [[s] for s in state.sects], state.path)
    lists = dict.fromkeys(
        name
        for name in [
            *sorted(order, key=lambda n: order[n]),
            *(p.casting_list for p in bought),
            *(c.casting_list for c in state.created_castings),
        ]
        if _kind(name, engine) is kind
    )
    known = {p.casting_list for p in bought} | {
        c.casting_list for c in state.created_castings
    }
    return [name for name in lists if name in known]


def _described(
    casting_list: CastingList, title: str | None
) -> CastingDescription | None:
    """A casting's description, if it has one."""
    if title is None:
        return None

    try:
        return casting_list.description(title)
    except KeyError:
        return None
