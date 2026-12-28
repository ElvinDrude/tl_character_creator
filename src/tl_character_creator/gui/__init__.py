"""The desktop GUI (PySide6): the character editor (M7).

The modules without Qt (`session`, `catalogue`, `view`) work out what the window
shows from a replayed character, so they can be used and tested without a display;
the rest are the Qt widgets that show it. Start it with `python -m
tl_character_creator.gui` (`app.main`). Nothing is imported here, so importing
`gui.session` doesn't load Qt.
"""
