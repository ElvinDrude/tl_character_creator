"""Skill spells in the what-if: the Spellsword's "1H Weapon <skill>", "2H Weapon
<skill>", "Throwing <skill>" and "Shield <skill>" (550) give a skill step for their
duration; the higher of it and the character's own counts. Ambidexterity changes only
off-hand damage, which isn't shown (R166)."""

from collections.abc import Sequence

import pytest

from tl_character_creator.character import (
    Buy,
    Character,
    Created,
    Event,
    GuildJoining,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.abilities import CharacterSheet
from tl_character_creator.character.inventory import Item, ShieldItem, WeaponItem
from tl_character_creator.engine import (
    CastingPurchase,
    CostEngine,
    SkillPurchase,
    WeaponDetail,
)
from tl_character_creator.rules import Curation, DataSet, load_curation
from tl_character_creator.rules.casting_effects import (
    ShieldSkill,
    WeaponSkill,
    skill_candidates,
)
from tl_character_creator.rules.equipment import ShieldSize
from tl_character_creator.rules.skill_names import MasteryStep, step_number
from tl_character_creator.rules.weapons import WeaponType


@pytest.fixture(scope="module")
def curation() -> Curation:
    """The curated guild and casting effects."""
    return load_curation()


@pytest.fixture(scope="module")
def engine(data: DataSet, curation: Curation) -> CostEngine:
    """The cost engine with the curated effects."""
    return CostEngine(data, curation)


@pytest.fixture(scope="module")
def replayer(engine: CostEngine) -> Replayer:
    """A replayer with that engine."""
    return Replayer(engine)


BLADESINGER = Created(
    race="Elf", classes=["Mage"], cp=2000, joins=GuildJoining(guild="Bladesingers")
)
STEPS = ["Proficiency", "Specialisation", "Expertise"]


def spells(chain: str, steps: int) -> list[Buy]:
    """A Spellsword skill spell's first steps ("1H Weapon Proficiency" ...)."""
    return [
        Buy(purchase=CastingPurchase(casting_list="Spellsword", entry=f"{chain} {s}"))
        for s in STEPS[:steps]
    ]


def sheet(
    replayer: Replayer, engine: CostEngine, events: Sequence[Event], *items: Item
) -> CharacterSheet:
    """The character sheet for a Bladesinger's timeline and inventory."""
    character = Character(
        name="Test", events=[BLADESINGER, *events], inventory=list(items)
    )
    return character_sheet(replayer.replay(character).state, engine)


def items(found: CharacterSheet) -> list[str]:
    """The weapons with what-if rows with castings (not the Bladesinger's Sacrifice
    alone), without the way each is used ("2H Staff")."""
    return [
        w.item.split(" (")[0]
        for w in found.weapons_with_castings
        if any(case.castings for case in w.cases)
    ]


def test_the_skill_spells_are_curated(data: DataSet, curation: Curation) -> None:
    """Every casting that may give a skill has an entry (with no effects if it
    doesn't change combat values: Ambidexterity, Recognise Smell)."""
    curated = {(lst, e.casting) for e in curation.casting_effects for lst in e.lists}
    assert [c for c in skill_candidates(data) if c not in curated] == []
    one_handed = next(e for e in curation.casting_effects if e.casting.startswith("1H"))
    [effect] = one_handed.effects
    assert isinstance(effect, WeaponSkill)
    assert WeaponType.FIST not in effect.weapon_types  # "This DOES NOT include Fist"
    assert effect.step(2) is MasteryStep.SPECIALISATION


def test_step_numbers() -> None:
    """Steps are numbered from 1 (a cast "1H Weapon Specialisation" is 2); none is 0."""
    assert MasteryStep.numbered(2) is MasteryStep.SPECIALISATION
    assert MasteryStep.LEGENDARY_MASTERY.number == 6
    assert step_number(None) == 0


def test_a_one_handed_spell_skills_a_sword(
    replayer: Replayer, engine: CostEngine
) -> None:
    """With no sword skill, a 1H Sword does 4, halved to 2; with 1H Weapon
    Specialisation cast, the character is skilled at Specialisation (4 + 2), and
    down-cast for an hour, at Proficiency (4)."""
    sword = WeaponItem(weapon="1H Sword")
    found = sheet(replayer, engine, spells("1H Weapon", 2), sword)
    [plain] = found.weapons
    assert (plain.skilled, plain.damage) == (False, 2)
    [weapon] = found.weapons_with_castings
    full, hour = weapon.cases[:2]
    assert (full.duration, full.damage.damage, full.castings) == (
        "15 minutes",
        6,
        ["1H Weapon Specialisation"],
    )
    assert full.damage.skilled
    assert "weapon Specialisation (1H Weapon Specialisation)" in [
        line.source for line in full.damage.lines
    ]
    assert (hour.duration, hour.damage.damage) == ("1 hour", 4)


def test_the_spell_doesnt_lower_the_characters_own_step(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A character with 1H Weapon Expertise gains nothing from a cast Specialisation:
    no what-if row with castings."""
    detail = WeaponDetail(type=WeaponType.ONE_HANDED_SHARP)
    own = [
        Buy(purchase=SkillPurchase(skill=f"1H Weapon {step}", detail=detail))
        for step in STEPS
    ]
    sword = WeaponItem(weapon="1H Sword")
    found = sheet(replayer, engine, [*own, *spells("1H Weapon", 2)], sword)
    assert items(found) == []


def test_each_spell_covers_its_weapon_types(
    replayer: Replayer, engine: CostEngine
) -> None:
    """2H Weapon "includes Staff"; 1H Weapon "DOES NOT include Fist"; Throwing covers
    throwing weapons only."""
    staff, fist = WeaponItem(weapon="2H Staff"), WeaponItem(weapon="Fist")
    knife = WeaponItem(weapon="Throwing Dagger")
    events = [*spells("2H Weapon", 1), *spells("1H Weapon", 1)]
    found = sheet(replayer, engine, events, staff, fist, knife)
    assert items(found) == [staff.label()]
    thrown = sheet(replayer, engine, spells("Throwing", 1), knife)
    assert items(thrown) == [knife.label()]


def test_a_shield_spell_for_the_size_chosen(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Shield <skill>: "the size of shield ... is chosen at the time of casting".
    Without the skill, a small shield can't be used; with Shield Specialisation cast
    for it, it can, breaking on 12 + 3."""
    small = ShieldItem(area=3)
    found = sheet(replayer, engine, spells("Shield", 2), small)
    [plain] = found.shields
    assert plain.problems != []
    [what_if] = found.shields_with_castings
    full = what_if.cases[0]
    assert (full.castings, full.shield.problems) == (["Shield Specialisation"], [])
    assert (full.shield.step, full.shield.breakage) == (MasteryStep.SPECIALISATION, 15)


def test_the_shield_spell_has_an_option_per_size(curation: Curation) -> None:
    """One option for each size."""
    shield = next(e for e in curation.casting_effects if e.casting == "Shield <skill>")
    effects = [e for o in shield.options for e in o.effects]
    sizes = [e.size for e in effects if isinstance(e, ShieldSkill)]
    assert sizes == [ShieldSize.SMALL, ShieldSize.LARGE] and len(effects) == 2


def test_a_cast_skill_counts_for_backstab(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Backstab needs the character "at least Proficient in the weapon you are
    wielding": "as if they had a skill level of <skill>" counts."""
    dagger = WeaponItem(weapon="1H Dagger")
    backstab = Buy(purchase=SkillPurchase(skill="Backstab Proficiency"))
    found = sheet(replayer, engine, [backstab, *spells("1H Weapon", 1)], dagger)
    [plain] = found.weapons
    assert plain.surprise.amount == 0  # no dagger skill
    [weapon] = found.weapons_with_castings
    assert weapon.cases[0].damage.surprise.amount == 3
