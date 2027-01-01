"""Titles on the sheet: by Guild Rank, the Towers' mage names, a Druid's chosen name,
and no Artisan title (R146, R147, R250)."""

from tests.helpers import play
from tl_character_creator.character import (
    Buy,
    CharacterCheck,
    Created,
    EarnCP,
    Event,
    GuildJoining,
    JoinGuild,
    LeaveGuild,
    NameTitle,
    Promoted,
    Replay,
    Replayer,
)
from tl_character_creator.character.abilities import character_sheet
from tl_character_creator.engine import CastingPurchase, CostEngine, Severity
from tl_character_creator.rules import DataSet
from tl_character_creator.rules.castings import CastingListKind


def title(replayer: Replayer, engine: CostEngine, *events: Event) -> str | None:
    """The sheet's title after a timeline."""
    return character_sheet(play(replayer, *events).state, engine).title


def findings(replay: Replay, index: int) -> list[tuple[str, Severity]]:
    """One event's title findings as (check, severity) pairs."""
    return [
        (f.check, f.severity)
        for f in replay.results[index].findings
        if f.check == CharacterCheck.TITLE
    ]


TOWERS_MAGE = Created(
    race="Human", classes=["Mage"], joins=GuildJoining(guild="Towers")
)  # Rank 2
DRUID = Created(
    race="Human", classes=["Priest"], path="Nature", joins=GuildJoining(guild="Druids")
)
FIRE = Buy(purchase=CastingPurchase(casting_list="Fire", entry="Ignite"))


def test_every_school_has_a_mage_name(data: DataSet) -> None:
    """44: the Types of Mage table, read without its footnote marks."""
    names = {
        c.name: c.mage_name
        for c in data.castings
        if c.list_kind is CastingListKind.SCHOOL
    }
    assert names["General"] == "Metamancer"
    assert names["Fire"] == "Pyromancer"
    assert names["Dark"] == "Nyxomancer"
    assert names["Spellsword"] == "Spellsword"
    assert None not in names.values()


def test_towers_titles_name_the_primary_school(
    replayer: Replayer, engine: CostEngine
) -> None:
    """ "<x> up to Guild Rank 20, High <x> up to Guild Rank 50 and Arch <x> above Guild
    Rank 50. Where <x> is based on their Primary School"."""
    assert title(replayer, engine, TOWERS_MAGE) is None  # no school yet
    assert title(replayer, engine, TOWERS_MAGE, FIRE) == "Pyromancer"
    high = title(replayer, engine, TOWERS_MAGE, FIRE, EarnCP(cp=200))  # Guild Rank 22
    assert high == "High Pyromancer"
    arch = title(replayer, engine, TOWERS_MAGE, FIRE, EarnCP(cp=500))  # Guild Rank 52
    assert arch == "Arch Pyromancer"


def test_artisans_have_no_title_yet(replayer: Replayer, engine: CostEngine) -> None:
    """R147: Artisan titles go by the best item made, which isn't modelled."""
    artisan = Created(
        race="Human", classes=["Warrior"], joins=GuildJoining(guild="Artisans")
    )
    assert title(replayer, engine, artisan) is None


def test_a_druid_takes_a_name_in_the_title(
    replayer: Replayer, engine: CostEngine
) -> None:
    """488: "Above Guild Rank 10, they can choose a particular tree, taking the name of
    the tree in their title (e.g. Oak Druid, Elm Druid)": free text (R146)."""
    replay = play(replayer, DRUID, EarnCP(cp=100), NameTitle(name="Oak"))  # GR 12
    assert findings(replay, 2) == []
    assert character_sheet(replay.state, engine).title == "Oak Druid"
    later = play(replayer, DRUID, EarnCP(cp=100), NameTitle(name="Oak"), EarnCP(cp=900))
    assert character_sheet(later.state, engine).title == "Oak Hierophant"


def test_a_druid_name_before_guild_rank_10_needs_approval(replayer: Replayer) -> None:
    """The name is taken from Guild Rank 10, for every Sect (Weather: "At Guild Rank
    10"; R219): at Guild Rank 2 it's a warning to approve."""
    early = play(replayer, DRUID, NameTitle(name="Storm"))
    assert findings(early, 1) == [(CharacterCheck.TITLE, Severity.WARNING)]
    approved = play(
        replayer, DRUID, NameTitle(name="Storm", approved=[CharacterCheck.TITLE])
    )
    assert approved.unapproved == []
    at_ten = play(
        replayer, DRUID.model_copy(update={"cp": 100}), NameTitle(name="Storm")
    )
    assert findings(at_ten, 1) == []


def test_a_druid_chooses_the_name_once(replayer: Replayer, engine: CostEngine) -> None:
    """The name is chosen once in a membership (R250): a second is blocked and the
    first stays; a Druid who leaves and joins again chooses afresh."""
    again = play(
        replayer, DRUID, EarnCP(cp=100), NameTitle(name="Oak"), NameTitle(name="Elm")
    )
    assert findings(again, 3) == [(CharacterCheck.TITLE, Severity.BLOCK)]
    assert character_sheet(again.state, engine).title == "Oak Druid"
    rejoined = play(
        replayer,
        DRUID,
        EarnCP(cp=100),
        NameTitle(name="Oak"),
        LeaveGuild(),
        JoinGuild(guild="Druids"),
        EarnCP(cp=120),  # Guild Rank 12 again
        NameTitle(name="Elm"),
    )
    assert findings(rejoined, 6) == []
    assert character_sheet(rejoined.state, engine).title == "Elm Druid"


def test_other_titles_take_no_name(replayer: Replayer) -> None:
    """Only a title that takes a chosen name can have one: not the Towers', nor with no
    guild."""
    towers = play(replayer, TOWERS_MAGE, NameTitle(name="Oak"))
    assert findings(towers, 1) == [(CharacterCheck.TITLE, Severity.BLOCK)]
    unguilded = Created(race="Human", classes=["Mage"])
    alone = play(replayer, unguilded, NameTitle(name="Oak"))
    assert findings(alone, 1) == [(CharacterCheck.TITLE, Severity.BLOCK)]


def test_rank_titles_only_in_their_groups_guilds(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A Defender's rank title (its abilities are [LOSE]) isn't held in a guild
    outside the Defenders."""
    corporal = [
        Created(
            race="Human",
            classes=["Priest"],
            path="Life",
            joins=GuildJoining(guild="Guards"),
        ),
        Promoted(title="Corporal"),
    ]
    assert title(replayer, engine, *corporal) == "Guard Corporal"
    temple = [*corporal, LeaveGuild(), JoinGuild(guild="Temple of Life")]
    assert title(replayer, engine, *temple) == "Sage"


def test_a_change_of_branch_keeps_the_title(
    replayer: Replayer, engine: CostEngine
) -> None:
    """518: "Jack, a Guild Rank 22 Guard Corporal, changes class to Scout and joins the
    Pathfinders. His title becomes Pathfinder Corporal." Class changes were removed
    (R11): here Jack is a Scout already, and only the branch changes."""
    jack = [
        Created(
            race="Human", classes=["Scout"], cp=220, joins=GuildJoining(guild="Guards")
        ),
        Promoted(title="Corporal"),
    ]
    assert title(replayer, engine, *jack) == "Guard Corporal"
    pathfinder = [*jack, LeaveGuild(), JoinGuild(guild="Pathfinders")]
    assert play(replayer, *pathfinder).blocked == []
    assert title(replayer, engine, *pathfinder) == "Pathfinder Corporal"
