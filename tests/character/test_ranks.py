"""Guild ranks: promotions and demotions, bonus CP, officer bonuses and equipment, and
bought commissions."""

from tests.helpers import all_checks, play
from tl_character_creator.character import (
    CharacterCheck,
    Created,
    Demoted,
    EarnCP,
    Event,
    GuildJoining,
    JoinGuild,
    LeaveGuild,
    MakeChoice,
    Promoted,
    Replay,
    Replayer,
    character_sheet,
)
from tl_character_creator.engine import (
    CostEngine,
    Severity,
)


def sheet_names(replay: Replay, engine: CostEngine) -> list[tuple[str, int | None]]:
    """The character sheet's entries as (name, uses per day)."""
    return [
        (e.name, e.uses_per_day) for e in character_sheet(replay.state, engine).entries
    ]


def test_promotions_give_bonus_cp(replayer: Replayer) -> None:
    """Defenders page: promotions give bonus CP (Corporal 5, Sergeant 10), kept after
    leaving; a title before its usual Guild Rank is a note; an unknown title (e.g.
    Admiral), or a promotion with no guild, is blocked."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=200, joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        Promoted(title="Admiral"),
        LeaveGuild(),
    )
    assert all_checks(replay, 1) == []
    assert all_checks(replay, 2) == [(CharacterCheck.RANK_DUE, Severity.NOTE)]
    assert all_checks(replay, 3) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    assert replay.state.cp_bonus == 15  # kept after leaving
    assert replay.state.ranks.gained == ["Corporal", "Sergeant"]
    loner = play(
        replayer, Created(race="Human", classes=["Warrior"]), Promoted(title="Corporal")
    )
    assert all_checks(loner, 1) == [(CharacterCheck.GUILD, Severity.BLOCK)]


def test_bonus_cp_dont_count_for_rank(replayer: Replayer) -> None:
    """518, NCO Ranks: "Marduk is Rank 50, at Guild Rank 45, he becomes a Sergeant, and
    is awarded 10 bonus CPs ... However, he is still counted as being Rank 50 (Guild
    Rank 45)"."""
    marduk = play(
        replayer,
        Created(race="Human", classes=["Warrior"], cp=50),
        JoinGuild(guild="Guards"),  # at Rank 5
        EarnCP(cp=450),
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
    )
    assert all_checks(marduk, 4) == []
    assert (marduk.state.rank, marduk.state.guild_rank) == (50, 45)
    assert marduk.state.cp_bonus == 15  # the Corporal's 5 and the Sergeant's 10


def test_defender_title_and_rank_abilities(
    replayer: Replayer, engine: CostEngine
) -> None:
    """A Sergeant's abilities replace the Corporal's; officer abilities follow the
    chosen style."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=500, joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        MakeChoice(choice="defender_officer_style", option="Bravado"),
    )
    assert all_checks(replay, 3) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    sheet = character_sheet(replay.state, engine)
    assert sheet.title == "Guard Sergeant"
    names = [(e.name, e.uses_per_day) for e in sheet.entries]
    assert ("Remove Fear (R)", 2) in names  # Sergeant's, not Corporal's 1/day
    assert ("Remove Fear (R)", 1) not in names
    left = play(replayer, guard, Promoted(title="Corporal"), LeaveGuild())
    assert (
        character_sheet(left.state, engine).entries == []
    )  # rank abilities are [LOSE]


def test_officer_bonuses_come_one_title_late(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Defenders page, Kelvor: a Sergeant who becomes a Lieutenant gains nothing; as a
    Captain he gains the Lieutenant bonuses, as an Overcaptain the Captain's, always one
    title behind. He keeps the Sergeant bonuses (user rulings)."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=800, joins=GuildJoining(guild="Guards")
    )
    events: list[Event] = [
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        MakeChoice(choice="defender_officer_style", option="Inspire"),
        Promoted(title="Lieutenant"),
    ]
    lieutenant = play(replayer, *events)
    assert all_checks(lieutenant, 4) == [
        (CharacterCheck.RANK_REQUEST, Severity.WARNING)
    ]
    assert character_sheet(lieutenant.state, engine).title == "Guard Lieutenant"
    names = sheet_names(lieutenant, engine)
    assert ("Remove Fear (R)", 2) in names
    assert not any(name.startswith("Inspire") for name, _ in names)
    assert not any(name.startswith("Superior") for name, _ in names)
    captain = play(replayer, *events, Promoted(title="Captain"))
    names = sheet_names(captain, engine)
    assert ("Inspire: Willpower 1", 1) in names  # the Lieutenant's
    assert ("Remove Fear (R)", 2) in names  # the Sergeant's, kept
    assert captain.state.cp_bonus == 15  # Corporal 5 + Sergeant 10
    overcaptain = play(
        replayer, *events, Promoted(title="Captain"), Promoted(title="Overcaptain")
    )
    names = sheet_names(overcaptain, engine)
    assert ("Inspire: Willpower 1", 2) in names  # the Captain's
    gifts = [name for name, _ in names if name.startswith("Superior")]
    assert len(gifts) == 2  # Lieutenant's and Captain's gifts add up (user ruling)


def test_equipment_gifts_add_up_and_go_on_demotion(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Defenders page: each new officer rank gives a piece of equipment (they add up,
    user ruling); on demotion it's taken back, and given back on re-promotion."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=1200, joins=GuildJoining(guild="Guards")
    )
    officer: list[Event] = [
        guard,
        Promoted(title="Lieutenant"),
        Promoted(title="Captain"),
        Promoted(title="Overcaptain"),
    ]

    def gifts(*events: Event) -> list[str]:
        """The equipment on the character sheet after these events."""
        return [
            e.name
            for e in character_sheet(play(replayer, *events).state, engine).entries
            if e.kind == "equipment"
        ]

    assert len(gifts(*officer)) == 3  # Superior, Superior, Master
    assert any(g.startswith("Master") for g in gifts(*officer))
    demoted = [*officer, Demoted(title="Captain")]
    assert len(gifts(*demoted)) == 2
    assert len(gifts(*demoted, Promoted(title="Overcaptain"))) == 3


def test_bonus_cp_once_per_title(replayer: Replayer) -> None:
    """Defenders page, Marduk: demoted to Corporal and promoted to Sergeant again, he
    doesn't get the 10 bonus CP again."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=500, joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        Demoted(title="Corporal"),
        Promoted(title="Sergeant"),
        Demoted(title="Lead Sergeant"),
        Demoted(title="Lieutenant"),
    )
    assert replay.state.cp_bonus == 15
    assert replay.state.ranks.held == {
        "Non Commissioned Officer (NCO) Ranks": "Sergeant"
    }
    assert all_checks(replay, 5) == [
        (CharacterCheck.GUILD, Severity.BLOCK)
    ]  # not lower
    assert all_checks(replay, 6) == [
        (CharacterCheck.GUILD, Severity.BLOCK)
    ]  # none held


