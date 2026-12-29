"""A character being edited: its timeline, replayed after every change, with undo.

The GUI never changes a replayed state: every edit is a change to the timeline (events
added at the end, or removed) or to the inventory, after which the whole timeline is
replayed under the current rules. Replaying even a long timeline takes well under a
tenth of a second.

No Qt here, so the editing rules can be tested without a display.
"""

from __future__ import annotations

from collections.abc import Collection
from pathlib import Path

from pydantic import ValidationError

from ..character import (
    Buy,
    Character,
    CharacterCheck,
    Created,
    Demoted,
    EarnCP,
    Event,
    FreeSource,
    GrantFree,
    GuildJoining,
    JoinGuild,
    LeaveGuild,
    MakeChoice,
    NameTitle,
    Promoted,
    ReduceSurcharge,
    Replay,
    Replayer,
)
from ..character.inventory import Item
from ..engine import Check, CostEngine
from ..rules.characters import rank_of
from ..saves import load_character, save_character

JOINING_CP = "CP earned since joining the guild (sets the Guild Rank)"
"""The note on the CP the session puts just after a guild joining, to give the
character a Guild Rank below their Rank (`Session.set_guild_rank`)."""


class Session:
    """A character being edited, with its replay, the file it belongs to, and undo."""

    def __init__(
        self, replayer: Replayer, character: Character, path: Path | None = None
    ) -> None:
        """Edit this character (from `path`, if it was opened from a file)."""
        self._replayer = replayer
        self._character = character
        self._replay = replayer.replay(character)
        self._path = path
        self._undo: list[Character] = []
        self._redo: list[Character] = []
        self._saved = character
        self.load_changes: list[str] = []
        """What changed since the file was saved (rules snapshot, totals): see
        `saves.Loaded.changes`."""

    @classmethod
    def new(
        cls,
        replayer: Replayer,
        name: str,
        race: str,
        classes: list[str],
    ) -> Session:
        """A new character: just created, with the starting CP."""
        created = Created(race=race, classes=classes)
        return cls(replayer, Character(name=name, events=[created]))

    @classmethod
    def open(cls, replayer: Replayer, path: Path) -> Session:
        """A saved character (a `SaveError` if the file isn't one)."""
        loaded = load_character(path, replayer)
        session = cls(replayer, loaded.character, path)
        session.load_changes = loaded.changes
        return session

    @property
    def replayer(self) -> Replayer:
        """The replayer (and through it, the cost engine)."""
        return self._replayer

    @property
    def character(self) -> Character:
        """The character as it stands."""
        return self._character

    @property
    def replay(self) -> Replay:
        """The character's timeline, replayed."""
        return self._replay

    @property
    def path(self) -> Path | None:
        """The file the character was opened from or last saved to."""
        return self._path

    @property
    def modified(self) -> bool:
        """Whether there are changes not yet saved."""
        return self._character != self._saved

    @property
    def can_undo(self) -> bool:
        """Whether there's a change to undo."""
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        """Whether there's an undone change to redo."""
        return bool(self._redo)

    def save(self, path: Path | None = None) -> None:
        """Save to `path`, or to the file it came from."""
        target = path or self._path
        if target is None:
            raise ValueError("no file to save to")

        save_character(self._character, target, self._replayer)
        self._path = target
        self._saved = self._character

    def add(self, *events: Event) -> None:
        """Add events at the end of the timeline."""
        if events:
            self._change([*self._character.events, *events])

    def replace(self, index: int, event: Event) -> None:
        """Put `event` in place of event `index` (not the creation), keeping its
        place in the timeline (e.g. a guild choice changed)."""
        if index == 0:
            raise ValueError("the creation can't be replaced by another event")

        self._replace_event(index, event)

    def take_free(self, index: int) -> str | None:
        """Make bought event `index` one of its guild's free skills, in its place (a
        `GrantFree` from the guild: e.g. a Warden's Armour Proficiency bought with
        CP), if the guild of its time gives that skill free and has one left then.
        If not, nothing changes, and the reason is returned."""
        event = self._character.events[index]
        if not isinstance(event, Buy):
            raise ValueError(f"event {index} isn't bought, so it can't be made free")

        free = GrantFree(
            purchase=event.purchase,
            source=FreeSource.GUILD,
            note=event.note,
            approved=event.approved,
        )
        events = list(self._character.events)
        events[index] = free
        character = self._character.model_copy(update={"events": events})
        replay = self._replayer.replay(character)
        refused = _free_skill_messages(replay, index)
        if refused:
            return refused[0]

        for later in range(index + 1, len(events)):  # a later one's free skill
            taken = _free_skill_messages(replay, later)
            if len(taken) > len(_free_skill_messages(self._replay, later)):
                return (
                    f"event {later} takes the free skill already: "
                    f"{taken[0][0].lower()}{taken[0][1:]}"
                )

        self._undo.append(self._character)
        self._redo.clear()
        self._character, self._replay = character, replay
        return None

    def remake(self, removed: Collection[int], event: Event | None) -> None:
        """Take events out and add `event` (if any) at the end, as one change
        (e.g. a Gladiator's Daily Power Armour set again: the old settings go, and
        the new one is priced with the stats as they now are)."""
        if 0 in removed:
            raise ValueError("the creation can't be removed")

        events = [e for i, e in enumerate(self._character.events) if i not in removed]
        self._change([*events, *([event] if event is not None else [])])

    def remove(self, indexes: Collection[int]) -> None:
        """Remove events from the timeline (not the creation, event 0)."""
        if 0 in indexes:
            raise ValueError("a character's creation can't be removed")

        events = [e for i, e in enumerate(self._character.events) if i not in indexes]
        if len(events) != len(self._character.events):
            self._change(events)

    def add_item(self, item: Item) -> None:
        """Add an item to the inventory (what the character owns now; not a
        timeline event, but undone as any change is)."""
        self._set_inventory([*self._character.inventory, item])

    def replace_item(self, index: int, item: Item) -> None:
        """Put `item` in place of inventory item `index` (e.g. a weapon edited)."""
        items = list(self._character.inventory)
        items[index] = item
        self._set_inventory(items)

    def remove_item(self, index: int) -> None:
        """Take inventory item `index` out."""
        items = list(self._character.inventory)
        del items[index]
        self._set_inventory(items)

    def item_problem(self, index: int | None, item: Item) -> str | None:
        """What's wrong with the inventory with `item` added (`index` None) or in
        place of item `index`, as loading would refuse it (e.g. a third layer of
        armour on a location, a second dedicated weapon); None if nothing is."""
        items = list(self._character.inventory)
        if index is None:
            items.append(item)
        else:
            items[index] = item

        try:
            self._checked(items)
        except ValidationError as error:
            return "; ".join(
                str(e["msg"]).removeprefix("Value error, ") for e in error.errors()
            )

        return None

    def approve_item(self, index: int, check: str) -> None:
        """Approve a warning about inventory item `index` (by its check, e.g.
        "armour_quality"): saved on the item (`approved`), as on an event."""
        item = self._character.inventory[index]
        value = CharacterCheck(check)
        if value not in item.approved:
            approved = [*item.approved, value]
            self.replace_item(index, item.model_copy(update={"approved": approved}))

    def withdraw_item(self, index: int, check: str) -> None:
        """Withdraw a warning's approval on inventory item `index`."""
        item = self._character.inventory[index]
        value = CharacterCheck(check)
        if value in item.approved:
            kept = [a for a in item.approved if a != value]
            self.replace_item(index, item.model_copy(update={"approved": kept}))

    def _set_inventory(self, items: list[Item]) -> None:
        """Make this the inventory, checked as the character is on loading (a
        `ValidationError` for one it refuses: `item_problem` says why first)."""
        self._set(self._checked(items))

    def _checked(self, items: list[Item]) -> Character:
        """The character with this inventory, checked as on loading."""
        return Character.model_validate({**dict(self._character), "inventory": items})

    @property
    def minimum_cp_earned(self) -> int:
        """The lowest CP earned can be set to: the CP earned after creation (in play,
        from MP, ...), which setting it doesn't change."""
        return self._replay.state.cp_total - self._character.created.cp

    def set_cp_earned(self, total: int) -> None:
        """Set the CP earned by changing the CP the character was created with, so
        every purchase is checked against them (an overspend is re-evaluated). CP
        earned later still count, so the creation gets the difference. (MP spent
        later convert at the rate for the new Rank, which may move the total by a
        point.)"""
        least = self.minimum_cp_earned
        if total < least:
            raise ValueError(f"CP earned must be at least {least} (earned in play)")

        created = self._character.created
        cp = total - least
        if cp != created.cp:
            self._change(
                [created.model_copy(update={"cp": cp}), *self._character.events[1:]]
            )

    def set_background(self, background: str | None) -> None:
        """Set the background chosen at creation (None: none)."""
        self._set_created(background=background)

    def set_path(self, path: str | None) -> None:
        """Set the Path followed from creation (None: set by the first miracle)."""
        self._set_created(path=path)

    @property
    def guild_joined_at(self) -> int | None:
        """The index of the event the current guild was joined at (0: at
        creation), if the character is in a guild."""
        if self._replay.state.guild is None:
            return None

        events = self._character.events
        joined = [i for i, e in enumerate(events) if isinstance(e, JoinGuild)]
        return joined[-1] if joined else 0

    def join_guild(self, joining: GuildJoining | None, from_creation: bool) -> None:
        """Join a guild (None: no guild). From creation, the character has been in
        it all along: it's the creation's guild, and later joins and leavings go,
        with what belonged to another guild (its choices, free skills ...:
        `GUILD_EVENTS`; user, 2026-12-29), but not what belonged to its group
        (promotions in the Defenders' ranks carry over from the Guards to the
        Wardens: `_kept`). Otherwise from now on: the current guild is left and the
        new one joined at the end of the timeline (what belonged to the old guild
        stays: it applied while in it)."""
        events = list(self._character.events)
        if from_creation:
            created = self._character.created.model_copy(update={"joins": joining})
            guild = joining.guild if joining else None
            kept = [
                event
                for event, belongs in _with_guilds(events)[1:]
                if not isinstance(event, JoinGuild | LeaveGuild)
                and not _joining_cp(event)
                and self._kept(event, belongs, guild)
            ]
            self._change([created, *kept])
            return

        if self._replay.state.guild is not None:
            events.append(LeaveGuild())

        if joining is not None:
            events.append(JoinGuild(**joining.model_dump()))

        self._change(events)

    def _kept(self, event: Event, belongs: str | None, guild: str | None) -> bool:
        """Whether an event stays when `guild` becomes the guild from creation: it
        isn't a guild's (`_of_a_guild`), or it's this guild's, or it's a promotion,
        demotion or choice of a group (the Defenders) both guilds are in."""
        if not _of_a_guild(event) or belongs == guild:
            return True

        engine = self._replayer.engine
        group = _group_of(engine, guild)
        if group is None or _group_of(engine, belongs) != group:
            return False

        if isinstance(event, Promoted | Demoted):
            return True

        curation = engine.curation.group(group)
        return (
            isinstance(event, MakeChoice)
            and curation is not None
            and any(choice.id == event.choice for choice in curation.choices)
        )

    def set_guild_rank(self, guild_rank: int) -> None:
        """Set the Guild Rank in the current guild, by moving CP from before joining
        it to after (`JOINING_CP`): Guild Rank is the Rank since joining. A guild
        joined at creation (Guild Rank = Rank) becomes one joined just after it."""
        joined = self.guild_joined_at
        if joined is None:
            raise ValueError("the character isn't in a guild")

        state = self._replay.state
        if not 1 <= guild_rank <= state.rank:
            raise ValueError(f"Guild Rank must be from 1 to {state.rank}")

        if guild_rank == state.guild_rank:
            return

        events = list(self._character.events)
        created = self._character.created
        if joined == 0:  # the creation's guild becomes one joined just after it
            joining = created.joins
            assert joining is not None  # in a guild, joined at creation
            created = created.model_copy(update={"joins": None})
            events[0] = created
            events.insert(1, JoinGuild(**joining.model_dump()))
            joined = 1
            rank_at_joining = rank_of(created.cp)
        else:
            rank_at_joining = self._replay.results[joined].rank

        shift = 10 * (rank_at_joining - (state.rank - guild_rank))
        follows = events[joined + 1] if joined + 1 < len(events) else None
        before = _joining_cp(follows) if follows is not None else 0
        if before + shift < 0:
            raise ValueError("that Guild Rank needs CP earned elsewhere")

        changed: list[Event | None] = [*events]
        changed[0] = created.model_copy(
            update={"cp": created.cp - min(shift, created.cp)}
        )
        left = shift - min(shift, created.cp)  # still to take from before joining
        for k in range(joined - 1, 0, -1):  # earlier "since joining" CP, latest first
            event = events[k]
            if left > 0 and isinstance(event, EarnCP) and _joining_cp(event):
                taken = min(left, event.cp)
                left -= taken
                kept = event.cp - taken
                changed[k] = event.model_copy(update={"cp": kept}) if kept else None

        if left > 0:
            raise ValueError("that Guild Rank needs more CP before joining")

        if before:
            changed[joined + 1] = None

        if before + shift:
            changed.insert(joined + 1, EarnCP(cp=before + shift, note=JOINING_CP))

        self._change([e for e in changed if e is not None])

    def move(self, index: int, by: int) -> None:
        """Move an event earlier (`by` < 0) or later in the timeline (not before the
        creation, which stays first)."""
        order = list(range(len(self._character.events)))
        to = index + by
        if index == 0 or not 1 <= to < len(order):
            raise ValueError("the creation stays first, and events stay in the list")

        order.insert(to, order.pop(index))
        self.reorder(order)

    def reorder(self, order: list[int]) -> None:
        """Put the events in this order (their indexes now, each once; the creation
        stays first)."""
        events = self._character.events
        if sorted(order) != list(range(len(events))) or order[:1] != [0]:
            raise ValueError("the creation stays first, and events stay in the list")

        if order != sorted(order):
            self._change([events[i] for i in order])

    def approve(self, indexes: Collection[int], check: str) -> None:
        """Approve a warning on events (by its check, e.g. "request"), as the
        Character Ref or the player does: saved on each event (`approved`). One
        change, however many events (e.g. a run of Life points' overspends)."""
        value = check_named(check)
        events = list(self._character.events)
        for index in indexes:
            event = events[index]
            if value not in event.approved:
                approved = [*event.approved, value]
                events[index] = event.model_copy(update={"approved": approved})

        if events != self._character.events:
            self._change(events)

    def withdraw(self, indexes: Collection[int], check: str) -> None:
        """Withdraw a warning's approval on events (one change)."""
        value = check_named(check)
        events = list(self._character.events)
        for index in indexes:
            event = events[index]
            if value in event.approved:
                kept = [a for a in event.approved if a != value]
                events[index] = event.model_copy(update={"approved": kept})

        if events != self._character.events:
            self._change(events)

    def rename(self, name: str) -> None:
        """Change the character's name."""
        if name != self._character.name:
            self._set(self._character.model_copy(update={"name": name}))

    def undo(self) -> None:
        """Go back to before the last change."""
        if self._undo:
            self._redo.append(self._character)
            self._show(self._undo.pop())

    def redo(self) -> None:
        """Make the last undone change again."""
        if self._redo:
            self._undo.append(self._character)
            self._show(self._redo.pop())

    def _set_created(self, **changes: object) -> None:
        """Change the creation (e.g. its background)."""
        created = self._character.created
        if any(getattr(created, k) != v for k, v in changes.items()):
            self._replace_event(0, created.model_copy(update=changes))

    def _replace_event(self, index: int, event: Event) -> None:
        """Put `event` in the timeline in place of event `index`."""
        events = list(self._character.events)
        events[index] = event
        self._change(events)

    def _change(self, events: list[Event]) -> None:
        """Replace the timeline (the creation stays first: `remove` keeps it)."""
        self._set(self._character.model_copy(update={"events": events}))

    def _set(self, character: Character) -> None:
        """Make a change that can be undone."""
        self._undo.append(self._character)
        self._redo.clear()
        self._show(character)

    def _show(self, character: Character) -> None:
        """Make this the character, and replay it."""
        self._character = character
        self._replay = self._replayer.replay(character)


