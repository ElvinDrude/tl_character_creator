"""Save files: a character's timeline as YAML, with what's needed to read it later.

A save file has a header, then the character (`Character`: its name, notes, timeline
and inventory):

    format_version: 2            # the file format (`SAVE_FORMAT_VERSION`)
    saved_by: 0.1.0              # the app version that wrote it
    rules_snapshot: 2026-12-20   # the rules data set it was priced with
    saved_totals:                # its totals then, for information only
      cp_earned: 436
      cp_spent: 433
      rank: 43.6
    character:
      name: Bryce
      events:
      - type: created
        race: Half-Elf
        ...

A saved file never records the CP paid for anything: loading re-prices the timeline
under the current rules, and `saved_totals` only lets it say what has changed since
(e.g. a skill's cost on a new rules snapshot). Fields at their default are left out,
except the `type` / `kind` that tell events, purchases and items apart.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, cast

import yaml
from pydantic import Field, ValidationError, field_validator
from pydantic_core import ErrorDetails

from .. import __version__
from ..character import Character, Replay, Replayer
from ..engine import PricingContext, Severity
from ..rules.characters import rank_shown
from ..rules.frozen import FrozenModel
from ..rules.loading import compact, parse_yaml, yaml_text
from .migrations import SAVE_FORMAT_VERSION, FormatError, migrate

_TAGS = {"type", "kind", "format_version"}
"""Fields always written, even at their default: the tags of the unions (events by
`type`; purchases, details, items and hero abilities by `kind`) and the format."""

_HEADER = "# A TonyLARP character, saved by tl-character-creator.\n"


class Totals(FrozenModel):
    """A character's totals, as replayed."""

    cp_earned: int = Field(title="CP earned")
    """CP that count towards Rank."""
    cp_bonus: int = Field(default=0, title="Bonus CP")
    """Extra CP to spend that don't count towards Rank."""
    cp_spent: int = Field(title="CP spent")
    rank: float = Field(title="Rank")
    """With its decimal place (e.g. 43.6)."""
    rule_breaks: int = Field(default=0, title="Rules broken")
    """Findings that break a hard rule (e.g. a skill the character can't learn)."""
    unapproved_warnings: int = Field(default=0, title="Warnings not yet approved")
    """Warnings the player or Character Ref hasn't approved (e.g. a Legendary
    Mastery that "must be requested from the Character Ref")."""

    @classmethod
    def of(cls, replay: Replay) -> Totals:
        """The totals of a replayed character."""
        state = replay.state
        findings = [f for r in replay.results for f in r.findings]
        return cls(
            cp_earned=state.cp_total,
            cp_bonus=state.cp_bonus,
            cp_spent=state.cp_spent,
            rank=rank_shown(state.cp_total),
            rule_breaks=sum(f.severity is Severity.BLOCK for f in findings),
            unapproved_warnings=sum(len(r.unapproved_warnings) for r in replay.results),
        )

    def changes(self, now: Totals) -> list[str]:
        """What differs in `now`: e.g. "CP spent: 411 when saved, now 415"."""
        return [
            f"{info.title}: {getattr(self, name)} when saved, now {getattr(now, name)}"
            for name, info in type(self).model_fields.items()
            if getattr(self, name) != getattr(now, name)
        ]


class SaveFile(FrozenModel):
    """A saved character, with the header that says how to read it."""

    format_version: int = SAVE_FORMAT_VERSION
    """The file format (older ones are migrated on loading)."""
    saved_by: str
    """The version of the app that saved it."""
    rules_snapshot: date
    """The date of the rules data set it was priced with."""
    saved_totals: Totals
    """Its totals when saved (for information: loading re-prices it)."""
    character: Character

    @field_validator("format_version")
    @classmethod
    def _current_format(cls, version: int) -> int:
        """Only the current format is read (`migrate` brings older ones up to it)."""
        if version != SAVE_FORMAT_VERSION:
            raise ValueError(f"expected format {SAVE_FORMAT_VERSION}, not {version}")

        return version


class SaveError(ValueError):
    """A file that can't be read as a saved character."""

    def __init__(self, problems: list[str]) -> None:
        """What's wrong with the file, one problem per entry."""
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass
class Loaded:
    """A saved character, loaded and replayed under the current rules."""

    save: SaveFile
    replay: Replay
    changes: list[str]
    """What has changed since it was saved: the rules snapshot, then the totals
    (empty when nothing has)."""

    @property
    def character(self) -> Character:
        """The character."""
        return self.save.character


