"""Kingdom Favour: the ledger and the boons (650)."""

import pytest
from pydantic import ValidationError

from tl_character_creator.character import (
    AdeptSkill,
    AdjustFavour,
    BackgroundApprenticeship,
    Buy,
    Character,
    CharacterCheck,
    Created,
    Event,
    GiftOfWealth,
    GrantFree,
    GuildJoining,
    Replay,
    Replayer,
    SpecialTuition,
    SpendFavour,
    ThresholdIncrease,
    Tuition,
    favour_ledger,
)
from tl_character_creator.character.events import FreeSource
from tl_character_creator.engine import (
    AdeptDetail,
    BackgroundDetail,
    CastingPurchase,
    ChoiceValue,
    CostEngine,
    Purchase,
    Severity,
    SkillPurchase,
    StatPurchase,
    WeaponDetail,
)
from tl_character_creator.rules import DataSet, WeaponType, load_curation
from tl_character_creator.rules.favour import TuitionKind
from tl_character_creator.rules.stats import Stat


@pytest.fixture(scope="module")
def replayer(data: DataSet) -> Replayer:
    return Replayer(CostEngine(data, load_curation()))


def play(replayer: Replayer, *events: Event) -> Replay:
    """Replay a timeline."""
    return replayer.replay(Character(name="Test", events=list(events)))


def checks(replay: Replay, index: int) -> list[tuple[str, Severity]]:
    """One event's own findings as (check, severity) pairs (not the engine's)."""
    own = {c.value for c in CharacterCheck}
    return [
        (f.check, f.severity) for f in replay.results[index].findings if f.check in own
    ]


def tuition(kind: TuitionKind, *purchases: Purchase) -> SpendFavour:
    """Spend a Kingdom Favour on a tuition."""
    return SpendFavour(boon=Tuition(tuition=kind, purchases=list(purchases)))


FAVOUR = CharacterCheck.FAVOUR
BLOCK = Severity.BLOCK


# The ledger -------------------------------------------------------------------------


def test_favour_due_adjusted_and_spent(replayer: Replayer) -> None:
    """650: Rank / 20 by default; the rate "can vary depending upon the behaviour of
    the character" (R133)."""
    hero = Created(race="Human", classes=["Warrior"], cp=400)  # Rank 40: 2 due
    item = SpendFavour(boon=GiftOfWealth(item="Superior sword"))
    replay = play(
        replayer,
        hero,
        AdjustFavour(amount=1, note="defended the West Gate"),
        item,
        item,
        item,
        item,
    )
    assert [checks(replay, i) for i in (2, 3, 4)] == [[], [], []]
    assert checks(replay, 5) == [(FAVOUR, Severity.WARNING)]  # a fourth, with 3
    ledger = favour_ledger(replay.state)
    assert (ledger.due, ledger.adjustment, ledger.balance) == (2, 1, -1)
    assert ledger.spent[0] == ("Gift of Wealth: Superior sword (up to 21 groats)", 1)


def test_gift_of_wealth_equipment_needs_its_rank(replayer: Replayer) -> None:
    """650 / R135: requisitioned equipment needs Rank 20 / 60 / 100 for 1 / 2 / 3
    Favour; value (21 groats per Favour) has no Rank limit."""
    hero = Created(race="Human", classes=["Warrior"], cp=700)  # Rank 70

    def gift(item: str, favour: int, equipment: bool) -> SpendFavour:
        """Spend Favour on a Gift of Wealth: equipment, or its value."""
        boon = GiftOfWealth(item=item, favour=favour, equipment=equipment)
        return SpendFavour(boon=boon)

    replay = play(
        replayer,
        hero,
        AdjustFavour(amount=10),
        gift("Legendary sword", 3, equipment=True),
        gift("Masterwork sword", 2, equipment=True),
        gift("Groats", 3, equipment=False),
    )
    assert (FAVOUR, BLOCK) in checks(replay, 2)  # Rank 100 for 3 Favour
    assert checks(replay, 3) == []
    assert checks(replay, 4) == []  # 63 groats at Rank 70
    assert favour_ledger(replay.state).spent[2] == (
        "Gift of Wealth: Groats (up to 63 groats)",
        3,
    )


# Boons ------------------------------------------------------------------------------


