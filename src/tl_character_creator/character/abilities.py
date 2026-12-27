"""What the character sheet lists besides numbers: titles, abilities, innate castings,
immunities, resistances and other bonuses, with their numbers worked out.

They come from the current guild (or an OutKingdom class section), from bonuses kept
from former guilds (at their value on leaving), and from guild group ranks: only
the title in force counts (see `ranks`), and a `[LOSE]` rank bonus needs membership of a
guild in that group.
"""

from __future__ import annotations

from datetime import date

from ..engine import ChoiceValue, CostEngine, CreatedCasting
from ..rules.effects import (
    Ability,
    Amount,
    CastingModifier,
    Effect,
    Equipment,
    Immunity,
    InnateCasting,
    Narrative,
    Resistance,
    TreatedAsHaving,
    amount_value,
)
from ..rules.frozen import FrozenModel
from .armour import ArmourSheet
from .combat import WeaponDamage
from .companions import CompanionEntry, companion_entry
from .equipment_rules import EquipmentCheck, equipment_check
from .heroes import known
from .inventory import ShieldItem, WeaponItem
from .ranks import rank_items
from .shields import ShieldBreakage
from .state import CharacterState
from .stats import bonuses_in_force
from .titles import guild_title
from .whatif import (
    ArmourCase,
    ShieldWhatIf,
    WeaponWhatIf,
    armour_what_if,
    plain_armour,
    plain_shield,
    plain_weapon_damage,
    shield_what_if,
    weapon_what_if,
)

_LISTED = (
    Ability,
    InnateCasting,
    Immunity,
    Resistance,
    CastingModifier,
    TreatedAsHaving,
    Equipment,
    Narrative,
)
"""Effect types the sheet lists (stats are in `stats`, costs and access elsewhere)."""


class SheetEntry(FrozenModel):
    """One line of the character sheet's abilities."""

    kind: str
    """The effect type ("ability", "innate_casting", "immunity", ...)."""
    name: str
    text: str | None = None
    level: int | None = None
    uses_per_day: int | None = None
    pool: int | None = None
    condition: str | None = None
    source: str
    """The site text it comes from."""
    origin: str
    """The guild, rank or former guild it comes from."""
    chosen: str | None = None
    """What the guild pick behind it named (a chain, an immunity, a vow, ...)."""


class HeroAbilityEntry(FrozenModel):
    """A Hero Ability on the character sheet."""

    name: str
    tier: int
    """How much Kingdom Favour has been put into it, which decides how strong it
    is: Flexible Fighter bought "For 1 KF" is tier 1, "For 2 KF" tier 2 (with the
    tier 1 effects too). Buying it again ("more potent") adds to it. A Hero Ability
    from a GM or a Spiritual Influence gives the tier it was granted at."""
    source: str
    text: str | None
    parameters: dict[str, str]
    known: bool
    """A known Hero Ability (with its effects), or text only."""


class InfluenceEntry(FrozenModel):
    """A Spiritual Influence on the character sheet."""

    name: str
    casting_list: str
    level: int
    started: date
    ends: date | None
    uses: int | None
    used: int
    ended: bool
    """Past its end date, or its uses used up."""


class CharacterSheet(FrozenModel):
    """The character's title, listed abilities, Hero Abilities, Spiritual Influences,
    Barbarian companion and player-created castings."""

    title: str | None
    entries: list[SheetEntry]
    hero_abilities: list[HeroAbilityEntry]
    influences: list[InfluenceEntry]
    companion: CompanionEntry | None
    """A Witch Doctor's Fetch or a Shaman's Spirit Guide, once called."""
    created_castings: list[CreatedCasting]
    """Player-created castings known (as rituals; instant casts are purchases)."""
    weapons: list[WeaponDamage]
    """The Normal damage of each weapon in the inventory, each way it's used, with
    items' Permanent castings ("always active")."""
    weapons_with_castings: list[WeaponWhatIf]
    """The same with the character's own castings on, at full strength and down-cast
    (and claws from Claw Hand)."""
    armour: ArmourSheet
    """The protection at each body location, with items' Permanent castings."""
    armour_with_castings: list[ArmourCase]
    """The same with the character's own castings on, at full strength and
    down-cast."""
    shields: list[ShieldBreakage]
    """Each shield's Breakage Value, with items' Permanent castings."""
    shields_with_castings: list[ShieldWhatIf]
    """The same with the character's own castings on, at full strength and
    down-cast."""
    equipment: EquipmentCheck
    """Items the guild's requirements or a vow bar (e.g. heavy armour for a
    Pathfinder)."""


