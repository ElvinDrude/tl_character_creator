import pytest
from pydantic import BaseModel

from tl_character_creator.rules.formulas import (
    AsSkill,
    Flat,
    Formula,
    Free,
    NotAvailable,
    PerLevel,
    PlusLevel,
    PrinciplesTimesPlusLevel,
    TimesLevelPlus,
    Variable,
    parse_formula,
)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("9", Flat(cost=9)),
        (9, Flat(cost=9)),
        ("free", Free()),
        ("9 x level", PerLevel(n=9)),
        ("12 + l", PlusLevel(n=12)),
        ("9 x (l + 1)", TimesLevelPlus(n=9, k=1)),
        ("p x (24 + l)", PrinciplesTimesPlusLevel(n=24)),
        ("p x ( 8 + l)", PrinciplesTimesPlusLevel(n=8)),  # spacing as on the site
        ("As Weapon Specialisation", AsSkill(skill="Weapon Specialisation")),
        ("As Advanced Weapon Mastery", AsSkill(skill="Advanced Weapon Mastery")),
        ("Variable", Variable()),
        ("-", NotAvailable()),
    ],
)
def test_parse(text: str | int, expected: object) -> None:
    assert parse_formula(text) == expected


@pytest.mark.parametrize(
    "text", ["9 x level", "12 + l", "9 x (l + 1)", "p x (24 + l)", "free"]
)
def test_str_round_trips(text: str) -> None:
    assert str(parse_formula(text)) == text


def test_yes_is_not_a_cost() -> None:
    # YAML reads "yes" as True, and bool is a subclass of int.
    with pytest.raises(ValueError, match="cannot parse"):
        parse_formula(True)


def test_unrecognised_text_is_an_error() -> None:
    with pytest.raises(ValueError, match="unrecognised"):
        parse_formula("10 per fortnight")


@pytest.mark.parametrize(
    "text, level, principles, cost",
    [
        ("9", 0, None, 9),
        ("free", 0, None, 0),
        # Human Warrior Dexterity 9 x level: level 3 costs 27
        # (Characters page example: 9, 18, 27 …)
        ("9 x level", 3, None, 27),
        # Elf Mage Create Talisman 2 + l
        ("2 + l", 8, None, 10),
        # Magic page example: Winterlight (Elf Mage) Learn Spell 2 x (l + 1),
        # level 0 costs 2
        ("2 x (l + 1)", 0, None, 2),
        # Religion page example: Human Priest Learn Miracle 2 x (l + 1)
        # at effective level 1 costs 4
        ("2 x (l + 1)", 1, None, 4),
        ("p x (8 + l)", 2, 3, 30),
    ],
)
def test_step_cost(text: str, level: int, principles: int | None, cost: int) -> None:
    assert parse_formula(text).step_cost(level, principles) == cost


def test_principles_formula_needs_p() -> None:
    with pytest.raises(ValueError, match="principles"):
        parse_formula("p x (8 + l)").step_cost(1)


@pytest.mark.parametrize("text", ["As Weapon Expertise", "Variable", "-"])
def test_engine_resolved_formulas_have_no_direct_cost(text: str) -> None:
    with pytest.raises(NotImplementedError):
        parse_formula(text).step_cost(0)


class _Holder(BaseModel):
    cost: Formula


def test_formula_field_serialises_back_to_table_text() -> None:
    assert _Holder.model_validate({"cost": "6 x (l + 1)"}).model_dump() == {
        "cost": "6 x (l + 1)"
    }
    assert _Holder.model_validate({"cost": 12}).model_dump() == {"cost": 12}
