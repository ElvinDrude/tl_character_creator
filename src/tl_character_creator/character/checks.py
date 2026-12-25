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
"""

from __future__ import annotations

from ..engine import CastingPurchase, CostEngine, Purchase, SkillPurchase
from ..engine.details import BackgroundDetail, WeaponDetail, weapon_chain
from ..rules.castings import CastingKind, CastingListKind
from ..rules.effects import (
    BalanceMeasure,
    BalanceRule,
    ChoiceTiming,
    FreeSkill,
    RequirePath,
    RequireRace,
    SchoolBalance,
)
from ..rules.guilds import JoiningKind
from ..rules.names import skill_base_name
from ..rules.paths import PRINCIPLES, principles
from ..rules.selectors import resolve_skills
from ..rules.skill_names import SkillName, chain_step
from .events import FreeSource
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    block,
    purchase_name,
    warning,
)

FREE_BACKGROUND_SKILLS = 4
"""Free background skill levels up to Rank 10 (Backgrounds page)."""


def primary_only_findings(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """A block for a Form learnt when its School / Sect isn't the character's primary
    one ("Fire Form can only be learnt and cast if Fire is the primary School")."""
    if not isinstance(purchase, CastingPurchase):
        return []

    casting_list = engine.casting_list(purchase.casting_list, state.context())
    entry = casting_list.entry(purchase.entry)
    if entry.description is None:
        return []

    needed = casting_list.description(entry.description).primary_only
    if needed is None:
        return []

    if engine.dataset.casting_list(needed).list_kind is CastingListKind.SCHOOL:
        kind, primary = "School", engine.primary_school(state.context())
    else:  # a Sect (the Death Sect uses the Death Path's list)
        kind, primary = "Sect", state.sects[0] if state.sects else None

    if primary == needed:
        return []

    return [
        block(
            CharacterCheck.PRIMARY_ONLY,
            f"{purchase.entry} can only be learnt if {needed} is the primary {kind} "
            f"(the primary {kind} is {primary or 'not yet chosen'})",
        )
    ]


def path_restriction_findings(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """A block for a skill the character's Path bars: Lethal Strike, Backstab and
    Sniping Specialisation "cannot be taken by characters who follow the Path of Life,
    Justice or Freedom"."""
    if not isinstance(purchase, SkillPurchase) or state.path is None:
        return []

    skill = skill_base_name(purchase.skill)
    for restriction in engine.dataset.path_restrictions:
        if restriction.skill == skill and state.path in restriction.paths:
            message = f"followers of the Path of {state.path} can't take {skill}"
            return [block(CharacterCheck.PATH_RESTRICTION, message)]

    return []


