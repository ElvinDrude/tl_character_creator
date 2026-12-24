"""Check character sheet files against the cost engine.

python -m tl_character_creator.sheets [-v] FILE_OR_FOLDER ...
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ..engine import CostEngine
from ..rules import load_curation, load_dataset
from .report import check_files, format_report


def main() -> None:
    """Print a comparison report for each sheet."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("-v", "--verbose", action="store_true", help="show every line")
    args = parser.parse_args()
    files: list[Path] = []
    for path in args.paths:
        files += sorted(path.glob("*.yaml")) if path.is_dir() else [path]

    dataset = load_dataset()
    engine = CostEngine(dataset, load_curation())
    for report in check_files(files, engine, dataset):
        print(format_report(report, verbose=args.verbose))
        print()


if __name__ == "__main__":
    main()
