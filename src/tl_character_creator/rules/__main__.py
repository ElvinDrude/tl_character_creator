"""Print the curation report: `python -m tl_character_creator.rules`."""

from .curation import check_curation, load_curation
from .loading import load_dataset


def main() -> None:
    """Compare the bundled overlay with the bundled data and print what differs."""
    report = check_curation(load_dataset(), load_curation())
    for title, lines in (
        ("Stale (site text changed; review)", report.stale),
        ("Invalid", report.invalid),
        ("Uncurated", report.uncurated),
    ):
        print(f"## {title} ({len(lines)})")
        print("\n".join(f"- {line}" for line in lines) or "- none")
        print()


if __name__ == "__main__":
    main()
