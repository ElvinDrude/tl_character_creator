"""Compare a character sheet's recorded costs with the cost engine's prices."""

from __future__ import annotations

from collections.abc import Callable
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from ..engine import CostEngine, NotPurchasableError, Purchase
from ..rules.dataset import DataSet
from .sheet import (
    Line,
    Sheet,
    SheetError,
    casting_purchase,
    companion_price,
    load_sheet,
    skill_purchases,
)


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Status(StrEnum):
    """How a line compares."""

    MATCH = "match"
    MISMATCH = "mismatch"
    EXPLAINED = "explained"
    """Differs, for the reason given on the line (`differs:`)."""
    UNKNOWN_COST = "unknown_cost"
    """Nothing recorded on the sheet to compare with."""
    FREE = "free"
    """Granted for nothing; not priced."""
    ERROR = "error"
    """The line couldn't be read or priced."""


class LineResult(_Model):
    """One line's comparison."""

    section: str
    """"skills", or the casting list's name."""
    line: Line
    status: Status
    price: int | None = None
    """The engine's price (the total for a range)."""
    message: str | None = None


class SheetReport(_Model):
    """A whole sheet's comparison."""

    name: str
    lines: list[LineResult] = Field(default_factory=list[LineResult])
    recorded_total: int = 0
    engine_total: int = 0

    def of(self, status: Status) -> list[LineResult]:
        """The lines with one status."""
        return [r for r in self.lines if r.status is status]


def check_sheet(sheet: Sheet, engine: CostEngine, dataset: DataSet) -> SheetReport:
    """Price every line of a sheet and compare it with the recorded cost."""
    context = sheet.context()
    race = dataset.race(sheet.race)
    results: list[LineResult] = []

    def total(purchases: list[Purchase]) -> int:
        """The engine's price for a line's purchases together."""
        return sum(engine.price(p, context).cost for p in purchases)

    def compare(section: str, line: Line, price: int) -> None:
        """Record how a line's recorded cost compares with the app's price."""
        if line.free:
            status = Status.FREE
        elif line.cost is None:
            status = Status.UNKNOWN_COST
        elif price != line.cost:
            status = Status.EXPLAINED if line.differs else Status.MISMATCH
        elif line.differs:
            results.append(
                LineResult(
                    section=section,
                    line=line,
                    status=Status.ERROR,
                    price=price,
                    message="marked as differing, but the app now agrees",
                )
            )
            return
        else:
            status = Status.MATCH

        results.append(
            LineResult(section=section, line=line, status=status, price=price)
        )

    def attempt(section: str, line: Line, price: Callable[[], int]) -> None:
        """Price a line and compare it, recording an error if it can't be read or
        priced."""
        try:
            compare(section, line, price())
        except (SheetError, NotPurchasableError, KeyError, ValueError) as error:
            message = error.args[0] if error.args else str(error)
            results.append(
                LineResult(
                    section=section, line=line, status=Status.ERROR, message=message
                )
            )

    for line in sheet.skills:
        attempt(
            "skills",
            line,
            lambda line=line: total(skill_purchases(line.text, sheet, race)),
        )

    for lists in (sheet.spells, sheet.miracles):
        for list_name, lines in lists.items():
            for line in lines:
                attempt(
                    list_name,
                    line,
                    lambda line=line, list_name=list_name: total(
                        [casting_purchase(list_name, line.text, dataset)]
                    ),
                )

    for line in sheet.companion:
        attempt(
            "companion",
            line,
            lambda line=line: companion_price(line.text, sheet, dataset),
        )

    priced = [
        r
        for r in results
        if r.status in (Status.MATCH, Status.MISMATCH, Status.EXPLAINED)
    ]
    return SheetReport(
        name=sheet.name,
        lines=results,
        recorded_total=sum(r.line.cost or 0 for r in priced),
        engine_total=sum(r.price or 0 for r in priced),
    )


def check_files(
    paths: list[Path], engine: CostEngine, dataset: DataSet
) -> list[SheetReport]:
    """Check several sheet files."""
    return [check_sheet(load_sheet(p), engine, dataset) for p in paths]


def format_report(report: SheetReport, *, verbose: bool = False) -> str:
    """A readable summary: mismatches and errors (and matches, if verbose)."""
    counts = {s: len(report.of(s)) for s in Status}
    out = [
        f"## {report.name}",
        ", ".join(f"{n} {s.value}" for s, n in counts.items() if n),
        f"recorded {report.recorded_total} CP, engine {report.engine_total} CP "
        "(lines with a recorded cost)",
    ]
    for result in report.lines:
        if result.status is Status.MATCH and not verbose:
            continue

        if result.status in (Status.FREE, Status.UNKNOWN_COST) and not verbose:
            continue

        where = f"[{result.section}] {result.line.text}"
        if result.status is Status.ERROR:
            out.append(f"- ERROR {where}: {result.message}")
        else:
            out.append(
                f"- {result.status.value} {where}: sheet {result.line.cost}, "
                f"engine {result.price}"
                + (f" ({result.line.differs})" if result.line.differs else "")
                + (f" ({result.line.note})" if result.line.note else "")
            )

    return "\n".join(out)
