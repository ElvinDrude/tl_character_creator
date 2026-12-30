"""A step's button on a skill page: its label in bold over its cost, with a tag
across its top edge (the mockup's pill)."""

from __future__ import annotations

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPaintEvent, QPalette
from PySide6.QtWidgets import (
    QStyle,
    QStyleOptionToolButton,
    QStylePainter,
    QToolButton,
)

from .glyphs import DOT

PAD_X = 8
PAD_Y = 3
"""A step button's padding inside its frame (pixels)."""

TAG_RISE = 7  # (5 let the tag, at 0.8 of the font, cover the label's top)
"""How far the tag rises above the button's frame (pixels): it sits across the top
edge, as in the mockup, so it takes no width from the label."""

LEAST_WIDTH = 44
"""A step button's narrowest (pixels)."""

SLACK = 2
"""Room beyond the text's measured width (pixels): a width measured in whole
pixels can be short of the text's own, and the text is then cut short ("Pr...")."""

TAG_INK = "#7a4f0e"
TAG_FILL = "#fdf1dc"
TAG_BORDER = "#b7791f"
"""A tag for something to approve (REF, !): dark amber on pale amber (about 7:1)."""


class StepButton(QToolButton):
    """A step's button, as the mockup's pill: its label in bold over its cost, and
    its tag (e.g. "REF", "R40") across the top edge at the right. It paints them
    itself (the style sheet still draws its frame): labels inside each button
    doubled the time a page takes to build."""

    def __init__(
        self, label: str, cost: str, tag: str, level: int | None = None
    ) -> None:
        """A button showing these (a casting's `level` before its cost)."""
        super().__init__()
        self.label = label
        self.cost = cost
        self.tag = tag
        self.level = level
        self.show_level = True
        """Whether the cost line shows the level (not under a level header)."""

    def cost_line(self) -> str:
        """The line under the label: the cost, after the level if it's shown
        (e.g. "L3, 8 CP", with `DOT` between)."""
        if self.show_level and self.level is not None:
            return f"L{self.level} {DOT} {self.cost}"

        return self.cost

    def set_show_level(self, show: bool) -> None:
        """Show the level in the cost line, or not (a level header shows it)."""
        if show != self.show_level:
            self.show_level = show
            self.updateGeometry()
            self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt's name)
        """Room for the label over the cost (and the tag over the top edge)."""
        bold, small, tiny = self._fonts()
        width = max(
            QFontMetrics(bold).horizontalAdvance(self.label),
            QFontMetrics(small).horizontalAdvance(self.cost_line()),
        )
        if self.tag:
            width = max(width, self._tag_size(tiny).width() + 4)

        height = QFontMetrics(bold).height() + QFontMetrics(small).height()
        width = max(width + 2 * PAD_X + SLACK, LEAST_WIDTH)
        return QSize(width, height + 2 * PAD_Y + TAG_RISE)

    def minimumSizeHint(self) -> QSize:  # noqa: N802 (Qt's name)
        """As its size hint."""
        return self.sizeHint()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt's name)
        """The frame (as styled, below the tag's rise), then the label, cost and
        tag. A label or cost too long for the button (a level column's cell) is
        cut short; the tooltip has the full name."""
        painter = QStylePainter(self)
        option = QStyleOptionToolButton()
        self.initStyleOption(option)
        option.text = ""
        option.rect = self.rect().adjusted(0, TAG_RISE, 0, 0)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ToolButton, option)
        bold, small, tiny = self._fonts()
        palette = self.palette()
        muted = palette.color(QPalette.ColorRole.PlaceholderText)
        status = self.property("status")
        ink = palette.color(QPalette.ColorRole.ButtonText)
        faint = muted
        if status == "owned":
            ink = faint = QColor("white")
        elif status == "locked" or not self.isEnabled():
            ink = muted

        room = self.width() - 2 * PAD_X
        top = TAG_RISE + PAD_Y + QFontMetrics(bold).ascent()
        label = QFontMetrics(bold).elidedText(
            self.label, Qt.TextElideMode.ElideRight, room
        )
        painter.setFont(bold)
        painter.setPen(ink)
        painter.drawText(PAD_X, top, label)
        below = top + QFontMetrics(bold).descent() + QFontMetrics(small).ascent()
        cost = QFontMetrics(small).elidedText(
            self.cost_line(), Qt.TextElideMode.ElideRight, room
        )
        painter.setFont(small)
        painter.setPen(faint)
        painter.drawText(PAD_X, below, cost)
        if self.tag:
            self._paint_tag(painter, tiny, muted)

    def _paint_tag(self, painter: QStylePainter, font: QFont, muted: QColor) -> None:
        """The tag across the top edge at the right: amber for something to
        approve, grey for a lock (a Rank, or another block)."""
        size = self._tag_size(font)
        box = QRect(self.width() - 4 - size.width(), 0, size.width(), size.height())
        locked = self.tag == "LOCK" or self.tag.startswith("R")
        palette = self.palette()
        border = palette.color(QPalette.ColorRole.Mid) if locked else QColor(TAG_BORDER)
        fill = palette.color(QPalette.ColorRole.Window) if locked else QColor(TAG_FILL)
        painter.setPen(border)
        painter.setBrush(fill)
        painter.drawRoundedRect(box, 3, 3)
        painter.setFont(font)
        painter.setPen(muted if locked else QColor(TAG_INK))
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, self.tag)

    def _tag_size(self, font: QFont) -> QSize:
        """The tag's box."""
        metrics = QFontMetrics(font)
        return QSize(metrics.horizontalAdvance(self.tag) + 6, metrics.height())

    def _fonts(self) -> tuple[QFont, QFont, QFont]:
        """The label's (bold), the cost's (smaller) and the tag's (smaller still,
        bold)."""
        base = self.font()
        bold = QFont(base)
        bold.setWeight(QFont.Weight.DemiBold)
        small = QFont(base)
        small.setPointSizeF(base.pointSizeF() * 0.85)
        tiny = QFont(base)
        tiny.setPointSizeF(base.pointSizeF() * 0.8)  # 0.7 was about 6 pt: hard to read
        tiny.setWeight(QFont.Weight.Bold)
        return bold, small, tiny
