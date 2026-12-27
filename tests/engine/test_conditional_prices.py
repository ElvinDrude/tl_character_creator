"""Guild prices with a condition: worked out from the purchase where it can be
(Tanning, Knockback, a Towers mage's Magic Ritual 0, the Healers' masteries), else
offered for the player to confirm on the purchase (R152, R153)."""

from tests.helpers import adept, background, cost, in_guild, messages, play, ritual
from tl_character_creator.character import (
    Buy,
    CharacterCheck,
    Created,
    GuildJoining,
    Replayer,
)
from tl_character_creator.engine import (
    CastingPurchase,
    CostEngine,
    PricingContext,
)
from tl_character_creator.rules.weapons import WeaponType
from tl_character_creator.sheets.report import LinePrice

# Worked out from the purchase -------------------------------------------------------


def test_foresters_tanning_at_half_cost(engine: CostEngine) -> None:
    """Foresters: "the Tanning Background Skill at half cost": only Tanning."""
    plain = PricingContext(race="Human", classes=["Scout"])
    forester = in_guild(plain, "Foresters")
    full = cost(engine, background("Tanning"), plain)
    assert cost(engine, background("Tanning"), forester) == max(1, full // 2)
    assert cost(engine, background("Cooking"), forester) == full
    assert engine.price(background("Tanning"), forester).conditional == []


def test_might_knockback_at_two_thirds(engine: CostEngine) -> None:
    """Temple of Might: "the Knockback skill at two thirds cost. Other Weapon Adepts
    are learnt at normal cost"."""
    plain = PricingContext(race="Human", classes=["Warrior"])
    might = in_guild(plain, "Temple of Might")
    sharp = WeaponType.ONE_HANDED_SHARP
    knockback = adept("Weapon Adept", "Knockback", 0, type=sharp)
    disarm = adept("Weapon Adept", "Disarm", 0, type=sharp)
    full = cost(engine, knockback, plain)
    assert cost(engine, knockback, might) == full * 2 // 3
    assert cost(engine, disarm, might) == cost(engine, disarm, plain)


def test_towers_ritual_zero_for_the_primary_school(engine: CostEngine) -> None:
    """Towers: "Magic Ritual Level 0 for his own School at half cost": not level 1,
    nor another school's."""
    order = {"Fire": 0, "Earth": 1, "Air": 1}
    plain = PricingContext(race="Human", classes=["Mage"], casting_order=order)
    tower = in_guild(plain, "Towers")
    assert (
        cost(engine, ritual("Fire", 0).purchase, tower)
        == cost(engine, ritual("Fire", 0).purchase, plain) // 2
    )
    for other in (ritual("Fire", 1).purchase, ritual("Earth", 0).purchase):
        assert cost(engine, other, tower) == cost(engine, other, plain)


def test_healers_masteries_in_healing_castings(engine: CostEngine) -> None:
    """Healers: "spell and miracle masteries in spells and miracles which heal (as
    listed above) at half cost": a Miracle Adept for Heal Life, not for Holy Word."""
    order = {"Life": 0}
    plain = PricingContext(race="Human", classes=["Priest"], casting_order=order)
    healer = in_guild(plain, "Healers")

    heal = adept(
        "Miracle Adept", "Extend Range", 1, casting_list="Life", chain="Heal Life"
    )
    assert cost(engine, heal, healer) == max(1, cost(engine, heal, plain) // 2)
    other = adept(
        "Miracle Adept", "Extend Range", 1, casting_list="Life", chain="Holy Word"
    )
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
    chaos = CHAOS_MAGE.model_copy(
        update={"joins": GuildJoining(guild="Temple of Chaos"), "path": "Chaos"}
    )
    offered = play(replayer, chaos, fire_dart())
    [offer] = messages(offered, 1, CharacterCheck.CONDITION)
    assert "if confirmed" in offer
    confirmed = play(replayer, chaos, fire_dart(condition_met=True))
    [taken] = messages(confirmed, 1, CharacterCheck.CONDITION)
    assert "as confirmed" in taken
    full, half = offered.results[1].cost, confirmed.results[1].cost
    assert full is not None and half == full // 2


def test_a_confirmation_with_no_offer_is_noted(replayer: Replayer) -> None:
    """Confirming a condition no guild price has charges the full price, with a
    note."""
    replay = play(replayer, CHAOS_MAGE, fire_dart(condition_met=True))
    [message] = messages(replay, 1, CharacterCheck.CONDITION)
    assert "no conditional price applies" in message


def test_a_sheet_cost_matching_a_conditional_price_is_confirmed() -> None:
    """R153: a recorded cost equal to the conditional price (and not the full one)
    takes it, naming the condition."""
    price = LinePrice(full=4, conditional=2, conditions=["damage spells only"])
    assert price.matching(2) == (2, "conditional price: damage spells only")
    assert price.matching(4) == (4, None)
    assert price.matching(3) == (4, None)
    assert LinePrice(full=4, conditional=4).matching(4) == (4, None)
