"""Checks on the bundled guild text, against values read by hand from the pages."""

from datetime import date

import pytest

from tl_character_creator.rules import (
    Availability,
    BonusTag,
    DataSet,
    Guild,
    GuildKind,
)
from tl_character_creator.rules.castings import (
    CastingKind,
    CastingList,
    CastingListKind,
)


def test_guild_names(data: DataSet) -> None:
    """The guilds include every Defender and Temple, 37 in all; the site's
    "Beserker" is spelt Berserker (538)."""
    names = {g.name for g in data.guilds}
    assert {"Towers", "Gladiators", "Healers", "Druids"} <= names
    assert {"Guards", "Pathfinders", "Wardens", "Archers"} <= names  # Defenders
    assert {"Temple of Justice", "Temple of Freedom"} <= names
    assert "Barbarian Berserker" in names  # "Beserker" on the site
    assert len(data.guilds) == 37


def test_amazon_section_is_split_per_class(data: DataSet) -> None:
    """537: the Amazon section's text is shared by its three classes, each with its
    own access list as Advanced Training."""
    amazons = [g for g in data.guilds if g.group == "Amazons"]
    assert [g.name for g in amazons] == [
        "Amazon Battlestrider",
        "Amazon Outrider",
        "Amazon Wildshaper",
    ]
    battlestrider, outrider, wildshaper = amazons
    # The section's own text is shared by every class ...
    assert battlestrider.requirements == outrider.requirements
    assert battlestrider.bonuses == wildshaper.bonuses
    # ... but each class has its own access list.
    assert battlestrider.advanced_training[0].text == (
        "Weapon skills to Legendary Mastery."
    )
    assert outrider.advanced_training[0].text == "Weapon skills to Advanced Mastery."
    assert wildshaper.advanced_training[0].text.startswith(
        "Miracles, Miracle Adepts, Religious Ceremony and Consecrate Item in the "
        "Sects of Tree/Animal/Weather/Seasonal"
    )


def test_outkingdom_access_lists(data: DataSet) -> None:
    """537, 538: what the race can't learn becomes every class's restrictions, what
    each class has access to its Advanced Training."""
    # What the race can't learn becomes every class's restrictions.
    for name in ["Amazon Outrider", "Barbarian Shamans"]:
        assert data.guild(name).restrictions[0].text == "Weapon skills above Mastery."

    assert data.guild("Amazon Wildshaper").restrictions[5].text == "ALL Magic skills."
    assert data.guild("Barbarian Berserker").restrictions[-1].text == (
        "Backstab and Sniping skills above Proficiency."
    )
    # What each class has access to becomes its Advanced Training.
    witch_doctors = data.guild("Barbarian Witch Doctors")
    assert [t.text for t in witch_doctors.advanced_training] == [
        "Magic Ritual and Enchant Item in the School of "
        "Darkness/Demonology/Necromancy/Air/Earth/Fire/General/Light/Water to any "
        "level (their primary school only)."
    ]
    assert data.guild("Barbarian Shamans").advanced_training[-1].text == (
        "Armour Adepts"
    )


def test_groups(data: DataSet) -> None:
    """Guilds sit in their groups (e.g. Guards in Defenders); Towers has none."""
    assert data.guild("Guards").group == "Defenders"
    assert data.guild("Temple of Life").group == "Temples"
    assert data.guild("Temple of Death").group == "Proscribed Temples"
    assert data.guild("Towers").group is None


def test_availability_and_kind(data: DataSet) -> None:
    """Proscribed guilds (e.g. Shadow Masters) aren't for player characters;
    OutKingdom classes and guilds are told apart."""
    assert data.guild("Towers").availability is Availability.PLAYER
    for name in ["Shadow Masters", "Brethren", "Dark Blades", "Temple of Anarchy"]:
        assert data.guild(name).availability is Availability.NOT_FOR_PCS

    assert data.guild("Barbarian Shamans").kind is GuildKind.OUTKINGDOM_CLASS
    assert data.guild("Guards").kind is GuildKind.GUILD


def test_guards_fields(data: DataSet) -> None:
    """518: the Guards' tax, requirements, Advanced Training and tagged bonuses."""
    guards = data.guild("Guards")
    assert guards.tax == "0%"
    assert guards.requirements[0].text.startswith("defend all subjects of the Kingdom")
    assert (
        guards.advanced_training[0].text == "Melee Weapon skills to Legendary Mastery."
    )
    assert [(b.tag, b.text) for b in guards.bonuses[1:3]] == [
        (BonusTag.KEEP, "They gain two Armour Proficiencies of their choice."),
        (
            BonusTag.KEEP_BOUGHT,
            "They can learn Armour skills (including Combination/Enhanced "
            "Combination) at half cost.",
        ),
    ]


def test_keep_restricted_lists_its_restrictions(data: DataSet) -> None:
    """517: the Gladiator Points bonus is [KEEP RESTRICTED] and lists what keeps it."""
    points = data.guild("Gladiators").bonuses[2]
    assert points.tag is BonusTag.KEEP_RESTRICTED
    assert points.text.startswith("The Gladiator gains Gladiator Points")
    assert points.kept_while == [
        "Never learn any magic, religious or subterfuge skills.",
        "Never allow spells or miracles which enhance their natural fighting "
        "abilities to be cast on them.",
    ]


