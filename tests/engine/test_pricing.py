"""The cost engine: the rules pages' worked examples, then guild effects."""

import pytest

from tests.helpers import cost
from tl_character_creator.engine import (
    CastingPurchase,
    ChoiceValue,
    CombinedPurchase,
    CostEngine,
    GuildMembership,
    NotPurchasableError,
    PricingContext,
    SkillPurchase,
    StatPurchase,
)
from tl_character_creator.engine.details import FavouredDetail, WeaponDetail
from tl_character_creator.rules import WeaponType
from tl_character_creator.rules.skill_names import (
    MasteryStep,
    SkillChain,
    SkillName,
    chain_step,
)
from tl_character_creator.rules.stats import Stat

SHARP = WeaponDetail(type=WeaponType("1H Sharp"))


def spell(casting_list: str, entry: str) -> CastingPurchase:
    """Shorthand for a casting purchase."""
    return CastingPurchase(casting_list=casting_list, entry=entry)


# Worked examples from the rules pages ------------------------------------------------


def test_winterlight_school_order(engine: CostEngine) -> None:
    """Magic page: an Elf Mage with General primary, Fire secondary, Earth & Air
    tertiary."""
    winterlight = PricingContext(
        race="Elf",
        classes=["Mage"],
        casting_order={"General": 0, "Fire": 1, "Earth": 2, "Air": 2},
    )
    assert cost(engine, spell("General", "Detect Magic"), winterlight) == 2
    ritual = SkillPurchase(skill="Magic Ritual", level=0, casting_list="Fire")
    assert cost(engine, ritual, winterlight) == 9
    assert cost(engine, spell("Earth", "Endurance 3"), winterlight) == 6
    assert cost(engine, spell("Air", "Air Blast 2"), winterlight) == 6


def test_non_principle_path_miracles_are_a_level_higher(engine: CostEngine) -> None:
    """Religion page: Carlsberg, a Human Priest of Justice, learns Heal Wounds 4."""
    carlsberg = PricingContext(
        race="Human",
        classes=["Priest"],
        casting_order={"Justice": 0, "Order": 1, "Life": 1},
    )
    assert cost(engine, spell("Order", "Heal Wounds 4"), carlsberg) == 4


def test_sect_order_for_miracles_and_ceremonies(engine: CostEngine) -> None:
    """Religion page: Tiddles, a Human Priest, Animal primary and Tree secondary.
    (The page's Claw Hand 2 is now Claw Hand 3, still level 0.)"""
    tiddles = PricingContext(
        race="Human", classes=["Priest"], casting_order={"Animal": 0, "Tree": 1}
    )
    assert cost(engine, spell("Animal", "Claw Hand 3"), tiddles) == 2
    assert cost(engine, spell("Tree", "Shillelagh 0"), tiddles) == 4
    for sect, expected in [("Animal", 8), ("Tree", 9)]:
        ceremony = SkillPurchase(skill="Religious Ceremony", level=0, casting_list=sect)
        assert cost(engine, ceremony, tiddles) == expected


def test_threshold_bands(engine: CostEngine) -> None:
    """Characters page: Axe, a Half-Ogre Warrior, Life Threshold 57, base cost 1."""
    axe = PricingContext(race="Half-Ogre", classes=["Warrior"])
    costs = [
        cost(engine, StatPurchase(stat=Stat.LIFE, bought_before=n), axe)
        for n in (0, 56, 57, 113, 114)
    ]
    assert costs == [1, 1, 2, 2, 3]


def test_talisman_levels_cost_n_plus_level(engine: CostEngine) -> None:
    """Skills page (799, Create Talisman): Adiuvo, an Elf Mage, "has the skill Create
    Talisman 3 (which cost him 3CPs + 4CPs + 5CPs = 12CPs)"."""
    adiuvo = PricingContext(race="Elf", classes=["Mage"])
    steps = [SkillPurchase(skill="Create Talisman", level=n) for n in (1, 2, 3)]
    costs = [p.cost for p in engine.price_all(steps, adiuvo)]
    assert costs == [3, 4, 5]
    assert sum(costs) == 12


