"""CP cost formulas, as written in the race skill-cost tables.

Each table cell is one of a small set of forms. They are stored in data files as the
original text (e.g. `"9 x (l + 1)"`) and parsed into typed formula objects on load,
so the data stays readable and diffable.

Every formula gives the cost of buying **one step** (one level) of a skill. Adding up
a chain of levels, multi-class averaging and guild reductions are the cost engine's job.
"""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, PlainSerializer


class FormulaKind(StrEnum):
    """The form of a cost-table cell. Each value names one formula class."""

    FLAT = "flat"
    FREE = "free"
    PER_LEVEL = "per_level"
    PLUS_LEVEL = "plus_level"
    TIMES_LEVEL_PLUS = "times_level_plus"
    PRINCIPLES_TIMES_PLUS_LEVEL = "principles_times_plus_level"
    AS_SKILL = "as_skill"
    VARIABLE = "variable"
    NOT_AVAILABLE = "not_available"


class _FormulaBase(BaseModel):
    model_config = ConfigDict(frozen=True)

    def step_cost(self, level: int = 0, principles: int | None = None) -> int:
        """Cost in CP of buying the given level of a skill priced by this formula."""
        raise NotImplementedError(f"{type(self).__name__} has no direct cost")


class Flat(_FormulaBase):
    """A fixed cost, e.g. `9`."""

    kind: Literal[FormulaKind.FLAT] = FormulaKind.FLAT
    cost: int

    def step_cost(self, level: int = 0, principles: int | None = None) -> int:
        return self.cost

    def __str__(self) -> str:
        return str(self.cost)


class Free(_FormulaBase):
    """`free`: costs nothing."""

    kind: Literal[FormulaKind.FREE] = FormulaKind.FREE

    def step_cost(self, level: int = 0, principles: int | None = None) -> int:
        return 0

    def __str__(self) -> str:
        return "free"


class PerLevel(_FormulaBase):
    """`n x level`: level L costs n * L (Dexterity, Toughness, Adepts …)."""

    kind: Literal[FormulaKind.PER_LEVEL] = FormulaKind.PER_LEVEL
    n: int

    def step_cost(self, level: int = 0, principles: int | None = None) -> int:
        return self.n * level

    def __str__(self) -> str:
        return f"{self.n} x level"


class PlusLevel(_FormulaBase):
    """`n + l`: level L costs n + L (Create Talisman, Enchant Item …)."""

    kind: Literal[FormulaKind.PLUS_LEVEL] = FormulaKind.PLUS_LEVEL
    n: int

    def step_cost(self, level: int = 0, principles: int | None = None) -> int:
        return self.n + level

    def __str__(self) -> str:
        return f"{self.n} + l"


class TimesLevelPlus(_FormulaBase):
    """`n x (l + k)`: level L costs n * (L + k).

    Used by Learn Spell, Learn Miracle and Create Trap.
    """

    kind: Literal[FormulaKind.TIMES_LEVEL_PLUS] = FormulaKind.TIMES_LEVEL_PLUS
    n: int
    k: int = 1

    def step_cost(self, level: int = 0, principles: int | None = None) -> int:
        return self.n * (level + self.k)

    def __str__(self) -> str:
        return f"{self.n} x (l + {self.k})"


class PrinciplesTimesPlusLevel(_FormulaBase):
    """`p x (n + l)`: p principles times (n + L).

    Used by Consecrate Item and Religious Ceremony.
    """

    kind: Literal[FormulaKind.PRINCIPLES_TIMES_PLUS_LEVEL] = (
        FormulaKind.PRINCIPLES_TIMES_PLUS_LEVEL
    )
    n: int

    def step_cost(self, level: int = 0, principles: int | None = None) -> int:
        if principles is None:
            raise ValueError("this formula needs the number of principles (p)")

        return principles * (self.n + level)

    def __str__(self) -> str:
        return f"p x ({self.n} + l)"


class AsSkill(_FormulaBase):
    """`As <skill>`: costs the same as another skill (e.g. As Weapon Specialisation).

    The cost engine resolves the reference.
    """

    kind: Literal[FormulaKind.AS_SKILL] = FormulaKind.AS_SKILL
    skill: str

    def __str__(self) -> str:
        return f"As {self.skill}"


class Variable(_FormulaBase):
    """`Variable`: depends on other purchases (e.g. Multicast); engine-resolved."""

    kind: Literal[FormulaKind.VARIABLE] = FormulaKind.VARIABLE

    def __str__(self) -> str:
        return "Variable"


class NotAvailable(_FormulaBase):
    """`-`: this class cannot learn the skill."""

    kind: Literal[FormulaKind.NOT_AVAILABLE] = FormulaKind.NOT_AVAILABLE

    def __str__(self) -> str:
        return "-"


CostFormula = (
    Flat
    | Free
    | PerLevel
    | PlusLevel
    | TimesLevelPlus
    | PrinciplesTimesPlusLevel
    | AsSkill
    | Variable
    | NotAvailable
)

_PATTERNS: list[tuple[re.Pattern[str], type[_FormulaBase]]] = [
    (re.compile(r"(?P<cost>\d+)"), Flat),
    (re.compile(r"free", re.IGNORECASE), Free),
    (re.compile(r"(?P<n>\d+)\s*x\s*level", re.IGNORECASE), PerLevel),
    (re.compile(r"(?P<n>\d+)\s*\+\s*l"), PlusLevel),
    (re.compile(r"(?P<n>\d+)\s*x\s*\(\s*l\s*\+\s*(?P<k>\d+)\s*\)"), TimesLevelPlus),
    (re.compile(r"p\s*x\s*\(\s*(?P<n>\d+)\s*\+\s*l\s*\)"), PrinciplesTimesPlusLevel),
    (re.compile(r"As\s+(?P<skill>.+)", re.IGNORECASE), AsSkill),
    (re.compile(r"Variable", re.IGNORECASE), Variable),
    (re.compile(r"[-\u2013\u2014]"), NotAvailable),  # site uses en/em dashes,
]


def parse_formula(value: object) -> CostFormula:
    """Parse a cost-table cell (or pass through an already-parsed formula)."""
    if isinstance(value, _FormulaBase):
        return value  # type: ignore[return-value]

    # bool is a subclass of int; a YAML slip like "cost: yes" must not read as 1.
    if isinstance(value, bool):
        raise ValueError(f"cannot parse cost formula from {value!r}")

    if isinstance(value, int):
        return Flat(cost=value)

    if not isinstance(value, str):
        raise ValueError(f"cannot parse cost formula from {value!r}")

    text = " ".join(value.split())
    for pattern, cls in _PATTERNS:
        match = pattern.fullmatch(text)
        if match:
            fields = {
                k: (int(v) if v.isdigit() else v) for k, v in match.groupdict().items()
            }
            return cls(**fields)  # type: ignore[return-value]

    raise ValueError(f"unrecognised cost formula {value!r}")


def _serialise(formula: CostFormula) -> str | int:
    """A formula as data-file text (a flat cost as a number)."""
    return formula.cost if isinstance(formula, Flat) else str(formula)


Formula = Annotated[
    CostFormula,
    BeforeValidator(parse_formula),
    PlainSerializer(_serialise),
]
"""A cost formula field: written as table text in data files, typed in Python."""
