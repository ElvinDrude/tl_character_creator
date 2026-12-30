"""The curated effects overlay: bundled pilot, and the stale / uncurated checks."""

import shutil
from fractions import Fraction
from pathlib import Path

import pytest

from tl_character_creator.rules import (
    BUNDLED_CURATION_DIR,
    CuratedItem,
    Curation,
    DataSet,
    GuildCuration,
    check_curation,
    load_curation,
)
from tl_character_creator.rules.effects import (
    Ability,
    BonusCp,
    CastingModifier,
    Choice,
    ChoiceRequirement,
    CostMultiplier,
    DedicatedWeapon,
    ForbidSkills,
    RaceStatChange,
    Requirement,
    RequirePath,
    RequireRace,
    Restricted,
    SchoolBalance,
    SkillSelector,
    TemporarySkills,
    Title,
    TitleStep,
    TrainingAccess,
    TrainingFromGuild,
    amount_value,
)
from tl_character_creator.rules.selectors import resolve_skills
from tl_character_creator.rules.stats import Stat

CURATED_GUILDS = [
    "Guards",
    "Gladiators",
    "Pathfinders",
    "Wardens",
    "Archers",
    *(
        f"Temple of {p}"
        for p in ["Justice", "Order", "Might", "Life", "Balance", "Freedom"]
    ),
    "Towers",
    "Circle",
    "Illuminati",
    "Bladesingers",
    "Artificers",
    "Paladins",
    "Humacti",
    "Healers",
    "Demon Hunters",
    "Druids",
    "Artisans",
    "Bounty Hunters",
    "Foresters",
    *(f"Amazon {c}" for c in ["Battlestrider", "Outrider", "Wildshaper"]),
    *(f"Barbarian {c}" for c in ["Berserker", "Shamans", "Witch Doctors"]),
    "Shadow Masters",
    "Brethren",
    "Dark Blades",
    "Dark Druids",
    *(f"Temple of {p}" for p in ["Death", "Chaos", "Anarchy"]),
]


def guild_curation(curation: Curation, name: str) -> GuildCuration:
    """The curated effects of one guild (curated: the test fails otherwise)."""
    found = curation.guild(name)
    assert found is not None, f"{name} isn't curated"
    return found


def test_bundled_overlay_has_nothing_stale_or_invalid(
    data: DataSet, curation: Curation
) -> None:
    """The bundled overlay quotes the current site text and names only known skills,
    castings, guilds and choices."""
    report = check_curation(data, curation)
    assert report.stale == []
    assert report.invalid == []


def test_curated_guilds_are_complete(data: DataSet, curation: Curation) -> None:
    """Every line of every curated guild and of the Defenders' ranks is curated, and
    nothing at all is left uncurated."""
    uncurated = check_curation(data, curation).uncurated
    for name in [*CURATED_GUILDS, "Defenders"]:
        assert [line for line in uncurated if line.startswith(name)] == []

    assert uncurated == []


def test_guards_effects(curation: Curation) -> None:
    """Guards (518): Armour skills at half cost, and a title from the Defenders'
    ranks."""
    guards = guild_curation(curation, "Guards")
    armour = guards.bonuses[2].effects[0]
    assert isinstance(armour, CostMultiplier)
    assert armour.factor == Fraction(1, 2)
    assert armour.skills is not None and armour.skills.group == ["armour"]
    title = guards.bonuses[0].effects[0]
    assert isinstance(title, Title) and title.from_group_ranks


def test_gladiators_effects(curation: Curation) -> None:
    """Gladiators (517): Champion from Guild Rank 16 (the page's "Rank 15" means Guild
    Rank: R77), and they may never learn magic, religious or subterfuge skills."""
    gladiators = guild_curation(curation, "Gladiators")
    title = gladiators.bonuses[0].effects[0]
    assert isinstance(title, Title)
    # Site says "Rank 15"; the user ruled it means Guild Rank.
    assert title.titles[1] == TitleStep(title="Champion", from_guild_rank=16)
    banned = gladiators.requirements[1].effects[0]
    assert isinstance(banned, ForbidSkills)


