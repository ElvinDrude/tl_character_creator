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
QSplitter::handle:vertical { background: palette(dark); margin: 3px 0; }
QSplitter::handle:vertical:hover { background: #2e6a4e; margin: 2px 0; }
QLabel#pageTitle { font-size: 13pt; font-weight: 600; }
QLabel#sectionTitle { font-size: 11pt; font-weight: 600; margin-top: 10px; }
QToolButton[chip="true"] {
    border: 1px solid palette(mid);
    border-radius: 6px;
    padding: 3px 10px;
    background: palette(base);
}
QToolButton[chip="true"]:checked { border: 2px solid #2e6a4e; font-weight: 600; }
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
QToolButton[found="true"], QLabel[found="true"] { border: 3px solid #c0392b; }

QFrame#finding { border-left: 4px solid #33597f; background: palette(base); }
QFrame#finding[severity="block"] { border-left-color: #c0392b; }
QFrame#finding[severity="warning"] { border-left-color: #b7791f; }
QFrame#finding[severity="approved"] { border-left-color: palette(mid); }
QFrame#finding[severity="approved"] QLabel { color: palette(placeholder-text); }
QLabel#findingTag { font-size: 8pt; font-weight: 700; min-width: 64px; }

QToolButton#findingsBar {
    border: none;
    border-top: 1px solid palette(mid);
    padding: 6px 12px;
    text-align: left;
    background: palette(window);
}
"""
