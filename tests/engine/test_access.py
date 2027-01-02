"""The cost engine's access checks: Rank to learn, training, requests, guild bans."""

import pytest

from tests.helpers import all_checks, casting, castings, entry_at, in_guild, play, skill
from tests.helpers import checks as event_checks
from tl_character_creator.character import CharacterCheck, Created, Replayer
from tl_character_creator.engine import (
    AccessResult,
    AdeptDetail,
    CastingPurchase,
    Check,
    CostEngine,
    Finding,
    GuildMembership,
    PricingContext,
    Severity,
    SkillPurchase,
)
from tl_character_creator.rules import DataSet
from tl_character_creator.rules.castings import RankNeeded, rank_to_learn
from tl_character_creator.rules.paths import principles as principles_of
from tl_character_creator.rules.skill_names import (
    MasteryStep,
    SkillChain,
    SkillName,
    chain_step,
)


def casting_at(data: DataSet, casting_list: str, level: int) -> CastingPurchase:
    """The purchase of a list's first entry at a level."""
    return CastingPurchase(
        casting_list=casting_list, entry=entry_at(data, casting_list, level)
    )


def checks(result: AccessResult) -> list[tuple[Check, Severity]]:
    """The findings as (check, severity) pairs."""
    return [(f.check, f.severity) for f in result.findings]


PRIEST = PricingContext(
    race="Human", classes=["Priest"], rank=30, cp_spent=250, casting_order={"Order": 0}
)


# Rank to learn ---------------------------------------------------------------------


def test_low_level_castings_need_rank_2(engine: CostEngine, data: DataSet) -> None:
    """Castings page: castings of levels 0 to 4 need Rank 2 (e.g. a Rank 1 Priest can't
    learn an Order level 0 miracle)."""
    new = PRIEST.model_copy(update={"rank": 2, "cp_spent": 0})
    assert engine.check(casting_at(data, "Order", 0), new).allowed
    too_low = PRIEST.model_copy(update={"rank": 1, "cp_spent": 0})
    assert checks(engine.check(casting_at(data, "Order", 0), too_low)) == [
        (Check.RANK_TO_LEARN, Severity.BLOCK)
    ]


def test_high_level_castings_need_cp_already_spent(
    engine: CostEngine, data: DataSet
) -> None:
    """Level 6 needs Rank 20: 200 CP spent before the purchase (Castings page)."""
    level_6 = casting_at(data, "Order", 6)
    assert engine.check(level_6, PRIEST.model_copy(update={"cp_spent": 200})).allowed
    blocked = engine.check(level_6, PRIEST.model_copy(update={"cp_spent": 199}))
    assert not blocked.allowed
    assert "200 CP already spent" in blocked.of(Check.RANK_TO_LEARN)[0].message


def test_rituals_use_the_ritual_column(engine: CostEngine) -> None:
    """Rituals go to level 15 (Rank 160); Enchant Item has no Rank minimum."""
    mage = PricingContext(
        race="Elf", classes=["Mage"], rank=100, cp_spent=1000, casting_order={"Fire": 0}
    )
    ritual_12 = SkillPurchase(skill="Magic Ritual", level=12, casting_list="Fire")
    assert engine.check(ritual_12, mage).of(Check.RANK_TO_LEARN) == []
    ritual_13 = SkillPurchase(skill="Magic Ritual", level=13, casting_list="Fire")
    assert engine.check(ritual_13, mage).of(Check.RANK_TO_LEARN)
    enchant = SkillPurchase(skill="Enchant Item", level=13, casting_list="Fire")
    assert engine.check(enchant, mage).of(Check.RANK_TO_LEARN) == []


def test_trap_levels_need_cp_already_spent(engine: CostEngine) -> None:
    """Traps follow the castings' rule (user ruling): a level 3 trap (Rank 20) needs
    200 CP spent before the purchase; a high total Rank isn't enough."""
    scout = PricingContext(race="Human", classes=["Scout"], rank=25, cp_spent=199)
    assert engine.check(SkillPurchase(skill="Create Trap", level=2), scout).allowed
    level_3 = SkillPurchase(skill="Create Trap", level=3)
    blocked = engine.check(level_3, scout)
    assert not blocked.allowed
    assert "200 CP already spent" in blocked.of(Check.RANK_TO_LEARN)[0].message
    assert engine.check(level_3, scout.model_copy(update={"cp_spent": 200})).allowed
    level_5 = SkillPurchase(skill="Create Trap", level=5)
    spent_699 = scout.model_copy(update={"rank": 80, "cp_spent": 699})
    assert engine.check(level_5, spent_699).of(Check.RANK_TO_LEARN)