def test_defender_rank_bonus_cp(curation: Curation) -> None:
    """The Defender NCO titles give 5, 10, 15, 20, 25, 35 and 50 bonus CP (518,
    Ranks)."""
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
    """A curation whose quoted text is no longer on the page is stale, and the page's
    real text then shows as uncurated."""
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
    """An effect naming an unknown skill group (e.g. "bucklers") is invalid."""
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


def test_effects_inside_choices_selectors_and_dedications_are_checked(
    data: DataSet, curation: Curation
) -> None:
    """Unknown names are found everywhere an effect can name them: a choice's own
    effects (which come with any pick), a skill selector's `for_castings`, and a
    dedicated weapon's casting (its list, and its curated casting effects)."""
    guards = guild_curation(curation, "Guards")
    choice = Choice.model_validate(
        {
            "id": "test_pick",
            "made": "on_gaining",
            "value": "chain",
            "effects": [
                {
                    "type": "cost_multiplier",
                    "factor": "1/2",
                    "skills": {"group": "bucklers"},
                }
            ],
        }
    )
    for_castings = CostMultiplier.model_validate(
        {
            "factor": "1/2",
            "skills": {"names": ["Magic Adept"], "for_castings": {"lists": ["Fiire"]}},
        }
    )
    dedication = DedicatedWeapon(
        ability="Dedicated weapon",
        casting_list="Nolist",
        casting="Fire Dart <n>",
        qualities=[],
    )
    broken = guards.bonuses[3].model_copy(
        update={"effects": [choice, for_castings, dedication]}
    )
    report = check_curation(
        data,
        _with_guards_bonuses(
            curation, [*guards.bonuses[:3], broken, *guards.bonuses[4:]]
        ),
    )
    problems = [line.split(": ", 2)[2] for line in report.invalid]
    assert problems == [
        "unknown skill group 'bucklers'",
        "unknown casting list 'Fiire'",
        "unknown casting list 'Nolist'",
        "'Fire Dart <n>' on Nolist has no curated casting effects",
    ]


def test_duplicate_curation_is_invalid(data: DataSet, curation: Curation) -> None:
    """The same line curated twice is invalid."""
    guards = guild_curation(curation, "Guards")
    report = check_curation(
        data, _with_guards_bonuses(curation, [*guards.bonuses, guards.bonuses[0]])
    )
    assert any("curated twice" in line for line in report.invalid)


def test_unknown_guild_is_stale(data: DataSet, curation: Curation) -> None:
    """A curation for a guild the site doesn't have is stale."""
    ghost = GuildCuration(guild="Ghost Guild")
    report = check_curation(
        data, curation.model_copy(update={"guilds": [*curation.guilds, ghost]})
    )
    assert "no guild 'Ghost Guild'" in report.stale


def test_officer_abilities_depend_on_the_declared_choice(curation: Curation) -> None:
    """The Defender officers' Inspire or Self Preservation (518) is a declared choice,
    and the Lieutenant's Inspire needs that option."""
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
    """An effect needing an undeclared choice, or an option its choice doesn't have, is
    invalid."""
    report = check_curation(data, _with_lieutenant_effect(curation, requires))
    assert len(report.invalid) == 1
    assert message in report.invalid[0]


def test_warden_casting_bonus_options_are_limited_by_class(curation: Curation) -> None:
    """Each option of the Wardens' casting bonus (518) lists the classes that may take
    it: Priests (and multiclasses) the Priest options, Mages the Mage ones, and
    "Scouts and Warriors may choose either the Priest or Mage bonus"."""
    wardens = guild_curation(curation, "Wardens")
    options = {o.label: o.classes for o in wardens.choices[0].options}
    assert options["Priest healing"] == ["Priest", "Scout", "Warrior"]
    assert options["Mage defensive"] == ["Mage", "Scout", "Warrior"]


