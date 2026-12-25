# Profiling the planner

`profile_planner.py` plans two wish lists over all 1,406 combinations, in one process
(`workers=1`, so the whole run is in one profile), under `cProfile`:

```sh
python profiling/profile_planner.py profiling/<date>     # cProfile data + summaries
uvx --from flameprof flameprof -o profiling/<date>/flamegraph.svg profiling/<date>/planner.prof
uvx --from flameprof flameprof --format log -o profiling/<date>/collapsed-stacks.txt profiling/<date>/planner.prof
```

Each run's folder holds:

| File | What it is |
| --- | --- |
| `timings.txt` | Wall-clock time per list (slower than normal: profiling roughly doubles it) |
| `cumulative.txt` | The top 60 functions by cumulative time (`pstats`) |
| `own-time.txt` | The top 60 by their own time, excluding what they call |
| `planner.prof` | The raw `cProfile` data: `python -m pstats`, or `uvx snakeviz` for an interactive view |
| `flamegraph.svg` | A flamegraph (open in a browser: hover for times, click to zoom) |
| `collapsed-stacks.txt` | The same as collapsed stacks, for [speedscope](https://www.speedscope.app) or `flamegraph.pl` |

The flamegraph is built from the `cProfile` data by `flameprof`. `cProfile` only records
which function called which, not whole stacks, so where a function has several callers
its time is shared out between them in proportion: a good picture of where the time
goes, not an exact one. A sampling profiler (`uvx py-spy record`) gives exact stacks,
but couldn't attach to processes in the development sandbox (ptrace is restricted).

Paths in the flamegraph and collapsed stacks are shortened to the package
(`tl_character_creator/...`), `site-packages/...` and `stdlib/...`.

## 2026-12-25 (after the M5 speed work)

Not profiled: 1.2 s and 4.2 s with the default worker processes (6 cores), 3.7 s and
14 s in one process. Profiled, in one process: 7.9 s and 28.8 s.

Where the time goes (cumulative, of about 36 s profiled):

- Replaying timelines is nearly all of it (34 s in `Replayer.replay`, 6,614 replays):
  each purchase is priced (7 s), checked for access (8 s) and checked by the character
  rules.
- Trying guild choices is about 20 s of that (`_choose`): each option tried is a full
  price-and-settle of the list.
- The guild's effects are worked out again for every price and check (8 s in
  `effects`, 1.2 million `_section_effects` calls), as is the pricing context
  (`CharacterState.context`, 3.6 s; Pydantic validation, 2.8 s).
- Smaller: school-balance checks (2.6 s), prerequisites (2.5 s), the rules-change map
  lookup (`find_outdated`, about 1.4 s), the class-section lookup (`class_section`,
  1.5 s).

Possible next steps (done in the second round below, except the per-event context):

- `functools.cache` on the pure string helpers (`chain_title`, `skill_base_name`,
  `chain_and_step`, `implied_detail`): safe and cheap, about 1 to 1.5 s.
- Cache a character's guild effects per pricing context (keyed by its JSON, as the
  choice check is): about 3 to 4 s.
- Build the pricing context once per event rather than once per check; index the
  rules-change map by name; cache `class_section` by race and class.

## 2026-12-25, second round

After caching the guild effects by what they depend on (race, classes, Rank, guild
membership), `functools.cache` on the pure string helpers, a class-section cache and an
index for the rules-change map: the mixed list takes about 10 s in one process (from
12.6 s) and about 3 s with worker processes; profiled, about 21 s (from 36 s).

What's left is spread thinly: Pydantic validation of the many small models a replay
builds (about 2 s profiled), building the pricing context for each check (3 s), and the
replay's own bookkeeping. Building the context without validation (`model_construct`)
made no measurable difference, so it was dropped. With worker processes, start-up and
each worker's cold caches are now a large share of the 3 s.
