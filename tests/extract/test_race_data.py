"""Checks on the bundled race data, against values read by hand from the rules pages."""

from pathlib import Path

from tl_character_creator.rules import (
    DataSet,
    Restriction,
    RestrictionKind,
    StatBlock,
)
from tl_character_creator.rules.formulas import AsSkill, Flat, TimesLevelPlus

RULES_DIR = Path(__file__).parents[2] / "rules"


def test_all_races_present(data: DataSet) -> None:
    """All seven races, Kingdom and OutKingdom, in order."""
    assert [r.name for r in data.races] == [
        "Human",
        "Elf",
        "Half-Elf",
        "Half-Orc",
        "Half-Ogre",
        "Amazon",
        "Barbarian",
    ]


def test_half_ogre_stats(data: DataSet) -> None:
    """35: the Half-Ogre death threshold, and Life, Mana and Standing start and
    threshold."""
    # Characters page, Half-Ogre table.
    ogre = data.race("Half-Ogre")
    assert ogre.death_threshold == 7
    assert ogre.life == StatBlock(start=42, threshold=57)
    assert ogre.mana == StatBlock(start=0, threshold=20)
    assert ogre.standing == StatBlock(start=2, threshold=60)


def test_classes_and_multiclassing(data: DataSet) -> None:
    """Each race's classes (the site's "Beserker" spelt Berserker); Humans can
    multiclass, Amazons and Barbarians can't."""
    assert data.race("Human").classes == ["Warrior", "Priest", "Scout", "Mage"]
    assert data.race("Human").can_multiclass
    assert data.race("Amazon").classes == ["Battlestrider", "Wildshaper", "Outrider"]
    # Spelt "Beserker" on the site; corrected on extraction.
    assert data.race("Barbarian").classes == ["Berserker", "Witch Doctor", "Shaman"]
    assert not data.race("Amazon").can_multiclass
    assert not data.race("Barbarian").can_multiclass


def test_human_costs(data: DataSet) -> None:
    """532: Human skill costs as formulas: flat, times level plus, or as another
    skill."""
    human = data.race("Human")
    assert human.skill("1H Weapon Proficiency").costs["Warrior"] == Flat(cost=3)
    assert human.skill("Learn Spell").costs["Mage"] == TimesLevelPlus(n=3, k=1)
    assert human.skill("Subdue Proficiency").costs["Scout"] == AsSkill(
        skill="Weapon Specialisation"
    )


def test_restrictions(data: DataSet) -> None:
    """532: restrictions from the cost table, level-gated ones (e.g. Learn Spell
    from level 5), and Create Trap from level 4, or 5 for OutKingdom races."""
    human = data.race("Human")
    assert human.skill("1H Weapon Advanced Mastery").restrictions == [
        Restriction(kind=RestrictionKind.RESTRICTED)
    ]
    assert human.skill("1H Weapon Legendary Mastery").restrictions == [
        Restriction(kind=RestrictionKind.REQUEST)
    ]
    # Level-gated: the note row "l = spell level, Level 5+" (red).
    learn_spell = human.skill("Learn Spell")
    assert learn_spell.restrictions == [
        Restriction(kind=RestrictionKind.REQUEST, from_level=5)
    ]
    assert learn_spell.note == "l = spell level"
    # Create Trap: Level 4+ for Kingdom races, Level 5+ for OutKingdom (as on the site).
    assert human.skill("Create Trap").restrictions == [
        Restriction(kind=RestrictionKind.REQUEST, from_level=4)
    ]
    assert data.race("Amazon").skill("Create Trap").restrictions == [
        Restriction(kind=RestrictionKind.REQUEST, from_level=5)
    ]


def test_every_race_has_the_same_skill_list(data: DataSet) -> None:
    """Every race's cost table lists the same skills in the same order."""
    expected = [s.skill for s in data.race("Human").skills]
    for race in data.races:
        assert [s.skill for s in race.skills] == expected, race.name


def test_outkingdom_rune_skills_keep_their_site_names(data: DataSet) -> None:
    """OutKingdom Read/Write Runes and Read/Write Temple Runes are the School and Path
    Runes skills, keeping the site names."""
    # Same skills under OutKingdom names (confirmed by the user).
    amazon = data.race("Amazon")
    assert amazon.skill("Read/Write School Runes").site_name == "Read/Write Runes"
    assert amazon.skill("Read/Write Path Runes").site_name == "Read/Write Temple Runes"
    assert data.race("Human").skill("Read/Write School Runes").site_name is None


def test_bundled_data_matches_the_rules_snapshot(data: DataSet) -> None:
    """Fails if rules/ was refreshed without regenerating the data.

    Fix with: python -m tl_character_creator.extract
    """
    from tl_character_creator.extract.dataset import extract_dataset

    assert extract_dataset(RULES_DIR) == data
