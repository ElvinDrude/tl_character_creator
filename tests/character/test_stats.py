"""Stats on the sheet: from purchases and class sections, guild bonuses current and
kept, and abilities that scale with Rank."""

from tests.helpers import at, play, skill
from tl_character_creator.character import (
    Buy,
    Created,
    EarnCP,
    GuildJoining,
    LeaveGuild,
    Replayer,
    character_sheet,
    character_stats,
)
from tl_character_creator.engine import (
    CostEngine,
    StatPurchase,
)
from tl_character_creator.rules.stats import Stat


def test_stats_from_purchases(replayer: Replayer, engine: CostEngine) -> None:
    """Life points, Dexterity and Strength bought add to the race's stats (e.g. Strength
    and Double Strength: 2); the Death Threshold stays the race's."""
    life = Buy(purchase=StatPurchase(stat=Stat.LIFE))
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"], cp=300),
        life,
        life,
        *[skill("Dexterity", n) for n in (1, 2)],
        skill("Strength"),
        skill("Double Strength"),
    )
    stats = character_stats(replay.state, engine)
    human = engine.dataset.race("Human")
    assert stats.life == human.life.start + 2
    assert (stats.dexterity, stats.strength) == (2, 2)
    assert stats.death_threshold == human.death_threshold


def test_class_section_changes_life(replayer: Replayer, engine: CostEngine) -> None:
    """Barbarian Berserkers: Base Life 33 and Life Threshold 45 (Human's are 30, 30)."""
    life = Buy(purchase=StatPurchase(stat=Stat.LIFE))
    replay = play(
        replayer, Created(race="Barbarian", classes=["Berserker"], cp=200), *[life] * 31
    )
    costs = [r.cost for r in replay.results[1:]]
    assert costs[30] == costs[0]  # point 31 is still within the threshold of 45
    assert character_stats(replay.state, engine).life == 33 + 31


def test_guild_bonuses_and_kept_ones(replayer: Replayer, engine: CostEngine) -> None:
    """Temple of Life: Standing equal to Guild Rank, armour Guild Rank / 10. Both are
    [KEEP RESTRICTED]: after leaving, they're kept at their value on leaving, while
    following the Temple's requirements."""
    sage = Created(
        race="Human",
        classes=["Priest"],
        cp=250,
        path="Life",
        joins=GuildJoining(guild="Temple of Life"),
    )
    member = play(replayer, sage)
    stats = character_stats(member.state, engine)
    human = engine.dataset.race("Human")
    assert stats.standing == human.standing.start + 25
    chest = at(character_sheet(member.state, engine).armour)
    assert (chest.normal, chest.power) == (2, 2)  # on the armour sheet
    left = play(replayer, sage, LeaveGuild(), EarnCP(cp=100))
    after = character_stats(left.state, engine)
    assert after.standing == human.standing.start
    kept = {(c.stat, c.amount) for c in after.conditional}
    assert {("standing", 25), ("normal armour", 2), ("power armour", 2)} <= kept
    assert all("Temple of Life requirements" in c.condition for c in after.conditional)


def test_sheet_abilities_scale_with_rank(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Barbarian Berserkers rage Rank / 5 times a day."""
    berserker = play(replayer, Created(race="Barbarian", classes=["Berserker"], cp=450))
    assert berserker.blocked == []  # Barbarians are Humans
    rage = next(
        e
        for e in character_sheet(berserker.state, engine).entries
        if e.name == "Berserk Rage"
    )
    assert (rage.uses_per_day, rage.origin) == (9, "Barbarian Berserker")
