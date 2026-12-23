"""The curated effects overlay: bundled pilot, and the stale / uncurated checks."""

from fractions import Fraction

import pytest

from tl_character_creator.rules import (
    CuratedItem,
    Curation,
    DataSet,
    GuildCuration,
    check_curation,
    load_curation,
    load_dataset,
)
from tl_character_creator.rules.effects import (
    BonusCp,
    ChoiceRequirement,
    CostMultiplier,
    ForbidSkills,
    Title,
    TitleStep,
)

PILOT_GUILDS = ["Guards", "Gladiators"]


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def curation() -> Curation:
    return load_curation()


def guild_curation(curation: Curation, name: str) -> GuildCuration:
    """The curated effects of one guild."""
    return next(g for g in curation.guilds if g.guild == name)


def test_bundled_overlay_has_nothing_stale_or_invalid(
    data: DataSet, curation: Curation
) -> None:
    report = check_curation(data, curation)
    assert report.stale == []
    assert report.invalid == []


def test_pilot_is_fully_curated(data: DataSet, curation: Curation) -> None:
    uncurated = check_curation(data, curation).uncurated
    for name in [*PILOT_GUILDS, "Defenders"]:
        assert [line for line in uncurated if line.startswith(name)] == []
    assert "Towers: not curated" in uncurated  # not done yet


def test_guards_effects(curation: Curation) -> None:
    guards = guild_curation(curation, "Guards")
    armour = guards.bonuses[2].effects[0]
    assert isinstance(armour, CostMultiplier)
    assert armour.factor == Fraction(1, 2)
    assert armour.skills is not None and armour.skills.group == ["armour"]
    title = guards.bonuses[0].effects[0]
    assert isinstance(title, Title) and title.from_group_ranks


def test_gladiators_effects(curation: Curation) -> None:
    gladiators = guild_curation(curation, "Gladiators")
    title = gladiators.bonuses[0].effects[0]
    assert isinstance(title, Title)
    # Site says "Rank 15"; the user ruled it means Guild Rank.
    assert title.titles[1] == TitleStep(title="Champion", from_guild_rank=16)
    banned = gladiators.requirements[1].effects[0]
    assert isinstance(banned, ForbidSkills)


def test_defender_rank_bonus_cp(curation: Curation) -> None:
    defenders = next(g for g in curation.groups if g.group == "Defenders")
    cp = [
        e.amount
        for items in defenders.ranks.values()
        for item in items
        for e in item.effects
        if isinstance(e, BonusCp)
    ]
    assert cp == [5, 10, 15, 20, 25, 35, 50]


def _with_guards_bonuses(curation: Curation, bonuses: list[CuratedItem]) -> Curation:
    """A copy of the overlay with the Guards' curated bonuses replaced."""
    guilds = [
        g.model_copy(update={"bonuses": bonuses}) if g.guild == "Guards" else g
        for g in curation.guilds
    ]
    return curation.model_copy(update={"guilds": guilds})


def test_changed_site_text_is_stale(data: DataSet, curation: Curation) -> None:
    guards = guild_curation(curation, "Guards")
    edited = guards.bonuses[3].model_copy(
        update={"text": "They can learn Shield skills at half cost."}
    )
    report = check_curation(
        data, _with_guards_bonuses(curation, [*guards.bonuses[:3], edited])
    )
    assert report.stale == [
        "Guards / bonuses: 'They can learn Shield skills at half cost.'"
    ]
    # ... and the real site text is now uncurated, as is the dropped last bonus.
    assert any("two-thirds cost" in line for line in report.uncurated)
    assert any("Toughness" in line for line in report.uncurated)


def test_unknown_names_in_effects_are_invalid(
    data: DataSet, curation: Curation
) -> None:
    guards = guild_curation(curation, "Guards")
    broken = guards.bonuses[3].model_copy(
        update={
            "effects": [
                CostMultiplier.model_validate(
                    {"factor": "2/3", "skills": {"group": "bucklers"}}
                )
            ]
        }
    )
    report = check_curation(
        data,
        _with_guards_bonuses(
            curation, [*guards.bonuses[:3], broken, *guards.bonuses[4:]]
        ),
    )
    assert report.invalid == [
        "Guards / bonuses: 'They can learn Shield skills at two-thirds cost.': "
        "unknown skill group 'bucklers'"
    ]


def test_duplicate_curation_is_invalid(data: DataSet, curation: Curation) -> None:
    guards = guild_curation(curation, "Guards")
    report = check_curation(
        data, _with_guards_bonuses(curation, [*guards.bonuses, guards.bonuses[0]])
    )
    assert any("curated twice" in line for line in report.invalid)


def test_unknown_guild_is_stale(data: DataSet, curation: Curation) -> None:
    ghost = GuildCuration(guild="Ghost Guild")
    report = check_curation(
        data, curation.model_copy(update={"guilds": [*curation.guilds, ghost]})
    )
    assert "no guild 'Ghost Guild'" in report.stale


def test_officer_abilities_depend_on_the_declared_choice(curation: Curation) -> None:
    defenders = next(g for g in curation.groups if g.group == "Defenders")
    assert [c.id for c in defenders.choices] == ["defender_officer_style"]
    assert [o.label for o in defenders.choices[0].options] == [
        "Inspire",
        "Self Preservation",
    ]
    inspire = defenders.ranks["Lieutenant"][1].effects[0]
    assert inspire.requires_choice is not None
    assert inspire.requires_choice.option == "Inspire"


def _with_lieutenant_effect(curation: Curation, requires: dict[str, str]) -> Curation:
    """A copy of the overlay where the Lieutenant's Inspire needs another choice."""
    defenders = next(g for g in curation.groups if g.group == "Defenders")
    item = defenders.ranks["Lieutenant"][1]
    effect = item.effects[0].model_copy(
        update={"requires_choice": ChoiceRequirement.model_validate(requires)}
    )
    ranks = {
        **defenders.ranks,
        "Lieutenant": [
            defenders.ranks["Lieutenant"][0],
            item.model_copy(update={"effects": [effect]}),
            defenders.ranks["Lieutenant"][2],
        ],
    }
    groups = [
        g.model_copy(update={"ranks": ranks}) if g.group == "Defenders" else g
        for g in curation.groups
    ]
    return curation.model_copy(update={"groups": groups})


@pytest.mark.parametrize(
    "requires, message",
    [
        ({"id": "officer_hat", "option": "Inspire"}, "requires undeclared choice"),
        (
            {"id": "defender_officer_style", "option": "Bravado"},
            "has no option 'Bravado'",
        ),
    ],
)
def test_bad_choice_references_are_invalid(
    data: DataSet, curation: Curation, requires: dict[str, str], message: str
) -> None:
    report = check_curation(data, _with_lieutenant_effect(curation, requires))
    assert len(report.invalid) == 1
    assert message in report.invalid[0]
