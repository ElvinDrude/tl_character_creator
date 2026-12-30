"""Lists to pick from (combo boxes): one named for screen readers, one showing a
saved value whether or not the list offers it, and the Path picker."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox

from ..rules.paths import NATURE, PATHS

NO_PATH = "None at creation (set by the first miracle)"
"""The Path picker's "none"."""

NOT_OFFERED = "not offered"
"""The item data marking a value added to a list only to show it (`show_text`)."""


def combo(name: str, items: list[str]) -> QComboBox:
    """A list to pick from, named for screen readers."""
    box = QComboBox()
    box.setAccessibleName(name)
    box.addItems(items)
    return box


def show_text(box: QComboBox, text: str) -> None:
    """Show `text` as the list's pick. A value the list doesn't offer (e.g. a
    saved name the rules data doesn't have) is added to it, so it's shown and kept
    as it was, not swapped for the first item (`setCurrentText` alone leaves the
    pick as it was); one added for an earlier value goes."""
    for index in reversed(range(box.count())):
        if box.itemData(index) == NOT_OFFERED and box.itemText(index) != text:
            box.removeItem(index)

    if box.findText(text) < 0:
        box.addItem(text, NOT_OFFERED)

    box.setCurrentText(text)


def path_box(path: str | None) -> QComboBox:
    """The Path followed from creation, to pick (Basics' and the Miracles tab's),
    showing `path` (None: none)."""
    box = combo("Path", [NO_PATH, *PATHS, NATURE])
    show_text(box, path or NO_PATH)
    return box


def picked_path(box: QComboBox) -> str | None:
    """The Path picked in a Path picker (None: none)."""
    text = box.currentText()
    return None if text == NO_PATH else text
