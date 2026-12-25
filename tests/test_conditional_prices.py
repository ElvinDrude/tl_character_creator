"""Guild prices with a condition: worked out from the purchase where it can be
(Tanning, Knockback, a Towers mage's Magic Ritual 0, the Healers' masteries), else
offered for the player to confirm on the purchase (R152, R153)."""

import pytest

from tl_character_creator.character import (
    Buy,
    Character,
    CharacterCheck,
    Created,
    Event,
    Replay,
    Replayer,
)
from tl_character_creator.engine import (
    AdeptDetail,
    BackgroundDetail,
    CastingPurchase,
    CostEngine,
    GuildMembership,
    PricingContext,
    Purchase,
    SkillPurchase,
)
from tl_character_creator.rules import DataSet, load_curation, load_dataset
from tl_character_creator.rules.weapons import WeaponType
from tl_character_creator.sheets.report import LinePrice


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(data: DataSet, engine: CostEngine) -> Replayer:
    return Replayer(data, engine)


def cost(engine: CostEngine, purchase: Purchase, context: PricingContext) -> int:
    """The price's cost, for brevity."""
    return engine.price(purchase, context).cost


def member(context: PricingContext, guild: str) -> PricingContext:
    """The same character in a guild."""
    return context.model_copy(update={"guild": GuildMembership(guild=guild)})


def play(replayer: Replayer, *events: Event) -> Replay:
    """Replay a timeline."""
    return replayer.replay(Character(name="Test", events=list(events)))


def conditions(replay: Replay, index: int) -> list[str]:
    """One event's notes about conditional prices."""
    return [
        f.message
        for f in replay.results[index].findings
        if f.check == CharacterCheck.CONDITION
    ]


# Worked out from the purchase -------------------------------------------------------


def test_foresters_tanning_at_half_cost(engine: CostEngine) -> None:
    """Foresters: "the Tanning Background Skill at half cost": only Tanning."""
    plain = PricingContext(race="Human", classes=["Scout"])
    forester = member(plain, "Foresters")

    def background(name: str) -> SkillPurchase:
        """A background skill level by name."""
        return SkillPurchase(
            skill="Background Skills", detail=BackgroundDetail(name=name)
        )

    full = cost(engine, background("Tanning"), plain)
    assert cost(engine, background("Tanning"), forester) == max(1, full // 2)
    assert cost(engine, background("Cooking"), forester) == full
    assert engine.price(background("Tanning"), forester).conditional == []


def test_might_knockback_at_two_thirds(engine: CostEngine) -> None:
    """Temple of Might: "the Knockback skill at two thirds cost. Other Weapon Adepts
    are learnt at normal cost"."""
    plain = PricingContext(race="Human", classes=["Warrior"])
    might = member(plain, "Temple of Might")

    def adept(ability: str) -> SkillPurchase:
        """A Weapon Adept ability for 1H Sharp."""
        detail = AdeptDetail(ability=ability, type=WeaponType.ONE_HANDED_SHARP)
        return SkillPurchase(skill="Weapon Adept", detail=detail)

    full = cost(engine, adept("Knockback"), plain)
    assert cost(engine, adept("Knockback"), might) == full * 2 // 3
    assert cost(engine, adept("Disarm"), might) == cost(engine, adept("Disarm"), plain)


def test_towers_ritual_zero_for_the_primary_school(engine: CostEngine) -> None:
    """Towers: "Magic Ritual Level 0 for his own School at half cost": not level 1,
    nor another school's."""
    order = {"Fire": 0, "Earth": 1, "Air": 1}
    plain = PricingContext(race="Human", classes=["Mage"], casting_order=order)
    tower = member(plain, "Towers")

    def ritual(school: str, level: int) -> SkillPurchase:
        """A Magic Ritual level for a school."""
        return SkillPurchase(skill="Magic Ritual", level=level, casting_list=school)

    assert (
        cost(engine, ritual("Fire", 0), tower)
        == cost(engine, ritual("Fire", 0), plain) // 2
    )
    for other in (ritual("Fire", 1), ritual("Earth", 0)):
        assert cost(engine, other, tower) == cost(engine, other, plain)


def test_healers_masteries_in_healing_castings(engine: CostEngine) -> None:
    """Healers: "spell and miracle masteries in spells and miracles which heal (as
    listed above) at half cost": a Miracle Adept for Heal Life, not for Holy Word."""
    order = {"Life": 0}
    plain = PricingContext(race="Human", classes=["Priest"], casting_order=order)
    healer = member(plain, "Healers")

    def adept(casting_list: str, chain: str) -> SkillPurchase:
        """Miracle Adept Extend Range for a chain."""
        detail = AdeptDetail(
            ability="Extend Range", casting_list=casting_list, chain=chain
        )
        return SkillPurchase(skill="Miracle Adept", level=1, detail=detail)

    heal = adept("Life", "Heal Life")
    assert cost(engine, heal, healer) == max(1, cost(engine, heal, plain) // 2)
    other = adept("Life", "Holy Word")
    assert cost(engine, other, healer) == cost(engine, other, plain)


# Confirmed on the purchase ----------------------------------------------------------


CHAOS_MAGE = Created(race="Human", classes=["Mage"], cp=200)


def fire_dart(condition_met: bool = False) -> Buy:
    """Buy Fire Dart 4 (a level 0 Fire spell that causes damage directly)."""
    purchase = CastingPurchase(casting_list="Fire", entry="Fire Dart 4")
    return Buy(purchase=purchase, condition_met=condition_met)


def test_a_condition_is_offered_then_confirmed(replayer: Replayer) -> None:
    """Temple of Chaos: "spells which destroy objects or cause damage directly" at half
    cost. Unconfirmed: the full price, with a note offering the cheaper one;
    confirmed: the cheaper price (R152)."""
    chaos = CHAOS_MAGE.model_copy(update={"guild": "Temple of Chaos", "path": "Chaos"})
    offered = play(replayer, chaos, fire_dart())
    [offer] = conditions(offered, 1)
    assert "if confirmed" in offer
    confirmed = play(replayer, chaos, fire_dart(condition_met=True))
    [taken] = conditions(confirmed, 1)
    assert "as confirmed" in taken
    full, half = offered.results[1].cost, confirmed.results[1].cost
    assert full is not None and half == full // 2


def test_a_confirmation_with_no_offer_is_noted(replayer: Replayer) -> None:
    """Confirming a condition no guild price has charges the full price, with a
    note."""
    replay = play(replayer, CHAOS_MAGE, fire_dart(condition_met=True))
    [message] = conditions(replay, 1)
    assert "no conditional price applies" in message


def test_a_sheet_cost_matching_a_conditional_price_is_confirmed() -> None:
    """R153: a recorded cost equal to the conditional price (and not the full one)
    takes it, naming the condition."""
    price = LinePrice(full=4, conditional=2, conditions=["damage spells only"])
    assert price.matching(2) == (2, "conditional price: damage spells only")
    assert price.matching(4) == (4, None)
    assert price.matching(3) == (4, None)
    assert LinePrice(full=4, conditional=4).matching(4) == (4, None)
