"""The Help menu's cards: About (the app, its version and rules data, and the Qt /
PySide6 notice the LGPL asks for), Licences (every part of the app with its licence's
text) and Keyboard shortcuts."""

from __future__ import annotations

from html import escape
from importlib.metadata import PackageNotFoundError, distribution

from PySide6 import __version__ as pyside_version
from PySide6.QtCore import qVersion
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QLabel,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from .glyphs import DOT
from .licences import APP_PACKAGE, PYSIDE_SOURCE, QT_SOURCE, components

LICENCE_SIZE = (620, 360)
"""The licence text's room on the Licences card, in pixels."""

SHORTCUTS = (
    ("Ctrl+N, Ctrl+O", "New character, open a saved one"),
    ("Ctrl+S, Ctrl+Shift+S", "Save, save as"),
    ("Ctrl+Z, Ctrl+Y", "Undo, redo"),
    ("Ctrl+Q", "Quit"),
    (
        "F6, Shift+F6",
        "Next / previous panel: the skill tabs, the character sheet, the findings",
    ),
    (
        "Ctrl+Tab, Ctrl+Shift+Tab",
        "Next / previous tab in the panel (also Ctrl+PgDown / PgUp)",
    ),
    ("Left, Right", "On a tab's title: the tab beside it"),
    ("Tab, Shift+Tab", "Next / previous control"),
    ("Space, Enter", "Press the button; open or close a body location"),
    ("Ctrl+F", "Search the Spells or Miracles tab"),
    ("Enter, Escape", "On a card: its first button, or cancel"),
    ("F1", "This list"),
)
"""The keys the window answers to, and what they do."""


def about_card(rules_snapshot: str) -> QWidget:
    """The About card: the app, its version and rules data, its licence and source,
    and the notice for Qt and PySide6 (used under the LGPL v3: they may be replaced
    with another build, and their source is offered)."""
    source = _project_url()
    where = f' Its source: <a href="{source}">{escape(source)}</a>.' if source else ""
    text = (
        f"<p><b>TonyLARP Character Creator</b> {escape(__version__)}<br>"
        f"A character creator for the TonyLARP rules (BathLARP). Rules data: snapshot "
        f"{escape(rules_snapshot)}, from bathlarp.co.uk.</p>"
        f"<p>Licensed under the Apache License 2.0.{where}</p>"
        f"<p>Made with Qt {escape(qVersion())} and PySide6 (Qt for Python) "
        f"{escape(pyside_version)}, used under the GNU Lesser General Public License "
        f"v3: you may use the app with your own build of them. Their source: "
        f'<a href="{QT_SOURCE}">Qt</a>, <a href="{PYSIDE_SOURCE}">PySide6</a>.</p>'
        "<p>The Licences card (Help menu) lists every part of the app with its "
        "licence.</p>"
    )
    label = QLabel(text)
    label.setObjectName("sheetText")
    label.setWordWrap(True)
    label.setOpenExternalLinks(True)
    label.setMinimumWidth(420)
    label.setMaximumWidth(560)
    return label


def licences_card() -> QWidget:
    """The Licences card: a part of the app to pick, and its licence's text."""
    parts = components()
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    picker = QComboBox()
    picker.setAccessibleName("Part")
    picker.addItems([f"{c.name} {c.version} {DOT} {c.licence}" for c in parts])
    text = QPlainTextEdit()
    text.setAccessibleName("Licence")
    text.setReadOnly(True)
    text.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
    text.setMinimumSize(*LICENCE_SIZE)

    def show(index: int) -> None:
        """Show the licence of the part picked."""
        text.setPlainText(parts[index].text if 0 <= index < len(parts) else "")

    picker.currentIndexChanged.connect(show)
    show(0)
    layout.addWidget(picker)
    layout.addWidget(text)
    box.setFocusProxy(picker)
    return box


def shortcuts_card() -> QWidget:
    """The Keyboard shortcuts card: each key and what it does."""
    box = QWidget()
    grid = QGridLayout(box)
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setHorizontalSpacing(16)
    for row, (keys, does) in enumerate(SHORTCUTS):
        key = QLabel(keys)
        key.setObjectName("detailTitle")
        grid.addWidget(key, row, 0)
        grid.addWidget(QLabel(does), row, 1)

    return box


def _project_url() -> str | None:
    """The app's source repository, from its package's metadata, if given."""
    try:
        urls = distribution(APP_PACKAGE).metadata.get_all("Project-URL") or []
    except PackageNotFoundError:
        return None

    links = [str(u).split(",", 1)[-1].strip() for u in urls]
    return links[0] if links else None
