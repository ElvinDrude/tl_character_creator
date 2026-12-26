"""Guild and skill damage sources (M5b slice 1c): a Paladin's dedicated weapon, the
Bladesinger's Mystic Blade as Normal damage, casting level bonuses (a clawed Animal
Druid's Claw Hand, a Tower Mage's specialised chain), Gladiator Points, Berserk Rage,
and Favoured / Chosen Weapon's bonus as Mystic damage; R175-R186."""

from collections.abc import Sequence

import pytest
from pydantic import ValidationError

from tl_character_creator.character import (
    Buy,
    Character,
    Created,
    Event,
    GuildJoining,
    MakeChoice,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.abilities import CharacterSheet
from tl_character_creator.character.combat import Boost, mode_damage
from tl_character_creator.character.inventory import WeaponFocus, WeaponItem
from tl_character_creator.character.lines import ValueLine
from tl_character_creator.character.whatif import BestFor, WeaponCase
from tl_character_creator.engine import (
    CastingPurchase,
    ChoiceValue,
    CostEngine,
    SkillPurchase,
)
from tl_character_creator.engine.details import FavouredDetail, WeaponDetail
from tl_character_creator.rules import DataSet, load_curation
from tl_character_creator.rules.equipment import Quality
from tl_character_creator.rules.skill_names import SkillChain
from tl_character_creator.rules.weapons import WeaponType


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(data: DataSet, engine: CostEngine) -> Replayer:
    return Replayer(data, engine)


STEPS = ["Proficiency", "Specialisation", "Expertise"]


def weapon_skill(chain: str, weapon_type: WeaponType, steps: int) -> list[Buy]:
    """A weapon chain's first steps for a weapon type."""
    detail = WeaponDetail(type=weapon_type)
    return [
        Buy(purchase=SkillPurchase(skill=f"{chain} {step}", detail=detail))
        for step in STEPS[:steps]
    ]


def castings(casting_list: str, *entries: str) -> list[Buy]:
    """Buy castings from a list, in order."""
    return [
        Buy(purchase=CastingPurchase(casting_list=casting_list, entry=entry))
        for entry in entries
    ]


def sheet(
    replayer: Replayer, engine: CostEngine, events: Sequence[Event], *items: WeaponItem
) -> CharacterSheet:
    """The character sheet for a timeline and inventory."""
    character = Character(name="Test", events=list(events), inventory=list(items))
    return character_sheet(replayer.replay(character).state, engine)


def calls(case: WeaponCase) -> list[str]:
    """A row's Power damage calls, as called."""
    return [call.label() for call in case.power]


def paladin(dedication: str, cp: int, classes: str = "Warrior") -> Created:
    """A Paladin of Order from creation, so their Guild Rank is their Rank (CP / 10),
    with their dedication picked."""
    return Created(
        race="Human",
        classes=[classes],
        cp=cp,
        path="Order",
        joins=GuildJoining(
            guild="Paladins", choices={"paladin_dedication": [dedication]}
        ),
    )


SWORD_SKILL = weapon_skill("1H Weapon", WeaponType.ONE_HANDED_SHARP, 1)
DEDICATED_SWORD = WeaponItem(weapon="1H Sword", dedicated=True)


# A Paladin's dedicated weapon --------------------------------------------------------


def test_a_dedicated_weapon_takes_its_strengthen(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Paladins page, "Dedicated Weapon": at Guild Rank 25 the dedication is level 2
    ("starts at level 0 ... increases by 1 every 10 Guild ranks"): a Superior sword
    (4 + 1) with Strengthen 2."""
    events = [paladin("Strengthen", 250), *SWORD_SKILL]
    [sword] = sheet(replayer, engine, events, DEDICATED_SWORD).weapons
    assert sword.damage == 7


def test_a_dedicated_weapon_is_master_at_level_5(
    replayer: Replayer, engine: CostEngine
) -> None:
    """ "When the weapon reaches level 5 it is improved to a Master Weapon": at Guild
    Rank 55, Masterwork (+2) with Strengthen 5 (under the base, 6): 4 + 2 + 5."""
    events = [paladin("Strengthen", 550), *SWORD_SKILL]
    [sword] = sheet(replayer, engine, events, DEDICATED_SWORD).weapons
    sources = [line.source for line in sword.lines]
    assert (sword.damage, sources[1]) == (11, "Masterwork quality (dedicated)")


def test_a_dedicated_bless_calls_holy(replayer: Replayer, engine: CostEngine) -> None:
    """A Bless dedication is one higher ("Strengthen 0 or Bless 1"): Bless 3 at Guild
    Rank 25, called Holy 3, against its targets."""
    events = [paladin("Bless", 250), *SWORD_SKILL]
    [sword] = sheet(replayer, engine, events, DEDICATED_SWORD).weapons
    assert sword.power[0].label().startswith("Holy 3 (against Undead")


def test_fists_cant_be_dedicated(replayer: Replayer, engine: CostEngine) -> None:
    """ "A Paladin's dedicated weapon bonus CANNOT be applied to fists/claws"."""
    events = [paladin("Bless", 250)]
    fist = WeaponItem(weapon="Fist", dedicated=True)
    [found] = sheet(replayer, engine, events, fist).weapons
    assert found.power == []


def test_only_one_weapon_can_be_dedicated() -> None:
    """Paladins: "The Paladin's main weapon is dedicated": one weapon, not two."""
    events: list[Event] = [paladin("Strengthen", 250)]
    second = WeaponItem(weapon="1H Mace", dedicated=True)
    with pytest.raises(ValidationError, match="only one weapon can be dedicated"):
        Character(name="Test", events=events, inventory=[DEDICATED_SWORD, second])


def test_a_cast_strengthen_doesnt_add_to_a_dedicated_one(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R179: Strengthen 3 cast on a sword dedicated with Strengthen 2 gives 3, not 5:
    4 + 1 (Superior) + 3."""
    events = [
        paladin("Strengthen", 250, classes="Priest"),
        *SWORD_SKILL,
        *castings("Order", "Strengthen 0", "Strengthen 1", "Strengthen 2"),
        *castings("Order", "Strengthen 3"),
    ]
    [sword] = sheet(replayer, engine, events, DEDICATED_SWORD).weapons_with_castings
    first = sword.cases[0]
    assert (first.damage.damage, first.castings) == (8, ["Strengthen 3"])


# The Bladesinger's Mystic Blade ------------------------------------------------------


def test_a_bladesinger_trades_mystic_blade_for_normal_damage(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Bladesingers page: "Agincourt is wielding a 2H Sword and doing 12's ... he
    decides to cast Mystic Blade 4 and modifies it to increase his Normal damage to
    16". A Superior 2H Sword with Expertise: 7 + 1 + 4 = 12."""
    bladesinger = Created(
        race="Elf", classes=["Mage"], cp=2000, joins=GuildJoining(guild="Bladesingers")
    )
    mystic = [f"Mystic Blade {n}" for n in range(5)]
    events = [
        bladesinger,
        *weapon_skill("2H Weapon", WeaponType.TWO_HANDED_SHARP, 3),
        *castings("Spellsword", *mystic),
    ]
    sword = WeaponItem(weapon="2H Sword", quality=Quality.SUPERIOR)
    [found] = sheet(replayer, engine, events, sword).weapons_with_castings
    normal, power = found.cases[:2]
    assert (normal.best_for, normal.damage.damage, calls(normal)) == (
        BestFor.NORMAL,
        16,
        [],
    )
    assert (power.best_for, power.damage.damage, calls(power)) == (
        BestFor.POWER,
        12,
        ["Mystic 4"],
    )


# Casting level bonuses ---------------------------------------------------------------


def animal_druid(claws: str) -> Created:
    """A Wildcat Druid (no Strength bonus) from creation, saying whether their animal
    has claws (R178)."""
    return Created(
        race="Elf",
        classes=["Priest"],
        cp=2000,
        path="Nature",
        joins=GuildJoining(
            guild="Druids",
            subtype="Animal",
            choices={"druid_animal": ["Wildcat"], "druid_claws": [claws]},
        ),
    )


CLAW_HAND = castings("Animal", "Claw Hand 3", "Claw Hand 6")


def test_a_clawed_animal_druid_s_claw_hand(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Druids page, "Animal": "If cast on an Animal Druid whose chosen animal has claws
    then Claw Hand does <n+1> points of Normal damage per hit": Claw Hand 6 does 7, and
    down-cast to Claw Hand 3, 4."""
    events = [animal_druid("Has claws"), *CLAW_HAND]
    [claws] = sheet(replayer, engine, events).weapons_with_castings
    found = [(c.damage.damage, c.castings) for c in claws.cases]
    assert found == [
        (7, ["Claw Hand 6 (+1)"]),
        (4, ["Claw Hand 6 as Claw Hand 3 (+1)"]),
    ]


def test_claw_hand_without_claws(replayer: Replayer, engine: CostEngine) -> None:
    """An Animal Druid whose animal has no claws gets no bonus: Claw Hand 6 does 6."""
    events = [animal_druid("No claws"), *CLAW_HAND]
    [claws] = sheet(replayer, engine, events).weapons_with_castings
    assert claws.cases[0].damage.damage == 6


def test_a_tower_mage_s_specialised_chain(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Towers page: "a Fire Mage who has specialised in Flame Blade can cast a Flame
    Blade 0 as a Flame Blade 1": Flame Blade 4 is cast as 5 (on a dagger the mage is
    proficient with, as Power damage needs)."""
    mage = Created(
        race="Human", classes=["Mage"], cp=500, joins=GuildJoining(guild="Towers")
    )
    flame = [f"Flame Blade {n}" for n in range(5)]
    chain = ChoiceValue(casting_list="Fire", chain="Flame Blade")
    events = [
        mage,
        *weapon_skill(SkillChain.DAGGER, WeaponType.DAGGER, 1),
        *castings("Fire", *flame),
        MakeChoice(choice="towers_specialised_chain", value=chain),
    ]
    dagger = WeaponItem(weapon="1H Dagger")
    [found] = sheet(replayer, engine, events, dagger).weapons_with_castings
    first = found.cases[0]
    assert (calls(first), first.castings) == (["Fire 5"], ["Flame Blade 4 (+1)"])


# Abilities: Gladiator Points, Berserk Rage, Favoured / Chosen as Mystic -------------

SWORD_2H = WeaponItem(weapon="2H Sword")
SWORD_2H_SKILL = weapon_skill("2H Weapon", WeaponType.TWO_HANDED_SHARP, 1)
STRENGTH = [
    "Strength",
    "Double Strength",
    "Triple Strength",
    "Quadruple Strength",
]


def strength(levels: int) -> list[Buy]:
    """Strength up to a level (1: Strength, 2: Double Strength, ...)."""
    return [Buy(purchase=SkillPurchase(skill=name)) for name in STRENGTH[:levels]]


def gladiator() -> list[Event]:
    """A Gladiator from creation at Guild Rank 90 (30 Gladiator Points: "one Gladiator
    point for every 3 Guild Ranks"), with a 2H Sword skill and Strength."""
    created = Created(
        race="Human",
        classes=["Warrior"],
        cp=900,
        joins=GuildJoining(guild="Gladiators"),
    )
    return [created, *SWORD_2H_SKILL, *strength(1)]


def test_gladiator_points_split_for_the_most_normal_damage(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R175, R176: 30 points on a 2H Sword (7, Strength +2 a level). All on Normal
    damage buys 20 (overuse: 21 would cost 33), 7 + 20 + 2 = 29; 6 points on two
    Strength levels and 24 on 17 Normal damage gives 7 + 17 + 6 = 30, the most (the
    Strength limit rising with the boosted base)."""
    [found] = sheet(replayer, engine, gladiator(), SWORD_2H).weapons_with_castings
    normal = found.cases[0]
    assert (normal.best_for, normal.damage.damage, normal.abilities) == (
        BestFor.NORMAL,
        30,
        ["Gladiator Points (15 minutes): +17 Normal damage, +2 Strength"],
    )


def test_gladiator_points_all_on_mystic_damage(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R175: the other row, every point on Power damage: Mystic 20 for 30 points, on
    the sword's own 7 + 2."""
    [found] = sheet(replayer, engine, gladiator(), SWORD_2H).weapons_with_castings
    power = found.cases[1]
    assert (power.best_for, power.damage.damage, calls(power), power.duration) == (
        BestFor.POWER,
        9,
        ["Mystic 20"],
        None,
    )


def barbarian(cp: int) -> list[Event]:
    """A Barbarian Berserker (an OutKingdom class section, so no guild to join), with a
    2H Sword skill and Double Strength."""
    created = Created(race="Barbarian", classes=["Berserker"], cp=cp)
    return [created, *SWORD_2H_SKILL, *strength(2)]


def test_berserk_rage_adds_a_strength_level(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Barbarians page: "A Strength increase of 1 category (i.e. a Barbarian with
    Strength effectively has Double Strength)": Double Strength becomes Triple,
    7 + 6."""
    [found] = sheet(replayer, engine, barbarian(200), SWORD_2H).weapons_with_castings
    rows = [(c.abilities, c.damage.damage) for c in found.cases]
    assert rows == [(["Berserk Rage (until no standing enemies are in sight)"], 13)]


def test_greater_berserk_rage_from_rank_40(
    replayer: Replayer, engine: CostEngine
) -> None:
    """ "At Rank 40, Barbarians can enter a Greater Berserk Rage": two categories, so
    Quadruple Strength, +8 limited to the base, 7."""
    [found] = sheet(replayer, engine, barbarian(400), SWORD_2H).weapons_with_castings
    greater = found.cases[1]
    assert (greater.abilities[0].startswith("Greater"), greater.damage.damage) == (
        True,
        14,
    )


def test_rage_raises_the_skill_not_a_cast_strength(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R177: Strength (1) in Rage is 2 levels; a cast Triple Strength (3) is higher, so
    it counts alone: 7 + 6, not 7 + 7 (4 levels, limited to the base)."""
    events = [Created(race="Human", classes=["Warrior"], cp=200), *SWORD_2H_SKILL]
    character = Character(name="Test", events=[*events, *strength(1)])
    state = replayer.replay(character).state
    boost = Boost(
        strength=ValueLine(source="Triple Strength", amount=3),
        strength_bonus=ValueLine(source="Berserk Rage", amount=1),
    )
    mode = engine.dataset.weapon("2H Sword").modes[0]
    assert mode_damage(SWORD_2H, mode, state, engine, boost).damage == 13


def test_a_chosen_weapon_s_bonus_as_mystic(
    replayer: Replayer, engine: CostEngine
) -> None:
    """R180, R181: Macey's Chosen Mace (Skills page: base 4 + 3, Quadruple Strength
    adds 4) with the bonus converted: 4 + 4 Normal, Mystic 3; the Strength limit keeps
    the bonus. The Power row only: the Normal row is the sheet's plain damage."""
    blunt = WeaponType.ONE_HANDED_BLUNT
    events = [
        Created(race="Human", classes=["Warrior"], cp=1500),
        *weapon_skill("1H Weapon", blunt, 1),
        *strength(4),
        Buy(
            purchase=SkillPurchase(
                skill="Favoured Weapon", detail=FavouredDetail(type=blunt)
            )
        ),
        Buy(
            purchase=SkillPurchase(
                skill="Chosen Weapon", detail=FavouredDetail(type=blunt)
            )
        ),
    ]
    mace = WeaponItem(weapon="1H Mace", focus=WeaponFocus.CHOSEN)
    [found] = sheet(replayer, engine, events, mace).weapons_with_castings
    rows = [(c.best_for, c.damage.damage, calls(c), c.abilities) for c in found.cases]
    assert rows == [
        (BestFor.POWER, 8, ["Mystic 3"], ["Chosen Weapon bonus as Mystic"]),
    ]