def test_holy_symbol_levels_cost_n_plus_level(engine: CostEngine) -> None:
    """Skills page (799, Create Holy Symbol): Trantis, a Human Priest, "has the skill
    Create Holy Symbol 3 (which cost him 3CPs + 4CPs + 5CPs = 12CPs)"."""
    trantis = PricingContext(race="Human", classes=["Priest"])
    steps = [SkillPurchase(skill="Create Holy Symbol", level=n) for n in (1, 2, 3)]
    costs = [p.cost for p in engine.price_all(steps, trantis)]
    assert costs == [3, 4, 5]
    assert sum(costs) == 12


def test_combined_prayer_costs_its_parts(engine: CostEngine) -> None:
    """Skills page: Biscuit, a Human Chaos Priest: Dispel 4 (10) + Destroy (R) (4).
    (Dispel is now Dispel Miracle.)"""
    biscuit = PricingContext(
        race="Human", classes=["Priest"], casting_order={"Chaos": 0}
    )
    parts: list[CastingPurchase | SkillPurchase] = [
        spell("Chaos", "Dispel Miracle 4"),
        spell("Chaos", "Destroy (R)"),
    ]
    assert [cost(engine, p, biscuit) for p in parts] == [10, 4]
    combined = CombinedPurchase(skill="Combined Prayer", parts=parts)
    assert cost(engine, combined, biscuit) == 14


def test_multi_class_averages_each_level(engine: CostEngine) -> None:
    """Workbook (Gaheris, Human Warrior/Scout): Dexterity 7, Willpower 10, Toughness
    12 per level."""
    gaheris = PricingContext(race="Human", classes=["Warrior", "Scout"])
    per_level = [
        cost(engine, SkillPurchase(skill=s, level=1), gaheris)
        for s in ("Dexterity", "Willpower", "Toughness")
    ]
    assert per_level == [7, 10, 12]
    assert cost(engine, SkillPurchase(skill="Toughness", level=3), gaheris) == 37


def test_multi_class_per_level_costs_average_each_level(engine: CostEngine) -> None:
    """Characters page: Kagan, a Human Warrior-Priest, buys Dexterity at 10, 21, 31,
    42 (the mean of 9 x level and 12 x level at each level, rounded down)."""
    kagan = PricingContext(race="Human", classes=["Warrior", "Priest"])
    levels = [SkillPurchase(skill="Dexterity", level=n) for n in (1, 2, 3, 4)]
    assert [p.cost for p in engine.price_all(levels, kagan)] == [10, 21, 31, 42]


def test_skill_free_for_both_classes_stays_free(engine: CostEngine) -> None:
    """Found by Gaheris's sheet: Recognise Creature Proficiency is free for Human
    Warriors and Scouts, so the multi-class's minimum of 1 CP doesn't apply."""
    gaheris = PricingContext(race="Human", classes=["Warrior", "Scout"])
    assert (
        cost(engine, SkillPurchase(skill="Recognise Creature Proficiency"), gaheris)
        == 0
    )


# Skills priced from other rows -----------------------------------------------------


def test_weapon_references_use_the_chosen_chain(engine: CostEngine) -> None:
    """Subdue Proficiency costs as its weapon's Specialisation (e.g. 1H Sharp: as 1H
    Weapon Specialisation); Favoured Weapon with no weapon type can't be priced."""
    warrior = PricingContext(race="Human", classes=["Warrior"])
    subdue = SkillPurchase(skill="Subdue Proficiency", detail=SHARP)
    specialisation = SkillPurchase(skill="1H Weapon Specialisation")
    assert cost(engine, subdue, warrior) == cost(engine, specialisation, warrior)
    price = engine.price(subdue, warrior)
    assert "as 1H Weapon Specialisation" in price.breakdown[0]
    with pytest.raises(ValueError, match="weapon type"):
        engine.price(SkillPurchase(skill="Favoured Weapon"), warrior)


def test_class_that_cannot_learn_a_skill(engine: CostEngine) -> None:
    """A skill a class has no price for can't be bought (e.g. Fire spells for a
    Barbarian Witch Doctor)."""
    witch_doctor = PricingContext(
        race="Barbarian", classes=["Witch Doctor"], casting_order={"Fire": 0}
    )
    with pytest.raises(NotPurchasableError):
        engine.price(spell("Fire", "Fire Dart 2"), witch_doctor)