def test_a_promotion_must_be_to_a_higher_title(replayer: Replayer) -> None:
    """A promotion to the title held, or one below it, is blocked and changes nothing:
    dropping a title is a demotion."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=500, joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        Promoted(title="Sergeant"),
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
    )
    assert all_checks(replay, 2) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    assert all_checks(replay, 3) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    held = replay.state.ranks.held
    assert held == {"Non Commissioned Officer (NCO) Ranks": "Sergeant"}
    assert replay.state.cp_bonus == 10  # the Sergeant's, once


def test_demotion_drops_the_abilities(replayer: Replayer, engine: CostEngine) -> None:
    """Demoted from Sergeant to Corporal, a Guard has the Corporal's abilities (e.g.
    Remove Fear (R) once a day) and title again."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=500, joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        Demoted(title="Corporal"),
    )
    assert ("Remove Fear (R)", 1) in sheet_names(replay, engine)
    assert character_sheet(replay.state, engine).title == "Guard Corporal"


def test_bought_commission(replayer: Replayer, engine: CostEngine) -> None:
    """Defenders page, Issuis: a bought commission has no minimum Guild Rank and no
    superior equipment, and later promotions must be bought too."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=100, joins=GuildJoining(guild="Guards")
    )
    style = MakeChoice(choice="defender_officer_style", option="Self Preservation")
    replay = play(
        replayer,
        guard,
        style,
        Promoted(title="Lieutenant", bought=True),
        Promoted(title="Captain"),
        Promoted(title="Corporal", bought=True),
    )
    assert all_checks(replay, 2) == [
        (CharacterCheck.RANK_DUE, Severity.NOTE),  # costs at least 45 Groats
        (CharacterCheck.RANK_REQUEST, Severity.WARNING),
    ]
    assert "45 Groats" in replay.results[2].findings[0].message
    assert all_checks(replay, 3) == [
        (CharacterCheck.BOUGHT_RANK, Severity.WARNING),
        (CharacterCheck.RANK_DUE, Severity.NOTE),
        (CharacterCheck.RANK_REQUEST, Severity.WARNING),
    ]
    assert (CharacterCheck.GUILD, Severity.BLOCK) in all_checks(replay, 4)
    lieutenant = play(replayer, guard, style, Promoted(title="Lieutenant", bought=True))
    kinds = [e.kind for e in character_sheet(lieutenant.state, engine).entries]
    assert "equipment" not in kinds
    assert "ability" in kinds  # Self Preservation: Dexterity 1


def test_bought_overcaptain_commission(replayer: Replayer) -> None:
    """518, Self Preservation: "Issuis could buy an Overcaptain's Commission by
    spending 100 Groats" (at Guild Rank 5). Groats themselves aren't tracked."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=50, joins=GuildJoining(guild="Guards")
    )
    style = MakeChoice(choice="defender_officer_style", option="Self Preservation")
    replay = play(replayer, guard, style, Promoted(title="Overcaptain", bought=True))
    assert all_checks(replay, 2) == [
        (CharacterCheck.RANK_DUE, Severity.NOTE),
        (CharacterCheck.RANK_REQUEST, Severity.WARNING),
    ]
    assert "at least 100 Groats" in replay.results[2].findings[0].message


