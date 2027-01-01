"""Replaying a timeline: CP, MP and Rank accounting, approvals, unknown names, and the
saved form."""

import pytest
from pydantic import ValidationError

from tests.helpers import ELF_MAGE, all_checks, casting, checks, play, skill
from tl_character_creator.character import (
    Adjustment,
    Buy,
    ChangePath,
    Character,
    CharacterCheck,
    Created,
    EarnCP,
    FreeSource,
    GrantFree,
    ReduceSurcharge,
    Replayer,
    SpendCP,
    SpendMP,
)
from tl_character_creator.engine import (
    CastingPurchase,
    Check,
    CombinedPurchase,
    Severity,
    SkillPurchase,
    StatPurchase,
)
from tl_character_creator.rules import DataSet
from tl_character_creator.rules.characters import mp_rate
from tl_character_creator.rules.stats import Stat


def test_unknown_names_block_rather_than_stop_the_replay(replayer: Replayer) -> None:
    """A saved purchase naming something the rules don't have (e.g. a combined
    purchase's own skill, or the list a casting or Runes skill counts towards), not
    naming the list it needs, or buying Multicast without its castings, is a block
    (nothing is added), and the replay goes on (R100)."""
    parts: list[CastingPurchase | SkillPurchase] = [
        CastingPurchase(casting_list="Fire", entry="Ignite"),
        CastingPurchase(casting_list="Fire", entry="Fire Dart 2"),
    ]
    replay = play(
        replayer,
        ELF_MAGE,
        skill("Read/Write School Runes"),
        skill("Juggling"),
        casting("Fire", "Fire Dart 3"),
        casting("Nope", "Fire Dart 2"),
        ReduceSurcharge(casting_list="Nope"),
        Buy(purchase=CombinedPurchase(skill="Multicats", parts=parts)),
        Buy(
            purchase=CastingPurchase(
                casting_list="Fire", entry="Ignite", order_list="fire"
            )
        ),
        Buy(
            purchase=SkillPurchase(
                skill="Read/Write School Runes", casting_list="water"
            )
        ),
        skill("Multicast"),
        casting("Fire", "Fire Dart 2"),
    )
    for index in range(1, 10):
        assert all_checks(replay, index) == [
            (CharacterCheck.UNKNOWN_NAME, Severity.BLOCK)
        ]

    assert all_checks(replay, 10) == []
    assert [o.purchase for o in replay.state.held()][-1] == CastingPurchase(
        casting_list="Fire", entry="Fire Dart 2"
    )


def test_multicast_costs_what_was_paid(replayer: Replayer, data: DataSet) -> None:
    """Skills (New) / user ruling: Multicast costs the CP actually paid for its parts,
    so a later Path change (+1 on every price) doesn't change it."""
    first, second = (e.name for e in data.casting_list("General").lines[0].entries[:2])
    parts: list[CastingPurchase | SkillPurchase] = [
        CastingPurchase(casting_list="General", entry=first),
        CastingPurchase(casting_list="General", entry=second),
    ]
    replay = play(
        replayer,
        ELF_MAGE.model_copy(update={"cp": 100}),
        casting("General", first),
        casting("General", second),
        ChangePath(path="Order"),
        Buy(purchase=CombinedPurchase(skill="Multicast", parts=parts)),
    )
    paid = sum(r.cost or 0 for r in replay.results[1:3])
    assert paid
    assert replay.results[4].cost == paid


def test_flares_multicast(replayer: Replayer) -> None:
    """799, Multicast: "Flare, an Elf Mage has spent 8 CPs on Glowing Mark 2 and 4 CPs
    on Fire Dart 2. The cost for learning Multicast (Glowing Mark 2, Fire Dart 2) is 12
    CPs"."""
    glowing = CastingPurchase(casting_list="Fire", entry="Glowing Mark 2")
    dart = CastingPurchase(casting_list="Fire", entry="Fire Dart 2")
    replay = play(
        replayer,
        ELF_MAGE.model_copy(update={"cp": 100}),
        casting("Fire", "Glowing Mark 1"),
        Buy(purchase=glowing),
        Buy(purchase=dart),
        Buy(purchase=CombinedPurchase(skill="Multicast", parts=[glowing, dart])),
    )
    assert replay.blocked == []
    assert [r.cost for r in replay.results[2:]] == [8, 4, 12]


