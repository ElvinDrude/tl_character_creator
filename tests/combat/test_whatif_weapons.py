"""Weapons with the character's own castings on, at full strength and down-cast (M5b
slice 1b, R162, R163, R169-R174)."""

from collections.abc import Sequence

from tests.helpers import calls, castings, sheet_of, skill, strength, weapon_skill
from tl_character_creator.character import (
    Buy,
    Created,
    Event,
    Replayer,
)
from tl_character_creator.character.inventory import (
    Item,
    ShieldItem,
    WeaponFocus,
    WeaponItem,
)
from tl_character_creator.character.whatif import BestFor, WeaponWhatIf
from tl_character_creator.engine import (
    CostEngine,
    SkillPurchase,
    WeaponDetail,
)
from tl_character_creator.engine.details import FavouredDetail
from tl_character_creator.rules.equipment import Material, Quality
from tl_character_creator.rules.weapons import WeaponType


def what_if(
    replayer: Replayer,
    engine: CostEngine,
    events: Sequence[Event],
    *items: Item,
) -> list[WeaponWhatIf]:
    """The sheet's weapons with castings, for a timeline and inventory."""
    return sheet_of(replayer, engine, events, items).weapons_with_castings


def damages(weapon: WeaponWhatIf) -> dict[str | None, int]:
    """A weapon's damage by duration."""
    return {case.duration: case.damage.damage for case in weapon.cases}


MAGE = Created(race="Human", classes=["Mage"], cp=2000)


ONE_SHARP = WeaponType.ONE_HANDED_SHARP
TRACI = [
    Created(race="Human", classes=["Priest"], cp=800, path="Order"),
    skill("Strength"),
    skill("Double Strength"),
    *castings("Order", "Strengthen 0", "Strengthen 1", "Strengthen 2"),
]
TRACI_SWORD = WeaponItem(weapon="1H Sword", quality=Quality.SUPERIOR)


def test_traci(replayer: Replayer, engine: CostEngine) -> None:
    """787: Traci, with Double Strength and no skill, holds "a superior 1H sword, which
    currently has a Strengthen 2 running on it ... she is only doing 4 Normal
    damage" (9, halved)."""
    [weapon] = what_if(replayer, engine, TRACI, TRACI_SWORD)
    first = weapon.cases[0]
    assert (first.duration, first.damage.damage, first.castings) == (
        "15 minutes",
        4,
        ["Strengthen 2"],
    )


def test_traci_with_the_skill(replayer: Replayer, engine: CostEngine) -> None:
    """787: "If she had the skill 1H Sharp Proficiency she would do 9 Normal damage":
    the superior sword (4 + 1), Strengthen 2 and Double Strength (+2)."""
    events = [*TRACI, *weapon_skill("1H Weapon", ONE_SHARP, 1)]
    [weapon] = what_if(replayer, engine, events, TRACI_SWORD)
    first = weapon.cases[0]
    assert (first.duration, first.damage.damage, first.castings) == (
        "15 minutes",
        9,
        ["Strengthen 2"],
    )


FLAME_BLADE_2 = castings("Fire", "Flame Blade 0", "Flame Blade 1", "Flame Blade 2")
GRAZER = [MAGE, *weapon_skill("1H Weapon", ONE_SHARP, 1), *strength(1), *FLAME_BLADE_2]
"""787: Grazer, with 1H Sharp Proficiency and Strength, and a Flame Blade 2 (cast by
himself here, as the what-if has only the character's own castings)."""


def test_grazer_s_flame_blade(replayer: Replayer, engine: CostEngine) -> None:
    """787, "Power Damage": "Blaze casts a Flame Blade 2 on Grazer's sword ... Grazer's
    player now calls "Sharp 6, Fire 2"": Sharp 5, not 6, as in "Normal Damage" (4 +
    1): a mistake in the example (the user, 2026-12-27). Calling only "Fire 2" when
    nothing else hurts is in play."""
    [sword] = what_if(replayer, engine, GRAZER, WeaponItem(weapon="1H Sword"))
    first = sword.cases[0]
    assert (first.duration, first.damage.damage, calls(first)) == (
        "15 minutes",
        5,
        ["Fire 2"],
    )


MAGE_PRIEST = Created(race="Human", classes=["Mage", "Priest"], cp=2000, path="Life")
"""A caster of spells and miracles (Life: Bless)."""


