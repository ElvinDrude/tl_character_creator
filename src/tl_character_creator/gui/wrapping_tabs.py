"""Tabs whose titles wrap onto more rows when the panel is narrow, instead of
hiding behind scroll arrows (Qt's tab bar has one row). The order never changes
(tabs that move rows when chosen, as in old multi-row dialogs, lose the user's
place). Each title is drawn by the style as a tab, on its row's base line, as a
`QTabBar` draws them. Both the skill tabs and the character sheet's tabs are these,
so they look the same (user, 2026-12-29)."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QRect, QSize, Qt, Signal
from PySide6.QtGui import (
    QKeyEvent,
    QKeySequence,
    QPaintEvent,
    QPalette,
    QPen,
    QResizeEvent,
    QShortcut,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QStyleOptionTab,
    QStyleOptionTabBarBase,
    QStylePainter,
    QTabBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .flow import FlowLayout

STRIP_GAP = 0
ROW_GAP = 3
"""Between two titles (tabs touch, as in a tab bar), and between two rows, in
pixels."""

TabPosition = QStyleOptionTab.TabPosition
FOCUS_INSET = 3
FOCUS_WIDTH = 2
"""How far inside a tab its focus mark is drawn, and how thick, in pixels."""
SelectedPosition = QStyleOptionTab.SelectedPosition


class TabButton(QToolButton):
    """A page's title, drawn by the style as a tab (where it sits in its row
    decides its ends, as in a tab bar)."""

    def __init__(self, title: str, strip: TabStrip) -> None:
        """A title in this strip."""
        super().__init__()
        self.setText(title)
        self.setObjectName("tab")
        self.setCheckable(True)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self._strip = strip

    def option(self, *, placed: bool = True) -> QStyleOptionTab:
        """The style's description of this tab (with where it sits in its row,
        unless not `placed`: its size doesn't depend on that, and working it out
        looks at every title)."""
        option = QStyleOptionTab()
        option.initFrom(self)
        option.text = self.text()
        option.shape = QTabBar.Shape.RoundedNorth
        option.documentMode = True
        if placed:
            option.position, option.selectedPosition = self._strip.place(self)

        if self.isChecked():
            option.state |= QStyle.StateFlag.State_Selected

        return option

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt's name)
        """A tab's size for its title, as `QTabBar.tabSizeHint` works it out."""
        style = self.style()
        option = self.option(placed=False)
        content = QSize(
            self.fontMetrics().horizontalAdvance(self.text())
            + style.pixelMetric(QStyle.PixelMetric.PM_TabBarTabHSpace, option, self),
            self.fontMetrics().height()
            + style.pixelMetric(QStyle.PixelMetric.PM_TabBarTabVSpace, option, self),
        )
        return style.sizeFromContents(
            QStyle.ContentsType.CT_TabBarTab, option, content, self
        )

    def minimumSizeHint(self) -> QSize:  # noqa: N802 (Qt's name)
        """As its size hint."""
        return self.sizeHint()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt's name)
        """The tab, as the style draws one, with the focus marked in the
        highlight colour, as the style sheet marks it on other controls (the
        style's tab doesn't draw it: a tab bar draws it itself)."""
        painter = QStylePainter(self)
        painter.drawControl(QStyle.ControlElement.CE_TabBarTab, self.option())
        if self.hasFocus():  # as the style sheet marks the focus elsewhere
            pen = QPen(self.palette().color(QPalette.ColorRole.Highlight), FOCUS_WIDTH)
            painter.setPen(pen)
            inset = FOCUS_INSET
            painter.drawRoundedRect(
                self.rect().adjusted(inset, inset, -inset, -inset), 3, 3
            )


