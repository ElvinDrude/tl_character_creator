"""Draft curated casting effects from the casting descriptions, for review.

    python -m tl_character_creator.extract.draft_casting_effects > draft.yaml

Each candidate casting (`rules.casting_effects.weapon_candidates`) gets an entry with
the effects its words parse as, and the sentence they came from; anything it can't
read is marked `REVIEW`. The draft is a starting point for
`data/curated/casting_effects.yaml`, not a replacement: copy entries over, check them
against the description, and record judgement calls in `rules/RULINGS.md`. Entries
already curated are skipped.
"""

from __future__ import annotations

import re

import yaml

from tl_character_creator.rules import load_curation, load_dataset
from tl_character_creator.rules.casting_effects import weapon_candidates

PATTERNS: list[tuple[re.Pattern[str], dict[str, object]]] = [
    (
        re.compile(
            r"Increases the Normal damage of a (bladed|bludgeoning) weapon by <n>"
        ),
        {"type": "normal_damage"},
    ),
    (
        re.compile(r"increases the amount of Normal Damage done by <n>"),
        {"type": "normal_damage"},
    ),
    (
        re.compile(
            r"(?:adds?|causes?(?: additional)?) <n>"
            r"(?: points of)?(?: \w+)? Power damage"
        ),
        {"type": "power_damage"},
    ),
    (re.compile(r"adds <n>(?:[+-]1)? Power damage"), {"type": "power_damage"}),
    (
        re.compile(r"increase the Normal Damage of the weapon by <n>"),
        {"type": "normal_damage"},
    ),
    (re.compile(r"add <n> Power Damage"), {"type": "power_damage"}),
    (re.compile(r"additional levels of Strength"), {"type": "strength"}),
    (re.compile(r"claws which do <n> points of Normal damage"), {"type": "claws"}),
]
"""Effect sentences and the effect each suggests."""


def main() -> None:
    """Print a YAML draft for the uncurated candidates."""
    dataset = load_dataset()
    curated = {
        (lst, e.casting) for e in load_curation().casting_effects for lst in e.lists
    }
    drafts: list[dict[str, object]] = []
    for list_name, title in weapon_candidates(dataset):
        if (list_name, title) in curated:
            continue

        description = dataset.casting_list(list_name).description(title)
        effect = description.effect or ""
        entry: dict[str, object] = {"casting": title, "lists": [list_name]}
        effects: list[dict[str, object]] = []
        for pattern, suggestion in PATTERNS:
            match = pattern.search(effect)
            if match is None:
                continue

            found = dict(suggestion)
            if found["type"] == "power_damage" and description.power:
                found["call"] = description.power

            if "bladed" in match.group(0):
                found["damage_type"] = "Sharp"
            elif "bludgeoning" in match.group(0):
                found["damage_type"] = "Blunt"

            if "increases the amount of Strength" in effect:
                found["raises_strength_limit"] = True

            if found not in effects:
                effects.append(found)

            entry.setdefault("text", _sentence(effect, match.start()))

        entry["effects"] = effects
        if not effects:
            entry["note"] = "REVIEW: no effect recognised"

        drafts.append(entry)

    dumped = yaml.safe_dump(  # pyright: ignore[reportUnknownMemberType]
        drafts, sort_keys=False, allow_unicode=True, width=88
    )
    print(dumped)


def _sentence(text: str, at: int) -> str:
    """The sentence around a position in the text."""
    full_stop = text.rfind(". ", 0, at)
    start = max(full_stop + 2 if full_stop >= 0 else 0, text.rfind("\n", 0, at) + 1)
    end = text.find(".", at)
    return text[start : end + 1 if end >= 0 else len(text)].strip()


if __name__ == "__main__":
    main()
