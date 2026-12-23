"""Assemble the complete rules data set from the snapshot."""

from __future__ import annotations

from pathlib import Path

from tl_character_creator.rules.dataset import DataSet

from .casting_tables import NATURE_SECTS, extract_castings, extract_rank_to_learn
from .pages import SnapshotPages
from .race_tables import extract_races


def extract_dataset(rules_dir: Path) -> DataSet:
    """Build a :class:`DataSet` (races and casting lists) from the snapshot dir."""
    pages = SnapshotPages(rules_dir)
    rank_to_learn = extract_rank_to_learn(pages)
    return DataSet(
        rules_snapshot=pages.snapshot,
        races=extract_races(pages),
        castings=extract_castings(pages, rank_to_learn),
        nature_sects=NATURE_SECTS,
        casting_rank_to_learn=rank_to_learn,
    )
