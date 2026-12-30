"""Guild membership (race, Path, OutKingdom rules), Guild Rank, joining and leaving,
choices made later, and guild free skills."""

from tests.helpers import (
    GUARDS,
    WARDENS,
    all_checks,
    casting,
    free,
    free_background,
    play,
    skill,
)
from tl_character_creator.character import (
    Buy,
    ChangePath,
    CharacterCheck,
    Created,
    EarnCP,
    Event,
    FreeSource,
    GrantFree,
    GuildJoining,
    JoinGuild,
    LeaveGuild,
    MakeChoice,
    Replayer,
)
from tl_character_creator.engine import (
    ChoiceValue,
    Severity,
    SkillPurchase,
)
from tl_character_creator.engine.details import WeaponDetail
from tl_character_creator.rules import WeaponType
from tl_character_creator.rules.backgrounds import free_background_allowance
from tl_character_creator.rules.skill_names import MasteryStep, SkillChain, chain_step


def test_guild_rank_counts_from_joining(replayer: Replayer) -> None:
    """Guild Rank counts from joining (e.g. joined at Rank 17, now Rank 27: Guild Rank
    10); joined at creation, it equals Rank; with no guild there is none."""
    replay = play(replayer, Created(race="Human", classes=["Warrior"], cp=170))
    assert replay.state.guild_rank is None
    joined = play(
        replayer,
        Created(race="Human", classes=["Warrior"], cp=170),
        JoinGuild(guild="Guards"),
        EarnCP(cp=100),
    )
    assert joined.state.guild_rank == 10  # joined at Rank 17, now Rank 27
    founder = play(
        replayer,
        Created(race="Human", classes=["Warrior"], joins=GuildJoining(guild="Guards")),
    )
    assert founder.state.guild_rank == 2  # joined at creation: Guild Rank = Rank


def test_leaving_a_guild_ends_its_reductions(replayer: Replayer) -> None:
    """Leaving the Guards ends their half-cost armour (e.g. Plate Specialisation at the
    full 12); the guild is kept as a former one, and leaving with no guild is
    blocked."""
    replay = play(
        replayer,
        Created(
            race="Human",
            classes=["Warrior"],
            cp=100,
            joins=GuildJoining(guild="Guards"),
        ),
        skill("Plate Proficiency"),
        LeaveGuild(),
        skill("Plate Specialisation"),
        LeaveGuild(),
    )
    assert [replay.results[1].cost, replay.results[3].cost] == [3, 12]
    assert [g.membership.guild for g in replay.state.former_guilds] == ["Guards"]
    assert all_checks(replay, 4) == [(CharacterCheck.GUILD, Severity.BLOCK)]


def test_joining_needs_leaving_first(replayer: Replayer) -> None:
    """Joining a guild while still in another is blocked (the new one is recorded all
    the same)."""
    replay = play(
        replayer,
        Created(race="Human", classes=["Warrior"], joins=GuildJoining(guild="Guards")),
        JoinGuild(guild="Gladiators"),
    )
    assert all_checks(replay, 1) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    assert replay.state.guild is not None
    assert replay.state.guild.guild == "Gladiators"


def test_choices_made_later(replayer: Replayer) -> None:
    """A guild choice can be made after joining and applies to later purchases (e.g. the
    Pathfinders' Dagger chain halves Dagger Specialisation); an option the choice
    doesn't offer (Spear) is blocked."""
    replay = play(
        replayer,
        Created(
            race="Human", classes=["Scout"], joins=GuildJoining(guild="Pathfinders")
        ),
        skill("Dagger Proficiency"),
        MakeChoice(choice="pathfinder_weapon_chain", option="Dagger"),
        skill("Dagger Specialisation"),
        MakeChoice(choice="pathfinder_weapon_chain", option="Spear"),
    )
    assert [replay.results[1].cost, replay.results[3].cost] == [2, 2]  # 4 halved
    assert all_checks(replay, 4) == [(CharacterCheck.GUILD, Severity.BLOCK)]


