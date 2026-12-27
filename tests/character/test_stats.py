"""Stats on the sheet: from purchases and class sections, guild bonuses current and
kept, and abilities that scale with Rank."""

from tests.helpers import at, casting, play, skill
from tl_character_creator.character import (
    Buy,
    CharacterCheck,
    Created,
    EarnCP,
    GuildJoining,
    JoinGuild,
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


def test_yriana_keeps_the_paladin_protection(
    replayer: Replayer, engine: CostEngine
) -> None:
    """77, Joining a Guild, Yriana: a Priest of Life leaves the Paladins at Rank 12
    with immunity to fear, Lay on Hands for 12, +1 Normal and Power armour and a
    dedicated weapon; she retains "ONLY the +1 Normal and Power protection if she
    keeps to the Paladin requirements". A Humacti from Rank 17, she recognises Undead
    (with Detect Undead), buys Turn Undead 3 at half cost, is immune to Undead fear,
    and at Rank 27 (Guild Rank 10) gains +1 armour against Undead, and the Willpower
    and Toughness bonuses."""
    yriana = Created(
        race="Human",
        classes=["Priest"],
        cp=120,
        path="Life",
        joins=GuildJoining(guild="Paladins"),
    )
    turn = [casting("Life", f"Turn Undead {n}") for n in (1, 2, 3)]
    paladin = character_sheet(play(replayer, yriana, *turn[:2]).state, engine)
    lay_on_hands = next(e for e in paladin.entries if e.name == "Lay on Hands")
    assert lay_on_hands.pool == 12
    assert any(e.kind == "immunity" and "fear" in e.name for e in paladin.entries)
    assert any(e.name == "Dedicated weapon" for e in paladin.entries)
    chest = at(paladin.armour)
    assert (chest.normal, chest.power) == (1, 1)
    humacti = [
        LeaveGuild(),
        EarnCP(cp=50),  # Rank 17
        JoinGuild(guild="Humacti", approved=[CharacterCheck.JOINING]),
        turn[2],
    ]
    replay = play(replayer, yriana, *turn[:2], *humacti, EarnCP(cp=100))
    assert (replay.state.rank, replay.state.guild_rank) == (27, 10)
    assert replay.results[6].cost == 5
    assert play(replayer, yriana, *turn).results[3].cost == 10  # as a Paladin
    stats = character_stats(replay.state, engine)
    bonuses = {(c.stat, c.amount, c.condition) for c in stats.conditional}
    paladins = "while following the Paladins requirements"
    undead = "against Undead attacks only"
    assert {
        ("normal armour", 1, paladins),
        ("power armour", 1, paladins),
        ("normal armour", 1, undead),
        ("power armour", 1, undead),
    } <= bonuses
    resisting = {
        (c.stat, c.amount) for c in stats.conditional if "Necromancers" in c.condition
    }
    assert resisting == {("willpower", 1), ("toughness", 1)}
    entries = character_sheet(replay.state, engine).entries
    names = [e.name for e in entries]
    assert "Lay on Hands" not in names
    assert "Immune to Death and Necromantic Fear" in names
    assert any(e.text and "Recognise Undead" in e.text for e in entries)
    before = play(replayer, yriana, *turn[:2], *humacti, EarnCP(cp=90))  # Rank 26
    early = character_stats(before.state, engine).conditional
    assert [c.amount for c in early if c.condition == undead] == [0, 0]


def test_sheet_abilities_scale_with_rank(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Barbarian Berserkers rage Rank / 5 times a day (538: "Ferrus, a Rank 50
    Barbarian, has 10 uses of Rage per day")."""
    for cp, uses in ((450, 9), (500, 10)):
        berserker = play(
            replayer, Created(race="Barbarian", classes=["Berserker"], cp=cp)
        )
        assert berserker.blocked == []  # Barbarians are Humans
        rage = next(
            e
            for e in character_sheet(berserker.state, engine).entries
            if e.name == "Berserk Rage"
        )
        assert (rage.uses_per_day, rage.origin) == (uses, "Barbarian Berserker")
