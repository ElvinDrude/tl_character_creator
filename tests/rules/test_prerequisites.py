"""Prerequisites stated in casting descriptions."""

import pytest

from tl_character_creator.rules import DataSet
from tl_character_creator.rules.prerequisites import (
    CastingRequirement,
    SkillRequirement,
    stated_prerequisites,
)


def needs(data: DataSet, casting_list: str, entry: str) -> list[object]:
    """What an entry's description says it needs."""
    return list(stated_prerequisites(data, data.casting_list(casting_list), entry))


def test_every_stated_prerequisite_resolves(data: DataSet) -> None:
    """A changed or new description that can't be matched fails here (and so in
    `/update-rules`)."""
    count = 0
    for casting_list in data.castings:
        for line in casting_list.lines:
            for entry in line.entries:
                count += bool(stated_prerequisites(data, casting_list, entry.name))

    assert count > 250


@pytest.mark.parametrize(
    ("casting_list", "entry", "expected"),
    [
        ("Fire", "Fire Ball 4", [("Fire", "Fire Dart 12")]),  # <n + 8>
        ("Earth", "Mass Grip", [("Earth", "Grip (R)")]),  # <Strength>, single
        ("Earth", "Mass Double Grip", [("Earth", "Double Grip (R)")]),
        ("Earth", "Metal Immunity (S)", [("Earth", "Iron Skin 14")]),  # (S)/(T) -> A/B
        ("Earth", "Metal Immunity (T)", [("Earth", "Iron Skin 20")]),
        ("Chaos", "Fracture", [("Chaos", "Shrivel (R)"), ("Chaos", "Shatter (R)")]),
        ("Death", "Permanent Enervate", [("Death", "Drain Life 68")]),
        ("Tree", "Tree Heal (T) 5", [("Tree", "Tree Heal (S) 5")]),  # "X requires Y"
        ("Tree", "Tree Heal (S) 5", []),
        ("Tree", "Wood Immunity (T)", [("Tree", "Bark Skin 20")]),  # "Barkskin 20"
        ("Light", "Mass Disguise Proficiency", [("Light", "Disguise Proficiency")]),
        ("Necromancy", "Mass Animate Undead 2", [("Necromancy", "Animate Dead 2")]),
        ("Healers (Life)", "Incubate", [("Life", "Heal Life 32")]),  # another list
    ],
)
def test_resolved_prerequisites(
    data: DataSet, casting_list: str, entry: str, expected: list[tuple[str, str]]
) -> None:
    """Prerequisites in each description's wording resolve to castings, on its own list
    or another (e.g. Fire Ball 4 needs Fire Dart 12, from "<n + 8>")."""
    assert needs(data, casting_list, entry) == [
        CastingRequirement(*e) for e in expected
    ]


def test_skill_prerequisites(data: DataSet) -> None:
    """A stated prerequisite can be a skill (e.g. Triage 1 needs Discern Wounds, Healers
    page 704)."""
    assert needs(data, "Healers (Triage)", "Triage 1") == [
        SkillRequirement("Discern Wounds")
    ]
