"""Purchase identity: what exactly a purchase is (weapon type, armour layer, Adept
ability, Favoured Weapon, ...), and the checks that depend on it."""

import pytest

from tests.helpers import (
    armour_skill,
    casting,
    checks,
    favoured,
    play,
    sheet_of,
    skill,
    weapon_skill,
)
from tl_character_creator.character import (
    Buy,
    CharacterCheck,
    Created,
    Event,
    Refocus,
    Replayer,
)
from tl_character_creator.character.inventory import WeaponFocus, WeaponItem
from tl_character_creator.engine import (
    AdeptDetail,
    ArmourDetail,
    ArmourPairDetail,
    CastingPurchase,
    CombinedPurchase,
    CostEngine,
    FavouredDetail,
    Severity,
    SkillPurchase,
    TrapDetail,
    WeaponDetail,
)
from tl_character_creator.rules import (
    DataSet,
    WeaponType,
    check_curation,
    load_curation,
)
from tl_character_creator.rules.equipment import Quality
from tl_character_creator.rules.prerequisites import (
    CastingRequirement,
    stated_prerequisites,
)
from tl_character_creator.rules.skill_names import SkillName


def weapon(name: str) -> WeaponDetail:
    """A weapon type detail."""
    return WeaponDetail(type=WeaponType(name))


def adept(ability: str, kind: str | None = None, **extra: str) -> AdeptDetail:
    """An Adept ability, for a weapon type if given."""
    return AdeptDetail(
        ability=ability,
        type=WeaponType(kind) if kind else None,
        **extra,  # pyright: ignore[reportArgumentType]
    )


WARRIOR = Created(race="Human", classes=["Warrior"], cp=1000)
BLOCK = Severity.BLOCK
PREREQUISITE = (CharacterCheck.PREREQUISITE, BLOCK)
DUPLICATE = (CharacterCheck.DUPLICATE, BLOCK)


# Weapons ------------------------------------------------------------------------------


def test_weapon_types_are_separate_chains(replayer: Replayer) -> None:
    """Skills page: 1H (Sharp) and 1H (Blunt) are different weapon types."""
    replay = play(
        replayer,
        WARRIOR,
        skill("1H Weapon Proficiency", detail=weapon("1H Sharp")),
        skill("1H Weapon Specialisation", detail=weapon("1H Blunt")),
        skill("1H Weapon Proficiency", detail=weapon("1H Blunt")),
        skill("1H Weapon Proficiency", detail=weapon("1H Sharp")),
        skill("Dagger Proficiency"),  # one type: Dagger, implied
        skill("Dagger Specialisation", detail=weapon("Dagger")),
    )
    assert checks(replay, 1) == []
    assert checks(replay, 2) == [PREREQUISITE]
    assert checks(replay, 3) == []
    assert checks(replay, 4) == [DUPLICATE]
    assert checks(replay, 6) == []


def test_weapon_details_must_fit_the_row(replayer: Replayer) -> None:
    """A weapon type must fit the skill's row (e.g. no Longbow for 1H Weapon
    Proficiency; Subdue is melee only and needs that type's Proficiency). A missing type
    is a warning (R123), but a block where it sets the price (Subdue)."""
    replay = play(
        replayer,
        WARRIOR,
        skill("1H Weapon Proficiency", detail=weapon("Longbow")),
        skill("2H Weapon Proficiency"),
        skill("Subdue Proficiency"),
        skill("Subdue Proficiency", detail=weapon("Longbow")),
        skill("Subdue Proficiency", detail=weapon("2H Sharp")),
    )
    assert checks(replay, 1) == [(CharacterCheck.DETAIL, BLOCK)]
    assert checks(replay, 2) == [(CharacterCheck.DETAIL, Severity.WARNING)]  # R123
    assert checks(replay, 3) == [(CharacterCheck.DETAIL, BLOCK)]  # priced by it
    assert (CharacterCheck.DETAIL, BLOCK) in checks(replay, 4)  # melee only
    assert checks(replay, 5) == [PREREQUISITE]  # needs 2H Sharp Proficiency


