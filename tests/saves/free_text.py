"""The free-text fields of a saved file: every place a player can type any text (a
skill's name, a guild choice, a weapon's label, a note ...), found by walking a
file's plain data alongside the models that read it. A field typed `str`, and the
key of a `dict[str, ...]`, is free text; enums, numbers, dates and the tags that tell
a union's models apart are not. Used to fuzz loading (`test_fuzzing.py`).
"""

from collections.abc import Iterator
from copy import deepcopy
from dataclasses import dataclass
from types import NoneType, UnionType
from typing import Annotated, Any, Literal, Union, cast, get_args, get_origin

from pydantic import BaseModel


@dataclass(frozen=True)
class Key:
    """A step to a dict's key (itself free text), rather than to its value."""

    name: str


Step = str | int | Key
"""A step into a file's data: a field, a list index, or a dict's key."""

Where = tuple[Step, ...]
"""A place in a file's data."""


@dataclass(frozen=True)
class Place:
    """A free-text place in a file's data, and the model field it belongs to, named by
    the class that declares it (e.g. "SkillPurchase.skill", "_Event.note";
    "GuildJoining.choices (key)" for a dict's key)."""

    where: Where
    field: str


def free_text(data: Any, model: type[BaseModel]) -> list[Place]:
    """Every free-text place in a file's data (read by `model`)."""
    return list(_walk(data, model, (), ""))


def text_fields(model: type[BaseModel]) -> set[str]:
    """Every free-text field a model's data can have, at any depth (named as
    `Place.field`)."""
    found: set[str] = set()
    _fields(model, "", found, set())
    return found


def _fields(annotation: Any, field: str, found: set[str], seen: set[type]) -> None:
    """Add the free-text fields reachable from `annotation` (read as `field`)."""
    args = get_args(annotation)
    if annotation is str:
        found.add(field)
    elif isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if annotation not in seen:
            seen.add(annotation)
            for name, info in annotation.model_fields.items():
                _fields(info.annotation, _declared(annotation, name), found, seen)
    elif get_origin(annotation) is dict:
        if args[0] is str:
            found.add(f"{field} (key)")

        _fields(args[1], field, found, seen)
    else:
        for arg in args:
            _fields(arg, field, found, seen)


def text_at(data: Any, where: Where) -> str:
    """The text at a free-text place (a `KeyError` or `IndexError` if it's no longer
    there, e.g. its dict key was renamed)."""
    *steps, last = where
    found = _follow(data, steps)
    if isinstance(last, Key):
        if last.name not in found:
            raise KeyError(last.name)

        return last.name

    return cast(str, found[last])


def replaced(data: Any, where: Where, text: str) -> Any:
    """A copy of a file's data with the text at one place replaced (a dict's key
    renamed, keeping its value)."""
    copy = deepcopy(data)
    *steps, last = where
    found = _follow(copy, steps)
    if isinstance(last, Key):
        found[text] = found.pop(last.name)
    else:
        found[last] = text

    return copy


def _follow(data: Any, steps: list[Step]) -> Any:
    """The container a place's last step is in."""
    for step in steps:
        data = data[step]

    return data


def _walk(value: Any, annotation: Any, where: Where, field: str) -> Iterator[Place]:
    """The free-text places in a value read as `annotation` (as the model field
    `field`)."""
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is Annotated:
        yield from _walk(value, args[0], where, field)
    elif annotation is str:
        if isinstance(value, str):
            yield Place(where, field)
    elif isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if isinstance(value, dict):
            fields = cast(dict[str, Any], value)
            for name, info in annotation.model_fields.items():
                if name in fields:
                    yield from _walk(
                        fields[name],
                        info.annotation,
                        (*where, name),
                        _declared(annotation, name),
                    )
    elif origin in (list, tuple) and isinstance(value, list):
        items = cast(list[Any], value)
        for index, item in enumerate(items):
            member = args[0] if origin is list else args[index]
            yield from _walk(item, member, (*where, index), field)
    elif origin is dict and isinstance(value, dict):
        for key, item in cast(dict[Any, Any], value).items():
            if args[0] is str and isinstance(key, str):
                yield Place((*where, Key(key)), f"{field} (key)")

            yield from _walk(item, args[1], (*where, key), field)
    elif origin in (Union, UnionType):
        member = _member(value, [a for a in args if a is not NoneType])
        if member is not None:
            yield from _walk(value, member, where, field)


def _declared(model: type[BaseModel], name: str) -> str:
    """A model field's name, by the class that declares it (e.g. "_Event.note" for
    every event's note), as `Place.field`."""
    owner = next(
        c for c in model.__mro__ if name in c.__dict__.get("__annotations__", {})
    )
    return f"{owner.__name__}.{name}"


def _member(value: Any, members: list[Any]) -> Any:
    """The union member a value is read as: the one model whose tag (`type` /
    `kind`) the value has, the only member, or `str` for text."""
    if len(members) == 1:
        return members[0]

    if isinstance(value, str) and str in members:
        return str

    for member in members:
        if isinstance(member, type) and issubclass(member, BaseModel):
            if _tagged(cast(dict[str, Any], value), member):
                return member

    return None


def _tagged(value: Any, model: type[BaseModel]) -> bool:
    """Whether a value carries a model's tag (a `Literal` `type` or `kind`)."""
    if not isinstance(value, dict):
        return False

    fields = cast(dict[str, Any], value)
    for name in ("type", "kind"):
        info = model.model_fields.get(name)
        if info is not None and get_origin(info.annotation) is Literal:
            return fields.get(name) in {str(a) for a in get_args(info.annotation)}

    return False