def _free_skill_messages(replay: Replay, index: int) -> list[str]:
    """The warnings on event `index` that it isn't a free skill the guild gives (or
    has left)."""
    return [
        f.message
        for f in replay.results[index].findings
        if f.check == CharacterCheck.FREE_SKILL
    ]


def check_named(name: str) -> Check | CharacterCheck:
    """A finding's check by name (an engine check, or the timeline's own)."""
    try:
        return Check(name)
    except ValueError:
        return CharacterCheck(name)


GUILD_EVENTS = (MakeChoice, Promoted, Demoted, ReduceSurcharge, NameTitle)
"""Events that mean something only in the guild the character is in when they
happen (with a free skill the guild grants: `_of_a_guild`)."""


def _of_a_guild(event: Event) -> bool:
    """Whether an event belongs to the guild of its time (a guild choice, a
    promotion, a surcharge reduction, a title's name, a guild's free skill)."""
    if isinstance(event, GrantFree):
        return event.source is FreeSource.GUILD

    return isinstance(event, GUILD_EVENTS)


def _group_of(engine: CostEngine, guild: str | None) -> str | None:
    """A guild's group (e.g. the Guards': Defenders), if it has one."""
    if guild is None:
        return None

    try:
        return engine.dataset.guild(guild).group
    except KeyError:  # a name the rules don't have
        return None


def _with_guilds(events: list[Event]) -> list[tuple[Event, str | None]]:
    """Each event with the guild the character is in when it happens (None:
    none), from the creation's guild and the joinings and leavings after it."""
    found: list[tuple[Event, str | None]] = []
    guild: str | None = None
    for event in events:
        if isinstance(event, Created):
            guild = event.joins.guild if event.joins else None
        elif isinstance(event, JoinGuild):
            guild = event.guild
        elif isinstance(event, LeaveGuild):
            guild = None

        found.append((event, guild))

    return found


def _joining_cp(event: Event) -> int:
    """The CP of the session's own "earned since joining" event (0 for any other
    event)."""
    return event.cp if isinstance(event, EarnCP) and event.note == JOINING_CP else 0
