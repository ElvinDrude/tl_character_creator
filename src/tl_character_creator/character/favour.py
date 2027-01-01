"""Kingdom Favour (650): the ledger and the boons (`docs/KINGDOM_FAVOUR_DRAFT.md`,
rulings R128-R134).

- **KF due** = Rank / 20, rounded down, plus adjustments (`AdjustFavour`); the
  balance is that minus what's been spent. Overspending is a warning that can be
  approved.
- **Boons** (every boon costs 1 KF unless noted): Threshold Increase (Life +9, Mana /
  Standing +20, for points bought after it; any number, R128); Adept Skill (an Adept
  of level = KF spent, free); Gift of Wealth (up to 21 groats per KF, or equipment
  needing Rank 20 / 60 / 100 for 1 / 2 / 3 KF: R135); Special Tuition (counts as
  Advanced Training; restricted: Ref approval);
  Arcane / Battle / Scouting Tuition (one purchase, or 10 Mana / Standing, or 6 Life,
  at Mage-or-Priest / Warrior / Scout base cost, no guild reduction; R129);
  Background Apprenticeship (a background skill, free, outside the background
  limit).
"""

from __future__ import annotations

from ..engine import (
    CastingPurchase,
    CombinedPurchase,
    CostEngine,
    Purchase,
    SkillPurchase,
    StatPurchase,
)
from ..engine.details import BackgroundDetail
from ..rules.backgrounds import BACKGROUND_LEVELS
from ..rules.castings import CastingKind
from ..rules.effects import ForbidBoons
from ..rules.favour import (
    ARCANE_CLASSES,
    FAVOUR_EVERY,
    GIFT_GROATS,
    GIFT_MINIMUM_RANK,
    THRESHOLD_INCREASE,
    TUITION_CATEGORIES,
    TUITION_CLASSES,
    TUITION_POINTS,
    TUITION_STATS,
    TuitionKind,
)
from ..rules.frozen import FrozenModel
from ..rules.names import skill_base_name
from ..rules.skill_names import (
    ADEPT_ROWS,
    SkillName,
)
from ..rules.stats import Stat
from .events import (
    AdeptSkill,
    BackgroundApprenticeship,
    Boon,
    Buy,
    GiftOfWealth,
    HeroAbilityBoon,
    RestorationOfTheSpirit,
    SpecialTuition,
    SpendFavour,
    ThresholdIncrease,
    Tuition,
)
from .heroes import (
    gain_hero_ability,
    remove_influence,
)
from .purchases import add_purchase, unknown_name
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    FavourSpent,
    FreeOrigin,
    HeroSource,
    block,
    note,
    warning,
)


def favour_due(state: CharacterState) -> int:
    """Kingdom Favour received: Rank / 20 plus adjustments."""
    return state.rank // FAVOUR_EVERY + state.favour_adjustment


def favour_balance(state: CharacterState) -> int:
    """Kingdom Favour left to spend (negative: overspent)."""
    return favour_due(state) - sum(s.favour for s in state.favour_spent)


def boon_favour(boon: Boon) -> int:
    """The Kingdom Favour a boon costs."""
    if isinstance(boon, AdeptSkill):
        return boon.purchase.level

    if isinstance(boon, GiftOfWealth):
        return boon.favour

    if isinstance(boon, HeroAbilityBoon):
        return boon.ability.tier

    return 1


def describe_boon(boon: Boon) -> str:
    """What a boon bought, in words."""
    if isinstance(boon, ThresholdIncrease):
        return f"{boon.stat.value.title()} Threshold +{THRESHOLD_INCREASE[boon.stat]}"

    if isinstance(boon, AdeptSkill):
        return (
            f"Adept Skill: {skill_base_name(boon.purchase.skill)} {boon.purchase.level}"
        )

    if isinstance(boon, GiftOfWealth):
        worth = "" if boon.equipment else f" (up to {GIFT_GROATS * boon.favour} groats)"
        return f"Gift of Wealth: {boon.item}{worth}"

    if isinstance(boon, SpecialTuition):
        restricted = " (restricted)" if boon.restricted else ""
        return f"Special Tuition{restricted}"

    if isinstance(boon, Tuition):
        return f"{boon.tuition.value.title()} Tuition"

    if isinstance(boon, HeroAbilityBoon):
        return f"Hero Ability: {boon.ability.name}"

    if isinstance(boon, RestorationOfTheSpirit):
        return f"Restoration of the Spirit: {boon.influence}"

    return f"Background Apprenticeship: {boon.skill}"


