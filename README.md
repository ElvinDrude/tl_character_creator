[![CI](https://github.com/ElvinDrude/tl_character_creator/actions/workflows/ci.yml/badge.svg)](https://github.com/ElvinDrude/tl_character_creator/actions/workflows/ci.yml)
[![Coverage](https://codecov.io/gh/ElvinDrude/tl_character_creator/branch/main/graph/badge.svg)](https://codecov.io/gh/ElvinDrude/tl_character_creator)

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://www.apache.org/licenses/LICENSE-2.0)

# tl_character_creator

Create characters or monsters for the TonyLARP system

A desktop character creator for the [TonyLARP](https://www.bathlarp.co.uk) rules used
by BathLARP. Pick a race, class (or multi-class) and guild, then buy skills, spells,
miracles and equipment: the app prices every purchase from the rules' cost tables,
checks prerequisites and restrictions, and keeps a running character sheet (Life,
Mana, Standing, weapon damage, armour protection and more). A character is kept as a
history of events (bought a skill, joined a guild, changed class), so each purchase is
priced by whatever applied at the time. The rules data is generated from a snapshot
of the rules pages on the BathLARP site, so the app can be brought up to date when the
rules change.

![A tour of the app on a transcribed character: Basics, the Magic and Physical/Mental skills, Weapons and Shields, and the History, beside the Defence, Spells and Weapons sheets](docs/images/app-tour.gif)

What            | Where
:---:           | :---:
Source          | <https://github.com/ElvinDrude/tl_character_creator>
Releases        | <https://github.com/ElvinDrude/tl_character_creator/releases>
Rules           | <https://www.bathlarp.co.uk>

## Installation

### Windows and Linux: the standalone app

No Python needed. From the
[Releases](https://github.com/ElvinDrude/tl_character_creator/releases) page, download
the zip for your system (`TonyLARP-Character-Creator-<version>-Windows.zip` or
`TonyLARP-Character-Creator-<version>-Linux.zip`) and unzip it anywhere. Then run:

- **Windows:** `TonyLARP Character Creator.exe` in the `TonyLARP Character Creator`
  folder. The app isn't signed, so the first time Windows SmartScreen warns that it
  "protected your PC": choose **More info**, then **Run anyway**.
- **Linux:** `TonyLARP Character Creator` in the `TonyLARP Character Creator` folder.
  It's built on Ubuntu 24.04, so it may not run on older distributions (it needs glibc
  2.39 or newer); install from source there instead.
  Desktop systems normally have the libraries Qt needs; on a minimal system install
  them first (e.g. on Debian or Ubuntu):

  ```sh
  sudo apt-get install libgl1 libegl1 libx11-6 libdbus-1-3 libfontconfig1 \
      libfreetype6 libxkbcommon0 fonts-dejavu-core
  ```

Keep the folder together: the program needs the files beside it. The `README.txt` in
the folder explains how to swap in newer rules data.

### macOS

There is no ready-made macOS download at the moment. Either install from source (below)
or build the app yourself:

```sh
uv run --locked --no-dev --group package python packaging/build.py
```

This puts `TonyLARP Character Creator.app` and a zip of it in `dist/`. The app isn't
signed, so the first time right-click (or Control-click) it and choose **Open**.

### Any platform: from source

You need [uv](https://docs.astral.sh/uv/) (or Python 3.11 or newer with `pip`) and
[git](https://git-scm.com/):

```sh
git clone https://github.com/ElvinDrude/tl_character_creator.git
cd tl_character_creator
uv run tl-character-creator-gui
```

With `pip` instead of uv, in a virtual environment:

```sh
pip install .
tl-character-creator-gui
```

On Linux, Qt may need the system libraries listed above.

## Using it

Open the app, or open it on a saved character:

```sh
tl-character-creator-gui "My Character.yaml"
```

Characters are saved as YAML files from the File menu. To check that the rules data
can be read without opening a window:

```sh
tl-character-creator-gui --check-data
```

Character sheets written by hand (see [tests/characters](tests/characters/README.md))
can be checked against the app's prices:

```sh
python -m tl_character_creator.sheets tests/characters/kelvor.yaml   # -v shows every line
```

## Development

```sh
uv sync            # the app plus the test and lint tools
uv run tox -p      # pre-commit, type checking and the tests, in parallel
```

`tox` runs the environments set up in `pyproject.toml` (`pre-commit`, `type-checking`
and `tests`), as CI does; run one with e.g. `uv run tox -e tests`.

On Linux the GUI tests need Qt's system libraries (listed above); they draw offscreen,
so no display is needed.

- `rules/` holds the snapshot of the rules pages; `rules/README.md` lists the tools
  that re-fetch the rules and regenerate the app's data.
- `docs/` holds the plan (`docs/PLAN.md`), the rulings on unclear rules
  (`docs/RULINGS.md`) and the other design documents (see `docs/README.md`).
- `packaging/` builds the standalone app (`packaging/build.py`). Pushing a release tag
  builds the Windows and Linux zips and attaches them to the GitHub Release.
