"""Apply S13 to its source-supported reciprocal-equation structure."""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction
from math import isqrt

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class SopantyadvayamantyamApplicabilityError(SolverError):
    """Raised when an equation is outside the supported S13 structure."""


@dataclass(frozen=True)
class LinearFactor:
    """An exact linear factor a*x + b occurring in an S13 denominator."""

    coefficient: int
    constant: int

    def evaluate(self, value: Fraction) -> Fraction:
        return self.coefficient * value + self.constant

    def subtract(self, other: "LinearFactor") -> "LinearFactor":
        return LinearFactor(
            self.coefficient - other.coefficient,
            self.constant - other.constant,
        )

    def display(self) -> str:
        if self.coefficient == 0:
            return str(self.constant)
        coefficient = "" if self.coefficient == 1 else "-" if self.coefficient == -1 else str(self.coefficient)
        if self.constant == 0:
            return f"{coefficient}x"
        sign = "+" if self.constant > 0 else "-"
        return f"{coefficient}x {sign} {abs(self.constant)}"


@dataclass(frozen=True)
class S13Input:
    """The source-supported reciprocal equation and its identified factors."""

    expression: str
    a: LinearFactor
    b: LinearFactor
    c: LinearFactor
    d: LinearFactor


_LINEAR_PATTERN = re.compile(r"^(?P<coefficient>[+-]?(?:\d+)?)x(?P<constant>[+-]\d+)?$")
_QUADRATIC_PATTERN = re.compile(r"^x\^2(?P<linear>[+-]\d+)x(?P<constant>[+-]\d+)$")


def _format_fraction(value: Fraction) -> str:
    return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"


def _normalize_expression(expression: str) -> str:
    return (
        expression.replace("²", "^2")
        .replace("−", "-")
        .replace("–", "-")
        .replace(" ", "")
    )


def _strip_outer_parentheses(value: str) -> str:
    while value.startswith("(") and value.endswith(")"):
        depth = 0
        encloses_all = True
        for index, character in enumerate(value):
            if character == "(":
                depth += 1
            elif character == ")":
                depth -= 1
            if depth == 0 and index != len(value) - 1:
                encloses_all = False
                break
        if depth != 0 or not encloses_all:
            break
        value = value[1:-1]
    return value


