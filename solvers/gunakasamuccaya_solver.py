"""Relate supplied linear factors to their successive differentials for S17."""

from __future__ import annotations

import ast
import re
from fractions import Fraction
from itertools import combinations
from math import factorial
from typing import Any, Sequence

from sympy import Mul, Poly, Rational, Symbol, diff, expand

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError


class GunakasamuccayaApplicabilityError(SolverError):
    """Raised when an expression is outside the supported S17 factor form."""


Polynomial = tuple[Fraction, ...]  # Coefficients in ascending degree order.
LinearFactor = tuple[Fraction, Fraction]  # Slope and constant term.
_MAX_FACTORS = 12
_MAX_DEGREE = 12


def _trim(polynomial: Polynomial) -> Polynomial:
    coefficients = list(polynomial)
    while len(coefficients) > 1 and coefficients[-1] == 0:
        coefficients.pop()
    return tuple(coefficients)


def _add(left: Polynomial, right: Polynomial) -> Polynomial:
    width = max(len(left), len(right))
    result = [Fraction(0)] * width
    for index in range(width):
        result[index] = (
            (left[index] if index < len(left) else Fraction(0))
            + (right[index] if index < len(right) else Fraction(0))
        )
    return _trim(tuple(result))


def _scale(polynomial: Polynomial, scalar: Fraction) -> Polynomial:
    return _trim(tuple(coefficient * scalar for coefficient in polynomial))


def _multiply(left: Polynomial, right: Polynomial) -> Polynomial:
    if len(left) + len(right) - 2 > _MAX_DEGREE:
        raise GunakasamuccayaApplicabilityError(
            f"Supported polynomial degree must not exceed {_MAX_DEGREE}."
        )
    result = [Fraction(0)] * (len(left) + len(right) - 1)
    for left_power, left_value in enumerate(left):
        for right_power, right_value in enumerate(right):
            result[left_power + right_power] += left_value * right_value
    return _trim(tuple(result))


def _derivative(polynomial: Polynomial) -> Polynomial:
    if len(polynomial) == 1:
        return (Fraction(0),)
    return _trim(
        tuple(power * polynomial[power] for power in range(1, len(polynomial)))
    )


def _fraction_from_number(value: int | float) -> Fraction:
    if isinstance(value, bool):
        raise GunakasamuccayaApplicabilityError(
            "Boolean values are not polynomial coefficients."
        )
    return Fraction(str(value))


def _evaluate_ast(node: ast.AST) -> Polynomial:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return (_fraction_from_number(node.value),)
    if isinstance(node, ast.Name) and node.id == "x":
        return (Fraction(0), Fraction(1))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _evaluate_ast(node.operand)
        return value if isinstance(node.op, ast.UAdd) else _scale(value, Fraction(-1))
    if isinstance(node, ast.BinOp):
        left = _evaluate_ast(node.left)
        if isinstance(node.op, ast.Add):
            return _add(left, _evaluate_ast(node.right))
        if isinstance(node.op, ast.Sub):
            return _add(left, _scale(_evaluate_ast(node.right), Fraction(-1)))
        if isinstance(node.op, ast.Mult):
            return _multiply(left, _evaluate_ast(node.right))
        if isinstance(node.op, ast.Div):
            denominator = _evaluate_ast(node.right)
            if len(denominator) != 1 or denominator[0] == 0:
                raise GunakasamuccayaApplicabilityError(
                    "Only division by a non-zero rational constant is supported."
                )
            return _scale(left, Fraction(1, 1) / denominator[0])
        if isinstance(node.op, ast.Pow):
            if not isinstance(node.right, ast.Constant) or not isinstance(
                node.right.value, int
            ):
                raise GunakasamuccayaApplicabilityError(
                    "Polynomial powers must be non-negative integer constants."
                )
            exponent = node.right.value
            if exponent < 0 or exponent > _MAX_DEGREE:
                raise GunakasamuccayaApplicabilityError(
                    f"Polynomial powers must be between 0 and {_MAX_DEGREE}."
                )
            result: Polynomial = (Fraction(1),)
            for _ in range(exponent):
                result = _multiply(result, left)
            return result
    raise GunakasamuccayaApplicabilityError(
        "Use a univariate polynomial in x with rational coefficients and "
        "non-negative integer powers."
    )