def test_school_dependent_skills_need_their_list(engine: CostEngine) -> None:
    """A school-dependent skill (e.g. Magic Ritual) needs its list named, and a casting
    from a school not in the order can't be priced."""
    mage = PricingContext(race="Elf", classes=["Mage"], casting_order={"Fire": 0})
    with pytest.raises(ValueError, match="casting_list"):
        engine.price(SkillPurchase(skill="Magic Ritual", level=1), mage)

    with pytest.raises(ValueError, match="no order surcharge"):
        engine.price(spell("Water", "Condense"), mage)


def test_read_write_runes_has_no_order_surcharge(engine: CostEngine) -> None:
    """Read/Write School Runes costs the same whatever the school order."""
    mage = PricingContext(race="Elf", classes=["Mage"], casting_order={"Fire": 2})
    runes = SkillPurchase(skill="Read/Write School Runes")
    plain = PricingContext(race="Elf", classes=["Mage"])
    assert cost(engine, runes, mage) == cost(engine, runes, plain)


def test_invalid_class_combinations(engine: CostEngine) -> None:
    """Invalid classes can't be priced: the same class twice, a class that isn't one
    (e.g. Knight), or an OutKingdom multi-class."""
    runes = SkillPurchase(skill="Read/Write School Runes")
    for classes in (["Warrior", "Warrior"], ["Knight"]):
        with pytest.raises(ValueError):
            engine.price(runes, PricingContext(race="Human", classes=classes))

    barbarian = PricingContext(race="Barbarian", classes=["Berserker", "Shaman"])
    with pytest.raises(ValueError, match="multi-class"):
        engine.price(runes, barbarian)


# Guild effects ---------------------------------------------------------------------


def guild(name: str, **choices: list[str]) -> GuildMembership:
    """Membership of a guild with these choices."""
    return GuildMembership(guild=name, choices=choices)


def test_pathfinder_chosen_chain_at_half_cost(engine: CostEngine) -> None:
    """Workbook: the Pathfinders' half-cost Dagger chain costs 1, 2, 4, 8."""
    pathfinder = PricingContext(
        race="Human",
        classes=["Scout"],
        guild=guild("Pathfinders", pathfinder_weapon_chain=["Dagger"]),
    )
    steps = list(MasteryStep)[:4]
    costs = [
        cost(engine, SkillPurchase(skill=chain_step("Dagger", s)), pathfinder)
        for s in steps
    ]
    assert costs == [1, 2, 4, 8]
    # Without the choice, full cost.
    no_choice = pathfinder.model_copy(update={"guild": guild("Pathfinders")})
    assert cost(engine, SkillPurchase(skill="Dagger Mastery"), no_choice) == 16


def test_gladiators_half_cost_melee_has_a_minimum_of_1(engine: CostEngine) -> None:
    """Guilds page (77, CP Reductions): "A Half-Orc Warrior belonging to the
    Gladiators can learn all melee weapon skills at half cost": Dagger Proficiency, base
    1 CP, "is still 1 CP" (rounded down to 0, with a minimum of 1); Dagger
    Specialisation, base 2 CPs, costs 1 CP."""
    half_orc = PricingContext(race="Half-Orc", classes=["Warrior"])
    gladiator = half_orc.model_copy(update={"guild": guild("Gladiators")})
    steps = [
        SkillPurchase(skill=chain_step(SkillChain.DAGGER, step))
        for step in (MasteryStep.PROFICIENCY, MasteryStep.SPECIALISATION)
    ]
    assert [cost(engine, p, half_orc) for p in steps] == [1, 2]
    assert [cost(engine, p, gladiator) for p in steps] == [1, 1]


def test_guards_half_cost_armour(engine: CostEngine) -> None:
    """Guilds page (77, CP Reductions): "An Elven Warrior belonging to the Guards can
    learn all Armour skills at half cost". The page's "Leather Specialisation, base cost
    of 3 CPs, the adjusted cost is 1 CP" is a mistake (confirmed by the user): the Elf
    table (533) has Furs/Leather Specialisation at 6 CP for a Warrior, so the Guards'
    half is 3."""
    elf = PricingContext(race="Elf", classes=["Warrior"])
    guard = elf.model_copy(update={"guild": guild("Guards")})
    leather = SkillPurchase(
        skill=chain_step(SkillChain.FURS_LEATHER, MasteryStep.SPECIALISATION)
    )
    assert cost(engine, leather, elf) == 6
    assert cost(engine, leather, guard) == 3


