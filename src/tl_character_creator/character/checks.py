"""Timeline checks beyond prices and prerequisites (user rulings in `rules/PLAN.md`).

- **Membership:** a guild's `require_race` and `require_path` (blocks), checked on
  joining and when the Path is set later. A guild that allows no Path needs the first
  Path to be one of its own.
- **School balance** (Towers, Circle): a warning when the spell or ritual levels per
  school break the guild's rule.
- **Principle alternation:** a follower of a non-Principle Path who learns a miracle
  from one Principle must learn one from each of the others before another from it
  (any class; a warning).
- **Free skills:** a guild's free skills must be ones it gives (and no more of them);
  free background skill levels are limited to 4 up to Rank 10, then one more every 10
  Ranks (warnings).
- **Promotions:** a guild group rank (Defender Corporal, ...) must exist in the guild's
  group; its bonus CP are added (kept after leaving); a note if it comes before the
  Guild Rank it's usually gained at.
"""

from __future__ import annotations

import re

from ..engine import CastingPurchase, CostEngine, Purchase, SkillPurchase
from ..rules.castings import CastingKind
from ..rules.effects import (
    BalanceMeasure,
    BalanceRule,
    BonusCp,
    FreeSkill,
    RequirePath,
    RequireRace,
    SchoolBalance,
    amount_value,
)
from ..rules.names import skill_base_name
from ..rules.paths import PRINCIPLES, principles
from ..rules.selectors import resolve_skills
from .events import FreeSource, Promoted
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    block,
    note,
    purchase_name,
    warning,
)

FREE_BACKGROUND_SKILLS = 4
"""Free background skill levels up to Rank 10 (Backgrounds page)."""


def free_background_allowance(rank: int) -> int:
    """Free background skill levels allowed at a Rank: 4, plus one every 10 Ranks
    from Rank 10."""
    return FREE_BACKGROUND_SKILLS + rank // 10


# Membership --------------------------------------------------------------------------


