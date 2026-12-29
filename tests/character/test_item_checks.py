"""Warnings about inventory items, approved on the item as a warning on an event is
(user, 2026-12-29: they belong in the findings, to be accepted)."""

from collections.abc import Sequence

from tests.helpers import member, piece
from tl_character_creator.character import Character, Created, Replayer
from tl_character_creator.character.findings import CharacterCheck
from tl_character_creator.character.inventory import ArmourItem, Item, ShieldItem
from tl_character_creator.character.item_checks import ItemFinding, item_findings
from tl_character_creator.engine import CostEngine, Severity
from tl_character_creator.rules.equipment import Quality

WARRIOR = Created(race="Human", classes=["Warrior"], cp=50)


def found(
    replayer: Replayer, engine: CostEngine, created: Created, items: Sequence[Item]
) -> list[ItemFinding]:
    """The item findings for a character with this inventory."""
    character = Character(name="Test", events=[created], inventory=list(items))
    return item_findings(replayer.replay(character).state, engine)


def test_a_quality_split_spending_too_much(replayer: Replayer, engine: CostEngine):
    """Superior armour has 1 point of quality bonus: spending 1 on each penalty is a
    warning about that piece; approved on it, it's approved."""
    greedy = piece(
        "Chain",
        quality=Quality.SUPERIOR,
        lower_dexterity_penalty=1,
        lower_casting_penalty=1,
    )
    [finding] = found(replayer, engine, WARRIOR, [piece("Leather"), greedy])
    assert finding == ItemFinding(
        place=1,
        check=CharacterCheck.ARMOUR_QUALITY,
        severity=Severity.WARNING,
        message=f"{greedy.label()}: spends 2 of its quality's 1",
        approved=False,
    )
    approved = greedy.model_copy(update={"approved": [CharacterCheck.ARMOUR_QUALITY]})
    [finding] = found(replayer, engine, WARRIOR, [approved])
    assert finding.approved


def test_guild_rules_and_shields(replayer: Replayer, engine: CostEngine):
    """A Pathfinder's heavy armour and large shield break the guild's rules (518),
    and a shield without its Proficiency can't be used: each a warning about its
    item; Reinforced Leather for a Forester is a note (barred if it's studded)."""
    chain, shield = piece("Chain"), ShieldItem(area=3)
    shown = [
        (f.place, f.check, f.severity)
        for f in found(replayer, engine, member("Pathfinders"), [chain, shield])
    ]
    assert shown == [
        (0, CharacterCheck.EQUIPMENT, Severity.WARNING),
        (1, CharacterCheck.SHIELD, Severity.WARNING),
    ]
    studded = ArmourItem(armour="Reinforced Leather", locations=chain.locations)
    [note] = found(replayer, engine, member("Foresters"), [studded])
    assert (note.check, note.severity, note.approved) == (
        CharacterCheck.EQUIPMENT,
        Severity.NOTE,
        False,
    )