def test_lore_mastery_needs_cp_already_spent(engine: CostEngine) -> None:
    """Scouting Lore (New): Creature / Forager Lore Mastery, Advanced and Legendary
    Mastery need Rank 20 / 40 / 70, with that Rank's CP already spent (user ruling)."""
    scout = PricingContext(race="Human", classes=["Scout"], rank=45, cp_spent=399)
    expertise = SkillPurchase(skill="Creature Lore Expertise")
    assert engine.check(expertise, scout.model_copy(update={"cp_spent": 0})).allowed
    assert engine.check(SkillPurchase(skill="Creature Lore Mastery"), scout).allowed
    advanced = SkillPurchase(skill="Forager Lore Advanced Mastery")
    blocked = engine.check(advanced, scout)
    assert "400 CP already spent" in blocked.of(Check.RANK_TO_LEARN)[0].message
    assert engine.check(advanced, scout.model_copy(update={"cp_spent": 400})).allowed


# Training and requests ---------------------------------------------------------------


def test_request_castings_without_a_guild_need_only_the_request(
    engine: CostEngine, data: DataSet
) -> None:
    """Castings page: non guild aligned characters can learn any high-level castings
    their Path allows, but must ask the Character Ref."""
    result = engine.check(casting_at(data, "Order", 6), PRIEST)
    assert checks(result) == [(Check.REQUEST, Severity.WARNING)]


def test_request_castings_in_a_guild_need_its_training(
    engine: CostEngine, data: DataSet
) -> None:
    """R34: a guild member's [REQUEST] casting also needs the guild's Advanced Training
    (e.g. the Guards teach miracles to level 5, so level 6 isn't taught; the Temple of
    Order's is)."""
    level_6 = casting_at(data, "Order", 6)
    temple = engine.check(level_6, in_guild(PRIEST, "Temple of Order"))
    assert checks(temple) == [(Check.REQUEST, Severity.WARNING)]
    guards = engine.check(level_6, in_guild(PRIEST, "Guards"))  # miracles to level 5
    assert checks(guards) == [
        (Check.NOT_TAUGHT, Severity.WARNING),
        (Check.REQUEST, Severity.WARNING),
    ]
    level_5 = engine.check(casting_at(data, "Order", 5), in_guild(PRIEST, "Guards"))
    assert checks(level_5) == [(Check.REQUEST, Severity.WARNING)]


def test_restricted_skills_need_training_guild_or_not(engine: CostEngine) -> None:
    """[RESTRICTED] skills (e.g. Dagger Advanced Mastery) need a guild's training: with
    no guild they aren't taught (a warning); the Guards teach them."""
    warrior = PricingContext(race="Human", classes=["Warrior"])
    advanced = SkillPurchase(skill="Dagger Advanced Mastery")
    no_guild = engine.check(advanced, warrior)
    assert checks(no_guild) == [(Check.NOT_TAUGHT, Severity.WARNING)]
    assert "no guild" in no_guild.findings[0].message
    assert engine.check(advanced, in_guild(warrior, "Guards")).findings == []


def test_request_skills_need_training_and_the_request(engine: CostEngine) -> None:
    """Other [REQUEST] rows (here Legendary Mastery) need training too."""
    warrior = PricingContext(race="Human", classes=["Warrior"])
    legendary = SkillPurchase(skill="Dagger Legendary Mastery")
    assert checks(engine.check(legendary, warrior)) == [
        (Check.NOT_TAUGHT, Severity.WARNING),
        (Check.REQUEST, Severity.WARNING),
    ]
    assert checks(engine.check(legendary, in_guild(warrior, "Guards"))) == [
        (Check.REQUEST, Severity.WARNING)
    ]


def test_training_with_an_unchecked_condition_is_a_note(engine: CostEngine) -> None:
    """Training with a condition the engine can't check is a note naming it (e.g. the
    Guards' Weapon Adepts: melee weapons only)."""
    guard = PricingContext(
        race="Human", classes=["Warrior"], guild=GuildMembership(guild="Guards")
    )
    adept = engine.check(SkillPurchase(skill="Weapon Adept", level=1), guard)
    assert checks(adept) == [(Check.TAUGHT_IF, Severity.NOTE)]
    assert "melee weapons only" in adept.findings[0].message