def test_threshold_increase_cheapens_later_points(
    replayer: Replayer, data: DataSet
) -> None:
    """650 / R128: Mana Threshold +20, for points bought after it; any number."""
    mage = Created(race="Human", classes=["Mage"], cp=2000)
    threshold = data.race("Human").mana.threshold

    def mana(points: int) -> list[Event]:
        """Buy points of Mana, one event each."""
        return [
            Buy(purchase=StatPurchase(stat=Stat.MANA, bought_before=0))
            for _ in range(points)
        ]

    plain = play(replayer, mage, *mana(threshold + 1))
    increase = SpendFavour(boon=ThresholdIncrease(stat=Stat.MANA))
    raised = play(replayer, mage, *mana(threshold), increase, increase, *mana(1))
    over = plain.results[threshold + 1].cost or 0
    assert raised.results[threshold + 3].cost == over - 1  # back in the first band
    assert raised.state.threshold_bonus == {"mana": 40}


def test_adept_skill_is_free_at_its_level(replayer: Replayer) -> None:
    """650: Adept Skill gives an Adept for no CP, its Favour cost being its level;
    anything but an Adept is blocked."""
    warrior = Created(race="Human", classes=["Warrior"], cp=800)
    piercing = SkillPurchase(
        skill="Weapon Adept",
        level=1,
        detail=AdeptDetail(ability="Piercing", type=WeaponType("2H Polearm")),
    )
    boon = SpendFavour(boon=AdeptSkill(purchase=piercing))
    not_adept = SpendFavour(
        boon=AdeptSkill(purchase=SkillPurchase(skill="Ambidexterity"))
    )
    replay = play(replayer, warrior, boon, not_adept)
    assert replay.results[1].cost == 0
    assert replay.state.owns(piercing)
    assert favour_ledger(replay.state).spent[0][1] == 1  # level 1: 1 Favour
    assert (FAVOUR, BLOCK) in checks(replay, 2)


def test_special_tuition_counts_as_training(replayer: Replayer) -> None:
    """650: "the ability to purchase 1 skill that they would not normally have access
    to": Lethal Strike is [RESTRICTED] without a guild's Advanced Training."""
    scout = Created(race="Human", classes=["Scout"], cp=400)
    dagger = Buy(purchase=SkillPurchase(skill="Dagger Proficiency"))
    lethal = Buy(purchase=SkillPurchase(skill="Lethal Strike"))
    plain = play(replayer, scout, dagger, lethal)
    assert any(f.check == "not_taught" for f in plain.results[2].findings)
    opens = SpecialTuition(opens=[ChoiceValue(skill="Lethal Strike")], restricted=True)
    taught = play(replayer, scout, SpendFavour(boon=opens), dagger, lethal)
    assert checks(taught, 1) == [(FAVOUR, Severity.WARNING)]  # restricted: Ref approval
    assert not any(f.check == "not_taught" for f in taught.results[3].findings)
    two = SpecialTuition(
        opens=[ChoiceValue(skill="Lethal Strike"), ChoiceValue(skill="Evaluate")]
    )
    assert (FAVOUR, BLOCK) in checks(play(replayer, scout, SpendFavour(boon=two)), 1)


def test_arcane_tuition_archibald(replayer: Replayer) -> None:
    """650, Archibald: a Human Mage following Might bought Control Undead 1 at 18;
    Arcane Tuition buys Control Undead 2 at Priest cost, 10 instead of 30."""
    archibald = Created(race="Human", classes=["Mage"], cp=200, path="Might")
    first = Buy(
        purchase=CastingPurchase(casting_list="Death", entry="Control Undead 1")
    )
    second = CastingPurchase(casting_list="Death", entry="Control Undead 2")
    replay = play(replayer, archibald, first, tuition(TuitionKind.ARCANE, second))
    assert replay.results[1].cost == 18
    assert replay.results[2].cost == 10
    full = play(replayer, archibald, first, Buy(purchase=second))
    assert full.results[2].cost == 30


