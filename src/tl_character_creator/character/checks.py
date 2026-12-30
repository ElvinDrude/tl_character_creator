"""Timeline checks beyond prices and prerequisites (user rulings in `docs/RULINGS.md`).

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

from dataclasses import dataclass

from ..engine import CastingPurchase, CostEngine, Purchase, SkillPurchase
from ..engine.details import BackgroundDetail, WeaponDetail, weapon_chain
from ..rules.backgrounds import free_background_allowance
from ..rules.castings import CastingKind, CastingListKind
from ..rules.curation import GuildPart
from ..rules.effects import (
    BackgroundSkill,
    BalanceMeasure,
    BalanceRule,
    ChoiceTiming,
    FreeSkill,
    InBackground,
    RequirePath,
    RequireRace,
    SchoolBalance,
)
from ..rules.guilds import JoiningKind
from ..rules.names import skill_base_name
from ..rules.paths import PRINCIPLES, principles
from ..rules.selectors import resolve_skills
from ..rules.skill_names import SkillName, chain_step
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    FreeOrigin,
    Owned,
    block,
    purchase_name,
    warning,
)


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
    held = [skill_base_name(p.skill) for p in state.skills(barring)]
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
    where = (
        f"since leaving {former.membership.guild}" if former is not None else "in all"
    )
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
    first = next((f for f in state.former_guilds if f.membership.guild == guild), None)
    if first is None:
        return kept, findings

    for choice in engine.declared_choices(guild):
        made = first.membership.choices.get(choice.id)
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


# Membership --------------------------------------------------------------------------


def membership_findings(
    state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Blocks if the character doesn't meet the guild's race or Path requirement."""
    findings: list[EventFinding] = []
    for active in engine.effects(state.context(), (GuildPart.REQUIREMENTS,)):
        effect = active.effect
        if isinstance(effect, RequireRace) and state.race not in effect.races:
            findings.append(
                block(
                    CharacterCheck.MEMBERSHIP,
                    f"must be {' or '.join(effect.races)}",
                    active.source,
                )
            )

        if isinstance(effect, RequirePath) and state.path is not None:  # R210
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
    for active in engine.effects(state.context(), (GuildPart.RESTRICTIONS,)):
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
    for owned in state.held():
        purchase = owned.purchase
        if measure is BalanceMeasure.SPELL_LEVELS and isinstance(
            purchase, CastingPurchase
        ):
            casting_list = engine.casting_list(purchase.casting_list, context)
            if casting_list.casting_kind is not CastingKind.SPELL:
                continue

            school = casting_list.base_list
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

    counts = principle_counts(state, engine)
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

    name = purchase.order(casting_list)
    return name if name in PRINCIPLES else None


def principle_counts(state: CharacterState, engine: CostEngine) -> dict[str, int]:
    """Miracles owned (not lost) from each of the Path's Principles."""
    counts = dict.fromkeys(principles(state.path or ""), 0)
    for casting in state.castings():
        principle = _principle_of(casting, engine)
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
    source: FreeOrigin,
    state: CharacterState,
    engine: CostEngine,
) -> tuple[list[EventFinding], str | None]:
    """Warnings for a free skill the character isn't entitled to, and (for a guild's
    free skill) the entitlement it uses."""
    if source is FreeOrigin.BACKGROUND:
        return _free_background(purchase, state, engine), None

    if source is FreeOrigin.GUILD:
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

    detail = purchase.detail
    name = detail.name if isinstance(detail, BackgroundDetail) else None
    return [
        warning(CharacterCheck.FREE_SKILL, problem)
        for problem in free_background_problems(name, state, engine)
    ]


def free_background_problems(
    name: str | None, state: CharacterState, engine: CostEngine
) -> list[str]:
    """Why a level of background skill `name` can't be one of the free ones (none
    if it can): "Free background skills ... must be ones their background has access
    to" (or that count as in background, e.g. an Amazon's Hunter-Gatherer:
    `InBackground`), and only so many (Backgrounds)."""
    problems: list[str] = []
    counted = name is not None and name in _in_background(state, engine)
    if not counted and state.background is None:
        problems.append(
            "free background skills come from the background: choose it first"
        )
    elif not counted and name is not None and state.background is not None:
        if name not in engine.dataset.background(state.background).skills:
            problems.append(f"{name} isn't a {state.background} background skill")

    left, allowed = free_background_levels(state)
    if not left:
        problems.append(
            f"all {allowed} free background skill levels for Rank {state.rank} are used"
        )

    return problems


def free_background_levels(state: CharacterState) -> tuple[int, int]:
    """The free background skill levels left, and how many the character's Rank
    allows (4 up to Rank 10, one more every 10 Ranks: Backgrounds)."""
    allowed = free_background_allowance(state.rank)
    used = sum(1 for held in state.held() if held.free is FreeOrigin.BACKGROUND)
    return max(0, allowed - used), allowed


