"""A Barbarian companion as Basics shows it (a Witch Doctor's Fetch, a Shaman's Spirit
Guide; Barbarians page), in the skill tabs' styles: points abilities (Life Points,
Mana, Standing) as stat rows, levels (Dexterity, Willpower, Toughness) as ladders,
and the Fetch's spell store; with the CP transferred.

Points bought right after points of the same ability join their event (e.g. 3 Life
Points becoming 6), and points taken off come off the last events that bought some.
A ladder's click buys every level up to it ("To buy the next level of skill, costs
the next level"), or takes a level off with those above. A spell slot is bought at a
level up to the ritual level (at most 10). Buying waits until the companion is
called (Rank 5, the first 50 CP spent on the character); taking off never does. No
Qt here.
"""

from __future__ import annotations

from pydantic import Field

from ..character import ImproveCompanion, Replay
from ..character.companions import (
    calling_findings,
    companion_entry,
    companion_of,
    companion_value,
    ritual_level,
)
from ..character.state import CharacterState, CompanionImprovement
from ..engine import CostEngine
from ..rules.companions import (
    MAX_SPELL_SLOT,
    POINT_ABILITIES,
    Companion,
    CompanionAbility,
    CompanionRow,
)
from ..rules.frozen import FrozenModel
from .catalogue import SHOWN_LEVELS


class CompanionChange(FrozenModel):
    """A change to the timeline made as one (one Undo)."""

    removed: list[int] = Field(default_factory=list[int])
    """The events taken out."""
    replaced: dict[int, ImproveCompanion] = Field(
        default_factory=dict[int, ImproveCompanion]
    )
    """Events put in place of others (by index), e.g. buying more points."""
    added: list[ImproveCompanion] = Field(default_factory=list[ImproveCompanion])
    """Events added at the end."""


class PointsBought(FrozenModel):
    """An event that bought points of an ability."""

    index: int
    event: ImproveCompanion


class PointsLine(FrozenModel):
    """A points ability (Life Points, Mana, Standing), shown as a stat row."""

    ability: CompanionAbility
    base: int
    value: int
    """Base plus points bought."""
    price: int
    """CP a point."""
    bought: list[PointsBought]
    """The events that bought points, in timeline order."""
    last: int
    """The timeline's last event index."""

    def more(self, count: int) -> CompanionChange:
        """Buy `count` points: joining the last event if it bought points of this
        ability (its note kept), else a new event."""
        if self.bought and self.bought[-1].index == self.last:
            latest = self.bought[-1]
            level = latest.event.level + count
            joined = latest.event.model_copy(update={"level": level})
            return CompanionChange(replaced={latest.index: joined})

        return CompanionChange(
            added=[ImproveCompanion(ability=self.ability, level=count)]
        )

    def less(self, count: int) -> CompanionChange | None:
        """Take off the last `count` points bought: events that bought no more go,
        and the one that bought more buys fewer, its note kept (None: fewer
        bought)."""
        if sum(b.event.level for b in self.bought) < count:
            return None

        removed: list[int] = []
        replaced: dict[int, ImproveCompanion] = {}
        left = count
        for bought in reversed(self.bought):
            if bought.event.level <= left:
                removed.append(bought.index)
                left -= bought.event.level
            else:
                level = bought.event.level - left
                replaced[bought.index] = bought.event.model_copy(
                    update={"level": level}
                )
                left = 0

            if not left:
                break

        return CompanionChange(removed=removed, replaced=replaced)


class LevelRung(FrozenModel):
    """A level of a ladder."""

    level: int
    cost: int
    """What buying it costs (the full price of the level)."""
    base: bool
    """The companion's own level (not bought, not taken off)."""
    index: int | None = None
    """The event that bought it, if bought."""
    buy: list[ImproveCompanion]
    """The events a click adds: each level from the next one up to it (empty: held
    already)."""
    remove: list[int]
    """The events a click takes off: it and the levels bought above it (empty: not
    bought)."""

    @property
    def owned(self) -> bool:
        """Whether the companion has it (its own, or bought)."""
        return self.base or self.index is not None

    @property
    def skipped(self) -> bool:
        """Not held, yet below the level held (e.g. Dexterity 4 bought without
        3, which the replay blocks): nothing to buy, as only the next level can
        be bought."""
        return not self.owned and not self.buy


class LevelLadder(FrozenModel):
    """A levels ability (Dexterity, Willpower, Toughness), shown as a ladder."""

    ability: CompanionAbility
    note: str
    """Its cost formula (e.g. "8 x level")."""
    rungs: list[LevelRung]


class SlotStep(FrozenModel):
    """A spell slot bought or taken off."""

    label: str
    name: str
    """Its accessible name (e.g. "Fetch Spells: a level 0 slot")."""
    change: CompanionChange


