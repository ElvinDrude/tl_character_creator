"""Fixtures shared by every test module. They're built once for the whole run and
shared, so tests must not change them: use `model_copy` for a variant."""

import pytest

from tl_character_creator.character import Replayer
from tl_character_creator.engine import CostEngine
from tl_character_creator.rules import Curation, DataSet, load_curation, load_dataset


@pytest.fixture(scope="session")
def data() -> DataSet:
    """The bundled rules data set (it takes a moment to load)."""
    return load_dataset()


@pytest.fixture(scope="session")
def curation() -> Curation:
    """The curated effects overlay."""
    return load_curation()


@pytest.fixture(scope="session")
def engine(data: DataSet, curation: Curation) -> CostEngine:
    """The cost engine with the curated effects."""
    return CostEngine(data, curation)


@pytest.fixture(scope="session")
def replayer(engine: CostEngine) -> Replayer:
    """A replayer with that engine."""
    return Replayer(engine)
