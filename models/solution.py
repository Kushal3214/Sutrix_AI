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
    verification_result: Any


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
    roots: tuple[Any, ...] = ()
    secondary_result: int | None = None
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
    polynomial_coefficients: tuple[Any, ...] = ()
    polynomial_derivatives: tuple[tuple[Any, ...], ...] = ()
    repeated_factor: tuple[Any, ...] = ()
    factor_multiplicity: int | None = None
    residual_factor: tuple[Any, ...] = ()
    repeated_factor_display: str = ""
    residual_factor_display: str = ""
    input_expression: str = ""
    s11_parameters: tuple[Any, ...] = ()
    s11_u_values: tuple[str, ...] = ()
    s11_root_values: tuple[complex, ...] = ()
    input_denominator: int | None = None
    applicability: bool = True
    applicability_reason: str = ""
    last_digit_of_denominator: int | None = None
    caramanka: int | None = None
    caramanka_rule: str = ""
    remainder_sequence: tuple[int, ...] = ()
    product_sequence: tuple[int, ...] = ()
    quotient_digit_sequence: tuple[int, ...] = ()
    recurring_decimal: str = ""
    period_length: int = 0