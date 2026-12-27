"""The Path: set at creation, or by the first miracle, ceremony level, Consecrate
Item level or Read/Write Path Runes bought (Religion page): that list's Path, or
Nature for a Sect. Runes name the Path itself, so they can set a non-Principle
Path. Later miracles must come from the Path or its Principles. Religious
Ceremony and Consecrate Item are for the Path itself (or a Sect) only, except an
Artificer's Consecrate Item for an adjacent Path (+1 surcharge). Path Runes: the
Path's own first, then those of the Paths beside it. Sect order works like
school order. A change of Path: +1 CP on every later class-based price;
miracles (and ceremonies, consecrations, runes) for lists the new Path lacks are
marked lost; until the new Principles are balanced, other purchases get a
warning."""

from __future__ import annotations

from ..engine import (
    CostEngine,
    Purchase,
    SkillPurchase,
)
from ..rules.castings import CastingKind, CastingList, CastingListKind
from ..rules.effects import TrainingAccess
from ..rules.names import skill_base_name
from ..rules.paths import (
    NATURE,
    PATHS,
    adjacent_paths,
    principles,
)
from ..rules.skill_names import (
    PRINCIPLE_SKILLS,
    SkillName,
)
from .checks import (
    barred_path_findings,
    membership_findings,
    principle_counts,
)
from .events import (
    ChangePath,
)
from .schools import order_list
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    block,
)


def follow(
    casting_list: CastingList,
    purchase: Purchase,
    state: CharacterState,
    engine: CostEngine,
) -> list[EventFinding]:
    """Check (and set, the first time) the Path for a miracle list."""
    name = casting_list.name
    is_sect = name in engine.dataset.nature_sects and (
        casting_list.list_kind is CastingListKind.SECT or state.path == NATURE
    )
    if state.path is None:
        state.path = NATURE if is_sect else name

    if is_sect and state.path == NATURE:
        if name not in state.sects:
            state.sects.append(name)

        return []

    path = state.path
    base = (
        skill_base_name(purchase.skill) if isinstance(purchase, SkillPurchase) else None
    )
    if name == path:
        return []

    if base in PRINCIPLE_SKILLS:
        if base == SkillName.CONSECRATE_ITEM and adjacent_access(
            purchase, state, engine
        ):
            return []

        return [
            block(
                CharacterCheck.NOT_YOUR_PATH,
                f"{base} is learnt for the character's own Path ({path}), not {name}",
            )
        ]

    if base == SkillName.PATH_RUNES:
        if name not in adjacent_paths(path):
            return [
                block(
                    CharacterCheck.NOT_YOUR_PATH,
                    f"{name} Path Runes aren't beside {path}",
                )
            ]

        own = SkillPurchase(skill=SkillName.PATH_RUNES, casting_list=path)
        if state.owns(own):
            return []

        return [
            block(
                CharacterCheck.PREREQUISITE,
                f"needs {SkillName.PATH_RUNES} ({path}) first",
            )
        ]

    if name in principles(path):
        return []

    return [
        block(
            CharacterCheck.NOT_YOUR_PATH,
            f"{name} miracles aren't open to a follower of {path}",
        )
    ]


def adjacent_access(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> bool:
    """Whether the guild lets the character learn this skill for a Path adjacent
    to their own (Artificers' Consecrate Item)."""
    if not isinstance(purchase, SkillPurchase) or state.path is None:
        return False

    if purchase.casting_list not in adjacent_paths(state.path):
        return False

    context = state.context()
    race = engine.race(context)
    target = engine.target(purchase, context)
    return any(
        isinstance(e.effect, TrainingAccess)
        and e.effect.adjacent_paths
        and engine.covers(e.effect, target, race, context)
        for e in engine.effects(context)
    )


def change_path(
    event: ChangePath, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Change Path: later prices +1, lost lists' miracles marked lost. A character
    with no Path has none to change: the first miracle, ceremony, consecration or
    Runes bought sets it (Religion page)."""
    findings: list[EventFinding] = []
    if state.path is None:
        message = "no Path to change: the first miracle, ceremony, consecration or "
        findings.append(block(CharacterCheck.PATH, message + "Runes sets it"))
        return findings

    unknown = unknown_path(event.path)
    if unknown:
        findings += unknown
        return findings

    if event.path == state.path:
        message = f"already following {event.path}: no change"
        findings.append(block(CharacterCheck.PATH, message))
        return findings

    state.path = event.path
    state.path_changes += 1
    if event.path == NATURE:
        allowed = set(engine.dataset.nature_sects)
    else:
        allowed = {event.path, *principles(event.path)}
        state.sects = []

    for owned in state.owned:
        casting_list = order_list(owned.purchase, engine)
        if (
            casting_list is not None
            and casting_list.casting_kind is CastingKind.MIRACLE
            and casting_list.name not in allowed
        ):
            owned.lost = True

    counts = principle_counts(state, engine)
    state.rebalancing = len(set(counts.values())) > 1
    findings += membership_findings(state, engine)
    findings += barred_path_findings(state, engine)
    return findings


def unknown_path(path: str) -> list[EventFinding]:
    """A block if `path` is neither one of the Nine Paths nor Nature."""
    if path in (*PATHS, NATURE):
        return []

    return [block(CharacterCheck.PATH, f"no Path {path!r}")]
