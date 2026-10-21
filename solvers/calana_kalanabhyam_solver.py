"""Detect repeated linear factors by successive differentiation for S10."""

from fractions import Fraction
from math import isqrt
from typing import Iterable

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class CalanaKalanabhyamApplicabilityError(SolverError):
    """Raised when the S10 repeated-factor procedure cannot be established."""


class CalanaKalanabhyamSolver:
    """Apply the approved cubic successive-differentiation procedure."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "successive_differentiation_repeated_factor_detection":
            raise SolverError(
                "CalanaKalanabhyamSolver requires a successive-differentiation interpretation"
            )

    def solve(
        self,
        coefficient_a: int,
        coefficient_b: int,
        coefficient_c: int,
        constant_d: int,
    ) -> Solution:
        coefficients = (coefficient_a, coefficient_b, coefficient_c, constant_d)
        self._validate_coefficients(coefficients)
        polynomial = tuple(Fraction(value) for value in coefficients)
        first_derivative = _derivative(polynomial)
        candidate_roots = self._candidate_roots(first_derivative)
        repeated_root = next(
            (
                root
                for root in candidate_roots
                if _evaluate(polynomial, root) == 0
                and _evaluate(first_derivative, root) == 0
            ),
            None,
        )
        if repeated_root is None:
            raise CalanaKalanabhyamApplicabilityError(self._not_applicable_message())

        second_derivative = _derivative(first_derivative)
        multiplicity = 2
        if _evaluate(second_derivative, repeated_root) == 0:
            multiplicity = 3
        derivatives = (first_derivative, second_derivative)
        if multiplicity == 3:
            derivatives += (_derivative(second_derivative),)

        repeated_factor = (Fraction(1), -repeated_root)
        residual = polynomial
        for _ in range(multiplicity):
            residual, remainder = _divide_by_linear(residual, repeated_root)
            if remainder != 0:
                raise CalanaKalanabhyamApplicabilityError(self._not_applicable_message())
        reconstructed = _multiply(_power(repeated_factor, multiplicity), residual)
        if reconstructed != polynomial:
            raise VerificationError(
                "Calana-Kalanabhyam repeated-factor reconstruction failed"
            )

        polynomial_display = _format_polynomial(polynomial)
        repeated_display = _format_linear_factor(repeated_root)
        residual_display = _format_polynomial(residual)
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="successive_differentiation_repeated_factor_detection",
            operand_a=coefficient_a,
            operand_b=coefficient_b,
            base=0,
            deviation_a=0,
            deviation_b=0,
            case="repeated_linear_factor",
            left_component=multiplicity,
            right_component=0,
            right_component_display=repeated_display,
            normalization={
                "polynomial": polynomial_display,
                "candidate_roots": candidate_roots,
                "candidate_factor": repeated_factor,
                "multiplicity": multiplicity,
                "residual_factor": residual,
            },
            result=0,
            steps=self._build_steps(
                polynomial,
                first_derivative,
                second_derivative,
                candidate_roots,
                repeated_root,
                multiplicity,
                residual,
                polynomial_display,
                repeated_display,
                residual_display,
            ),
            verification=Verification(False, "", ()),
            polynomial_coefficients=coefficients,
            polynomial_derivatives=tuple(derivatives),
            repeated_factor=tuple(repeated_factor),
            factor_multiplicity=multiplicity,
            residual_factor=tuple(residual),
            repeated_factor_display=repeated_display,
            residual_factor_display=residual_display,
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError(
                "Calana-Kalanabhyam repeated-factor reconstruction failed"
            )
        return Solution(**{**solution.__dict__, "verification": verification})

    def verify(self, solution: Solution) -> Verification:
        """Verify the reported repeated factor and residual by exact multiplication."""
        repeated_factor = tuple(Fraction(value) for value in solution.repeated_factor)
        residual = tuple(Fraction(value) for value in solution.residual_factor)
        multiplicity = solution.factor_multiplicity or 0
        reconstructed = _multiply(_power(repeated_factor, multiplicity), residual)
        original = tuple(Fraction(value) for value in solution.polynomial_coefficients)
        verified = reconstructed == original
        expression = (
            f"{solution.repeated_factor_display}^{multiplicity} * "
            f"{solution.residual_factor_display} = {_format_polynomial(original)}"
        )
        return Verification(verified, expression, _display_coefficients(reconstructed))

    @staticmethod
    def _validate_coefficients(coefficients: tuple[int, ...]) -> None:
        if any(isinstance(value, bool) or not isinstance(value, int) for value in coefficients):
            raise InvalidOperandError(
                "S10 requires four integer coefficients (whole numbers); negative values are allowed."
            )
        if coefficients[0] == 0:
            raise CalanaKalanabhyamApplicabilityError(
                "The leading coefficient a must be non-zero because the input must be a cubic (degree-3) polynomial."
            )

    @staticmethod
    def _candidate_roots(derivative: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
        if len(derivative) != 3 or derivative[0].denominator != 1:
            return ()
        leading, middle, constant = (int(value) for value in derivative)
        discriminant = middle * middle - 4 * leading * constant
        if discriminant < 0:
            return ()
        root = isqrt(discriminant)
        if root * root != discriminant:
            return ()
        denominator = 2 * leading
        return tuple(
            sorted(
                dict.fromkeys(
                    (
                        Fraction(-middle + root, denominator),
                        Fraction(-middle - root, denominator),
                    )
                )
            )
        )

    @staticmethod
    def _not_applicable_message() -> str:
        return (
            "S10 is not applicable: no repeated linear factor was established "
            "by the supported successive-differentiation procedure."
        )

    @staticmethod
    def _build_steps(
        polynomial: tuple[Fraction, ...],
        first_derivative: tuple[Fraction, ...],
        second_derivative: tuple[Fraction, ...],
        candidates: tuple[Fraction, ...],
        repeated_root: Fraction,
        multiplicity: int,
        residual: tuple[Fraction, ...],
        polynomial_display: str,
        repeated_display: str,
        residual_display: str,
    ) -> tuple[CalculationStep, ...]:
        candidate_display = ", ".join(_format_linear_factor(root) for root in candidates)
        persistence = (
            f"{repeated_display} persists in the first differential, "
            f"but not in the second differential"
            if multiplicity == 2
            else f"{repeated_display} persists through the second differential"
        )
        return (
            CalculationStep(1, "Original polynomial", "original_polynomial", polynomial_display, polynomial_display, polynomial_display, {"coefficients": _display_coefficients(polynomial)}),
            CalculationStep(2, "First differential", "first_differential", f"D1 = {_format_polynomial(first_derivative)}", f"D1 = {_format_polynomial(first_derivative)}", _display_coefficients(first_derivative), {"derivative": _display_coefficients(first_derivative)}),
            CalculationStep(3, "Analyse first differential", "analyse_first_differential", f"D1 candidates: {candidate_display}", f"D1 candidates: {candidate_display}", candidates, {"candidates": candidates}),
            CalculationStep(4, "Identify candidate factor", "identify_candidate_factor", f"{repeated_display} divides both P(x) and D1(x)", f"candidate = {repeated_display}", repeated_display, {"root": repeated_root}),
            CalculationStep(5, "Second differential", "second_differential", f"D2 = {_format_polynomial(second_derivative)}", f"D2 = {_format_polynomial(second_derivative)}", _display_coefficients(second_derivative), {"derivative": _display_coefficients(second_derivative)}),
            CalculationStep(6, "Test factor persistence", "test_factor_persistence", persistence, persistence, multiplicity, {"candidate": repeated_display, "multiplicity": multiplicity}),
            CalculationStep(7, "Determine multiplicity", "determine_multiplicity", f"multiplicity = {multiplicity}", f"multiplicity = {multiplicity}", multiplicity, {"multiplicity": multiplicity}),
            CalculationStep(8, "Divide out repeated factor", "divide_repeated_factor", f"P(x) / {repeated_display}^{multiplicity} = {residual_display}", residual_display, _display_coefficients(residual), {"residual": _display_coefficients(residual)}),
            CalculationStep(9, "Final factorisation", "final_factorisation", f"P(x) = {repeated_display}^{multiplicity} * {residual_display}", f"P(x) = {repeated_display}^{multiplicity} * {residual_display}", residual_display, {"factor": repeated_display, "multiplicity": multiplicity, "residual": residual_display}),
            CalculationStep(10, "Independent verification", "polynomial_verification", f"{repeated_display}^{multiplicity} * {residual_display} = {polynomial_display}", "verified", True, {"reconstructed": _display_coefficients(_multiply(_power((Fraction(1), -repeated_root), multiplicity), residual))}),
        )


def _trim(values: Iterable[Fraction]) -> tuple[Fraction, ...]:
    result = tuple(values)
    while len(result) > 1 and result[0] == 0:
        result = result[1:]
    return result or (Fraction(0),)


def _derivative(polynomial: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    degree = len(polynomial) - 1
    return _trim(Fraction((degree - index) * value) for index, value in enumerate(polynomial[:-1]))


def _evaluate(polynomial: tuple[Fraction, ...], value: Fraction) -> Fraction:
    result = Fraction(0)
    for coefficient in polynomial:
        result = result * value + coefficient
    return result


def _divide_by_linear(polynomial: tuple[Fraction, ...], root: Fraction) -> tuple[tuple[Fraction, ...], Fraction]:
    quotient = [polynomial[0]]
    for coefficient in polynomial[1:-1]:
        quotient.append(coefficient + quotient[-1] * root)
    remainder = polynomial[-1] + quotient[-1] * root
    return _trim(quotient), remainder


def _multiply(left: tuple[Fraction, ...], right: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    result = [Fraction(0)] * (len(left) + len(right) - 1)
    for left_index, left_value in enumerate(left):
        for right_index, right_value in enumerate(right):
            result[left_index + right_index] += left_value * right_value
    return _trim(result)


def _power(polynomial: tuple[Fraction, ...], exponent: int) -> tuple[Fraction, ...]:
    result = (Fraction(1),)
    for _ in range(exponent):
        result = _multiply(result, polynomial)
    return result


def _display_coefficients(values: tuple[Fraction, ...]) -> tuple[int | Fraction, ...]:
    return tuple(value.numerator if value.denominator == 1 else value for value in values)


def _format_linear_factor(root: Fraction) -> str:
    if root == 0:
        return "x"
    if root > 0:
        return f"(x - {root})"
    return f"(x + {-root})"


def _format_polynomial(polynomial: tuple[Fraction, ...]) -> str:
    degree = len(polynomial) - 1
    terms: list[str] = []
    for index, coefficient in enumerate(polynomial):
        if coefficient == 0:
            continue
        power = degree - index
        absolute = abs(coefficient)
        if power == 0:
            body = str(absolute)
        elif power == 1:
            body = "x" if absolute == 1 else f"{absolute}x"
        else:
            body = f"x^{power}" if absolute == 1 else f"{absolute}x^{power}"
        if not terms:
            terms.append(f"-{body}" if coefficient < 0 else body)
        else:
            terms.append(f" - {body}" if coefficient < 0 else f" + {body}")
    return "".join(terms) or "0"
