"""Solve the source-supported symmetric biquadratic form for S11."""

from __future__ import annotations

import cmath
import re
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite, isqrt
from typing import Any

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class VyastiSamastiApplicabilityError(SolverError):
    """Raised when an equation is outside S11's narrow symmetric form."""


@dataclass(frozen=True)
class S11Root:
    """An exact-display root with a numeric value for independent verification."""

    expression: str
    numeric_value: complex

    def __str__(self) -> str:
        return self.expression


@dataclass(frozen=True)
class S11Input:
    """Parsed parameters for (x + m + n)^4 + (x + m - n)^4 = p."""

    expression: str
    m: Fraction
    n: Fraction
    p: Fraction


@dataclass(frozen=True)
class _ExactValue:
    text: str
    numeric_value: complex
    rational: Fraction | None = None


_UNSIGNED_NUMBER = r"(?:\d+(?:/\d+)?|\d*\.\d+)"
_NUMBER = rf"[+-]?{_UNSIGNED_NUMBER}"
_EQUATION_PATTERN = re.compile(
    rf"^\s*\(\s*x\s*(?P<first>[+-]\s*{_UNSIGNED_NUMBER})?\s*\)\s*\^\s*4"
    rf"\s*\+\s*\(\s*x\s*(?P<second>[+-]\s*{_UNSIGNED_NUMBER})?\s*\)\s*\^\s*4"
    rf"\s*=\s*(?P<p>{_NUMBER})\s*$"
)


