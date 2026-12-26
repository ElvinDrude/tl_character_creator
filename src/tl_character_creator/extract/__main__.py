"""Regenerate the bundled data set: `python -m tl_character_creator.extract`."""

from argparse import ArgumentParser
from pathlib import Path

from tl_character_creator.rules.loading import BUNDLED_DATA_DIR, save_dataset

from .dataset import extract_dataset
from .pages import RULES_DIR


def main() -> None:
    """Extract the data set from `--rules` and write it to `--out`."""
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rules", type=Path, default=RULES_DIR, help="snapshot dir")
    parser.add_argument("--out", type=Path, default=BUNDLED_DATA_DIR, help="output dir")
    args = parser.parse_args()
    dataset = extract_dataset(args.rules)
    save_dataset(dataset, args.out)
    skills = sum(len(r.skills) for r in dataset.races)
    entries = sum(len(line.entries) for c in dataset.castings for line in c.lines)
    print(
        f"wrote {len(dataset.races)} races ({skills} skill rows) and "
        f"{len(dataset.castings)} casting lists ({entries} entries) and "
        f"{len(dataset.guilds)} guilds to {args.out}"
    )


if __name__ == "__main__":
    main()
