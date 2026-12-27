"""Fuzzing saved files: any text in any free-text field (a skill's name, a guild
choice, a weapon's label, a note ...) must give findings or problems, never a crash.

Each example takes a real file (a golden save, or the sample with every event type
and item kind), replaces the text in one to three free-text places (`free_text.py`)
and writes it out as YAML. Loading may refuse it (a `SaveError`); if it loads, it
must save again unchanged, replay, and give its stats and character sheet (what-ifs
and equipment checks included) without raising.

A normal test run tries 5 examples per file (the profiles are in `conftest.py`);
for a longer search, run e.g.

    pytest tests/saves/test_fuzzing.py --hypothesis-profile=search   # 300 per file
    pytest tests/saves/test_fuzzing.py --hypothesis-profile=fuzz     # 2000 per file

A crash found is shrunk to its smallest form: fix it with an ordinary test of its
own, as for any bug.
"""

from dataclasses import dataclass
from datetime import date
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tests.helpers import sheet_files
from tests.saves.free_text import free_text, replaced, text_at, text_fields
from tests.saves.golden import golden_path
from tests.saves.samples import EVERYTHING
from tl_character_creator.character import Replayer, character_sheet
from tl_character_creator.character.stats import character_stats
from tl_character_creator.rules import DataSet
from tl_character_creator.rules.loading import parse_yaml, yaml_text
from tl_character_creator.saves import (
    SaveError,
    SaveFile,
    loaded,
    read_save,
    save_file,
    save_text,
)

TODAY = date(2027, 1, 1)
"""The date the sheets are worked out for (Spiritual Influences end by date)."""

ODD = ["", " ", "~", "null", "-", ": x", "[", "\n", "\t", "#", "'", '"', "é", "🐉"]
"""Text that tends to trip up names and YAML."""

FILES = ["everything", *(p.stem for p in sheet_files())]
"""The files fuzzed: the sample with every event type, and each golden save."""


@dataclass
class Corpus:
    """What the fuzzing draws from: each file's plain data, as read from YAML, and
    names the rules have (races, classes, skills, lists, entries, guilds), to put in
    the wrong places."""

    files: dict[str, Any]
    names: list[str]

    def __repr__(self) -> str:
        """Short, so Hypothesis's report of a failure shows the draws, not this."""
        return f"Corpus({len(self.files)} files, {len(self.names)} names)"


@pytest.fixture(scope="module")
def corpus(replayer: Replayer, data: DataSet) -> Corpus:
    """The fuzzed files and the rules' names."""
    files = {"everything": parse_yaml(save_text(save_file(EVERYTHING, replayer)))}
    for sheet in sheet_files():
        files[sheet.stem] = parse_yaml(golden_path(sheet).read_text(encoding="utf-8"))

    names = {race.name for race in data.races}
    names |= {c for race in data.races for c in race.classes}
    names |= {row.skill for row in data.races[0].skills}
    names |= {casting_list.name for casting_list in data.castings}
    names |= {
        e.name for casting_list in data.castings for e in casting_list.entries[:3]
    }
    names |= {guild.name for guild in data.guilds}
    return Corpus(files=files, names=sorted(names))


def texts(original: str, names: list[str]) -> st.SearchStrategy[str]:
    """Text to put in place of `original`: anything, odd text, a real name, or a
    near miss of the original (e.g. a case or spacing slip)."""
    near = [
        original.lower(),
        original.upper(),
        f" {original}",
        f"{original} ",
        original[:-1],
        f"{original}s",
        f"{original} 99",
        original * 2,
    ]
    return st.one_of(
        st.text(max_size=24),
        st.sampled_from(ODD),
        st.sampled_from(names),
        st.sampled_from(near),
    )


def check(text: str, replayer: Replayer) -> None:
    """A file's text loads, or is refused with problems (e.g. a race the rules don't
    have); once loaded, it saves again unchanged, replays, and gives its stats and
    character sheet."""
    try:
        save = read_save(text)
        assert read_save(save_text(save)) == save
        state = loaded(save, replayer).replay.state
    except SaveError as error:
        assert error.problems
        return

    character_stats(state, replayer.engine)
    character_sheet(state, replayer.engine, today=TODAY)


@pytest.mark.parametrize("name", FILES)
@given(draw=st.data())
def test_any_text_in_free_text_fields_never_crashes(
    name: str, replayer: Replayer, corpus: Corpus, draw: st.DataObject
) -> None:
    """One to three free-text places in a real file, given any text: the file
    loads or is refused, and once loaded everything works it out."""
    content = corpus.files[name]
    places = draw.draw(
        st.lists(st.sampled_from(free_text(content, SaveFile)), min_size=1, max_size=3),
        label="places",
    )
    for place in places:
        try:
            original = text_at(content, place.where)
        except (KeyError, IndexError):  # a renamed key moved what follows
            continue

        text = draw.draw(texts(original, corpus.names), label=place.field)
        content = replaced(content, place.where, text)

    check(yaml_text(content), replayer)


def test_the_sample_has_every_free_text_field(corpus: Corpus) -> None:
    """The sample with every event type reaches every free-text field a saved file
    can have, so each one is fuzzed (a new field needs adding to the sample)."""
    content = corpus.files["everything"]
    reached = {place.field for place in free_text(content, SaveFile)}
    assert sorted(text_fields(SaveFile) - reached) == []