def test_lethal_strike_needs_dagger_proficiency(replayer: Replayer) -> None:
    """Skills page: Lethal Strike needs Dagger Proficiency, and can be bought any number
    of times."""
    replay = play(
        replayer,
        Created(race="Human", classes=["Scout"], cp=200),
        skill("Lethal Strike"),
        skill("Dagger Proficiency"),
        skill("Lethal Strike"),
        skill("Lethal Strike"),  # uses: any number
    )
    assert PREREQUISITE in checks(replay, 1)
    assert not any(check == PREREQUISITE for check in checks(replay, 3))
    assert DUPLICATE not in checks(replay, 4)


# Armour -------------------------------------------------------------------------------


def test_two_layers_of_one_armour(replayer: Replayer) -> None:
    """R22: two layers of the same armour mean buying its skills twice."""
    first = skill("Chain Proficiency", detail=ArmourDetail(label="under the plate"))
    replay = play(
        replayer,
        WARRIOR,
        first,
        skill("Chain Proficiency", detail=ArmourDetail(label="over the plate")),
        skill("Chain Proficiency", detail=ArmourDetail(layer=2)),
        skill("Chain Specialisation", detail=ArmourDetail(layer=2)),
    )
    assert checks(replay, 1) == []
    assert checks(replay, 2) == [DUPLICATE]  # the label isn't the identity (R119)
    assert checks(replay, 3) == []
    assert checks(replay, 4) == []
    early = play(
        replayer,
        WARRIOR,
        first,
        skill("Chain Specialisation", detail=ArmourDetail(layer=2)),
    )
    assert checks(early, 2) == [PREREQUISITE]  # layer 2 has no Proficiency yet


def test_combination_needs_two_armours_at_expertise(replayer: Replayer) -> None:
    """R120: Combination needs Expertise in two separately bought armour skills."""

    one = play(replayer, WARRIOR, *armour_skill("Chain", 3), skill("Combination"))
    assert checks(one, 4) == [PREREQUISITE]
    two = play(
        replayer,
        WARRIOR,
        *armour_skill("Chain", 3),
        *armour_skill("Plate", 3),
        skill("Combination"),
    )
    assert checks(two, 7) == []
    layers = play(
        replayer,
        WARRIOR,
        *armour_skill("Chain", 3),
        *armour_skill("Chain", 3, 2),
        skill("Combination"),
    )
    assert checks(layers, 7) == []


def test_enhanced_combination_needs_its_pair_at_mastery(replayer: Replayer) -> None:
    """R120: Mastery in both armours of the pair; one armour twice means both
    layers."""

    def enhanced(first: str, second: str) -> Buy:
        """Buy Enhanced Combination for a pair of armours."""
        return skill(
            "Enhanced Combination", detail=ArmourPairDetail(armours=(first, second))
        )

    early = play(
        replayer, WARRIOR, *armour_skill("Chain", 4), enhanced("Chain", "Plate")
    )
    assert checks(early, 5) == [PREREQUISITE]
    pair = play(
        replayer,
        WARRIOR,
        *armour_skill("Chain", 4),
        *armour_skill("Plate", 4),
        enhanced("Chain", "Plate"),
        enhanced("Chain", "Chain"),
        enhanced("Chain", "Plate"),
        enhanced("Chain", "Fish"),
    )
    assert checks(pair, 9) == []
    assert checks(pair, 10) == [PREREQUISITE]  # Chain's second layer
    assert checks(pair, 11) == [DUPLICATE]
    assert (CharacterCheck.DETAIL, BLOCK) in checks(pair, 12)


# Adepts -------------------------------------------------------------------------------


