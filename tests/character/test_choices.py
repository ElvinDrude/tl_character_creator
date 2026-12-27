"""Guild choices whose picks name a value: a chain, a skill, a level, free text."""

from tests.helpers import casting, checks, member, play, ritual
from tl_character_creator.character import (
    Buy,
    CharacterCheck,
    Created,
    EarnCP,
    GuildJoining,
    MakeChoice,
    Replayer,
    character_sheet,
)
from tl_character_creator.engine import (
    CastingPurchase,
    ChoiceValue,
    CostEngine,
    GuildMembership,
    PricingContext,
    Severity,
    SkillPurchase,
)
from tl_character_creator.rules import DataSet


def chain(casting_list: str, name: str) -> ChoiceValue:
    """A chain value."""
    return ChoiceValue(casting_list=casting_list, chain=name)


def text(words: str, level: int | None = None) -> ChoiceValue:
    """A free-text value."""
    return ChoiceValue(text=words, level=level)


GUILD = (CharacterCheck.GUILD, Severity.BLOCK)
PREREQUISITE = (CharacterCheck.PREREQUISITE, Severity.BLOCK)


# Towers -------------------------------------------------------------------------------


def test_towers_specialise_in_a_known_chain_of_their_school(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Towers: at Guild Rank 20, a chain of the primary school known to level 4 (the
    chain itself, not its mass versions: R126)."""
    mage = Created(
        race="Human", classes=["Mage"], cp=300, joins=GuildJoining(guild="Towers")
    )
    blades = [casting("Fire", f"Flame Blade {n}") for n in range(5)]
    specialise = MakeChoice(
        choice="towers_specialised_chain", value=chain("Fire", "Flame Blade")
    )
    early = play(replayer, mage.model_copy(update={"cp": 100}), *blades, specialise)
    assert checks(early, 6) == [GUILD]  # Guild Rank 10: not yet
    unknown = play(replayer, mage, *blades[:3], specialise)
    assert checks(unknown, 4) == [PREREQUISITE]  # Flame Blade 3 and 4 not known
    ready = play(replayer, mage, *blades, specialise)
    assert checks(ready, 6) == []
    sheet = character_sheet(ready.state, engine)
    assert any(e.chosen == "Fire: Flame Blade" for e in sheet.entries)
    other = MakeChoice(choice="towers_specialised_chain", value=chain("Earth", "Mend"))
    assert GUILD in checks(play(replayer, mage, *blades, other), 6)  # not primary


def test_towers_master_the_specialised_chain(replayer: Replayer) -> None:
    """Towers: the mastered chain must be the specialised one."""
    mage = Created(
        race="Human", classes=["Mage"], cp=2000, joins=GuildJoining(guild="Towers")
    )
    blades = [casting("Fire", f"Flame Blade {n}") for n in range(9)]
    specialise = MakeChoice(
        choice="towers_specialised_chain", value=chain("Fire", "Flame Blade")
    )

    def master(name: str) -> MakeChoice:
        """Pick a Fire chain to master."""
        return MakeChoice(choice="towers_mastered_chain", value=chain("Fire", name))

    replay = play(replayer, mage, *blades, specialise, master("Fire Dart"))
    assert GUILD in checks(replay, 11)  # not the specialised chain
    replay = play(replayer, mage, *blades, specialise, master("Flame Blade"))
    assert checks(replay, 11) == []


# Temple of Freedom --------------------------------------------------------------------


def test_freedom_halves_the_named_skill(replayer: Replayer) -> None:
    """Temple of Freedom: the half cost applies to the skill the pick names."""
    seeker = Created(
        race="Human",
        classes=["Priest"],
        cp=200,
        path="Freedom",
        joins=GuildJoining(guild="Temple of Freedom"),
    )
    pick = MakeChoice(
        choice="freedom_half_cost_skill",
        option="Medical skill",
        value=ChoiceValue(skill="Bind Wounds"),
    )
    bind = Buy(purchase=SkillPurchase(skill="Bind Wounds"))
    plain = play(replayer, seeker, bind)
    halved = play(replayer, seeker, pick, bind)
    assert halved.results[2].cost == max(1, (plain.results[1].cost or 0) // 2)
    no_value = MakeChoice(choice="freedom_half_cost_skill", option="Medical skill")
    refused = play(replayer, seeker, no_value, bind)
    assert checks(refused, 1) == [GUILD]
    assert refused.results[2].cost == plain.results[1].cost  # the pick wasn't kept


def seeker(classes: list[str], *values: ChoiceValue) -> PricingContext:
    """A Guild Rank 20 Temple of Freedom member (Fire primary) whose half-cost picks
    are Magic skills naming these values."""
    member = GuildMembership(
        guild="Temple of Freedom",
        guild_rank=20,
        choices={"freedom_half_cost_skill": ["Magic skill"] * len(values)},
        values={"freedom_half_cost_skill": list(values)},
    )
    return PricingContext(
        race="Human", classes=classes, guild=member, casting_order={"Fire": 0}
    )


def fire(entry: str) -> CastingPurchase:
    """A Fire spell."""
    return CastingPurchase(casting_list="Fire", entry=entry)


def test_freedom_halves_a_named_spell_chain(engine: CostEngine) -> None:
    """Temple of Freedom: a Magic pick naming a chain halves that chain's spells, not
    another chain at the same level, nor its mass version (R127)."""
    plain = seeker(["Priest"])
    picked = seeker(["Priest"], chain("Fire", "Fire Dart"))
    for entry in ("Fire Dart 2", "Fire Dart 4"):
        assert engine.price(fire(entry), picked).cost == (
            engine.price(fire(entry), plain).cost // 2
        )

    glowing = seeker(["Priest"], chain("Fire", "Glowing Mark"))
    for entry, other in (("Combust 2", picked), ("Mass Glowing Mark 1", glowing)):
        assert engine.price(fire(entry), other).cost == (
            engine.price(fire(entry), plain).cost
        )


def test_freedom_halves_a_level_of_a_school(engine: CostEngine) -> None:
    """A Magic pick naming a school's level halves every spell of that level in the
    school: Fire Dart 2 and Combust 2 (level 1), not Fire Dart 4 (level 2)."""
    plain = seeker(["Priest"])
    picked = seeker(["Priest"], ChoiceValue(casting_list="Fire", level=1))
    for entry in ("Fire Dart 2", "Combust 2"):
        assert engine.price(fire(entry), picked).cost == (
            engine.price(fire(entry), plain).cost // 2
        )

    assert engine.price(fire("Fire Dart 4"), picked).cost == (
        engine.price(fire("Fire Dart 4"), plain).cost
    )


def test_freedom_halves_a_ritual_level(engine: CostEngine) -> None:
    """A Magic pick naming Magic Ritual (Fire) 0 halves that level only."""
    plain = seeker(["Priest"])
    value = ChoiceValue(skill="Magic Ritual", casting_list="Fire", level=0)
    picked = seeker(["Priest"], value)

    zero, one = ritual("Fire", 0).purchase, ritual("Fire", 1).purchase
    full = engine.price(zero, plain).cost
    assert engine.price(zero, picked).cost == full // 2
    assert engine.price(one, picked).cost == engine.price(one, plain).cost


def test_lilium_halves_two_ritual_levels(replayer: Replayer) -> None:
    """82, Freedom: "Lilium has Magic Ritual (Fire 0). She uses her Freedom bonus at
    Guild Rank 10 to learn Magic Ritual (Fire 1) at half cost. She subsequently uses
    her bonus at Guild Rank 20 to learn Magic Ritual (Fire 2) at half cost." One pick
    per 10 Guild Ranks: a second at Guild Rank 10 is blocked."""
    lilium = member("Temple of Freedom", ["Priest"], cp=100, path="Freedom")

    def pick(level: int) -> MakeChoice:
        """A Magic pick naming a Magic Ritual (Fire) level."""
        value = ChoiceValue(skill="Magic Ritual", casting_list="Fire", level=level)
        return MakeChoice(
            choice="freedom_half_cost_skill", option="Magic skill", value=value
        )

    full = play(
        replayer,
        lilium,
        ritual("Fire", 0),
        ritual("Fire", 1),
        EarnCP(cp=100),
        ritual("Fire", 2),
    )
    assert [full.results[i].cost for i in (2, 4)] == [37, 38]
    replay = play(
        replayer,
        lilium,
        ritual("Fire", 0),
        pick(1),
        ritual("Fire", 1),
        EarnCP(cp=100),  # Guild Rank 20
        pick(2),
        ritual("Fire", 2),
    )
    assert [checks(replay, i) for i in (2, 5)] == [[], []]
    assert [replay.results[i].cost for i in (3, 6)] == [18, 19]  # 37 / 2, 38 / 2
    early = play(replayer, lilium, ritual("Fire", 0), pick(1), pick(2))
    assert checks(early, 3) == [GUILD]


def test_freedom_magic_picks_stop_at_mage_cost(engine: CostEngine) -> None:
    """ "This cannot take Magic costs below Mage cost": a Mage's spells are at Mage
    cost already, so a pick changes nothing; a Priest's halved spell stays at or above
    the Mage's."""
    dart = fire("Fire Dart 2")
    mage = engine.price(dart, seeker(["Mage"])).cost
    assert engine.price(dart, seeker(["Mage"], chain("Fire", "Fire Dart"))).cost == mage
    priest = engine.price(dart, seeker(["Priest"], chain("Fire", "Fire Dart"))).cost
    assert priest >= mage


# Amazons ------------------------------------------------------------------------------


def test_amazon_ability_level_set_by_the_rank_when_chosen(replayer: Replayer) -> None:
    """Amazons: an ability chosen at Rank 20 is at most Casting Level 2."""
    amazon = Created(race="Amazon", classes=["Battlestrider"], cp=200)

    def ability(level: int) -> MakeChoice:
        """Pick Tree Recall as a Fabled Enemy ability at a Casting Level."""
        return MakeChoice(
            choice="amazon_fabled_ability", value=text("Tree Recall", level)
        )

    assert checks(play(replayer, amazon, ability(2)), 1) == []
    assert checks(play(replayer, amazon, ability(4)), 1) == [GUILD]
    young = amazon.model_copy(update={"cp": 190})
    assert checks(play(replayer, young, ability(2)), 1) == [GUILD]  # Rank 19


def test_laughs_at_death_takes_a_level_6_ability(
    replayer: Replayer, data: DataSet
) -> None:
    """537, Amazons: "Laughs at Death ... chooses Heal Life 39 at Rank 60" (Casting
    Level 6, in the 0-6 of Rank 60); at Rank 59, only 0-4."""
    level = next(
        e.level
        for line in data.casting_list("Life").lines
        for e in line.entries
        if e.name == "Heal Life 39"
    )
    assert level == 6
    heal = MakeChoice(choice="amazon_fabled_ability", value=text("Heal Life 39", level))
    amazon = Created(race="Amazon", classes=["Battlestrider"], cp=600)
    assert checks(play(replayer, amazon, heal), 1) == []
    younger = amazon.model_copy(update={"cp": 590})
    assert checks(play(replayer, younger, heal), 1) == [GUILD]


def test_amazon_immunity_shows_on_the_sheet(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Amazons: one Fabled Immunity at Rank 10, shown on the sheet with what it
    names."""
    amazon = Created(race="Amazon", classes=["Outrider"], cp=100)
    immunity = MakeChoice(choice="amazon_fabled_immunity", value=text("Paralysis"))
    replay = play(replayer, amazon, immunity, immunity)
    assert checks(replay, 2) == [GUILD]  # one at Rank 10
    entries = character_sheet(replay.state, engine).entries
    assert any(e.kind == "immunity" and e.chosen == "Paralysis" for e in entries)


# Artificers, Paladins, Illuminati -----------------------------------------------------


def test_artificer_expertise_per_five_item_levels(replayer: Replayer) -> None:
    """Artificers, Ylevn: Enchant Item (Earth) 0-1, (Fire) 0 and Consecrate Item
    (Freedom) 0-1 are 5 levels, so one item type. After "Enchant Item(Earth) 2
    Enchant Item(Fire) 1 Enchant Item(General) 1 Consecrate Item(Freedom) 1 Consecrate
    Item(Life) 0" (10 levels) "she can choose to further improve her skill with
    Potions, or choose a different magic item type"."""
    artificer = member("Artificers", ["Mage"], cp=300, path="Freedom")

    levels = [
        ritual("Earth", 0, "Enchant Item"),
        ritual("Earth", 1, "Enchant Item"),
        ritual("Fire", 0, "Enchant Item"),
        ritual("Freedom", 0, "Consecrate Item"),
    ]
    potions = MakeChoice(choice="artificer_item_expertise", value=text("Potion"))
    short = play(replayer, artificer, *levels, potions)
    assert checks(short, 5) == [GUILD]  # 4 levels
    enough = play(
        replayer, artificer, *levels, ritual("Freedom", 1, "Consecrate Item"), potions
    )
    assert checks(enough, 6) == []
    more = [  # Earth 0-2, Fire 0-1, General 0-1, Freedom 0-1, Life 0: 10 levels
        ritual("Earth", 2, "Enchant Item"),
        ritual("Fire", 1, "Enchant Item"),
        ritual("General", 0, "Enchant Item"),
        ritual("General", 1, "Enchant Item"),
        ritual("Life", 0, "Consecrate Item"),
    ]
    first = [*levels, ritual("Freedom", 1, "Consecrate Item"), potions]
    nine = play(replayer, artificer, *first, *more[:4], potions)
    assert checks(nine, 11) == [GUILD]
    wands = MakeChoice(choice="artificer_item_expertise", value=text("Wand"))
    ten = play(replayer, artificer, *first, *more, potions, wands)
    assert checks(ten, 12) == []  # Potions again
    assert checks(ten, 13) == [GUILD]  # a third pick needs 15 levels
    other = play(replayer, artificer, *first, *more, wands)
    assert checks(other, 12) == []  # or a different item type


def test_paladin_vows_once_from_their_guild_rank(replayer: Replayer) -> None:
    """Paladins: a Vow from Guild Rank 5, sworn once and never changed."""
    paladin = Created(
        race="Human", classes=["Warrior"], cp=50, joins=GuildJoining(guild="Paladins")
    )
    vow = MakeChoice(
        choice="paladin_weapon_vow",
        option="Own vow",
        value=text("I shall never strike first"),
    )
    replay = play(replayer, paladin, vow, vow)
    assert checks(replay, 1) == []
    assert checks(replay, 2) == [GUILD]  # sworn once, never changed
    early = paladin.model_copy(update={"cp": 40})
    assert checks(play(replayer, early, vow), 1) == [GUILD]  # Guild Rank 4


def test_illuminati_reduce_dark_spells_per_twenty_guild_ranks(
    replayer: Replayer, engine: CostEngine
) -> None:
    """Illuminati, Alitae: Shadow Web at Guild Rank 20, Dark Weakness at 40."""
    illuminati = Created(
        race="Elf", classes=["Mage"], cp=400, joins=GuildJoining(guild="Illuminati")
    )
    web = MakeChoice(choice="illuminati_dark_reduction", option="Shadow Web")
    weakness = MakeChoice(choice="illuminati_dark_reduction", option="Dark Weakness")
    replay = play(replayer, illuminati, web, weakness, web)
    assert checks(replay, 2) == []
    assert checks(replay, 3) == [GUILD]  # two picks at Guild Rank 40
    changes = [e.text for e in character_sheet(replay.state, engine).entries]
    assert any(t and "Shadow Web" in t for t in changes)
    assert any(t and "Dark Weakness" in t for t in changes)
