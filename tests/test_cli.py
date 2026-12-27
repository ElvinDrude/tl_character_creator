"""The command line: `python -m tl_character_creator`."""

import subprocess
import sys

from tl_character_creator import __version__


def test_cli_version():
    """`--version` prints the package version."""
    cmd = [sys.executable, "-m", "tl_character_creator", "--version"]
    assert subprocess.check_output(cmd).decode().strip() == __version__
