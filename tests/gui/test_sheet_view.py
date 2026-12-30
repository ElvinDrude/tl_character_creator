"""What the sheet's Defence and Weapons tabs show, worked out from a replay (no Qt):
the armour as worn and each what-if row, the penalties that matter, the items with
their problems, and each weapon's damage each way with its own rows."""

from collections.abc import Sequence

from tests.helpers import castings, member, piece, skill, weapon_skill
from tl_character_creator.character import Character, Created, Event, Replayer
from tl_character_creator.character.inventory import (
    ArmourItem,
    Item,
    ItemCasting,
    ShieldItem,
    WeaponFocus,
    WeaponItem,
    WornItem,
)
from tl_character_creator.engine import CostEngine
from tl_character_creator.engine.details import FavouredDetail
from tl_character_creator.gui.sheet_view import (
    AS_CARRIED,
    AS_WORN,
    DefenceView,
    WeaponsView,
    defence_view,
    weapons_view,
)
from tl_character_creator.rules.equipment import BodyLocation, ItemUse
from tl_character_creator.rules.weapons import WeaponType

EARTH_MAGE = Created(race="Human", classes=["Mage"], cp=2000)
WARRIOR = Created(race="Human", classes=["Warrior"], cp=500)
IRON_SKIN_4 = castings("Earth", "Mend (T)", "Iron Skin 2", "Iron Skin 4")


def character(events: Sequence[Event], *items: Item) -> Character:
    """A character with this timeline and inventory."""
    return Character(name="Test", events=list(events), inventory=list(items))


def defence(
    replayer: Replayer, engine: CostEngine, events: Sequence[Event], *items: Item
) -> DefenceView:
    """The Defence tab for a timeline and inventory."""
    made = character(events, *items)
    return defence_view(made, replayer.replay(made), engine)


def weapons(
    replayer: Replayer, engine: CostEngine, events: Sequence[Event], *items: Item
) -> WeaponsView:
    """The Weapons tab for a timeline and inventory."""
    made = character(events, *items)
    return weapons_view(made, replayer.replay(made), engine)


def test_effective_dexterity_names_what_adds_to_it(
    replayer: Replayer, engine: CostEngine
):
    """A ring's Permanent Dexterity 2 is named in how effective Dexterity is worked
    out (Dexterity 0, Dexterity Penalty 1, effective 1: the 2 was never named)."""
    ring = WornItem(
        name="Ring",
        castings=[
            ItemCasting(casting_list="Life", entry="Dexterity 2", use=ItemUse.PERMANENT)
        ],
    )
    leather = piece("Leather", BodyLocation.CHEST)
    view = defence(replayer, engine, [WARRIOR], ring, leather)
    worn = view.armour[0]
    assert worn.dexterity == 1
    assert worn.dexterity_how == (
        "+2 Dexterity 2 (Permanent, Ring), less the Dexterity Penalty of 1"
    )


def test_nothing_worn_nothing_explained(replayer: Replayer, engine: CostEngine):
    """With no armour, the penalties and effective Dexterity have no explanation
    ("0 armour points over 6 locations: 0" wrapped to three lines, twice)."""
    worn = defence(replayer, engine, [WARRIOR]).armour[0]
    assert [p.how for p in worn.penalties] == [""]
    assert worn.dexterity_how == ""


def test_a_penalty_names_the_armouring_that_sets_it(
    replayer: Replayer, engine: CostEngine
):
    """Iron Skin 4 counts as wearing armour: its row's Dexterity Penalty says the 4
    is its armouring ("0 armour points over 6 locations: 4" didn't add up)."""
    view = defence(replayer, engine, [EARTH_MAGE, *IRON_SKIN_4])
    iron_skin = next(row for row in view.armour if row.label == "Iron Skin 4")
    dexterity = next(p for p in iron_skin.penalties if p.name == "Dexterity Penalty")
    assert (dexterity.value, dexterity.how) == (
        4,
        "0 armour points over 6 locations, but Iron Skin 4's armouring: 4",
    )