def test_a_choice_the_guild_lacks_is_blocked_and_forgotten(
    replayer: Replayer,
) -> None:
    """A choice the guild doesn't have (e.g. a misspelt one in a saved file), with an
    option or a value, is blocked and leaves no trace: later purchases are priced as
    before."""
    created = Created(
        race="Human", classes=["Scout"], joins=GuildJoining(guild="Pathfinders")
    )
    replay = play(
        replayer,
        created,
        MakeChoice(choice="pathfinder_weapon_chian", option="Dagger"),
        MakeChoice(choice="no_such_choice", value=ChoiceValue(text="Dagger")),
        skill("Dagger Proficiency"),
    )
    without = play(replayer, created, skill("Dagger Proficiency"))
    assert all_checks(replay, 1) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    assert all_checks(replay, 2) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    assert replay.state.guild is not None
    assert replay.state.guild.choices == {}
    assert replay.state.guild.values == {}
    assert replay.results[3].cost == without.results[1].cost


def test_outkingdom_choices_go_to_the_class_section(replayer: Replayer) -> None:
    """An OutKingdom character's choice is made in their class section, which acts as
    their guild (e.g. an Amazon Battlestrider's Fabled Enemy)."""
    replay = play(
        replayer,
        Created(race="Amazon", classes=["Battlestrider"]),
        MakeChoice(choice="amazon_fabled_enemy", option="Undead"),
    )
    assert replay.results[1].findings == []
    assert replay.state.guild is not None
    assert replay.state.guild.guild == "Amazon Battlestrider"


def test_guild_race_requirement(replayer: Replayer) -> None:
    """Bladesingers page (87): members must be Elves; a Human joining is blocked,
    quoting the requirement."""
    human = play(
        replayer,
        Created(
            race="Human", classes=["Mage"], joins=GuildJoining(guild="Bladesingers")
        ),
    )
    assert all_checks(human, 0) == [(CharacterCheck.MEMBERSHIP, Severity.BLOCK)]
    assert human.results[0].findings[0].source == "be an Elf."
    elf = play(
        replayer,
        Created(race="Elf", classes=["Mage"], joins=GuildJoining(guild="Bladesingers")),
    )
    assert elf.results[0].findings == []


def test_temples_take_no_path_or_their_own(replayer: Replayer) -> None:
    """Guilds page: "You may only join that guild if you follow that Path(s) OR you
    have no Path" (R210): a Temple takes a character with no Path, or its own; with
    another Path, joining is blocked."""
    priest = Created(race="Human", classes=["Priest"])
    temple = JoinGuild(guild="Temple of Order")
    assert play(replayer, priest, temple).blocked == []
    order = priest.model_copy(update={"path": "Order"})
    assert play(replayer, order, temple).blocked == []
    chaos = play(replayer, priest.model_copy(update={"path": "Chaos"}), temple)
    assert all_checks(chaos, 1) == [(CharacterCheck.MEMBERSHIP, Severity.BLOCK)]


def test_a_guild_allowing_no_path_checks_the_first_path(replayer: Replayer) -> None:
    """Paladins may join with no Path; the first miracle must then be for one of
    theirs (Guilds page)."""
    paladin = Created(
        race="Human", classes=["Priest"], joins=GuildJoining(guild="Paladins")
    )
    assert play(replayer, paladin).blocked == []
    chaos = play(replayer, paladin, casting("Chaos", "Destroy (T)"))
    assert all_checks(chaos, 1) == [(CharacterCheck.MEMBERSHIP, Severity.BLOCK)]
    order = play(replayer, paladin, casting("Order", "Heal Wounds 4"))
    assert order.blocked == []


def test_outkingdom_characters_cannot_join_guilds(replayer: Replayer) -> None:
    """OutKingdom page (78): an OutKingdom character (e.g. a Barbarian Berserker) can't
    join a guild: blocked, and not joined."""
    replay = play(
        replayer,
        Created(race="Barbarian", classes=["Berserker"]),
        JoinGuild(guild="Guards"),
    )
    assert all_checks(replay, 1) == [(CharacterCheck.GUILD, Severity.BLOCK)]
    assert replay.state.guild is None


