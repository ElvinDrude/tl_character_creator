"""The effect vocabulary: factors, scales, selectors and the effect union."""

from fractions import Fraction

import pytest
from pydantic import TypeAdapter, ValidationError

from tl_character_creator.rules.effects import (
    Choice,
    CostMultiplier,
    Effect,
    EffectType,
    FreeSkill,
    Scale,
    SkillSelector,
    StepSet,
    amount_value,
)

EFFECT = TypeAdapter(Effect)


def test_factor_is_written_as_a_fraction() -> None:
    effect = EFFECT.validate_python(
        {"type": "cost_multiplier", "factor": "2/3", "skills": {"group": "shields"}}
    )
    assert isinstance(effect, CostMultiplier)
    assert effect.factor == Fraction(2, 3)
    assert EFFECT.dump_python(effect, mode="json")["factor"] == "2/3"


def test_yes_is_not_a_factor() -> None:
    # YAML reads "yes" as True, and bool is a subclass of int.
    with pytest.raises(ValidationError, match="cannot read a factor"):
        EFFECT.validate_python(
            {"type": "cost_multiplier", "factor": True, "skills": {"names": ["x"]}}
        )


def test_factor_must_be_positive() -> None:
    with pytest.raises(ValidationError, match="positive"):
        EFFECT.validate_python(
            {"type": "cost_multiplier", "factor": "0", "skills": {"names": ["x"]}}
        )


@pytest.mark.parametrize(
    "scale, guild_rank, value",
    [
        # "Guild Rank/10"
        ({"per": "guild_rank", "every": 10}, 29, 2),
        # "Guild Rank/5 (rounded up)" (Temple of Order armour)
        ({"per": "guild_rank", "every": 5, "round": "up"}, 11, 3),
        # "equal to their Guild Rank" (Circle Mana)
        ({"per": "guild_rank", "every": 1}, 37, 37),
        # Tree Charm: 1 at Guild Rank 20, +1 every 10 Guild Ranks; nothing before 20
        ({"per": "guild_rank", "start": 20, "every": 10, "initial": 1}, 19, 0),
        ({"per": "guild_rank", "start": 20, "every": 10, "initial": 1}, 20, 1),
        ({"per": "guild_rank", "start": 20, "every": 10, "initial": 1}, 30, 2),
        # Gladiator Points: one for every 3 Guild Ranks
        ({"per": "guild_rank", "every": 3}, 8, 2),
        # Paladin dedication: level 0 at Guild Rank 5, +1 per 10, at most 10
        ({"per": "guild_rank", "start": 5, "every": 10, "maximum": 10}, 4, 0),
        ({"per": "guild_rank", "start": 5, "every": 10, "maximum": 10}, 25, 2),
        ({"per": "guild_rank", "start": 5, "every": 10, "maximum": 10}, 200, 10),
    ],
)
def test_scale(scale: dict[str, object], guild_rank: int, value: int) -> None:
    assert Scale.model_validate(scale).value(guild_rank=guild_rank, rank=0) == value


def test_scale_by_character_rank() -> None:
    # Berserk Rage: uses per day = Rank / 5
    rage = Scale.model_validate({"per": "rank", "every": 5})
    assert rage.value(guild_rank=0, rank=43) == 8


def test_amount_value_accepts_numbers_and_scales() -> None:
    assert amount_value(5, guild_rank=10, rank=10) == 5
    assert amount_value(Scale.model_validate({"per": "guild_rank"}), 10, 0) == 10


def test_skill_selector_shorthand_and_steps() -> None:
    selector = SkillSelector.model_validate({"group": "armour", "steps": "basic"})
    assert selector.group == ["armour"]
    assert selector.steps is StepSet.BASIC
    listed = SkillSelector.model_validate({"chain": "Dagger", "steps": ["Proficiency"]})
    assert listed.steps == ["Proficiency"]


def test_empty_selector_is_rejected() -> None:
    with pytest.raises(ValidationError, match="needs names, category, group or chain"):
        SkillSelector.model_validate({"up_to": "Mastery"})


def test_effect_needs_a_target() -> None:
    with pytest.raises(ValidationError, match="needs skills or castings"):
        EFFECT.validate_python({"type": "cost_multiplier", "factor": "1/2"})


def test_free_skill_needs_skills_or_a_choice() -> None:
    with pytest.raises(ValidationError, match="exactly one of skills and choose"):
        EFFECT.validate_python({"type": "free_skill"})

    granted = EFFECT.validate_python(
        {"type": "free_skill", "choose": {"count": 2, "skills": {"group": "armour"}}}
    )
    assert isinstance(granted, FreeSkill)


def test_choice_holds_nested_effects() -> None:
    choice = EFFECT.validate_python(
        {
            "type": "choice",
            "id": "pathfinder_weapon_chain",
            "made": "on_joining",
            "options": [
                {
                    "label": label,
                    "effects": [
                        {
                            "type": "cost_multiplier",
                            "factor": "1/2",
                            "skills": {"chain": label, "steps": "basic"},
                        }
                    ],
                }
                for label in ["Dagger", "1H Weapon", "Throwing"]
            ],
        }
    )
    assert isinstance(choice, Choice)
    assert choice.type is EffectType.CHOICE
    assert [o.label for o in choice.options] == ["Dagger", "1H Weapon", "Throwing"]


def test_unknown_effect_type_is_rejected() -> None:
    with pytest.raises(ValidationError):
        EFFECT.validate_python({"type": "teleport"})
