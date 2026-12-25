"""Purchasable things renamed or removed by rules changes (Changelog page), so a saved
timeline naming them can still be replayed (R5, R155-R158).

- **Renamed**: replayed as the new name, priced now, with a note (Throatslit is now
  Lethal Strike).
- **Removed**: kept on the timeline but refunded: no longer owned, 0 CP, with a note
  (Speed Cast).
- **Rescaled**: changed in a way that needs the player's judgement (traps moved to the
  0-5 scale, Tree Merge lowered in level as Tree Withdraw): treated as removed, with a
  note saying what replaced it, for the player to edit.

The map covers changes since the 2019-10-8 update (R155).
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, model_validator

from .weapons import WeaponType


class ChangeKind(StrEnum):
    """What a rules change did to a purchasable thing."""

    RENAMED = "renamed"
    REMOVED = "removed"
    RESCALED = "rescaled"


class ChangedItem(StrEnum):
    """The kind of purchase a change applies to."""

    SKILL = "skill"
    """A race-table skill, by its name ("Speed Cast", "Medium Shield Proficiency")."""
    CASTING = "casting"
    """A spell or miracle, by its entry name ("Freedom 2")."""
    TRAP = "trap"
    """A trap of the trap table, by name ("Mass Fear Trap 3")."""


class RulesChange(BaseModel):
    """One renamed, removed or rescaled thing."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    item: ChangedItem
    old: str
    change: ChangeKind
    new: str | None = None
    """The new name (renamed only)."""
    prefix: bool = False
    """Matches every name starting with `old` and a space, keeping the rest ("Medium
    Shield Proficiency" -> "Small Shield Proficiency")."""
    casting_list: str | None = None
    """For castings: only on this list (Talk with Animal was removed from Tree only)."""
    weapon_type: WeaponType | None = None
    """For a weapon skill renamed onto a consolidated chain: the weapon type it's now
    for ("1H Axe Proficiency" -> "1H Weapon Proficiency" for 1H Sharp; R159)."""
    date: str
    """The Changelog section ("2025", "2019-10-8")."""
    text: str
    """The Changelog's words."""
    note: str | None = None
    """What replaced it, or what the player should do."""

    @model_validator(mode="after")
    def _new_only_when_renamed(self) -> RulesChange:
        """A renamed thing has a new name; nothing else does."""
        if (self.change is ChangeKind.RENAMED) != (self.new is not None):
            raise ValueError(f"{self.old}: `new` is for renamed things only")

        if self.weapon_type is not None and self.item is not ChangedItem.SKILL:
            raise ValueError(f"{self.old}: `weapon_type` is for skills only")

        return self

    def matches(self, name: str, casting_list: str | None = None) -> bool:
        """Whether a purchase's name (and list) is the old one."""
        if self.casting_list is not None and casting_list != self.casting_list:
            return False

        return name == self.old or (self.prefix and name.startswith(f"{self.old} "))

    def renamed(self, name: str) -> str:
        """The new name for a matching old one."""
        if self.new is None:
            raise ValueError(f"{self.old} wasn't renamed")

        return self.new + name.removeprefix(self.old)

    def describe(self, name: str) -> str:
        """The note shown on the timeline."""
        if self.change is ChangeKind.RENAMED:
            words = f"{name} is now {self.renamed(name)}"
            if self.weapon_type is not None:
                words += f" ({self.weapon_type.value})"

        else:
            words = f"{name} was {self.change.value}: refunded, edit the timeline"

        extra = f"; {self.note}" if self.note else ""
        return f"{words} (Changelog {self.date}: {self.text!r}){extra}"