def test_list_conditions_are_already_checked(engine: CostEngine, data: DataSet) -> None:
    """ "Miracles ... in the Path of Order" with condition "Path of Order": no note."""
    temple = engine.check(
        casting_at(data, "Order", 6), in_guild(PRIEST, "Temple of Order")
    )
    assert temple.of(Check.TAUGHT_IF) == []


@pytest.mark.parametrize("path", ["Justice", "Freedom", "Might", "Balance", "Anarchy"])
def test_a_non_principle_temple_teaches_its_principles_miracles(
    engine: CostEngine, data: DataSet, path: str
) -> None:
    """R245: a non-Principle Temple's "Miracles ... in the Path of X above level 4"
    covers the miracles its adjacent Principles grant (e.g. the Temple of Justice
    teaches Heal Wounds 32, an Order miracle), as well as its own list's; Religious
    Ceremony and Consecrate Item above level 4 stay its own Path's only."""
    principles = principles_of(path)
    order = {path: 0, **dict.fromkeys(principles, 1)}
    priest = PRIEST.model_copy(update={"casting_order": order})
    temple = in_guild(priest, f"Temple of {path}")
    for casting_list in [path, *principles]:
        entries = data.casting_list(casting_list).entries
        high = next(e.name for e in entries if e.level > 4)
        found = engine.check(
            CastingPurchase(casting_list=casting_list, entry=high), temple
        )
        assert found.of(Check.NOT_TAUGHT) == [], high

    for name in (SkillName.RELIGIOUS_CEREMONY, SkillName.CONSECRATE_ITEM):
        for casting_list in [path, *principles]:
            level_6 = SkillPurchase(skill=name, level=6, casting_list=casting_list)
            taught = not engine.check(level_6, temple).of(Check.NOT_TAUGHT)
            assert taught == (casting_list == path), (name, casting_list)


def test_primary_school_only_training(engine: CostEngine) -> None:
    """Towers: "Spells and Magic Ritual in the School of ... to any level (his primary
    school only)": Magic Ritual 6 is taught for the primary school, with no note, and
    not for another school."""
    mage = PricingContext(
        race="Human",
        classes=["Mage"],
        rank=60,
        cp_spent=600,
        casting_order={"Fire": 0, "Water": 1},
    )
    tower = in_guild(mage, "Towers")

    def ritual(school: str) -> list[tuple[Check, Severity]]:
        """The findings for Magic Ritual 6 for a school."""
        purchase = SkillPurchase(skill="Magic Ritual", level=6, casting_list=school)
        return checks(engine.check(purchase, tower))

    assert (Check.NOT_TAUGHT, Severity.WARNING) not in ritual("Fire")
    assert (Check.TAUGHT_IF, Severity.NOTE) not in ritual("Fire")
    assert (Check.NOT_TAUGHT, Severity.WARNING) in ritual("Water")


def test_training_from_another_guild(engine: CostEngine) -> None:
    """Archers train melee only to Advanced Mastery, but may take the Advanced
    Training of another Defenders Branch (the Guards: to Legendary Mastery)."""
    archer = PricingContext(race="Human", classes=["Warrior"])
    legendary = SkillPurchase(skill="Dagger Legendary Mastery")
    assert engine.check(legendary, in_guild(archer, "Archers")).of(Check.NOT_TAUGHT)
    guards = in_guild(archer, "Archers", archer_extra_branch=["Guards"])
    assert checks(engine.check(legendary, guards)) == [
        (Check.REQUEST, Severity.WARNING)
    ]
    wardens = in_guild(archer, "Archers", archer_extra_branch=["Wardens"])
    assert engine.check(legendary, wardens).of(Check.NOT_TAUGHT)


def test_an_archer_taking_the_wardens_training_chooses_like_a_warden(
    engine: CostEngine,
) -> None:
    """R239: an Archer whose other Branch is the Wardens must make the Wardens'
    on-joining choice of magic or miracle access, and gets that training; the choice
    isn't the Archers' own otherwise."""
    archer = PricingContext(
        race="Human",
        classes=["Mage"],
        rank=60,
        cp_spent=600,
        casting_order={"Fire": 0},
    )
    ritual = SkillPurchase(skill="Magic Ritual", level=6, casting_list="Fire")
    branch = {"archer_extra_branch": ["Wardens"]}
    unchosen = in_guild(archer, "Archers", **branch)
    assert engine.check(ritual, unchosen).of(Check.NOT_TAUGHT)
    magic = {"warden_training": ["Magic (primary school to any level)"]}
    chosen = in_guild(archer, "Archers", **branch, **magic)
    assert engine.check(ritual, chosen).of(Check.NOT_TAUGHT) == []
    guards = in_guild(archer, "Archers", archer_extra_branch=["Guards"], **magic)
    with pytest.raises(ValueError, match="no choice 'warden_training'"):
        engine.check(ritual, guards)


