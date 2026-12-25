"""Hero Abilities and Spiritual Influences."""

from datetime import date

import pytest

from tl_character_creator.character import (
    Buy,
    Character,
    CharacterCheck,
    Created,
    Event,
    GainHeroAbility,
    GainInfluence,
    HeroAbility,
    HeroAbilityBoon,
    RemoveInfluence,
    Replay,
    Replayer,
    RestorationOfTheSpirit,
    SpendFavour,
    UseInfluence,
    character_sheet,
)
from tl_character_creator.engine import (
    AdeptDetail,
    CostEngine,
    FavouredDetail,
    Severity,
    SkillPurchase,
    WeaponDetail,
)
from tl_character_creator.rules import (
    DataSet,
    WeaponType,
    check_curation,
    load_curation,
    load_dataset,
)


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


def hero(
    name: str, tier: int = 1, parameters: dict[str, str] | None = None
) -> SpendFavour:
    """Spend Kingdom Favour on a Hero Ability."""
    ability = HeroAbility(name=name, tier=tier, parameters=parameters or {})
    return SpendFavour(boon=HeroAbilityBoon(ability=ability))


def weapon(skill: str, kind: str) -> Buy:
    """Buy a weapon skill of a weapon type."""
    detail = WeaponDetail(type=WeaponType(kind))
    return Buy(purchase=SkillPurchase(skill=skill, detail=detail))


WARRIOR = Created(race="Human", classes=["Warrior"], cp=2000)  # Rank 200: 10 KF
REFS = (CharacterCheck.FAVOUR, Severity.WARNING)


# Hero Abilities ---------------------------------------------------------------------


def test_hero_abilities_from_favour_and_gms(
    replayer: Replayer, engine: CostEngine
) -> None:
    """650: the Hero Ability boon is restricted (Ref approval); "more potent" adds
    Favour; a GM may grant one; an unknown one is text only (R130)."""
    replay = play(
        replayer,
        WARRIOR,
        hero("Tournament Fighter"),
        hero("Tournament Fighter"),
        hero("Bulwark of the Westgate"),
        GainHeroAbility(ability=HeroAbility(name="Battlefield Medic")),
    )
    assert checks(replay, 1) == [REFS]
    assert (CharacterCheck.HERO_ABILITY, Severity.NOTE) in checks(replay, 3)
    sheet = character_sheet(replay.state, engine)
    found = {(h.name, h.tier, h.source, h.known) for h in sheet.hero_abilities}
    assert found == {
        ("Tournament Fighter", 2, "Kingdom Favour", True),
        ("Bulwark of the Westgate", 1, "Kingdom Favour", False),
        ("Battlefield Medic", 1, "granted", True),
    }


def test_flexible_fighter_price_difference_and_refund(replayer: Replayer) -> None:
    """742: 2H sword skills "at the price difference between 2H and 1H sword skill as
    long as he has bought 1H sword skill of that level"; points spent before are
    refunded."""
    one = weapon("1H Weapon Proficiency", "1H Sharp")
    two = weapon("2H Weapon Proficiency", "2H Sharp")
    before = play(replayer, WARRIOR, one, two)
    one_cost, two_cost = before.results[1].cost or 0, before.results[2].cost or 0
    gained = play(replayer, WARRIOR, one, two, hero("Flexible Fighter"))
    assert (CharacterCheck.HERO_ABILITY, Severity.NOTE) in checks(gained, 3)  # refund
    assert gained.state.cp_spent == one_cost + (two_cost - one_cost)
    after = play(
        replayer,
        WARRIOR,
        hero("Flexible Fighter"),
        one,
        two,
        weapon("2H Weapon Specialisation", "2H Sharp"),
    )
    assert after.results[3].cost == two_cost - one_cost
    spec = weapon("2H Weapon Specialisation", "2H Sharp")
    spec_alone = play(replayer, WARRIOR, one, two, spec)
    assert after.results[4].cost == spec_alone.results[3].cost  # no 1H Spec: full