def _split_top_level(value: str, separator: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    start = 0
    for index, character in enumerate(value):
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth < 0:
                raise SopantyadvayamantyamApplicabilityError("S13 equation has unmatched parentheses")
        elif character == separator and depth == 0:
            parts.append(value[start:index])
            start = index + 1
    if depth != 0:
        raise SopantyadvayamantyamApplicabilityError("S13 equation has unmatched parentheses")
    parts.append(value[start:])
    return parts


def _parse_linear(value: str) -> LinearFactor:
    value = _strip_outer_parentheses(value)
    match = _LINEAR_PATTERN.fullmatch(value)
    if match is None:
        raise SopantyadvayamantyamApplicabilityError(
            f"S13 requires linear factors in x; {value!r} is not a supported linear factor"
        )
    coefficient_text = match.group("coefficient")
    coefficient = 1 if coefficient_text in ("", "+") else -1 if coefficient_text == "-" else int(coefficient_text)
    constant = int(match.group("constant") or "0")
    if coefficient == 0:
        raise SopantyadvayamantyamApplicabilityError("S13 factors must depend on x")
    return LinearFactor(coefficient, constant)


def _factor_monic_quadratic(value: str) -> tuple[LinearFactor, LinearFactor]:
    value = _strip_outer_parentheses(value)
    match = _QUADRATIC_PATTERN.fullmatch(value)
    if match is None:
        raise SopantyadvayamantyamApplicabilityError(
            "S13 denominators must be products of two linear factors, or monic quadratics "
            "that factor into two integer linear factors"
        )
    linear = int(match.group("linear"))
    constant = int(match.group("constant"))
    discriminant = linear * linear - 4 * constant
    if discriminant < 0 or isqrt(discriminant) ** 2 != discriminant:
        raise SopantyadvayamantyamApplicabilityError(
            "S13 monic quadratic denominators must factor exactly into linear factors"
        )
    root = isqrt(discriminant)
    if (-linear + root) % 2 or (-linear - root) % 2:
        raise SopantyadvayamantyamApplicabilityError(
            "S13 monic quadratic denominators must factor into integer linear factors"
        )
    return LinearFactor(1, (linear + root) // 2), LinearFactor(1, (linear - root) // 2)


def _parse_denominator(value: str) -> tuple[LinearFactor, LinearFactor]:
    value = _strip_outer_parentheses(value)
    groups = _split_parenthesized_product(value)
    if groups is not None:
        return _parse_linear(groups[0]), _parse_linear(groups[1])
    return _factor_monic_quadratic(value)


def _split_parenthesized_product(value: str) -> tuple[str, str] | None:
    groups: list[str] = []
    index = 0
    while index < len(value):
        if value[index] == "*":
            index += 1
            continue
        if value[index] != "(":
            return None
        depth = 0
        start = index + 1
        while index < len(value):
            if value[index] == "(":
                depth += 1
            elif value[index] == ")":
                depth -= 1
                if depth == 0:
                    groups.append(value[start:index])
                    index += 1
                    break
            index += 1
        else:
            return None
    return (groups[0], groups[1]) if len(groups) == 2 else None


def _parse_reciprocal_term(value: str) -> tuple[LinearFactor, LinearFactor]:
    if not value.startswith("1/"):
        raise SopantyadvayamantyamApplicabilityError(
            "S13 requires reciprocal terms written as 1/(factor product)"
        )
    denominator = value[2:]
    if not _has_complete_outer_parentheses(denominator):
        raise SopantyadvayamantyamApplicabilityError(
            "S13 requires the complete denominator product to be enclosed inside the reciprocal"
        )
    return _parse_denominator(denominator)


def _has_complete_outer_parentheses(value: str) -> bool:
    """Require 1/(...) rather than an ambiguous 1/(...)*(...) expression."""
    if not value.startswith("(") or not value.endswith(")"):
        return False
    depth = 0
    for index, character in enumerate(value):
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth == 0 and index != len(value) - 1:
                return False
            if depth < 0:
                return False
    return depth == 0


def _other_factor(pair: tuple[LinearFactor, LinearFactor], shared: LinearFactor) -> LinearFactor | None:
    if pair[0] == shared and pair[1] != shared:
        return pair[1]
    if pair[1] == shared and pair[0] != shared:
        return pair[0]
    return None


def _has_pair(pair: tuple[LinearFactor, LinearFactor], first: LinearFactor, second: LinearFactor) -> bool:
    return {pair[0], pair[1]} == {first, second} and first != second


def parse_s13_equation(equation: str) -> S13Input:
    """Parse only 1/AB + 1/AC = 1/AD + 1/BC and identify A/B/C/D."""
    if not isinstance(equation, str) or not equation.strip():
        raise InvalidOperandError("S13 input must be a non-empty equation string")
    normalized = _normalize_expression(equation)
    sides = _split_top_level(normalized, "=")
    if len(sides) != 2:
        raise SopantyadvayamantyamApplicabilityError("S13 requires exactly one equality sign")
    left_terms = _split_top_level(sides[0], "+")
    right_terms = _split_top_level(sides[1], "+")
    if len(left_terms) != 2 or len(right_terms) != 2 or any(not term for term in (*left_terms, *right_terms)):
        raise SopantyadvayamantyamApplicabilityError(
            "S13 requires exactly two reciprocal terms on each side"
        )
    ab, ac = (_parse_reciprocal_term(term) for term in left_terms)
    ad, bc = (_parse_reciprocal_term(term) for term in right_terms)
    common = set(ab).intersection(ac)
    if len(common) != 1:
        raise SopantyadvayamantyamApplicabilityError(
            "S13 requires the left denominators to be AB and AC with one common factor A"
        )
    a = common.pop()
    b = _other_factor(ab, a)
    c = _other_factor(ac, a)
    if b is None or c is None:
        raise SopantyadvayamantyamApplicabilityError(
            "S13 requires four distinct factors A, B, C and D"
        )
    d_candidates = [factor for factor in ad if factor != a]
    if len(d_candidates) != 1:
        raise SopantyadvayamantyamApplicabilityError(
            "S13 requires the first right denominator to have the exact form AD"
        )
    d = d_candidates[0]
    if len({a, b, c, d}) != 4:
        raise SopantyadvayamantyamApplicabilityError(
            "S13 requires four distinct linear factors A, B, C and D"
        )
    if not _has_pair(ad, a, d) or not _has_pair(bc, b, c):
        raise SopantyadvayamantyamApplicabilityError(
            "S13 requires the denominator arrangement 1/AB + 1/AC = 1/AD + 1/BC"
        )
    step_one = b.subtract(a)
    if step_one == LinearFactor(0, 0) or c.subtract(b) != step_one or d.subtract(c) != step_one:
        raise SopantyadvayamantyamApplicabilityError(
            "S13 requires A, B, C and D to form a non-constant arithmetic progression"
        )
    return S13Input(equation.strip(), a, b, c, d)


class SopantyadvayamantyamSolver:
    """Solve the source-supported S13 reciprocal-equation class only."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "sopantyadvayamantyam_reciprocal_equation":
            raise SolverError(
                "SopantyadvayamantyamSolver requires a sopantyadvayamantyam_reciprocal_equation interpretation"
            )

    def solve(self, equation: str) -> Solution:
        parsed = parse_s13_equation(equation)
        rule_coefficient = parsed.d.coefficient + 2 * parsed.c.coefficient
        rule_constant = parsed.d.constant + 2 * parsed.c.constant
        if rule_coefficient == 0:
            raise SopantyadvayamantyamApplicabilityError(
                "S13 rule D + 2C does not produce a solvable linear equation"
            )
        result = Fraction(-rule_constant, rule_coefficient)
        factors = (parsed.a, parsed.b, parsed.c, parsed.d)
        values = tuple(factor.evaluate(result) for factor in factors)
        if any(value == 0 for value in values):
            raise SopantyadvayamantyamApplicabilityError(
                "S13 candidate solution makes an original denominator zero"
            )
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="sopantyadvayamantyam_reciprocal_equation",
            operand_a=0,
            operand_b=0,
            base=0,
            deviation_a=0,
            deviation_b=0,
            case="reciprocal_terms_in_arithmetic_progression",
            left_component=0,
            right_component=0,
            right_component_display="",
            normalization={
                "A": parsed.a.display(), "B": parsed.b.display(),
                "C": parsed.c.display(), "D": parsed.d.display(),
                "common_difference": parsed.b.subtract(parsed.a).display(),
            },
            result=result,
            steps=self._build_steps(parsed, rule_coefficient, rule_constant, result),
            verification=Verification(False, "", ()),
            input_expression=parsed.expression,
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError("S13 Sopantyadvayamantyam result failed independent verification")
        return Solution(**{**solution.__dict__, "verification": verification})

    @staticmethod
    def verify(solution: Solution) -> Verification:
        parsed = parse_s13_equation(solution.input_expression)
        value = Fraction(solution.result)
        a, b, c, d = (factor.evaluate(value) for factor in (parsed.a, parsed.b, parsed.c, parsed.d))
        if any(component == 0 for component in (a, b, c, d)):
            return Verification(False, "candidate makes an original denominator zero", {})
        left = Fraction(1, a * b) + Fraction(1, a * c)
        right = Fraction(1, a * d) + Fraction(1, b * c)
        return Verification(
            verified=left == right,
            verification_expression=f"substitute x = {_format_fraction(value)} into the original reciprocal equation",
            verification_result={"left_side": left, "right_side": right, "denominator_values": (a, b, c, d)},
        )

    @staticmethod
    def _build_steps(parsed: S13Input, coefficient: int, constant: int, result: Fraction) -> tuple[CalculationStep, ...]:
        factor_text = "; ".join(
            f"{name} = {factor.display()}"
            for name, factor in zip(("A", "B", "C", "D"), (parsed.a, parsed.b, parsed.c, parsed.d))
        )
        difference = parsed.b.subtract(parsed.a).display()
        rule_expression = f"({parsed.d.display()}) + 2({parsed.c.display()}) = {coefficient}x {constant:+d} = 0"
        return (
            CalculationStep(1, "Original equation", "s13_original_equation", parsed.expression, parsed.expression, parsed.expression, {}),
            CalculationStep(2, "Identify A, B, C and D", "s13_identify_factors", factor_text, factor_text, (parsed.a, parsed.b, parsed.c, parsed.d), {}),
            CalculationStep(3, "Verify arithmetic progression", "s13_verify_progression", f"B - A = C - B = D - C = {difference}", f"common difference = {difference}", difference, {}),
            CalculationStep(4, "Identify last and penultimate terms", "s13_identify_last_terms", f"L = D = {parsed.d.display()}; P = C = {parsed.c.display()}", "L = D; P = C", (parsed.d, parsed.c), {}),
            CalculationStep(5, "Apply Sopantyadvayamantyam", "s13_apply_rule", "L + 2P = 0", "D + 2C = 0", None, {}),
            CalculationStep(6, "Substitute D and C", "s13_substitute_terms", rule_expression, f"{coefficient}x {constant:+d} = 0", (coefficient, constant), {}),
            CalculationStep(7, "Solve the linear equation", "s13_solve_linear", f"x = {_format_fraction(result)}", _format_fraction(result), result, {}),
            CalculationStep(8, "Independent verification", "s13_verification", "Substitute x into the original reciprocal equation", "verified", True, {}),
        )