def _parse_polynomial(expression: str) -> Polynomial:
    if not isinstance(expression, str) or not expression.strip():
        raise InvalidOperandError("Enter a non-empty polynomial expression.")
    normalized = (
        expression.replace("−", "-")
        .replace("–", "-")
        .replace("×", "*")
        .replace("²", "^2")
        .replace("³", "^3")
        .replace("⁴", "^4")
        .replace("^", "**")
    )
    normalized = re.sub(r"(?<=\d)(?=x\b)", "*", normalized)
    normalized = re.sub(r"\)\s*\(", ")*(", normalized.strip())
    try:
        tree = ast.parse(normalized, mode="eval")
    except SyntaxError as error:
        raise GunakasamuccayaApplicabilityError(
            "The polynomial expression is malformed."
        ) from error
    return _evaluate_ast(tree.body)


def _factor_nodes(node: ast.AST) -> list[ast.AST]:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        return _factor_nodes(node.left) + _factor_nodes(node.right)
    return [node]


def _parse_factorization(expression: str) -> tuple[LinearFactor, ...]:
    if not isinstance(expression, str) or not expression.strip():
        raise InvalidOperandError("Enter a factorized polynomial expression.")
    normalized = (
        expression.replace("−", "-")
        .replace("–", "-")
        .replace("×", "*")
        .replace("²", "^2")
        .replace("³", "^3")
        .replace("⁴", "^4")
        .replace("^", "**")
    )
    normalized = re.sub(r"(?<=\d)(?=x\b)", "*", normalized)
    normalized = re.sub(r"\)\s*\(", ")*(", normalized.strip())
    try:
        tree = ast.parse(normalized, mode="eval")
    except SyntaxError as error:
        raise GunakasamuccayaApplicabilityError(
            "The factorized expression is malformed. Separate factors with * "
            "or write adjacent parenthesized factors."
        ) from error

    nodes = _factor_nodes(tree.body)
    if len(nodes) < 2:
        raise GunakasamuccayaApplicabilityError(
            "S17 requires at least two explicitly supplied linear factors; "
            "generic polynomial factorization is not performed."
        )
    if len(nodes) > _MAX_FACTORS:
        raise GunakasamuccayaApplicabilityError(
            f"S17 supports at most {_MAX_FACTORS} supplied linear factors."
        )
    factors: list[LinearFactor] = []
    for factor_node in nodes:
        polynomial = _evaluate_ast(factor_node)
        if len(polynomial) != 2 or polynomial[1] == 0:
            raise GunakasamuccayaApplicabilityError(
                "Every supplied factor must be a non-constant linear polynomial."
            )
        factors.append((polynomial[1], polynomial[0]))
    return tuple(factors)


def _factor_polynomial(factor: LinearFactor) -> Polynomial:
    return (factor[1], factor[0])


def _product(factors: Sequence[LinearFactor]) -> Polynomial:
    result: Polynomial = (Fraction(1),)
    for factor in factors:
        result = _multiply(result, _factor_polynomial(factor))
    return result


