"""Forms need their primary School / Sect; Lethal Strike, Backstab and Sniping
Specialisation and the Paths of Life, Justice and Freedom exclude each other."""

import pytest

from tl_character_creator.character import (
    Buy,
    ChangePath,
    Character,
    CharacterCheck,
    Created,
    Event,
    Replay,
    Replayer,
)
from tl_character_creator.engine import (
    CastingPurchase,
    CostEngine,
    Severity,
    SkillPurchase,
)
from tl_character_creator.rules import DataSet, load_curation, load_dataset


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def replayer(data: DataSet) -> Replayer:
    return Replayer(data, CostEngine(data, load_curation()))


def play(replayer: Replayer, *events: Event) -> Replay:
    """Replay a timeline."""
    return replayer.replay(Character(name="Test", events=list(events)))


def checks(replay: Replay, index: int) -> list[tuple[str, Severity]]:
    """One event's own findings as (check, severity) pairs (not the engine's)."""
    own = {c.value for c in CharacterCheck}
    return [
        (f.check, f.severity) for f in replay.results[index].findings if f.check in own
    ]


def casting(casting_list: str, entry: str) -> Buy:
    """Buy a spell or miracle."""
    return Buy(purchase=CastingPurchase(casting_list=casting_list, entry=entry))


def skill(name: str) -> Buy:
    """Buy a skill."""
    return Buy(purchase=SkillPurchase(skill=name))


PRIMARY = (CharacterCheck.PRIMARY_ONLY, Severity.BLOCK)
BARRED = (CharacterCheck.PATH_RESTRICTION, Severity.BLOCK)


# Forms ------------------------------------------------------------------------------


def test_forms_name_their_primary_list(data: DataSet) -> None:
    """Every Form's description: "X Form can only be learnt and cast if X is the
    primary School / Sect"."""
    found = {
        description.title.split()[0]: description.primary_only
        for casting_list in data.castings
        for description in casting_list.descriptions
        if description.primary_only is not None
    }
    assert found == {
        "Fire": "Fire",
        "Earth": "Earth",
        "Water": "Water",
        "Air": "Air",
        "Light": "Light",
        "Dark": "Dark",
        "Tree": "Tree",
        "Were": "Animal",
        "Cloud": "Weather",
        "Seasonal": "Seasonal",
        "Dire": "Death",
    }


def test_a_school_form_needs_the_primary_school(replayer: Replayer) -> None:
    """522: "Fire Form can only be learnt and cast if Fire is the primary School"."""
    mage = Created(race="Human", classes=["Mage"], cp=2000)
    fire = play(
        replayer, mage, casting("Fire", "Ignite"), casting("Fire", "Fire Form 1")
    )
    assert PRIMARY not in checks(fire, 2)
    earth_first = play(
        replayer,
        mage,
        casting("Earth", "Mend (T)"),
        casting("Fire", "Ignite"),
        casting("Fire", "Fire Form 1"),
    )
    assert PRIMARY in checks(earth_first, 3)


def test_a_sect_form_needs_the_primary_sect(replayer: Replayer) -> None:
    """528: "Tree Form can only be learnt and cast if Tree is the primary Sect"."""
    druid = Created(race="Elf", classes=["Priest"], cp=2000)
    tree = play(
        replayer, druid, casting("Tree", "Trip"), casting("Tree", "Tree Form 1")
    )
    assert PRIMARY not in checks(tree, 2)
    animal_first = play(
        replayer,
        druid,
        casting("Animal", "Claw Hand 3"),
        casting("Tree", "Trip"),
        casting("Tree", "Tree Form 1"),
    )
    assert PRIMARY in checks(animal_first, 3)


# Lethal Strike and the Paths --------------------------------------------------------


def test_path_restrictions_are_data(data: DataSet) -> None:
    """529: the three skills that "cannot be taken by characters who follow the Path
    of Life, Justice or Freedom"."""
    found = {r.skill: r.paths for r in data.path_restrictions}
    assert found == {
        "Lethal Strike": ["Life", "Justice", "Freedom"],
        "Backstab Specialisation": ["Life", "Justice", "Freedom"],
        "Sniping Specialisation": ["Life", "Justice", "Freedom"],
    }


def test_followers_of_life_cant_take_lethal_strike(replayer: Replayer) -> None:
    """529: "cannot be taken by characters who follow the Path of Life, Justice or
    Freedom"; Backstab Proficiency is allowed, Specialisation isn't."""
    follower = Created(race="Human", classes=["Scout"], cp=400, path="Life")
    replay = play(
        replayer,
        follower,
        skill("Dagger Proficiency"),
        skill("Lethal Strike"),
        skill("Backstab Proficiency"),
        skill("Backstab Specialisation"),
    )
    assert BARRED in checks(replay, 2)
    assert BARRED not in checks(replay, 3)
    assert BARRED in checks(replay, 4)
    death = follower.model_copy(update={"path": "Death"})
    allowed = play(replayer, death, skill("Dagger Proficiency"), skill("Lethal Strike"))
    assert BARRED not in checks(allowed, 2)


def test_lethal_strike_bars_following_life_later(replayer: Replayer) -> None:
    """529: "a character cannot follow the Path of Life, Justice or Freedom once they
    have taken this adept": by a first miracle or a Path change."""
    scout = Created(race="Human", classes=["Scout"], cp=400)
    lethal = [skill("Dagger Proficiency"), skill("Lethal Strike")]
    first_miracle = play(replayer, scout, *lethal, casting("Life", "Discern Death"))
    assert BARRED in checks(first_miracle, 3)
    order = play(replayer, scout, *lethal, casting("Order", "Discern Chaos"))
    assert BARRED not in checks(order, 3)
    changed = play(
        replayer,
        scout.model_copy(update={"path": "Order"}),
        *lethal,
        ChangePath(path="Justice"),
    )
    assert BARRED in checks(changed, 3)
