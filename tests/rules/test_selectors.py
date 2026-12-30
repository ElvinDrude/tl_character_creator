"""Resolving skill and casting selectors against the bundled data."""

import pytest

from tl_character_creator.rules import (
    CastingSelector,
    Curation,
    DataSet,
    Race,
    SkillSelector,
    resolve_castings,
    resolve_skills,
)


@pytest.fixture(scope="module")
def human(data: DataSet) -> Race:
    """The Human race, whose table the selectors resolve against."""
    return data.race("Human")


def skills(selector: dict[str, object], human: Race, curation: Curation) -> list[str]:
    """Resolve a selector given as plain data."""
    return resolve_skills(
        SkillSelector.model_validate(selector), human, curation.skill_groups
    )


def test_names_accept_the_per_level_suffix_or_not(
    human: Race, curation: Curation
) -> None:
    """A skill named without its "(per level)" suffix still resolves (e.g.
    Toughness)."""
    assert skills({"names": ["Toughness"]}, human, curation) == [
        "Toughness (per level)"
    ]


def test_chain_with_cap(human: Race, curation: Curation) -> None:
    """A chain with `up_to` stops at that step (e.g. Recognise Tracks to Expertise)."""
    assert skills(
        {"chain": "Recognise Tracks", "up_to": "Expertise"}, human, curation
    ) == [
        "Recognise Tracks Proficiency",
        "Recognise Tracks Specialisation",
        "Recognise Tracks Expertise",
    ]


def test_basic_and_all_weapon_steps(human: Race, curation: Curation) -> None:
    """The basic steps are Proficiency to Advanced Mastery, Subdue and Favoured/Chosen
    Weapon (Pathfinders, 518); all steps add Weapon Adept (Gladiators, 517); Throwing
    isn't a melee weapon."""
    basic = skills(
        {"chain": "Dagger", "steps": "basic", "up_to": "Advanced Mastery"},
        human,
        curation,
    )
    # Pathfinders: "Proficiency...Advanced Mastery, Subdue and Favoured/Chosen Weapon"
    assert "Dagger Legendary Mastery" not in basic
    assert {"Subdue Proficiency", "Favoured Weapon", "Chosen Weapon"} <= set(basic)
    assert "Weapon Adept (per level)" not in basic
    every = skills({"group": "melee_weapons", "steps": "all"}, human, curation)
    assert "Weapon Adept (per level)" in every  # Gladiators: "including ... Adepts"
    assert "Throwing Proficiency" not in every  # Throwing is missile (user)


def test_group_with_include(human: Race, curation: Curation) -> None:
    """The armour group is the five armour chains' six steps, plus any included skills
    (e.g. Combination); never Manoeuvre in Armour or Armour Adept."""
    armour = skills(
        {"group": "armour", "include": ["Combination", "Enhanced Combination"]},
        human,
        curation,
    )
    assert len(armour) == 5 * 6 + 2  # five armour chains of six steps, plus two
    assert "Manoeuvre in Armour (per level)" not in armour  # never armour (user)
    assert "Armour Adept (per level)" not in armour


def test_single_steps(human: Race, curation: Curation) -> None:
    """A list of steps picks only those steps from each chain in a group (e.g. the light
    armour Proficiencies)."""
    assert skills(
        {"group": "light_armour", "steps": ["Proficiency"]}, human, curation
    ) == ["Furs/Leather Proficiency", "Reinforced Leather Proficiency"]


def test_category_and_exclude(human: Race, curation: Curation) -> None:
    """A category selects its skills less any excluded (e.g. Medical without Bind
    Wounds)."""
    medical = skills(
        {"category": "Medical", "exclude": ["Bind Wounds"]}, human, curation
    )
    assert "Discern Wounds" in medical
    assert "Bind Wounds" not in medical


@pytest.mark.parametrize(
    "selector, message",
    [
        ({"names": ["Teleport"]}, "unknown skill 'Teleport'"),
        ({"chain": "Lance"}, "unknown skill chain 'Lance'"),
        ({"group": "polearms"}, "unknown skill group 'polearms'"),
        ({"category": "Cooking"}, "unknown skill category 'Cooking'"),
        ({"chain": "Dagger", "up_to": "Grand Mastery"}, "up_to"),  # on loading
    ],
)
def test_unknown_names_are_errors(
    selector: dict[str, object], message: str, human: Race, curation: Curation
) -> None:
    """An unknown skill, chain, group, category or `up_to` step is an error."""
    with pytest.raises(ValueError, match=message):
        skills(selector, human, curation)


def test_castings_by_list_and_chain(data: DataSet) -> None:
    """Castings are selected by list (e.g. the 144 Order entries, and those of the
    guild lists extending Order, as the cost engine matches them: they were left
    out) or by chain (e.g. Detect Undead)."""
    order = resolve_castings(
        CastingSelector.model_validate({"lists": ["Order"]}), data.castings
    )
    assert len([pair for pair in order if pair[0] == "Order"]) == 144
    extending = {c.name for c in data.castings if "Order" in c.extends}
    assert extending
    assert {list_name for list_name, _ in order} == {"Order", *extending}
    detect = resolve_castings(
        CastingSelector.model_validate({"chains": ["Detect Undead"]}), data.castings
    )
    assert detect and all(entry.startswith("Detect Undead") for _, entry in detect)


def test_unknown_casting_names_are_errors(data: DataSet) -> None:
    """An unknown casting list or chain is an error."""
    with pytest.raises(ValueError, match="unknown casting list 'Nope'"):
        resolve_castings(CastingSelector(lists=["Nope"]), data.castings)

    with pytest.raises(ValueError, match="unknown casting chain 'Nope Dart'"):
        resolve_castings(CastingSelector(chains=["Nope Dart"]), data.castings)


def test_chains_within_lists_and_by_kind(data: DataSet) -> None:
    """A chain is found on every list that has it (e.g. Mend in Earth, Order and
    Seasonal), narrowed by list or by casting kind."""
    # The Mend chains are in Earth (spells) and in Order and Seasonal (miracles).
    everywhere = resolve_castings(CastingSelector(chains=["Mend"]), data.castings)
    in_order = resolve_castings(
        CastingSelector(lists=["Order"], chains=["Mend"]), data.castings
    )
    spells = resolve_castings(
        CastingSelector.model_validate({"chains": ["Mend"], "casting_kind": "spell"}),
        data.castings,
    )
    assert {lst for lst, _ in everywhere} == {"Earth", "Order", "Seasonal"}
    assert {lst for lst, _ in in_order} == {"Order"}
    assert {lst for lst, _ in spells} == {"Earth"}
    assert ("Earth", "Mend (T)") in spells


def test_bounty_hunter_disable_chains_cover_every_list(data: DataSet) -> None:
    """The Bounty Hunters' disabling chains (486) are found on every list that has them,
    and "Freeze with Fear" isn't taken for Freeze."""
    selector = CastingSelector(
        chains=["Grip", "Coma", "Freeze", "Trip", "Sleep", "Halt", "Weakness"]
    )
    found = resolve_castings(selector, data.castings)
    lists = {list_name for list_name, _ in found}
    assert {"Earth", "Water", "Air", "Order", "Tree", "Chaos"} <= lists
    assert ("Water", "Freeze (T)") in found
    # "Freeze with Fear" is a different chain.
    assert not [name for _, name in found if "Fear" in name]