def test_grazer_s_flame_blade_and_bless(replayer: Replayer, engine: CostEngine) -> None:
    """787, "Power Damage": "Carlsberg casts Bless 4 on Grazer's sword, which still has
    the Flame Blade 2 active. Grazer's player now calls "Sharp 6, Fire 2, Holy 4"": a
    spell and a miracle both count, so one row calls both (Sharp 5, as in Grazer's
    Normal damage: the example's 6 is a mistake)."""
    events = [
        MAGE_PRIEST,
        *weapon_skill("1H Weapon", ONE_SHARP, 1),
        *strength(1),
        *FLAME_BLADE_2,
        *castings("Life", "Bless 1", "Bless 2", "Bless 3", "Bless 4"),
    ]
    [sword] = what_if(replayer, engine, events, WeaponItem(weapon="1H Sword"))
    first = sword.cases[0]
    assert (first.duration, first.damage.damage) == ("15 minutes", 5)
    assert sorted((c.call, c.amount) for c in first.power) == [("Fire", 2), ("Holy", 4)]


def test_caffrey_s_bless_and_ice_blade(replayer: Replayer, engine: CostEngine) -> None:
    """797, "Stacking Weapon Spells/Miracles": Caffrey "has cast Bless 3 on his Staff
    and a friendly Mage has also cast Ice Blade 2 on it. Against the Skeletons, he
    calls "6 Holy 3" and against the Orc he calls "6 Ice 2"": one row with both
    calls."""
    staff = WeaponDetail(type=WeaponType.STAFF)
    events = [
        MAGE_PRIEST,
        skill("Staff Proficiency", detail=staff),
        *castings("Life", "Bless 1", "Bless 2", "Bless 3"),
        *castings("Water", "Ice Blade 1", "Ice Blade 2"),
    ]
    [found] = what_if(replayer, engine, events, WeaponItem(weapon="2H Staff"))
    first = found.cases[0]
    assert first.duration == "15 minutes"
    assert sorted((c.call, c.amount) for c in first.power) == [("Holy", 3), ("Ice", 2)]


def test_reena_s_cold_iron_sword_with_a_flame_blade(
    replayer: Replayer, engine: CostEngine
) -> None:
    """787, "Weapon Material": Reena's "Superior Cold Iron 1H Sword" with 1H Sharp
    Proficiency and Strength: "If she also had a Flame Blade 2 on the weapon, she would
    call "Cold Iron 6 Fire 2"": 6 with the material in the weapon's name, and Fire 2."""
    reena = WeaponItem(
        weapon="1H Sword", quality=Quality.SUPERIOR, material=Material.COLD_IRON
    )
    [sword] = what_if(replayer, engine, GRAZER, reena)
    first = sword.cases[0]
    assert (sword.item, first.damage.damage, calls(first)) == (
        "Superior Cold Iron 1H Sword (Sharp)",
        6,
        ["Fire 2"],
    )


def test_a_flame_blade_on_a_longbow(replayer: Replayer, engine: CostEngine) -> None:
    """797, "Blade Effects and Bows": "Hawkeye casts Flame Blade 2 on his longbow.
    Whilst this is in effect he can add "Fire 2" to any arrow he shoots"."""
    events = [MAGE, *weapon_skill("Longbow", WeaponType.LONGBOW, 1), *FLAME_BLADE_2]
    [bow] = what_if(replayer, engine, events, WeaponItem(weapon="Longbow"))
    first = bow.cases[0]
    assert (first.duration, first.castings, calls(first)) == (
        "15 minutes",
        ["Flame Blade 2"],
        ["Fire 2"],
    )


def test_a_chaos_blade(replayer: Replayer, engine: CostEngine) -> None:
    """798, "Chaos Blade": "The Raven wields a normal 2H sword with Specialisation and
    no Strength. Calamity casts a standard (15 minute duration) Chaos Blade 2 on it.
    Hence The Raven is doing 8 Chaos 2": 9 Chaos 2, as the base is 7 and
    Specialisation adds 2: a mistake in the miracle's description (the user,
    2026-12-27). The base lost when it expires isn't modelled."""
    events = [
        Created(race="Human", classes=["Priest"], cp=2000, path="Chaos"),
        *weapon_skill("2H Weapon", WeaponType.TWO_HANDED_SHARP, 2),
        *castings("Chaos", "Chaos Blade 1", "Chaos Blade 2"),
    ]
    [sword] = what_if(replayer, engine, events, WeaponItem(weapon="2H Sword"))
    first = sword.cases[0]
    assert (first.duration, first.damage.damage, calls(first)) == (
        "15 minutes",
        9,
        ["Chaos 2"],
    )