def save_file(character: Character, replayer: Replayer) -> SaveFile:
    """A character, replayed, with the header for saving it."""
    return SaveFile(
        saved_by=__version__,
        rules_snapshot=replayer.engine.dataset.rules_snapshot,
        saved_totals=Totals.of(replayer.replay(character)),
        character=character,
    )


def save_text(save: SaveFile) -> str:
    """A save file's text."""
    return _HEADER + yaml_text(compact(save, keep=_TAGS, first=_TAGS))


def save_character(character: Character, path: Path, replayer: Replayer) -> SaveFile:
    """Save a character to a file, returning what was saved. It's written beside
    the file first, then takes its place, so a write that fails part way (e.g. a
    full disk) leaves the file saved before as it was."""
    save = save_file(character, replayer)
    writing = path.with_name(f".{path.name}.saving")
    try:
        writing.write_text(save_text(save), encoding="utf-8")
        writing.replace(path)
    except BaseException:
        writing.unlink(missing_ok=True)
        raise

    return save


def read_save(text: str) -> SaveFile:
    """A save file's text, read and checked (brought up to the current format
    first). Anything wrong is a `SaveError`."""
    try:
        data: Any = parse_yaml(text)
    except yaml.YAMLError as error:
        raise SaveError([f"not valid YAML: {error}"]) from None

    if not isinstance(data, dict):
        raise SaveError(["not a saved character (expected 'format_version: ...')"])

    try:
        data = migrate(data)  # pyright: ignore[reportUnknownArgumentType]
        return SaveFile.model_validate(data)
    except FormatError as error:
        raise SaveError([str(error)]) from None
    except ValidationError as error:
        raise SaveError([_problem(e, data) for e in error.errors()]) from None


def load_character(path: Path, replayer: Replayer) -> Loaded:
    """Load a saved character and replay it under the current rules. A file that
    can't be read as one is a `SaveError` (an unreadable file an `OSError`)."""
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise SaveError(["not a text file (UTF-8)"]) from None

    return loaded(read_save(text), replayer)


def loaded(save: SaveFile, replayer: Replayer) -> Loaded:
    """A saved character replayed under the current rules, with what has changed
    since it was saved. A character whose race or classes the rules don't have
    can't be replayed at all: a `SaveError`."""
    created = save.character.created
    try:
        replayer.engine.race(PricingContext(race=created.race, classes=created.classes))
    except (KeyError, ValueError) as error:
        raise SaveError([f"character.events[0] (created): {error.args[0]}"]) from None

    replay = replayer.replay(save.character)
    changes: list[str] = []
    snapshot = replayer.engine.dataset.rules_snapshot
    if save.rules_snapshot != snapshot:
        changes.append(
            f"Saved with the rules of {save.rules_snapshot}; re-priced with the "
            f"rules of {snapshot}"
        )

    changes += save.saved_totals.changes(Totals.of(replay))
    return Loaded(save=save, replay=replay, changes=changes)


def _problem(error: ErrorDetails, data: Any) -> str:
    """One validation error, for a person: where in the file, and what's wrong (e.g.
    "character.events[3] (buy).purchase (skill).skill: Field required")."""
    return f"{_where(error['loc'], data)}: {_message(error)}"


def _where(loc: tuple[int | str, ...], data: Any) -> str:
    """Where an error is, following its location through the file's data: a list
    index in brackets, a union's tag (which Pydantic puts in the location, before the
    model's fields) in parentheses after its model."""
    where = ""
    node = data
    tagged = False
    for part in loc:
        fields = cast(dict[str, Any], node) if isinstance(node, dict) else {}
        items = cast(list[Any], node) if isinstance(node, list) else []
        tag = fields.get("type", fields.get("kind"))
        if tag is not None and part == tag and not tagged:
            where += f" ({part})"
            tagged = True
            continue

        if isinstance(part, int):
            node = items[part] if part < len(items) else None
            where += f"[{part}]"
        else:
            node = fields.get(part)
            where += f".{part}"

        tagged = False

    return where.lstrip(".") or "the file"


def _message(error: ErrorDetails) -> str:
    """What's wrong, with the value found (e.g. "Input should be a valid integer
    (found 'lots')"); a union's unknown tag with the tags it could be."""
    context = error.get("ctx", {})
    tag = str(context.get("discriminator", "")).strip("'")
    if error["type"] == "union_tag_invalid":
        expected = ", ".join(re.findall(r"'([^']+)'", str(context["expected_tags"])))
        return f"unknown {tag} {context['tag']!r} (expected one of {expected})"

    if error["type"] == "union_tag_not_found":
        return f"no {tag} given"

    message = error["msg"].removeprefix("Value error, ")
    found = error.get("input")
    if isinstance(found, str | int | float) and not isinstance(found, bool):
        message += f" (found {found!r})"

    return message