def test_unknown_class_in_a_choice_option_is_invalid(
    data: DataSet, curation: Curation
) -> None:
    """A choice option limited to an unknown class (e.g. "Necromancer") is invalid."""
    wardens = guild_curation(curation, "Wardens")
    choice = wardens.choices[0]
    bad = choice.options[0].model_copy(update={"classes": ["Necromancer"]})
    edited = wardens.model_copy(
        update={
            "choices": [
                choice.model_copy(update={"options": [bad, *choice.options[1:]]})
            ]
        }
    )
    guilds = [edited if g.guild == "Wardens" else g for g in curation.guilds]
    report = check_curation(data, curation.model_copy(update={"guilds": guilds}))
    assert report.invalid == [
        "choice 'warden_casting_bonus' option 'Priest healing': unknown class "
        "'Necromancer'"
    ]


def test_training_from_an_unknown_guild_is_invalid(
    data: DataSet, curation: Curation
) -> None:
    """Advanced training from an unknown guild (e.g. "Rangers") is invalid."""
    archers = guild_curation(curation, "Archers")
    item = archers.advanced_training[-1]
    effect = TrainingFromGuild(guild="Rangers")
    edited = archers.model_copy(
        update={
            "advanced_training": [
                *archers.advanced_training[:-1],
                item.model_copy(update={"effects": [effect]}),
            ]
        }
    )
    guilds = [edited if g.guild == "Archers" else g for g in curation.guilds]
    report = check_curation(data, curation.model_copy(update={"guilds": guilds}))
    assert len(report.invalid) == 1
    assert "unknown guild 'Rangers'" in report.invalid[0]


def test_freedom_half_cost_skill_is_picked_once_per_ten_guild_ranks(
    curation: Curation,
) -> None:
    """Temple of Freedom (82): one half-cost Medical, Magic, Knowledge or Manufacture
    skill per 10 Guild Ranks (e.g. 3 at Guild Rank 35), not below Mage, Scout and
    Warrior cost."""
    freedom = guild_curation(curation, "Temple of Freedom")
    choice = next(
        e for item in freedom.bonuses for e in item.effects if isinstance(e, Choice)
    )
    assert choice.id == "freedom_half_cost_skill"
    assert amount_value(choice.count, guild_rank=35, rank=0) == 3
    floors = [o.effects[0].floor_class for o in choice.options]  # type: ignore[union-attr]
    assert floors == [None, "Mage", "Scout", "Warrior"]


def _all_curated_effects(curation: Curation, guild: str) -> list[object]:
    """Every effect curated for a guild (top level, not inside choices)."""
    g = guild_curation(curation, guild)
    items = [*g.bonuses, *g.advanced_training, *g.requirements, *g.restrictions]
    return [e for item in items for e in item.effects]


def test_temples_need_their_path(curation: Curation) -> None:
    """Each player Temple requires its own Path (or none yet: R210)."""
    for path in ["Justice", "Order", "Might", "Life", "Balance", "Freedom"]:
        found = [
            e
            for e in _all_curated_effects(curation, f"Temple of {path}")
            if isinstance(e, RequirePath)
        ]
        assert found == [RequirePath(paths=[path])]


def test_bladesingers_must_be_elves(curation: Curation) -> None:
    """Bladesingers (87) must be Elves."""
    effects = _all_curated_effects(curation, "Bladesingers")
    assert RequireRace(races=["Elf"]) in effects


def test_tower_and_circle_school_balance(curation: Curation) -> None:
    """Towers (80): the primary School has at least three times the spell and ritual
    levels of the others; Circle (81): no School above twice the others."""
    towers = [
        e
        for e in _all_curated_effects(curation, "Towers")
        if isinstance(e, SchoolBalance)
    ]
    assert {(e.measure.value, e.rule.value, e.ratio) for e in towers} == {
        ("spell_levels", "primary_at_least", 3),
        ("ritual_levels", "primary_at_least", 3),
    }
    circle = [
        e
        for e in _all_curated_effects(curation, "Circle")
        if isinstance(e, SchoolBalance)
    ]
    assert {(e.rule.value, e.ratio) for e in circle} == {("none_above", 2)}