def test_a_cast_on_a_favoured_weapon_is_limited_to_its_own_base(
    replayer: Replayer, engine: CostEngine
) -> None:
    """799, "Favoured Weapon": "If you have a sword doing base damage 4, Favoured Weapon
    allows you to do base damage 5, the most you can cast on it is still a Strengthen
    4/Blade Sharp 4": Blade Sharp 5 adds 4, so 4 + 1 + 4."""
    events = [
        MAGE,
        *weapon_skill("1H Weapon", ONE_SHARP, 1),
        skill("Favoured Weapon", detail=FavouredDetail(type=ONE_SHARP)),
        *castings("Earth", "Mend (T)", *(f"Blade Sharp {n}" for n in range(1, 6))),
    ]
    favoured = WeaponItem(weapon="1H Sword", focus=WeaponFocus.FAVOURED)
    [sword] = what_if(replayer, engine, events, favoured)
    first = sword.cases[0]
    assert (first.best_for, first.castings, first.damage.damage) == (
        BestFor.NORMAL,
        ["Blade Sharp 5"],
        9,
    )


def test_blade_sharp_raises_the_strength_limit(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Blade Sharp adds at most the dagger's base (2) and "increases the amount of
    Strength that can be added" by what it adds (R162): 2 + 2 + 3 with Triple Strength.
    Down-cast, it drops a step down its chain: Blade Sharp 2 for an hour, 1 for four."""
    events = [
        MAGE,
        skill("Dagger Proficiency"),
        *strength(3),
        *castings(
            "Earth", "Mend (T)", "Blade Sharp 1", "Blade Sharp 2", "Blade Sharp 3"
        ),
    ]
    [dagger] = what_if(replayer, engine, events, WeaponItem(weapon="1H Dagger"))
    assert damages(dagger) == {"15 minutes": 7, "1 hour": 7, "4 hours": 6}
    assert dagger.cases[1].castings == ["Blade Sharp 3 as Blade Sharp 2"]


def test_spells_from_two_schools_dont_stack(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Castings page: "All spells must be from the same School": Blade Sharp (Earth)
    and Ice Blade (Water) can't both be on the dagger, so both options are shown side by
    side: the most Normal damage and the most Power damage."""
    events = [
        MAGE,
        skill("Dagger Proficiency"),
        *castings("Earth", "Mend (T)", "Blade Sharp 1", "Blade Sharp 2"),
        *castings("Water", "Ice Blade 1", "Ice Blade 2"),
    ]
    [dagger] = what_if(replayer, engine, events, WeaponItem(weapon="1H Dagger"))
    normal, power = dagger.cases[:2]
    assert (normal.duration, power.duration) == ("15 minutes", "15 minutes")
    assert (normal.best_for, normal.castings, calls(normal)) == (
        BestFor.NORMAL,
        ["Blade Sharp 2"],
        [],
    )
    assert (power.best_for, power.castings, calls(power)) == (
        BestFor.POWER,
        ["Ice Blade 2"],
        ["Ice 2"],
    )


def test_power_damage_is_called_separately(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Ice Blade alone: "Ice <n>" on top of the weapon's Normal damage."""
    events = [
        MAGE,
        skill("Dagger Proficiency"),
        *castings("Water", "Ice Blade 1", "Ice Blade 2"),
    ]
    [dagger] = what_if(replayer, engine, events, WeaponItem(weapon="1H Dagger"))
    first = dagger.cases[0]
    assert (first.damage.damage, calls(first)) == (2, ["Ice 2"])


def test_no_power_damage_without_the_weapon_skill(
    replayer: Replayer, engine: CostEngine
) -> None:
    """The System: "In order to do Power damage with a weapon, the character must be
    proficient in the weapon", so Ice Blade on a dagger without Dagger Proficiency
    adds nothing, and no row shows it."""
    events = [MAGE, *castings("Water", "Ice Blade 1", "Ice Blade 2")]
    assert what_if(replayer, engine, events, WeaponItem(weapon="1H Dagger")) == []


def test_claws_and_a_cast_strength(replayer: Replayer, engine: CostEngine) -> None:
    """Claw Hand's level is the claws' base (R169); a cast Strength isn't limited by it
    (claws) and counts if it's higher than the skill (R171)."""
    druid = Created(race="Elf", classes=["Priest"], cp=2000, path="Nature")
    events = [
        druid,
        *castings(
            "Animal", "Claw Hand 3", "Claw Hand 6", "Strength", "Double Strength"
        ),
    ]
    [claws] = what_if(replayer, engine, events)
    assert (claws.item, claws.index) == ("Claws (Sharp)", None)
    assert damages(claws) == {"15 minutes": 8, "1 hour": 4}


def test_shillelagh_only_on_non_metal_weapons(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Shillelagh "can be cast on any non-metal (e.g. wood, bone, stone etc.) weapon":
    a Staff takes it (its Normal option, the higher damage), a Sword doesn't."""
    druid = Created(race="Elf", classes=["Priest"], cp=2000, path="Nature")
    events = [
        druid,
        *castings("Tree", "Trip", "Shillelagh 0", "Shillelagh 1", "Shillelagh 2"),
    ]
    found = what_if(
        replayer,
        engine,
        events,
        WeaponItem(weapon="2H Staff"),
        WeaponItem(weapon="1H Sword"),
    )
    assert [w.item for w in found] == ["2H Staff (Blunt)"]
    assert found[0].cases[0].castings == ["Shillelagh 2"]


def test_silvanus_s_shillelagh(replayer: Replayer, engine: CostEngine) -> None:
    """528, "Shillelagh": "Silvanus uses a wooden club with which is he proficient,
    thus causing 3 points per blow. When he casts Shillelagh 2 on the weapon he can
    chose to have the club do 5 points per blow or do an additional 2 points of Power
    Damage"."""
    events = [
        Created(race="Elf", classes=["Priest"], cp=2000, path="Nature"),
        *weapon_skill("1H Weapon", WeaponType.ONE_HANDED_BLUNT, 1),
        *castings("Tree", "Trip", "Shillelagh 0", "Shillelagh 1", "Shillelagh 2"),
    ]
    [club] = what_if(replayer, engine, events, WeaponItem(weapon="1H Club"))
    normal, power = club.cases[:2]
    assert (normal.best_for, normal.damage.damage, calls(normal)) == (
        BestFor.NORMAL,
        5,
        [],
    )
    assert (power.best_for, power.damage.damage, calls(power)) == (
        BestFor.POWER,
        3,
        ["Sap 2"],
    )


def test_shillelagh_power_is_capped_at_the_base_with_quality(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Shillelagh's "total damage ... cannot exceed double the base" holds for both its
    options (R173), with quality in the base (R163): a Legendary club (3 + 4) takes
    all of Shillelagh 6, as Normal or as Power damage. A Silver staff is metal, so it
    takes none."""
    shillelagh = [f"Shillelagh {n}" for n in range(7)]
    events = [
        Created(race="Elf", classes=["Priest"], cp=4000, path="Nature"),
        Buy(
            purchase=SkillPurchase(
                skill="1H Weapon Proficiency",
                detail=WeaponDetail(type=WeaponType.ONE_HANDED_BLUNT),
            )
        ),
        *castings("Tree", "Trip", *shillelagh),
    ]
    club = WeaponItem(weapon="1H Club", quality=Quality.LEGENDARY)
    silver = WeaponItem(weapon="2H Staff", material=Material.SILVER)
    [found] = what_if(replayer, engine, events, club, silver)
    normal, power = found.cases[:2]
    assert (normal.best_for, normal.damage.damage) == (BestFor.NORMAL, 7 + 6)
    assert (power.best_for, calls(power)) == (BestFor.POWER, ["Sap 6"])


def test_a_weapons_rows_name_its_place_in_the_inventory(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Each weapon's rows name its place in the inventory (shields and armour count
    too), which tells apart two swords of one label (one the Favoured Weapon): the
    sheet edits them by it."""
    events = [
        MAGE,
        *weapon_skill("1H Weapon", ONE_SHARP, 1),
        skill("Favoured Weapon", detail=FavouredDetail(type=ONE_SHARP)),
        *castings("Earth", "Mend (T)", "Blade Sharp 1"),
    ]
    favoured = WeaponItem(weapon="1H Sword", focus=WeaponFocus.FAVOURED)
    plain = WeaponItem(weapon="1H Sword")
    swords = what_if(replayer, engine, events, ShieldItem(area=4), plain, favoured)
    assert [(w.item, w.index, w.cases[0].damage.damage) for w in swords] == [
        ("1H Sword (Sharp)", 1, 5),
        ("1H Sword (Sharp)", 2, 6),
    ]
