"""Add a blank line after every compound block (if / for / while / with / try /
match) that is followed by another statement in the same body.

The project's code style asks for these (rules/PLAN.md), and no standard formatter
adds them: `ruff format` only keeps blank lines that are already there. Only blank
lines are added; nothing else changes. Run by pre-commit before `ruff format`:

    python tools/blank_after_blocks.py FILE...
"""

from __future__ import annotations

import ast
import sys
from itertools import pairwise
from pathlib import Path
from typing import cast

BLOCKS = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.With,
    ast.AsyncWith,
    ast.Try,
    ast.TryStar,
    ast.Match,
)


def bodies(node: ast.AST) -> list[list[ast.stmt]]:
    """Every statement list directly inside a node."""
    found: list[list[ast.stmt]] = []
    for field in ("body", "orelse", "finalbody"):
        value: object = getattr(node, field, None)
        if isinstance(value, list):
            statements = [
                s for s in cast(list[object], value) if isinstance(s, ast.stmt)
            ]
            if statements:
                found.append(statements)

    if isinstance(node, ast.Try | ast.TryStar):
        found += [handler.body for handler in node.handlers]

    if isinstance(node, ast.Match):
        found += [case.body for case in node.cases]

    return found


def insert_after(source: str) -> list[int]:
    """Line numbers (1-based) after which a blank line is needed."""
    tree = ast.parse(source)
    lines = source.splitlines()
    wanted: list[int] = []
    for node in ast.walk(tree):
        for body in bodies(node):
            for current, following in pairwise(body):
                if not isinstance(current, BLOCKS):
                    continue

                end = current.end_lineno or current.lineno
                start = min(
                    [following.lineno]
                    + [d.lineno for d in getattr(following, "decorator_list", [])]
                )
                between = lines[end : start - 1]
                if not any(not line.strip() for line in between):
                    wanted.append(end)

    return sorted(set(wanted))


def main() -> None:
    """Fix each file given."""
    for name in sys.argv[1:]:
        path = Path(name)
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines(keepends=True)
        for end in reversed(insert_after(source)):
            lines.insert(end, "\n")

        fixed = "".join(lines)
        if fixed != source:
            path.write_text(fixed, encoding="utf-8")
            print(f"fixed {name}")


if __name__ == "__main__":
    main()