def test_weapon_adept_uses_need_their_partners(replayer: Replayer) -> None:
    """Skills page: for each use of Through, a use of Piercing, for the same weapon
    type; missile weapons skip Swift and Piercing."""
    replay = play(
        replayer,
        WARRIOR,
        skill("Weapon Adept", level=1, detail=adept("Piercing", "2H Polearm")),
        skill("Weapon Adept", level=3, detail=adept("Through", "2H Polearm")),
        skill("Weapon Adept", level=3, detail=adept("Through", "2H Polearm")),
        skill("Weapon Adept", level=3, detail=adept("Through", "1H Sharp")),
        skill("Weapon Adept", level=3, detail=adept("Through", "Longbow")),
    )
    assert checks(replay, 2) == []
    assert checks(replay, 3) == [PREREQUISITE]  # a second Through, one Piercing
    assert checks(replay, 4) == [PREREQUISITE]  # Piercing was for the polearm
    assert checks(replay, 5) == []


def test_adept_abilities_must_exist_at_their_level(replayer: Replayer) -> None:
    """An Adept ability must exist at the level bought, for a weapon type it allows
    (e.g. no Disarm with Fist; Swift with Claw is fine, R125); a missing type or ability
    is a warning (R123)."""
    replay = play(
        replayer,
        WARRIOR,
        skill("Weapon Adept", level=1, detail=adept("Backflip", "Dagger")),
        skill("Weapon Adept", level=1, detail=adept("Disarm", "Fist")),
        skill(
            "Weapon Adept", level=1, detail=adept("Swift", "Claw")
        ),  # Claw Hand (R125)
        skill("Weapon Adept", level=1, detail=adept("Swift")),
        skill("Weapon Adept", level=1),
    )
    assert checks(replay, 1) == [(CharacterCheck.DETAIL, BLOCK)]
    assert checks(replay, 2) == [(CharacterCheck.DETAIL, BLOCK)]
    assert checks(replay, 3) == []
    assert checks(replay, 4) == [(CharacterCheck.DETAIL, Severity.WARNING)]
    assert checks(replay, 5) == [(CharacterCheck.DETAIL, Severity.WARNING)]


def test_armour_adepts_need_their_armour(replayer: Replayer) -> None:
    """Skills page: Heavy Armour needs Chain, Banded or Plate Expertise, and is bought
    at its own level (2)."""
    heavy = adept("Heavy Armour")
    replay = play(
        replayer,
        WARRIOR,
        skill("Armour Adept", level=2, detail=heavy),
        skill("Chain Proficiency"),
        skill("Chain Specialisation"),
        skill("Chain Expertise"),
        skill("Armour Adept", level=2, detail=heavy),
        skill("Armour Adept", level=1, detail=heavy),
    )
    assert checks(replay, 1) == [PREREQUISITE]
    assert checks(replay, 5) == []
    assert checks(replay, 6) == [(CharacterCheck.DETAIL, BLOCK)]  # Heavy Armour is 2


def test_magic_adepts_are_for_a_spell_chain(replayer: Replayer) -> None:
    """A Magic Adept is for a spell chain of the list named (e.g. Fire Dart, not Heal
    under Fire, nor a miracle chain); Undodgeable needs Swift first, and an Adept
    needs its spell ("you just need to know Entangle(R)", Skills page)."""
    mage = Created(race="Human", classes=["Mage"], cp=500)
    swift = adept("Swift", casting_list="Fire", chain="Fire Dart")
    undodgeable = adept("Undodgeable", casting_list="Fire", chain="Fire Dart")
    unknown = play(replayer, mage, skill("Magic Adept", level=1, detail=swift))
    assert checks(unknown, 1) == [PREREQUISITE]  # Fire Dart not known
    fire_dart = casting("Fire", "Fire Dart 2")
    early = play(
        replayer, mage, fire_dart, skill("Magic Adept", level=2, detail=undodgeable)
    )
    assert checks(early, 2) == [PREREQUISITE]
    replay = play(
        replayer,
        mage,
        fire_dart,
        skill("Magic Adept", level=1, detail=swift),
        skill("Magic Adept", level=2, detail=undodgeable),
        skill(
            "Magic Adept",
            level=1,
            detail=adept("Swift", casting_list="Fire", chain="Heal"),
        ),
        skill(
            "Magic Adept",
            level=1,
            detail=adept("Swift", casting_list="Life", chain="Heal"),
        ),
    )
    assert checks(replay, 3) == []
    assert checks(replay, 4) == [(CharacterCheck.DETAIL, BLOCK)]  # no such chain
    assert checks(replay, 5) == [(CharacterCheck.DETAIL, BLOCK)]  # miracles


