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
from dataclasses import dataclass
from fractions import Fraction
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
    scale = lambda z: 1 + abs(z) ** 4  # noqa: E731
    residual_ok = all(abs(complex(polynomial.eval(z))) < 1e-6 * scale(z) for z in got)
    covered = all(any(abs(target - z) < 1e-6 for z in got) for target in expected)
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
    polynomial = sympy.expand(_parse(assessment.request.args[0]))
    at_one, at_minus_one = polynomial.subs(X, 1), polynomial.subs(X, -1)
    text = str(answer)
    ok = ("x - 1 is indicated" in text) == (at_one == 0) and ("x + 1 is indicated" in text) == (at_minus_one == 0)
    return ValidationResult(
        text.split(";")[0] if ";" in text else text,
        f"P(1) = {at_one}, P(−1) = {at_minus_one}",
        ok,
        "SymPy evaluation of the polynomial at 1 and −1",
    )


def _check_s16_verify(assessment: Assessment, answer: Any) -> ValidationResult:
    factors, polynomial = assessment.request.args
    product, claimed = sympy.expand(_parse(factors)), sympy.expand(_parse(polynomial))
    return ValidationResult(
        "Claim verified",
        f"Expanded product: {_pretty(product)}",
        sympy.expand(product - claimed) == 0,
        "SymPy exact expansion of the factors compared with the stated polynomial",
    )


def _check_s16_known(assessment: Assessment, answer: Any) -> ValidationResult:
    polynomial_text, factor_text = assessment.request.args
    quotient, remainder = sympy.div(sympy.Poly(_parse(polynomial_text), X), sympy.Poly(_parse(factor_text), X))
    found = re.fullmatch(r".* = \((.*)\)\((.*)\)", str(answer))
    if found is None:
        return ValidationResult(str(answer), _pretty(quotient.as_expr()), None, "SymPy polynomial division", "The solver's answer text could not be read for comparison.")
    shown_quotient = _parse(found.group(2))
    ok = remainder.is_zero and sympy.expand(shown_quotient - quotient.as_expr()) == 0
    return ValidationResult(
        f"quotient {found.group(2)}",
        f"quotient {_pretty(quotient.as_expr())}, remainder {_pretty(remainder.as_expr())}",
        bool(ok),
        "SymPy exact polynomial division",
    )


def _check_s17(assessment: Assessment, answer: Any) -> ValidationResult:
    factors_text, expanded_text = assessment.request.args
    product = sympy.expand(_parse(factors_text))
    count = len(re.findall(r"\(", factors_text))
    consistent = sympy.Poly(product, X).degree() == count
    if expanded_text is None:
        return ValidationResult(
            f"{count} factors verified",
            f"Expanded product: {_pretty(product)} (degree {sympy.Poly(product, X).degree()})",
            consistent,
            "SymPy exact expansion of the supplied factors",
        )
    claimed = sympy.expand(_parse(expanded_text))
    return ValidationResult(
        "Expansion verified",
        f"Expanded product: {_pretty(product)}",
        consistent and sympy.expand(product - claimed) == 0,
        "SymPy exact expansion compared with the stated polynomial",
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
