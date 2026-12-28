"""The skills, classes, categories and chains the code refers to by name exist in the
rules, so a rules change that renames one is noticed here rather than as a silently
missed check."""

from typing import get_args

from tl_character_creator.rules import Curation, DataSet
from tl_character_creator.rules.castings import UNDEAD_SERVANT
from tl_character_creator.rules.companions import ONE_SCHOOL_CLASS
from tl_character_creator.rules.equipment import ShieldSize
from tl_character_creator.rules.favour import (
    ARCANE_CLASSES,
    TUITION_CATEGORIES,
    TUITION_CLASSES,
)
from tl_character_creator.rules.guilds import DEFENDERS
from tl_character_creator.rules.names import (
    chain_name,
    skill_base_name,
)
from tl_character_creator.rules.skill_names import (
    FAVOURED_ROWS,
    MasteryStep,
    SkillChain,
    SkillName,
    chain_step,
)
from tl_character_creator.rules.stats import THRESHOLD_SKILLS, ThresholdStat
from tl_character_creator.rules.weapons import ARMOUR_CHAINS, WEAPON_CHAINS


def test_every_named_skill_is_in_every_race_table(data: DataSet) -> None:
    """Each `SkillName`, and each step of each `SkillChain`, is a row of every race
    table."""
    for race in data.races:
        rows = {skill_base_name(r.skill) for r in race.skills}
        missing = [name for name in SkillName if name not in rows]
        missing += [
            chain_step(chain, step)
            for chain in SkillChain
            for step in MasteryStep
            if chain_step(chain, step) not in rows
        ]
        assert missing == [], race.name


def test_every_named_class_and_category_is_in_the_race_tables(data: DataSet) -> None:
    """The tuition classes and categories (Kingdom Favour) and the one-school class
    (a Witch Doctor, who calls a Fetch) are in the race tables."""
    classes = {name for race in data.races for name in race.classes}
    categories = {row.category for race in data.races for row in race.skills}
    named = [*TUITION_CLASSES.values(), *ARCANE_CLASSES.values(), ONE_SCHOOL_CLASS]
    assert [name for name in named if name not in classes] == []
    wanted = [c for kinds in TUITION_CATEGORIES.values() for c in kinds]
    assert [c for c in wanted if c not in categories] == []
    assert data.companion(ONE_SCHOOL_CLASS) is not None


def test_the_undead_servant_chain_is_a_death_miracle(data: DataSet) -> None:
    """Summon Undead Servant (learnt again for each servant) is a Death chain."""
    death = data.casting_list("Death")
    chains = {chain_name(e.name) for line in death.lines for e in line.entries}
    assert UNDEAD_SERVANT in chains


def test_every_threshold_stat_has_its_skill() -> None:
    """`THRESHOLD_SKILLS` lists every `ThresholdStat` (its skills are `SkillName`s, so
    the race-table check above covers them)."""
    assert tuple(THRESHOLD_SKILLS) == get_args(ThresholdStat)


def test_skill_groups_agree_with_the_code(curation: Curation) -> None:
    """The curated skill groups that name a whole family (every weapon, armour or
    shield chain, the basic weapon extras, Weapon Adept) list what the code's enums
    do, so a rename on either side is noticed."""
    groups = curation.skill_groups
    weapons = {c for c in WEAPON_CHAINS.values() if c is not None}
    assert set(groups.groups["weapons"]) == weapons
    assert groups.groups["armour"] == list(ARMOUR_CHAINS)
    assert groups.groups["shields"] == [size.chain for size in ShieldSize]
    extras = [SkillName.SUBDUE_PROFICIENCY, *FAVOURED_ROWS]
    assert groups.basic_weapon_extras == extras
    assert groups.weapon_adept == SkillName.WEAPON_ADEPT


def test_each_mastery_step_has_its_own_short_label() -> None:
    """The short labels (a ladder's buttons) are distinct and in step order."""
    shorts = [step.short for step in MasteryStep]
    assert shorts == ["Prof", "Spec", "Exp", "Mastery", "Adv", "Legend"]


def test_the_defenders_group_is_in_the_data(data: DataSet) -> None:
    """The Defender branches' group the GUI names them by exists, with branches."""
    assert any(guild.group == DEFENDERS for guild in data.guilds)