# Learning order (replayed) ---------------------------------------------------------


def test_holy_word_4_needs_holy_word_2(replayer: Replayer) -> None:
    """Castings page (797, Learning Spells/Miracles): "In order to learn Holy Word 4,
    Gerant must first learn Holy Word 2" (e.g. a Life Priest)."""
    gerant = Created(race="Human", classes=["Priest"], path="Life", cp=100)
    early = play(replayer, gerant, casting("Life", "Holy Word 4"))
    assert all_checks(early, 1) == [(CharacterCheck.PREREQUISITE, Severity.BLOCK)]
    assert early.results[1].findings[0].message == "needs Holy Word 2 first"
    in_order = play(replayer, gerant, *castings("Life", "Holy Word 2", "Holy Word 4"))
    assert all_checks(in_order, 1) == []
    assert all_checks(in_order, 2) == []


def test_extending_entangle_r_needs_only_entangle_r(replayer: Replayer) -> None:
    """Skills page (799, Magic Adept and Miracle Adept): "To learn Entangle(R) extended
    to 40', you just need to know Entangle(R), you don't have to learn Entangle(T)
    extended to range": no Extend Range on Entangle (T) is asked for, for a Water Mage
    or a Tree Priest; but Entangle must be known."""
    cases = [
        (
            Created(race="Human", classes=["Mage"], cp=100),
            "Water",
            SkillName.MAGIC_ADEPT,
        ),
        (
            Created(race="Human", classes=["Priest"], path="Nature", cp=100),
            "Tree",
            SkillName.MIRACLE_ADEPT,
        ),
    ]
    for created, casting_list, adept in cases:
        extend = AdeptDetail(
            ability="Extend Range", casting_list=casting_list, chain="Entangle (R)"
        )
        replay = play(
            replayer,
            created,
            *castings(casting_list, "Trip", "Entangle (T)", "Entangle (R)"),
            skill(adept, 1, detail=extend),
        )
        assert replay.blocked == []
        assert event_checks(replay, 4) == []
        unknown = play(replayer, created, skill(adept, 1, detail=extend))
        assert [r.index for r in unknown.blocked] == [1]  # Entangle not known
        assert "Entangle (T)" in unknown.results[1].findings[0].message


# Guild bans and closed lists -------------------------------------------------------


def test_guild_bans_are_warnings(engine: CostEngine, data: DataSet) -> None:
    """A guild's ban is a warning quoting it (e.g. Foresters: "not wear metal
    armour")."""
    forester = PricingContext(
        race="Human", classes=["Scout"], guild=GuildMembership(guild="Foresters")
    )
    plate = engine.check(SkillPurchase(skill="Plate Proficiency"), forester)
    assert checks(plate) == [(Check.FORBIDDEN, Severity.WARNING)]
    assert plate.findings[0].source is not None
    assert plate.findings[0].source.startswith("not wear metal armour")


def test_towers_other_schools_are_ref_requests(
    engine: CostEngine, data: DataSet
) -> None:
    """Towers: "In order to learn spells from a different School, he must petition
    ..." covers Magic Ritual and Enchant Item too (R256): each, in a school other
    than the primary one, is a Character Ref request quoting the rule, and in the
    primary school isn't. A level 5+ ritual's own [REQUEST] makes no second one."""
    tower = PricingContext(
        race="Elf",
        classes=["Mage"],
        rank=60,
        cp_spent=600,
        casting_order={"Fire": 0, "Earth": 1},
        guild=GuildMembership(guild="Towers"),
    )

    def skill_at(name: str, school: str, level: int = 0) -> list[Finding]:
        """The findings for a school's Magic Ritual or Enchant Item at a level."""
        purchase = SkillPurchase(skill=name, level=level, casting_list=school)
        return engine.check(purchase, tower).findings

    request = (Check.REQUEST, Severity.WARNING)
    assert engine.check(casting_at(data, "Fire", 0), tower).findings == []
    spell = engine.check(casting_at(data, "Earth", 0), tower)
    assert checks(spell) == [request]
    assert spell.findings[0].source is not None
    assert spell.findings[0].source.startswith("A Tower Mage only has")
    for name in ("Magic Ritual", "Enchant Item"):
        assert skill_at(name, "Fire") == []
        assert [(f.check, f.severity) for f in skill_at(name, "Earth")] == [request]

    high = [f.check for f in skill_at("Magic Ritual", "Earth", 6)]
    assert high.count(Check.REQUEST) == 1
    assert Check.NOT_TAUGHT in high


