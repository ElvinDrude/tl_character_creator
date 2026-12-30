"""Finding the window's widgets in the GUI tests (kept out of `tests/helpers.py`,
which the Qt-free tests import, so that they don't load Qt)."""

from PySide6.QtWidgets import QPushButton, QToolButton

from tl_character_creator.gui.skill_page import SkillPage
from tl_character_creator.gui.window import MainWindow


def skill_page(window: MainWindow, category: str) -> SkillPage:
    """A skill page by its category (e.g. "Magic"), built (pages are built when
    first shown)."""
    found = next(p for p in window.findChildren(SkillPage) if p.category == category)
    found.ensure_loaded()
    return found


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
