"""Kingdom Favour: the ledger and the boons (650)."""

import pytest
from pydantic import ValidationError

from tests.helpers import adept, all_checks, casting, checks, free_background, play
from tl_character_creator.character import (
    AdeptSkill,
    AdjustFavour,
    BackgroundApprenticeship,
    Buy,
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
    character_sheet,
    favour_ledger,
)
from tl_character_creator.character.favour import tuition_class
from tl_character_creator.character.identity import trap_purchase
from tl_character_creator.engine import (
    AdeptDetail,
    BackgroundDetail,
    CastingPurchase,
    Check,
    ChoiceValue,
    CostEngine,
    Purchase,
    Severity,
    SkillPurchase,
    StatPurchase,
    WeaponDetail,
)
from tl_character_creator.rules import DataSet, WeaponType
from tl_character_creator.rules.favour import TuitionKind
from tl_character_creator.rules.skill_names import MasteryStep, SkillName, chain_step
from tl_character_creator.rules.stats import Stat


def tuition(kind: TuitionKind, *purchases: Purchase) -> SpendFavour:
    """Spend a Kingdom Favour on a tuition."""
    return SpendFavour(boon=Tuition(tuition=kind, purchases=list(purchases)))


def training(replay: Replay, index: int) -> list[str]:
    """One event's Advanced Training findings: "not_taught", or "taught_if" for what
    Special Tuition opens."""
    wanted = (Check.NOT_TAUGHT, Check.TAUGHT_IF)
    return [f.check for f in replay.results[index].findings if f.check in wanted]


FAVOUR = CharacterCheck.FAVOUR
BLOCK = Severity.BLOCK
NOT_TAUGHT = [Check.NOT_TAUGHT]
TAUGHT = [Check.TAUGHT_IF]


# The ledger -------------------------------------------------------------------------


def test_favour_due_adjusted_and_spent(replayer: Replayer, engine: CostEngine) -> None:
    """650: Rank / 20 by default; the rate "can vary depending upon the behaviour of
    the character" (R133). The ledger is on the character sheet."""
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
    assert character_sheet(replay.state, engine).favour == ledger


def test_delayed_favour_is_an_adjustment(replayer: Replayer) -> None:
    """650: Marshall Eorith "insulted the Baron ... her next point of Kingdom Favour
    was delayed by 10 ranks": a -1 adjustment with a note (R133); holding it back until
    a Rank isn't modelled."""
    eorith = Created(race="Human", classes=["Warrior"], cp=400)  # Rank 40: 2 due
    delay = AdjustFavour(amount=-1, note="insulted the Baron: delayed by 10 Ranks")
    replay = play(replayer, eorith, delay)
    assert checks(replay, 1) == []
    ledger = favour_ledger(replay.state)
    assert (ledger.due, ledger.adjustment, ledger.balance) == (2, -1, 1)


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


def test_tinker_takes_two_adepts(replayer: Replayer) -> None:
    """650, Adept Skill: "Tinker has 4 Kingdom Favour points. She chooses to exchange
    this for 1 use of Piercing (2H Spear) costing 1 Point and 1 use of Through (2H
    Spear) costing 3 Points"."""
    tinker = Created(race="Human", classes=["Warrior"], cp=800)  # Rank 80: 4 due

    adepts = [
        adept("Weapon Adept", "Piercing", 1, type=WeaponType("2H Polearm")),
        adept("Weapon Adept", "Through", 3, type=WeaponType("2H Polearm")),
    ]
    replay = play(
        replayer, tinker, *[SpendFavour(boon=AdeptSkill(purchase=a)) for a in adepts]
    )
    assert [r.cost for r in replay.results[1:]] == [0, 0]
    assert all(replay.state.owns(a) for a in adepts)
    ledger = favour_ledger(replay.state)
    assert [favour for _, favour in ledger.spent] == [1, 3]
    assert ledger.balance == 0
    assert replay.unapproved == []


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


def test_restricted_tuition_for_a_level_of_a_school(replayer: Replayer) -> None:
    """650, Special Tuition (Restricted): Giselle, a Paladin, "asks the Kingdom very
    nicely for level 5 Earth spells. They can learn Earth spells to Level 5, but not
    Water spells" (nor level 6 Earth ones)."""
    giselle = Created(
        race="Human", classes=["Mage"], cp=600, joins=GuildJoining(guild="Paladins")
    )
    earth = ChoiceValue(casting_list="Earth", level=5)
    replay = play(
        replayer,
        giselle,
        SpendFavour(boon=SpecialTuition(opens=[earth], restricted=True)),
        casting("Earth", "Endurance 18"),  # level 5
        casting("Earth", "Endurance 21"),  # level 6
        casting("Water", "Ice Dart 10"),  # level 5
    )
    assert [training(replay, i) for i in (2, 3, 4)] == [TAUGHT, NOT_TAUGHT, NOT_TAUGHT]


