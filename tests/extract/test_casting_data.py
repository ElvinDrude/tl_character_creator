"""Checks on the bundled casting lists, against values read by hand from the pages."""

from datetime import date

import pytest

from tl_character_creator.rules import (
    Availability,
    CastingKind,
    CastingList,
    CastingListKind,
    DataSet,
    RankToLearn,
    Restriction,
    RestrictionKind,
)
from tl_character_creator.rules.castings import CastingType
from tl_character_creator.rules.names import chain_name

REQUEST = Restriction(kind=RestrictionKind.REQUEST)
RESTRICTED = Restriction(kind=RestrictionKind.RESTRICTED)


def names(data: DataSet, list_name: str, entry: str) -> list[str]:
    """Entry names in the line (prerequisite chain) containing `entry`."""
    return [e.name for e in data.casting_list(list_name).line_of(entry).entries]


@pytest.mark.parametrize(
    "entry, chain",
    [
        ("Fire Dart 4", "fire dart"),
        ("Destroy (R)", "destroy"),
        ("Tree Heal (S) 5", "tree heal"),
        ("Destroy (T)/(R)", "destroy"),
        ("Fire Dart <n>", "fire dart"),
        ("Double Strength", "strength"),
        ("Disable Trap Expertise", "disable trap"),
        ("Mass Disintegrate", "mass disintegrate"),
    ],
)
def test_chain_name(entry: str, chain: str) -> None:
    """The chain name drops the number, range marks, multiplier and skill step
    and keeps "Mass" (e.g. "Double Strength" is in the "strength" chain)."""
    assert chain_name(entry) == chain


def test_list_kinds(data: DataSet) -> None:
    """Fire is a School of spells, Order (from "Order (New)", 790) a Path of
    miracles and Tree a Sect; the Nature Sects come in order."""
    fire = data.casting_list("Fire")
    assert (fire.casting_kind, fire.list_kind) == (
        CastingKind.SPELL,
        CastingListKind.SCHOOL,
    )
    order = data.casting_list("Order")  # from the "Order (New)" page
    assert (order.casting_kind, order.list_kind) == (
        CastingKind.MIRACLE,
        CastingListKind.PATH,
    )
    assert data.casting_list("Tree").list_kind is CastingListKind.SECT
    assert data.nature_sects == ["Tree", "Animal", "Weather", "Seasonal", "Death"]


def test_low_and_high_sections_link_by_name(data: DataSet) -> None:
    """522: a line runs on from the Low to the High section by name (e.g. Fire Dart 8
    at level 4 to Fire Dart 10 at level 5); High entries are [REQUEST]."""
    # Fire: "Fire Dart 8" (Low, level 4) continues as "Fire Dart 10" (High, level 5).
    line = data.casting_list("Fire").line_of("Fire Dart 2").entries
    assert [(e.name, e.level) for e in line[3:5]] == [
        ("Fire Dart 8", 4),
        ("Fire Dart 10", 5),
    ]
    assert line[-1].name == "Fire Dart 20"
    # High-level entries are whole-row requests.
    assert line[3].restrictions == []
    assert line[4].restrictions == [REQUEST]


def test_row_chain_includes_name_changes(data: DataSet) -> None:
    """797: a row's line takes in its renamed entries: Ignite, Combust 2, Combust 4."""
    # Castings (New): "In order to learn Combust 4, Flare must first learn Ignite and
    # Combust 2."
    assert names(data, "Fire", "Combust 4")[:3] == ["Ignite", "Combust 2", "Combust 4"]


def test_range_variants_link_to_their_own_line(data: DataSet) -> None:
    """528: the (S) and (T) rows are separate lines, each running on into the High
    section (e.g. Tree Heal (T) 5 to Tree Heal (T) 45)."""
    # Tree: separate (S) and (T) rows, each continuing into the High section.
    t_line = names(data, "Tree", "Tree Heal (T) 5")
    assert t_line[0] == "Tree Heal (T) 5"
    assert t_line[-1] == "Tree Heal (T) 45"
    assert all("(T)" in n for n in t_line)


def test_struck_through_entries_are_removed(data: DataSet) -> None:
    """798: struck-through entries (Remove Slow, Remove Grip) are left out, with
    what follows their struck names (only "Remove Slow" of "Remove Slow (T)" is
    struck: entries named "(T)" and "(R)" were left); the added Release Body (T)
    and (R) are kept."""
    chaos = data.casting_list("Chaos")
    all_names = [e.name for line in chaos.lines for e in line.entries]
    assert not any(n.startswith(("Remove Slow", "Remove Grip", "(")) for n in all_names)
    assert not any(d.title.startswith("Remove") for d in chaos.descriptions)
    assert "Release Body (T)" in all_names
    assert "Release Body (R)" in all_names


def test_descriptions(data: DataSet) -> None:
    """Entries link to their description (e.g. Fire Dart 6 to "Fire Dart <n>");
    an explicit prerequisite adds to the row chain; a misspelt link is found by name."""
    fire = data.casting_list("Fire")
    assert fire.entry("Fire Dart 6").description == "Fire Dart <n>"
    dart = fire.description("Fire Dart <n>")
    assert (dart.range, dart.duration, dart.power) == ("20’", "Instantaneous", "Fire")  # noqa: RUF001 (the site's foot mark)
    death = data.casting_list("Death")
    assert death.description("Permanent Enervate").prerequisite == "Drain Life 68"
    # Explicit prerequisite is in addition to the row chain.
    assert "Enervate (R)" in names(data, "Death", "Permanent Enervate")
    # Site links Mass Clear Sight to a misspelt id; found by name instead.
    assert data.casting_list("Light").entry("Mass Clear Sight").description == (
        "Mass Clear Sight"
    )


