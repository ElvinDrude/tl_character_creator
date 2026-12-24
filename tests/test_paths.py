"""Paths and school groups read from their grids (Religion and Magic pages)."""

import pytest

from tl_character_creator.rules.paths import (
    PRINCIPLES,
    group_schools,
    learnt_together,
    opposite_school,
    principles,
)


def test_the_four_principles() -> None:
    assert sorted(PRINCIPLES) == ["Chaos", "Death", "Life", "Order"]


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("Order", {"Order"}),
        ("Chaos", {"Chaos"}),
        ("Life", {"Life"}),
        ("Death", {"Death"}),
        ("Justice", {"Life", "Order"}),  # "a Goddess of Justice ... Life and Order"
        ("Freedom", {"Life", "Chaos"}),
        ("Might", {"Order", "Death"}),
        ("Anarchy", {"Chaos", "Death"}),
        ("Balance", {"Life", "Order", "Chaos", "Death"}),
        ("Tree", {"Tree"}),  # a Sect counts as one Principle
    ],
)
def test_path_principles(path: str, expected: set[str]) -> None:
    assert set(principles(path)) == expected


@pytest.mark.parametrize(
    ("school", "opposite"),
    [
        ("Air", "Earth"),
        ("Earth", "Air"),
        ("Fire", "Water"),
        ("Water", "Fire"),
        ("Light", "Dark"),
        ("Dark", "Light"),
        ("General", None),
    ],
)
def test_opposite_schools(school: str, opposite: str | None) -> None:
    assert opposite_school(school) == opposite


@pytest.mark.parametrize(
    ("school", "together"),
    [
        ("Fire", ("Air", "Earth")),  # Winterlight: Earth & Air next
        ("Air", ("Fire", "Water")),
        ("Water", ("Air", "Earth")),
        ("Earth", ("Fire", "Water")),
        ("Light", ()),  # the Luminosity Group has no neighbours to learn
        ("General", ()),
    ],
)
def test_schools_learnt_together(school: str, together: tuple[str, ...]) -> None:
    assert learnt_together(school) == together


def test_school_groups() -> None:
    assert group_schools("Fire") == {"Air", "Earth", "Fire", "Water"}
    assert group_schools("Dark") == {"Dark", "Light"}
    assert group_schools("General") == frozenset()
