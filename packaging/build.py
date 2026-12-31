"""Build the standalone app for this OS (M8) and zip it, from the repository root:
`uv run --group package python packaging/build.py`.

PyInstaller is given everything as options (`pyinstaller_options`); the spec file it
writes goes in `build/`, which git ignores (the template's `.gitignore` ignores spec
files: they're generated; user, 2026-12-29). It makes a folder build (`--onedir`: Qt's
libraries are separate files a user may replace, as the LGPL v3 wants). Beside the
program (on macOS, beside the app bundle) go the rules data as plain files the user
can update, the README and the licence. The zip, `dist/<name>-<version>-<OS>.zip`
(e.g. `TonyLARP-Character-Creator-0.1rc2-Windows.zip`), holds that one folder.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from tl_character_creator import __version__
from tl_character_creator.gui.licences import LICENCES
from tl_character_creator.gui.style import STYLE_FILE
from tl_character_creator.rules.loading import APP_DATA_FOLDER, PACKAGE_DATA_DIR

ROOT = Path(__file__).resolve().parent.parent
PACKAGING = ROOT / "packaging"
DIST = ROOT / "dist"
WORK = ROOT / "build" / "pyinstaller"
NAME = "TonyLARP Character Creator"
"""The folder's, the program's and (on macOS) the app bundle's name."""
ZIP_NAME = "TonyLARP-Character-Creator"
"""The start of the zip's name (`NAME` without spaces, for links and downloads)."""
PACKAGE = "tl_character_creator"
DISTRIBUTION = "tl-character-creator"
NOT_THE_APP = ("tkinter", "hypothesis", "pytest")
"""Modules left out: test tools found in a development environment, and Tk."""


def os_name() -> str:
    """This OS, for the zip's name (e.g. "Windows"). The machine is left out: each
    OS is built for one (user, 2026-12-31)."""
    names = {"darwin": "macOS", "win32": "Windows", "linux": "Linux"}
    return names.get(sys.platform, sys.platform)


def pyinstaller_options() -> list[str]:
    """PyInstaller's options for the app: a windowed folder build named `NAME`,
    with the files the GUI reads beside its code (the style sheet, the licence
    texts) and the packages' metadata (the version, the Licences card)."""
    data = [
        (STYLE_FILE, f"{PACKAGE}/gui"),
        (LICENCES, f"{PACKAGE}/gui/{LICENCES.name}"),
    ]
    options = [
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",  # no console; on macOS, an app bundle
        f"--name={NAME}",
        f"--distpath={DIST}",
        f"--workpath={WORK}",
        f"--specpath={WORK}",  # the generated spec file, kept out of git
        f"--recursive-copy-metadata={DISTRIBUTION}",
    ]
    options += [f"--add-data={source}{os.pathsep}{where}" for source, where in data]
    options += [f"--exclude-module={module}" for module in NOT_THE_APP]
    return [*options, str(PACKAGING / "launcher.py")]


def build() -> Path:
    """Build the app, put the data, README and licence beside it, and zip it; the
    zip's path."""
    command = [sys.executable, "-m", "PyInstaller", *pyinstaller_options()]
    subprocess.run(command, check=True, cwd=ROOT)
    folder = DIST / NAME
    if sys.platform == "darwin":  # the bundle, and the files beside it, in a folder
        bundle = DIST / f"{NAME}.app"
        shutil.rmtree(folder)
        folder.mkdir()
        bundle.rename(folder / bundle.name)

    shutil.copytree(
        PACKAGE_DATA_DIR,
        folder / APP_DATA_FOLDER,
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    shutil.copy(PACKAGING / "README.txt", folder / "README.txt")
    shutil.copy(ROOT / "LICENSE", folder / "LICENSE.txt")
    archive = DIST / f"{ZIP_NAME}-{__version__}-{os_name()}.zip"
    if sys.platform == "darwin":  # ditto keeps the bundle's symlinks (zip copies them)
        subprocess.run(
            ["ditto", "-c", "-k", "--keepParent", str(folder), str(archive)], check=True
        )
        return archive

    return Path(shutil.make_archive(str(archive.with_suffix("")), "zip", DIST, NAME))


if __name__ == "__main__":
    print(build())
