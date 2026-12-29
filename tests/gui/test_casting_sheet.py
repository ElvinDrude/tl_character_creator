"""What the sheet's Spells and Miracles tabs show (no Qt): the lines known as
instants, and each list a ritual level covers with its lines' levels by casting
damage (R240, R243, R244)."""

from collections.abc import Sequence

from tests.helpers import adept, casting, castings, member, multicast, play, ritual
from tl_character_creator.character import (
    Buy,
    Created,
    EarnCP,
    Event,
    ReduceSurcharge,
    Replayer,
)
from tl_character_creator.character.state import Owned
from tl_character_creator.engine import CastingPurchase, CostEngine
from tl_character_creator.gui.casting_sheet import (
    Band,
    Grouping,
    RitualView,
    casting_damage,
    damage_text,
    instant_groups,
    instant_view,
    ritual_groups,
    ritual_view,
    type_counts,
)
from tl_character_creator.gui.glyphs import TIMES
from tl_character_creator.rules.castings import CastingKind, CastingType
from tl_character_creator.rules.skill_names import SkillName

SPELL = CastingKind.SPELL
MIRACLE = CastingKind.MIRACLE
MAGE = Created(race="Human", classes=["Mage"], cp=3000)
FIRE = castings("Fire", "Fire Dart 2", "Fire Dart 4", "Fire Dart 6", "Ignite")


def rituals(
    replayer: Replayer, engine: CostEngine, kind: CastingKind, *events: Event
) -> RitualView:
    """The Ritual view for a timeline."""
    return ritual_view(play(replayer, *events), engine, kind)


def bands(view: RitualView, title: str) -> list[tuple[str, Band]]:
    """A line's labels and bands, in the first group that has it."""
    line = next(x for g in view.groups for x in g.lines if x.title == title)
    return [(level.label, level.band) for level in line.levels]


def test_lines_known_at_their_highest(replayer: Replayer, engine: CostEngine):
    """Each line known shows its highest casting, with the lower ones known, its
    range, types and effect; every level known counts."""
    view = instant_view(play(replayer, MAGE, *FIRE), engine, SPELL)
    dart = view.lines[0]
    assert (dart.entry, dart.level, dart.lower) == (
        "Fire Dart 6",
        3,
        ["Fire Dart 2", "Fire Dart 4"],
    )
    assert dart.range is not None and dart.range.startswith("20")
    assert dart.types == [CastingType.OFFENSIVE, CastingType.ELEMENTAL]
    assert dart.effect is not None and dart.effect.startswith("Fire Dart <n> causes")
    assert [x.entry for x in view.lines] == ["Fire Dart 6", "Ignite"]
    assert view.levels_known == 4
    assert view.power[0] == "Mana"


def test_grouped_filtered_and_searched(replayer: Replayer, engine: CostEngine):
    """By type, a line of two types is under each; a type picked shows only its
    lines; a search finds a name or words of the effect."""
    view = instant_view(play(replayer, MAGE, *FIRE), engine, SPELL)
    by_type = dict(instant_groups(view, Grouping.TYPE))
    assert [x.entry for x in by_type["Offensive"]] == ["Fire Dart 6", "Ignite"]
    assert [x.entry for x in by_type["Elemental"]] == ["Fire Dart 6"]
    assert (CastingType.ELEMENTAL, 1) in type_counts(view)
    offensive = instant_groups(view, Grouping.LIST, wanted=CastingType.ELEMENTAL)
    assert [(t, [x.entry for x in xs]) for t, xs in offensive] == [
        ("Fire", ["Fire Dart 6"])
    ]
    found = instant_groups(view, Grouping.LEVEL, query="FIRE DART <N> CAUSES")
    assert [t for t, _ in found] == ["Level 3"]


def test_casting_damage():
    """Rituals (73), "Casting Damage": Gemdar's level 6 ritual at Magic Ritual 6
    does 20 Life; one level lower none; Nefar's level 24 ceremony at 12 does 260
    Life and 12 Death Threshold (before what reduces it)."""
    assert casting_damage(6, 6) == (20, 0)
    assert casting_damage(5, 6) == (0, 0)
    assert casting_damage(7, 6) == (40, 1)
    assert casting_damage(24, 12) == (260, 12)
    assert damage_text(8, 6) == "60 Life, 2 Death Threshold"