# Favoured / Chosen Weapon -------------------------------------------------------------


def test_favoured_weapons_at_most_two(replayer: Replayer) -> None:
    """Skills page: up to two Favoured Weapons, each bought once (a repeat or a third is
    blocked); an unnamed weapon is a warning (R123)."""
    sharp = WeaponType("1H Sharp")

    replay = play(
        replayer,
        WARRIOR,
        favoured(sharp, "Lightblighter"),
        favoured(sharp, "Lightblighter"),
        favoured(sharp, "Shortsword"),
        favoured(sharp, "Third"),
        favoured(sharp, None),
    )
    assert checks(replay, 1) == []
    assert checks(replay, 2) == [DUPLICATE]
    assert checks(replay, 4) == [(CharacterCheck.DUPLICATE, BLOCK)]
    assert (CharacterCheck.DETAIL, Severity.WARNING) in checks(replay, 5)


def test_two_unnamed_favoured_weapons_of_one_style(replayer: Replayer) -> None:
    """Skills page: "Favoured Weapon may be purchased twice ... for two different
    weapons (Using two daggers ambidex)": two unnamed 1H Sharp Favoured Weapons may
    be two swords, so the second isn't a repeat (R242); the limit of two holds."""
    sharp = WeaponType("1H Sharp")
    replay = play(
        replayer,
        WARRIOR,
        favoured(sharp, None),
        favoured(sharp, None),
        favoured(sharp, None),
    )
    assert CharacterCheck.DUPLICATE not in [check for check, _ in checks(replay, 2)]
    assert (CharacterCheck.DUPLICATE, BLOCK) in checks(replay, 3)


def test_one_favoured_weapon_in_two_styles(replayer: Replayer) -> None:
    """799, Favoured Weapon: "for Lightblighter a bastard sword, you must state
    Favoured Weapon - Lightblighter - 2H ... you can still only buy this skill twice,
    so may have it for ... 1H & 2H by purchasing the skill two times"."""

    replay = play(
        replayer,
        WARRIOR,
        favoured("1H Sharp", "Lightblighter"),
        favoured("2H Sharp", "Lightblighter"),
        favoured("Dagger", "Lightblighter"),
    )
    assert checks(replay, 1) == []
    assert checks(replay, 2) == []
    assert checks(replay, 3) == [DUPLICATE]  # a third


def test_refocus_moves_favoured_and_chosen_at_no_cp(replayer: Replayer) -> None:
    """Skills page / R17: a new Favoured Weapon (Tyrel's Masterwork Sword) takes over
    the old one's Favoured and Chosen Weapon, with no CP paid again."""
    sharp = WeaponType("1H Sharp")
    old = FavouredDetail(type=sharp, weapon="Sword")
    new = FavouredDetail(type=sharp, weapon="Masterwork Sword")
    replay = play(
        replayer,
        WARRIOR,
        skill("Favoured Weapon", detail=old),
        skill("Chosen Weapon", detail=old),
        Refocus(old=old, new=new),
        Refocus(old=old, new=new),
    )
    paid = sum(r.cost or 0 for r in replay.results[1:3])
    assert replay.state.cp_spent == paid  # the refocus costs nothing
    assert checks(replay, 3) == []
    assert checks(replay, 4) == [(CharacterCheck.DUPLICATE, BLOCK)]
    owned = [o.purchase for o in replay.state.owned if o.index in (1, 2)]
    assert [p.detail for p in owned if isinstance(p, SkillPurchase)] == [new, new]


