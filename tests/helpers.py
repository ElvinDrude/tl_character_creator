"""Builders the tests share: timelines replayed, purchases bought, findings read."""

from collections.abc import Sequence

from tl_character_creator.character import (
    Buy,
    Character,
    CharacterCheck,
    Event,
    FreeSource,
    GrantFree,
    Replay,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.abilities import CharacterSheet
from tl_character_creator.character.armour import ArmourSheet, LocationArmour
from tl_character_creator.character.inventory import ArmourItem, Item
from tl_character_creator.character.whatif import ArmourCase, WeaponCase
from tl_character_creator.engine import (
    CastingPurchase,
    Check,
    CostEngine,
    PricingContext,
    Purchase,
    Severity,
    SkillPurchase,
    WeaponDetail,
)
from tl_character_creator.rules.equipment import BodyLocation
from tl_character_creator.rules.names import MULTIPLIERS
from tl_character_creator.rules.skill_names import MasteryStep, SkillName
from tl_character_creator.rules.weapons import WeaponType

STRENGTH = [
    SkillName.STRENGTH.value,
    *(f"{word} {SkillName.STRENGTH}" for word in MULTIPLIERS[1:4]),
]
"""Strength to Quadruple Strength, in order."""


def play(replayer: Replayer, *events: Event) -> Replay:
    """Replay a timeline."""
    return replayer.replay(Character(name="Test", events=list(events)))


def checks(replay: Replay, index: int) -> list[tuple[str, Severity]]:
    """One event's own findings as (check, severity) pairs, leaving out the cost
    engine's (e.g. "not taught" without a guild's Advanced Training)."""
    own = {c.value for c in CharacterCheck}
    return [
        (f.check, f.severity) for f in replay.results[index].findings if f.check in own
    ]


def all_checks(replay: Replay, index: int) -> list[tuple[str, Severity]]:
    """One event's findings, the cost engine's too, as (check, severity) pairs."""
    return [(f.check, f.severity) for f in replay.results[index].findings]


def skill(
    name: str,
    level: int = 0,
    approved: Sequence[Check | CharacterCheck] = (),
    **extra: object,
) -> Buy:
    """Buy a skill step or level (with any findings approved), e.g. with a detail."""
    purchase = SkillPurchase(skill=name, level=level, **extra)  # pyright: ignore[reportArgumentType]
    return Buy(purchase=purchase, approved=list(approved))


def free(name: str, source: FreeSource = FreeSource.GUILD) -> GrantFree:
    """A skill given free (by the guild, unless said otherwise)."""
    return GrantFree(purchase=SkillPurchase(skill=name), source=source)


def weapon_skill(chain: str, weapon_type: WeaponType, steps: int) -> list[Buy]:
    """A weapon chain's first steps for a weapon type, e.g. 1H Weapon Proficiency
    and Specialisation for 1H Sharp."""
    detail = WeaponDetail(type=weapon_type)
    return [
        skill(f"{chain} {step}", detail=detail) for step in list(MasteryStep)[:steps]
    ]


def strength(levels: int) -> list[Buy]:
    """Strength, then Double Strength ..., `levels` of them."""
    return [skill(name) for name in STRENGTH[:levels]]


def casting(
    casting_list: str,
    entry: str,
    approved: Sequence[Check | CharacterCheck] = (),
) -> Buy:
    """Buy a spell or miracle (with any findings approved)."""
    purchase = CastingPurchase(casting_list=casting_list, entry=entry)
    return Buy(purchase=purchase, approved=list(approved))


def castings(casting_list: str, *entries: str) -> list[Buy]:
    """Buy castings from a list, in order."""
    return [casting(casting_list, entry) for entry in entries]


def sheet_of(
    replayer: Replayer,
    engine: CostEngine,
    events: Sequence[Event],
    items: Sequence[Item] = (),
) -> CharacterSheet:
    """The character sheet for a timeline and inventory."""
    character = Character(name="Test", events=list(events), inventory=list(items))
    return character_sheet(replayer.replay(character).state, engine)


def cost(engine: CostEngine, purchase: Purchase, context: PricingContext) -> int:
    """A purchase's price in CP."""
    return engine.price(purchase, context).cost


def calls(case: WeaponCase) -> list[str]:
    """A weapon what-if row's Power damage calls, e.g. "Fire 2"."""
    return [call.label() for call in case.power]


def piece(armour: str, *where: BodyLocation, **extra: object) -> ArmourItem:
    """A piece of armour covering some locations (the chest by default)."""
    locations = list(where) or [BodyLocation.CHEST]
    return ArmourItem(armour=armour, locations=locations, **extra)  # pyright: ignore[reportArgumentType]


def at(
    armour: ArmourSheet | ArmourCase | Sequence[LocationArmour],
    location: BodyLocation = BodyLocation.CHEST,
) -> LocationArmour:
    """The armour at one body location (the chest by default), of a sheet, an armour
    what-if row or a list of locations."""
    if isinstance(armour, ArmourCase):
        armour = armour.armour

    locations = armour.locations if isinstance(armour, ArmourSheet) else armour
    return next(found for found in locations if found.location is location)
