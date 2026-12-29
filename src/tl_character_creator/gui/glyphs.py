"""The characters outside ASCII that the window shows, each named for what it is
and written as an escape, so the source says which it is (several look like ASCII:
a times sign like the letter x, a minus sign or a dash like a hyphen). Ruff's
RUF001-RUF003 catch any written literally. No Qt here."""

TIMES = "\u00d7"
"""The multiplication sign, for a multiplier (e.g. x2 for Double Strength, with
this sign): it sits centred like + and reads as "times", not as a letter."""

MINUS = "\u2212"
"""The minus sign, as wide as +, so a stat's "less" buttons line up with its
"more" ones."""

DASH = "\u2013"
"""An en dash, for a value there isn't (e.g. a step that can't be bought has no
cost)."""

ELLIPSIS = "\u2026"
"""After a command that asks for more before it acts (e.g. "Open..."), as the
desktop conventions have it."""

DOT = "\u00b7"
"""A middle dot between facts on one line (e.g. a level and its cost)."""

OPEN_MARK = "\u25be"
CLOSED_MARK = "\u25b4"
"""The findings bar's mark: the list open (pointing down, to close it) or closed
(pointing up, to open it)."""

NEXT_SAMPLE = "\u25a2"
LOCKED_SAMPLE = "\u2504\u2504"
"""The legend's samples of a next step (a square with a border) and a locked one
(a dashed line)."""