def barred_path_findings(
    state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Blocks for skills the character has that bar their (new) Path: "a character
    cannot follow the Path of Life, Justice or Freedom once they have taken this
    skill"."""
    if state.path is None:
        return []

    barring = {
        r.skill for r in engine.dataset.path_restrictions if state.path in r.paths
    }
    held = [
        skill_base_name(o.purchase.skill)
        for o in state.owned
        if isinstance(o.purchase, SkillPurchase)
        and not o.lost
        and skill_base_name(o.purchase.skill) in barring
    ]
    return [
        block(
            CharacterCheck.PATH_RESTRICTION,
            f"a character with {skill} can't follow the Path of {state.path}",
        )
        for skill in dict.fromkeys(held)
    ]


def joining_findings(
    guild: str, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """A warning for a non-starting character's join that the Character Ref decides:
    after Ranks with no guild (R141, counted since leaving the last guild or from
    creation: R142), or a proof test (R143). A starting character, who hasn't earned
    CP yet, "can join the guild immediately" (R140)."""
    rule = engine.dataset.guild(guild).joining_rule()
    if (rule.starting and not state.earned_cp) or rule.kind is JoiningKind.OPEN:
        return []

    if rule.kind is JoiningKind.PROOF:
        message = f"{guild}: a non-starting character must pass a proof test first"
        return [warning(CharacterCheck.JOINING, message, rule.text)]

    former = state.former_guilds[-1] if state.former_guilds else None
    since = former.rank if former is not None else 0
    where = f"since leaving {former.guild}" if former is not None else "in all"
    return [
        warning(
            CharacterCheck.JOINING,
            f"{guild}: a non-starting character needs at least {rule.no_guild_ranks} "
            f"Ranks with no guild ({state.rank - since} {where}), and the Character "
            "Ref decides when they're ready",
            rule.text,
        )
    ]


def leaving_findings(state: CharacterState, engine: CostEngine) -> list[EventFinding]:
    """A block for leaving a guild that can't be left ("The only way to leave the
    Bladesingers is by permanent death")."""
    if state.guild is None:
        return []

    guild = engine.dataset.guild(state.guild.guild)
    if guild.can_leave:
        return []

    text = " ".join(guild.leaving)
    return [block(CharacterCheck.LEAVING, f"{guild.name}: {text}", text)]


def first_joining_choices(
    guild: str,
    choices: dict[str, list[str]],
    state: CharacterState,
    engine: CostEngine,
) -> tuple[dict[str, list[str]], list[EventFinding]]:
    """The choices of a rejoined guild with those made on first joining kept: carried
    over if not given again, blocked if changed ("The choice is made when the
    character first joins the Wardens and cannot be changed afterwards")."""
    kept = {k: list(v) for k, v in choices.items()}
    findings: list[EventFinding] = []
    first = next((f for f in state.former_guilds if f.guild == guild), None)
    if first is None:
        return kept, findings

    for choice in engine.declared_choices(guild):
        made = first.choices.get(choice.id)
        if choice.made is not ChoiceTiming.ON_FIRST_JOINING or made is None:
            continue

        if choice.id not in kept:
            kept[choice.id] = list(made)
        elif kept[choice.id] != made:
            findings.append(
                block(
                    CharacterCheck.GUILD,
                    f"{choice.id} is chosen on first joining {guild} and can't be "
                    f"changed: {', '.join(made)}",
                )
            )

    return kept, findings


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
    context = state.context()
    for owned in state.owned:
        purchase = owned.purchase
        if measure is BalanceMeasure.SPELL_LEVELS and isinstance(
            purchase, CastingPurchase
        ):
            casting_list = engine.casting_list(purchase.casting_list, context)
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
            and skill_base_name(purchase.skill) == SkillName.MAGIC_RITUAL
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
        return _free_background(purchase, state, engine), None

    if source is FreeSource.GUILD:
        return _free_from_guild(purchase, state, engine)

    return [], None


def choose_background(
    background: str, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Set the background, once: "it may not be changed once chosen"."""
    try:
        engine.dataset.background(background)
    except KeyError:
        return [block(CharacterCheck.BACKGROUND, f"no background {background!r}")]

    if state.background is not None and state.background != background:
        return [
            block(
                CharacterCheck.BACKGROUND,
                f"the background is {state.background}, and can't be changed",
            )
        ]

    state.background = background
    return []


def _free_background(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """A free background skill level, within the Rank's allowance, from the
    character's background ("which their background has access to")."""
    if not (
        isinstance(purchase, SkillPurchase)
        and skill_base_name(purchase.skill) == SkillName.BACKGROUND_SKILLS
    ):
        return [
            warning(
                CharacterCheck.FREE_SKILL,
                f"{purchase_name(purchase)} isn't a background skill",
            )
        ]

    findings: list[EventFinding] = []
    detail = purchase.detail
    if state.background is None:
        findings.append(
            warning(
                CharacterCheck.FREE_SKILL,
                "free background skills come from the background: choose it first",
            )
        )
    elif isinstance(detail, BackgroundDetail):
        skills = engine.dataset.background(state.background).skills
        if detail.name not in skills:
            findings.append(
                warning(
                    CharacterCheck.FREE_SKILL,
                    f"{detail.name} isn't a {state.background} background skill",
                )
            )

    used = sum(1 for o in state.owned if o.free is FreeSource.BACKGROUND)
    allowed = free_background_allowance(state.rank)
    if used >= allowed:
        findings.append(
            warning(
                CharacterCheck.FREE_SKILL,
                f"all {allowed} free background skill levels for Rank {state.rank} "
                "are used",
            )
        )

    return findings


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
    chain = weapon_chain(purchase.detail)
    if chain is not None:
        wanted = SkillPurchase(skill=chain_step(chain, step), detail=purchase.detail)
        if isinstance(purchase.detail, WeaponDetail):
            return state.owns(wanted)

        return state.owns(wanted.model_copy(update={"detail": None}))

    return any(
        isinstance(o.purchase, SkillPurchase) and o.purchase.skill.endswith(f" {step}")
        for o in state.owned
    )