def _factor_combination(
    factors: Sequence[LinearFactor], order: int
) -> tuple[Polynomial, tuple[str, ...]]:
    selected_count = len(factors) - order
    result: Polynomial = (Fraction(0),)
    terms: list[str] = []
    for selected_indices in combinations(range(len(factors)), selected_count):
        selected_set = set(selected_indices)
        omitted = tuple(
            index for index in range(len(factors)) if index not in selected_set
        )
        weight = Fraction(factorial(order))
        for index in omitted:
            weight *= factors[index][0]
        term: Polynomial = (Fraction(1),)
        for index in selected_indices:
            term = _multiply(term, _factor_polynomial(factors[index]))
        result = _add(result, _scale(term, weight))
        term_text = " × ".join(_format_factor(factors[index]) for index in selected_indices)
        if not term_text:
            term_text = "1"
        if weight != 1:
            term_text = f"{_format_fraction(weight)} × ({term_text})"
        terms.append(term_text)
    return result, tuple(terms)


def _format_fraction(value: Fraction) -> str:
    return (
        str(value.numerator)
        if value.denominator == 1
        else f"{value.numerator}/{value.denominator}"
    )


def _format_factor(factor: LinearFactor) -> str:
    slope, constant = factor
    x_term = "x" if slope == 1 else f"{_format_fraction(slope)}x"
    if constant == 0:
        return f"({x_term})"
    sign = "+" if constant > 0 else "-"
    return f"({x_term} {sign} {_format_fraction(abs(constant))})"


def _format_polynomial(polynomial: Polynomial) -> str:
    terms: list[str] = []
    for power in range(len(polynomial) - 1, -1, -1):
        coefficient = polynomial[power]
        if coefficient == 0:
            continue
        magnitude = abs(coefficient)
        if power == 0:
            body = _format_fraction(magnitude)
        else:
            variable = "x" if power == 1 else f"x^{power}"
            prefix = "" if magnitude == 1 else _format_fraction(magnitude)
            body = prefix + variable
        if not terms:
            terms.append("-" + body if coefficient < 0 else body)
        else:
            terms.append((" - " if coefficient < 0 else " + ") + body)
    return "".join(terms) or "0"


def _sympy_rational(value: Fraction) -> Rational:
    return Rational(value.numerator, value.denominator)


def _from_sympy(expression: Any, variable: Symbol) -> Polynomial:
    symbolic_polynomial = Poly(expand(expression), variable)
    if symbolic_polynomial.is_zero:
        return (Fraction(0),)
    coefficients = [Fraction(0)] * (symbolic_polynomial.degree() + 1)
    for (power,), coefficient in symbolic_polynomial.terms():
        coefficients[power] = Fraction(int(coefficient.p), int(coefficient.q))
    return _trim(tuple(coefficients))


def _combination_display(
    order: int, terms: Sequence[str], factors: Sequence[LinearFactor]
) -> str:
    if order == len(factors) and all(slope == 1 for slope, _ in factors):
        return f"{factorial(order)}"
    return " + ".join(terms)


