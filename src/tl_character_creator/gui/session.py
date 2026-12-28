"""A character being edited: its timeline, replayed after every change, with undo.

The GUI never changes a replayed state: every edit is a change to the timeline (events
added at the end, or removed), after which the whole timeline is replayed under the
current rules. Replaying even a long timeline takes well under a tenth of a second.

No Qt here, so the editing rules can be tested without a display.
"""

from __future__ import annotations

from collections.abc import Collection
from pathlib import Path

from ..character import Character, CharacterCheck, Created, Event, Replay, Replayer
from ..engine import Check
from ..saves import load_character, save_character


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

    def remove(self, indexes: Collection[int]) -> None:
        """Remove events from the timeline (not the creation, event 0)."""
        if 0 in indexes:
            raise ValueError("a character's creation can't be removed")

        events = [e for i, e in enumerate(self._character.events) if i not in indexes]
        if len(events) != len(self._character.events):
            self._change(events)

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

    def approve(self, index: int, check: str) -> None:
        """Approve a warning on an event (by its check, e.g. "request"), as the
        Character Ref or the player does: saved on the event (`approved`)."""
        event = self._character.events[index]
        value = check_named(check)
        if value not in event.approved:
            self._replace_event(
                index, event.model_copy(update={"approved": [*event.approved, value]})
            )

    def withdraw(self, index: int, check: str) -> None:
        """Withdraw a warning's approval on an event."""
        event = self._character.events[index]
        value = check_named(check)
        if value in event.approved:
            kept = [a for a in event.approved if a != value]
            self._replace_event(index, event.model_copy(update={"approved": kept}))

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


def check_named(name: str) -> Check | CharacterCheck:
    """A finding's check by name (an engine check, or the timeline's own)."""
    try:
        return Check(name)
    except ValueError:
        return CharacterCheck(name)
