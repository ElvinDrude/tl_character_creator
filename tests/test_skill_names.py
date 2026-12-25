"""The skills the code refers to by name exist in the rules, so a rules change that
renames one is noticed here rather than as a silently missed check."""

from tl_character_creator.rules import load_dataset
from tl_character_creator.rules.names import skill_base_name
from tl_character_creator.rules.skill_names import (
    MasteryStep,
    SkillChain,
    SkillName,
    chain_step,
)


def test_every_named_skill_is_in_every_race_table() -> None:
    """Each `SkillName`, and each step of each `SkillChain`, is a row of every race
    table."""
    for race in load_dataset().races:
        rows = {skill_base_name(r.skill) for r in race.skills}
        missing = [name for name in SkillName if name not in rows]
        missing += [
            chain_step(chain, step)
            for chain in SkillChain
            for step in MasteryStep
            if chain_step(chain, step) not in rows
        ]
        assert missing == [], race.name