def test_levels_above_the_ritual_skill(replayer: Replayer, engine: CostEngine):
    """At Magic Ritual (Fire) 2: Fire Dart 2 and 4 (levels 1, 2) do none and 20
    Life; Fire Dart 6 (3), known as an instant, does damage; Fire Dart 8 (4), not
    known, is out of reach; Fire Dart 10 (5) is beyond twice the skill (R243)."""
    view = rituals(
        replayer, engine, SPELL, MAGE, *FIRE, *(ritual("Fire", n) for n in range(3))
    )
    [group] = view.groups
    assert (group.casting_list, group.place, group.skill, group.level) == (
        "Fire",
        "Primary",
        f"{SkillName.MAGIC_RITUAL} (Fire)",
        2,
    )
    assert bands(view, "Fire Dart")[:5] == [
        ("2", Band.SAFE),
        ("4", Band.EDGE),
        ("6", Band.HURT),
        ("8", Band.OUT),
        ("10", Band.UNSCRIPTED),
    ]
    dart = next(x for x in group.lines if x.title == "Fire Dart")
    assert dart.levels[2].damage == "40 Life, 1 Death Threshold"
    assert dart.summary == "no damage up to Fire Dart 2"
    known = ritual_groups(view, known_only=True)
    assert [x.title for x in known[0].lines] == ["Fire Dart", "Ignite / Combust"]
    assert ritual_groups(view, query="ignite")[0].lines[0].title == "Ignite / Combust"


def test_a_list_without_a_ritual_level(replayer: Replayer, engine: CostEngine):
    """Spells known with no ritual level for their School: no rituals (unskilled
    ones are left out), and the list is named; a School only next in the order
    isn't."""
    view = rituals(replayer, engine, SPELL, MAGE, *FIRE)
    assert (view.groups, view.without) == ([], ["Fire"])


def test_a_ceremony_covers_the_principles(replayer: Replayer, engine: CostEngine):
    """Religious Ceremony (Justice) covers the Justice list and its Principles',
    Life and Order (R244)."""
    priest = Created(race="Human", classes=["Priest"], cp=3000, path="Justice")
    ceremony = ritual("Justice", 0, SkillName.RELIGIOUS_CEREMONY)
    view = rituals(replayer, engine, MIRACLE, priest, ceremony)
    skill = f"{SkillName.RELIGIOUS_CEREMONY} (Justice)"
    assert [(g.casting_list, g.place, g.skill) for g in view.groups] == [
        ("Justice", "The Path", skill),
        ("Life", "Principle", skill),
        ("Order", "Principle", skill),
    ]


def test_a_guild_list_is_covered_in_the_guild(replayer: Replayer, engine: CostEngine):
    """A guild list extending a School is covered by its ritual level while the
    character is in the guild (R244)."""
    data = engine.dataset
    extra = next(
        c
        for c in data.castings
        if c.extends
        and c.guild is not None
        and c.guild_subtype is None
        and data.casting_list(c.extends[0]).casting_kind is SPELL
    )
    school = extra.extends[0]
    assert extra.guild is not None
    events: Sequence[Event] = [
        member(extra.guild, race="Human", classes=["Mage"], cp=3000),
        ritual(school, 0),
    ]
    view = rituals(replayer, engine, SPELL, *events)
    titles = [x.title for g in view.groups for x in g.lines]
    assert any(t.endswith(f"({extra.name})") for t in titles)


ADEPT_SWIFT = Buy(
    purchase=adept("Magic Adept", "Swift", casting_list="Fire", chain="Fire Dart")
)
MULTICAST = multicast("Fire", "Fire Dart 6", "Ignite")


def test_adepts_and_multicasts(replayer: Replayer, engine: CostEngine):
    """Magic Adepts show on the line of their chain, with their uses; Multicasts
    are listed with their castings (user, 2026-12-29)."""
    events = [MAGE, *FIRE, ADEPT_SWIFT, ADEPT_SWIFT, MULTICAST]
    view = instant_view(play(replayer, *events), engine, SPELL)
    assert [(x.entry, x.adepts) for x in view.lines] == [
        ("Fire Dart 6", [f"Swift {TIMES}2"]),
        ("Ignite", []),
    ]
    assert [c.parts for c in view.combined] == [["Fire Dart 6", "Ignite"]]
    assert view.combined_name == "Multicast"
    assert view.adepts_elsewhere == []
    miracles = instant_view(play(replayer, *events), engine, MIRACLE)
    assert (miracles.combined, miracles.combined_name) == ([], "Combined Prayer")


