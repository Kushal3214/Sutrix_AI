"""Independent mathematical validation of an Auto Solver result.

Each handler recomputes the answer with SymPy (or exact integer arithmetic)
without using the sutra's method, then compares it with the sutra's result.
Inputs are taken from the solver request the adapter already built, so no
text is re-parsed except by the project's own parsers (S11) or SymPy's
parser on text the detector has already restricted to digits, x, y and
operators (S13, S16, S17).

A pass is reported only when the independent check actually ran and agreed.
If it cannot run, `match` is None and the panel says so: it never claims a
validation that did not happen.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from typing import Any

import sympy
from sympy.ntheory import n_order
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from .models import Assessment

X, Y = sympy.symbols("x y")
_TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)


@dataclass(frozen=True)
class ValidationResult:
    sutrix: str
    independent: str
    match: bool | None  # None: the independent check could not be completed
    via: str
    note: str = ""


def _parse(text: str):
    return parse_expr(text.replace(",", "*"), transformations=_TRANSFORMS, local_dict={"x": X, "y": Y})


def _parse_exact(text: str):
    expression = _parse(text)
    return expression.xreplace(
        {
            value: sympy.Rational(str(value))
            for value in expression.atoms(sympy.Float)
        }
    )


def _polynomial_from_ascending(coefficients: Any) -> sympy.Poly:
    if not isinstance(coefficients, (tuple, list)) or not coefficients:
        raise ValueError("Missing structured polynomial coefficients.")
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, Fraction, sympy.Rational))
        for value in coefficients
    ):
        raise ValueError("Invalid structured polynomial coefficients.")
    expression = sum(
        (_num(value) * X**power for power, value in enumerate(coefficients)),
        sympy.Integer(0),
    )
    return sympy.Poly(expression, X)


def _pretty(expression) -> str:
    return str(expression).replace("**", "^").replace("*", "")


def _num(value: Any):
    """Exact SymPy number from an int, Fraction or SymPy value."""
    if isinstance(value, Fraction):
        return sympy.Rational(value.numerator, value.denominator)
    return sympy.nsimplify(value) if isinstance(value, float) else sympy.Integer(value) if isinstance(value, int) else value


def _show(value: Any) -> str:
    value = _num(value)
    return str(value)


def _check_arithmetic(assessment: Assessment, answer: Any) -> ValidationResult:
    request = assessment.request
    if assessment.sutra_id == "S15":
        n = sympy.Integer(request.args[0])
        power = 3 if request.method == "cube" else 2
        expected, via = n**power, f"{n}^{power}"
    else:
        a, b = (sympy.Integer(v) for v in request.args)
        expected, via = a * b, f"{a} × {b}"
    return ValidationResult(str(answer), str(expected), _num(answer) == expected, f"SymPy exact integer arithmetic: {via}")


def _check_division(assessment: Assessment, answer: Any) -> ValidationResult:
    a, b = (sympy.Integer(v) for v in assessment.request.args)
    quotient, remainder = divmod(a, b)
    shown = f"Q = {answer['quotient']}, R = {answer['remainder']}"
    expected = f"Q = {quotient}, R = {remainder}"
    ok = (answer["quotient"], answer["remainder"]) == (int(quotient), int(remainder))
    return ValidationResult(shown, expected, ok, f"SymPy exact integer division: {a} ÷ {b}")


def _check_unit_fraction(assessment: Assessment, answer: Any) -> ValidationResult:
    d = assessment.request.args[0]
    period = int(n_order(10, d))
    repetend = str((10**period - 1) // d).zfill(period)
    exact = sympy.Rational(int(repetend), 10**period - 1) == sympy.Rational(1, d)
    shown_digits = re.sub(r"\D", "", str(answer["recurring_decimal"]).split(".", 1)[1])
    ok = exact and answer["period_length"] == period and shown_digits == (repetend * (len(shown_digits) // period + 1))[: len(shown_digits)]
    return ValidationResult(
        f"0.({shown_digits}), period {answer['period_length']}",
        f"0.({repetend}), period {period}",
        bool(ok),
        f"SymPy: multiplicative order of 10 modulo {d}, and exact Rational(1, {d})",
    )


def _check_s06(assessment: Assessment, answer: Any) -> ValidationResult:
    a, p, b, q = assessment.request.args
    roots = sympy.solve(a * (X + p) - b * (X + q), X)
    return ValidationResult(
        f"x = {_show(answer)}",
        "x = " + ", ".join(str(r) for r in roots),
        len(roots) == 1 and _num(answer) == roots[0],
        "SymPy solve of the equation",
    )


def _check_system(assessment: Assessment, answer: Any) -> ValidationResult:
    args = assessment.request.args
    if assessment.sutra_id == "S07":
        a, b, c, d, e, f = args
    else:
        a, b, c, f = args
        d, e = b, a
    solutions = sympy.solve([a * X + b * Y - c, d * X + e * Y - f], [X, Y], dict=True)
    if len(solutions) != 1 or set(solutions[0]) != {X, Y}:
        return ValidationResult(f"x = {answer['x']}, y = {answer['y']}", "no unique solution", False, "SymPy solve of the system")
    expected = solutions[0]
    ok = _num(answer["x"]) == expected[X] and _num(answer["y"]) == expected[Y]
    return ValidationResult(
        f"x = {_show(answer['x'])}, y = {_show(answer['y'])}",
        f"x = {expected[X]}, y = {expected[Y]}",
        ok,
        "SymPy solve of the system",
    )


def _check_s09(assessment: Assessment, answer: Any) -> ValidationResult:
    a, b, c = assessment.request.args
    roots = sympy.roots(sympy.Poly(X**3 + a * X**2 + b * X + c, X))
    expected = sorted(roots, key=lambda r: float(r))
    got = sorted((_num(r) for r in answer["roots"]), key=lambda r: float(r))
    return ValidationResult(
        "roots = " + ", ".join(str(r) for r in got),
        "roots = " + ", ".join(str(r) for r in expected),
        got == expected,
        "SymPy exact roots of the cubic",
    )


def _check_s10(assessment: Assessment, answer: Any) -> ValidationResult:
    a, b, c, d = assessment.request.args
    _content, factors = sympy.Poly(a * X**3 + b * X**2 + c * X + d, X).factor_list()
    repeated = [(f, m) for f, m in factors if m > 1 and f.degree() == 1]
    if not repeated:
        return ValidationResult(str(answer["repeated_factor"]), "no repeated linear factor", False, "SymPy factorisation over Q")
    factor, multiplicity = repeated[0]
    c1, c0 = factor.all_coeffs()
    expected_root = sympy.Rational(-c0, c1)
    shown_root = sympy.solve(_parse(str(answer["repeated_factor"])), X)
    ok = answer["multiplicity"] == multiplicity and shown_root == [expected_root]
    return ValidationResult(
        f"{answer['repeated_factor']}^{answer['multiplicity']}",
        f"repeated root x = {expected_root}, multiplicity {multiplicity}",
        ok,
        "SymPy factorisation over Q",
    )


def _check_s11(assessment: Assessment, answer: Any) -> ValidationResult:
    from solvers import parse_s11_equation  # the project's own input parser

    parsed = parse_s11_equation(assessment.request.args[0])
    m, n, p = (sympy.Rational(v.numerator, v.denominator) for v in (parsed.m, parsed.n, parsed.p))
    polynomial = sympy.Poly(sympy.expand((X + m + n) ** 4 + (X + m - n) ** 4 - p), X)
    expected = [complex(r) for r in polynomial.nroots(n=30)]
    got = [complex(getattr(r, "numeric_value", r)) for r in answer["roots"]]
    offsets = (complex(m + n), complex(m - n))
    target_value = complex(p)
    residual_ok = True
    for root in got:
        terms = tuple((root + offset) ** 4 for offset in offsets)
        residual = sum(terms) - target_value
        scale = max(1.0, *(abs(term) for term in terms), abs(target_value))
        finite = all(
            isfinite(component)
            for value in (*terms, target_value, residual)
            for component in (value.real, value.imag)
        )
        if not finite or not isfinite(scale) or abs(residual) > 1e-6 * scale:
            residual_ok = False
            break
    covered = all(
        any(
            abs(target - value) <= 1e-6 * max(1.0, abs(target), abs(value))
            for value in got
        )
        for target in expected
    )
    fmt = lambda z: f"{z.real:.6g}" + (f" {'+' if z.imag >= 0 else '−'} {abs(z.imag):.6g}i" if abs(z.imag) > 1e-9 else "")  # noqa: E731
    return ValidationResult(
        "x = " + ", ".join(fmt(z) for z in got),
        "x ≈ " + ", ".join(fmt(z) for z in expected),
        residual_ok and covered,
        "SymPy numeric roots of the expanded quartic; each root substituted back",
    )


def _check_s13(assessment: Assessment, answer: Any) -> ValidationResult:
    left, right = assessment.request.args[0].split("=")
    solutions = sympy.solve(sympy.together(_parse(left) - _parse(right)), X)
    return ValidationResult(
        f"x = {_show(answer)}",
        "x = " + ", ".join(str(s) for s in solutions),
        _num(answer) in solutions,
        "SymPy solve of the rational equation",
    )


def _check_s16_sums(assessment: Assessment, answer: Any) -> ValidationResult:
    solution = assessment.solution
    if solution is None or not isinstance(solution.normalization, Mapping):
        raise ValueError("Structured S16 result is unavailable.")
    data = solution.normalization
    polynomial = sympy.expand(_parse_exact(assessment.request.args[0]))
    at_one, at_minus_one = polynomial.subs(X, 1), polynomial.subs(X, -1)
    reported_sum = _num(data["coefficient_sum"])
    reported_at_minus_one = _num(data["value_at_minus_one"])
    has_x_minus_one = at_one == 0
    has_x_plus_one = at_minus_one == 0
    ok = (
        reported_sum == at_one
        and reported_at_minus_one == at_minus_one
        and data["has_x_minus_one_factor"] is bool(has_x_minus_one)
        and data["has_x_plus_one_factor"] is bool(has_x_plus_one)
        and answer == data["answer"]
    )
    indicators = (
        f"x - 1 factor={has_x_minus_one}; "
        f"x + 1 factor={has_x_plus_one}"
    )
    return ValidationResult(
        str(answer),
        f"P(1) = {at_one}, P(-1) = {at_minus_one}; {indicators}",
        ok,
        "SymPy evaluation at ±1 compared with the reported sum and factor indicators",
    )


def _check_s16_verify(assessment: Assessment, answer: Any) -> ValidationResult:
    solution = assessment.solution
    if solution is None or not isinstance(solution.normalization, Mapping):
        raise ValueError("Structured S16 result is unavailable.")
    data = solution.normalization
    factors, polynomial = assessment.request.args
    product = sympy.expand(_parse_exact(factors))
    claimed = sympy.expand(_parse_exact(polynomial))
    factor_sum_product = product.subs(X, 1)
    polynomial_sum = claimed.subs(X, 1)
    reported_product = _polynomial_from_ascending(data["expanded_product"])
    expansion_matches = sympy.Poly(product, X) == sympy.Poly(claimed, X)
    sutra_match = factor_sum_product == polynomial_sum
    ok = (
        reported_product == sympy.Poly(product, X)
        and _num(data["factor_sum_product"]) == factor_sum_product
        and _num(data["polynomial_sum"]) == polynomial_sum
        and data["sutra_match"] is bool(sutra_match)
        and data["expansion_match"] is bool(expansion_matches)
        and expansion_matches
        and sutra_match
        and answer == data["answer"]
    )
    return ValidationResult(
        str(answer),
        (
            f"Expanded product: {_pretty(product)}; "
            f"factor-sum product = {factor_sum_product}; polynomial sum = {polynomial_sum}"
        ),
        bool(ok),
        "SymPy exact expansion and coefficient-sum comparison",
    )


def _check_s16_known(assessment: Assessment, answer: Any) -> ValidationResult:
    solution = assessment.solution
    if solution is None or not isinstance(solution.normalization, Mapping):
        raise ValueError("Structured S16 result is unavailable.")
    data = solution.normalization
    polynomial_text, factor_text = assessment.request.args
    polynomial = sympy.Poly(_parse_exact(polynomial_text), X)
    factor = sympy.Poly(_parse_exact(factor_text), X)
    quotient, remainder = sympy.div(polynomial, factor)
    shown_quotient = sympy.Poly(_parse_exact(data["quotient_display"]), X)
    constructed_product = _polynomial_from_ascending(data["constructed_product"])
    factor_sum = factor.as_expr().subs(X, 1)
    polynomial_sum = polynomial.as_expr().subs(X, 1)
    quotient_sum = quotient.as_expr().subs(X, 1)
    sutra_match = factor_sum * quotient_sum == polynomial_sum
    expansion_matches = sympy.expand(factor.as_expr() * shown_quotient.as_expr()) == polynomial.as_expr()
    ok = (
        remainder.is_zero
        and shown_quotient == quotient
        and constructed_product == polynomial
        and _num(data["known_factor_sum"]) == factor_sum
        and _num(data["quotient_sum"]) == quotient_sum
        and _num(data["polynomial_sum"]) == polynomial_sum
        and data["sutra_match"] is bool(sutra_match)
        and data["expansion_match"] is bool(expansion_matches)
        and sutra_match
        and expansion_matches
        and answer == data["answer"]
    )
    return ValidationResult(
        str(answer),
        f"quotient {_pretty(quotient.as_expr())}, remainder {_pretty(remainder.as_expr())}",
        bool(ok),
        "SymPy exact polynomial division and reconstruction",
    )


def _check_s17(assessment: Assessment, answer: Any) -> ValidationResult:
    solution = assessment.solution
    if solution is None or not isinstance(solution.normalization, Mapping):
        raise ValueError("Structured S17 result is unavailable.")
    data = solution.normalization
    factors_text, expanded_text = assessment.request.args
    product = sympy.expand(_parse_exact(factors_text))
    factors = data["factors"]
    if not isinstance(factors, (tuple, list)) or not 2 <= len(factors) <= 12:
        raise ValueError("Structured S17 factor list is unavailable or invalid.")
    factor_expressions = []
    for factor in factors:
        if not isinstance(factor, (tuple, list)) or len(factor) != 2:
            raise ValueError("Invalid structured S17 linear factor.")
        slope, constant = (_num(value) for value in factor)
        if slope == 0:
            raise ValueError("Structured S17 factors must be linear.")
        factor_expressions.append(slope * X + constant)
    structured_product = sympy.Poly(
        sympy.expand(sympy.prod(factor_expressions)), X
    )
    reported_product = _polynomial_from_ascending(data["factor_product"])
    input_poly = sympy.Poly(product, X)
    reported_expansion = sympy.Poly(
        _parse_exact(data["expanded_polynomial"]), X
    )
    if expanded_text is None:
        claimed = product
    else:
        claimed = sympy.expand(_parse_exact(expanded_text))
    reported_supplied = sympy.Poly(
        _parse_exact(data["supplied_polynomial"]), X
    )
    expansion_matches = sympy.Poly(product, X) == sympy.Poly(claimed, X)
    derivatives = data["derivative_coefficients"]
    relationships = data["relationship_coefficients"]
    records = data["derivatives"]
    sympy_checks = data["sympy_checks"]
    count = len(factors)
    if not (
        isinstance(derivatives, (tuple, list))
        and isinstance(relationships, (tuple, list))
        and isinstance(records, (tuple, list))
        and isinstance(sympy_checks, (tuple, list))
        and len(derivatives) == len(relationships) == len(records) == len(sympy_checks) == count
        and len(solution.polynomial_derivatives) == count
    ):
        raise ValueError("Structured S17 derivative trace is incomplete.")

    derivative_checks = []
    for order in range(1, count + 1):
        expected = sympy.Poly(sympy.diff(product, X, order), X)
        reported_derivative = _polynomial_from_ascending(derivatives[order - 1])
        reported_relationship = _polynomial_from_ascending(relationships[order - 1])
        record = records[order - 1]
        record_derivative = _polynomial_from_ascending(record["derivative"])
        record_relationship = _polynomial_from_ascending(record["relationship"])
        solution_derivative = _polynomial_from_ascending(
            solution.polynomial_derivatives[order - 1]
        )
        derivative_checks.append(
            expected == reported_derivative
            and expected == reported_relationship
            and expected == record_derivative
            and expected == record_relationship
            and expected == solution_derivative
            and record["order"] == order
            and record["relationship_matches"] is True
            and sympy_checks[order - 1] is True
        )
    structured_claim_matches = answer == data["result"]
    verified = (
        structured_product == input_poly
        and reported_product == input_poly
        and reported_expansion == input_poly
        and reported_supplied == sympy.Poly(claimed, X)
        and expansion_matches
        and data["expansion_matches"] is bool(expansion_matches)
        and all(derivative_checks)
        and structured_claim_matches
    )
    orders = ", ".join(str(order) for order, matched in enumerate(derivative_checks, 1) if matched)
    checked_orders = f"derivative orders {orders}" if orders else "no derivative orders"
    return ValidationResult(
        str(answer),
        (
            f"Expanded product: {_pretty(product)}; {checked_orders} independently "
            f"match the reported derivatives and factor identities"
        ),
        bool(verified),
        "SymPy exact expansion and differentiation of every supplied factor order",
    )


_HANDLERS = {
    "S02": _check_arithmetic, "S03": _check_arithmetic, "S05": _check_arithmetic,
    "S14": _check_arithmetic, "S15": _check_arithmetic,
    "S04": _check_division, "S12": _check_unit_fraction, "S06": _check_s06,
    "S07": _check_system, "S08": _check_system, "S09": _check_s09, "S10": _check_s10,
    "S11": _check_s11, "S13": _check_s13, "S17": _check_s17,
}
_S16 = {
    "coefficient_sum_check": _check_s16_sums,
    "verify_factorization": _check_s16_verify,
    "complete_known_factor": _check_s16_known,
}


def validate(assessment: Assessment, explanation: Any) -> ValidationResult:
    """Cross-check the sutra's result; never raises."""
    answer = explanation.final_answer
    try:
        if assessment.sutra_id == "S16":
            handler = _S16[assessment.request.method]
        else:
            handler = _HANDLERS[assessment.sutra_id]
        return handler(assessment, answer)
    except Exception as error:  # noqa: BLE001 - reported as "not checked", never as a pass
        return ValidationResult(
            str(answer),
            "Not available",
            None,
            "SymPy",
            f"The independent check could not be completed ({type(error).__name__}).",
        )
