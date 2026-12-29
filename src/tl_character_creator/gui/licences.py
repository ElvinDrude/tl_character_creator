"""The software the app is made of, each part with its version and licence, for
the About and Licences cards (`rules/PLAN.md`, M8's Qt licensing notes). No Qt here.

Qt and PySide6 are used under the LGPL v3 (the app itself is Apache-2.0): its text,
and the GPL v3's it builds on, are bundled here (`licences/`), as their packages don't
carry them. Every other part's licence comes from its installed package's metadata.
"""

from __future__ import annotations

import re
from importlib.metadata import PackageMetadata, PackageNotFoundError, distribution
from pathlib import Path

from ..rules.frozen import FrozenModel

APP_PACKAGE = "tl-character-creator"
LICENCES = Path(__file__).with_name("licences")
"""The bundled licence texts."""
LGPL_PACKAGES = frozenset({"pyside6-essentials", "pyside6", "shiboken6"})
"""Parts used under the LGPL v3 (they're offered under it, or the GPL)."""
LGPL_TEXTS = ("LGPL-3.0.txt", "GPL-3.0.txt")
"""The LGPL v3, then the GPL v3 it adds its permissions to."""

QT_SOURCE = "https://download.qt.io/official_releases/qt/"
PYSIDE_SOURCE = "https://download.qt.io/official_releases/QtForPython/"
"""Where Qt's and PySide6's source can be had (the LGPL's offer of the source)."""


class Component(FrozenModel):
    """A part of the app, as the Licences card lists it."""

    name: str
    version: str
    licence: str
    """Its licence, as its package declares it (e.g. "MIT")."""
    text: str
    """The licence's text (or where to find it, if no text came with it)."""


def components() -> list[Component]:
    """The app, then every package it needs (and they need, in turn), in order of
    name."""
    names = _needed(APP_PACKAGE)
    found = [_component(name) for name in names]
    app = [c for c in found if _normal(c.name) == APP_PACKAGE]
    rest = sorted((c for c in found if _normal(c.name) != APP_PACKAGE), key=_key)
    return app + rest


def _key(component: Component) -> str:
    """A component's sort key: its name, any case."""
    return component.name.lower()


def _needed(name: str) -> list[str]:
    """A package and every package it needs, and so on, each once: not extras,
    and not packages that aren't installed (e.g. one for another platform)."""
    seen: dict[str, None] = {}
    todo = [name]
    while todo:
        current = _normal(todo.pop())
        if current in seen:
            continue

        try:
            requirements = distribution(current).requires or []
        except PackageNotFoundError:
            continue

        seen[current] = None
        todo += [
            _normal(re.split(r"[\s;<>=!~\[(]", r, maxsplit=1)[0])
            for r in requirements
            if ";" not in r or _applies(r.split(";", 1)[1])
        ]

    return list(seen)


def _applies(marker: str) -> bool:
    """Whether a requirement's marker may hold: not an extra's (another
    platform's is left out by not being installed)."""
    return "extra" not in marker


def _normal(name: str) -> str:
    """A package name as the packaging rules compare them (any case, "-" for "_"
    and ".")."""
    return re.sub(r"[-_.]+", "-", name).lower()


def _field(meta: PackageMetadata, key: str) -> str | None:
    """A package metadata field's (first) value, if it has one."""
    values: list[str] = meta.get_all(key) or []
    return values[0] if values else None


def _component(name: str) -> Component:
    """A package's name, version, licence and its text."""
    found = distribution(name)
    shown = _field(found.metadata, "Name") or name
    licence = (
        _field(found.metadata, "License-Expression")
        or _field(found.metadata, "License")
        or "not stated"
    )
    if _normal(shown) in LGPL_PACKAGES:
        text = "\n\n".join(
            (LICENCES / file).read_text(encoding="utf-8") for file in LGPL_TEXTS
        )
        return Component(
            name=shown,
            version=found.version,
            licence=f"{licence} (used under the LGPL-3.0)",
            text=text,
        )

    files = [
        f
        for f in found.files or []
        if re.search(r"(LICEN[CS]E|COPYING)", f.name, re.IGNORECASE)
    ]
    texts = [Path(str(f.locate())).read_text(encoding="utf-8") for f in files]
    text = "\n\n".join(texts) or f"No licence text came with {shown}: {licence}."
    return Component(name=shown, version=found.version, licence=licence, text=text)
