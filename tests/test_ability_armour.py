"""Abilities in use in the armour what-if: Greater Berserk Rage's Toughness (538), the
highest Sacrifice's Dexterity and Toughness (87, R230), Self Preservation's (518,
R229); and Seasonal Enhancement's seasons (68). Sacrifice's Strength in the weapon
what-if, if higher than the character's (R231)."""

from collections.abc import Sequence

import pytest

from tl_character_creator.character import (
    Buy,
    Character,
    Created,
    Event,
    GuildJoining,
    MakeChoice,
    Promoted,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.inventory import WeaponItem
from tl_character_creator.character.whatif import ArmourCase
from tl_character_creator.character.whatif.abilities import abilities_in_use
from tl_character_creator.engine import CastingPurchase, CostEngine, SkillPurchase
from tl_character_creator.rules import DataSet, load_curation
from tl_character_creator.rules.equipment import BodyLocation
from tl_character_creator.rules.stats import Stat


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    """The cost engine with the curated effects."""
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(engine: CostEngine) -> Replayer:
    """A replayer with that engine."""
    return Replayer(engine)


def what_if(
    replayer: Replayer, engine: CostEngine, events: Sequence[Event]
) -> list[ArmourCase]:
    """The sheet's armour with castings and abilities, for a timeline."""
    character = Character(name="Test", events=list(events))
    state = replayer.replay(character).state
    return character_sheet(state, engine).armour_with_castings


def chest(case: ArmourCase) -> int:
    """A row's Normal protection on the chest."""
    [location] = [
        loc for loc in case.armour.locations if loc.location is BodyLocation.CHEST
    ]
    return location.normal


def test_greater_rage_adds_two_toughness(
    replayer: Replayer, engine: CostEngine
) -> None:
    """538: Greater Berserk Rage: "An effective Toughness increase of 2": 2 Normal
    protection on every location, in a row with no duration. Berserk Rage adds no
    Toughness, so it has no armour row."""
    barbarian = Created(race="Barbarian", classes=["Berserker"], cp=400)
    [case] = what_if(replayer, engine, [barbarian])
    assert case.duration is None and case.castings == []
    assert case.abilities == [
        "Greater Berserk Rage (until no standing enemies are in sight): +2 Toughness"
    ]
    assert chest(case) == 2


def bladesinger(cp: int) -> Created:
    """A Bladesinger whose Guild Rank is about CP / 10."""
    return Created(
        race="Elf", classes=["Mage"], cp=cp, joins=GuildJoining(guild="Bladesingers")
    )


def test_only_the_highest_sacrifice(replayer: Replayer, engine: CostEngine) -> None:
    """87: "the Noble Sacrifice ability improves to Heroic Sacrifice" at Guild Rank 20,
    then to Supreme at 50: only the highest is shown (R230)."""
    [noble] = what_if(replayer, engine, [bladesinger(100)])
    assert noble.abilities[0].startswith("Noble Sacrifice (15 minutes")
    assert noble.abilities[0].endswith(": +2 Dexterity, +1 Toughness")
    [heroic] = what_if(replayer, engine, [bladesinger(300)])
    assert heroic.abilities[0].startswith("Heroic Sacrifice")
    assert (chest(heroic), heroic.armour.dexterity) == (2, 4)
    [supreme] = what_if(replayer, engine, [bladesinger(600)])
    assert supreme.abilities[0].endswith(": +8 Dexterity, +4 Toughness")


def test_self_preservation_all_together(replayer: Replayer, engine: CostEngine) -> None:
    """518: an Overcaptain has the Captain's "Self Preservation – Dexterity 1 – 1/day;
    Toughness 1 – 1/day", used together in one row (R229)."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=800, joins=GuildJoining(guild="Guards")
    )
    events: list[Event] = [
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        MakeChoice(choice="defender_officer_style", option="Self Preservation"),
        Promoted(title="Lieutenant"),
        Promoted(title="Captain"),
        Promoted(title="Overcaptain"),
    ]
    [case] = what_if(replayer, engine, events)
    assert case.abilities == [
        "Self Preservation (15 minutes): +1 Dexterity, +1 Toughness"
    ]
    assert (chest(case), case.armour.dexterity) == (1, 1)


def test_inspire_doesnt_help_the_officer(
    replayer: Replayer, engine: CostEngine
) -> None:
    """518: "The CO and other COs of at least the same title do not gain the
    benefits": an Inspire officer has no ability in use."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=800, joins=GuildJoining(guild="Guards")
    )
    events: list[Event] = [
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        MakeChoice(choice="defender_officer_style", option="Inspire"),
        Promoted(title="Lieutenant"),
        Promoted(title="Captain"),
    ]
    character = Character(name="Test", events=events)
    state = replayer.replay(character).state
    assert abilities_in_use(state, engine) == []


