"""The armour with the character's own castings on, at full strength and down-cast, as
the rules' worked examples work it out (M5b slice 2b-ii, R191-R195)."""

from collections.abc import Sequence

import pytest

from tests.helpers import at, castings, sheet_of, skill
from tl_character_creator.character import (
    Buy,
    Created,
    Event,
    GuildJoining,
    Replayer,
)
from tl_character_creator.character.inventory import ArmourItem
from tl_character_creator.character.whatif import ArmourCase, BestFor
from tl_character_creator.engine import CostEngine, SkillPurchase
from tl_character_creator.engine.details import ArmourDetail
from tl_character_creator.rules.equipment import BodyLocation, Quality

CHEST = BodyLocation.CHEST
SHIRT = [BodyLocation.CHEST, BodyLocation.LEFT_ARM, BodyLocation.RIGHT_ARM]
LEGS = [BodyLocation.LEFT_LEG, BodyLocation.RIGHT_LEG]
ORDER_PRIEST = Created(race="Human", classes=["Priest"], cp=2000, path="Order")
EARTH_MAGE = Created(race="Human", classes=["Mage"], cp=2000)


def proficiency(chain: str) -> Buy:
    """An armour chain's Proficiency (layer 1)."""
    detail = ArmourDetail(layer=1)
    return Buy(purchase=SkillPurchase(skill=f"{chain} Proficiency", detail=detail))


def chain(casting_list: str, name: str, *numbers: int) -> list[Buy]:
    """Buy a numbered chain's entries ("Harden 1" ... "Harden 4")."""
    return castings(casting_list, *(f"{name} {n}" for n in numbers))


def what_if(
    replayer: Replayer, engine: CostEngine, events: Sequence[Event], *items: ArmourItem
) -> list[ArmourCase]:
    """The sheet's armour with castings, for a timeline and inventory."""
    return sheet_of(replayer, engine, events, items).armour_with_castings


def row(cases: list[ArmourCase], castings: list[str]) -> ArmourCase:
    """The full-strength row with these castings."""
    return next(
        c for c in cases if c.castings == castings and c.duration == "15 minutes"
    )


# Strengthen on armour ----------------------------------------------------------------

GRUNHILDA = ArmourItem(
    armour="Chain", locations=[*SHIRT, *LEGS], quality=Quality.SUPERIOR
)
STRENGTHEN_2 = chain("Order", "Strengthen", 0, 1, 2)


def test_strengthen_on_each_piece(replayer: Replayer, engine: CostEngine) -> None:
    """787, "Armour": Grunhilda's superior Chain "which currently has a Strengthen 2
    running on those locations. If she had the skill Chain Proficiency this would
    provide 7 Normal protection ... (and a Dexterity/Casting Penalty of 5 ... The
    Strengthen does not affect)"."""
    events = [ORDER_PRIEST, proficiency("Chain"), *STRENGTHEN_2]
    case = row(
        what_if(replayer, engine, events, GRUNHILDA), ["Strengthen 2 on each piece"]
    )
    assert (
        at(case).normal,
        case.armour.dexterity_penalty.penalty,
    ) == (7, 5)


