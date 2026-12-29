"""A section of casting lines as a grid with one column per level (0 to 10), so
a school reads as a table: lines down the side, levels across, and gaps where a
line skips a level (e.g. Glowing Mark at levels 1, 3, 5, 7 and 9). Every cell is
as wide as the others, so columns line up from line to line.

It fits itself to its width: names beside the columns when there's room; names
above them when there isn't; and when even the columns don't fit, each line
wraps at the same column (level L at column L mod k), with the level back in
each button's cost line instead of the header."""

from __future__ import annotations

from enum import Enum

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QPainter, QPaintEvent, QPalette, QPen, QResizeEvent
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget

from .step_button import StepButton

LEVELS = 11
"""The most columns: levels 0 to 10 (castings go no higher; traps to 5, so their
grid has fewer)."""

GAP = 4
"""Between cells, and between a line's name and its cells (pixels)."""

NAME_GAP = 12
"""Between the names column and the first level column (pixels)."""

LEAST_CELL = 52
MOST_CELL = 64
MOST_WRAPPED_CELL = 84
"""A cell's width: its widest button's, within these (a longer label is cut
short, its full name in the tooltip); wrapped, with the level in each cell."""


def widest(name_width: int) -> int:
    """The most width any grid needs for its names beside its columns (every cell
    at its widest)."""
    return name_width + NAME_GAP + LEVELS * (MOST_CELL + GAP) - GAP


class Mode(Enum):
    """How the grid fits its width."""

    BESIDE = "beside"
    """Names in a column beside the level columns."""
    ABOVE = "above"
    """Each name on its own line above its cells."""
    WRAPPED = "wrapped"
    """Names above; the cells wrap at the same column in every line."""


class LevelGrid(QWidget):
    """Casting lines in level columns, each line a name and its step buttons."""

    def __init__(
        self, lines: list[tuple[QLabel, list[StepButton]]], name_width: int
    ) -> None:
        """A grid of these lines (each button has its casting's level), names
        `name_width` wide when beside the columns."""
        super().__init__()
        self._lines = lines
        self._name_width = name_width
        top = max((b.level or 0 for _, line in lines for b in line), default=0)
        self._levels = min(LEVELS, top + 1)
        """Its columns: up to its highest level."""
        self._heads = [QLabel(f"L{level}", self) for level in range(self._levels)]
        for head in self._heads:
            head.setObjectName("levelHead")
            head.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom)

        for name, buttons in lines:
            name.setParent(self)
            for button in buttons:
                button.setParent(self)

        buttons = [b for _, line in lines for b in line]
        with_level = max((b.sizeHint().width() for b in buttons), default=0)
        for button in buttons:
            button.set_show_level(False)

        widest = max((b.sizeHint().width() for b in buttons), default=0)
        self._cell = max(LEAST_CELL, min(widest, MOST_CELL))
        self._wrapped_cell = max(self._cell, min(with_level, MOST_WRAPPED_CELL))
        """Wrapped, each button shows its level too, so needs more room."""
        self._rules: list[int] = []
        self.mode = Mode.BESIDE
        policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def columns_width(self) -> int:
        """The width of the level columns."""
        return self._levels * (self._cell + GAP) - GAP

    def fit(self, width: int) -> Mode:
        """How the grid fits `width`."""
        if width >= self._name_width + NAME_GAP + self.columns_width():
            return Mode.BESIDE

        return Mode.ABOVE if width >= self.columns_width() else Mode.WRAPPED

    def hasHeightForWidth(self) -> bool:  # noqa: N802 (Qt's name)
        """Its height depends on its width."""
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802 (Qt's name)
        """The height it needs at `width`."""
        return self._place(width, move=False)

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt's name)
        """Wide enough for the names beside the columns."""
        width = self._name_width + NAME_GAP + self.columns_width()
        return QSize(width, self.heightForWidth(width))

    def minimumSizeHint(self) -> QSize:  # noqa: N802 (Qt's name)
        """One cell wide, and as short as it gets (its names beside its columns):
        its real height comes from its width (`heightForWidth`). The height one cell
        wide (each level a row) made the page scroll far past its end."""
        return QSize(self._cell, self.sizeHint().height())

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 (Qt's name)
        """Lay the lines out for the new width."""
        super().resizeEvent(event)
        self._place(self.width(), move=True)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt's name)
        """A faint dashed rule between lines, as between other rows."""
        painter = QPainter(self)
        pen = QPen(self.palette().color(QPalette.ColorRole.Midlight))
        pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        for y in self._rules:
            painter.drawLine(0, y, self.width(), y)

    def _place(self, width: int, *, move: bool) -> int:
        """Lay the header and lines out at `width` (only measuring unless
        `move`), returning the height used."""
        mode = self.fit(width)
        cell = self._wrapped_cell if mode is Mode.WRAPPED else self._cell
        step = cell + GAP
        per_row = max(1, min(self._levels, (width + GAP) // step))
        left = self._name_width + NAME_GAP if mode is Mode.BESIDE else 0
        y = 0
        if mode is not Mode.WRAPPED:
            height = max(head.sizeHint().height() for head in self._heads)
            if move:
                for level, head in enumerate(self._heads):
                    head.setGeometry(QRect(left + level * step + 2, 0, step, height))

            y = height + GAP

        rules: list[int] = []
        for number, (name, buttons) in enumerate(self._lines):
            if number:
                rules.append(y + GAP // 2)
                y += GAP + 1

            name_width = self._name_width if mode is Mode.BESIDE else width
            name_height = name.heightForWidth(name_width)
            if mode is not Mode.BESIDE:
                if move:
                    name.setMaximumWidth(16_777_215)
                    name.setGeometry(QRect(0, y, width, name_height))

                y += name_height + 2
            elif move:
                name.setMaximumWidth(self._name_width)
                name.setGeometry(QRect(0, y, self._name_width, name_height))

            tallest = max((b.sizeHint().height() for b in buttons), default=0)
            bands = [(b.level or 0) // per_row for b in buttons] or [0]
            first = min(bands) if mode is Mode.WRAPPED else 0
            rows = max(bands) - first + 1 if mode is Mode.WRAPPED else 1
            if move:
                for button in buttons:
                    level = button.level or 0
                    column = level if mode is not Mode.WRAPPED else level % per_row
                    row = level // per_row - first if mode is Mode.WRAPPED else 0
                    button.set_show_level(mode is Mode.WRAPPED)
                    at = QPoint(left + column * step, y + row * (tallest + GAP))
                    button.setGeometry(QRect(at, QSize(cell, tallest)))

            used = rows * (tallest + GAP) - GAP
            if mode is Mode.BESIDE:
                used = max(used, name_height)

            y += used

        if move:
            for head in self._heads:
                head.setVisible(mode is not Mode.WRAPPED)

            self._rules = rules
            self.update()

        return y
