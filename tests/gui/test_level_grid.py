"""Casting lines in level columns: every casting of a level in the same column,
fitted to the width (names beside, names above, or wrapped)."""

import pytest
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QWidget

from tl_character_creator.character import Replayer
from tl_character_creator.gui.glyphs import DOT
from tl_character_creator.gui.level_grid import LevelGrid, Mode
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.skill_page import SkillPage
from tl_character_creator.gui.step_button import StepButton
from tl_character_creator.gui.window import MainWindow


@pytest.fixture
def grid(qapp: object, replayer: Replayer) -> LevelGrid:
    """General's spells for a Human Mage with 300 CP, as a level grid."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    session.set_cp_earned(300)
    window = MainWindow(session)
    page = next(p for p in window.findChildren(SkillPage) if p.category == "Magic")
    page.ensure_loaded()
    grids = page.findChildren(LevelGrid)
    assert len(grids) == 1  # the spells (the ritual levels are a plain ladder)
    grids[0].setParent(None)  # shown on its own, so it's laid out when resized
    return grids[0]


def at_width(grid: LevelGrid, width: int) -> LevelGrid:
    """The grid laid out `width` wide."""
    grid.resize(width, grid.heightForWidth(width))
    grid.show()
    QTest.qWaitForWindowExposed(grid)
    QTest.qWait(10)  # a shown window's resize arrives as an event
    assert grid.width() == width
    return grid


def columns(grid: LevelGrid) -> dict[int, set[int]]:
    """The x of every button, by its level."""
    found: dict[int, set[int]] = {}
    for button in grid.findChildren(StepButton):
        assert button.level is not None
        found.setdefault(button.level, set()).add(button.x())

    return found


@pytest.mark.parametrize(
    ("width", "mode"), [(1300, Mode.BESIDE), (900, Mode.ABOVE), (400, Mode.WRAPPED)]
)
def test_each_level_is_one_column(grid: LevelGrid, width: int, mode: Mode):
    """However it fits, every casting of a level is at the same x, so columns
    line up from line to line; with room, each level further right than the
    last."""
    at_width(grid, width)
    assert grid.fit(width) is mode
    found = columns(grid)
    assert all(len(xs) == 1 for xs in found.values())
    if mode is not Mode.WRAPPED:
        xs = [min(found[level]) for level in sorted(found)]
        assert xs == sorted(set(xs))


def test_the_level_is_in_the_header_or_in_each_cell(grid: LevelGrid):
    """With room for the columns, a header row names the levels and the cells
    show only their costs; wrapped, the header goes and each cell shows its
    level."""
    at_width(grid, 1300)
    buttons = grid.findChildren(StepButton)
    assert all(not b.cost_line().startswith("L") for b in buttons)
    at_width(grid, 400)
    assert all(b.cost_line().startswith(f"L{b.level} {DOT} ") for b in buttons)


def test_wrapped_lines_wrap_at_the_same_level(grid: LevelGrid):
    """Wrapped, level L is at column L mod k in every line: level 0 and the
    level that starts the second row share an x."""
    at_width(grid, 400)
    xs = columns(grid)
    first = min(xs[0])
    starts = [level for level, at in xs.items() if level and min(at) == first]
    assert starts  # some level wraps back to the first column


def test_the_page_ends_with_its_last_line(qapp: object, replayer: Replayer):
    """The Magic page scrolls only as far as its content: the grid's least height
    is its shortest layout, not the height one cell wide (each level a row), which
    made the page scroll far past its last line (user, 2026-12-29)."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    window = MainWindow(session)
    window.resize(1800, 900)
    window.show()
    QTest.qWaitForWindowExposed(window)
    page = next(p for p in window.findChildren(SkillPage) if p.category == "Magic")
    window.skill_tabs.setCurrentWidget(page)
    QTest.qWait(50)
    body = page.widget()
    assert body is not None
    shown = [c for c in body.children() if isinstance(c, QWidget) and c.isVisible()]
    bottom = max(c.geometry().bottom() for c in shown)
    assert body.height() <= bottom + 40  # its bottom margin, and no more