def tuition_class(
    boon: Tuition, purchase: Purchase, race_name: str, engine: CostEngine
) -> str:
    """The class whose base cost a tuition purchase uses: Mage for a spell, Mana or
    a Magic skill (e.g. a Magic Adept), Priest for a miracle, Standing or a Religious
    skill (R129, R252), Warrior (Battle), Scout (Scouting)."""
    if boon.tuition in TUITION_CLASSES:
        return TUITION_CLASSES[boon.tuition]

    kind = CastingKind.SPELL  # a spell, Mana or a Magic skill
    if isinstance(purchase, CastingPurchase):
        kind = engine.dataset.casting_list(purchase.casting_list).casting_kind
    elif isinstance(purchase, StatPurchase) and purchase.stat is Stat.STANDING:
        kind = CastingKind.MIRACLE
    elif isinstance(purchase, SkillPurchase | CombinedPurchase):
        race = engine.dataset.race(race_name)
        miracles = race.skill(SkillName.LEARN_MIRACLE).category  # its category's
        if race.skill(purchase.skill).category == miracles:
            kind = CastingKind.MIRACLE

    return ARCANE_CLASSES[kind]


def tuition_problems(boon: Tuition, race_name: str, engine: CostEngine) -> list[str]:
    """What a tuition's purchases break: one purchase of the tuition's kind, or up to
    the allowed points of one of its stats."""
    stats = [p for p in boon.purchases if isinstance(p, StatPurchase)]
    if stats:
        allowed = TUITION_STATS.get(boon.tuition, ())
        most = TUITION_POINTS.get(boon.tuition, 0)
        if len(stats) != len(boon.purchases) or len({s.stat for s in stats}) > 1:
            return ["a tuition buys points of one stat, or one other purchase"]

        if stats[0].stat not in allowed:
            return [
                f"{boon.tuition.value.title()} Tuition can't buy {stats[0].stat.value}"
            ]

        if len(stats) > most:
            return [f"{boon.tuition.value.title()} Tuition buys at most {most} points"]

        return []

    if len(boon.purchases) > 1:
        return ["a tuition covers a single purchase (R129)"]

    purchase = boon.purchases[0]
    if boon.tuition is TuitionKind.ARCANE and isinstance(purchase, CastingPurchase):
        return []

    if not isinstance(purchase, SkillPurchase | CombinedPurchase):
        return [f"{boon.tuition.value.title()} Tuition is for a skill"]

    race = engine.dataset.race(race_name)
    category = race.skill(purchase.skill).category
    if category not in TUITION_CATEGORIES[boon.tuition]:
        kinds = " or ".join(TUITION_CATEGORIES[boon.tuition])
        return [f"{boon.tuition.value.title()} Tuition is for {kinds} skills"]

    return []


def is_adept(purchase: SkillPurchase) -> bool:
    """Whether a purchase is of an Adept skill."""
    return skill_base_name(purchase.skill) in ADEPT_ROWS


class FavourLedger(FrozenModel):
    """The character's Kingdom Favour: received, spent (on what), left."""

    due: int
    """Rank / 20."""
    adjustment: int
    spent: list[tuple[str, int]]
    """(what, Favour) for each boon."""
    balance: int


def favour_ledger(state: CharacterState) -> FavourLedger:
    """The Kingdom Favour ledger for the character sheet."""
    return FavourLedger(
        due=state.rank // FAVOUR_EVERY,
        adjustment=state.favour_adjustment,
        spent=[(s.what, s.favour) for s in state.favour_spent],
        balance=favour_balance(state),
    )


def record_spending(index: int, boon: Boon, state: CharacterState) -> None:
    """Record Kingdom Favour spent on a boon."""
    state.favour_spent.append(
        FavourSpent(
            index=index,
            boon=boon.kind.value,
            favour=boon_favour(boon),
            what=describe_boon(boon),
        )
    )


