"""Lasting changes to Death Threshold and Life, and removed purchases."""

import pytest

from tl_character_creator.character import (
    Buy,
    ChangeReason,
    ChangeStat,
    Character,
    CharacterCheck,
    Created,
    Event,
    LastingStat,
    RemovalReason,
    RemovePurchases,
    Replay,
    Replayer,
    character_stats,
)
from tl_character_creator.engine import (
    CastingPurchase,
    CostEngine,
    Purchase,
    Severity,
    SkillPurchase,
)
from tl_character_creator.rules import DataSet, load_curation, load_dataset


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(data: DataSet, engine: CostEngine) -> Replayer:
    return Replayer(data, engine)


def play(replayer: Replayer, *events: Event) -> Replay:
    """Replay a timeline."""
    return replayer.replay(Character(name="Test", events=list(events)))


def checks(replay: Replay, index: int) -> list[tuple[str, Severity]]:
    """One event's own findings as (check, severity) pairs (not the engine's)."""
    own = {c.value for c in CharacterCheck}
    return [
        (f.check, f.severity) for f in replay.results[index].findings if f.check in own
    ]


def raised(times: int = 1) -> list[Event]:
    """Brought back from the dead: Death Threshold -1 each time."""
    change = ChangeStat(
        stat=LastingStat.DEATH_THRESHOLD, amount=-1, reason=ChangeReason.RESURRECTION
    )
    return [change] * times


def skill(name: str) -> Buy:
    """Buy a skill."""
    return Buy(purchase=SkillPurchase(skill=name))


HUMAN = Created(race="Human", classes=["Warrior"], cp=200)


# Lasting changes --------------------------------------------------------------------


def test_death_threshold_lost_for_good(
    replayer: Replayer, engine: CostEngine, data: DataSet
) -> None:
    """The System: a raised character's "Death Threshold is permanently lowered by 1.
    Once a character's Death Threshold has reached 0, they can no longer be brought
    back from the dead"."""
    start = data.race("Human").death_threshold
    replay = play(replayer, HUMAN, *raised(start))
    assert character_stats(replay.state, engine).death_threshold == 0
    assert checks(replay, start) == [(CharacterCheck.STAT_CHANGE, Severity.NOTE)]
    steal = ChangeStat(
        stat=LastingStat.DEATH_THRESHOLD, amount=2, reason=ChangeReason.SOUL_STEAL
    )
    over = play(replayer, HUMAN, *raised(), steal)
    assert checks(over, 2) == [(CharacterCheck.STAT_CHANGE, Severity.WARNING)]


def test_summon_undead_servant_takes_its_life(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Death: Summon Undead Servant 1 costs 1 Life, then a further <n> per level;
    or 1 Death Threshold per 250 Life (R131)."""
    priest = Created(race="Human", classes=["Priest"], cp=300, path="Death")

    def servant(entry: str, in_threshold: bool = False) -> Buy:
        """Buy a Summon Undead Servant level, maybe paid in Death Threshold."""
        purchase = CastingPurchase(casting_list="Death", entry=entry)
        return Buy(purchase=purchase, sacrifice_death_threshold=in_threshold)

    plain = character_stats(play(replayer, priest).state, engine)
    replay = play(
        replayer,
        priest,
        servant("Summon Undead Servant 1"),
        servant("Summon Undead Servant 2"),
    )
    stats = character_stats(replay.state, engine)
    assert stats.life == plain.life - 3
    threshold = play(replayer, priest, servant("Summon Undead Servant 1", True))
    stats = character_stats(threshold.state, engine)
    assert (stats.life, stats.death_threshold) == (
        plain.life,
        plain.death_threshold - 1,
    )


# Removed purchases ------------------------------------------------------------------


def test_removed_purchases_are_refunded(replayer: Replayer) -> None:
    """A removed purchase is no longer owned and its CP are refunded; what needed it
    gets a warning; removing what isn't owned is blocked."""
    replay = play(
        replayer,
        HUMAN,
        skill("Dagger Proficiency"),
        skill("Dagger Specialisation"),
        RemovePurchases(
            purchases=[SkillPurchase(skill="Dagger Proficiency")],
            reason=RemovalReason.OTHER,
        ),
        RemovePurchases(
            purchases=[SkillPurchase(skill="Evaluate")], reason=RemovalReason.OTHER
        ),
    )
    assert replay.state.cp_spent == replay.results[2].cost
    assert not replay.state.owns(SkillPurchase(skill="Dagger Proficiency"))
    assert checks(replay, 3) == [(CharacterCheck.REMOVAL, Severity.WARNING)]  # Spec
    assert checks(replay, 4) == [(CharacterCheck.REMOVAL, Severity.BLOCK)]  # not owned


def test_rebirth_respends_ten_percent_or_one_skill(replayer: Replayer) -> None:
    """Seasonal: "10 % of a characters points or 1 skill, whichever is the greater,
    subject to Character Ref's approval"."""
    bought = [skill("Ambidexterity"), skill("Evaluate"), skill("Strength")]

    def rebirth(*names: str) -> RemovePurchases:
        """Remove skills for a Rebirth re-spend."""
        purchases: list[Purchase] = [SkillPurchase(skill=n) for n in names]
        return RemovePurchases(purchases=purchases, reason=RemovalReason.REBIRTH)

    approval = (CharacterCheck.REMOVAL, Severity.WARNING)
    one = play(replayer, HUMAN, *bought, rebirth("Strength"))
    assert checks(one, 4) == [approval]  # one skill, whatever it cost
    many = play(
        replayer, HUMAN, *bought, rebirth("Ambidexterity", "Evaluate", "Strength")
    )
    assert (CharacterCheck.REMOVAL, Severity.BLOCK) in checks(many, 4)  # over 20 CP