def test_flexible_fighter_tiers_and_variants(replayer: Replayer) -> None:
    """At 2 KF it also covers Favoured / Chosen Weapon; parameters make a variant
    (blunt weapons, R130)."""

    def favoured(kind: str) -> Buy:
        """Buy Favoured Weapon for a weapon of a type."""
        detail = FavouredDetail(type=WeaponType(kind), weapon=f"{kind} weapon")
        return Buy(purchase=SkillPurchase(skill="Favoured Weapon", detail=detail))

    plain = play(replayer, WARRIOR, favoured("1H Sharp"), favoured("2H Sharp"))
    tier_one = play(
        replayer,
        WARRIOR,
        hero("Flexible Fighter"),
        favoured("1H Sharp"),
        favoured("2H Sharp"),
    )
    tier_two = play(
        replayer,
        WARRIOR,
        hero("Flexible Fighter", tier=2),
        favoured("1H Sharp"),
        favoured("2H Sharp"),
    )
    assert tier_one.results[3].cost == plain.results[2].cost
    assert tier_two.results[3].cost == (plain.results[2].cost or 0) - (
        plain.results[1].cost or 0
    )
    blunt = play(
        replayer,
        WARRIOR,
        hero("Flexible Fighter", parameters={"from": "1H Blunt", "to": "2H Blunt"}),
        weapon("1H Weapon Proficiency", "1H Blunt"),
        weapon("2H Weapon Proficiency", "2H Blunt"),
        weapon("1H Weapon Proficiency", "1H Sharp"),
        weapon("2H Weapon Proficiency", "2H Sharp"),
    )
    assert (blunt.results[3].cost or 0) < (blunt.results[5].cost or 0)


def test_air_blast_adept_allows_extra_adepts(replayer: Replayer) -> None:
    """742: Piercing for Air Blast "as a level 1 spell adept" (1 KF); Through as level
    3, after a use of Piercing (2 KF)."""
    mage = Created(race="Human", classes=["Mage"], cp=2000)

    def adept(ability: str, level: int, chain: str = "Air Blast") -> Buy:
        """Buy a Magic Adept ability for an Air chain."""
        detail = AdeptDetail(ability=ability, casting_list="Air", chain=chain)
        purchase = SkillPurchase(skill="Magic Adept", level=level, detail=detail)
        return Buy(purchase=purchase)

    detail_block = (CharacterCheck.DETAIL, Severity.BLOCK)
    assert detail_block in checks(play(replayer, mage, adept("Piercing", 1)), 1)
    replay = play(
        replayer,
        mage,
        hero("Air Blast Adept", tier=2),
        adept("Through", 3),
        adept("Piercing", 1),
        adept("Through", 3),
        adept("Piercing", 1, chain="Lightning Bolt"),
    )
    assert checks(replay, 2) == [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert checks(replay, 3) == []
    assert detail_block in checks(replay, 5)  # only Air Blast


# Spiritual Influences ---------------------------------------------------------------


def test_spiritual_influences_last_a_time_or_uses(
    replayer: Replayer, engine: CostEngine
) -> None:
    """530 / R134: a name, a list and a level; a start date of its own; it may end on
    a date or after a number of uses; removing it removes its Hero Ability."""
    pod = GainInfluence(
        name="Touched by the Hand of Pod",
        casting_list="Tree",
        level=1,
        started=date(2026, 6, 1),
        uses=2,
        hero_ability=HeroAbility(name="Plant Walk once a day"),
    )
    use = UseInfluence(name="Touched by the Hand of Pod")
    replay = play(replayer, WARRIOR, pod, use, use, use, pod)
    assert checks(replay, 3) == []
    assert checks(replay, 4) == [(CharacterCheck.INFLUENCE, Severity.BLOCK)]
    assert checks(replay, 5) == [(CharacterCheck.INFLUENCE, Severity.BLOCK)]  # held
    sheet = character_sheet(replay.state, engine)
    assert [(i.name, i.ended) for i in sheet.influences] == [
        ("Touched by the Hand of Pod", True)
    ]
    assert [h.source for h in sheet.hero_abilities] == [
        "influence: Touched by the Hand of Pod"
    ]
    timed = pod.model_copy(update={"uses": None, "ends": date(2027, 6, 1)})
    held = play(replayer, WARRIOR, timed)
    assert (
        not character_sheet(held.state, engine, today=date(2027, 1, 1))
        .influences[0]
        .ended
    )
    assert (
        character_sheet(held.state, engine, today=date(2027, 7, 1)).influences[0].ended
    )
    removed = play(replayer, WARRIOR, timed, RemoveInfluence(name=timed.name))
    assert character_sheet(removed.state, engine).hero_abilities == []
    restored = play(
        replayer,
        WARRIOR,
        timed,
        SpendFavour(boon=RestorationOfTheSpirit(influence=timed.name)),
    )
    assert checks(restored, 2) == [REFS]
    assert character_sheet(restored.state, engine).influences == []


def test_changed_hero_ability_examples_are_reported(data: DataSet) -> None:
    """The example page's names and costs are checked against the curated list."""
    curation = load_curation()
    edited = [
        h.model_copy(update={"cost": "5 KF"}) if h.name == "Battlefield Medic" else h
        for h in curation.hero_abilities
        if h.name != "Extended Aura"
    ]
    report = check_curation(
        data, curation.model_copy(update={"hero_abilities": edited})
    )
    assert any("Battlefield Medic" in s for s in report.stale)
    assert any("Extended Aura" in u for u in report.uncurated)