def test_pathfinders_half_cost_recognise_skills(engine: CostEngine) -> None:
    """Guilds page (77, CP Reductions): "A Human Scout buys Recognise Creature
    Specialisation (3 CPs) and Recognise Smell Specialisation (3 CPs) for a total of 6
    ... a member of the Pathfinders ... only spend a total of 2 CPs"."""
    scout = PricingContext(race="Human", classes=["Scout"])
    pathfinder = scout.model_copy(update={"guild": guild("Pathfinders")})
    skills = [
        SkillPurchase(skill="Recognise Creature Specialisation"),
        SkillPurchase(skill="Recognise Smell Specialisation"),
    ]
    assert [cost(engine, p, scout) for p in skills] == [3, 3]
    assert [cost(engine, p, pathfinder) for p in skills] == [1, 1]
    assert sum(cost(engine, p, pathfinder) for p in skills) == 2


def test_guild_reduction_after_multi_class_average(engine: CostEngine) -> None:
    """A guild's half cost applies after the multi-class average (e.g. a Warrior / Scout
    Guard's Plate Proficiency: 6 and 18 average 12, halved to 6)."""
    guard = PricingContext(
        race="Human", classes=["Warrior", "Scout"], guild=guild("Guards")
    )
    price = engine.price(SkillPurchase(skill="Plate Proficiency"), guard)
    assert price.cost == 6  # average of 6 and 18 is 12, then half
    assert price.breakdown[-1] == "guild 1/2 cost: 6"


def test_tower_level_shift_and_half_cost_level_zero(engine: CostEngine) -> None:
    """Towers page (80): primary school spells cost as a level lower, level 0 ones half
    cost; other schools' spells don't."""
    tower = PricingContext(
        race="Elf",
        classes=["Mage"],
        casting_order={"Fire": 0, "Earth": 1, "Air": 1},
        guild=guild("Towers"),
    )
    assert cost(engine, spell("Fire", "Fire Dart 2"), tower) == 2  # level 1 as 0
    assert cost(engine, spell("Fire", "Ignite"), tower) == 1  # level 0 at half cost
    assert cost(engine, spell("Earth", "Endurance 3"), tower) == 4  # not own school


def test_level_shift_offsets_the_order_surcharge(engine: CostEngine) -> None:
    """Healers learn healing castings a level lower; Order is secondary (+1)."""
    healer = PricingContext(
        race="Human",
        classes=["Priest"],
        casting_order={"Life": 0, "Order": 1},
        guild=guild("Healers"),
    )
    assert cost(engine, spell("Order", "Heal Wounds 4"), healer) == 2


def test_order_surcharge_cancelled_by_temple(engine: CostEngine) -> None:
    """Temple of Justice: Order miracles are learnt a level lower, cancelling Justice's
    surcharge (e.g. Heal Wounds 4 costs 2, not 4)."""
    justice = PricingContext(
        race="Human",
        classes=["Priest"],
        casting_order={"Justice": 0, "Order": 1, "Life": 1},
        guild=guild("Temple of Justice"),
    )
    assert cost(engine, spell("Order", "Heal Wounds 4"), justice) == 2


def test_warden_healing_bonus_covers_mass_heals(engine: CostEngine) -> None:
    """R249: the Wardens' Priest healing bonus also covers Mass Heal Wounds and Mass
    Heal Life, though the page's list leaves them out: their first entries are level 5
    (12 CP), learnt as level 4 (10 CP); the defensive bonus doesn't cover them."""

    def warden(option: str) -> PricingContext:
        """A Human Priest of Life in the Wardens with this casting bonus."""
        return PricingContext(
            race="Human",
            classes=["Priest"],
            casting_order={"Life": 0, "Order": 0},
            guild=guild("Wardens", warden_casting_bonus=[option]),
        )

    healing, defensive = warden("Priest healing"), warden("Priest defensive")
    mass_heals = [
        spell("Life", "Mass Heal Life 4"),
        spell("Order", "Mass Heal Wounds 4"),
    ]
    assert [cost(engine, m, healing) for m in mass_heals] == [10, 10]
    assert [cost(engine, m, defensive) for m in mass_heals] == [12, 12]