def test_officer_style_change_restarts_at_lieutenant(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Defenders page: a changed style starts with the Lieutenant ability and improves
    with every title; after a second change, with every other title (user ruling)."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=1500, joins=GuildJoining(guild="Guards")
    )
    inspire = MakeChoice(choice="defender_officer_style", option="Inspire")
    preserve = MakeChoice(choice="defender_officer_style", option="Self Preservation")
    officer: list[Event] = [
        guard,
        inspire,
        Promoted(title="Lieutenant"),
        Promoted(title="Captain"),
        Promoted(title="Overcaptain"),
    ]

    def style(*events: Event) -> list[tuple[str, int | None]]:
        """The officer style abilities on the sheet, as (name, uses per day), after the
        officer's events and these."""
        names = sheet_names(play(replayer, *officer, *events), engine)
        return [n for n in names if n[0].startswith(("Inspire", "Self"))]

    assert style() == [("Inspire: Willpower 1", 2), ("Inspire: Toughness 1", 1)]
    assert style(preserve) == [("Self Preservation: Dexterity 1", 1)]
    major = Promoted(title="Lieutenant-Major")
    assert ("Self Preservation: Toughness 1", 1) in style(preserve, major)  # Captain's
    twice = [preserve, inspire, major]
    assert style(*twice) == [("Inspire: Willpower 1", 1)]  # every other title
    assert style(*twice, Promoted(title="Major")) == [("Inspire: Willpower 1", 2)]


def test_a_demotion_lowers_the_title_due_next(replayer: Replayer) -> None:
    """An officer's bonuses come one title late; demoted from Overcaptain to Captain
    and promoted again, he still has the Captain's bonuses, not the Overcaptain's
    (the title due next drops with the demotion)."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=800, joins=GuildJoining(guild="Guards")
    )
    officer: list[Event] = [
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        MakeChoice(choice="defender_officer_style", option="Inspire"),
        Promoted(title="Lieutenant"),
        Promoted(title="Captain"),
        Promoted(title="Overcaptain"),
    ]
    track = "Commissioned Officer (CO) Ranks"
    demoted = play(replayer, *officer, Demoted(title="Captain"))
    assert demoted.state.ranks.pending.get(track) == "Captain"
    again = play(
        replayer, *officer, Demoted(title="Captain"), Promoted(title="Overcaptain")
    )
    assert again.state.ranks.bonus.get(track) == "Captain"


def test_one_title_at_a_time(replayer: Replayer) -> None:
    """518, Kelvor "requests transfer to become a CO": a Lieutenant is no longer a
    Sergeant (no NCO demotion after it), but keeps the Sergeant's bonuses (R95,
    R248)."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=500, joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        Promoted(title="Corporal"),
        Promoted(title="Sergeant"),
        Promoted(title="Lieutenant"),
        Demoted(title="Corporal"),
    )
    assert replay.state.ranks.held == {"Commissioned Officer (CO) Ranks": "Lieutenant"}
    assert replay.state.ranks.bonus == {
        "Non Commissioned Officer (NCO) Ranks": "Sergeant"
    }
    assert all_checks(replay, 4) == [(CharacterCheck.GUILD, Severity.BLOCK)]


def test_a_demotion_to_private(replayer: Replayer, engine: CostEngine) -> None:
    """No title is a Private (R248): a Captain demoted to Private loses the
    officer bonuses and equipment, not the bonus CP; a Private can't be demoted."""
    guard = Created(
        race="Human", classes=["Warrior"], cp=800, joins=GuildJoining(guild="Guards")
    )
    style = MakeChoice(choice="defender_officer_style", option="Inspire")
    replay = play(
        replayer,
        guard,
        style,
        Promoted(title="Lieutenant"),
        Promoted(title="Captain"),
        Demoted(title="Private"),
        Demoted(title="Private"),
    )
    ranks = replay.state.ranks
    assert (ranks.held, ranks.bonus, ranks.equipment) == ({}, {}, [])
    assert character_sheet(replay.state, engine).title is None
    assert all_checks(replay, 4) == []
    assert all_checks(replay, 5) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    nco = play(replayer, guard, Promoted(title="Corporal"), Demoted(title="Private"))
    assert (nco.state.ranks.held, nco.state.cp_bonus) == ({}, 5)