def test_strengthen_without_skill_is_halved_too(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787: "as she does not it only provides 3 (and a Dexterity/Casting Penalty of
    9"."""
    events = [ORDER_PRIEST, *STRENGTHEN_2]
    case = row(
        what_if(replayer, engine, events, GRUNHILDA), ["Strengthen 2 on each piece"]
    )
    assert (
        at(case).normal,
        case.armour.dexterity_penalty.penalty,
    ) == (3, 9)


STUDDED = ArmourItem(armour="Reinforced Leather", locations=SHIRT)
CASTLEMAINE = [
    ORDER_PRIEST,
    proficiency("Reinforced Leather"),
    *chain("Order", "Strengthen", 0, 1, 2, 3, 4),
]


def test_strengthen_on_one_piece_at_most_its_base(
    replayer: Replayer, engine: CostEngine
) -> None:
    """790, "Strengthen": Castlemaine's Studded Thick Leather, base 3, with Strengthen
    4: "Cast the miracle on one location, adding 3 points of Armour (the maximum for
    Reinforced Leather)"."""
    cases = what_if(replayer, engine, CASTLEMAINE, STUDDED)
    assert at(row(cases, ["Strengthen 4 on each piece"])).normal == 6


def test_strengthen_on_the_suit(replayer: Replayer, engine: CostEngine) -> None:
    """790: "Cast the miracle on his suit of Studded Thick Leather, adding 2 points of
    Armour to his body and both arms" (R195)."""
    cases = what_if(replayer, engine, CASTLEMAINE, STUDDED)
    assert at(row(cases, ["Strengthen 4 on the suit"])).normal == 5


def test_strengthen_down_cast_on_the_suit(
    replayer: Replayer, engine: CostEngine
) -> None:
    """790: "Cast the miracle as a Strengthen 2 for 4 hours on his suit ... adding 1
    points of Armour"."""
    cases = what_if(replayer, engine, CASTLEMAINE, STUDDED)
    case = next(
        c for c in cases if c.castings == ["Strengthen 4 as Strengthen 2 on the suit"]
    )
    assert (case.duration, at(case).normal) == ("4 hours", 4)


# Armouring castings ------------------------------------------------------------------

IRON_SKIN_4 = castings("Earth", "Mend (T)", "Iron Skin 2", "Iron Skin 4")
LEATHER = ArmourItem(armour="Leather", locations=[CHEST])


def test_iron_skin_instead_of_weaker_armour(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Castings page, "Stacking Defensive Spells/Miracles": "the Normal Armour gained is
    the best of the three protective values": Iron Skin 4 over Leather (2), and on the
    bare head."""
    events = [EARTH_MAGE, proficiency("Furs/Leather"), *IRON_SKIN_4]
    case = what_if(replayer, engine, events, LEATHER)[0]
    assert (
        at(case).normal,
        at(case, BodyLocation.HEAD).normal,
    ) == (4, 4)


def test_iron_skin_s_dexterity_penalty(replayer: Replayer, engine: CostEngine) -> None:
    """787, "Dexterity Penalty": "Dingly-del, an Earth Mage, casts Iron Skin 2 on
    himself ... a Dexterity Penalty of 2 (the same as the Iron Skin's protective
    value)"."""
    events = [EARTH_MAGE, *castings("Earth", "Mend (T)", "Iron Skin 2")]
    case = what_if(replayer, engine, events)[0]
    assert case.armour.dexterity_penalty.penalty == 2


def test_the_worse_penalty_counts(replayer: Replayer, engine: CostEngine) -> None:
    """787: "Grazer has a Harden 4 cast on him ... The Dexterity Penalty from the Harden
    is 4, which is worse than the 3 given by his armour"."""
    events = [
        ORDER_PRIEST,
        proficiency("Chain"),
        proficiency("Furs/Leather"),
        *chain("Order", "Harden", 1, 2, 3, 4),
    ]
    chain_mail = ArmourItem(armour="Chain", locations=[CHEST, *LEGS])
    jacket = ArmourItem(armour="Leather", locations=SHIRT)
    cases = what_if(replayer, engine, events, chain_mail, jacket)
    normal = next(c for c in cases if c.best_for is not BestFor.POWER)
    assert normal.armour.dexterity_penalty.penalty == 4
    assert not [c.best_for for c in cases if "damage" in c.best_for]  # armour rows


def test_physical_normal_and_cast_power(replayer: Replayer, engine: CostEngine) -> None:
    """Castings page: "Aramis is wearing Troll Studded Leather, giving him 3 Normal
    Armour points ... when he casts Harden 2 ... giving him 3 Normal and 2 Power
    armour"."""
    events = [
        ORDER_PRIEST,
        proficiency("Reinforced Leather"),
        *chain("Order", "Harden", 1, 2),
    ]
    troll = ArmourItem(armour="Reinforced Troll Skin", locations=[CHEST])
    case = what_if(replayer, engine, events, troll)[0]
    assert (at(case).normal, at(case).power) == (3, 2)


def test_castings_add_to_guild_armour_that_stacks(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Temple of Order: "Spells, Miracles or physical armour which provide armour have
    their effects added to this value" (R208): its Normal and Power armour 4 (Guild
    Rank 20 / 5) and a Harden 4 make 8 of each."""
    templar = Created(
        race="Human",
        classes=["Priest"],
        cp=200,
        path="Order",
        joins=GuildJoining(guild="Temple of Order"),
    )
    cases = what_if(replayer, engine, [templar, *chain("Order", "Harden", 1, 2, 3, 4)])
    case = row(cases, ["Harden 4"])
    assert (at(case).normal, at(case).power) == (8, 8)


def test_two_schools_side_by_side(replayer: Replayer, engine: CostEngine) -> None:
    """ "All spells must be from the same School": Iron Skin 4 (Earth) for Normal
    armour, or Fire Skin 3 (Fire) for Power armour."""
    events = [EARTH_MAGE, *IRON_SKIN_4, *chain("Fire", "Fire Skin", 1, 2, 3)]
    normal, power = what_if(replayer, engine, events)[:2]
    assert (normal.best_for, normal.castings, power.castings) == (
        BestFor.NORMAL,
        ["Iron Skin 4"],
        ["Fire Skin 3"],
    )


def test_fire_skin_down_cast(replayer: Replayer, engine: CostEngine) -> None:
    """797, "Down-casting": "Fire Skin 3 provides 3 points of Power Armour for 15
    minutes. The same spell could be cast as if were one level lower (i.e. a Fire Skin
    2) in which case it would provide 2 points of Power Armour, last for 1 hour" (the
    Dispel Magic needed isn't shown)."""
    events = [EARTH_MAGE, *chain("Fire", "Fire Skin", 1, 2, 3)]
    rows = [
        (c.duration, c.castings, at(c).power) for c in what_if(replayer, engine, events)
    ]
    assert rows[:2] == [
        ("15 minutes", ["Fire Skin 3"], 3),
        ("1 hour", ["Fire Skin 3 as Fire Skin 2"], 2),
    ]


def test_bless_on_a_person_is_a_note(replayer: Replayer, engine: CostEngine) -> None:
    """Castings page: "A Bless 3 is then cast on him, which gives him 6 points of
    Normal Armour and 3 points of Power Armour against Undead attacks" (R193)."""
    life = Created(race="Human", classes=["Priest"], cp=2000, path="Life")
    case = what_if(replayer, engine, [life, *chain("Life", "Bless", 1, 2, 3)])[0]
    assert (at(case).normal, case.notes[0]) == (
        0,
        "Bless 3: 6 Normal armour against Undead attacks",
    )


def test_iron_skin_and_bless_together(replayer: Replayer, engine: CostEngine) -> None:
    """797, "Stacking Defensive Spells/Miracles": "G'mord has an Iron Skin 4 cast on
    him, giving him 4 points of Normal Armour. A Bless 3 is then cast on him, which
    gives him 6 points of Normal Armour and 3 points of Power Armour against Undead
    attacks": both in one row, Bless as notes (R193)."""
    both = Created(race="Human", classes=["Mage", "Priest"], cp=3000, path="Life")
    events = [both, *IRON_SKIN_4, *chain("Life", "Bless", 1, 2, 3)]
    case = row(what_if(replayer, engine, events), ["Iron Skin 4", "Bless 3"])
    assert at(case).normal == 4
    assert [note.split(" against")[0] for note in case.notes] == [
        "Bless 3: 6 Normal armour",
        "Bless 3: 3 Power armour",
    ]


def test_bless_and_life_shield_together(replayer: Replayer, engine: CostEngine) -> None:
    """797: "Myrtal, a Priestess of Freedom ... casts Bless 4 and Life Shield 1 which
    are both from the same Principle of Life": both in one row (R193, R194); the fight
    itself is in play."""
    freedom = Created(race="Human", classes=["Priest"], cp=2000, path="Freedom")
    events = [
        freedom,
        *chain("Life", "Bless", 1, 2, 3, 4),
        *chain("Life", "Life Shield", 1),
    ]
    case = row(what_if(replayer, engine, events), ["Bless 4", "Life Shield 1"])
    assert [note.split(":")[0] for note in case.notes] == [
        "Bless 4",
        "Bless 4",
        "Life Shield 1",
    ]


def test_life_shield_is_a_note(replayer: Replayer, engine: CostEngine) -> None:
    """493, "Life Shield": "Life Shield 5 can be cast as Life Shield 5 (Unholy 5) ...
    or Life Shield 4 (Ice 3, Fire 3) for an hour": DR 5 against one type, or 4 for an
    hour, as a note. Splitting it over two types isn't shown."""
    life = Created(race="Human", classes=["Priest"], cp=2000, path="Life")
    events = [life, *chain("Life", "Life Shield", 1, 2, 3, 4, 5)]
    cases = what_if(replayer, engine, events)
    rows = [(c.duration, c.notes[0].split(" (")[0]) for c in cases[:2]]
    assert rows == [
        ("15 minutes", "Life Shield 5: DR 5 against one type chosen when cast"),
        (
            "1 hour",
            "Life Shield 5 as Life Shield 4: DR 4 against one type chosen when cast",
        ),
    ]
    assert cases[0].armour.damage_reduction == []


def test_elemental_protection_is_a_note_with_a_penalty(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Elemental Protection is "Type: Defensive, Armouring, Optional": as Normal
    armour against one element it's a note (R193), and still a Dexterity Penalty of its
    value, as Armouring castings are (R213)."""
    priest = Created(race="Human", classes=["Priest"], cp=2000, path="Nature")
    events = [priest, *chain("Seasonal", "Elemental Protection", 2, 4)]
    case = what_if(replayer, engine, events)[0]
    assert case.notes[0].startswith("Elemental Protection 4: 4 Normal armour against")
    assert (
        at(case).normal,
        case.armour.dexterity_penalty.penalty,
    ) == (0, 4)


# Toughness, damage reduction, guild modifiers ----------------------------------------


def test_toughness_casting_adds_to_the_skill(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Castings page: Toughness castings "do stack with the character's skill":
    Toughness 1 and a Toughness 3 miracle give 4."""
    events = [
        ORDER_PRIEST,
        skill("Toughness", 1),
        *chain("Order", "Toughness", 1, 2, 3),
    ]
    case = what_if(replayer, engine, events)[0]
    assert at(case).normal == 4


def test_damage_reduction_is_the_best_of_each_type(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787, "Damage Reduction": "Ariel is in Air Form, giving her DR 2 (Normal). A
    friendly Light Mage casts Displacement 2 on her. As this also gives DR (Normal), it
    provides no extra protection": DR 2 Normal (and Lightning, from Air Form), not 4."""
    events = [
        EARTH_MAGE,
        *castings("Air", "Air Blast 2", "Air Form 1"),
        *chain("Light", "Displacement", 1, 2),
    ]
    cases = what_if(replayer, engine, events)
    found = {dr.against: dr.amount for dr in cases[0].armour.damage_reduction}
    assert (cases[0].duration, found) == ("15 minutes", {"Normal": 2, "Lightning": 2})
    normal = [
        dr.amount
        for case in cases
        for dr in case.armour.damage_reduction
        if dr.against == "Normal"
    ]
    assert max(normal) == 2


def test_damage_reduction_is_defensive(replayer: Replayer, engine: CostEngine) -> None:
    """797: "Dapple, a Light Mage, is under the effects of the defensive Earth spell
    Iron Skin 6 when she casts the Light spell Displacement 3 on herself. As
    Displacement is also a defensive spell, it bounces" (R196): never in one row."""
    events = [
        EARTH_MAGE,
        *castings("Earth", "Mend (T)", "Iron Skin 2", "Iron Skin 4", "Iron Skin 6"),
        *chain("Light", "Displacement", 1, 2, 3),
    ]
    cases = what_if(replayer, engine, events)
    assert cases[0].castings == ["Iron Skin 6"]
    assert not [
        c
        for c in cases
        if any("Iron Skin" in name for name in c.castings)
        and any("Displacement" in name for name in c.castings)
    ]


def test_earth_form_stacks_with_metal_immunity(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Earth Form: "2 Power Armour and DR2 [Metal]. Note if the target also has Metal
    Immunity up, this stacks, effectively giving DR 12 [Metal]"."""
    events = [
        EARTH_MAGE,
        *castings("Earth", "Mend (T)", "Earth Form 1", "Metal Immunity (S)"),
    ]
    case = what_if(replayer, engine, events)[0]
    found = {dr.against: dr.amount for dr in case.armour.damage_reduction}
    assert (found["Metal"], at(case).power) == (12, 2)


@pytest.mark.parametrize(
    ("dexterity", "fur_skin", "manoeuvre", "usable"),
    [
        (2, 10, 0, 0),
        (2, 10, 1, 1),
        (2, 10, 2, 2),
        (5, 2, 0, 3),
        (5, 2, 1, 4),
        (5, 2, 2, 5),
    ],
)
def test_an_animal_druid_s_fur_skin_penalty(
    replayer: Replayer,
    engine: CostEngine,
    dexterity: int,
    fur_skin: int,
    manoeuvre: int,
    usable: int,
) -> None:
    """Druids page, "Animal": "Tiddles has a Fur Skin 10 running and has Dexterity 2 ...
    If he has Manoeuvre in Armour 1 he can use of 1 point of his Dexterity"; and "has a
    Fur Skin 2 running and has Dexterity 5. If he has Manoeuvre in Armour 0 he can use
    of 3 points of his Dexterity" (e.g. 4 with Manoeuvre in Armour 1)."""
    druid = Created(
        race="Elf",
        classes=["Priest"],
        cp=2000,
        path="Nature",
        joins=GuildJoining(guild="Druids", subtype="Animal"),
    )
    events = [
        druid,
        *(skill("Dexterity", n) for n in range(1, dexterity + 1)),
        *(skill("Manoeuvre in Armour", n) for n in range(1, manoeuvre + 1)),
        *chain("Animal", "Fur Skin", *range(2, fur_skin + 1, 2)),
    ]
    case = what_if(replayer, engine, events)[0]
    assert (at(case).normal, case.armour.dexterity) == (fur_skin, usable)


def test_a_bladesinger_s_mystic_armour_trade(
    replayer: Replayer, engine: CostEngine
) -> None:
    """87, Bladesingers: "Agincourt is fighting Orcs doing only Normal damage so casts
    Mystic Armour 4, modify it to provide 8 points of Normal protection"; against a
    Fire Mage he modifies it "to provide 4 points of Power protection (and 4 points of
    Normal protection)": the untraded row."""
    bladesinger = Created(
        race="Elf", classes=["Mage"], cp=2000, joins=GuildJoining(guild="Bladesingers")
    )
    events = [bladesinger, *chain("Spellsword", "Mystic Armour", 1, 2, 3, 4)]
    normal, power = what_if(replayer, engine, events)[:2]
    assert (
        normal.best_for,
        at(normal).normal,
        at(normal).power,
    ) == (
        BestFor.NORMAL,
        8,
        0,
    )
    assert (power.best_for, at(power).normal, at(power).power) == (BestFor.POWER, 4, 4)


# Types: Defensive, Armouring ---------------------------------------------------------


def test_defensive_but_not_armouring_has_no_penalty(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Mystic Armour is "Defensive, Optional", not Armouring ("counts as wearing armour
    for the purposes of calculating a character's Dexterity"), so Dexterity 2 stays
    2."""
    bladesinger = Created(
        race="Elf", classes=["Mage"], cp=2000, joins=GuildJoining(guild="Bladesingers")
    )
    events = [
        bladesinger,
        skill("Dexterity", 1),
        skill("Dexterity", 2),
        *chain("Spellsword", "Mystic Armour", 1, 2, 3, 4),
    ]
    normal = what_if(replayer, engine, events)[0]
    assert (normal.armour.dexterity_penalty.penalty, normal.armour.dexterity) == (0, 2)


def test_a_form_goes_with_another_school(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Fire Form is "Non-stackable", not Defensive, so it goes with an Earth Iron Skin
    (R197): Normal armour 4 and DR 2 [Normal, Fire]."""
    events = [
        EARTH_MAGE,
        *castings("Fire", "Flame Blade 0", "Fire Form 1"),
        *IRON_SKIN_4,
    ]
    normal = what_if(replayer, engine, events)[0]
    found = {dr.against: dr.amount for dr in normal.armour.damage_reduction}
    assert (normal.castings, at(normal).normal, found["Normal"]) == (
        ["Iron Skin 4", "Fire Form 1"],
        4,
        2,
    )