def _format_fraction(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def _parse_number(value: str) -> Fraction:
    return Fraction(value.replace(" ", ""))


def parse_s11_equation(equation: str) -> S11Input:
    """Parse exactly the supported two-symmetric-fourth-power structure."""
    if not isinstance(equation, str) or not equation.strip():
        raise InvalidOperandError("S11 input must be a non-empty equation string")
    match = _EQUATION_PATTERN.fullmatch(equation)
    if match is None:
        raise VyastiSamastiApplicabilityError(
            "S11 Vyaṣṭi-Samaṣṭi requires exactly two fourth-power binomials "
            "of the form (x + m + n)^4 + (x + m - n)^4 = p."
        )
    first = _parse_number(match.group("first") or "+0")
    second = _parse_number(match.group("second") or "+0")
    return S11Input(
        expression=equation.strip(),
        m=(first + second) / 2,
        n=(first - second) / 2,
        p=_parse_number(match.group("p")),
    )


def _numeric(value: Fraction) -> complex:
    return complex(float(value))


def _value_from_fraction(value: Fraction) -> _ExactValue:
    return _ExactValue(_format_fraction(value), _numeric(value), value)


def _sqrt_value(value: _ExactValue) -> _ExactValue:
    if value.rational is not None and value.rational >= 0:
        numerator_root = isqrt(value.rational.numerator)
        denominator_root = isqrt(value.rational.denominator)
        if (
            numerator_root * numerator_root == value.rational.numerator
            and denominator_root * denominator_root == value.rational.denominator
        ):
            return _value_from_fraction(Fraction(numerator_root, denominator_root))
    return _ExactValue(
        f"sqrt({value.text})",
        cmath.sqrt(value.numeric_value),
    )


def _negate(value: _ExactValue) -> _ExactValue:
    if value.rational is not None:
        return _value_from_fraction(-value.rational)
    text = value.text[1:] if value.text.startswith("-") else f"-{value.text}"
    return _ExactValue(text, -value.numeric_value)


def _add(left: _ExactValue, right: _ExactValue) -> _ExactValue:
    if left.rational is not None and right.rational is not None:
        return _value_from_fraction(left.rational + right.rational)
    return _ExactValue(
        f"({left.text} + {right.text})",
        left.numeric_value + right.numeric_value,
    )


def _subtract(left: _ExactValue, right: _ExactValue) -> _ExactValue:
    if left.rational is not None and right.rational is not None:
        return _value_from_fraction(left.rational - right.rational)
    return _ExactValue(
        f"({left.text} - {right.text})",
        left.numeric_value - right.numeric_value,
    )


def _divide_by_two(value: _ExactValue) -> _ExactValue:
    if value.rational is not None:
        return _value_from_fraction(value.rational / 2)
    return _ExactValue(f"({value.text})/2", value.numeric_value / 2)


def _root_from_centered(
    centered: _ExactValue, m: Fraction, positive: bool
) -> Fraction | S11Root:
    value = centered if positive else _negate(centered)
    middle = _format_fraction(m)
    if value.rational is not None:
        return value.rational - m
    if m == 0:
        expression = value.text
    elif value.text.startswith("-"):
        expression = f"-{middle} - {value.text[1:]}"
    else:
        expression = f"-{middle} + {value.text}"
    return S11Root(expression, value.numeric_value - _numeric(m))


def _root_numeric(root: Any) -> complex:
    if isinstance(root, S11Root):
        return root.numeric_value
    if isinstance(root, Fraction):
        return _numeric(root)
    return complex(root)


class VyastiSamastiSolver:
    """Apply S11 to one narrowly supported symmetric biquadratic equation."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "symmetric_biquadratic":
            raise SolverError(
                "VyastiSamastiSolver requires a symmetric_biquadratic interpretation"
            )

    def solve(self, equation: str) -> Solution:
        parsed = parse_s11_equation(equation)
        m, n, p = parsed.m, parsed.n, parsed.p
        n_squared = n * n
        constant = n_squared * n_squared - p / 2
        discriminant = 32 * n_squared * n_squared + 2 * p
        discriminant_value = _value_from_fraction(discriminant)
        discriminant_root = _sqrt_value(discriminant_value)
        coefficient = _value_from_fraction(-6 * n_squared)
        u_values = (
            _divide_by_two(_add(coefficient, discriminant_root)),
            _divide_by_two(_subtract(coefficient, discriminant_root)),
        )
        centered_values = tuple(_sqrt_value(value) for value in u_values)
        roots = tuple(
            root
            for centered in centered_values
            for root in (
                _root_from_centered(centered, m, True),
                _root_from_centered(centered, m, False),
            )
        )
        steps = self._build_steps(
            parsed, n_squared, constant, discriminant, u_values, centered_values, roots
        )
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="symmetric_biquadratic",
            operand_a=0,
            operand_b=0,
            base=0,
            deviation_a=0,
            deviation_b=0,
            case="symmetric_fourth_power_binomials",
            left_component=0,
            right_component=0,
            right_component_display="",
            normalization={
                "m": m,
                "n": n,
                "p": p,
                "discriminant": discriminant,
                "constant": constant,
            },
            result=0,
            roots=roots,
            steps=steps,
            verification=Verification(False, "", ()),
            input_expression=parsed.expression,
            s11_parameters=(m, n, p),
            s11_u_values=tuple(value.text for value in u_values),
            s11_root_values=tuple(_root_numeric(root) for root in roots),
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError(
                "Vyaṣṭi-Samaṣṭi roots failed independent substitution verification"
            )
        return Solution(**{**solution.__dict__, "verification": verification})

    def verify(self, solution: Solution) -> Verification:
        """Check each approximate root with a scale-aware residual."""
        m, n, p = solution.s11_parameters
        values = []
        verified = True
        for root in solution.roots:
            x_value = _root_numeric(root)
            centered = x_value + _numeric(m)
            first_term = (centered + _numeric(n)) ** 4
            second_term = (centered - _numeric(n)) ** 4
            target = _numeric(p)
            calculated = first_term + second_term
            values.append(calculated)
            residual = calculated - target
            finite = all(
                isfinite(component)
                for value in (first_term, second_term, target, residual)
                for component in (value.real, value.imag)
            )
            scale = max(1.0, abs(first_term), abs(second_term), abs(target))
            if not finite or not isfinite(scale) or abs(residual) > 1e-8 * scale:
                verified = False
        return Verification(
            verified=verified and bool(solution.roots),
            verification_expression=f"substitute each root into {solution.input_expression}",
            verification_result=tuple(values),
        )

    @staticmethod
    def _build_steps(
        parsed: S11Input,
        n_squared: Fraction,
        constant: Fraction,
        discriminant: Fraction,
        u_values: tuple[_ExactValue, _ExactValue],
        centered_values: tuple[_ExactValue, _ExactValue],
        roots: tuple[Fraction | S11Root, ...],
    ) -> tuple[CalculationStep, ...]:
        m, n, p = parsed.m, parsed.n, parsed.p
        centered = f"a = x + {_format_fraction(m)}"
        u_equation = (
            f"u^2 + 6({_format_fraction(n)})^2u + "
            f"({_format_fraction(n)})^4 - {_format_fraction(p)}/2 = 0"
        )
        return (
            CalculationStep(1, "Identify equation", "identify_equation", parsed.expression, parsed.expression, parsed.expression, {"m": m, "n": n, "p": p}),
            CalculationStep(2, "Identify middle binomial", "identify_middle_binomial", f"{centered}; offsets = ±{_format_fraction(n)}", centered, m, {"m": m, "n": n}),
            CalculationStep(3, "Center the equation", "center_equation", f"(a + {_format_fraction(n)})^4 + (a - {_format_fraction(n)})^4 = {_format_fraction(p)}", f"a = x + {_format_fraction(m)}", (m, n, p), {}),
            CalculationStep(4, "Cancel odd powers", "symmetric_expansion", f"2a^4 + 12a^2({_format_fraction(n)})^2 + 2({_format_fraction(n)})^4 = {_format_fraction(p)}", "odd powers cancel", n_squared, {"n_squared": n_squared}),
            CalculationStep(5, "Form quadratic in a²", "quadratic_in_a_squared", f"a^4 + 6({_format_fraction(n)})^2a^2 + ({_format_fraction(n)}^4 - {_format_fraction(p)}/2) = 0", u_equation, constant, {"constant": constant}),
            CalculationStep(6, "Solve for a²", "solve_quadratic_in_a_squared", f"u = a² = {u_values[0].text} or {u_values[1].text}", tuple(value.text for value in u_values), discriminant, {"discriminant": discriminant}),
            CalculationStep(7, "Recover centered values", "recover_centered_values", f"a = ±sqrt(u): {centered_values[0].text}, {centered_values[1].text}", tuple(value.text for value in centered_values), tuple(value.text for value in centered_values), {}),
            CalculationStep(8, "Convert roots", "convert_roots", f"x = a - {_format_fraction(m)}", tuple(str(root) for root in roots), roots, {"m": m}),
            CalculationStep(9, "Independent verification", "s11_verification", f"Substitute roots into {parsed.expression}", "verified", roots, {}),
        )