"""The register of the rules pages' worked examples (`rules/examples.yaml`): every
example on the current pages has an entry, each named test exists, and
`EXAMPLES.md` is generated from it."""

import ast
from pathlib import Path

import pytest

from tl_character_creator.extract.examples import (
    MARKDOWN,
    ExampleStatus,
    RegisterEntry,
    RuleExample,
    compare,
    markdown,
    read_register,
    rule_examples,
)

ROOT = Path(__file__).parents[2]
"""The repository."""


@pytest.fixture(scope="module")
def examples() -> list[RuleExample]:
    """The examples on the current pages."""
    return rule_examples()


@pytest.fixture(scope="module")
def register() -> list[RegisterEntry]:
    """The register's entries."""
    return read_register()


def test_every_example_has_an_entry(
    examples: list[RuleExample], register: list[RegisterEntry]
) -> None:
    """No example is new or reworded since its entry was written, and no entry's
    example is gone (`python -m tl_character_creator.extract.examples` lists them
    after a new snapshot)."""
    new, changed, gone = compare(examples, register)
    assert [e.text[:60] for e in new] == []
    assert [e.quote for e, _ in changed] == []
    assert gone == []


def test_each_named_test_exists(register: list[RegisterEntry]) -> None:
    """Each entry's test is a test function in that file; a tested or partly tested
    example names one."""
    found: dict[str, set[str]] = {}
    for entry in register:
        if entry.status in (ExampleStatus.TESTED, ExampleStatus.PARTIAL):
            assert entry.tests, f"{entry.page}: {entry.quote!r} names no test"

        for test in entry.tests:
            path, _, name = test.partition("::")
            if path not in found:
                tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
                found[path] = {
                    n.name for n in tree.body if isinstance(n, ast.FunctionDef)
                }

            assert name in found[path], test


def test_the_document_is_generated(
    examples: list[RuleExample], register: list[RegisterEntry]
) -> None:
    """`EXAMPLES.md` is what the register gives (edit `examples.yaml`, then run the
    tool)."""
    assert markdown(examples, register) == MARKDOWN.read_text(encoding="utf-8")


def test_new_reworded_and_gone_examples_are_found(
    examples: list[RuleExample], register: list[RegisterEntry]
) -> None:
    """An example with no entry is new, one whose text no longer matches its
    entry's fingerprint is changed, and an entry with no example is gone."""
    first, second, *rest = register
    reworded = second.model_copy(update={"digest": "0000000000"})
    stray = first.model_copy(update={"quote": "No such example"})
    new, changed, gone = compare(examples, [reworded, stray, *rest])
    assert [e.text[: len(first.quote)] for e in new] == [first.quote]
    assert [e.quote for e, _ in changed] == [second.quote]
    assert gone == [f"{first.page}: 'No such example' (gone)"]