def test_battle_tuition_caled(replayer: Replayer) -> None:
    """650, Caled: an Elf Warden buys 2H Axe Expertise at 60 with the Wardens' half
    cost, or 40 at Warrior cost with Battle Tuition, but not 20 with both."""
    caled = Created(
        race="Elf",
        classes=["Mage"],
        cp=1000,
        joins=GuildJoining(
            guild="Wardens",
            choices={
                "warden_weapon_chain": ["2H Weapon"],
                "warden_casting_bonus": ["Mage defensive"],
            },
        ),
    )
    axe = WeaponDetail(type=WeaponType("2H Sharp"))
    steps = [
        SkillPurchase(skill=f"2H Weapon {step}", detail=axe)
        for step in ("Proficiency", "Specialisation", "Expertise")
    ]
    bought = [Buy(purchase=p) for p in steps[:2]]
    warden = play(replayer, caled, *bought, Buy(purchase=steps[2]))
    assert warden.results[3].cost == 60
    tutored = play(replayer, caled, *bought, tuition(TuitionKind.BATTLE, steps[2]))
    assert tutored.results[3].cost == 40


def test_tuitions_cover_one_purchase_of_their_kind(replayer: Replayer) -> None:
    """R129: one purchase per tuition, of its kind; 6 Life or 10 Mana / Standing."""
    warrior = Created(race="Human", classes=["Warrior"], cp=800)
    life = StatPurchase(stat=Stat.LIFE, bought_before=0)
    evaluate = SkillPurchase(skill="Evaluate")
    dagger = SkillPurchase(skill="Dagger Proficiency")
    cases = {
        "six Life": (tuition(TuitionKind.BATTLE, *[life] * 6), False),
        "seven Life": (tuition(TuitionKind.BATTLE, *[life] * 7), True),
        "two skills": (tuition(TuitionKind.SCOUTING, evaluate, dagger), True),
        "a knowledge skill": (tuition(TuitionKind.SCOUTING, evaluate), False),
        "a weapon by Scouting": (tuition(TuitionKind.SCOUTING, dagger), True),
        "a skill by Arcane": (tuition(TuitionKind.ARCANE, evaluate), True),
    }
    for name, (event, blocked) in cases.items():
        found = (FAVOUR, BLOCK) in checks(play(replayer, warrior, event), 1)
        assert found == blocked, name

    for kind in TuitionKind:  # an unknown name blocks, rather than stopping the replay
        unknown = tuition(kind, SkillPurchase(skill="Nonsense Proficiency"))
        found = checks(play(replayer, warrior, unknown), 1)
        assert found == [(CharacterCheck.UNKNOWN_NAME, BLOCK)], kind


def test_background_apprenticeship_is_outside_the_limit(replayer: Replayer) -> None:
    """650: a background skill "at no cost. This does not count towards their limit
    of background skills"."""
    scout = Created(race="Human", classes=["Scout"], background="Nomad")

    def background(name: str) -> GrantFree:
        """A free background skill at Proficiency."""
        detail = BackgroundDetail(name=name)
        purchase = SkillPurchase(skill="Background Skills", detail=detail)
        return GrantFree(purchase=purchase, source=FreeSource.BACKGROUND)

    apprentice = SpendFavour(boon=BackgroundApprenticeship(skill="Scribing"))
    free = [background(n) for n in ("Climbing", "Cooking", "Riding", "Rowing")]
    replay = play(replayer, scout, apprentice, *free)
    assert replay.results[1].cost == 0
    assert [checks(replay, i) for i in range(2, 6)] == [[], [], [], []]  # 4 still free
    mastery = SkillPurchase(
        skill="Background Skills", level=2, detail=BackgroundDetail(name="Scribing")
    )
    assert replay.state.owns(mastery)  # "at the Mastery level"


def test_a_saved_grant_cant_claim_kingdom_favour() -> None:
    """Only the replay grants a skill for Kingdom Favour (or from the race table): a
    saved `GrantFree` naming either source doesn't load."""
    for source in ("kingdom_favour", "race"):
        with pytest.raises(ValidationError):
            GrantFree.model_validate(
                {"purchase": {"kind": "skill", "skill": "Evaluate"}, "source": source}
            )


def test_points_already_bought_arent_saved() -> None:
    """A stat point's `bought_before` is worked out on replay, so it isn't saved."""
    life = Buy(purchase=StatPurchase(stat=Stat.LIFE, bought_before=12))
    assert "bought_before" not in life.model_dump()["purchase"]