def test_armour_as_worn_then_with_castings(replayer: Replayer, engine: CostEngine):
    """Leather on the chest, worn without its skill, is halved (2 to 1), named
    without the locations it covers (user: it's in the chest's card); the first row
    is as worn, then the Earth Mage's Iron Skin at each duration (the best of the
    protective values: 4 for 15 minutes, 2 down-cast to the chain's Iron Skin 2)."""
    leather = piece("Leather")
    view = defence(replayer, engine, [EARTH_MAGE, *IRON_SKIN_4], leather)
    worn = view.armour[0]
    chest = next(at for at in worn.locations if at.location is BodyLocation.CHEST)
    assert (worn.label, chest.normal, chest.halved) == (AS_WORN, 1, True)
    assert chest.parts[0].source == "Leather, layer 1: no skill, halved"
    rows = [(a.duration, a.label, a.summary) for a in view.armour[1:3]]
    assert rows == [
        ("15 minutes", "Iron Skin 4", "Normal 4"),
        ("1 hour", "Iron Skin 4 as Iron Skin 2", "Normal 2"),
    ]


def test_the_casting_penalty_only_with_castings(replayer: Replayer, engine: CostEngine):
    """The Casting Penalty is shown to a character with castings (the design); the
    Dexterity Penalty to everyone, under it (user, 2026-12-29). Chain without its
    skill counts double (4 a location doubled: 48 over 6 locations)."""
    chain = ArmourItem(armour="Chain", locations=list(BodyLocation))

    def penalties(events: Sequence[Event]) -> list[str]:
        """The penalties shown as worn."""
        view = defence(replayer, engine, events, chain)
        return [p.name for p in view.armour[0].penalties]

    assert penalties([WARRIOR]) == ["Dexterity Penalty"]
    mage = [EARTH_MAGE, *IRON_SKIN_4]
    assert penalties(mage) == ["Casting Penalty", "Dexterity Penalty"]
    casting = defence(replayer, engine, mage, chain).armour[0].penalties[0]
    assert (casting.value, casting.how) == (8, "48 armour points over 6 locations: 8")


def test_manoeuvre_in_armour_is_named(replayer: Replayer, engine: CostEngine):
    """Manoeuvre in Armour takes 1 off the Dexterity Penalty per level, and says so
    (user, 2026-12-29)."""
    leather = ArmourItem(armour="Leather", locations=list(BodyLocation))
    events = [WARRIOR, skill("Manoeuvre in Armour (per level)", 1)]
    view = defence(replayer, engine, events, leather)
    [dexterity] = view.armour[0].penalties
    assert (dexterity.value, dexterity.how) == (
        3,
        "24 armour points over 6 locations: 4, less 1 for Manoeuvre in Armour",
    )


def test_effective_dexterity(replayer: Replayer, engine: CostEngine):
    """Manoeuvre in Armour and Dexterity both offset the armour's penalty: a penalty
    of 4, Manoeuvre in Armour 1 and Dexterity 4 leave 1 effective Dexterity (user,
    2026-12-29); Dexterity as bought is shown too."""
    leather = ArmourItem(armour="Leather", locations=list(BodyLocation))
    events = [
        Created(race="Human", classes=["Warrior"], cp=800),
        *(skill("Dexterity (per level)", n) for n in range(1, 5)),
        skill("Manoeuvre in Armour (per level)", 1),
    ]
    view = defence(replayer, engine, events, leather)
    worn = view.armour[0]
    assert ("Dexterity", 4) in view.stats
    assert [(p.name, p.value) for p in worn.penalties] == [("Dexterity Penalty", 3)]
    assert (worn.dexterity, worn.dexterity_how) == (
        1,
        "less the Dexterity Penalty of 3",
    )