def test_guild_free_skills_are_limited(replayer: Replayer) -> None:
    """Guards: two Armour Proficiencies of their choice."""
    guard = Created(
        race="Human", classes=["Warrior"], joins=GuildJoining(guild="Guards")
    )
    replay = play(
        replayer,
        guard,
        free("Plate Proficiency"),
        free("Chain Proficiency"),
        free("Banded Proficiency"),
        free("Dagger Proficiency"),
    )
    assert [r.findings for r in replay.results[1:3]] == [[], []]
    assert all_checks(replay, 3) == [(CharacterCheck.FREE_SKILL, Severity.WARNING)]
    assert all_checks(replay, 4) == [(CharacterCheck.FREE_SKILL, Severity.WARNING)]
    assert replay.state.cp_spent == 0


def test_named_free_skills_once_each(replayer: Replayer) -> None:
    """Healers: Discern Wounds and Bind Wounds."""
    healer = Created(
        race="Human", classes=["Priest"], joins=GuildJoining(guild="Healers")
    )
    replay = play(
        replayer,
        healer,
        free("Discern Wounds"),
        free("Discern Wounds"),
        free("Bind Wounds"),
    )
    assert set(all_checks(replay, 2)) == {
        (CharacterCheck.DUPLICATE, Severity.BLOCK),
        (CharacterCheck.FREE_SKILL, Severity.WARNING),
    }
    assert all_checks(replay, 3) == []


def test_free_skill_that_comes_with_a_purchase(replayer: Replayer) -> None:
    """Bounty Hunters: a free Subdue Proficiency with a weapon Specialisation."""
    hunter = Created(
        race="Human",
        classes=["Warrior"],
        cp=50,
        joins=GuildJoining(guild="Bounty Hunters"),
    )
    sharp = WeaponDetail(type=WeaponType("1H Sharp"))
    subdue = GrantFree(
        purchase=SkillPurchase(skill="Subdue Proficiency", detail=sharp),
        source=FreeSource.GUILD,
    )
    proficiency = SkillPurchase(skill="1H Weapon Proficiency", detail=sharp)
    early = play(replayer, hunter, Buy(purchase=proficiency), subdue)
    assert all_checks(early, 2) == [(CharacterCheck.FREE_SKILL, Severity.WARNING)]
    later = play(
        replayer,
        hunter,
        Buy(purchase=proficiency),
        Buy(purchase=SkillPurchase(skill="1H Weapon Specialisation", detail=sharp)),
        subdue,
    )
    assert later.results[3].findings == []


def test_a_free_subdue_for_each_weapon_types_specialisation(replayer: Replayer) -> None:
    """Bounty Hunters: Subdue Proficiency is bought per weapon type, so each
    weapon type's Specialisation brings its own free one (R246; one was given in
    all), but not a second for one type."""
    hunter = Created(
        race="Human",
        classes=["Warrior"],
        cp=100,
        joins=GuildJoining(guild="Bounty Hunters"),
    )
    events: list[Event] = []
    for weapon in ("1H Sharp", "1H Blunt"):
        detail = WeaponDetail(type=WeaponType(weapon))
        events += [
            Buy(purchase=SkillPurchase(skill="1H Weapon Proficiency", detail=detail)),
            Buy(
                purchase=SkillPurchase(skill="1H Weapon Specialisation", detail=detail)
            ),
            GrantFree(
                purchase=SkillPurchase(skill="Subdue Proficiency", detail=detail),
                source=FreeSource.GUILD,
            ),
        ]

    replay = play(replayer, hunter, *events, events[2])
    assert all_checks(replay, 3) == []
    assert all_checks(replay, 6) == []
    assert (CharacterCheck.FREE_SKILL, Severity.WARNING) in all_checks(replay, 7)


