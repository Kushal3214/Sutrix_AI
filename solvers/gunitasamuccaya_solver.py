"""Apply Guṇitasamuccayaḥ coefficient-sum verification and completion."""

from __future__ import annotations

import re
from fractions import Fraction
from typing import Sequence

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError


class GunitasamuccayaApplicabilityError(SolverError):
    """Raised when an input is outside the supported polynomial procedures."""


_NUMBER = r"(?:\d+(?:/\d+)?|\d*\.\d+)"
_VARIABLE_TERM = re.compile(rf"(?:(?P<coefficient>{_NUMBER})\*?)?x(?:\^(?P<power>\d+))?")
_CONSTANT_TERM = re.compile(rf"{_NUMBER}")
_MAX_DEGREE = 100

Polynomial = tuple[Fraction, ...]  # Coefficients in ascending degree order.


def _fraction_text(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def _parse_fraction(value: str) -> Fraction:
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise GunitasamuccayaApplicabilityError(
            f"Invalid exact polynomial coefficient: {value}"
        ) from error


def _split_terms(expression: str) -> list[str]:
    terms = re.findall(r"[+-]?[^+-]+", expression)
    if not terms or "".join(terms) != expression:
        raise GunitasamuccayaApplicabilityError(
            "Use a univariate polynomial with terms separated by + or -."
        )
    return terms


def _parse_polynomial(expression: str) -> Polynomial:
    if not isinstance(expression, str) or not expression.strip():
        raise InvalidOperandError("Polynomial input must be a non-empty string")
    normalized = (
        expression.replace("−", "-")
        .replace("–", "-")
        .replace("²", "^2")
        .replace("³", "^3")
        .replace("⁴", "^4")
    )
    normalized = re.sub(r"\s+", "", normalized)
    while normalized.startswith("(") and normalized.endswith(")"):
        normalized = normalized[1:-1]
    coefficients: list[Fraction] = []
    for token in _split_terms(normalized):
        sign = -1 if token.startswith("-") else 1
        unsigned = token[1:] if token[:1] in "+-" else token
        if not unsigned:
            raise GunitasamuccayaApplicabilityError(
                f"Invalid polynomial term: {token}"
            )
        variable_match = _VARIABLE_TERM.fullmatch(unsigned)
        if variable_match is not None:
            coefficient_text = variable_match.group("coefficient")
            coefficient = _parse_fraction(coefficient_text) if coefficient_text else Fraction(1)
            power_text = variable_match.group("power")
            power = int(power_text) if power_text else 1
            if power > _MAX_DEGREE:
                raise GunitasamuccayaApplicabilityError(
                    f"Polynomial degree must not exceed {_MAX_DEGREE}."
                )
        elif _CONSTANT_TERM.fullmatch(unsigned):
            coefficient = _parse_fraction(unsigned)
            power = 0
        else:
            raise GunitasamuccayaApplicabilityError(
                f"Unsupported polynomial term: {token}"
            )
        while len(coefficients) <= power:
            coefficients.append(Fraction(0))
        coefficients[power] += sign * coefficient

    while len(coefficients) > 1 and coefficients[-1] == 0:
        coefficients.pop()
    return tuple(coefficients)


def _degree(polynomial: Polynomial) -> int:
    return len(polynomial) - 1


def _coefficient_sum(polynomial: Polynomial) -> Fraction:
    return sum(polynomial, Fraction(0))


def _evaluate(polynomial: Polynomial, value: Fraction) -> Fraction:
    result = Fraction(0)
    for coefficient in reversed(polynomial):
        result = result * value + coefficient
    return result


def _multiply(left: Polynomial, right: Polynomial) -> Polynomial:
    result = [Fraction(0)] * (len(left) + len(right) - 1)
    for left_power, left_coefficient in enumerate(left):
        for right_power, right_coefficient in enumerate(right):
            result[left_power + right_power] += left_coefficient * right_coefficient
    while len(result) > 1 and result[-1] == 0:
        result.pop()
    return tuple(result)


def _multiply_all(polynomials: Sequence[Polynomial]) -> Polynomial:
    result: Polynomial = (Fraction(1),)
    for polynomial in polynomials:
        result = _multiply(result, polynomial)
    return result


def _format_polynomial(polynomial: Polynomial) -> str:
    terms: list[str] = []
    for power in range(_degree(polynomial), -1, -1):
        coefficient = polynomial[power]
        if coefficient == 0:
            continue
        absolute = abs(coefficient)
        if power == 0:
            body = _fraction_text(absolute)
        else:
            variable = "x" if power == 1 else f"x^{power}"
            magnitude = "" if absolute == 1 else _fraction_text(absolute)
            body = f"{magnitude}{variable}"
        if not terms:
            terms.append(f"-{body}" if coefficient < 0 else body)
        else:
            terms.append(f" - {body}" if coefficient < 0 else f" + {body}")
    return "".join(terms) or "0"


def _coefficient_list(polynomial: Polynomial) -> tuple[Fraction, ...]:
    return tuple(reversed(polynomial))


def _format_coefficient_sum(polynomial: Polynomial) -> str:
    terms = [_fraction_text(value) for value in _coefficient_list(polynomial)]
    return " + ".join(terms).replace("+ -", "- ")


def _format_factor_list(factors: Sequence[Polynomial]) -> str:
    return " × ".join(f"({_format_polynomial(factor)})" for factor in factors)


def _split_factor_list(factor_text: str) -> tuple[str, ...]:
    if not isinstance(factor_text, str) or not factor_text.strip():
        raise InvalidOperandError("Enter one or more polynomial factors")
    normalized = factor_text.replace("−", "-").replace("–", "-").strip()
    pieces: list[str] = []
    depth = 0
    start = 0
    index = 0
    while index < len(normalized):
        character = normalized[index]
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth < 0:
                raise GunitasamuccayaApplicabilityError(
                    "Factor input contains unmatched parentheses."
                )
        elif depth == 0 and (character == "," or character == ";"):
            pieces.append(normalized[start:index].strip())
            start = index + 1
        elif depth == 0 and character == "*":
            pieces.append(normalized[start:index].strip())
            start = index + 1
        index += 1
    if depth != 0:
        raise GunitasamuccayaApplicabilityError(
            "Factor input contains unmatched parentheses."
        )
    pieces.append(normalized[start:].strip())

    if len(pieces) == 1:
        # Also accept the common compact product form (x+1)(x+2).
        compact = re.sub(r"\s+", "", normalized)
        groups: list[str] = []
        position = 0
        while position < len(compact):
            if compact[position] != "(":
                groups = []
                break
            group_start = position + 1
            depth = 1
            position += 1
            while position < len(compact) and depth:
                if compact[position] == "(":
                    depth += 1
                elif compact[position] == ")":
                    depth -= 1
                position += 1
            if depth:
                groups = []
                break
            groups.append(compact[group_start : position - 1])
        if len(groups) > 1:
            pieces = groups
    if any(not item for item in pieces):
        raise GunitasamuccayaApplicabilityError(
            "Separate each factor with a comma, semicolon, or multiplication sign."
        )
    return tuple(pieces)


class GunitasamuccayaSolver:
    """Use coefficient sums as the primary reasoning, then verify exact products."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "coefficient_sum_verification":
            raise SolverError(
                "GunitasamuccayaSolver requires a coefficient-sum interpretation"
            )

    def verify_factorization(self, factor_text: str, polynomial_text: str) -> Solution:
        """Verify factors and an expanded polynomial using Guṇitasamuccayaḥ."""
        factor_expressions = _split_factor_list(factor_text)
        factors = tuple(_parse_polynomial(item) for item in factor_expressions)
        polynomial = _parse_polynomial(polynomial_text)
        factor_sums = tuple(_coefficient_sum(factor) for factor in factors)
        factor_sum_product = Fraction(1)
        for value in factor_sums:
            factor_sum_product *= value
        polynomial_sum = _coefficient_sum(polynomial)
        sutra_match = factor_sum_product == polynomial_sum
        expanded_product = _multiply_all(factors)
        expansion_match = expanded_product == polynomial
        verified = sutra_match and expansion_match
        product_sum_expression = " × ".join(_fraction_text(value) for value in factor_sums)
        data = {
            "mode": "factorization_verification",
            "factor_expressions": factor_expressions,
            "factor_display": _format_factor_list(factors),
            "polynomial_display": _format_polynomial(polynomial),
            "factor_coefficients": tuple(_coefficient_list(item) for item in factors),
            "factor_sums": factor_sums,
            "factor_sum_product": factor_sum_product,
            "factor_sum_expression": product_sum_expression,
            "polynomial_coefficients": _coefficient_list(polynomial),
            "polynomial_sum": polynomial_sum,
            "polynomial_sum_expression": _format_coefficient_sum(polynomial),
            "sutra_match": sutra_match,
            "expanded_product": expanded_product,
            "expanded_product_display": _format_polynomial(expanded_product),
            "expansion_match": expansion_match,
            "answer": (
                f"Verified by Guṇitasamuccayaḥ: "
                f"{_fraction_text(factor_sum_product)} = "
                f"{_fraction_text(polynomial_sum)}."
                if verified
                else "Not verified: the coefficient-sum relation or exact expansion does not match."
            ),
        }
        steps = self._factor_verification_steps(data)
        verification = Verification(
            verified,
            (
                f"Guṇitasamuccayaḥ: {product_sum_expression} = "
                f"{_fraction_text(polynomial_sum)}; exact expansion "
                f"{_format_polynomial(expanded_product)} = {_format_polynomial(polynomial)}"
            ),
            {
                "sutra_coefficient_sum_match": sutra_match,
                "exact_expansion_match": expansion_match,
                "factor_sum_product": factor_sum_product,
                "polynomial_sum": polynomial_sum,
                "expanded_product": _format_polynomial(expanded_product),
            },
        )
        return self._solution(
            "gunitasamuccaya_factorization_verification",
            factor_text,
            polynomial_text,
            data,
            steps,
            verification,
        )

    def coefficient_sum_check(self, polynomial_text: str) -> Solution:
        """Use P(1) and P(-1) to indicate x-1 and x+1 factors."""
        polynomial = _parse_polynomial(polynomial_text)
        coefficient_sum = _coefficient_sum(polynomial)
        value_at_minus_one = _evaluate(polynomial, Fraction(-1))
        has_x_minus_one = coefficient_sum == 0
        has_x_plus_one = value_at_minus_one == 0
        data = {
            "mode": "coefficient_sum_check",
            "polynomial_display": _format_polynomial(polynomial),
            "polynomial_coefficients": _coefficient_list(polynomial),
            "coefficient_sum": coefficient_sum,
            "coefficient_sum_expression": _format_coefficient_sum(polynomial),
            "value_at_minus_one": value_at_minus_one,
            "has_x_minus_one_factor": has_x_minus_one,
            "has_x_plus_one_factor": has_x_plus_one,
            "answer": (
                f"Coefficient sum = {_fraction_text(coefficient_sum)}; "
                f"{'x - 1 is indicated as a factor' if has_x_minus_one else 'x - 1 is not indicated as a factor'}; "
                f"{'x + 1 is indicated as a factor' if has_x_plus_one else 'x + 1 is not indicated as a factor'}."
            ),
        }
        steps = (
            CalculationStep(
                1, "Input polynomial", "s16_input_polynomial",
                _format_polynomial(polynomial), _format_polynomial(polynomial),
                _format_polynomial(polynomial), {},
            ),
            CalculationStep(
                2, "Extract polynomial coefficients", "s16_polynomial_coefficients",
                str(data["polynomial_coefficients"]), str(data["polynomial_coefficients"]),
                data["polynomial_coefficients"],
                {"zero_coefficients_preserved": True},
            ),
            CalculationStep(
                3, "Calculate coefficient sum", "s16_coefficient_sum",
                f"{data['coefficient_sum_expression']} = {_fraction_text(coefficient_sum)}",
                _fraction_text(coefficient_sum), coefficient_sum,
                {"coefficient_sum": coefficient_sum},
            ),
            CalculationStep(
                4, "Indicate x - 1 factor", "s16_x_minus_one",
                f"P(1) = {_fraction_text(coefficient_sum)}",
                "x - 1 indicated" if has_x_minus_one else "not indicated",
                has_x_minus_one, {"condition": "P(1) = 0"},
            ),
            CalculationStep(
                5, "Check x + 1 factor", "s16_x_plus_one",
                f"P(-1) = {_fraction_text(value_at_minus_one)}",
                "x + 1 indicated" if has_x_plus_one else "not indicated",
                has_x_plus_one, {"condition": "P(-1) = 0"},
            ),
            CalculationStep(
                6, "Guṇitasamuccayaḥ result", "s16_coefficient_sum_result",
                data["answer"], data["answer"], data["answer"], {},
            ),
        )
        verification = Verification(
            True,
            f"P(1) = {_fraction_text(coefficient_sum)}; P(-1) = {_fraction_text(value_at_minus_one)}",
            {
                "x_minus_one_factor_indicated": has_x_minus_one,
                "x_plus_one_factor_indicated": has_x_plus_one,
            },
        )
        return self._solution(
            "gunitasamuccaya_coefficient_sum_check",
            polynomial_text,
            "",
            data,
            steps,
            verification,
        )

    def complete_known_factor(
        self, polynomial_text: str, known_factor_text: str
    ) -> Solution:
        """Complete a monic cubic quotient's middle coefficient from known data."""
        polynomial = _parse_polynomial(polynomial_text)
        known_factor = _parse_polynomial(known_factor_text)
        if (
            _degree(polynomial) != 3
            or polynomial[3] != 1
            or _degree(known_factor) != 1
            or known_factor[1] != 1
            or known_factor[0] == 0
        ):
            raise GunitasamuccayaApplicabilityError(
                "Known-factor completion currently supports a monic cubic and a "
                "monic linear factor x + c with non-zero c."
            )

        polynomial_sum = _coefficient_sum(polynomial)
        factor_sum = _coefficient_sum(known_factor)
        if factor_sum == 0:
            raise GunitasamuccayaApplicabilityError(
                "The known factor has coefficient sum zero, so its quotient "
                "coefficient sum cannot be determined by division."
            )
        quotient_sum = polynomial_sum / factor_sum
        quotient_leading = polynomial[3]
        quotient_constant = polynomial[0] / known_factor[0]
        quotient_middle = quotient_sum - quotient_leading - quotient_constant
        quotient: Polynomial = (
            quotient_constant,
            quotient_middle,
            quotient_leading,
        )
        constructed_product = _multiply(known_factor, quotient)
        sutra_match = factor_sum * quotient_sum == polynomial_sum
        expansion_match = constructed_product == polynomial
        verified = sutra_match and expansion_match
        quotient_display = _format_polynomial(quotient)
        factor_display = _format_polynomial(known_factor)
        data = {
            "mode": "known_factor_completion",
            "polynomial_display": _format_polynomial(polynomial),
            "known_factor_display": factor_display,
            "polynomial_coefficients": _coefficient_list(polynomial),
            "polynomial_sum": polynomial_sum,
            "polynomial_sum_expression": _format_coefficient_sum(polynomial),
            "known_factor_coefficients": _coefficient_list(known_factor),
            "known_factor_sum": factor_sum,
            "quotient_sum": quotient_sum,
            "quotient_leading_coefficient": quotient_leading,
            "quotient_constant_coefficient": quotient_constant,
            "quotient_middle_coefficient": quotient_middle,
            "quotient_display": quotient_display,
            "constructed_product": constructed_product,
            "constructed_product_display": _format_polynomial(constructed_product),
            "sutra_match": sutra_match,
            "expansion_match": expansion_match,
            "answer": (
                f"{_format_polynomial(polynomial)} = "
                f"({factor_display})({quotient_display})"
                if verified
                else f"Not verified: ({factor_display})({quotient_display}) does not reproduce the polynomial."
            ),
        }
        steps = (
            CalculationStep(
                1, "Input polynomial", "s16_completion_input",
                _format_polynomial(polynomial), _format_polynomial(polynomial),
                _format_polynomial(polynomial), {},
            ),
            CalculationStep(
                2, "Identify the known factor", "s16_known_factor",
                factor_display, factor_display, factor_display, {},
            ),
            CalculationStep(
                3, "Calculate polynomial coefficient sum", "s16_polynomial_sum",
                f"{data['polynomial_sum_expression']} = {_fraction_text(polynomial_sum)}",
                _fraction_text(polynomial_sum), polynomial_sum,
                {"coefficients": data["polynomial_coefficients"]},
            ),
            CalculationStep(
                4, "Calculate known-factor coefficient sum", "s16_factor_sum",
                f"{_format_coefficient_sum(known_factor)} = {_fraction_text(factor_sum)}",
                _fraction_text(factor_sum), factor_sum,
                {"factor": factor_display},
            ),
            CalculationStep(
                5, "Determine quotient coefficient sum", "s16_quotient_sum",
                f"{_fraction_text(polynomial_sum)} / {_fraction_text(factor_sum)} = {_fraction_text(quotient_sum)}",
                _fraction_text(quotient_sum), quotient_sum,
                {"sutra_relation": "P(1) = known_factor(1) × quotient(1)"},
            ),
            CalculationStep(
                6, "Use known quotient end coefficients", "s16_quotient_end_coefficients",
                f"first = {_fraction_text(quotient_leading)}; last = {_fraction_text(quotient_constant)}",
                (
                    f"first = {_fraction_text(quotient_leading)}; "
                    f"last = {_fraction_text(quotient_constant)}"
                ),
                (quotient_leading, quotient_constant),
                {},
            ),
            CalculationStep(
                7, "Derive the missing middle coefficient", "s16_missing_coefficient",
                f"{_fraction_text(quotient_sum)} - {_fraction_text(quotient_leading)} - {_fraction_text(quotient_constant)} = {_fraction_text(quotient_middle)}",
                _fraction_text(quotient_middle), quotient_middle,
                {"reason": "Guṇitasamuccayaḥ supplies the quotient coefficient sum."},
            ),
            CalculationStep(
                8, "Construct the quotient", "s16_construct_quotient",
                quotient_display, quotient_display, quotient_display,
                {"coefficients": _coefficient_list(quotient)},
            ),
            CalculationStep(
                9, "Verify the factorization", "s16_completion_verification",
                f"({factor_display})({quotient_display}) = {data['constructed_product_display']}",
                "verified" if verified else "not verified",
                verified,
                {
                    "sutra_coefficient_sum_match": sutra_match,
                    "exact_expansion_match": expansion_match,
                },
            ),
        )
        verification = Verification(
            verified,
            (
                f"Guṇitasamuccayaḥ: {_fraction_text(factor_sum)} × "
                f"{_fraction_text(quotient_sum)} = {_fraction_text(polynomial_sum)}; "
                f"exact expansion {data['constructed_product_display']} = "
                f"{data['polynomial_display']}"
            ),
            {
                "sutra_coefficient_sum_match": sutra_match,
                "exact_expansion_match": expansion_match,
                "constructed_product": data["constructed_product_display"],
                "polynomial": data["polynomial_display"],
            },
        )
        return self._solution(
            "gunitasamuccaya_known_factor_completion",
            polynomial_text,
            known_factor_text,
            data,
            steps,
            verification,
        )

    @staticmethod
    def _factor_verification_steps(data: dict[str, object]) -> tuple[CalculationStep, ...]:
        steps = [
            CalculationStep(
                1, "Input factors and polynomial", "s16_input",
                f"{data['factor_display']} = {data['polynomial_display']}",
                f"{data['factor_display']} = {data['polynomial_display']}",
                data["factor_display"], {},
            )
        ]
        for index, (factor, coefficients, total) in enumerate(
            zip(
                data["factor_expressions"],
                data["factor_coefficients"],
                data["factor_sums"],
            ),
            start=1,
        ):
            steps.append(
                CalculationStep(
                    len(steps) + 1,
                    f"Extract factor {index} coefficients",
                    "s16_factor_coefficients",
                    f"{factor}: {coefficients}",
                    str(coefficients),
                    coefficients,
                    {"factor_number": index},
                )
            )
            steps.append(
                CalculationStep(
                    len(steps) + 1,
                    f"Sum factor {index} coefficients",
                    "s16_factor_sum",
                    f"{_format_coefficient_values(coefficients)} = {_fraction_text(total)}",
                    _fraction_text(total),
                    total,
                    {"factor_number": index},
                )
            )
        steps.extend(
            (
                CalculationStep(
                    len(steps) + 1,
                    "Multiply factor coefficient sums",
                    "s16_factor_sum_product",
                    f"{data['factor_sum_expression']} = {_fraction_text(data['factor_sum_product'])}",
                    _fraction_text(data["factor_sum_product"]),
                    data["factor_sum_product"],
                    {"sutra": "product of factor sums"},
                ),
                CalculationStep(
                    len(steps) + 1,
                    "Extract product coefficients",
                    "s16_polynomial_coefficients",
                    str(data["polynomial_coefficients"]),
                    str(data["polynomial_coefficients"]),
                    data["polynomial_coefficients"],
                    {"zero_coefficients_preserved": True},
                ),
                CalculationStep(
                    len(steps) + 1,
                    "Sum product coefficients",
                    "s16_polynomial_sum",
                    f"{data['polynomial_sum_expression']} = {_fraction_text(data['polynomial_sum'])}",
                    _fraction_text(data["polynomial_sum"]),
                    data["polynomial_sum"],
                    {},
                ),
                CalculationStep(
                    len(steps) + 1,
                    "Compare coefficient sums",
                    "s16_compare_sums",
                    f"{_fraction_text(data['factor_sum_product'])} = {_fraction_text(data['polynomial_sum'])}",
                    "equal" if data["sutra_match"] else "not equal",
                    data["sutra_match"],
                    {"sutra_invariant": "P(1) = product(Fi(1))"},
                ),
                CalculationStep(
                    len(steps) + 1,
                    "Check exact expansion",
                    "s16_exact_expansion",
                    f"{data['expanded_product_display']} = {data['polynomial_display']}",
                    "equal" if data["expansion_match"] else "not equal",
                    data["expansion_match"],
                    {"method": "exact coefficient convolution"},
                ),
                CalculationStep(
                    len(steps) + 1,
                    "Guṇitasamuccayaḥ verification result",
                    "s16_verification_result",
                    str(data["answer"]),
                    str(data["answer"]),
                    bool(data["sutra_match"] and data["expansion_match"]),
                    {},
                ),
            )
        )
        return tuple(steps)

    @staticmethod
    def _solution(
        operation: str,
        input_a: str,
        input_b: str,
        data: dict[str, object],
        steps: tuple[CalculationStep, ...],
        verification: Verification,
    ) -> Solution:
        return Solution(
            sutra_id="S16",
            operation=operation,
            operand_a=0,
            operand_b=0,
            base=0,
            deviation_a=0,
            deviation_b=0,
            case=str(data["mode"]),
            left_component=0,
            right_component=0,
            right_component_display="",
            normalization=data,
            result=0,
            steps=steps,
            verification=verification,
            input_expression=f"{input_a} | {input_b}",
        )


def _format_coefficient_values(values: Sequence[Fraction]) -> str:
    return " + ".join(_fraction_text(value) for value in values).replace("+ -", "- ")