def test_restricted_tuition_for_a_chain(replayer: Replayer) -> None:
    """650, Special Tuition (Restricted): "Biscuit has been a very good Artificer and
    asks the Kingdom for teaching in Dispel Miracle. They can learn Dispel Miracle to
    level 10"."""
    biscuit = Created(
        race="Human",
        classes=["Priest"],
        cp=1500,
        path="Chaos",
        joins=GuildJoining(guild="Artificers"),
    )
    chain = ChoiceValue(casting_list="Chaos", chain="Dispel Miracle")
    tuition = SpendFavour(boon=SpecialTuition(opens=[chain], restricted=True))
    dispels = [casting("Chaos", f"Dispel Miracle {n}") for n in range(11)]
    untaught = play(replayer, biscuit, *dispels)
    assert [training(untaught, n + 1) for n in range(5, 11)] == [NOT_TAUGHT] * 6
    taught = play(replayer, biscuit, tuition, *dispels)
    assert [training(taught, n + 2) for n in range(5, 11)] == [TAUGHT] * 6


def test_restricted_tuition_for_three_castings(replayer: Replayer) -> None:
    """650, Special Tuition (Restricted): "Warden Elvin is an Earth Warden ... he uses
    Special Tuition to be taught Spell Weave 6, Spell Weave 7 and Flame Blade 6" (not
    Spell Weave 5 or Flame Blade 5, which he'd need first)."""
    elvin = Created(
        race="Elf",
        classes=["Mage"],
        cp=900,
        joins=GuildJoining(
            guild="Wardens",
            choices={
                "warden_casting_bonus": ["Mage weapon enhancing"],
                "warden_weapon_chain": ["2H Weapon"],
            },
        ),
    )
    opens = [
        ChoiceValue(casting_list="General", chain="Spell Weave", level=6),
        ChoiceValue(casting_list="General", chain="Spell Weave", level=7),
        ChoiceValue(casting_list="Fire", chain="Flame Blade", level=6),
    ]
    replay = play(
        replayer,
        elvin,
        SpendFavour(boon=SpecialTuition(opens=opens, restricted=True)),
        casting("Earth", "Endurance 3"),  # Earth primary
        *[casting("General", f"Spell Weave {n}") for n in range(8)],
        *[casting("Fire", f"Flame Blade {n}") for n in range(7)],
    )
    assert checks(replay, 1) == [(FAVOUR, Severity.WARNING)]  # Character Ref approval
    spell_weave = [training(replay, n + 3) for n in (5, 6, 7)]
    assert spell_weave == [NOT_TAUGHT, TAUGHT, TAUGHT]
    flame_blade = [training(replay, n + 11) for n in (5, 6)]
    assert flame_blade == [NOT_TAUGHT, TAUGHT]


def test_arcane_tuition_archibald(replayer: Replayer) -> None:
    """650, Archibald: a Human Mage following Might bought Control Undead 1 at 18;
    Arcane Tuition buys Control Undead 2 at Priest cost, 10 instead of 30. "He could
    not use it to learn Control Undead 3" (level 5: no access without a request)."""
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
    third = CastingPurchase(casting_list="Death", entry="Control Undead 3")
    replay = play(
        replayer,
        archibald,
        first,
        tuition(TuitionKind.ARCANE, second),
        tuition(TuitionKind.ARCANE, third),
    )
    assert (Check.REQUEST, Severity.WARNING) in all_checks(replay, 3)  # level 5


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
        SkillPurchase(skill=chain_step("2H Weapon", step), detail=axe)
        for step in list(MasteryStep)[:3]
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


def test_a_tuition_buys_any_row_of_its_categories(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R252: a tuition may buy any row of its categories, e.g. a Weapon Adept
    (Battle), a trap (Scouting), a Magic or Miracle Adept (Arcane); Arcane prices
    a Religious row at Priest cost and a Magic one at Mage cost."""
    warrior = Created(race="Human", classes=["Warrior"], cp=800)
    swift = adept(SkillName.WEAPON_ADEPT, "Swift", type=WeaponType.ONE_HANDED_SHARP)
    trap = trap_purchase("Entangle", engine)
    for kind, purchase in (
        (TuitionKind.BATTLE, swift),
        (TuitionKind.SCOUTING, trap),
    ):
        found = checks(play(replayer, warrior, tuition(kind, purchase)), 1)
        assert (FAVOUR, BLOCK) not in found, purchase

    race = engine.dataset.race("Human")
    for skill, klass in (
        (SkillName.MAGIC_ADEPT, "Mage"),
        (SkillName.MIRACLE_ADEPT, "Priest"),
    ):
        purchase = SkillPurchase(skill=skill, level=1)
        boon = Tuition(tuition=TuitionKind.ARCANE, purchases=[purchase])
        assert tuition_class(boon, purchase, "Human", engine) == klass
        assert race.skill(skill).category in ("Magic", "Religious")


def test_background_apprenticeship_is_outside_the_limit(replayer: Replayer) -> None:
    """650: a background skill "at no cost. This does not count towards their limit
    of background skills"."""
    scout = Created(race="Human", classes=["Scout"], background="Nomad")

    apprentice = SpendFavour(boon=BackgroundApprenticeship(skill="Scribing"))
    free = [free_background(n) for n in ("Climbing", "Cooking", "Riding", "Rowing")]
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