def test_tyrels_new_favoured_weapon_does_7(
    replayer: Replayer, engine: CostEngine
) -> None:
    """799, Favoured Weapon: Tyrel makes a Masterwork Sword his new Favoured Weapon;
    "the base damage for the weapon is 7 (4 base, +2 for being Masterwork and +1 for
    being a Favoured Weapon). When he uses his old Favoured Weapon, he no longer gains
    the increase". "After spending the additional CPs" contradicts R17: the refocus
    costs nothing (test_refocus_moves_favoured_and_chosen_at_no_cp)."""
    sharp = WeaponType("1H Sharp")
    old = FavouredDetail(type=sharp, weapon="Sword")
    new = FavouredDetail(type=sharp, weapon="Masterwork Sword")
    events = [
        WARRIOR,
        *weapon_skill("1H Weapon", sharp, 1),
        skill("Favoured Weapon", detail=old),
        Refocus(old=old, new=new),
    ]
    masterwork = WeaponItem(
        weapon="1H Sword",
        name="Masterwork Sword",
        quality=Quality.MASTERWORK,
        focus=WeaponFocus.FAVOURED,
    )
    sword = WeaponItem(weapon="1H Sword", name="Sword")
    new_one, old_one = sheet_of(replayer, engine, events, [masterwork, sword]).weapons
    assert new_one.damage == 7
    assert [line.amount for line in new_one.lines] == [4, 2, 1]
    assert old_one.damage == 4


# Castings -----------------------------------------------------------------------------


def test_a_casting_is_bought_once(replayer: Replayer) -> None:
    """A casting is learnt once: buying it again, even as a second instance, is a
    duplicate."""
    mage = Created(race="Human", classes=["Mage"], cp=100)
    dart = Buy(purchase=CastingPurchase(casting_list="Fire", entry="Fire Dart 2"))
    again = Buy(
        purchase=CastingPurchase(casting_list="Fire", entry="Fire Dart 2", instance=2)
    )
    replay = play(replayer, mage, dart, dart, again)
    assert checks(replay, 2) == [DUPLICATE]
    assert checks(replay, 3) == [DUPLICATE]


def test_each_undead_servant_is_its_own_chain(replayer: Replayer) -> None:
    """Death: "if a character has only learnt this miracle once they cannot animate
    multiple corpses", so it can be learnt again for a second servant."""

    def servant(entry: str, instance: int) -> Buy:
        """Buy a Summon Undead Servant level for one servant (its instance)."""
        purchase = CastingPurchase(casting_list="Death", entry=entry, instance=instance)
        return Buy(purchase=purchase)

    priest = Created(race="Human", classes=["Priest"], cp=300, path="Death")
    replay = play(
        replayer,
        priest,
        servant("Summon Undead Servant 1", 1),
        servant("Summon Undead Servant 1", 2),
        servant("Summon Undead Servant 2", 2),
        servant("Summon Undead Servant 2", 3),
    )
    found = [checks(replay, i) for i in range(1, 5)]
    assert DUPLICATE not in found[1]
    assert PREREQUISITE not in found[2]
    assert PREREQUISITE in found[3]  # servant 3 has no first level


# Traps --------------------------------------------------------------------------------


def trap(name: str, level: int) -> Buy:
    """Buy a trap: Create Trap at its level."""
    return skill("Create Trap", level=level, detail=TrapDetail(trap=name))


def tracks(up_to: int) -> list[Event]:
    """Recognise Tracks up to a step (trap levels need it)."""
    steps = ("Proficiency", "Specialisation", "Expertise", "Mastery")
    return [skill(f"Recognise Tracks {s}") for s in steps[: up_to + 1]]


SCOUT = Created(race="Human", classes=["Scout"], cp=1000)