def test_every_entry_has_a_description(data: DataSet) -> None:
    """Every entry on every casting list has a description."""
    missing = [
        (c.name, e.name)
        for c in data.castings
        for line in c.lines
        for e in line.entries
        if e.description is None
    ]
    assert missing == []


def test_guild_lists(data: DataSet) -> None:
    """Guild lists extend their parent lists: Illuminati Light, the Tree Druids'
    Tree, Healers (Triage) every miracle list but the proscribed ones."""
    illuminati = data.casting_list("Illuminati")
    assert illuminati.availability is Availability.GUILD_ONLY
    assert (illuminati.guild, illuminati.extends) == ("Illuminati", ["Light"])
    druids = data.casting_list("Druids")
    assert (druids.guild, druids.guild_subtype, druids.extends) == (
        "Druids",
        "Tree",
        ["Tree"],
    )  # Tree Charm is for Tree Druids only
    assert data.casting_list("Healers (Life)").extends == ["Life"]
    triage = data.casting_list("Healers (Triage)")
    assert triage.extends == [c.name for c in data.miracle_lists() if c.name in {
        "Order", "Life", "Chaos", "Death", "Justice", "Freedom", "Might", "Balance",
        "Tree", "Animal", "Weather", "Seasonal",
    }]  # fmt: skip
    assert "Anarchy" not in triage.extends  # proscribed lists excluded


def test_spellsword_skill_entries_are_spells(data: DataSet) -> None:
    """550: Spellsword is a Bladesingers-only list whose weapon-skill entries are
    castings in a line (e.g. 1H Weapon Proficiency, level 0, [RESTRICTED])."""
    spellsword = data.casting_list("Spellsword")
    assert spellsword.availability is Availability.GUILD_ONLY
    assert spellsword.guild == "Bladesingers"
    first = spellsword.entry("1H Weapon Proficiency")
    assert (first.level, first.restrictions) == (0, [RESTRICTED])
    assert names(data, "Spellsword", "1H Weapon Proficiency")[:3] == [
        "1H Weapon Proficiency",
        "1H Weapon Specialisation",
        "1H Weapon Expertise",
    ]


def test_proscribed_lists(data: DataSet) -> None:
    """108: the proscribed lists (e.g. Necromancy, Dark Druids) aren't for player
    characters."""
    for name in ["Dark", "Necromancy", "Demonology", "Anarchy", "Dark Druids"]:
        assert data.casting_list(name).availability is Availability.NOT_FOR_PCS


def test_rank_to_learn(data: DataSet) -> None:
    """797: the minimum Rank for each level (e.g. 15 for level 5); from level 11
    only rituals (Rank 85); levels go to 15."""
    by_level = {r.level: r for r in data.casting_rank_to_learn}
    assert by_level[4] == RankToLearn(level=4, instant_cast=2, ritual=2)
    assert by_level[5] == RankToLearn(level=5, instant_cast=15, ritual=15)
    assert by_level[10] == RankToLearn(level=10, instant_cast=70, ritual=70)
    assert by_level[11] == RankToLearn(level=11, instant_cast=None, ritual=85)
    assert max(by_level) == 15


def test_unknown_parent_list_is_rejected(data: DataSet) -> None:
    """A casting list extending a list that doesn't exist fails validation."""
    broken = data.casting_list("Illuminati").model_copy(update={"extends": ["Nope"]})
    with pytest.raises(ValueError, match="extends unknown 'Nope'"):
        DataSet(
            rules_snapshot=date(2026, 1, 1),
            races=[],
            castings=[broken],
            nature_sects=[],
            casting_rank_to_learn=[],
            guilds=[],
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


def test_demon_hunter_lists_are_split_by_kind(data: DataSet) -> None:
    """685: the Demon Hunters' spells extend General; Detect Demon is a miracle
    extending the Paths, not the Sects."""
    dismiss = data.casting_list("Demon Hunters (General)")
    detect = data.casting_list("Demon Hunters (Detect Demon)")
    assert (dismiss.casting_kind, dismiss.extends) == (CastingKind.SPELL, ["General"])
    assert detect.casting_kind is CastingKind.MIRACLE  # "as a miracle from a Path"
    assert "Justice" in detect.extends and "Tree" not in detect.extends
    assert {
        e.name.rsplit(" ", 1)[0] for line in detect.lines for e in line.entries
    } == {"Detect Demon"}


def test_types_read_from_the_type_field(data: DataSet) -> None:
    """Bark Skin's Type, "Defensive, Armouring, Optional", as types (Castings page,
    "Types")."""
    bark = data.casting_list("Tree").description("Bark Skin <n>")
    assert bark.types == [
        CastingType.DEFENSIVE,
        CastingType.ARMOURING,
        CastingType.OPTIONAL,
    ]


def test_a_dr_type_keeps_its_brackets_together(data: DataSet) -> None:
    """Life Shield's "DR <n>[Power, Bleeding], Optional": the comma inside the
    brackets doesn't split it."""
    shield = data.casting_list("Life").description("Life Shield <n>")
    assert shield.types == [CastingType.DR, CastingType.OPTIONAL]


def test_see_effect_takes_the_bracketed_types(data: DataSet) -> None:
    """Bless's Type is "see Effect": "[Defensive]" on a person, "[Protective]" on a
    weapon."""
    bless = data.casting_list("Life").description("Bless <n>")
    assert bless.types == [CastingType.DEFENSIVE, CastingType.PROTECTIVE]
