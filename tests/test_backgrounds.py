"""Backgrounds and background skills (Backgrounds page)."""

import pytest

from tl_character_creator.character import (
    Buy,
    Character,
    CharacterCheck,
    ChooseBackground,
    Created,
    Event,
    GrantFree,
    Replay,
    Replayer,
)
from tl_character_creator.character.events import FreeSource
from tl_character_creator.engine import (
    BackgroundDetail,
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


def skill(name: str, level: int = 0) -> SkillPurchase:
    """A background skill at a level (0 Proficiency, 1 Expertise, 2 Mastery)."""
    detail = BackgroundDetail(name=name)
    return SkillPurchase(skill="Background Skills", level=level, detail=detail)


def free(name: str, level: int = 0) -> GrantFree:
    """A free background skill level."""
    return GrantFree(purchase=skill(name, level), source=FreeSource.BACKGROUND)


SCOUT = Created(race="Human", classes=["Scout"], cp=100)
FREE_SKILL = (CharacterCheck.FREE_SKILL, Severity.WARNING)


def test_the_background_table_is_data(data: DataSet) -> None:
    """582: the Backgrounds page's table, a Yes / No column per background."""
    assert [b.name for b in data.backgrounds] == [
        "Villager",
        "Townsfolk",
        "Cityfolk",
        "Military Brat",
        "Apprentice",
        "Guild Orphan",
        "Minor Nobility",
        "Nomad",
    ]
    assert "Sailing" in data.background("Nomad").skills
    assert "Sailing" not in data.background("Cityfolk").skills
    assert len(data.background_skills) == 27


def test_a_background_is_chosen_once(replayer: Replayer) -> None:
    """ "A character may choose their Background at any time, but it may not be
    changed once chosen.\""""
    replay = play(
        replayer,
        SCOUT,
        ChooseBackground(background="Nomad"),
        ChooseBackground(background="Nomad"),
        ChooseBackground(background="Villager"),
        ChooseBackground(background="Pirate"),
    )
    assert checks(replay, 2) == []
    assert checks(replay, 3) == [(CharacterCheck.BACKGROUND, Severity.BLOCK)]
    assert checks(replay, 4) == [(CharacterCheck.BACKGROUND, Severity.BLOCK)]
    assert replay.state.background == "Nomad"


def test_free_skills_come_from_the_background(replayer: Replayer) -> None:
    """Free skills are ones "their background has access to"; bought ones "can be
    from any background" (Ketch, Ivan)."""
    none = play(replayer, SCOUT, free("Carpentry"))
    assert checks(none, 1) == [FREE_SKILL]  # no background chosen yet
    replay = play(
        replayer,
        SCOUT,
        ChooseBackground(background="Nomad"),
        free("Sailing"),
        free("Carpentry"),
        Buy(purchase=skill("Masonry")),
    )
    assert checks(replay, 2) == []
    assert checks(replay, 3) == [FREE_SKILL]  # not a Nomad skill
    assert checks(replay, 4) == []  # bought: any background


def test_background_skill_levels(replayer: Replayer) -> None:
    """Three levels, Proficiency, Expertise and Mastery, each bought or chosen in
    turn; the names are the table's (R124)."""
    replay = play(
        replayer,
        SCOUT,
        Buy(purchase=skill("Riding", 1)),
        Buy(purchase=skill("Riding")),
        Buy(purchase=skill("Riding")),
        Buy(purchase=skill("Riding", 3)),
        Buy(purchase=skill("Underwater Basket Weaving")),
    )
    assert checks(replay, 1) == [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert checks(replay, 2) == []
    assert checks(replay, 3) == [(CharacterCheck.DUPLICATE, Severity.BLOCK)]
    assert (CharacterCheck.DETAIL, Severity.BLOCK) in checks(replay, 4)
    assert (CharacterCheck.DETAIL, Severity.BLOCK) in checks(replay, 5)