def test_the_trap_table_is_data(data: DataSet) -> None:
    """Scouting Lore: each row a chain; descriptions state other prerequisites."""
    assert data.traps.entry("Spike Trap 15").level == 2
    assert len(data.traps.lines) == 12
    fracture = stated_prerequisites(data, data.traps, "Double Fracture Trap")
    assert fracture == [CastingRequirement("Traps", "Spike Trap 30")]
    mass = stated_prerequisites(data, data.traps, "Mass Trip and Entangle")
    assert mass == [CastingRequirement("Traps", "Trip and Entangle")]


def test_traps_follow_their_row_and_stated_prerequisites(replayer: Replayer) -> None:
    """Scouting Lore: traps follow their row (e.g. Spike Trap 5 before Spike Trap 10)
    and their stated prerequisites (Fracture Trap needs Spike Trap 20)."""
    early = play(replayer, SCOUT, *tracks(1), trap("Spike Trap 10", 1))
    assert checks(early, 3) == [PREREQUISITE]  # Spike Trap 5 first
    replay = play(
        replayer,
        SCOUT,
        *tracks(3),
        trap("Spike Trap 5", 0),
        trap("Spike Trap 10", 1),
        trap("Spike Trap 15", 2),
        trap("Fracture Trap", 3),
    )
    assert checks(replay, 6) == []
    assert checks(replay, 8) == [PREREQUISITE]  # Spike Trap 20 first


def test_trap_details_must_fit(replayer: Replayer) -> None:
    """A trap must exist at the level bought (e.g. Spike Trap 5 is level 0; there's no
    Bear Trap); Create Trap with no trap named is a warning (R123)."""
    replay = play(
        replayer,
        SCOUT,
        *tracks(1),
        trap("Spike Trap 5", 1),
        trap("Bear Trap", 0),
        skill("Create Trap", level=0),
    )
    assert (CharacterCheck.DETAIL, BLOCK) in checks(replay, 3)  # level 0, not 1
    assert (CharacterCheck.DETAIL, BLOCK) in checks(replay, 4)
    assert checks(replay, 5) == [(CharacterCheck.DETAIL, Severity.WARNING)]  # R123


def test_a_trap_level_with_no_traps_is_blocked(replayer: Replayer) -> None:
    """Traps are levels 0 to 5 (Scouting Lore); Create Trap 6, with or without a trap
    named, is blocked rather than stopping the replay, and a negative level doesn't
    load."""
    replay = play(
        replayer,
        SCOUT,
        skill("Create Trap", level=6),
        trap("Spike Trap 5", 6),
    )
    unknown = (CharacterCheck.UNKNOWN_NAME, BLOCK)
    assert checks(replay, 1) == [unknown]
    assert checks(replay, 2) == [unknown]
    with pytest.raises(ValueError, match="greater than or equal to 0"):
        SkillPurchase(skill="Create Trap", level=-1)


def test_multitrap_combines_different_known_traps(replayer: Replayer) -> None:
    """Skills page: Multi-Trap's traps must be different types, already known; it
    costs what was paid for them."""

    def part(name: str, level: int) -> SkillPurchase:
        """A Create Trap part of a Multitrap."""
        detail = TrapDetail(trap=name)
        return SkillPurchase(skill="Create Trap", level=level, detail=detail)

    def multitrap(*parts: SkillPurchase) -> Buy:
        """Buy a Multitrap of these parts."""
        combined = CombinedPurchase(skill="Multitrap", parts=list(parts))
        return Buy(purchase=combined)

    replay = play(
        replayer,
        SCOUT,
        *tracks(1),
        trap("Spike Trap 5", 0),
        trap("Spike Trap 10", 1),
        trap("Flash 1", 0),
        multitrap(part("Spike Trap 5", 0), part("Spike Trap 10", 1)),
        multitrap(part("Spike Trap 10", 1), part("Flash 1", 0)),
    )
    assert (CharacterCheck.DETAIL, BLOCK) in checks(replay, 6)  # two Spike Traps
    assert checks(replay, 7) == []
    paid = (replay.results[4].cost or 0) + (replay.results[5].cost or 0)
    assert replay.results[7].cost == paid