def membership_findings(
    state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Blocks if the character doesn't meet the guild's race or Path requirement."""
    findings: list[EventFinding] = []
    for active in engine.effects(state.context(), ("requirements",)):
        effect = active.effect
        if isinstance(effect, RequireRace) and state.race not in effect.races:
            findings.append(
                block(
                    CharacterCheck.MEMBERSHIP,
                    f"must be {' or '.join(effect.races)}",
                    active.source,
                )
            )
        if isinstance(effect, RequirePath):
            if state.path is None and effect.allow_no_path:
                continue
            if state.path not in effect.paths:
                follows = state.path or "no Path"
                findings.append(
                    block(
                        CharacterCheck.MEMBERSHIP,
                        f"must follow {' or '.join(effect.paths)} (follows {follows})",
                        active.source,
                    )
                )
    return findings


# School balance ----------------------------------------------------------------------


def school_balance_findings(
    state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Warnings if the spread of spell / ritual levels breaks the guild's rule."""
    findings: list[EventFinding] = []
    for active in engine.effects(state.context(), ("restrictions",)):
        effect = active.effect
        if not isinstance(effect, SchoolBalance) or not state.schools:
            continue
        totals = _school_totals(state, engine, effect.measure)
        what = effect.measure.value.replace("_", " ")
        if effect.rule is BalanceRule.PRIMARY_AT_LEAST:
            primary = state.schools[0][0]
            others = sum(v for k, v in totals.items() if k != primary)
            if totals.get(primary, 0) < effect.ratio * others:
                findings.append(
                    warning(
                        CharacterCheck.SCHOOL_BALANCE,
                        f"{primary} {what} ({totals.get(primary, 0)}) must be at least "
                        f"{effect.ratio} x the other schools' ({others})",
                        active.source,
                    )
                )
        else:
            for school, total in totals.items():
                others = sum(v for k, v in totals.items() if k != school)
                if total > effect.ratio * others:
                    findings.append(
                        warning(
                            CharacterCheck.SCHOOL_BALANCE,
                            f"{school} {what} ({total}) must not be more than "
                            f"{effect.ratio} x the other schools' ({others})",
                            active.source,
                        )
                    )
    return findings


def _school_totals(
    state: CharacterState, engine: CostEngine, measure: BalanceMeasure
) -> dict[str, int]:
    """Spell levels (level + 1 per spell) or ritual levels per school."""
    totals: dict[str, int] = {}
    for owned in state.owned:
        purchase = owned.purchase
        if measure is BalanceMeasure.SPELL_LEVELS and isinstance(
            purchase, CastingPurchase
        ):
            casting_list = engine.dataset.casting_list(purchase.casting_list)
            if casting_list.casting_kind is not CastingKind.SPELL:
                continue
            school = (
                casting_list.extends[0] if casting_list.extends else casting_list.name
            )
            level = casting_list.entry(purchase.entry).level
            totals[school] = totals.get(school, 0) + level + 1
        elif (
            measure is BalanceMeasure.RITUAL_LEVELS
            and isinstance(purchase, SkillPurchase)
            and skill_base_name(purchase.skill) == "Magic Ritual"
            and purchase.casting_list is not None
        ):
            totals[purchase.casting_list] = totals.get(purchase.casting_list, 0) + 1
    return totals


# Principle alternation --------------------------------------------------------------


def alternation_findings(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """A warning if a non-Principle Path's miracles get out of turn (checked before
    the purchase is added)."""
    if not isinstance(purchase, CastingPurchase) or state.path is None:
        return []
    path_principles = principles(state.path)
    principle = _principle_of(purchase, engine)
    if len(path_principles) < 2 or principle not in path_principles:
        return []
    counts = dict.fromkeys(path_principles, 0)
    for owned in state.owned:
        if isinstance(owned.purchase, CastingPurchase):
            other = _principle_of(owned.purchase, engine)
            if other in counts:
                counts[other] += 1
    behind = [p for p in path_principles if counts[p] < counts[principle]]
    if not behind:
        return []
    return [
        warning(
            CharacterCheck.PRINCIPLE_ALTERNATION,
            f"learn a miracle from {' and '.join(behind)} before another from "
            f"{principle}",
        )
    ]


def _principle_of(purchase: CastingPurchase, engine: CostEngine) -> str | None:
    """The Principle a miracle belongs to (its list, or the list a guild list extends),
    if it's a Principle's."""
    casting_list = engine.dataset.casting_list(purchase.casting_list)
    if casting_list.casting_kind is not CastingKind.MIRACLE:
        return None
    name = purchase.order_list or (
        casting_list.extends[0] if casting_list.extends else casting_list.name
    )
    return name if name in PRINCIPLES else None


def principle_counts(state: CharacterState, engine: CostEngine) -> dict[str, int]:
    """Miracles owned (not lost) from each of the Path's Principles."""
    counts = dict.fromkeys(principles(state.path or ""), 0)
    for owned in state.owned:
        if not owned.lost and isinstance(owned.purchase, CastingPurchase):
            principle = _principle_of(owned.purchase, engine)
            if principle in counts:
                counts[principle] += 1
    return counts


def path_balance_findings(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """After a Path change, while the new Principles are unbalanced: a warning for any
    purchase but a miracle from a Principle that's behind (Religion page: "All new CPs
    must be spent on learning miracles from the new Path until they have an equal
    number of miracles from all Principles")."""
    if not state.rebalancing:
        return []
    counts = principle_counts(state, engine)
    if len(set(counts.values())) <= 1:
        state.rebalancing = False
        return []
    behind = [p for p, n in counts.items() if n < max(counts.values())]
    if (
        isinstance(purchase, CastingPurchase)
        and _principle_of(purchase, engine) in behind
    ):
        return []
    return [
        warning(
            CharacterCheck.PATH_BALANCE,
            f"after changing Path, new CP go on {' or '.join(behind)} miracles until "
            "the Principles are balanced",
        )
    ]


# Free skills ------------------------------------------------------------------------


def free_skill_findings(
    purchase: Purchase,
    source: FreeSource,
    state: CharacterState,
    engine: CostEngine,
) -> tuple[list[EventFinding], str | None]:
    """Warnings for a free skill the character isn't entitled to, and (for a guild's
    free skill) the entitlement it uses."""
    if source is FreeSource.BACKGROUND:
        return _free_background(purchase, state), None
    if source is FreeSource.GUILD:
        return _free_from_guild(purchase, state, engine)
    return [], None


def _free_background(purchase: Purchase, state: CharacterState) -> list[EventFinding]:
    """A free background skill level, within the Rank's allowance."""
    if not (
        isinstance(purchase, SkillPurchase)
        and skill_base_name(purchase.skill) == "Background Skills"
    ):
        return [
            warning(
                CharacterCheck.FREE_SKILL,
                f"{purchase_name(purchase)} isn't a background skill",
            )
        ]
    used = sum(1 for o in state.owned if o.free is FreeSource.BACKGROUND)
    allowed = free_background_allowance(state.rank)
    if used < allowed:
        return []
    return [
        warning(
            CharacterCheck.FREE_SKILL,
            f"all {allowed} free background skill levels for Rank {state.rank} are "
            "used",
        )
    ]


def _free_from_guild(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> tuple[list[EventFinding], str | None]:
    """A free skill from one of the guild's free_skill bonuses that still has room."""
    race = engine.dataset.race(state.race)
    groups = engine.curation.skill_groups
    section = engine.section(state.context())
    guild = section.curation.guild if section else "the guild"
    if isinstance(purchase, SkillPurchase):
        for active in engine.effects(state.context()):
            effect = active.effect
            if not isinstance(effect, FreeSkill):
                continue
            selector = effect.skills or (
                effect.choose.skills if effect.choose else None
            )
            if selector is None:
                continue
            covered = resolve_skills(selector, race, groups)
            if find := next(
                (
                    s
                    for s in covered
                    if skill_base_name(s) == skill_base_name(purchase.skill)
                ),
                None,
            ):
                # Stable across Guild Ranks (unlike a position among the effects).
                entitlement = f"{guild}: {active.source}: {effect.model_dump_json()}"
                used = [o for o in state.owned if o.entitlement == entitlement]
                capacity = effect.choose.count if effect.choose else len(covered)
                same = [o for o in used if _same_skill(o.purchase, find)]
                if len(used) >= capacity or (effect.choose is None and same):
                    continue
                if effect.when_bought and not _bought(
                    effect.when_bought, purchase, state
                ):
                    continue
                return [], entitlement
    return (
        [
            warning(
                CharacterCheck.FREE_SKILL,
                f"{guild} gives no (more) free {purchase_name(purchase)}",
            )
        ],
        None,
    )


def _same_skill(purchase: Purchase, skill: str) -> bool:
    """Whether a purchase is this race-table skill."""
    return isinstance(purchase, SkillPurchase) and skill_base_name(
        purchase.skill
    ) == skill_base_name(skill)


def _bought(when_bought: str, purchase: SkillPurchase, state: CharacterState) -> bool:
    """Whether the skill a free skill comes with is owned ("Weapon Specialisation":
    the same weapon's Specialisation, if the purchase names a weapon)."""
    step = when_bought.split()[-1]
    if purchase.weapon_chain is not None:
        return state.owns(SkillPurchase(skill=f"{purchase.weapon_chain} {step}"))
    return any(
        isinstance(o.purchase, SkillPurchase) and o.purchase.skill.endswith(f" {step}")
        for o in state.owned
    )


# Promotions --------------------------------------------------------------------------

_USUAL_GUILD_RANK = re.compile(r"Guild Rank (\d+)")


def promote(
    event: Promoted, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Gain a guild group rank: its bonus CP, and a note if it's early."""
    if state.guild is None:
        return [block(CharacterCheck.GUILD, "not in a guild")]
    guild = engine.dataset.guild(state.guild.guild)
    group = engine.dataset.guild_group(guild.group) if guild.group else None
    rank = (
        next((r for r in group.ranks if r.title == event.title), None)
        if group
        else None
    )
    if group is None or rank is None:
        return [
            block(CharacterCheck.GUILD, f"{guild.name} has no rank {event.title!r}")
        ]
    findings: list[EventFinding] = []
    usual = _USUAL_GUILD_RANK.search(rank.gained or "")
    guild_rank = state.guild_rank or 1
    if usual and guild_rank < int(usual.group(1)):
        findings.append(
            note(
                CharacterCheck.RANK_DUE,
                f"{event.title} is usually gained at Guild Rank {usual.group(1)} "
                f"(Guild Rank {guild_rank})",
            )
        )
    curation = next((g for g in engine.curation.groups if g.group == group.name), None)
    for item in curation.ranks.get(event.title, []) if curation else []:
        for effect in item.effects:
            if isinstance(effect, BonusCp):
                state.cp_bonus += amount_value(effect.amount, guild_rank, state.rank)
    state.titles.append(event.title)
    return findings