def test_defender_branches_free_armour_proficiencies_count_together(
    replayer: Replayer,
) -> None:
    """R247: free Armour Proficiencies taken in one Defender branch use up the next
    branch's (each branch gave its own): a Guard who took the Guards' two gets
    none as a Warden; an Archer who took the Archers' one has one of the Guards'
    two left."""

    def proficiency(chain: SkillChain) -> GrantFree:
        """A chain's Proficiency, taken as the guild's free skill."""
        return free(chain_step(chain, MasteryStep.PROFICIENCY))

    guard = Created(race="Human", classes=["Warrior"], cp=300, joins=GUARDS)
    warden = play(
        replayer,
        guard,
        proficiency(SkillChain.CHAIN),
        proficiency(SkillChain.PLATE),
        LeaveGuild(),
        JoinGuild(**WARDENS.model_dump()),
        proficiency(SkillChain.BANDED),
    )
    assert (CharacterCheck.FREE_SKILL, Severity.WARNING) in all_checks(warden, 5)
    archer = guard.model_copy(update={"joins": GuildJoining(guild="Archers")})
    turned_guard = play(
        replayer,
        archer,
        proficiency(SkillChain.FURS_LEATHER),
        LeaveGuild(),
        JoinGuild(guild="Guards"),
        proficiency(SkillChain.CHAIN),
        proficiency(SkillChain.PLATE),
    )
    assert (CharacterCheck.FREE_SKILL, Severity.WARNING) not in all_checks(
        turned_guard, 4
    )
    assert (CharacterCheck.FREE_SKILL, Severity.WARNING) in all_checks(turned_guard, 5)


def test_freedoms_free_runes_are_its_own(replayer: Replayer) -> None:
    """The Temple of Freedom's "Read/Write Freedom Runes" is free; Life's (another
    list's) isn't, though it's the same skill (it was taken free)."""
    seeker = Created(
        race="Human",
        classes=["Priest"],
        cp=100,
        path="Freedom",
        joins=GuildJoining(guild="Temple of Freedom"),
    )

    def runes(casting_list: str) -> GrantFree:
        """A Path's Runes taken as the guild's free skill."""
        purchase = SkillPurchase(
            skill="Read/Write Path Runes", casting_list=casting_list
        )
        return free(purchase)

    free_skill = (CharacterCheck.FREE_SKILL, Severity.WARNING)
    assert free_skill in all_checks(play(replayer, seeker, runes("Life")), 1)
    assert free_skill not in all_checks(play(replayer, seeker, runes("Freedom")), 1)


def test_free_skills_of_another_kind_in_the_group_dont_count(
    replayer: Replayer,
) -> None:
    """Only free skills of the same kind count together across a group (R247): a
    Temple of Might priest's free Armour Proficiencies don't use up the Temple of
    Freedom's free Runes after a change of Path (any free skill from a Temple
    counted against any other Temple's)."""
    might = Created(
        race="Human",
        classes=["Priest"],
        cp=300,
        path="Might",
        joins=GuildJoining(guild="Temple of Might"),
    )
    runes = SkillPurchase(skill="Read/Write Path Runes", casting_list="Freedom")
    replay = play(
        replayer,
        might,
        free(chain_step(SkillChain.CHAIN, MasteryStep.PROFICIENCY)),
        LeaveGuild(),
        ChangePath(path="Freedom"),
        JoinGuild(guild="Temple of Freedom"),
        free(runes),
    )
    assert (CharacterCheck.FREE_SKILL, Severity.WARNING) not in all_checks(replay, 5)


def test_free_background_skills(replayer: Replayer) -> None:
    """Backgrounds page: 4 free up to Rank 10, one more every 10 Ranks."""
    assert [free_background_allowance(r) for r in (2, 9, 10, 25)] == [4, 4, 5, 6]

    nomad = [
        "Climbing",
        "Cooking",
        "Riding",
        "Rowing",
        "Sailing",
        "Swimming",
        "Tanning",
    ]
    free = [free_background(n) for n in nomad]
    start = Created(race="Human", classes=["Scout"], background="Nomad")
    replay = play(replayer, start, *free[:5], EarnCP(cp=80), free[5])
    assert [all_checks(replay, i) for i in range(1, 5)] == [[]] * 4
    assert all_checks(replay, 5) == [(CharacterCheck.FREE_SKILL, Severity.WARNING)]
    assert all_checks(replay, 7) == [(CharacterCheck.FREE_SKILL, Severity.WARNING)]
    ok = play(replayer, start.model_copy(update={"cp": 100}), *free[:5])
    assert ok.results[5].findings == []  # Rank 10: a fifth
