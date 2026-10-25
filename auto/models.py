"""Data models for the Auto Solver: detect -> assess -> solve.

The three stages are deliberately separate:

1. Detection  (`detector.py`)  recognises the *syntactic shape* of a problem.
   It knows nothing about sutras, so recognising "a multiplication" never
   qualifies any sutra.
2. Assessment (`adapters.py`)  asks, per sutra, whether that sutra's own
   applicability conditions AND its solver's input requirements are met.
3. Solving    (page layer)     explains the solution of a sutra that passed
   stage 2, using the existing solver/explanation pipeline unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Mapping

from models import Solution


class PatternKind(str, Enum):
    """Syntactic problem shapes. Phase 1 covers the arithmetic shapes."""

    MULTIPLICATION = "multiplication"
    SQUARE = "square"
    CUBE = "cube"
    DIVISION = "division"
    UNIT_FRACTION = "unit_fraction"
    # Phase 2: algebraic shapes (syntax only, like the arithmetic ones).
    LINEAR_FACTOR_EQUATION = "linear_factor_equation"  # A(x + p) = B(x + q)
    LINEAR_SYSTEM = "linear_system"  # two linear equations in x and y
    POLYNOMIAL_EQUATION = "polynomial_equation"  # P(x) = number
    POLYNOMIAL_EXPRESSION = "polynomial_expression"  # P(x) alone
    FACTORED_PRODUCT = "factored_product"  # (x + a)(x + b)...
    FACTORIZATION_CLAIM = "factorization_claim"  # (x + a)(x + b) = P(x)
    POLYNOMIAL_DIVISION = "polynomial_division"  # P(x) / (x + c)
    FOURTH_POWER_EQUATION = "fourth_power_equation"  # (x+a)^4 + (x+b)^4 = p
    RECIPROCAL_EQUATION = "reciprocal_equation"  # 1/AB + 1/AC = 1/AD + 1/BC


@dataclass(frozen=True)
class Pattern:
    """One recognised reading of the user's text (no sutra implied)."""

    kind: PatternKind
    operands: tuple[Any, ...]
    description: str
    texts: tuple[str, ...] = ()  # raw expression text for string-input sutras


@dataclass(frozen=True)
class DetectionResult:
    """Everything stage 1 learned about the text."""

    text: str
    patterns: tuple[Pattern, ...] = ()
    notes: tuple[str, ...] = ()
    unsupported: tuple[str, ...] = ()


class Status(str, Enum):
    APPLICABLE = "applicable"
    NOT_APPLICABLE = "not_applicable"
    OUTSIDE_AUTO_LIMITS = "outside_auto_limits"
    ERROR = "error"


@dataclass(frozen=True)
class SolverRequest:
    """The exact existing-solver call an adapter would make."""

    method: str
    args: tuple[Any, ...]
    inputs: tuple[Any, Any]
    operation: str = ""  # names the procedure when one sutra has several (S16)


@dataclass(frozen=True)
class Assessment:
    """Stage-2 verdict for one sutra on one detected pattern."""

    sutra_id: str
    pattern: Pattern
    status: Status
    reason: str
    request: SolverRequest | None = None
    solution: Solution | None = None

    @property
    def applicable(self) -> bool:
        return self.status is Status.APPLICABLE


@dataclass(frozen=True)
class AutoContext:
    """Existing app functionality injected by the page (avoids importing main)."""

    check_applicability: Callable[..., tuple[bool, str, str | None]]
    build_pipeline: Callable[[str], tuple]


@dataclass(frozen=True)
class AnalysisResult:
    """Detection plus per-sutra assessments, with no forced recommendation."""

    detection: DetectionResult
    assessments: tuple[Assessment, ...] = ()
    applicable: tuple[Assessment, ...] = ()
    rejected: tuple[Assessment, ...] = ()
    ambiguous: bool = False
    recommended: Assessment | None = None
    readings: tuple[Pattern, ...] = field(default=())
