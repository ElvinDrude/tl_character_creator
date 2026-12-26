"""Weapon damage on the sheet: base, quality, Favoured / Chosen Weapon, skill and
Strength, as the rules' worked examples work them out (M5b, R163, R166-R168)."""

from collections.abc import Sequence

import pytest
from pydantic import ValidationError

from tl_character_creator.character import (
    Buy,
    Character,
    Created,
    Event,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.combat import WeaponDamage
from tl_character_creator.character.inventory import Item, WeaponFocus, WeaponItem
from tl_character_creator.engine import CostEngine, SkillPurchase
from tl_character_creator.engine.details import FavouredDetail, WeaponDetail
from tl_character_creator.rules import DataSet, load_curation
from tl_character_creator.rules.equipment import (
    DamageType,
    Quality,
    RareMaterial,
    StrengthClass,
    WeaponCategory,
)
from tl_character_creator.rules.skill_names import MasteryStep
from tl_character_creator.rules.weapons import WeaponType


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(data: DataSet, engine: CostEngine) -> Replayer:
    return Replayer(engine)


WARRIOR = Created(race="Human", classes=["Warrior"], cp=1500)
STEPS = ["Proficiency", "Specialisation", "Expertise", "Mastery"]
STRENGTH = ["Strength", "Double Strength", "Triple Strength", "Quadruple Strength"]


def skill(name: str, **extra: object) -> Buy:
    """Buy a skill (extra: the purchase's other fields)."""
    return Buy(purchase=SkillPurchase(skill=name, **extra))  # pyright: ignore[reportArgumentType]


def weapon_skill(chain: str, weapon_type: WeaponType, steps: int) -> list[Buy]:
    """A weapon chain's first steps for a weapon type."""
    detail = WeaponDetail(type=weapon_type)
    return [skill(f"{chain} {step}", detail=detail) for step in STEPS[:steps]]


def strength(levels: int) -> list[Buy]:
    """Strength up to a level (1: Strength, 2: Double Strength, ...)."""
    return [skill(name) for name in STRENGTH[:levels]]


def damage(
    replayer: Replayer, engine: CostEngine, events: Sequence[Event], *items: WeaponItem
) -> list[WeaponDamage]:
    """The sheet's weapon damage for a timeline and inventory."""
    character = Character(name="Test", events=[WARRIOR, *events], inventory=list(items))
    return character_sheet(replayer.replay(character).state, engine).weapons


SWORD = WeaponItem(weapon="1H Sword")
ONE_SHARP = WeaponType.ONE_HANDED_SHARP


def test_the_weapon_table_is_data(data: DataSet) -> None:
    """The System page's Normal Damage table: base damage, type, the skills used, and
    Strength per level (thrown as 1H, missile by size: R167)."""
    sword = data.weapon("1H Sword")
    assert (sword.modes[0].damage, sword.weapon_types) == (4, [ONE_SHARP])
    spear = data.weapon("2H Spear")
    assert [(m.damage, m.damage_type) for m in spear.modes] == [
        (7, DamageType.SHARP),
        (6, DamageType.BLUNT),
    ]
    staff = data.weapon("2H Staff")
    assert staff.weapon_types == [WeaponType.STAFF, WeaponType.TWO_HANDED_POLEARM]
    assert data.weapon("Throwing Axe").category is WeaponCategory.THROWN
    assert data.weapon("Throwing Axe").strength_class is StrengthClass.ONE_HANDED
    assert data.weapon("Longbow").strength_class is StrengthClass.TWO_HANDED
    assert data.weapon("Fist").soft
    assert data.quality.weapon[Quality.LEGENDARY] == 4


def test_the_skills_pages_numbers_are_data(data: DataSet) -> None:
    """799: each step's "additional points of damage" (the same for melee, throwing
    and missile weapons); Strength's table, limited to the base only for 1H and 2H
    weapons; Favoured +1, Chosen +3 and -1 for other weapons."""
    rules = data.weapon_skills
    assert [rules.step_damage[s] for s in MasteryStep] == [0, 2, 4, 6, 8, 10]
    limited = {
        s.strength_class: (s.per_level, s.limited_to_base) for s in rules.strength
    }
    assert limited == {
        StrengthClass.ONE_HANDED: (1, True),
        StrengthClass.TWO_HANDED: (2, True),
        StrengthClass.CLAWS: (1, False),
        StrengthClass.FIST: (1, False),
    }
    bonuses = (rules.favoured_bonus, rules.chosen_bonus, rules.chosen_elsewhere)
    assert bonuses == (1, 3, -1)


def test_proficiency_and_strength(replayer: Replayer, engine: CostEngine) -> None:
    """787: "a character with the 1H Sharp Proficiency and Strength skills causes
    (4 + 1 =) 5"."""
    events = [*weapon_skill("1H Weapon", ONE_SHARP, 1), *strength(1)]
    assert damage(replayer, engine, events, SWORD)[0].damage == 5


def test_weapon_skill_steps(replayer: Replayer, engine: CostEngine) -> None:
    """799: Halamar "has Weapon Expertise (1H Sharp) ... With a sword he does 8"."""
    events = weapon_skill("1H Weapon", ONE_SHARP, 3)
    assert damage(replayer, engine, events, SWORD)[0].damage == 8


def test_fists_do_soft_damage(replayer: Replayer, engine: CostEngine) -> None:
    """787: G'Mord "has to fall back on his Double Strength and Fist Specialisation
    ... only doing 5 points of damage with his fists": Strength isn't limited to a
    fist's base (1), and "Damage from fists is Soft"."""
    events = [*weapon_skill("Fist", WeaponType.FIST, 2), *strength(2)]
    [fist] = damage(replayer, engine, events, WeaponItem(weapon="Fist"))
    assert (fist.damage, fist.soft) == (5, True)


def test_strength_is_limited_to_the_base(
    replayer: Replayer, engine: CostEngine
) -> None:
    """799: G'Mord with Triple Strength "With a Dagger (base 2) he can do a total of
    4 damage"; quality counts in the base (R163): Superior raises the limit."""
    dagger = [skill("Dagger Proficiency"), *strength(3)]
    assert (
        damage(replayer, engine, dagger, WeaponItem(weapon="1H Dagger"))[0].damage == 4
    )
    superior = WeaponItem(weapon="1H Dagger", quality=Quality.SUPERIOR)
    assert damage(replayer, engine, dagger, superior)[0].damage == 6  # 2 + 1 + 3


def test_quality_and_no_skill(replayer: Replayer, engine: CostEngine) -> None:
    """787: Reena's "Superior Cold Iron 1H Sword" with Proficiency and Strength does
    6; with no skill the total is halved (Traci, before her Strengthen: 7 -> 3)."""
    reena = WeaponItem(
        weapon="1H Sword", quality=Quality.SUPERIOR, material=RareMaterial.COLD_IRON
    )
    events = [*weapon_skill("1H Weapon", ONE_SHARP, 1), *strength(1)]
    [result] = damage(replayer, engine, events, reena)
    assert (result.damage, result.item) == (6, "Superior Cold Iron 1H Sword")
    traci = damage(
        replayer,
        engine,
        strength(2),
        WeaponItem(weapon="1H Sword", quality=Quality.SUPERIOR),
    )
    assert (traci[0].damage, traci[0].skilled) == (3, False)


def test_favoured_and_chosen_weapons(replayer: Replayer, engine: CostEngine) -> None:
    """799: Macey's Chosen Mace "base damage is increased from 4 to 7 and Macey can add
    4 points of extra damage from his Quadruple Strength"; his Sword "now has a base
    damage of 3 ... he can only increase its damage to 6 for his Strength". The bonus
    is for the weapon marked Favoured or Chosen, not every weapon of its style
    (R212)."""
    blunt = WeaponType.ONE_HANDED_BLUNT
    events = [
        *weapon_skill("1H Weapon", blunt, 1),
        *weapon_skill("1H Weapon", ONE_SHARP, 1),
        *strength(4),
        skill("Favoured Weapon", detail=FavouredDetail(type=blunt)),
        skill("Chosen Weapon", detail=FavouredDetail(type=blunt)),
    ]
    chosen_mace = WeaponItem(weapon="1H Mace", focus=WeaponFocus.CHOSEN)
    mace, sword = damage(replayer, engine, events, chosen_mace, SWORD)
    assert (mace.damage, sword.damage) == (11, 6)
    favoured = [
        *weapon_skill("1H Weapon", ONE_SHARP, 1),
        *strength(3),
        skill("Favoured Weapon", detail=FavouredDetail(type=ONE_SHARP)),
    ]
    favoured_sword = SWORD.model_copy(update={"focus": WeaponFocus.FAVOURED})
    found = damage(replayer, engine, favoured, favoured_sword, SWORD)
    assert [d.damage for d in found] == [8, 7]  # 5 + 3; the other sword: 4 + 3


def test_two_focus_weapons_at_most() -> None:
    """Skills page: "A character can only have up to two Favoured Weapons" (a Chosen
    Weapon among them), so at most two inventory weapons are marked."""
    marked = [
        WeaponItem(weapon=w, focus=WeaponFocus.FAVOURED)
        for w in ("1H Sword", "1H Mace", "1H Axe")
    ]
    created = Created(race="Human", classes=["Warrior"])
    with pytest.raises(ValidationError, match="at most two Favoured"):
        Character(name="Test", events=[created], inventory=list[Item](marked))


def test_each_way_a_weapon_is_used(replayer: Replayer, engine: CostEngine) -> None:
    """787: a 2H Spear "does 7 points of damage if hitting with the spear head (Sharp),
    6 points ... with the haft (Blunt)"; 2H weapons add 2 per level of Strength."""
    polearm = weapon_skill("2H Weapon", WeaponType.TWO_HANDED_POLEARM, 1)
    sharp, blunt = damage(
        replayer, engine, [*polearm, *strength(2)], WeaponItem(weapon="2H Spear")
    )
    assert (sharp.damage, sharp.damage_type) == (11, DamageType.SHARP)
    assert (blunt.damage, blunt.damage_type) == (10, DamageType.BLUNT)


DAGGER = WeaponItem(weapon="1H Dagger")
BACKSTAB = [skill("Backstab Proficiency"), skill("Backstab Specialisation")]


def test_backstab_and_sniping_are_data(data: DataSet) -> None:
    """799: Backstab and Sniping add 3, 6, 9, 12, 15, 18 by step."""
    rules = data.weapon_skills
    assert [rules.backstab[s] for s in MasteryStep] == [3, 6, 9, 12, 15, 18]
    assert rules.sniping == rules.backstab


def test_backstab_with_a_dagger(replayer: Replayer, engine: CostEngine) -> None:
    """799: Bunty "has learned Backstab Specialisation ... in addition to her Dagger
    Proficiency. She may attack a target for "8 ..." ... as long as they are a valid
    target for Backstab": the dagger's 2, and 6."""
    events = [*weapon_skill("Dagger", WeaponType.DAGGER, 1), *BACKSTAB]
    [dagger] = damage(replayer, engine, events, DAGGER)
    assert (dagger.damage, dagger.with_surprise) == (2, 8)
    assert dagger.surprise.source == "Backstab Specialisation"


def test_backstab_needs_the_weapon_skill(
    replayer: Replayer, engine: CostEngine
) -> None:
    """799: "You must be at least Proficient in the weapon you are wielding when
    performing a Backstab"."""
    [dagger] = damage(replayer, engine, BACKSTAB, DAGGER)
    assert dagger.with_surprise == dagger.damage


def test_backstab_is_for_one_handed_weapons(
    replayer: Replayer, engine: CostEngine
) -> None:
    """799: Backstab is for "a One Handed Weapon (including Dagger) & Fist/Claws": not
    a 2H Sword."""
    two_sharp = WeaponType.TWO_HANDED_SHARP
    events = [*weapon_skill("2H Weapon", two_sharp, 1), *BACKSTAB]
    [sword] = damage(replayer, engine, events, WeaponItem(weapon="2H Sword"))
    assert sword.surprise.amount == 0


def test_sniping_with_missile_and_thrown_weapons(
    replayer: Replayer, engine: CostEngine
) -> None:
    """799: Sniping adds 3 at Proficiency with "a missile weapon (Bow, Crossbow or
    Thrown)"; Backstab doesn't count for them."""
    events = [
        *weapon_skill("Longbow", WeaponType.LONGBOW, 1),
        *weapon_skill("Throwing", WeaponType.THROWING_SHARP, 1),
        skill("Sniping Proficiency"),
        *BACKSTAB,
    ]
    bow, thrown = damage(
        replayer,
        engine,
        events,
        WeaponItem(weapon="Longbow"),
        WeaponItem(weapon="Throwing Dagger"),
    )
    assert (bow.surprise.source, bow.surprise.amount) == ("Sniping Proficiency", 3)
    assert thrown.surprise.amount == 3