def test_multicast_and_combined_prayer_combine_different_castings(
    replayer: Replayer, data: DataSet
) -> None:
    """Skills page: a Multicast's spells must be "Different types (i.e. if one spell
    is Fire Dart 6 you can't have any other Fire Dart spell", instant casts ("You
    cannot multicast rituals"), and "You CANNOT combine a spell and a miracle"; a
    Combined Prayer's miracles likewise."""

    def fire(entry: str) -> CastingPurchase:
        """A Fire spell."""
        return CastingPurchase(casting_list="Fire", entry=entry)

    def combined(skill: str, *parts: CastingPurchase | SkillPurchase) -> Buy:
        """Buy a Multicast or Combined Prayer of these parts."""
        return Buy(purchase=CombinedPurchase(skill=skill, parts=list(parts)))

    miracle = CastingPurchase(
        casting_list="Life", entry=data.casting_list("Life").lines[0].entries[0].name
    )
    ritual = SkillPurchase(skill=SkillName.MAGIC_RITUAL, level=0, casting_list="Fire")
    replay = play(
        replayer,
        Created(race="Elf", classes=["Mage"], cp=200),
        *(Buy(purchase=fire(e)) for e in ("Fire Dart 2", "Fire Dart 4", "Ignite")),
        combined("Multicast", fire("Fire Dart 2"), fire("Fire Dart 4")),
        combined("Multicast", fire("Fire Dart 2"), miracle),
        combined("Multicast", fire("Ignite"), ritual),
        combined("Combined Prayer", fire("Fire Dart 2"), fire("Ignite")),
        combined("Multicast", fire("Fire Dart 2"), fire("Ignite")),
    )
    for index in (4, 5, 6, 7):
        assert (CharacterCheck.DETAIL, BLOCK) in checks(replay, index), index

    assert checks(replay, 8) == []


# Prerequisites between skills ---------------------------------------------------------


def test_stated_prerequisites_between_skills(replayer: Replayer, data: DataSet) -> None:
    """Skills page: "The skill Recognise Creature Specialisation must already have
    been taken" (Creature Lore Proficiency)."""
    assert any(
        p.skill == "Creature Lore Proficiency"
        and p.needs == "Recognise Creature Specialisation"
        for p in data.skill_prerequisites
    )
    scout = Created(race="Human", classes=["Scout"], cp=200)
    replay = play(
        replayer,
        scout,
        skill("Creature Lore Proficiency"),
        skill("Recognise Creature Specialisation"),
        skill("Creature Lore Proficiency"),
    )
    assert checks(replay, 1) == [PREREQUISITE]
    assert checks(replay, 3) == [DUPLICATE]  # the blocked one is still recorded


# Rules data ---------------------------------------------------------------------------


def test_adept_abilities_come_from_the_skills_page(data: DataSet) -> None:
    """The Adept abilities, with their levels and prerequisites, are read from the
    Skills page (e.g. True Strike is level 3; 25 in all)."""
    abilities = {(a.adept, a.name): a for a in data.adept_abilities}
    assert abilities["Weapon Adept", "True Strike"].level == 3
    assert abilities["Magic Adept", "Instant Cast"].level == 4
    assert abilities["Armour Adept", "Arcane Surge"].prerequisites is None
    assert len(abilities) == 25


def test_changed_adept_text_is_reported(data: DataSet) -> None:
    """A curated Adept ability whose quoted text no longer matches the Skills page is
    reported as stale."""
    curation = load_curation()
    weapon_adept = curation.adepts[0]
    through = weapon_adept.abilities["Through"].model_copy(update={"text": "old text"})
    edited = weapon_adept.model_copy(
        update={"abilities": {**weapon_adept.abilities, "Through": through}}
    )
    report = check_curation(
        data, curation.model_copy(update={"adepts": [edited, *curation.adepts[1:]]})
    )
    assert any("Through" in s for s in report.stale)
