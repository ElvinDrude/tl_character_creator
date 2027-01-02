"""Lasting changes to Death Threshold and Life, and removed purchases."""

from tests.helpers import checks, free, play, skill
from tl_character_creator.character import (
    Buy,
    ChangeReason,
    ChangeStat,
    CharacterCheck,
    Created,
    EarnCP,
    Event,
    GuildJoining,
    RemovalReason,
    RemovePurchases,
    Replayer,
    character_stats,
)
from tl_character_creator.engine import (
    CastingPurchase,
    CombinedPurchase,
    CostEngine,
    Purchase,
    Severity,
    SkillPurchase,
    StatPurchase,
)
from tl_character_creator.rules import DataSet
from tl_character_creator.rules.skill_names import SkillName
from tl_character_creator.rules.stats import Stat


def raised(times: int = 1) -> list[Event]:
    """Brought back from the dead: Death Threshold -1 each time."""
    change = ChangeStat(
        stat=Stat.DEATH_THRESHOLD, amount=-1, reason=ChangeReason.RESURRECTION
    )
    return [change] * times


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
        stat=Stat.DEATH_THRESHOLD, amount=2, reason=ChangeReason.SOUL_STEAL
    )
    over = play(replayer, HUMAN, *raised(), steal)
    assert checks(over, 2) == [(CharacterCheck.STAT_CHANGE, Severity.WARNING)]


def test_servant_levels_bought_at_once_share_their_death_threshold(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R254: levels paid in Death Threshold one after another are bought at once:
    levels 1 to 16 (31 Life) cost 1 Death Threshold in all (it was 1 each). A level
    after something else is a new lot: the 219 Life left over is lost, so level 32
    costs 1 more. Levels 1 to 128 at once (255 Life) cost 2."""
    priest = Created(race="Human", classes=["Priest"], cp=5000, path="Death")

    def servant(number: int) -> Buy:
        """Buy a Summon Undead Servant level, paid in Death Threshold."""
        entry = f"Summon Undead Servant {number}"
        purchase = CastingPurchase(casting_list="Death", entry=entry)
        return Buy(purchase=purchase, sacrifice_death_threshold=True)

    plain = character_stats(play(replayer, priest).state, engine).death_threshold
    lot = [servant(n) for n in (1, 2, 4, 8, 16)]
    replay = play(replayer, priest, *lot, EarnCP(cp=10), servant(32))
    stats = character_stats(replay.state, engine)
    assert (stats.death_threshold, stats.life) == (
        plain - 2,
        character_stats(play(replayer, priest).state, engine).life,
    )
    assert [c.index for c in replay.state.stat_changes] == [1, 7]
    up_to_128 = [servant(n) for n in (1, 2, 4, 8, 16, 32, 64, 128)]
    replay = play(replayer, priest, *up_to_128)
    stats = character_stats(replay.state, engine)
    assert stats.death_threshold == plain - 2
    in_life = Buy(purchase=servant(2).purchase)  # R255: still bought at once
    replay = play(replayer, priest, servant(1), in_life, servant(4))
    changes = [(c.stat, c.amount) for c in replay.state.stat_changes]
    assert changes == [(Stat.DEATH_THRESHOLD, -1), (Stat.LIFE, -2)]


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


REBIRTH = RemovalReason.REBIRTH


def test_free_skills_once_and_not_by_rebirth(replayer: Replayer) -> None:
    """R238: a Guard's two free Armour Proficiencies are chosen once: one removed
    doesn't free its choice; and a Rebirth can't re-spend a free skill, as it cost
    nothing."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=200, joins=GuildJoining(guild="Guards")
    )

    def remove(name: str, reason: RemovalReason) -> RemovePurchases:
        """Remove one skill."""
        return RemovePurchases(purchases=[SkillPurchase(skill=name)], reason=reason)

    plate, chain = free("Plate Proficiency"), free("Chain Proficiency")
    reborn = play(replayer, guard, plate, chain, remove("Chain Proficiency", REBIRTH))
    assert (CharacterCheck.REMOVAL, Severity.BLOCK) in checks(reborn, 3)
    assert reborn.state.owns(SkillPurchase(skill="Chain Proficiency"))
    removed = play(
        replayer,
        guard,
        plate,
        chain,
        remove("Chain Proficiency", RemovalReason.OTHER),
        free("Banded Proficiency"),
    )
    assert checks(removed, 4) == [(CharacterCheck.FREE_SKILL, Severity.WARNING)]