def _in_background(state: CharacterState, engine: CostEngine) -> set[str]:
    """Background skills that count as in background whatever the background (e.g.
    an Amazon's or Barbarian's Hunter-Gatherer: `InBackground`)."""
    return {
        name
        for active in engine.effects(state.context())
        if isinstance(active.effect, InBackground)
        for name in active.effect.names
    }


@dataclass(frozen=True)
class GuildFree:
    """A guild's free skill (one of its free_skill bonuses) a purchase can be taken
    as."""

    guild: str
    """The guild (or OutKingdom class section) giving it, e.g. "Wardens"."""
    entitlement: str
    """Which bonus it uses (`Owned.entitlement`)."""
    condition: str | None
    """What the bonus asks that the app can't check (e.g. the Amazons' "Hunter-gatherer
    at Proficiency")."""
    left: int
    """How many more purchases of this skill it can cover (e.g. the Artisans' three
    background skill levels, before any is taken)."""

    @property
    def whose(self) -> str:
        """Whose free skill it is, and what it asks that the app can't check (e.g.
        "from the Artisans: all three levels of one background skill ...")."""
        condition = f": {self.condition}" if self.condition else ""
        return f"from the {self.guild}{condition}"

    @property
    def text(self) -> str:
        """That it's free, and whose (e.g. "free from the Wardens")."""
        return f"free {self.whose}"


def guild_free_skill(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> GuildFree | None:
    """The free skill the character's guild gives that this purchase can be taken as
    now, if any: one of its free_skill bonuses covering the skill that still has
    room (e.g. the Wardens' one Armour Proficiency, until one is taken)."""
    if not isinstance(purchase, SkillPurchase):
        return None

    context = state.context()
    effects = [
        (active.source, active.effect)
        for active in engine.effects(context)
        if isinstance(active.effect, FreeSkill)
    ]
    if not effects:
        return None

    race = engine.dataset.race(state.race)
    groups = engine.curation.skill_groups
    guild = engine.guild_in_force(context) or "the guild"
    for source, effect in effects:
        selector = effect.skills or (effect.choose.skills if effect.choose else None)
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
            if effect.background is not None and not _is(effect.background, purchase):
                continue  # another background skill, or level (e.g. Hunter-Gatherer's)

            if effect.casting_list not in (None, purchase.casting_list):
                continue  # for another list (e.g. Life Runes, not Freedom's)

            entitlement = f"{guild}: {source}: {effect.model_dump_json()}"
            used = [o for o in state.owned if o.entitlement == entitlement]
            used += _taken_in_group(guild, covered, state, engine)
            if effect.when_bought:  # one for each skill it comes with (R246)
                if not _bought(effect.when_bought, purchase, state) or any(
                    o.purchase == purchase for o in used
                ):
                    continue

                return GuildFree(guild, entitlement, effect.condition, 1)

            capacity = effect.choose.count if effect.choose else len(covered)
            same = [o for o in used if _same_skill(o.purchase, find)]
            if len(used) >= capacity or (effect.choose is None and same):
                continue

            return GuildFree(guild, entitlement, effect.condition, capacity - len(used))

    return None


def _free_from_guild(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> tuple[list[EventFinding], str | None]:
    """A free skill from one of the guild's free_skill bonuses that still has room
    (`guild_free_skill`), or a warning that there's none."""
    found = guild_free_skill(purchase, state, engine)
    if found is not None:
        return [], found.entitlement

    guild = engine.guild_in_force(state.context()) or "the guild"
    return (
        [
            warning(
                CharacterCheck.FREE_SKILL,
                f"{guild} gives no (more) free {purchase_name(purchase)}",
            )
        ],
        None,
    )


def _taken_in_group(
    guild: str, covered: list[str], state: CharacterState, engine: CostEngine
) -> list[Owned]:
    """The free skills taken from the other guilds of a guild's group that a free
    skill of its own covers (`covered`), which count against it (e.g. a Defender
    branch's free Armour Proficiencies, used up by those taken in an earlier branch:
    R247; a Temple's free Runes aren't used up by another Temple's armour)."""
    names = {g.name: g.group for g in engine.dataset.guilds}
    group = names.get(guild)
    if group is None:
        return []

    others = {name for name, of in names.items() if of == group and name != guild}
    return [
        o
        for o in state.owned
        if o.entitlement is not None  # "<guild>: <source>: <effect>"
        and o.entitlement.split(": ")[0] in others
        and any(_same_skill(o.purchase, skill) for skill in covered)
    ]


def _is(background: BackgroundSkill, purchase: SkillPurchase) -> bool:
    """Whether a purchase is this background skill at this level."""
    detail = purchase.detail
    return (
        isinstance(detail, BackgroundDetail)
        and detail.name == background.name
        and purchase.level == background.level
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

    return any(have.skill.endswith(f" {step}") for have in state.skills())
