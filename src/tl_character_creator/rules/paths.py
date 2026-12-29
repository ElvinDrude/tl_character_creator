"""How Paths and schools relate, laid out as the rules pages draw them.

The Religion page draws the Nine Paths as a 3 x 3 grid, and the Magic page draws the
Elemental Group as a diamond and the Luminosity Group as a pair. Each name is written
once, in its place on the grid; the relationships are read from the layout:

- **Paths:** the Principles sit at the middle of each edge. A Path draws on the
  Principles beside it (left, right, above, below): a corner Path on two, Balance in
  the centre on all four, a Principle on itself. The Paths beside a Path are its
  adjacent Paths (Path Runes, Artificers' Consecrate Item).
- **Schools:** the opposite of a school is its mirror image through the centre of its
  grid. In the Elemental Group the two schools diagonally beside a school are its
  neighbours, learnt together after it.

These are fixed rules of the system, not data that changes with the snapshot.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence

Grid = tuple[tuple[str | None, ...], ...]
"""Names laid out in rows, as drawn on a rules page; None for an empty cell."""

PATH_GRID: Grid = (
    ("Justice", "Life", "Freedom"),
    ("Order", "Balance", "Chaos"),
    ("Might", "Death", "Anarchy"),
)
"""The Nine Paths (Religion page, "Paths and Principles")."""

ELEMENTAL_GRID: Grid = (
    (None, "Air", None),
    ("Fire", None, "Water"),
    (None, "Earth", None),
)
"""The Elemental Group (Magic page)."""

LUMINOSITY_GRID: Grid = (("Dark", None, "Light"),)
"""The Luminosity Group (Magic page)."""

SCHOOL_GROUPS: tuple[Grid, ...] = (ELEMENTAL_GRID, LUMINOSITY_GRID)
"""Groups whose first school learnt closes its opposite."""

NATURE = "Nature"
"""The Path of Nature, whose miracles come from its Sects (not on the grid)."""


def _cells(grid: Grid) -> Iterator[tuple[str, int, int]]:
    """Every name on a grid with its row and column."""
    for row, names in enumerate(grid):
        for column, name in enumerate(names):
            if name is not None:
                yield name, row, column


def _at(grid: Grid, row: int, column: int) -> str | None:
    """The name at a place on a grid (None if empty or off the grid)."""
    if 0 <= row < len(grid) and 0 <= column < len(grid[row]):
        return grid[row][column]

    return None


def _place(grid: Grid, name: str) -> tuple[int, int] | None:
    """Where a name is on a grid."""
    return next(((r, c) for n, r, c in _cells(grid) if n == name), None)


def _is_principle(row: int, column: int) -> bool:
    """Whether a place on the Path grid is an edge middle (a Principle)."""
    return (row == 1) != (column == 1)


PATHS = tuple(n for n, _, _ in _cells(PATH_GRID))
"""The Nine Paths (Nature, the tenth, is made of Sects)."""

PRINCIPLES = tuple(n for n, r, c in _cells(PATH_GRID) if _is_principle(r, c))
"""The four Principles (Life, Order, Chaos, Death); each is also a Path."""


def principles(path: str) -> tuple[str, ...]:
    """The Principles a Path draws on: those beside it on the grid, or itself. A Sect
    of Nature (or any name not on the grid) counts as one Principle: itself."""
    place = _place(PATH_GRID, path)
    if place is None:
        return (path,)

    row, column = place
    if _is_principle(row, column):
        return (path,)

    beside = [
        (row - 1, column),
        (row, column - 1),
        (row, column + 1),
        (row + 1, column),
    ]
    found = [_at(PATH_GRID, r, c) for r, c in beside if _is_principle(r, c)]
    return tuple(name for name in found if name is not None)


def adjacent_paths(path: str) -> tuple[str, ...]:
    """The Paths beside a Path on the grid (left, right, above, below; not diagonal):
    the Paths "closest to their own" for Path Runes (Skills (New)), and the Artificers'
    adjacent Paths for Consecrate Item, which list the same. Empty for Nature."""
    place = _place(PATH_GRID, path)
    if place is None:
        return ()

    row, column = place
    beside = [_at(PATH_GRID, row + dr, column + dc) for dr, dc in _ORTHOGONAL]
    return tuple(name for name in beside if name is not None)


_ORTHOGONAL = ((-1, 0), (0, -1), (0, 1), (1, 0))
"""Steps to the places above, left, right and below."""


def _group(school: str) -> Grid | None:
    """The school group a school belongs to, if any."""
    return next((g for g in SCHOOL_GROUPS if _place(g, school) is not None), None)


def group_schools(school: str) -> frozenset[str]:
    """Every school in the same group as this one (empty if it's in none)."""
    grid = _group(school)
    return frozenset(n for n, _, _ in _cells(grid)) if grid else frozenset()


def opposite_school(school: str) -> str | None:
    """The school opposite this one in its group (mirrored through the centre)."""
    grid = _group(school)
    place = _place(grid, school) if grid else None
    if grid is None or place is None:
        return None

    row, column = place
    return _at(grid, len(grid) - 1 - row, len(grid[row]) - 1 - column)


def learnt_together(school: str) -> tuple[str, ...]:
    """The schools diagonally beside this one in its group, which become the next
    schools together when it's the group's first (Elemental Group: Fire -> Air,
    Earth)."""
    grid = _group(school)
    place = _place(grid, school) if grid else None
    if grid is None or place is None:
        return ()

    row, column = place
    diagonals = [(row + dr, column + dc) for dr in (-1, 1) for dc in (-1, 1)]
    found = [_at(grid, r, c) for r, c in diagonals]
    return tuple(name for name in found if name is not None)


ORDER_PLACES = (
    "Primary",
    "Secondary",
    "Tertiary",
    "Fourth",
    "Fifth",
    "Sixth",
    "Seventh",
    "Eighth",
)
"""A School's or Sect's place in its order, by its surcharge (0: Primary). After
Tertiary the pages count on ("which makes the General School his fourth School",
Circle; "his fourth School of Magic", Temples)."""


def order_place(surcharge: int) -> str:
    """The name of a place in a School or Sect order, by its surcharge (e.g. 1:
    "Secondary", 3: "Fourth")."""
    if surcharge < len(ORDER_PLACES):
        return ORDER_PLACES[surcharge]

    return f"{surcharge + 1}th"


def casting_order(
    schools: Sequence[Sequence[str]],
    sects: Sequence[Sequence[str]],
    path: str | None,
) -> dict[str, int]:
    """List name -> order surcharge: each school and Sect by its place in its order
    (primary first; lists learnt together share a place: R23), and a Path's own list
    0 with its other Principles 1 (R24)."""
    order: dict[str, int] = {}
    for sequence in (schools, sects):
        for surcharge, step in enumerate(sequence):
            for name in step:
                order[name] = surcharge

    if path is not None and path != NATURE:
        order[path] = 0
        for principle in principles(path):
            order.setdefault(principle, 1)

    return order