def test_stat_points_can_be_removed(replayer: Replayer, engine: CostEngine) -> None:
    """A stat point is removed like any purchase, the latest first: past a threshold
    it cost more, and that's what's refunded."""
    ogre = Created(race="Half-Ogre", classes=["Warrior"], cp=500)  # Mana threshold 20
    mana = StatPurchase(stat=Stat.MANA)
    bought = play(replayer, ogre, *[Buy(purchase=mana)] * 21)
    last = bought.results[21].cost or 0
    assert last > (bought.results[1].cost or 0)  # past the threshold
    replay = play(
        replayer,
        ogre,
        *[Buy(purchase=mana)] * 21,
        RemovePurchases(purchases=[mana], reason=RemovalReason.OTHER),
    )
    assert checks(replay, 22) == []
    assert replay.state.stat_points(Stat.MANA) == 20
    assert replay.state.cp_spent == bought.state.cp_spent - last
    before = character_stats(bought.state, engine).mana
    assert character_stats(replay.state, engine).mana == before - 1


def test_combined_purchases_can_be_removed(replayer: Replayer) -> None:
    """A Multicast is removed by naming its parts, in any order."""
    parts: list[CastingPurchase | SkillPurchase] = [
        CastingPurchase(casting_list="Fire", entry="Fire Dart 2"),
        CastingPurchase(casting_list="Fire", entry="Ignite"),
    ]
    multicast = CombinedPurchase(skill="Multicast", parts=parts)
    removal = multicast.model_copy(update={"parts": parts[::-1]})
    replay = play(
        replayer,
        Created(race="Elf", classes=["Mage"], cp=200),
        *(Buy(purchase=p) for p in parts),
        Buy(purchase=multicast),
        RemovePurchases(purchases=[removal], reason=RemovalReason.OTHER),
    )
    assert checks(replay, 4) == []
    assert not replay.state.owns(multicast)
    assert replay.state.cp_spent == sum(r.cost or 0 for r in replay.results[1:3])


def test_removed_skills_no_longer_count(replayer: Replayer, engine: CostEngine) -> None:
    """Removed Strength and Toughness no longer add to the character's statistics."""
    removal = RemovePurchases(
        purchases=[
            SkillPurchase(skill=SkillName.STRENGTH),
            SkillPurchase(skill=SkillName.TOUGHNESS, level=1),
        ],
        reason=RemovalReason.OTHER,
    )
    bought = [Buy(purchase=p) for p in removal.purchases]
    stats = character_stats(play(replayer, HUMAN, *bought).state, engine)
    assert (stats.strength, stats.toughness) == (1, 1)
    replay = play(replayer, HUMAN, *bought, removal)
    assert checks(replay, 3) == []
    stats = character_stats(replay.state, engine)
    assert (stats.strength, stats.toughness) == (0, 0)


def test_a_removal_takes_the_latest_match(replayer: Replayer) -> None:
    """Of two uses of Lethal Strike, a removal takes the later (R224)."""
    lethal = SkillPurchase(skill=SkillName.LETHAL_STRIKE)
    replay = play(
        replayer,
        HUMAN,
        skill("Dagger Proficiency"),
        Buy(purchase=lethal),
        Buy(purchase=lethal),
        RemovePurchases(purchases=[lethal], reason=RemovalReason.OTHER),
    )
    assert checks(replay, 4) == []
    assert [o.index for o in replay.state.all_owned(lethal)] == [2]
