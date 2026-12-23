"""Regenerate the bundled data set: ``python -m tl_character_creator.extract``."""

from argparse import ArgumentParser
from pathlib import Path

from tl_character_creator.rules.loading import BUNDLED_DATA_DIR, save_dataset

from .race_tables import extract_dataset


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--rules", type=Path, default=Path("rules"), help="snapshot dir"
    )
    parser.add_argument("--out", type=Path, default=BUNDLED_DATA_DIR, help="output dir")
    args = parser.parse_args()
    dataset = extract_dataset(args.rules)
    save_dataset(dataset, args.out)
    skills = sum(len(r.skills) for r in dataset.races)
    print(f"wrote {len(dataset.races)} races, {skills} skill rows to {args.out}")


if __name__ == "__main__":
    main()
