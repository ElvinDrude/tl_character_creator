"""Builders the tests share: timelines replayed, purchases bought, findings read."""

from collections.abc import Sequence
from pathlib import Path

from tl_character_creator.character import (
    Buy,
    Character,
    CharacterCheck,
    Created,
    Event,
    FreeSource,
    GrantFree,
    GuildJoining,
    Replay,
    Replayer,
    character_sheet,
)
from tl_character_creator.character.abilities import CharacterSheet
from tl_character_creator.character.armour import ArmourSheet, LocationArmour
from tl_character_creator.character.inventory import ArmourItem, Item
from tl_character_creator.character.state import CharacterState
from tl_character_creator.character.whatif import ArmourCase, WeaponCase
from tl_character_creator.engine import (
    AdeptDetail,
    ArmourDetail,
    BackgroundDetail,
    CastingPurchase,
    Check,
    CombinedPurchase,
    CostEngine,
    FavouredDetail,
    GuildMembership,
    PricingContext,
    Purchase,
    Severity,
    SkillPurchase,
    WeaponDetail,
)
from tl_character_creator.rules import DataSet
from tl_character_creator.rules.equipment import BodyLocation
from tl_character_creator.rules.names import MULTIPLIERS
from tl_character_creator.rules.skill_names import MasteryStep, SkillName
from tl_character_creator.rules.weapons import WeaponType

SHEETS = Path(__file__).parent / "characters"
"""The transcribed characters' sheets (the monsters, in a folder of their own, aren't
among them)."""


ELF_MAGE = Created(race="Elf", classes=["Mage"])
"""A new Elf Mage."""

GUARDS = GuildJoining(guild="Guards")
GLADIATORS = GuildJoining(guild="Gladiators")
ANIMAL_DRUIDS = GuildJoining(guild="Druids", subtype="Animal")
PATHFINDERS = GuildJoining(
    guild="Pathfinders", choices={"pathfinder_weapon_chain": ["Dagger"]}
)
"""The Pathfinders, with the half-cost Dagger chain."""
WARDENS = GuildJoining(
    guild="Wardens",
    choices={
        "warden_weapon_chain": ["Staff"],
        "warden_training": ["Magic (primary school to any level)"],
    },
)
"""The Wardens, with the half-cost Staff chain and Magic training."""


def sheet_files() -> list[Path]:
    """Every transcribed character's sheet, by name."""
    return sorted(SHEETS.glob("*.yaml"))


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


def messages(
    replay: Replay,
    index: int,
    check: Check | CharacterCheck,
    severity: Severity | None = None,
) -> list[str]:
    """One event's messages for one check (of one severity, if given), e.g. its rules
    change notes."""
    return [
        f.message
        for f in replay.results[index].findings
        if f.check == check and (severity is None or f.severity is severity)
    ]


def member(
    guild: str,
    classes: Sequence[str] = ("Warrior",),
    race: str = "Human",
    cp: int = 50,
    **extra: object,
) -> Created:
    """A character created in a guild (e.g. `path`, or the joining's `subtype` and
    `choices`, given by name)."""
    joining = {k: extra.pop(k) for k in ("subtype", "choices") if k in extra}
    joins = GuildJoining(guild=guild, **joining)  # pyright: ignore[reportArgumentType]
    return Created(race=race, classes=list(classes), cp=cp, joins=joins, **extra)  # pyright: ignore[reportArgumentType]


def in_guild(
    context: PricingContext, guild: str, **choices: list[str]
) -> PricingContext:
    """The same pricing context in a guild, with these picks."""
    membership = GuildMembership(guild=guild, choices=choices)
    return context.model_copy(update={"guild": membership})


def skill(
    name: str,
    level: int = 0,
    approved: Sequence[Check | CharacterCheck] = (),
    **extra: object,
) -> Buy:
    """Buy a skill step or level (with any findings approved), e.g. with a detail."""
    purchase = SkillPurchase(skill=name, level=level, **extra)  # pyright: ignore[reportArgumentType]
    return Buy(purchase=purchase, approved=list(approved))


def free(
    skill: str | SkillPurchase, source: FreeSource = FreeSource.GUILD
) -> GrantFree:
    """A skill given free (by the guild, unless said otherwise)."""
    purchase = SkillPurchase(skill=skill) if isinstance(skill, str) else skill
    return GrantFree(purchase=purchase, source=source)


def background(name: str, level: int = 0) -> SkillPurchase:
    """A background skill at a level (e.g. Climbing)."""
    detail = BackgroundDetail(name=name)
    return SkillPurchase(skill=SkillName.BACKGROUND_SKILLS, level=level, detail=detail)


def free_background(name: str, level: int = 0) -> GrantFree:
    """A background skill given free (e.g. one of a background's starting skills)."""
    return free(background(name, level), FreeSource.BACKGROUND)


def ritual(casting_list: str, level: int, skill: str = SkillName.MAGIC_RITUAL) -> Buy:
    """Buy a level of a ritual skill for a list (Magic Ritual unless said, e.g.
    Religious Ceremony or Enchant Item)."""
    return Buy(
        purchase=SkillPurchase(skill=skill, level=level, casting_list=casting_list)
    )


def adept(skill: str, ability: str, level: int = 1, **detail: object) -> SkillPurchase:
    """An Adept ability at a level, for what the detail names (e.g. `type` for a
    Weapon Adept, `casting_list` and `chain` for a Magic Adept)."""
    found = AdeptDetail(ability=ability, **detail)  # pyright: ignore[reportArgumentType]
    return SkillPurchase(skill=skill, level=level, detail=found)


def multicast(casting_list: str, *entries: str, skill: str = "Multicast") -> Buy:
    """Buy a Multicast (or a Combined Prayer, `skill`) of castings from one list."""
    parts = [CastingPurchase(casting_list=casting_list, entry=e) for e in entries]
    return Buy(purchase=CombinedPurchase(skill=skill, parts=list(parts)))


def favoured(style: WeaponType | str, weapon: str | None = None) -> Buy:
    """Buy Favoured Weapon for a weapon used in a style (e.g. a 1H Sharp sword)."""
    detail = FavouredDetail(type=WeaponType(style), weapon=weapon)
    return skill(SkillName.FAVOURED_WEAPON, detail=detail)


def armour_skill(chain: str, steps: int, layer: int = 1) -> list[Buy]:
    """An armour chain's first steps for a layer (e.g. Chain Proficiency to
    Expertise)."""
    detail = ArmourDetail(layer=layer)
    return [
        skill(f"{chain} {step}", detail=detail) for step in list(MasteryStep)[:steps]
    ]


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


def replay_of(
    replayer: Replayer, events: Sequence[Event], items: Sequence[Item] = ()
) -> Replay:
    """Replay a timeline, with this inventory (`play` has none)."""
    return replayer.replay(
        Character(name="Test", events=list(events), inventory=list(items))
    )


def state_of(
    replayer: Replayer, events: Sequence[Event], items: Sequence[Item] = ()
) -> CharacterState:
    """The state after a timeline, with this inventory."""
    return replay_of(replayer, events, items).state


def sheet_of(
    replayer: Replayer,
    engine: CostEngine,
    events: Sequence[Event],
    items: Sequence[Item] = (),
) -> CharacterSheet:
    """The character sheet for a timeline and inventory."""
    return character_sheet(state_of(replayer, events, items), engine)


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


def entry_at(data: DataSet, casting_list: str, level: int) -> str:
    """The first entry of a list at a level (e.g. Fire level 0: "Ignite")."""
    return next(
        e.name for e in data.casting_list(casting_list).entries if e.level == level
    )
