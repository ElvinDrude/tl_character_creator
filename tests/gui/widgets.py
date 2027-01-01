"""Finding the window's widgets in the GUI tests (kept out of `tests/helpers.py`,
which the Qt-free tests import, so that they don't load Qt)."""

from PySide6.QtWidgets import QAbstractButton, QLabel, QPushButton, QToolButton, QWidget

from tl_character_creator.gui.skill_page import SkillPage
from tl_character_creator.gui.window import MainWindow


def skill_page(window: MainWindow, category: str) -> SkillPage:
    """A skill page by its category (e.g. "Magic"), built (pages are built when
    first shown)."""
    found = next(p for p in window.findChildren(SkillPage) if p.category == category)
    found.ensure_loaded()
    return found


def named_labels(parent: QWidget) -> dict[str, QLabel]:
    """The labels under `parent` still on a page (not discarded), by accessible
    name."""
    return {
        label.accessibleName(): label
        for label in parent.findChildren(QLabel)
        if label.parent() is not None
    }


def named_button(parent: QWidget, name: str) -> QAbstractButton:
    """The button under `parent` still on a page (not discarded) with this
    accessible name (e.g. "Promote to Corporal")."""
    found = [
        b
        for b in parent.findChildren(QAbstractButton)
        if b.accessibleName() == name and b.parent() is not None
    ]
    assert found, f"no {name!r}"
    return found[0]


def step_button(window: MainWindow, name: str) -> QToolButton:
    """The button of a step, by its accessible name (e.g. "Dagger Proficiency"), on
    whichever skill page has it."""
    for page in window.findChildren(SkillPage):
        page.ensure_loaded()  # a page is built when first shown
        for button in page.findChildren(QToolButton):
            if button.accessibleName() == name:
                return button

    raise AssertionError(f"no step {name!r}")


def findings_button(window: MainWindow, name: str) -> QPushButton:
    """A button of the findings list whose accessible name starts with `name` (e.g.
    "Approve: Fist Expertise")."""
    for button in window.findings_panel.findChildren(QPushButton):
        if button.accessibleName().startswith(name):
            return button

    raise AssertionError(f"no findings button {name!r}")