class TabStrip(QWidget):
    """The titles, in rows; each row has a tab bar's base line under it."""

    def __init__(self) -> None:
        """No titles yet."""
        super().__init__()
        self.buttons: list[TabButton] = []

    def rows(self) -> list[list[TabButton]]:
        """The titles row by row (by where they are), left to right."""
        rows: dict[int, list[TabButton]] = {}
        for button in self.buttons:
            rows.setdefault(button.y(), []).append(button)

        return [sorted(row, key=lambda b: b.x()) for _, row in sorted(rows.items())]

    def place(self, button: TabButton) -> tuple[TabPosition, SelectedPosition]:
        """Where a title sits in its row (first, middle, last, alone), and where
        the chosen title is beside it, as the style draws a tab's ends."""
        row = next((r for r in self.rows() if button in r), [button])
        at = row.index(button)
        if len(row) == 1:
            position = TabPosition.OnlyOneTab
        elif at == 0:
            position = TabPosition.Beginning
        elif at == len(row) - 1:
            position = TabPosition.End
        else:
            position = TabPosition.Middle

        selected = SelectedPosition.NotAdjacent
        if at > 0 and row[at - 1].isChecked():
            selected = SelectedPosition.PreviousIsSelected
        elif at < len(row) - 1 and row[at + 1].isChecked():
            selected = SelectedPosition.NextIsSelected

        return position, selected

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 (Qt's name)
        """Redraw the titles: the rows may have changed, and with them where each
        title sits in its row."""
        super().resizeEvent(event)
        for button in self.buttons:
            button.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt's name)
        """A tab bar's base line under each row (the tabs are drawn over it)."""
        painter = QStylePainter(self)
        overlap = self.style().pixelMetric(QStyle.PixelMetric.PM_TabBarBaseOverlap)
        for row in self.rows():
            bottom = max(button.geometry().bottom() for button in row) + 1
            base = QStyleOptionTabBarBase()
            base.initFrom(self)
            base.shape = QTabBar.Shape.RoundedNorth
            base.documentMode = True
            base.rect = QRect(0, bottom - overlap, self.width(), overlap)
            chosen = [b for b in row if b.isChecked()]
            if chosen:
                base.selectedTabRect = chosen[0].geometry()

            painter.drawPrimitive(QStyle.PrimitiveElement.PE_FrameTabBarBase, base)


class WrappingTabs(QWidget):
    """Pages, each with a title button in a strip that wraps when narrow. Its
    methods are the subset of `QTabWidget`'s the window uses."""

    currentChanged = Signal(int)  # noqa: N815 (Qt's name)
    """The page shown changed: its index."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """No pages yet."""
        super().__init__(parent)
        self._strip = TabStrip()  # the titles, wrapping (see `one_row_width`)
        self._strip.setObjectName("tabStrip")
        self._flow = FlowLayout(self._strip, STRIP_GAP, ROW_GAP)
        self._flow.setContentsMargins(4, 4, 4, 0)
        policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        policy.setHeightForWidth(True)
        self._strip.setSizePolicy(policy)
        self._stack = QStackedWidget()
        self._stack.currentChanged.connect(self._shown)
        self._group = QButtonGroup(self)
        self._buttons = self._strip.buttons
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._strip)
        layout.addWidget(self._stack, 1)
        for keys, step in (
            (QKeySequence.StandardKey.NextChild, 1),
            (QKeySequence.StandardKey.PreviousChild, -1),
            ("Ctrl+PgDown", 1),
            ("Ctrl+PgUp", -1),
        ):
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(lambda step=step: self._step(step))

    def one_row_width(self) -> int:
        """The width the titles need to fit on one row."""
        margins = self._flow.contentsMargins()
        widths = [button.sizeHint().width() for button in self._buttons]
        gaps = STRIP_GAP * max(0, len(widths) - 1)
        return sum(widths) + gaps + margins.left() + margins.right()

    def count(self) -> int:
        """How many pages there are."""
        return len(self._buttons)

    def widget(self, index: int) -> QWidget | None:
        """The page at `index`, if any."""
        return self._stack.widget(index)

    def tabText(self, index: int) -> str:  # noqa: N802 (Qt's name)
        """A page's title."""
        return self._buttons[index].text()

    def tabButton(self, index: int) -> TabButton:  # noqa: N802 (Qt-like)
        """A page's title button."""
        return self._buttons[index]

    def addTab(self, page: QWidget, title: str) -> int:  # noqa: N802 (Qt's name)
        """Add a page at the end."""
        return self.insertTab(self.count(), page, title)

    def insertTab(self, index: int, page: QWidget, title: str) -> int:  # noqa: N802 (Qt's name)
        """Put a page at `index`, its title in the strip."""
        index = max(0, min(index, self.count()))
        button = TabButton(title, self._strip)
        button.clicked.connect(
            lambda: self.setCurrentIndex(self._buttons.index(button))
        )
        button.installEventFilter(self)
        self._group.addButton(button)
        self._buttons.insert(index, button)
        self._flow.insertWidget(index, button)
        self._stack.insertWidget(index, page)
        self._mark()
        return index

    def removeTab(self, index: int) -> None:  # noqa: N802 (Qt's name)
        """Take a page out (not deleting it, as `QTabWidget.removeTab`)."""
        button = self._buttons.pop(index)
        self._group.removeButton(button)
        self._flow.removeWidget(button)
        button.deleteLater()
        page = self._stack.widget(index)
        if page is not None:
            self._stack.removeWidget(page)

        self._mark()

    def currentIndex(self) -> int:  # noqa: N802 (Qt's name)
        """The index of the page shown (-1: none)."""
        return self._stack.currentIndex()

    def currentWidget(self) -> QWidget | None:  # noqa: N802 (Qt's name)
        """The page shown, if any."""
        return self._stack.currentWidget()

    def setCurrentIndex(self, index: int) -> None:  # noqa: N802 (Qt's name)
        """Show the page at `index`."""
        if 0 <= index < self.count():
            self._stack.setCurrentIndex(index)
            self._mark()

    def setCurrentWidget(self, page: QWidget) -> None:  # noqa: N802 (Qt's name)
        """Show this page."""
        self.setCurrentIndex(self._stack.indexOf(page))

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt's name)
        """Left / Right on a title move to the title beside it (and show its
        page), as in a tab bar."""
        if (
            event.type() is QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and watched in self._buttons
        ):
            step = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1}.get(Qt.Key(event.key()))
            if step is not None:
                self._step(step)
                self._buttons[self.currentIndex()].setFocus()
                return True

        return super().eventFilter(watched, event)

    def _step(self, by: int) -> None:
        """Show the page `by` away, wrapping round."""
        if self.count():
            self.setCurrentIndex((self.currentIndex() + by) % self.count())

    def _shown(self, index: int) -> None:
        """The stack shows another page: mark its title, and say so."""
        self._mark()
        self.currentChanged.emit(index)

    def _mark(self) -> None:
        """Check the shown page's title button (and redraw the titles: a tab's ends
        depend on its neighbours)."""
        index = self._stack.currentIndex()
        if 0 <= index < len(self._buttons):
            self._buttons[index].setChecked(True)

        for place, button in enumerate(self._buttons):  # one Tab stop: the title
            button.setFocusPolicy(  # shown (Left / Right move along, as a tab bar's)
                Qt.FocusPolicy.TabFocus if place == index else Qt.FocusPolicy.NoFocus
            )

        self._strip.update()
        for button in self._buttons:
            button.update()