def test_trap_level_shift(engine: CostEngine) -> None:
    """Bounty Hunters learn Create Trap as a level lower (e.g. level 0 costs 1, level 2
    costs 4)."""
    hunter = PricingContext(
        race="Human", classes=["Scout"], guild=guild("Bounty Hunters")
    )
    traps = [SkillPurchase(skill="Create Trap", level=n) for n in (0, 2)]
    assert [p.cost for p in engine.price_all(traps, hunter)] == [1, 4]


def test_cost_as_another_class(engine: CostEngine) -> None:
    """Paladins page (86): Paladins buy Favoured Weapon at the Warrior cost for their
    race, less than a Priest's."""
    favoured = SkillPurchase(
        skill="Favoured Weapon", detail=FavouredDetail(type=WeaponType("1H Sharp"))
    )
    priest = PricingContext(race="Human", classes=["Priest"])
    paladin = priest.model_copy(update={"guild": guild("Paladins")})
    warrior = PricingContext(race="Human", classes=["Warrior"])
    assert cost(engine, favoured, paladin) == cost(engine, favoured, warrior)
    assert cost(engine, favoured, paladin) < cost(engine, favoured, priest)


def test_reduction_never_below_floor_class(engine: CostEngine) -> None:
    """Bladesingers: half cost, but not below the Elf Warrior cost."""
    bladesinger = PricingContext(
        race="Elf",
        classes=["Mage"],
        guild=guild("Bladesingers", bladesinger_weapons=["1H (including Dagger)"]),
    )
    warrior = PricingContext(race="Elf", classes=["Warrior"])
    mage = PricingContext(race="Elf", classes=["Mage"])
    for skill in ("1H Weapon Proficiency", "1H Weapon Mastery"):
        purchase = SkillPurchase(skill=skill)
        expected = max(
            cost(engine, purchase, mage) // 2, cost(engine, purchase, warrior)
        )
        assert cost(engine, purchase, bladesinger) == expected


def test_guild_reduction_before_threshold_increment(engine: CostEngine) -> None:
    """Bladesingers' Enhance Life at half cost (not below Warrior), then +1 per
    threshold band."""
    bladesinger = PricingContext(
        race="Elf", classes=["Mage"], guild=guild("Bladesingers")
    )
    warrior = PricingContext(race="Elf", classes=["Warrior"])
    life = StatPurchase(stat=Stat.LIFE, bought_before=27)
    first = StatPurchase(stat=Stat.LIFE)
    reduced = cost(engine, first, bladesinger)
    assert reduced >= cost(engine, first, warrior)
    assert cost(engine, life, bladesinger) == reduced + 1


def test_conditional_reduction_is_offered_not_applied(engine: CostEngine) -> None:
    """Temple of Chaos: "spells which destroy objects or cause damage directly" at half
    cost is offered for the player to confirm, not applied."""
    plain = PricingContext(race="Human", classes=["Mage"], casting_order={"Fire": 0})
    chaos = plain.model_copy(update={"guild": guild("Temple of Chaos")})
    price = engine.price(spell("Fire", "Fire Dart 4"), chaos)
    assert price.cost == cost(engine, spell("Fire", "Fire Dart 4"), plain)
    [offer] = price.conditional
    assert offer.condition.startswith("spells which destroy objects")
    assert offer.cost == price.cost // 2


