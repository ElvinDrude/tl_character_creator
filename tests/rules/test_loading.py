"""Reading and writing the bundled data set: the extractor's writer and the app's
reader agree, and the bundled files are exactly what the writer gives."""

from pathlib import Path

import pytest

from tl_character_creator.rules import DataSet, load_dataset
from tl_character_creator.rules.loading import (
    APP_DATA_FOLDER,
    BUNDLED_DATA_DIR,
    PACKAGE_DATA_DIR,
    data_dir,
    save_dataset,
)

STALE = Path("races") / "gnome.yaml"
"""A file for a race no longer in the data set."""


@pytest.fixture(scope="module")
def saved(data: DataSet, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The data set written to a directory that held a stale race file."""
    directory = tmp_path_factory.mktemp("dataset")
    (directory / STALE).parent.mkdir()
    (directory / STALE).write_text("name: Gnome\n", encoding="utf-8")
    save_dataset(data, directory)
    return directory


def test_a_saved_data_set_loads_back_the_same(data: DataSet, saved: Path) -> None:
    """Saving the data set and loading it again gives the same data set; a file for a
    race or list no longer in it is removed."""
    assert not (saved / STALE).exists()
    assert load_dataset(saved) == data


def test_the_bundled_files_are_what_the_writer_writes(saved: Path) -> None:
    """Every bundled data file is byte for byte what `save_dataset` writes, so a hand
    edit to one (rather than to the extractor or the curated files) is noticed."""
    written = {p.relative_to(saved) for p in saved.rglob("*.yaml")}
    bundled = {
        p.relative_to(BUNDLED_DATA_DIR)
        for p in BUNDLED_DATA_DIR.rglob("*.yaml")
        if p.relative_to(BUNDLED_DATA_DIR).parts[0] != "curated"
    }
    assert written == bundled
    for name in sorted(written):
        assert (saved / name).read_bytes() == (BUNDLED_DATA_DIR / name).read_bytes()


def _data_folder(folder: Path) -> Path:
    """A data folder (one with a `dataset.yaml`) at `folder`."""
    folder.mkdir(parents=True)
    (folder / "dataset.yaml").write_text("schema_version: 1\n", encoding="utf-8")
    return folder


def test_the_app_reads_the_data_beside_it(tmp_path: Path):
    """The standalone app (M8) reads the `data` folder beside its program (Windows,
    Linux), or beside its macOS app bundle; run from source, the package's."""
    folder = tmp_path / "TonyLARP Character Creator"
    beside = _data_folder(folder / APP_DATA_FOLDER)
    assert data_dir(True, folder / "TonyLARP Character Creator.exe") == beside
    program = folder / "TonyLARP Character Creator.app" / "Contents" / "MacOS"
    assert data_dir(True, program / "TonyLARP Character Creator") == beside
    assert data_dir(False, folder / "python") == PACKAGE_DATA_DIR
