"""Phase 2, stage C: polynomial shapes with S09, S10 and the S16 coefficient-sum check."""

import random

import pytest
import sympy

from auto import AutoContext, PatternKind, Status, analyze
from auto.algebra import parse_integer_polynomial, polynomial_display
from auto.detector import detect
from main import build_pipeline, check_sutra_applicability
from solvers.gunitasamuccaya_solver import _parse_polynomial as s16_parse

CTX = AutoContext(check_sutra_applicability, build_pipeline)
X = sympy.Symbol("x")


def ids(items):
    return [item.sutra_id for item in items]


def answer(item):
    sanskrit, mathematics, _solver, generator = build_pipeline(item.sutra_id)
    return generator.generate(sanskrit, mathematics, item.solution).final_answer


def expand(*factors):
    return sympy.Poly(sympy.expand(sympy.prod(factors)), X).all_coeffs()  # descending


def cubic_text(coeffs_desc):
    a, b, c, d = coeffs_desc
    return f"{a}x^3 {b:+d}x^2 {c:+d}x {d:+d} = 0".replace("+", "+ ").replace("-", "- ")


def cubic_text_simple(coeffs_desc):
    a, b, c, d = (int(v) for v in coeffs_desc)
    return f"{a}x^3+({b})x^2+({c})x+({d})"


def typed(coeffs_desc):
    a, b, c, d = (int(v) for v in coeffs_desc)
    return f"{a}x^3{b:+d}x^2{c:+d}x{d:+d}=0"


@pytest.mark.parametrize(
    "text, kind, coefficients",
    [("x^3 - 6x^2 + 11x - 6 = 0", PatternKind.POLYNOMIAL_EQUATION, (-6, 11, -6, 1)),
     ("x³−6x²+11x−6=0", PatternKind.POLYNOMIAL_EQUATION, (-6, 11, -6, 1)),
     ("0 = x^2 - 3x + 2", PatternKind.POLYNOMIAL_EQUATION, (2, -3, 1)),
     ("x^3+6x^2+11x+6", PatternKind.POLYNOMIAL_EXPRESSION, (6, 11, 6, 1)),
     ("2*x^3 - x + 5", PatternKind.POLYNOMIAL_EXPRESSION, (5, -1, 0, 2)),
     ("x^2 + x^2 + 1", PatternKind.POLYNOMIAL_EXPRESSION, (1, 0, 2))],
)
def test_polynomial_detection(text, kind, coefficients):
    patterns = detect(text).patterns
    assert [(p.kind, p.operands) for p in patterns] == [(kind, coefficients)]


def test_nonzero_right_hand_side_is_moved_left_and_the_move_is_disclosed():
    result = detect("x^3 - 3x^2 - x = -3")
    assert result.patterns[0].operands == (3, -1, -3, 1)
    assert result.patterns[0].texts == ("x^3 - 3x^2 - x + 3",)
    assert "Moved -3 to the left" in result.notes[0]


@pytest.mark.parametrize(
    "text, fragment",
    [("x^13 + 1 = 0", "degree above"), ("x + 5", "below 2"), ("x^2 = 4x - 3", "move all terms"),
     ("x^2 + 0.5x + 1 = 0", "algebraic"), ("x^2 + 3x + = 0", "algebraic")],
)
def test_unsupported_polynomials_are_explained(text, fragment):
    result = detect(text)
    assert not result.patterns
    assert fragment in " ".join(result.unsupported).lower()


def test_polynomial_parser_agrees_with_the_s16_solvers_own_parser():
    rng = random.Random(33)
    for _ in range(400):
        degree = rng.randint(2, 8)
        coefficients = [rng.randint(-12, 12) for _ in range(degree)] + [rng.choice([1, 2, -3, 5])]
        text = polynomial_display(tuple(coefficients))
        assert parse_integer_polynomial(text) == tuple(coefficients)
        assert tuple(int(v) for v in s16_parse(text)) == tuple(coefficients)


def test_s09_s10_only_assessed_for_cubics():
    result = analyze("x^4 - 1 = 0", CTX)
    assert {a.sutra_id for a in result.assessments} == {"S16"}
    quadratic = analyze("x^2 - 3x + 2 = 0", CTX)
    assert {a.sutra_id for a in quadratic.assessments} == {"S16"}


def test_cubic_equation_with_all_three_sutras_ranks_specific_first():
    result = analyze("x^3 - 3x^2 + 3x - 1 = 0", CTX)
    assert ids(result.applicable) == ["S09", "S10", "S16"]
    assert result.recommended.sutra_id == "S09" and not result.ambiguous


