"""The window's style sheet: the mockup's look (`design/mockup.html`) in Qt terms.

The window's frame and title bar are the window manager's, not Qt's: the border here
is drawn just inside the window, along its sides and bottom (a top edge would show
as a line under the title bar).

Colours come from the palette where they can (`palette(...)`), so the light and dark
system themes both work; the few fixed colours (owned steps, warnings) read on either.
"""

STYLE = """
QMainWindow { border: 1px solid palette(dark); border-top: none; }
QFrame#sheet {
    background: palette(window);
    border: 2px solid #2e6a4e;
    border-radius: 10px;
}
QFrame#sheet[flash="true"] { border: 3px solid #c0392b; background: palette(base); }
QLabel#sheetTitle { font-size: 15pt; font-weight: 600; }
QLabel#sheetText { font-size: 11pt; }
QSplitter::handle:horizontal { background: palette(dark); margin: 0 3px; }
QSplitter::handle:horizontal:hover { background: #2e6a4e; margin: 0 2px; }
QLabel#pageTitle { font-size: 13pt; font-weight: 600; }
QLabel#muted, QLabel#ladderName small { color: palette(placeholder-text); }
QLabel#ladderName { font-weight: 500; }
QWidget#summary { border-bottom: 1px solid palette(mid); }
QLabel#statPoints { min-width: 36px; font-weight: 600; }

QToolButton[status] {
    border: 1px solid palette(mid);
    border-radius: 6px;
    padding: 3px 8px;
    min-width: 52px;
    background: palette(base);
    text-align: left;
}
QToolButton[status]:hover { border-color: #2e6a4e; }
QToolButton[status="owned"] {
    background: #2e6a4e;
    color: white;
    border-color: #2e6a4e;
}
QToolButton[status="next"] { border: 2px solid #2e6a4e; }
QToolButton[status="locked"] { color: palette(placeholder-text); border-style: dashed; }
QToolButton[flag="approval"] { border-color: #b7791f; }
QToolButton[flag="request"] { border: 2px solid #b7791f; }

QToolButton#findingsBar {
    border: none;
    border-top: 1px solid palette(mid);
    padding: 6px 12px;
    text-align: left;
    background: palette(window);
}
"""