def test_choice_picks_follow_guild_rank_and_class(engine: CostEngine) -> None:
    """Temple of Freedom: one half-cost skill per 10 Guild Ranks, applied to the skill
    the pick names. Wardens: the Priest options aren't open to Mages."""
    bind_wounds = SkillPurchase(skill="Bind Wounds")
    plain = PricingContext(race="Human", classes=["Priest"])

    def freedom(guild_rank: int, *picks: tuple[str, str]) -> PricingContext:
        """A Temple of Freedom Priest at a Guild Rank, with these (option, skill)
        picks."""
        member = GuildMembership(
            guild="Temple of Freedom",
            guild_rank=guild_rank,
            choices={"freedom_half_cost_skill": [option for option, _ in picks]},
            values={
                "freedom_half_cost_skill": [ChoiceValue(skill=s) for _, s in picks]
            },
        )
        return plain.model_copy(update={"guild": member})

    full = cost(engine, bind_wounds, plain)
    picked = freedom(10, ("Medical skill", "Bind Wounds"))
    assert cost(engine, bind_wounds, picked) == max(1, full // 2)
    discern = SkillPurchase(skill="Discern Wounds")
    assert cost(engine, discern, picked) == cost(engine, discern, plain)
    wrong_category = freedom(10, ("Magic skill", "Bind Wounds"))
    assert cost(engine, bind_wounds, wrong_category) == full
    with pytest.raises(ValueError, match="allows 0 pick"):
        engine.price(bind_wounds, freedom(9, ("Medical skill", "Bind Wounds")))

    with pytest.raises(ValueError, match="allows 1 pick"):
        engine.price(
            bind_wounds,
            freedom(15, ("Medical skill", "Bind Wounds"), ("Magic skill", "Meditate")),
        )

    no_value = plain.model_copy(
        update={
            "guild": GuildMembership(
                guild="Temple of Freedom",
                guild_rank=10,
                choices={"freedom_half_cost_skill": ["Medical skill"]},
            )
        }
    )
    with pytest.raises(ValueError, match="an option and a value"):
        engine.price(bind_wounds, no_value)

    mage = PricingContext(
        race="Elf",
        classes=["Mage"],
        guild=guild("Wardens", warden_casting_bonus=["Priest healing"]),
    )
    with pytest.raises(ValueError, match="only for"):
        engine.price(SkillPurchase(skill="Read/Write School Runes"), mage)


def test_freedom_half_cost_enhance_mana(engine: CostEngine) -> None:
    """Guilds page (77, CP Reductions): "Enhance Mana usually costs 3 CPs for a Human
    Priest. A Temple of Freedom member chooses to buy it at half cost. So when they buy
    their first 60 Mana it costs 1 CP (3 halved, rounded down). Next 60 costs 2 CPs.
    Next 60 costs 3 CPs" (halved before the threshold band's +1)."""
    priest = PricingContext(race="Human", classes=["Priest"])
    member = GuildMembership(
        guild="Temple of Freedom",
        guild_rank=10,
        choices={"freedom_half_cost_skill": ["Magic skill"]},
        values={"freedom_half_cost_skill": [ChoiceValue(skill=SkillName.ENHANCE_MANA)]},
    )
    freedom = priest.model_copy(update={"guild": member})
    mana = [StatPurchase(stat=Stat.MANA, bought_before=n) for n in (0, 60, 120)]
    assert [cost(engine, p, priest) for p in mana] == [3, 4, 5]
    assert [cost(engine, p, freedom) for p in mana] == [1, 2, 3]


def test_unknown_choices_are_refused(engine: CostEngine) -> None:
    """A choice the guild doesn't offer, or an option it doesn't have (e.g. a
    Pathfinder's Spear chain), can't be priced."""
    runes = SkillPurchase(skill="Read/Write School Runes")
    for choices in ({"no_such_choice": ["x"]}, {"pathfinder_weapon_chain": ["Spear"]}):
        context = PricingContext(
            race="Human",
            classes=["Scout"],
            guild=GuildMembership(guild="Pathfinders", choices=choices),
        )
        with pytest.raises(ValueError, match="no (choice|option)"):
            engine.price(runes, context)


def test_effects_limited_to_a_subtype(engine: CostEngine) -> None:
    """A guild subtype must be one the guild has: a Druid of an unknown subtype (e.g.
    Fungus) can't be priced."""
    with pytest.raises(KeyError, match="subtype"):
        engine.price(
            SkillPurchase(skill="Read/Write School Runes"),
            PricingContext(
                race="Human",
                classes=["Priest"],
                guild=GuildMembership(guild="Druids", subtype="Fungus"),
            ),
        )
