"""Starting the app: `--check-data` (the built app's smoke test, M8) reads the rules
data without opening a window, and says when it can't."""

import pytest

from tl_character_creator.gui import app


def test_check_data_reads_the_rules_data():
    """With the data readable, the check exits 0."""
    assert app.main(["--check-data"]) == 0


def test_check_data_fails_on_unreadable_data(monkeypatch: pytest.MonkeyPatch):
    """Data that can't be read (e.g. a broken file put in the app's data folder)
    fails the check, and the reason names the folder."""

    def broken() -> object:
        """Data that can't be read."""
        raise ValueError("dataset.yaml: not valid YAML")

    monkeypatch.setattr(app, "load_dataset", broken)
    assert app.main(["--check-data"]) == 1
    reason = app._engine()  # pyright: ignore[reportPrivateUsage]
    assert isinstance(reason, str)
    assert str(app.BUNDLED_DATA_DIR) in reason
    assert "not valid YAML" in reason