@pytest.mark.parametrize(
    "text, rejected_id, fragment",
    [("x^3 - 3x^2 - x + 3", "S09", "solves equations"),
     ("2x^3 - 6x^2 + 6x - 2 = 0", "S09", "monic"),
     ("x^3 - 6x^2 + 11x - 6 = 0", "S10", "no repeated linear factor"),
     ("x^3 + x + 1 = 0", "S09", "not applicable")],
)
def test_rejections_name_the_actual_reason(text, rejected_id, fragment):
    result = analyze(text, CTX)
    reason = next(a.reason for a in result.rejected if a.sutra_id == rejected_id)
    assert fragment in reason.lower()
    assert rejected_id not in ids(result.applicable)


def test_s16_is_offered_as_a_labelled_general_check_not_a_root_finder():
    result = analyze("x^2 - 3x + 2 = 0", CTX)
    item = result.recommended
    assert item.sutra_id == "S16" and item.request.operation == "Coefficient-sum check"
    assert "not a root-finder" in item.reason
    assert answer(item).startswith("Coefficient sum = 0")


def test_randomised_independent_validation_cubics():
    rng = random.Random(909)
    counts = {"S09": 0, "S10": 0}

    def rational_roots(poly):
        """{root: multiplicity} of the linear factors over Q (exact, no complex numbers)."""
        _content, factors = poly.factor_list()
        found = {}
        for factor, multiplicity in factors:
            if factor.degree() == 1:
                c1, c0 = factor.all_coeffs()
                found[sympy.Rational(-c0, c1)] = multiplicity
        return found

    def integer_roots(coeffs_desc):
        found = rational_roots(sympy.Poly(coeffs_desc, X))
        expanded = sorted(root for root, m in found.items() for _ in range(m))
        return expanded if len(expanded) == 3 else None

    def s09_oracle(coeffs_desc):
        if coeffs_desc[0] != 1:
            return False
        roots = integer_roots(coeffs_desc)
        if roots is None or not all(r.is_integer for r in roots):
            return False
        return roots[1] - roots[0] == roots[2] - roots[1]

    def s10_oracle(coeffs_desc):
        return coeffs_desc[0] != 0 and sympy.discriminant(sympy.Poly(coeffs_desc, X)) == 0

    def check(coeffs_desc):
        coeffs_desc = [int(v) for v in coeffs_desc]
        text = typed(coeffs_desc)
        result = analyze(text, CTX)
        assert result.detection.patterns, text
        assert not any(x.status is Status.ERROR for x in result.assessments), text
        found = set(ids(result.applicable))
        assert ("S09" in found) == s09_oracle(coeffs_desc), text
        assert ("S10" in found) == s10_oracle(coeffs_desc), text
        assert "S16" in found
        poly = sympy.Poly(coeffs_desc, X)
        for item in result.applicable:
            value = answer(item)
            if item.sutra_id == "S09":
                counts["S09"] += 1
                assert set(value["roots"]) == {int(r) for r in integer_roots(coeffs_desc)}
                assert all(poly.eval(r) == 0 for r in value["roots"])
            elif item.sutra_id == "S10":
                counts["S10"] += 1
                repeated = {r: m for r, m in rational_roots(poly).items() if m > 1}
                assert value["multiplicity"] == max(repeated.values())
                factor_root = sympy.solve(sympy.sympify(value["repeated_factor"].replace("^", "**")), X)[0]
                assert factor_root in repeated
            else:
                assert ("x - 1 is indicated" in value) == (poly.eval(1) == 0)
                assert ("x + 1 is indicated" in value) == (poly.eval(-1) == 0)
        assert result.recommended is None or result.recommended.sutra_id == ids(result.applicable)[0]

    for _ in range(200):  # arbitrary cubics
        check([rng.choice([1, 1, 2, -3]), *(rng.randint(-9, 9) for _ in range(3))])
    for _ in range(150):  # symmetric-root monic cubics -> S09 shaped
        h, s = rng.randint(-6, 6), rng.randint(0, 5)
        check(expand(X - (h - s), X - h, X - (h + s)))
    for _ in range(150):  # repeated-factor cubics -> S10 shaped
        a, r, t = rng.choice([1, 2, -1, 3]), rng.randint(-6, 6), rng.randint(-6, 6)
        check(expand(a * (X - r) ** 2, X - t))
    assert counts["S09"] >= 100 and counts["S10"] >= 100, counts


def test_randomised_s16_sum_check_on_any_degree():
    rng = random.Random(404)
    for _ in range(150):
        degree = rng.randint(2, 7)
        coefficients = tuple(rng.randint(-5, 5) for _ in range(degree)) + (rng.choice([1, 2, -1]),)
        text = polynomial_display(coefficients)
        result = analyze(text, CTX)
        item = next(a for a in result.applicable if a.sutra_id == "S16")
        poly = sympy.Poly(list(reversed(coefficients)), X)
        value = answer(item)
        assert ("x - 1 is indicated" in value) == (poly.eval(1) == 0), text
        assert ("x + 1 is indicated" in value) == (poly.eval(-1) == 0), text