def character_sheet(
    state: CharacterState, engine: CostEngine, today: date | None = None
) -> CharacterSheet:
    """The character's title and abilities now (`today` decides which Spiritual
    Influences have ended; default: the real date)."""
    entries: list[SheetEntry] = []
    for bonus in bonuses_in_force(state, engine):
        effect = bonus.active.effect
        where = f"kept from {bonus.guild}" if bonus.kept else bonus.guild or ""
        if isinstance(effect, _LISTED):
            entry = _entry(
                effect, bonus.active.source, where, bonus.guild_rank, bonus.rank
            )
            if bonus.active.chosen:
                chosen = "; ".join(describe_value(v) for v in bonus.active.chosen)
                entry = entry.model_copy(update={"chosen": chosen})

            entries.append(entry)

    for rank_title, items in rank_items(state, engine):
        for item_text, effect in items:
            if isinstance(effect, _LISTED):
                entries.append(
                    _entry(
                        effect,
                        item_text,
                        rank_title,
                        state.guild_rank or 1,
                        state.rank,
                    )
                )

    on = today or date.today()
    heroes = [
        HeroAbilityEntry(
            name=h.name,
            tier=h.tier,
            source=h.source_label(),
            text=h.text,
            parameters=dict(h.parameters),
            known=known(h.name, engine) is not None,
        )
        for h in state.hero_abilities
    ]
    influences = [
        InfluenceEntry(
            name=i.name,
            casting_list=i.casting_list,
            level=i.level,
            started=i.started,
            ends=i.ends,
            uses=i.uses,
            used=i.used,
            ended=i.ended(on),
        )
        for i in state.influences
        if not i.removed
    ]
    return CharacterSheet(
        title=guild_title(state, engine),
        entries=entries,
        hero_abilities=heroes,
        influences=influences,
        companion=companion_entry(state, engine),
        created_castings=list(state.created_castings),
        weapons=[
            damage
            for item in state.inventory
            if isinstance(item, WeaponItem)
            for damage in plain_weapon_damage(item, state, engine)
        ],
        weapons_with_castings=weapon_what_if(state, engine),
        armour=plain_armour(state, engine),
        armour_with_castings=armour_what_if(state, engine),
        shields=[
            plain_shield(item, state, engine)
            for item in state.inventory
            if isinstance(item, ShieldItem)
        ],
        shields_with_castings=shield_what_if(state, engine),
        equipment=equipment_check(state, engine),
    )


def describe_value(value: ChoiceValue) -> str:
    """A pick's value in words: "Paralysis", "Fire: Fire Dart", "Magic Ritual (Fire)
    3", "Fire level 0", "Tree Recall 2"."""
    if value.chain is not None:
        return f"{value.casting_list}: {value.chain}"

    if value.text is not None:
        words = value.text
    elif value.skill is not None:
        where = f" ({value.casting_list})" if value.casting_list else ""
        words = f"{value.skill}{where}"
    else:
        words = f"{value.casting_list} level"

    return words if value.level is None else f"{words} {value.level}"


def _entry(
    effect: Effect, source: str, origin: str, guild_rank: int, rank: int
) -> SheetEntry:
    """A sheet line for one effect, with its numbers worked out."""

    def value(amount: Amount | None) -> int | None:
        """An amount's number at the character's Guild Rank and Rank."""
        return None if amount is None else amount_value(amount, guild_rank, rank)

    name, text = source, None
    level = uses = pool = None
    if isinstance(effect, Ability):
        name, text = effect.name, effect.text
        level, uses, pool = (
            value(effect.level),
            value(effect.uses_per_day),
            value(effect.pool),
        )
    elif isinstance(effect, InnateCasting):
        name, text = effect.casting, effect.target
        level, uses = value(effect.level), value(effect.uses_per_day)
    elif isinstance(effect, Immunity):
        name = f"Immune to {effect.to}"
    elif isinstance(effect, Resistance):
        name, level = f"{effect.against} Resistance", value(effect.amount)
    elif isinstance(effect, CastingModifier):
        name, text, level = "Casting modifier", effect.change, value(effect.level_bonus)
    elif isinstance(effect, TreatedAsHaving):
        name, text = effect.skill, effect.scope
    elif isinstance(effect, Equipment):
        name = f"{effect.quality} {' or '.join(effect.choose)}"
    elif isinstance(effect, Narrative):
        name, text = "Note", effect.text or source

    return SheetEntry(
        kind=effect.type.value,
        name=name,
        text=text,
        level=level,
        uses_per_day=uses,
        pool=pool,
        condition=effect.condition,
        source=source,
        origin=origin,
    )