def test_cp_accounting_and_approvals(replayer: Replayer) -> None:
    """An adjustment adds CP but not Rank; overspending is a warning until approved (the
    approval is saved), and CP available can go below zero."""
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"]),
        Adjustment(cp=7, note="Destiny"),
        skill("Plate Proficiency"),  # 6 of 27
        skill("Plate Specialisation"),  # 12 of 27
        skill("Plate Expertise"),  # 24: overspent
        skill("Plate Mastery", approved=[CharacterCheck.NOT_ENOUGH_CP]),
    )
    assert replay.state.rank == 2  # the adjustment doesn't count for Rank
    assert replay.state.cp_available == 27 - (6 + 12 + 24 + 48)
    [overspent] = replay.results[4].findings
    assert (overspent.check, overspent.approved) == (
        CharacterCheck.NOT_ENOUGH_CP,
        False,
    )
    assert replay.results[5].findings[0].approved
    assert [r.index for r in replay.unapproved] == [4]


def test_mp_convert_at_the_rate_for_the_rank(replayer: Replayer) -> None:
    """Characters page: 1 MP per CP up to Rank 10, 2 MP per CP to Rank 20, ..."""
    assert [mp_rate(cp) for cp in (20, 100, 101, 200, 201)] == [1, 1, 2, 2, 3]
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"]),
        SpendMP(mp=80),  # 20 -> 100 CP
        SpendMP(mp=6),  # 1 MP for CP 101, then 2 MP each: 102, 103; 1 MP left
    )
    assert replay.state.cp_total == 103
    assert replay.state.mp_spent == 85
    assert all_checks(replay, 2) == [(CharacterCheck.MP_LEFT_OVER, Severity.NOTE)]


def test_rank_to_learn_uses_cp_spent_before_the_purchase(
    replayer: Replayer, data: DataSet
) -> None:
    """Castings page: Rank to learn counts the CP spent before the purchase (e.g. a
    level 5 Fire spell bought first is blocked, with 300 CP and the request
    approved)."""
    level_5 = next(
        e.name
        for line in data.casting_list("Fire").lines
        for e in line.entries
        if e.level == 5
    )
    replay = play(
        replayer,
        ELF_MAGE.model_copy(update={"cp": 300}),
        casting("Fire", level_5, approved=[Check.REQUEST]),
    )
    rank = [f for f in replay.results[1].findings if f.check == Check.RANK_TO_LEARN]
    assert rank and rank[0].severity is Severity.BLOCK


def test_threshold_points_count_on_replay(replayer: Replayer) -> None:
    """Elf Life Threshold 27: the 28th point bought costs one more."""
    life = Buy(purchase=StatPurchase(stat=Stat.LIFE))
    replay = play(
        replayer, Created(race="Elf", classes=["Warrior"], cp=200), *[life] * 28
    )
    costs = [r.cost or 0 for r in replay.results[1:]]
    assert costs[26] + 1 == costs[27]
    assert replay.state.stat_points(Stat.LIFE) == 28


def test_free_skills_cost_nothing(replayer: Replayer) -> None:
    """A free skill (e.g. an Amazon's free armour Proficiency) costs no CP."""
    replay = play(
        replayer,
        Created(race="Amazon", classes=["Outrider"]),
        GrantFree(
            purchase=SkillPurchase(skill="Reinforced Leather Proficiency"),
            source=FreeSource.GUILD,
            note="Amazon free armour proficiency",
        ),
    )
    assert (replay.results[1].cost, replay.state.cp_spent) == (0, 0)


def test_timelines_round_trip_through_plain_data() -> None:
    """A character's timeline saves to plain JSON data and loads back unchanged."""
    character = Character(
        name="Test",
        events=[
            Created(race="Elf", classes=["Mage"]),
            casting("General", "Detect Magic"),
            Buy(purchase=StatPurchase(stat=Stat.MANA)),
            GrantFree(
                purchase=SkillPurchase(skill="Combination"), source=FreeSource.OTHER
            ),
        ],
    )
    data = character.model_dump(mode="json")
    assert data["events"][1]["purchase"]["kind"] == "casting"
    assert Character.model_validate(data) == character


