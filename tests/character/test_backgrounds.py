"""Backgrounds and background skills (Backgrounds page)."""

from tests.helpers import background, checks, free, free_background, play
from tl_character_creator.character import (
    Buy,
    CharacterCheck,
    ChooseBackground,
    Created,
    Replayer,
)
from tl_character_creator.engine import (
    Severity,
)
from tl_character_creator.rules import DataSet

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
    none = play(replayer, SCOUT, free_background("Carpentry"))
    assert checks(none, 1) == [FREE_SKILL]  # no background chosen yet
    replay = play(
        replayer,
        SCOUT,
        ChooseBackground(background="Nomad"),
        free_background("Sailing"),
        free_background("Carpentry"),
        Buy(purchase=background("Masonry")),
    )
    assert checks(replay, 2) == []
    assert checks(replay, 3) == [FREE_SKILL]  # not a Nomad skill
    assert checks(replay, 4) == []  # bought: any background


def test_carabas_four_free_skills_at_rank_2(replayer: Replayer) -> None:
    """582, Carabas, a Marquis' grandson (Minor Nobility), wants Swimming, Gambling,
    Riding, Scribing and Accounting: "too many skills to start at rank 2.0 for free, so
    in the end he just has Scribe Proficiency and Accounting Proficiency". The example
    looks wrong: all five are Minor Nobility skills and 4 are free at Rank 2, so 4 of
    them are free and only the 5th is too many; Scribing and Accounting alone are
    fine."""
    carabas = Created(race="Human", classes=["Scout"], background="Minor Nobility")
    wanted = ("Swimming", "Gambling", "Riding", "Scribing", "Accounting")
    replay = play(replayer, carabas, *[free_background(name) for name in wanted])
    assert [checks(replay, i) for i in range(1, 5)] == [[], [], [], []]
    assert checks(replay, 5) == [FREE_SKILL]
    two = play(
        replayer, carabas, free_background("Scribing"), free_background("Accounting")
    )
    assert two.unapproved == []
    assert two.blocked == []


def test_ivan_buys_two_more_skills(replayer: Replayer) -> None:
    """582: Ivan, from a mining village (Villager), takes "Masonry Proficiency and
    Accounting Proficiency at a cost of 10 points ... in addition to his 4 free
    Background skills": 5 CP each, from any background (R15)."""
    ivan = Created(race="Human", classes=["Warrior"], background="Villager")
    village = [
        free_background(name) for name in ("Mining", "Climbing", "Cooking", "Swimming")
    ]
    bought = [Buy(purchase=background(name)) for name in ("Masonry", "Accounting")]
    replay = play(replayer, ivan, *village, *bought)
    assert replay.unapproved == []
    assert replay.blocked == []
    assert [r.cost for r in replay.results[5:]] == [5, 5]


def test_ketch_chooses_a_background_later(replayer: Replayer) -> None:
    """582: "Ketch is a rank 40ish Justice priest who never chose a background ... He
    can choose his free skill as Carpentry Proficiency now, as long as he is from a
    background that has Carpentry" (e.g. Villager)."""
    ketch = Created(race="Human", classes=["Priest"], path="Justice", cp=400)
    replay = play(
        replayer,
        ketch,
        ChooseBackground(background="Villager"),
        free_background("Carpentry"),
    )
    assert checks(replay, 1) == []
    assert checks(replay, 2) == []


def test_background_skill_levels(replayer: Replayer) -> None:
    """Three levels, Proficiency, Expertise and Mastery, each bought or chosen in
    turn; the names are the table's (R124)."""
    replay = play(
        replayer,
        SCOUT,
        Buy(purchase=background("Riding", 1)),
        Buy(purchase=background("Riding")),
        Buy(purchase=background("Riding")),
        Buy(purchase=background("Riding", 3)),
        Buy(purchase=background("Underwater Basket Weaving")),
    )
    assert checks(replay, 1) == [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert checks(replay, 2) == []
    assert checks(replay, 3) == [(CharacterCheck.DUPLICATE, Severity.BLOCK)]
    assert (CharacterCheck.DETAIL, Severity.BLOCK) in checks(replay, 4)
    assert (CharacterCheck.DETAIL, Severity.BLOCK) in checks(replay, 5)


def test_a_level_past_mastery_is_blocked_as_one(replayer: Replayer) -> None:
    """A level the table doesn't have (e.g. a typo in a file) is blocked as such,
    and nothing more is asked of it (two past Mastery stopped the replay, looking
    for the level below)."""
    levels = (3, 4, 7)
    replay = play(
        replayer, SCOUT, *(Buy(purchase=background("Riding", n)) for n in levels)
    )
    for index in range(1, len(levels) + 1):
        assert checks(replay, index) == [(CharacterCheck.DETAIL, Severity.BLOCK)]


def test_hunter_gatherer_counts_as_in_background_for_amazons(
    replayer: Replayer, data: DataSet
) -> None:
    """Amazons (and Barbarians) "always treat [Hunter-Gatherer] as an in Background
    skill for the purposes of free Background skills": a free level of it is fine
    whatever the background (it warned, the background not having it); another
    background's skill still warns."""
    townsfolk = next(b for b in data.backgrounds if "Hunter-Gatherer" not in b.skills)
    amazon = Created(
        race="Amazon", classes=["Outrider"], cp=100, background=townsfolk.name
    )
    other = next(n for n in data.background_skills if n not in townsfolk.skills)
    replay = play(
        replayer,
        amazon,
        free_background("Hunter-Gatherer"),
        free_background(other),
    )
    assert FREE_SKILL not in checks(replay, 1)
    assert FREE_SKILL in checks(replay, 2)


def test_an_amazons_free_background_level_is_hunter_gatherer_proficiency(
    replayer: Replayer,
) -> None:
    """The Amazons' free background level is "the Hunter-gatherer Background skill
    at Proficiency": not another skill, nor another level (any was taken)."""
    amazon = Created(race="Amazon", classes=["Outrider"], cp=100)
    for wrong in (background("Riding"), background("Hunter-Gatherer", 1)):
        assert FREE_SKILL in checks(play(replayer, amazon, free(wrong)), 1)

    hunter = free(background("Hunter-Gatherer"))
    assert FREE_SKILL not in checks(play(replayer, amazon, hunter), 1)
