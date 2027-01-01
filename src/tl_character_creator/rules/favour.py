"""Kingdom Favour's numbers (Kingdom Favour page, 650; `docs/KINGDOM_FAVOUR_DRAFT.md`,
rulings R128-R135): how much is due, and what the boons give."""

from __future__ import annotations

from enum import StrEnum

from .castings import CastingKind
from .stats import Stat, ThresholdStat

FAVOUR_EVERY = 20
"""Kingdom Favour due: Rank / 20 ("a character gains Kingdom Favour points equal to
their Rank/20")."""

THRESHOLD_INCREASE: dict[Stat, int] = {Stat.LIFE: 9, Stat.MANA: 20, Stat.STANDING: 20}
"""Threshold Increase: "Life Threshold by 9, or their Mana/Standing Threshold by 20"."""

GIFT_MINIMUM_RANK = {1: 20, 2: 60, 3: 100}
"""Gift of Wealth equipment: the minimum Rank for the Favour spent (the page's table;
taken as value instead, there's no Rank limit: R135)."""

GIFT_GROATS = 21
"""Gift of Wealth as value: up to 21 groats per Favour ("a magic/miraculous item of a
value up to 21 groats")."""


class BoonKind(StrEnum):
    """The Kingdom Favour boons (650): the `kind` field in saved data."""

    THRESHOLD_INCREASE = "threshold_increase"
    ADEPT_SKILL = "adept_skill"
    GIFT_OF_WEALTH = "gift_of_wealth"
    SPECIAL_TUITION = "special_tuition"
    TUITION = "tuition"
    BACKGROUND_APPRENTICESHIP = "background_apprenticeship"
    HERO_ABILITY = "hero_ability"
    RESTORATION_OF_THE_SPIRIT = "restoration_of_the_spirit"

    @property
    def label(self) -> str:
        """The boon as the page names it ("Gift of Wealth")."""
        small = ("of", "the")
        return " ".join(w if w in small else w.title() for w in self.split("_"))


class TuitionKind(StrEnum):
    """Which tuition: the class whose base cost it uses."""

    ARCANE = "arcane"
    """A spell at Mage cost, a miracle at Priest cost (R129); or 10 Mana / Standing."""
    BATTLE = "battle"
    """A weapon, armour or shield skill at Warrior cost; or 6 Life."""
    SCOUTING = "scouting"
    """A knowledge or subterfuge skill at Scout cost."""


TUITION_POINTS = {TuitionKind.ARCANE: 10, TuitionKind.BATTLE: 6}
"""Threshold points one tuition may buy: Arcane 10 Mana / Standing, Battle 6 Life."""

TUITION_STATS: dict[TuitionKind, tuple[ThresholdStat, ...]] = {
    TuitionKind.ARCANE: (Stat.MANA, Stat.STANDING),
    TuitionKind.BATTLE: (Stat.LIFE,),
}
"""The threshold stats a tuition may buy points of."""

TUITION_CATEGORIES = {
    TuitionKind.ARCANE: ("Magic", "Religious"),
    TuitionKind.BATTLE: ("Weapons and Shields", "Armour"),
    TuitionKind.SCOUTING: ("Knowledge", "Subterfuge"),
}
"""Race-table categories a tuition covers ("a weapon, armour or shield skill"; "a
knowledge or subterfuge skill"): any row of them, Adepts, Favoured Weapons, traps and
the like included (R252); Arcane's also buys spells and miracles."""

TUITION_CLASSES = {TuitionKind.BATTLE: "Warrior", TuitionKind.SCOUTING: "Scout"}
"""The class whose base cost a Battle or Scouting tuition uses."""

ARCANE_CLASSES = {CastingKind.SPELL: "Mage", CastingKind.MIRACLE: "Priest"}
"""The class whose base cost an Arcane tuition uses: Mage for a spell (or Mana),
Priest for a miracle (or Standing; R129)."""
