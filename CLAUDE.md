# TonyLARP Character Creator

A character creator for the TonyLARP rules (BathLARP). The plan, roadmap and decisions
are in `docs/PLAN.md` (the history up to the first release in `docs/PLAN_HISTORY.md`);
the user's rulings in `docs/RULINGS.md`; the rules pages in
`rules/md/<id>-<name>.md` (site: `https://www.bathlarp.co.uk/pages/<id>`).

## Working rules

- Ask before settling any rules interpretation: the rules have many gotchas. Leave out
  rules that never come up in play (e.g. Knights, noble titles, the Council).
- Every ruling goes into `docs/RULINGS.md` (next free ID), only if the pages don't
  already settle it.
- When an example or rule looks wrong, cite the page link and section.
- Code, tests and test data stay uncommitted until the user has reviewed them; docs may
  be committed directly (a docs-only change to `main`, see below).
- Before any commit, bring `docs/PLAN.md` and `docs/RULINGS.md` up to date.

## Branches and pull requests

Since the first release (2027-01-01), every change goes through a pull request, never a
direct commit to `main`, so that GitHub can write each Release's changelog from the
merged pull requests (`generate_release_notes` in `.github/workflows/_release.yml`).
The exception: a docs-only change (e.g. `docs/PLAN.md`, `docs/RULINGS.md`) may be
committed directly to `main` (user, 2027-01-01).

- Start each change (a bug fix, a feature, a docs update) on its own branch off an
  up-to-date `main`, named for it (e.g. `fix/warden-mass-heals`).
- One change per pull request: its title is the changelog line, so write it for the
  players (e.g. "Wardens' healing bonus covers Mass Heal Wounds / Life"), not as a
  commit subject.
- Open the pull request (`gh pr create`) only once the user has reviewed the change;
  the user merges it, never Claude.
- A bug fix comes with a test that fails without it.

## Code style

- Python 3.11, Pydantic models (`rules.frozen.FrozenModel`), strict pyright, ruff.
- A docstring on every non-trivial function, nested helpers and tests included.
- Mark a specific case in a docstring or comment with "e.g." (parenthesised ones too).
- A blank line after every `if` / `for` / `while` / `with` / `try` / `match` block
  followed by more code (the pre-commit hook `tools/blank_after_blocks.py` adds them).
- Enums, not strings: skill names come from `rules/skill_names.py` (`SkillName`,
  `SkillChain`, `MasteryStep`, `chain_step`).
- Before writing a new model, class, enum or helper, search for an existing one (in
  `src/` and `tests/helpers.py`) and reuse or extend it: near-copies have crept in
  repeatedly and cost whole review rounds to merge.
- `__all__` only in package `__init__.py` files; no "defensively" optional fields.
- Don't build the user's own sheet conventions (e.g. armour "upper / lower body") into
  docs or examples.

## Tests

Folders mirror the source packages; shared fixtures are in `tests/conftest.py` and shared
builders (`play`, `skill`, `casting`, `sheet_of`, ...) in `tests/helpers.py`: use them
rather than writing local copies.

Every change to tests must be reflected in `rules/examples.yaml` (the register of the
rules pages' worked examples): a test that checks an example is named in its entry
(status `tested` / `partial`); a renamed, moved or removed test is updated there; then
run `python -m tl_character_creator.extract.examples` to regenerate `EXAMPLES.md`.

The golden saves (`tests/saves/golden/`, real players' characters, edited in the app)
must keep their totals: if a change alters them, tell the user what changed and why
before re-saving them (`python -m tests.saves.golden`).

The save file format is frozen (user, 2026-12-30, for the first release): users' saved
characters must keep loading. Any change to it bumps `SAVE_FORMAT_VERSION`
(`saves/migrations.py`) and adds the step in `MIGRATIONS` that turns a file of the old
version into the new one, with a test that loads an old-version file.

The fuzz tests (`tests/saves/test_fuzzing.py`, Hypothesis) try a few examples per run;
after changing the replay or the character sheet, also run them with
`--hypothesis-profile=search`.

## Checks

`pytest`, `pyright src tests` and `pre-commit run --all-files` must pass before code is
handed over. Tell the user if the test suite takes over a minute (about 27 s
on 2027-01-01, in a worker per CPU: `pyproject.toml` sets `-n auto`; `-n 0` runs it
in one process, about 75 s, e.g. for a single test or `--pdb`).

Once the checks pass on a new feature or any medium-sized or larger change, run the
`/code-review` skill on it before handing it over (user, 2027-01-01), and fix or report
what it finds. A change of a few lines doesn't need one.