def _barred_boon(
    boon: Boon, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """A warning for a boon the guild's rules or a vow bar (the Vow of Poverty: "They
    may not choose the 'Gift of Wealth' Kingdom Favour option", R227)."""
    return [
        warning(
            CharacterCheck.FAVOUR, f"the {active.effect.rule} bars {boon.kind.label}"
        )
        for active in engine.effects(state.context())
        if isinstance(active.effect, ForbidBoons) and boon.kind in active.effect.boons
    ]


def spend_favour(
    event: SpendFavour, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Spend Kingdom Favour on a boon (`favour`); a tuition's purchase adds to CP
    spent."""
    findings: list[EventFinding] = []
    boon = event.boon
    if favour_balance(state) < boon_favour(boon):
        findings.append(
            warning(
                CharacterCheck.FAVOUR,
                f"{boon_favour(boon)} Kingdom Favour spent with "
                f"{favour_balance(state)} left",
            )
        )

    findings += _barred_boon(boon, state, engine)
    if isinstance(boon, ThresholdIncrease):
        gained = THRESHOLD_INCREASE[boon.stat]
        bonus = state.threshold_bonus.get(boon.stat, 0)
        state.threshold_bonus[boon.stat] = bonus + gained
    elif isinstance(boon, AdeptSkill):
        if not is_adept(boon.purchase):
            findings.append(block(CharacterCheck.FAVOUR, "Adept Skill is for an Adept"))
        else:
            findings.append(
                note(
                    CharacterCheck.FAVOUR,
                    "a legal Kingdom guild must give access to the adept",
                )
            )
            bought = Buy(purchase=boon.purchase)
            findings += add_purchase(
                bought, index, state, engine, free=FreeOrigin.KINGDOM_FAVOUR
            )
    elif isinstance(boon, GiftOfWealth):
        rank = GIFT_MINIMUM_RANK[min(boon.favour, max(GIFT_MINIMUM_RANK))]
        if boon.equipment and state.rank < rank:  # value has no Rank limit (R135)
            findings.append(
                block(
                    CharacterCheck.FAVOUR,
                    f"Gift of Wealth equipment for {boon.favour} Favour needs "
                    f"Rank {rank}",
                )
            )
    elif isinstance(boon, SpecialTuition):
        if boon.restricted:
            findings.append(
                warning(
                    CharacterCheck.FAVOUR,
                    "Special Tuition (Restricted) must be requested from and "
                    "approved by the Character Refs",
                )
            )
        elif len(boon.opens) > 1:
            findings.append(
                block(CharacterCheck.FAVOUR, "Special Tuition opens one skill")
            )

        state.tuition += boon.opens
    elif isinstance(boon, Tuition):
        unknown = {
            i: name
            for i, purchase in enumerate(boon.purchases)
            if (name := unknown_name(purchase, state, engine)) is not None
        }
        findings += [block(CharacterCheck.UNKNOWN_NAME, u) for u in unknown.values()]
        if not unknown:  # the tuition's own checks need every name known
            problems = tuition_problems(boon, state.race, engine)
            findings += [block(CharacterCheck.FAVOUR, p) for p in problems]

        for i, purchase in enumerate(boon.purchases):
            if i in unknown:
                continue

            klass = tuition_class(boon, purchase, state.race, engine)
            buy = Buy(purchase=purchase)
            findings += add_purchase(buy, index, state, engine, cost_as=klass)
    elif isinstance(boon, BackgroundApprenticeship):
        detail = BackgroundDetail(name=boon.skill)
        for level in range(len(BACKGROUND_LEVELS)):  # every level to Mastery
            purchase = SkillPurchase(
                skill=SkillName.BACKGROUND_SKILLS, level=level, detail=detail
            )
            if not state.owns(purchase):
                findings += add_purchase(
                    Buy(purchase=purchase),
                    index,
                    state,
                    engine,
                    free=FreeOrigin.KINGDOM_FAVOUR,
                )
    elif isinstance(boon, HeroAbilityBoon):
        findings.append(_refs_approve("a Hero Ability"))
        findings += gain_hero_ability(
            boon.ability, HeroSource.KINGDOM_FAVOUR, index, state, engine
        )
    else:
        findings.append(_refs_approve("Restoration of the Spirit"))
        findings += remove_influence(boon.influence, state)

    record_spending(index, boon, state)
    return findings


def _refs_approve(what: str) -> EventFinding:
    """A restricted boon: "must be requested from and approved by the Character
    Refs" (650)."""
    return warning(
        CharacterCheck.FAVOUR,
        f"{what} must be requested from and approved by the Character Refs",
    )