@pytest.mark.parametrize(
    "effect, message",
    [
        (RequirePath(paths=["Entropy"]), "unknown Path 'Entropy'"),
        (RequireRace(races=["Dwarf"]), "unknown race 'Dwarf'"),
    ],
)
def test_unknown_path_or_race_is_invalid(
    data: DataSet, curation: Curation, effect: object, message: str
) -> None:
    """A requirement naming an unknown Path or race is invalid."""
    towers = guild_curation(curation, "Towers")
    item = towers.requirements[0].model_copy(update={"effects": [effect]})
    edited = towers.model_copy(
        update={"requirements": [item, *towers.requirements[1:]]}
    )
    guilds = [edited if g.guild == "Towers" else g for g in curation.guilds]
    report = check_curation(data, curation.model_copy(update={"guilds": guilds}))
    assert len(report.invalid) == 1
    assert message in report.invalid[0]


def test_druid_animal_options_depend_on_the_animal_choice(curation: Curation) -> None:
    """Druids (488) declare their animal, claws and season choices, and each Bear option
    needs the Bear animal."""
    druids = guild_curation(curation, "Druids")
    assert [c.id for c in druids.choices] == [
        "druid_animal",
        "druid_claws",
        "druid_season",
    ]
    bear = druids.subtypes["Animal"].options["Bear"]
    needed = [e.requires_choice for item in bear for e in item.effects]
    assert needed == [ChoiceRequirement(id="druid_animal", option="Bear")] * 3


def test_path_requirement_without_require_path_is_invalid(
    data: DataSet, curation: Curation
) -> None:
    """A requirement to follow a Path (e.g. the Druids' Path of Nature) must be curated
    as a require_path effect."""
    druids = guild_curation(curation, "Druids")
    requirements = [
        r.model_copy(update={"effects": [Requirement()]})
        if "follower of the Path" in r.text
        else r
        for r in druids.requirements
    ]
    edited = druids.model_copy(update={"requirements": requirements})
    guilds = [edited if g.guild == "Druids" else g for g in curation.guilds]
    report = check_curation(data, curation.model_copy(update={"guilds": guilds}))
    assert report.invalid == [
        "Druids / requirements: 'be a follower of the Path of Nature.': "
        "needs a require_path effect"
    ]


def test_artisan_trade_bonuses_depend_on_the_trade_choice(curation: Curation) -> None:
    """Artisans (347): their specific trade at 2/3 cost, for whichever of the four
    trades was chosen."""
    artisans = guild_curation(curation, "Artisans")
    trades = ["Weaponsmith", "Bowyer", "Armoursmith", "Leather-worker"]
    assert [o.label for o in artisans.choices[0].options] == trades
    trade_bonus = next(
        b for b in artisans.bonuses if b.text.startswith("Their specific")
    )
    assert [e.requires_choice for e in trade_bonus.effects] == [
        ChoiceRequirement(id="artisan_trade", option=t) for t in trades
    ]
    assert all(
        isinstance(e, CostMultiplier) and e.factor == Fraction(2, 3)
        for e in trade_bonus.effects
    )


