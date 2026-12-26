"""Fixtures shared by every test module."""

import pytest

from tl_character_creator.rules import DataSet, load_dataset


@pytest.fixture(scope="session")
def data() -> DataSet:
    """The bundled rules data set, loaded once for the whole test run (it takes about
    two seconds). Every test module shares it, so tests must not change it: use
    `model_copy` for a variant."""
    return load_dataset()
