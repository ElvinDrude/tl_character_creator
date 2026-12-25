"""Kingdom Favour (650): the ledger and the boons (`rules/KINGDOM_FAVOUR_DRAFT.md`,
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

from pydantic import BaseModel, ConfigDict

from ..engine import (
    CastingPurchase,
    CostEngine,
    Purchase,
    SkillPurchase,
    StatPurchase,
    ThresholdStat,
)
from ..engine.details import ADEPT_ROWS
from ..rules.castings import CastingKind
from ..rules.names import skill_base_name
from .events import (
    AdeptSkill,
    Boon,
    GiftOfWealth,
    HeroAbilityBoon,
    RestorationOfTheSpirit,
    SpecialTuition,
    ThresholdIncrease,
    Tuition,
    TuitionKind,
)
from .state import CharacterState, FavourSpent

FAVOUR_EVERY = 20
"""Kingdom Favour due: Rank / 20 ("a character gains Kingdom Favour points equal to
their Rank/20")."""

THRESHOLD_INCREASE = {
    ThresholdStat.LIFE: 9,
    ThresholdStat.MANA: 20,
    ThresholdStat.STANDING: 20,
}
"""Threshold Increase: "Life Threshold by 9, or their Mana/Standing Threshold by 20"."""

GIFT_MINIMUM_RANK = {1: 20, 2: 60, 3: 100}
"""Gift of Wealth equipment: the minimum Rank for the Favour spent (the page's table;
taken as value instead, there's no Rank limit: R135)."""

GIFT_GROATS = 21
"""Gift of Wealth as value: up to 21 groats per Favour ("a magic/miraculous item of a
value up to 21 groats")."""

TUITION_POINTS = {TuitionKind.ARCANE: 10, TuitionKind.BATTLE: 6}
"""Threshold points one tuition may buy: Arcane 10 Mana / Standing, Battle 6 Life."""

_TUITION_CATEGORIES = {
    TuitionKind.BATTLE: ("Weapons and Shields", "Armour"),
    TuitionKind.SCOUTING: ("Knowledge", "Subterfuge"),
}
"""Race-table categories a tuition covers ("a weapon, armour or shield skill"; "a
knowledge or subterfuge skill")."""

_TUITION_STATS = {
    TuitionKind.ARCANE: (ThresholdStat.MANA, ThresholdStat.STANDING),
    TuitionKind.BATTLE: (ThresholdStat.LIFE,),
}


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


def tuition_class(boon: Tuition, purchase: Purchase, engine: CostEngine) -> str:
    """The class whose base cost a tuition purchase uses: Mage for a spell or Mana,
    Priest for a miracle or Standing (R129), Warrior (Battle), Scout (Scouting)."""
    if boon.tuition is TuitionKind.BATTLE:
        return "Warrior"

    if boon.tuition is TuitionKind.SCOUTING:
        return "Scout"

    if isinstance(purchase, CastingPurchase):
        kind = engine.dataset.casting_list(purchase.casting_list).casting_kind
        return "Mage" if kind is CastingKind.SPELL else "Priest"

    if isinstance(purchase, StatPurchase) and purchase.stat is ThresholdStat.STANDING:
        return "Priest"

    return "Mage"


def tuition_problems(boon: Tuition, race_name: str, engine: CostEngine) -> list[str]:
    """What a tuition's purchases break: one purchase of the tuition's kind, or up to
    the allowed points of one of its stats."""
    stats = [p for p in boon.purchases if isinstance(p, StatPurchase)]
    if stats:
        allowed = _TUITION_STATS.get(boon.tuition, ())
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
    if boon.tuition is TuitionKind.ARCANE:
        if isinstance(purchase, CastingPurchase):
            return []

        return ["Arcane Tuition is for a spell or miracle (or Mana / Standing)"]

    if not isinstance(purchase, SkillPurchase):
        return [f"{boon.tuition.value.title()} Tuition is for a skill"]

    race = engine.dataset.race(race_name)
    category = race.skill(purchase.skill).category
    if category not in _TUITION_CATEGORIES[boon.tuition]:
        kinds = " or ".join(_TUITION_CATEGORIES[boon.tuition])
        return [f"{boon.tuition.value.title()} Tuition is for {kinds} skills"]

    return []


def is_adept(purchase: SkillPurchase) -> bool:
    """Whether a purchase is of an Adept skill."""
    return skill_base_name(purchase.skill) in ADEPT_ROWS


class FavourLedger(BaseModel):
    """The character's Kingdom Favour: received, spent (on what), left."""

    model_config = ConfigDict(frozen=True, extra="forbid")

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