def test_guild_file_can_hold_several_curations_sharing_items(
    data: DataSet, tmp_path: Path
) -> None:
    """One guild file can hold several guilds' curations sharing items by YAML alias
    (e.g. the Amazon classes), and loads clean."""
    shutil.copy(BUNDLED_CURATION_DIR / "skill_groups.yaml", tmp_path)
    shutil.copy(BUNDLED_CURATION_DIR / "adepts.yaml", tmp_path)
    shutil.copy(BUNDLED_CURATION_DIR / "hero_abilities.yaml", tmp_path)
    shutil.copy(BUNDLED_CURATION_DIR / "rules_changes.yaml", tmp_path)
    shutil.copy(BUNDLED_CURATION_DIR / "casting_effects.yaml", tmp_path)
    (tmp_path / "guild_groups").mkdir()
    guilds = tmp_path / "guilds"
    guilds.mkdir()
    (guilds / "amazons.yaml").write_text(
        """
- guild: Amazon Battlestrider
  requirements:
    - &civilisation
      text: "show discomfort in and distrust of static civilisation,"
      effects: [{type: requirement}]
- guild: Amazon Outrider
  requirements: [*civilisation]
""",
        encoding="utf-8",
    )
    shutil.copy(BUNDLED_CURATION_DIR / "guilds" / "guards.yaml", guilds)
    curation = load_curation(tmp_path)
    assert [g.guild for g in curation.guilds] == [
        "Amazon Battlestrider",
        "Amazon Outrider",
        "Guards",
    ]
    battlestrider, outrider, _ = curation.guilds
    assert battlestrider.requirements == outrider.requirements
    report = check_curation(data, curation)
    assert (report.stale, report.invalid) == ([], [])


def test_repeated_choice_id_needs_one_definition(
    data: DataSet, curation: Curation
) -> None:
    """A choice id may be declared more than once, but only with the same definition."""
    defenders = next(g for g in curation.groups if g.group == "Defenders")
    choice = defenders.choices[0]

    def invalid_with_guards_choice(extra: Choice) -> list[str]:
        """The invalid lines with an extra choice declared on the Guards."""
        guilds = [
            g.model_copy(update={"choices": [*g.choices, extra]})
            if g.guild == "Guards"
            else g
            for g in curation.guilds
        ]
        return check_curation(
            data, curation.model_copy(update={"guilds": guilds})
        ).invalid

    # The same definition twice is fine (class sections sharing YAML aliases) ...
    assert invalid_with_guards_choice(choice) == []
    # ... but two different definitions under one id are not.
    reordered = choice.model_copy(update={"options": choice.options[::-1]})
    assert invalid_with_guards_choice(reordered) == [
        "choice id defined differently twice: 'defender_officer_style'"
    ]


def test_amazon_classes_share_the_race_restrictions(curation: Curation) -> None:
    """The Amazon classes (537) share their restrictions, which limit skills (e.g. Traps
    above level 3) rather than forbid them."""
    classes = [
        guild_curation(curation, f"Amazon {c}")
        for c in ["Battlestrider", "Outrider", "Wildshaper"]
    ]
    assert classes[0].restrictions == classes[1].restrictions
    assert classes[0].restrictions == classes[2].restrictions
    assert classes[0].bonuses == classes[2].bonuses
    effects = _all_curated_effects(curation, "Amazon Battlestrider")
    assert all(not isinstance(e, ForbidSkills) for e in effects)
    traps = next(i for i in classes[0].restrictions if i.text.startswith("Traps"))
    assert traps.effects == [
        Restricted(skills=SkillSelector(names=["Create Trap"]), above=3)
    ]


def test_outkingdom_training_lifts_restricted_skills(
    data: DataSet, curation: Curation
) -> None:
    """An Amazon class's training reopens some restricted skills (537): e.g. Dagger
    Legendary Mastery for a Battlestrider, Backstab Advanced Mastery for an Outrider,
    but no Magic skills."""
    amazon = next(r for r in data.races if r.name == "Amazon")
    groups = curation.skill_groups

    def covered(
        guild: str, effect_type: type[Restricted] | type[TrainingAccess]
    ) -> set[str]:
        """Skills selected by one kind of effect in a class's curation."""
        effects = _all_curated_effects(curation, guild)
        selectors = [
            e.skills
            for e in effects
            if isinstance(e, effect_type) and e.skills is not None
        ]
        return {s for sel in selectors for s in resolve_skills(sel, amazon, groups)}

    restricted = covered("Amazon Battlestrider", Restricted)
    assert "Dagger Legendary Mastery" in restricted
    assert "Dagger Mastery" not in restricted
    assert "Recognise Magic" in restricted  # ALL Magic skills
    battlestrider = covered("Amazon Battlestrider", TrainingAccess)
    outrider = covered("Amazon Outrider", TrainingAccess)
    assert "Dagger Legendary Mastery" in battlestrider
    assert "Dagger Legendary Mastery" not in outrider
    assert "Backstab Advanced Mastery" in outrider
    assert "Recognise Magic" not in battlestrider | outrider


