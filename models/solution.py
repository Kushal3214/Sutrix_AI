"""Structured models for solver calculations and verification."""

from dataclasses import dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class CalculationStep:
    """One explicit stage in a solver calculation trace."""

    number: int
    name: str
    operation: str
    expression: str
    display: str
    computed_value: Any
    details: Mapping[str, Any]


@dataclass(frozen=True)
class Verification:
    """Independent conventional verification of a calculated solution."""

    verified: bool
    verification_expression: str
    verification_result: int


@dataclass(frozen=True)
class Solution:
    """A complete sutra calculation and its structured trace."""

    sutra_id: str
    operation: str
    operand_a: int
    operand_b: int
    base: int
    deviation_a: int
    deviation_b: int
    case: str
    left_component: int
    right_component: int
    right_component_display: str
    normalization: Mapping[str, Any]
    result: int
    steps: tuple[CalculationStep, ...]
    verification: Verification
    aligned_operands: tuple[str, str] = ()
    positional_products: tuple[Mapping[str, Any], ...] = ()
    positional_sums: tuple[int, ...] = ()
    carries: tuple[int, ...] = ()
    output_digits: tuple[int, ...] = ()
    quotient: int | None = None
    remainder: int | None = None
    transformed_divisor_coefficients: tuple[int, ...] = ()
    successive_quotient_calculations: tuple[Mapping[str, Any], ...] = ()
    intermediate_values: tuple[int, ...] = ()
    corrections: tuple[Mapping[str, Any], ...] = ()