def test_schools_taken_together_share_a_place(replayer: Replayer, engine: CostEngine):
    """Magic (44): "A Pyromancer takes Fire Primary, Air & Earth Secondary, Light
    Tertiary": the Ritual view's headings give Air and Earth one place (they read
    Tertiary and Quaternary for Earth and Light)."""
    events = [
        MAGE,
        *(ritual(school, 0) for school in ("Fire", "Air", "Earth", "Light")),
    ]
    view = rituals(replayer, engine, SPELL, *events)
    assert [(g.casting_list, g.place) for g in view.groups] == [
        ("Fire", "Primary"),
        ("Air", "Secondary"),
        ("Earth", "Secondary"),
        ("Light", "Tertiary"),
    ]


def test_lists_in_the_order_learnt(replayer: Replayer, engine: CostEngine):
    """A Druid's Sects are listed in the order learnt, even once a guild reduction
    lowers a later one's surcharge (Weather came before Tree)."""
    weather = engine.dataset.casting_list("Weather").entries[0].name
    druid = member("Druids", ["Priest"], cp=100, path="Nature")
    replay = play(
        replayer,
        druid,
        casting("Animal", "Claw Hand 3"),
        casting("Tree", "Trip"),
        casting("Weather", weather),
        EarnCP(cp=200),
        ReduceSurcharge(casting_list="Weather"),
        ReduceSurcharge(casting_list="Weather"),  # early: a warning, but taken
    )
    order = replay.state.casting_order()
    assert order["Weather"] < order["Tree"]
    view = instant_view(replay, engine, MIRACLE)
    assert view.list_order == ["Animal", "Tree", "Weather"]


def test_a_list_the_rules_dont_have(replayer: Replayer, engine: CostEngine):
    """A held casting of a list the rules don't have is left out, not an error
    (the replay blocks one, so only a state made by hand holds it)."""
    replay = play(replayer, MAGE, *FIRE)
    lost = Owned(CastingPurchase(casting_list="Fier", entry="Fire Dart 2"), 0, 99)
    replay.state.owned.append(lost)
    view = instant_view(replay, engine, SPELL)
    assert (view.list_order, view.levels_known) == (["Fire"], 4)


def test_an_adept_for_a_line_not_shown(replayer: Replayer, engine: CostEngine):
    """An Adept for a chain no line known shows is listed apart, with the chain
    as written ("fire dart" was shown lower-cased)."""
    events = [MAGE, *castings("Fire", "Ignite"), ADEPT_SWIFT]
    view = instant_view(play(replayer, *events), engine, SPELL)
    assert view.adepts_elsewhere == ["Swift (Fire Dart, Fire)"]


def test_a_lines_adepts_in_the_order_bought(replayer: Replayer, engine: CostEngine):
    """On a line of two chains (Ignite / Combust), Adepts show in the order bought,
    whichever chain they're for (they followed the chains' set order, which
    changes from run to run)."""
    events = [
        MAGE,
        *castings("Fire", "Ignite", "Combust 2"),
        Buy(
            purchase=adept("Magic Adept", "Swift", casting_list="Fire", chain="Combust")
        ),
        Buy(
            purchase=adept(
                "Magic Adept", "Extend Range", casting_list="Fire", chain="Ignite"
            )
        ),
    ]
    view = instant_view(play(replayer, *events), engine, SPELL)
    assert view.lines[0].adepts == ["Swift", "Extend Range"]


def test_a_line_shows_as_it_was_bought(replayer: Replayer, engine: CostEngine):
    """A line keeps its casting as bought, with the list it's priced under (a
    guild list extending several), for its skill tab to show it."""
    healer = member("Healers", ["Priest"], cp=300, path="Life")
    triage = CastingPurchase(
        casting_list="Healers (Triage)", entry="Triage 1", order_list="Life"
    )
    view = instant_view(play(replayer, healer, Buy(purchase=triage)), engine, MIRACLE)
    assert [line.purchase for line in view.lines] == [triage]