def test_closed_lists_are_warnings(engine: CostEngine, data: DataSet) -> None:
    """A closed casting list is a warning: the Illuminati list outside the Illuminati,
    and Dark, which is not for player characters."""
    mage = PricingContext(
        race="Elf", classes=["Mage"], casting_order={"Light": 0, "Dark": 1}
    )
    illuminati = casting_at(data, "Illuminati", 0)
    assert checks(engine.check(illuminati, mage)) == [
        (Check.CLOSED_LIST, Severity.WARNING)
    ]
    assert engine.check(illuminati, in_guild(mage, "Illuminati")).findings == []
    dark = engine.check(casting_at(data, "Dark", 0), mage)
    assert dark.of(Check.CLOSED_LIST)[0].message == "Dark is not for player characters"


def test_bladesingers_get_the_spellsword_list(
    engine: CostEngine, data: DataSet
) -> None:
    """The Spellsword list is closed, except to Bladesingers."""
    mage = PricingContext(race="Elf", classes=["Mage"], casting_order={"Spellsword": 0})
    spellsword = casting_at(data, "Spellsword", 0)
    assert engine.check(spellsword, mage).of(Check.CLOSED_LIST)
    assert engine.check(spellsword, in_guild(mage, "Bladesingers")).findings == []


# OutKingdom classes ------------------------------------------------------------------


def test_outkingdom_class_section_is_always_in_force(engine: CostEngine) -> None:
    """Amazons page (537): the class section applies with no guild joined (e.g.
    Outriders aren't taught weapon skills above Mastery, nor any Magic skills;
    Battlestriders only need the request)."""
    outrider = PricingContext(race="Amazon", classes=["Outrider"])
    legendary = SkillPurchase(skill="Dagger Legendary Mastery")
    result = engine.check(legendary, outrider)
    assert checks(result) == [
        (Check.NOT_TAUGHT, Severity.WARNING),
        (Check.REQUEST, Severity.WARNING),
    ]
    assert result.findings[0].source == "Weapon skills above Mastery."
    assert "Amazon Outrider" in result.findings[0].message
    battlestrider = PricingContext(race="Amazon", classes=["Battlestrider"])
    assert checks(engine.check(legendary, battlestrider)) == [
        (Check.REQUEST, Severity.WARNING)
    ]
    # Not on the race table, but in the class's "does not have access to" list.
    magic = engine.check(SkillPurchase(skill="Recognise Magic"), outrider)
    assert magic.of(Check.NOT_TAUGHT)[0].source == "ALL Magic skills."


def test_outkingdom_characters_cannot_join_guilds(engine: CostEngine) -> None:
    """OutKingdom page (78): a Barbarian in the Guards is refused; their own class
    section is fine."""
    guard = PricingContext(
        race="Barbarian",
        classes=["Berserker"],
        guild=GuildMembership(guild="Guards"),
    )
    with pytest.raises(ValueError, match="can't join guilds"):
        engine.check(SkillPurchase(skill="Recognise Magic"), guard)

    own = guard.model_copy(
        update={"guild": GuildMembership(guild="Barbarian Berserker")}
    )
    engine.check(SkillPurchase(skill="Recognise Magic"), own)  # its own section is fine


def test_rank_to_learn_by_kind(data: DataSet) -> None:
    """One table of Rank to learn: castings by the instant-cast column (levels 0-4 by
    Rank, 5+ by CP already spent), rituals by the ritual column, traps 3-5 and Lore's
    higher steps at 20 / 40 / 70 with CP already spent; other skills need none."""
    table = data.casting_rank_to_learn
    assert rank_to_learn(None, 2, table) == RankNeeded(2, spent=False)
    assert rank_to_learn(None, 5, table) == RankNeeded(15, spent=True)
    assert rank_to_learn(SkillName.MAGIC_RITUAL, 5, table) == RankNeeded(15, True)
    assert rank_to_learn(SkillName.CREATE_TRAP, 4, table) == RankNeeded(40, True)
    assert rank_to_learn(SkillName.CREATE_TRAP, 2, table) is None
    lore = chain_step(SkillChain.CREATURE_LORE, MasteryStep.ADVANCED_MASTERY)
    assert rank_to_learn(lore, 0, table) == RankNeeded(40, spent=True)
    assert rank_to_learn(SkillName.ENCHANT_ITEM, 7, table) is None