def test_first_event_must_be_creation(replayer: Replayer) -> None:
    """Replaying a timeline that doesn't start with the character's creation is an
    error."""
    with pytest.raises(ValueError, match="first event"):
        play(replayer, EarnCP(cp=5))


def test_an_approval_names_a_known_check() -> None:
    """A saved approval names an engine or timeline check: a misspelt one doesn't load
    (it would approve nothing)."""
    purchase = {"kind": "skill", "skill": "Evaluate"}
    assert Buy.model_validate({"purchase": purchase, "approved": ["request"]})
    with pytest.raises(ValidationError):
        Buy.model_validate({"purchase": purchase, "approved": ["requets"]})


def test_a_character_starts_with_its_creation() -> None:
    """A saved character whose first event isn't its creation, or that is created
    twice, doesn't load."""
    created = Created(race="Human", classes=["Warrior"])
    with pytest.raises(ValidationError, match="first event"):
        Character(name="Test", events=[EarnCP(cp=5), created])

    with pytest.raises(ValidationError, match="once"):
        Character(name="Test", events=[created, created])


def test_cp_spent_on_things_the_app_cannot_price(replayer: Replayer) -> None:
    """CP spent on something the app can't price (e.g. a removed skill) counts as spent,
    at the amount given."""
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"]),
        SpendCP(cp=12, note="a removed skill"),
    )
    assert (replay.results[1].cost, replay.state.cp_spent) == (12, 12)


def test_an_agreed_cost_replaces_the_price(replayer: Replayer) -> None:
    """A purchase at a cost agreed with the Character Ref (`cost_override`, e.g. half
    cost Double Strength from a Baron) costs that, not the rules' price."""
    warrior = Created(race="Human", classes=["Warrior"], cp=100)
    plate = SkillPurchase(skill="Plate Proficiency")
    priced = play(replayer, warrior, Buy(purchase=plate))
    agreed = play(replayer, warrior, Buy(purchase=plate, cost_override=1))
    assert priced.results[1].cost != 1
    assert agreed.results[1].cost == 1
    assert agreed.state.cp_spent == 1


def test_an_adjustment_cant_take_cp_earned_below_0(replayer: Replayer) -> None:
    """A negative adjustment towards Rank taking CP earned below 0 is blocked and not
    applied (a negative Rank couldn't be priced: the replay raised); as bonus CP it
    applies (bonus CP can be negative)."""
    warrior = Created(race="Human", classes=["Warrior"], cp=20)
    below = play(replayer, warrior, Adjustment(cp=-21, counts_for_rank=True))
    assert checks(below, 1) == [(CharacterCheck.ADJUSTMENT, Severity.BLOCK)]
    assert below.state.cp_total == 20
    bonus = play(replayer, warrior, Adjustment(cp=-21))
    assert (bonus.state.cp_total, bonus.state.cp_bonus) == (20, -21)


def test_an_adjustment_counts_for_rank_if_it_says_so(replayer: Replayer) -> None:
    """A Character Ref's adjustment adds CP to spend; it counts towards Rank only if it
    says so."""
    warrior = Created(race="Human", classes=["Warrior"], cp=100)
    bonus = play(replayer, warrior, Adjustment(cp=20))
    ranked = play(replayer, warrior, Adjustment(cp=20, counts_for_rank=True))
    assert (bonus.state.rank, bonus.state.cp_available) == (10, 120)
    assert (ranked.state.rank, ranked.state.cp_available) == (12, 120)


def test_each_event_records_the_rank_before_it(replayer: Replayer) -> None:
    """A result carries the character's Rank just before its event: 0 before the
    creation, 2 with the starting 20 CP, 5 once 30 more are earned."""
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"]),
        skill("Ambidexterity"),
        EarnCP(cp=30),
        skill("Set Broken Bone"),
    )
    assert [result.rank for result in replay.results] == [0, 2, 2, 5]