def test_items_are_listed_with_their_problems(replayer: Replayer, engine: CostEngine):
    """Each item is listed by kind with its place in the inventory, the castings it
    holds and what the guild's rules say against it (a Pathfinder "never wear[s]
    heavy armour")."""
    chain, leather = piece("Chain"), piece("Leather")
    ring = WornItem(
        name="Ring of Strength",
        castings=[
            ItemCasting(casting_list="Earth", entry="Strength", use=ItemUse.DAILY)
        ],
    )
    view = defence(replayer, engine, [member("Pathfinders")], chain, ring, leather)
    assert [(i.index, i.label) for i in view.pieces] == [
        (0, chain.label()),
        (2, leather.label()),
    ]
    assert view.pieces[0].problems == [
        f'{chain.label()}: heavy armour (Pathfinders: "never wear heavy armour.")'
    ]
    assert view.pieces[1].problems == []
    assert [(i.index, i.castings) for i in view.worn] == [(1, ["Daily Strength"])]


def test_an_unknown_item_keeps_the_places_after_it(
    replayer: Replayer, engine: CostEngine
):
    """An item of a kind the rules data doesn't have is left out of the values (by the
    replay) but listed, to be removed; the items after it keep their places in the
    inventory as saved."""
    lost = WeaponItem(weapon="Lightsaber")
    view = defence(replayer, engine, [WARRIOR], lost, ShieldItem(area=3))
    assert [(i.index, i.label) for i in view.unknown] == [(0, "Lightsaber")]
    assert [s.item.index for s in view.shields] == [1]


def test_each_weapon_has_its_own_rows(replayer: Replayer, engine: CostEngine):
    """Two swords of one label, one the Favoured Weapon: each card has its own place
    in the inventory and its own rows (Blade Sharp 1 on 4, or on 5)."""
    one_sharp = WeaponType.ONE_HANDED_SHARP
    events = [
        EARTH_MAGE,
        *weapon_skill("1H Weapon", one_sharp, 1),
        skill("Favoured Weapon", detail=FavouredDetail(type=one_sharp)),
        *castings("Earth", "Mend (T)", "Blade Sharp 1"),
    ]
    favoured = WeaponItem(weapon="1H Sword", focus=WeaponFocus.FAVOURED)
    view = weapons(
        replayer,
        engine,
        events,
        WeaponItem(weapon="1H Sword"),
        piece("Leather"),
        favoured,
    )
    shown = [
        (
            card.item.index if card.item else None,
            [c.damage for c in card.modes[0].cases],
        )
        for card in view.cards
    ]
    assert shown == [(0, [4, 5]), (2, [5, 6, 5])]
    plain = view.cards[0].modes[0].cases[0]
    assert (plain.label, plain.duration) == (AS_CARRIED, None)


def test_a_weapon_used_two_ways(replayer: Replayer, engine: CostEngine):
    """A 2H Spear is Sharp with the head (7) and Blunt with the haft (6): a mode
    each, halved without a skill."""
    view = weapons(replayer, engine, [WARRIOR], WeaponItem(weapon="2H Spear"))
    [card] = view.cards
    modes = [(m.damage_type, m.cases[0].damage) for m in card.modes]
    assert modes == [("Sharp", 3), ("Blunt", 3)]


def test_claws_have_a_card_of_their_own(replayer: Replayer, engine: CostEngine):
    """Claws from Claw Hand are no inventory item: their card has only the what-if
    rows (they're there only while it's cast; Claw Hand 3 has no lower step to
    down-cast to)."""
    druid = Created(race="Elf", classes=["Priest"], cp=2000, path="Nature")
    events = [druid, *castings("Animal", "Claw Hand 3")]
    [claws] = weapons(replayer, engine, events).cards
    assert (claws.item, claws.title) == (None, "Claws (Claw Hand)")
    assert [c.label for c in claws.modes[0].cases] == ["Claw Hand 3"]
