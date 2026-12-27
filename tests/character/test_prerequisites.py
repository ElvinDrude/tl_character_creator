"""Prerequisites on replay: chain steps and levels, stated prerequisites, and a missing
prerequisite applied and flagged."""

from tests.helpers import all_checks, casting, free, play, skill
from tl_character_creator.character import (
    Buy,
    CharacterCheck,
    Created,
    GuildJoining,
    Replayer,
)
from tl_character_creator.engine import (
    CastingPurchase,
    Severity,
    SkillPurchase,
)
from tl_character_creator.engine.details import FavouredDetail, TrapDetail
from tl_character_creator.rules import DataSet, WeaponType

ELF_MAGE = Created(race="Elf", classes=["Mage"])


SWORD = FavouredDetail(type=WeaponType("1H Sharp"), weapon="Sword")


AXE = FavouredDetail(type=WeaponType("1H Sharp"), weapon="Axe")


DAZZLE = TrapDetail(trap="Dazzle 2")


def test_missing_prerequisites_are_applied_and_flagged(replayer: Replayer) -> None:
    """A purchase missing its prerequisite is kept but blocked (e.g. Dagger
    Specialisation before Proficiency, Toughness 2 before 1, a level 1 trap before
    Recognise Tracks Specialisation)."""
    replay = play(
        replayer,
        Created(race="Human", classes=["Scout"], cp=100),
        skill("Dagger Specialisation"),
        skill("Dagger Proficiency"),
        skill("Toughness", 2),
        skill("Create Trap", 1, detail=DAZZLE),
        skill("Recognise Tracks Proficiency"),
        skill("Recognise Tracks Specialisation"),
        skill("Create Trap", 1, detail=TrapDetail(trap="Knockback Trap")),
    )
    prerequisite = [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert all_checks(replay, 1) == prerequisite
    assert replay.state.owns(SkillPurchase(skill="Dagger Specialisation"))  # kept
    assert all_checks(replay, 2) == []
    assert all_checks(replay, 3) == prerequisite  # Toughness 1 first
    assert (
        all_checks(replay, 4) == prerequisite
    )  # Recognise Tracks Specialisation first
    assert all_checks(replay, 7) == []
    assert [r.index for r in replay.blocked] == [1, 3, 4]


def test_advanced_and_legendary_mastery_follow_mastery(replayer: Replayer) -> None:
    """Found replaying the example sheets: "Advanced Mastery" isn't read as an
    "Advanced" chain's Mastery."""
    steps = ["Proficiency", "Specialisation", "Expertise", "Mastery"]
    steps += ["Advanced Mastery", "Legendary Mastery"]
    replay = play(
        replayer,
        Created(
            race="Human",
            classes=["Warrior"],
            cp=2000,
            joins=GuildJoining(guild="Guards"),
        ),
        *[skill(f"Dagger {s}") for s in steps],
    )
    prerequisites = [
        f for r in replay.results for f in r.findings if f.check == "prerequisite"
    ]
    assert prerequisites == []


def test_everyone_knows_recognise_creature(replayer: Replayer) -> None:
    """Recognise Creature Proficiency is free for every race and class: every
    character has it (user ruling), so Specialisation needs nothing more."""
    replay = play(
        replayer,
        Created(race="Half-Elf", classes=["Scout"]),
        skill("Recognise Creature Specialisation"),
    )
    assert replay.state.owns(SkillPurchase(skill="Recognise Creature Proficiency"))
    assert replay.blocked == []


def test_adepts_have_no_level_chain(replayer: Replayer) -> None:
    """Skills page: each Adept ability has its own level and can be learnt more than
    once (Matthias buys a level 3 adept directly)."""
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"], cp=500),
        skill("Weapon Adept", 3),
        skill("Weapon Adept", 3),
    )
    assert replay.blocked == []


def test_casting_rows_are_chains(replayer: Replayer, data: DataSet) -> None:
    """A casting row is a chain: its second entry before the first is blocked, naming
    the first (e.g. the Fire Dart row)."""
    line = data.casting_list("Fire").line_of("Fire Dart 4")
    first, second = line.entries[0].name, line.entries[1].name
    replay = play(
        replayer,
        ELF_MAGE.model_copy(update={"cp": 100}),
        casting("Fire", second),
        casting("Fire", first),
    )
    assert all_checks(replay, 1) == [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert first in replay.results[1].findings[0].message
    assert all_checks(replay, 2) == []


def test_chosen_weapon_needs_favoured_weapon(replayer: Replayer) -> None:
    """Skills page: Chosen Weapon needs that weapon's Favoured Weapon first."""
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"], cp=200),
        skill("Chosen Weapon", detail=SWORD),
        skill("Favoured Weapon", detail=AXE),
        skill("Chosen Weapon", detail=AXE),
    )
    assert all_checks(replay, 1) == [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert all_checks(replay, 3) == []


def test_stated_prerequisites_add_to_the_row(replayer: Replayer) -> None:
    """Fire Ball 2 starts its row, but its description needs Fire Dart 10."""
    mage = Created(race="Elf", classes=["Mage"], cp=500)
    darts = [casting("Fire", f"Fire Dart {n}") for n in (2, 4, 6, 8, 10)]
    early = play(replayer, mage, casting("Fire", "Fire Ball 2"))
    blocks = [f for f in early.results[1].findings if f.check == "prerequisite"]
    assert [f.message for f in blocks] == ["needs Fire Dart 10 first"]
    later = play(replayer, mage, *darts, casting("Fire", "Fire Ball 2"))
    assert not [f for f in later.results[6].findings if f.check == "prerequisite"]


def test_skill_prerequisites_of_castings(replayer: Replayer) -> None:
    """Healers' Triage needs the Discern Wounds skill."""
    healer = Created(
        race="Human",
        classes=["Priest"],
        path="Life",
        joins=GuildJoining(guild="Healers"),
    )
    triage = Buy(
        purchase=CastingPurchase(
            casting_list="Healers (Triage)", entry="Triage 1", order_list="Life"
        )
    )
    without = play(replayer, healer, triage)
    assert (CharacterCheck.PREREQUISITE, Severity.BLOCK) in all_checks(without, 1)
    discern = free("Discern Wounds")
    with_skill = play(replayer, healer, discern, triage)
    assert (CharacterCheck.PREREQUISITE, Severity.BLOCK) not in all_checks(
        with_skill, 2
    )
