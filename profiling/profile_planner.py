"""Profile the planner on two wish lists, in one process (so the profile isn't split
across worker processes).

    python profiling/profile_planner.py OUT_DIR             # cProfile + summaries
    uvx py-spy record -o OUT_DIR/flamegraph.svg -- python profiling/profile_planner.py

Writes to OUT_DIR: `planner.prof` (cProfile data: open with `snakeviz`, or
`python -m pstats`), `cumulative.txt` and `own-time.txt` (the top functions by
cumulative and by their own time), and `timings.txt`.
"""

from __future__ import annotations

import cProfile
import io
import pstats
import sys
import time
from pathlib import Path

from tl_character_creator.engine import (
    AdeptDetail,
    CastingPurchase,
    CostEngine,
    Purchase,
    SkillPurchase,
)
from tl_character_creator.planner import plan
from tl_character_creator.rules import load_curation, load_dataset
from tl_character_creator.rules.weapons import WeaponType

WISHES: dict[str, list[Purchase]] = {
    "daggers (3 items)": [
        SkillPurchase(skill="Dagger Proficiency"),
        SkillPurchase(skill="Dagger Specialisation"),
        SkillPurchase(skill="Dagger Expertise"),
    ],
    "mixed (4 items, 6 prerequisites added)": [
        SkillPurchase(skill="Dagger Expertise"),
        SkillPurchase(skill="Lethal Strike"),
        CastingPurchase(casting_list="Fire", entry="Fire Dart 6"),
        SkillPurchase(
            skill="Weapon Adept",
            level=2,
            detail=AdeptDetail(ability="Undodgeable", type=WeaponType.DAGGER),
        ),
    ],
}


def main() -> None:
    """Plan each wish list in one process under cProfile, and write the results."""
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    dataset = load_dataset()
    engine = CostEngine(dataset, load_curation())
    profiler = cProfile.Profile()
    timings: list[str] = []
    for name, wish in WISHES.items():
        start = time.perf_counter()
        profiler.enable()
        results = plan(wish, dataset, engine, workers=1)
        profiler.disable()
        seconds = time.perf_counter() - start
        cheapest = results[0]
        timings.append(
            f"{name}: {seconds:.1f} s (profiled, one process), {len(results)} results, "
            f"cheapest {cheapest.total_cp} CP: {cheapest.combination.label()}"
        )

    print("\n".join(timings))
    if out is None:
        return

    out.mkdir(parents=True, exist_ok=True)
    profiler.dump_stats(out / "planner.prof")
    (out / "timings.txt").write_text("\n".join(timings) + "\n", encoding="utf-8")
    for sort, file in (("cumulative", "cumulative.txt"), ("tottime", "own-time.txt")):
        text = io.StringIO()
        stats = pstats.Stats(profiler, stream=text)
        stats.strip_dirs().sort_stats(sort).print_stats(60)
        (out / file).write_text(text.getvalue(), encoding="utf-8")


if __name__ == "__main__":
    main()