def test_berserk_rage_strength_is_unchanged(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Berserk Rage's Strength level is still found (the weapon what-if's rows)."""
    barbarian = Created(race="Barbarian", classes=["Berserker"], cp=200)
    state = replayer.replay(Character(name="Test", events=[barbarian])).state
    [rage] = abilities_in_use(state, engine)
    assert (rage.ability, rage.level(Stat.STRENGTH)) == ("Berserk Rage", 1)


def test_seasonal_enhancement_each_season(
    replayer: Replayer, engine: CostEngine
) -> None:
    """68: Seasonal Enhancement gives "the effects of the spell/miracle Dexterity <n>"
    in Spring, "Toughness <n>" in Winter; not both at once. Winter's Toughness 2 is
    the best for Normal protection."""
    priest = Created(race="Human", classes=["Priest"], cp=2000, path="Nature")
    enhancement = [
        Buy(purchase=CastingPurchase(casting_list="Seasonal", entry=f"{name} {n}"))
        for name, n in (("Seasonal Enhancement", 1), ("Seasonal Enhancement", 2))
    ]
    full = what_if(replayer, engine, [priest, *enhancement])[0]
    assert (full.duration, full.castings, chest(full)) == (
        "15 minutes",
        ["Seasonal Enhancement 2"],
        2,
    )
    assert full.armour.dexterity == 0  # Winter, not Spring as well


def strength_rows(
    replayer: Replayer, engine: CostEngine, events: Sequence[Event]
) -> dict[str, str]:
    """A 1H Sword's what-if rows without castings: each ability and the source of its
    Strength line."""
    character = Character(
        name="Test", events=list(events), inventory=[WeaponItem(weapon="1H Sword")]
    )
    sheet = character_sheet(replayer.replay(character).state, engine)
    [weapon] = sheet.weapons_with_castings
    return {
        case.abilities[0].split(" (")[0]: next(
            line.source
            for line in case.damage.lines
            if "Strength" in line.source or "Sacrifice" in line.source
        )
        for case in weapon.cases
        if case.abilities
    }


def test_sacrifice_strength_if_higher(replayer: Replayer, engine: CostEngine) -> None:
    """87: Sacrifice gives "Strength", Supreme Sacrifice "Quadruple Strength": each
    counts as the Bladesinger's Strength, the highest Noble line tier only (R230,
    R231)."""
    rows = strength_rows(replayer, engine, [bladesinger(600)])
    assert rows == {"Sacrifice": "Sacrifice", "Supreme Sacrifice": "Supreme Sacrifice"}


def test_sacrifice_strength_not_below_the_skill(
    replayer: Replayer, engine: CostEngine
) -> None:
    """With Double Strength already, Sacrifice's Strength doesn't count (R231); Noble
    Sacrifice's Double Strength doesn't raise it either."""
    strength = [
        Buy(purchase=SkillPurchase(skill=name))
        for name in ("Strength", "Double Strength")
    ]
    rows = strength_rows(replayer, engine, [bladesinger(100), *strength])
    assert rows == {"Sacrifice": "Strength", "Noble Sacrifice": "Strength"}