class SpellStore(FrozenModel):
    """A Fetch's spell store."""

    base: list[int]
    """Its base slots' levels."""
    slots: list[int]
    """Its slots' levels: the base ones, then those bought."""
    taken_off: list[SlotStep]
    """A bought slot taken off, for each."""
    new: list[SlotStep]
    """A slot of each level that can be bought."""
    note: str | None = None
    """Why no slot can be bought (e.g. no Magic Ritual yet)."""


class CompanionView(FrozenModel):
    """The character's companion, whether called yet or not."""

    name: str
    """"Fetch" or "Spirit Guide"."""
    waiting: list[str]
    """Why it can't be improved yet (empty: it can)."""
    summary: str
    """The CP transferred, and the abilities the character can borrow once called."""
    points: list[PointsLine]
    ladders: list[LevelLadder]
    spells: SpellStore | None
    """Its spell store (a Fetch's; None: a Spirit Guide has none)."""


def companion_view(replay: Replay, engine: CostEngine) -> CompanionView | None:
    """The companion of the character's class (None: neither a Witch Doctor nor a
    Shaman)."""
    state = replay.state
    companion = companion_of(state, engine)
    if companion is None:
        return None

    entry = companion_entry(state, engine)
    summary = f"{entry.cp if entry else 0} CP transferred (they count towards Rank)"
    if entry is not None:
        summary += f"; the character can borrow {entry.borrow} of its abilities"
        if entry.lost_cp:
            summary += f"; {entry.lost_cp} CP lost with a former Fetch"

    spells = companion.row(CompanionAbility.SPELLS)
    return CompanionView(
        name=companion.name.value,
        waiting=[f.message for f in calling_findings(companion, state)],
        summary=summary,
        points=[
            _points(companion, row, replay)
            for row in companion.rows
            if row.ability in POINT_ABILITIES
        ],
        ladders=[
            _ladder(companion, row, state)
            for row in companion.rows
            if row.ability not in POINT_ABILITIES
            and row.ability is not CompanionAbility.SPELLS
        ],
        spells=None if spells is None else _store(companion, spells, state, engine),
    )


def _held(
    state: CharacterState, ability: CompanionAbility
) -> list[CompanionImprovement]:
    """The improvements of an ability in force (not lost with a former Fetch), in
    timeline order."""
    return [c for c in state.companion if c.ability is ability and not c.lost]


def _points(companion: Companion, row: CompanionRow, replay: Replay) -> PointsLine:
    """A points ability's row."""
    bought: list[PointsBought] = []
    for held in _held(replay.state, row.ability):
        event = replay.results[held.index].event
        assert isinstance(event, ImproveCompanion)  # `state.companion` records these
        bought.append(PointsBought(index=held.index, event=event))

    return PointsLine(
        ability=row.ability,
        base=row.base,
        value=companion_value(companion, row, replay.state),
        price=row.price(1),
        bought=bought,
        last=len(replay.results) - 1,
    )


def _ladder(
    companion: Companion, row: CompanionRow, state: CharacterState
) -> LevelLadder:
    """A levels ability's ladder: from level 1 to two beyond the level held, at
    least `SHOWN_LEVELS` of them."""
    value = companion_value(companion, row, state)
    held = _held(state, row.ability)
    bought = {c.level: c.index for c in held}
    rungs = [
        LevelRung(
            level=level,
            cost=row.price(level),
            base=level <= row.base,
            index=bought.get(level) if level > row.base else None,
            buy=[
                ImproveCompanion(ability=row.ability, level=n)
                for n in range(value + 1, level + 1)
            ],
            remove=[c.index for c in held if c.level >= level],
        )
        for level in range(1, max(SHOWN_LEVELS, value + 2) + 1)
    ]
    return LevelLadder(ability=row.ability, note=str(row.cost), rungs=rungs)


def _store(
    companion: Companion,
    spells: CompanionRow,
    state: CharacterState,
    engine: CostEngine,
) -> SpellStore:
    """The Fetch's spell store: its slots, each bought one taken off, and a new slot
    of each level up to the ritual level (or why none)."""
    held = _held(state, CompanionAbility.SPELLS)
    name = f"{companion.name} Spells"
    taken_off = [
        SlotStep(
            label=f"Take off a level {c.level} slot",
            name=f"{name}: take off a level {c.level} slot",
            change=CompanionChange(removed=[c.index]),
        )
        for c in held
    ]
    slots = [*companion.spell_slots, *(c.level for c in held)]
    ritual = ritual_level(state, engine)
    if ritual is None:
        note = "A spell slot needs a Magic Ritual of the school: none yet"
        return SpellStore(
            base=companion.spell_slots,
            slots=slots,
            taken_off=taken_off,
            new=[],
            note=note,
        )

    new = [
        SlotStep(
            label=f"Level {level} ({spells.price(level)} CP)",
            name=f"{name}: a level {level} slot",
            change=CompanionChange(
                added=[ImproveCompanion(ability=CompanionAbility.SPELLS, level=level)]
            ),
        )
        for level in range(min(ritual, MAX_SPELL_SLOT) + 1)
    ]
    return SpellStore(
        base=companion.spell_slots, slots=slots, taken_off=taken_off, new=new
    )