def test_berserker_life_and_rage(curation: Curation) -> None:
    """Barbarian Berserkers (538): Life Threshold 45, base Life 33 and Rank / 5 Berserk
    Rages a day; Shamans don't get the Life changes."""
    effects = _all_curated_effects(curation, "Barbarian Berserker")
    assert RaceStatChange(stat=Stat.LIFE, threshold=45) in effects
    assert RaceStatChange(stat=Stat.LIFE, start=33) in effects
    assert RequireRace(races=["Barbarian"]) in effects  # Barbarians are Humans
    rage = next(
        e for e in effects if isinstance(e, Ability) and e.name == "Berserk Rage"
    )
    assert rage.uses_per_day is not None
    assert amount_value(rage.uses_per_day, guild_rank=1, rank=24) == 4
    # Shamans don't get the Berserker's Life changes.
    shaman = _all_curated_effects(curation, "Barbarian Shamans")
    assert not [e for e in shaman if isinstance(e, RaceStatChange)]


def test_restricted_needs_skills_or_castings() -> None:
    """A restriction must name skills or castings."""
    with pytest.raises(ValueError, match="needs skills or castings"):
        Restricted(above=4)


def test_dark_druid_secondary_sect_is_chosen_on_joining(curation: Curation) -> None:
    """Dark Druids (250) choose a second Sect (Tree, Animal, Weather or Seasonal) on
    joining, and follow the Path of Nature."""
    effects = _all_curated_effects(curation, "Dark Druids")
    sect = next(e for e in effects if isinstance(e, Choice))
    assert sect.id == "dark_druid_sect"
    assert [o.label for o in sect.options] == ["Tree", "Animal", "Weather", "Seasonal"]
    assert RequirePath(paths=["Nature"]) in effects


def test_proscribed_temple_bonuses(curation: Curation) -> None:
    """Temple of Death (547): Fear miracles gain Guild Rank / 15 levels; Temple of
    Chaos: Guild Rank / 10 skills learnt for a while at half cost."""
    death = _all_curated_effects(curation, "Temple of Death")
    fear = next(e for e in death if isinstance(e, CastingModifier))
    assert fear.level_bonus is not None
    assert amount_value(fear.level_bonus, guild_rank=20, rank=30) == 1
    assert RequirePath(paths=["Death"]) in death
    chaos = _all_curated_effects(curation, "Temple of Chaos")
    temporary = next(e for e in chaos if isinstance(e, TemporarySkills))
    assert temporary.factor == Fraction(1, 2)
    assert amount_value(temporary.count, guild_rank=25, rank=30) == 2


def test_masteries_are_curated_as_adepts(curation: Curation) -> None:
    """The proscribed Temples' "Miracle Masteries" and "Armour Masteries" (547) give
    access to Miracle and Armour Adepts."""
    for guild in ["Temple of Death", "Temple of Chaos", "Temple of Anarchy"]:
        training = guild_curation(curation, guild).advanced_training
        masteries = [i for i in training if i.text.endswith("Masteries.")]
        effects = [e for i in masteries for e in i.effects]
        assert all(isinstance(e, TrainingAccess) for e in effects)
        assert [e.skills for e in effects if isinstance(e, TrainingAccess)] == [
            SkillSelector(names=["Miracle Adept"]),
            SkillSelector(names=["Armour Adept"]),
        ]