class GunakasamuccayaSolver:
    """Build and verify factor-combination relationships for successive derivatives."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "factor_differential_relationship":
            raise SolverError(
                "GunakasamuccayaSolver requires a factor/differential interpretation"
            )

    def solve(
        self, factorized_expression: str, polynomial_expression: str | None = None
    ) -> Solution:
        """Construct factor-combination expressions and compare every differential."""
        factors = _parse_factorization(factorized_expression)
        factor_product = _product(factors)
        supplied_polynomial = (
            _parse_polynomial(polynomial_expression)
            if polynomial_expression and polynomial_expression.strip()
            else factor_product
        )
        expansion_matches = factor_product == supplied_polynomial

        derivative_coefficients: list[Polynomial] = []
        relationship_coefficients: list[Polynomial] = []
        records: list[dict[str, Any]] = []
        current = factor_product
        for order in range(1, len(factors) + 1):
            current = _derivative(current)
            relationship, term_texts = _factor_combination(factors, order)
            relation_matches = current == relationship
            derivative_coefficients.append(current)
            relationship_coefficients.append(relationship)
            records.append(
                {
                    "order": order,
                    "derivative": current,
                    "relationship": relationship,
                    "terms": term_texts,
                    "relationship_matches": relation_matches,
                }
            )

        variable = Symbol("x")
        sympy_factor_product = expand(
            Mul(
                *(
                    _sympy_rational(slope) * variable
                    + _sympy_rational(constant)
                    for slope, constant in factors
                )
            )
        )
        sympy_checks = tuple(
            _from_sympy(diff(sympy_factor_product, variable, order), variable)
            == derivative_coefficients[order - 1]
            for order in range(1, len(factors) + 1)
        )
        all_relationships_match = all(
            record["relationship_matches"] for record in records
        )
        verified = expansion_matches and all_relationships_match and all(sympy_checks)
        expanded_text = _format_polynomial(factor_product)
        supplied_text = (
            _format_polynomial(supplied_polynomial)
            if polynomial_expression and polynomial_expression.strip()
            else expanded_text
        )
        result_text = (
            f"Verified {len(factors)} supplied linear factors and all "
            f"{len(factors)} successive differential relationships."
            if verified
            else "Not verified: the supplied polynomial, a factor relationship, "
            "or the independent SymPy differentiation does not match."
        )
        normalization = {
            "factorized_input": factorized_expression,
            "factor_displays": tuple(_format_factor(factor) for factor in factors),
            "factors": factors,
            "factor_product": factor_product,
            "expanded_polynomial": expanded_text,
            "supplied_polynomial": supplied_text,
            "expansion_matches": expansion_matches,
            "derivatives": tuple(records),
            "derivative_coefficients": tuple(derivative_coefficients),
            "relationship_coefficients": tuple(relationship_coefficients),
            "sympy_checks": sympy_checks,
            "result": result_text,
        }
        steps = self._build_steps(normalization, factors)
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="successive_differential_factor_relationship",
            operand_a=0,
            operand_b=0,
            base=0,
            deviation_a=0,
            deviation_b=0,
            case="explicit_linear_factor_product",
            left_component=0,
            right_component=0,
            right_component_display="",
            normalization=normalization,
            result=0,
            steps=steps,
            verification=Verification(False, "", {}),
            polynomial_derivatives=tuple(derivative_coefficients),
            input_expression=factorized_expression,
        )
        verification = self.verify(solution)
        return Solution(**{**solution.__dict__, "verification": verification})

    def verify(self, solution: Solution) -> Verification:
        """Check the explicit relationships and independently differentiate in SymPy."""
        normalization = solution.normalization
        factors = tuple(
            (Fraction(slope), Fraction(constant))
            for slope, constant in normalization["factors"]
        )
        factor_product = _product(factors)
        derivative_coefficients = tuple(normalization["derivative_coefficients"])
        relationship_coefficients = tuple(normalization["relationship_coefficients"])
        if len(derivative_coefficients) != len(factors) or len(
            relationship_coefficients
        ) != len(factors):
            return Verification(False, "Incomplete successive differential trace.", {})

        relationship_checks = tuple(
            derivative == relationship
            and _factor_combination(factors, order)[0] == relationship
            for order, (derivative, relationship) in enumerate(
                zip(derivative_coefficients, relationship_coefficients), start=1
            )
        )
        expansion_matches = (
            factor_product == _parse_polynomial(normalization["supplied_polynomial"])
        )
        variable = Symbol("x")
        factor_expression = expand(
            Mul(
                *(
                    _sympy_rational(slope) * variable
                    + _sympy_rational(constant)
                    for slope, constant in factors
                )
            )
        )
        sympy_checks = tuple(
            _from_sympy(diff(factor_expression, variable, order), variable)
            == derivative
            for order, derivative in enumerate(derivative_coefficients, start=1)
        )
        verified = (
            expansion_matches
            and all(relationship_checks)
            and all(sympy_checks)
        )
        return Verification(
            verified,
            (
                f"factor product = {_format_polynomial(factor_product)}; "
                f"{sum(relationship_checks)} of {len(relationship_checks)} "
                "factor-combination relationships match; "
                f"{sum(sympy_checks)} of {len(sympy_checks)} independent "
                "SymPy derivatives match"
            ),
            {
                "factorization_matches": expansion_matches,
                "relationship_checks": relationship_checks,
                "sympy_derivative_checks": sympy_checks,
            },
        )

    @staticmethod
    def validate_applicability(expression: str) -> tuple[bool, str]:
        """Check that an expression is an explicit supported factor product."""
        try:
            _parse_factorization(expression)
        except SolverError as error:
            return False, str(error)
        return True, ""

    @staticmethod
    def _build_steps(
        normalization: dict[str, Any], factors: Sequence[LinearFactor]
    ) -> tuple[CalculationStep, ...]:
        steps = [
            CalculationStep(
                1,
                "Identify supplied linear factors",
                "s17_input_factors",
                " × ".join(normalization["factor_displays"]),
                " × ".join(normalization["factor_displays"]),
                normalization["factor_displays"],
                {"factor_count": len(factors)},
            ),
            CalculationStep(
                2,
                "Expand the factor product",
                "s17_expand_product",
                " × ".join(normalization["factor_displays"])
                + f" = {normalization['expanded_polynomial']}",
                normalization["expanded_polynomial"],
                normalization["expanded_polynomial"],
                {"matches_supplied_polynomial": normalization["expansion_matches"]},
            ),
        ]
        if normalization["supplied_polynomial"] != normalization["expanded_polynomial"]:
            steps.append(
                CalculationStep(
                    len(steps) + 1,
                    "Compare supplied polynomial",
                    "s17_compare_expansion",
                    f"{normalization['expanded_polynomial']} = "
                    f"{normalization['supplied_polynomial']}",
                    "match" if normalization["expansion_matches"] else "mismatch",
                    normalization["expansion_matches"],
                    {},
                )
            )
        for record in normalization["derivatives"]:
            order = record["order"]
            derivative_text = _format_polynomial(record["derivative"])
            relation_text = _combination_display(order, record["terms"], factors)
            steps.extend(
                (
                    CalculationStep(
                        len(steps) + 1,
                        f"Calculate differential D{order}",
                        "s17_differential",
                        f"D{order} = {derivative_text}",
                        derivative_text,
                        record["derivative"],
                        {"order": order},
                    ),
                    CalculationStep(
                        len(steps) + 2,
                        f"Construct factor relationship for D{order}",
                        "s17_factor_combination",
                        f"D{order} = {relation_text}",
                        relation_text,
                        record["relationship"],
                        {
                            "order": order,
                            "source_scope": (
                                "monic linear factor combination"
                                if all(slope == 1 for slope, _ in factors)
                                else "slope-weighted product-rule extension"
                            ),
                        },
                    ),
                    CalculationStep(
                        len(steps) + 3,
                        f"Verify factor relationship for D{order}",
                        "s17_relationship_verification",
                        f"{derivative_text} = {_format_polynomial(record['relationship'])}",
                        "verified"
                        if record["relationship_matches"]
                        else "not verified",
                        record["relationship_matches"],
                        {"order": order},
                    ),
                    CalculationStep(
                        len(steps) + 4,
                        f"Independently check D{order} with SymPy",
                        "s17_sympy_verification",
                        f"SymPy diff(P, x, {order}) = {derivative_text}",
                        "verified"
                        if normalization["sympy_checks"][order - 1]
                        else "not verified",
                        normalization["sympy_checks"][order - 1],
                        {"order": order, "independent_method": "sympy.diff"},
                    ),
                )
            )
        steps.append(
            CalculationStep(
                len(steps) + 1,
                "S17 verification result",
                "s17_final_verification",
                normalization["result"],
                normalization["result"],
                normalization["result"],
                {
                    "factorization_matches": normalization["expansion_matches"],
                    "sympy_checks": normalization["sympy_checks"],
                },
            )
        )
        return tuple(steps)