def test_nested_choices(data: DataSet) -> None:
    """Choices nest their options: the Wardens' "On joining a choice of access to:
    ... Or:" (518), and the Artisans' trades under their bonus (347)."""
    # Wardens: "On joining a choice of access to: ... Or: ..."
    choice, alternative = data.guild("Wardens").advanced_training[-2:]
    assert choice.text == "On joining a choice of access to:"
    assert len(choice.items) == 5
    assert alternative.text == "Or:"
    # Artisans: trades listed in a separate bullet list after the bonus.
    trade = data.guild("Artisans").bonuses[3]
    assert trade.text.startswith("Skills in using their specific trade")
    assert [i.text.split()[0] for i in trade.items] == [
        "Weaponsmith",
        "Bowyer",
        "Armoursmith",
        "Leather-worker-",
    ]


def test_notes_after_a_bonus_are_nested_not_bonuses(data: DataSet) -> None:
    """86: notes after a Paladin bonus nest under it (e.g. Aura of Courage's "Does
    not stack ...") instead of becoming untagged bonuses."""
    paladins = data.guild("Paladins")
    assert all(b.tag is not BonusTag.UNTAGGED for b in paladins.bonuses)
    aura = next(b for b in paladins.bonuses if "Aura of Courage" in b.text)
    assert aura.items[0].text == "Does not stack with the Courage miracle."
    assert aura.details == ["The Aura of Courage:"]


def test_untagged_pages_keep_their_bonuses(data: DataSet) -> None:
    """87: the Bladesingers' bonuses have no tags but are kept, all 12."""
    bladesingers = data.guild("Bladesingers")
    assert len(bladesingers.bonuses) == 12
    assert bladesingers.bonuses[0].text == "They may use the title Bladesinger."


def test_druid_subtypes_and_options(data: DataSet) -> None:
    """488: the four Druid subtypes with their bonuses and details (e.g. Weather
    loses the Lightning Dart bonus), and the Animal options (e.g. Bear)."""
    druids = data.guild("Druids")
    assert [s.name for s in druids.subtypes] == [
        "Tree",
        "Animal",
        "Weather",
        "Seasonal",
    ]
    weather = druids.subtype("Weather")
    assert [(b.tag, b.text) for b in weather.bonuses] == [
        (BonusTag.LOSE, "Lightning Dart bonus"),
        (BonusTag.LOSE, "Eye of the Storm bonus"),
    ]
    assert weather.bonuses[1].details == [
        "If cast on a Weather Druid, then Eye of the Storm provides <n+1> Normal and "
        "Power Armour."
    ]
    bear = druids.subtype("Animal").options[0]
    assert (bear.name, bear.bonuses) == (
        "Bear",
        [
            "Strength",
            "Double Strength at Guild Rank 40",
            "Triple Strength at Guild Rank 80",
        ],
    )


def test_defender_ranks(data: DataSet) -> None:
    """518: the Defenders' ranks with title, when gained, track and bonuses (e.g.
    Corporal, usually at Guild Rank 20, Bonus 5 CPs)."""
    ranks = data.guild_group("Defenders").ranks
    assert [r.title for r in ranks[:3]] == ["Lance Corporal", "Corporal", "Sergeant"]
    corporal = ranks[1]
    assert corporal.gained == "Usually gained at Guild Rank 20."
    assert corporal.track == "Non Commissioned Officer (NCO) Ranks"
    assert (corporal.bonuses[0].tag, corporal.bonuses[0].text) == (
        BonusTag.KEEP,
        "Bonus 5 CPs.",
    )
    assert ranks[-1].title == "Commander"


def test_unknown_group_is_rejected(data: DataSet) -> None:
    """A guild in a group that doesn't exist fails validation."""
    lost = Guild(name="Lost", group="Nowhere")
    with pytest.raises(ValueError, match="unknown group 'Nowhere'"):
        DataSet(
            rules_snapshot=date(2026, 1, 1),
            races=[],
            castings=[],
            nature_sects=[],
            casting_rank_to_learn=[],
            guilds=[lost],
            guild_groups=[],
            skill_prerequisites=[],
            path_restrictions=[],
            adept_abilities=[],
            traps=CastingList(
                name="Traps",
                casting_kind=CastingKind.TRAP,
                list_kind=CastingListKind.TRAPS,
                lines=[],
            ),
            hero_ability_examples=[],
            backgrounds=[],
            companions=[],
            weapons=[],
            quality=data.quality,
            weapon_skills=data.weapon_skills,
            armours=[],
            armour_skills=data.armour_skills,
            shield_breakage=data.shield_breakage,
            shield_skills=data.shield_skills,
            downcasting=data.downcasting,
            created_examples=data.created_examples,
        )


def test_season_options_in_one_paragraph(data: DataSet) -> None:
    """488: the four Seasonal options, written in one paragraph, are split apart
    with their bonuses (e.g. Spring's Regrow)."""
    seasons = data.guild("Druids").subtype("Seasonal").options
    assert [o.name for o in seasons] == ["Spring", "Summer", "Autumn", "Winter"]
    assert seasons[0].bonuses == [
        "Can learn the Balance ‘Regrow’ miracle chain, this is learnt/cast as part of "  # noqa: RUF001 (the site's quotes)
        "the Seasonal list."
    ]
