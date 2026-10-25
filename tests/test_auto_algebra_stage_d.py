"""Phase 2, stage D: S11 (symmetric fourth powers) and S13 (reciprocal equation)."""

import random
from fractions import Fraction

import pytest
import sympy

from auto import AutoContext, PatternKind, Status, analyze
from auto.detector import detect
from main import build_pipeline, check_sutra_applicability

CTX = AutoContext(check_sutra_applicability, build_pipeline)
X = sympy.Symbol("x")


def ids(items):
    return [item.sutra_id for item in items]


def answer(item):
    sanskrit, mathematics, _solver, generator = build_pipeline(item.sutra_id)
    return generator.generate(sanskrit, mathematics, item.solution).final_answer


def lin(c):
    return "x" if c == 0 else f"x{c:+d}"


def s13_text(a, d):
    A, B, C, D = (lin(a + k * d) for k in range(4))
    return f"1/(({A})({B})) + 1/(({A})({C})) = 1/(({A})({D})) + 1/(({B})({C}))"


S13_OK = "1/((x+2)(x+3)) + 1/((x+2)(x+4)) = 1/((x+2)(x+5)) + 1/((x+3)(x+4))"


def test_shapes_are_detected_without_judging_them():
    for text, kind in [("(x+7)^4 + (x+5)^4 = 706", PatternKind.FOURTH_POWER_EQUATION),
                       ("(x+7)^4 + (2x+5)^4 = 706", PatternKind.FOURTH_POWER_EQUATION),
                       ("(x + 0.5)^4 + (x - 0.5)^4 = 1", PatternKind.FOURTH_POWER_EQUATION),
                       (S13_OK, PatternKind.RECIPROCAL_EQUATION),
                       ("1/((x+1)(x+3)) + 1/((x+1)(x+4)) = 1/((x+1)(x+5)) + 1/((x+3)(x+4))",
                        PatternKind.RECIPROCAL_EQUATION)]:
        assert [p.kind for p in detect(text).patterns] == [kind], text


def test_s11_valid_and_invalid_inputs():
    ok = analyze("(x+7)^4 + (x+5)^4 = 706", CTX)
    assert ids(ok.applicable) == ["S11"] and ok.recommended.sutra_id == "S11"
    assert "m = 6" in ok.recommended.reason and "n = 1" in ok.recommended.reason
    for text in ("(x+7)^4 + (2x+5)^4 = 706", "(x+7)^4 + (x+5)^4 = x"):
        result = analyze(text, CTX)
        assert result.applicable == () and result.recommended is None
        assert result.rejected and result.rejected[0].sutra_id == "S11"
        assert result.rejected[0].status is Status.NOT_APPLICABLE
    incomplete = analyze("(x+7)^4 + (x+5)^4 =", CTX)  # no right-hand side: not an equation
    assert incomplete.assessments == () and incomplete.detection.unsupported


def test_s11_other_powers_are_unsupported_not_guessed():
    result = detect("(x+7)^3 + (x+5)^3 = 706")
    assert not result.patterns and result.unsupported


def test_s13_valid_and_invalid_inputs():
    ok = analyze(S13_OK, CTX)
    assert ids(ok.applicable) == ["S13"] and ok.recommended.sutra_id == "S13"
    assert answer(ok.recommended) == Fraction(-13, 3)
    for text, fragment in [
        ("1/((x+1)(x+3)) + 1/((x+1)(x+4)) = 1/((x+1)(x+5)) + 1/((x+3)(x+4))", "arithmetic progression"),
        ("1/((x+1)(x+2)) + 1/((x+1)(x+3)) = 1/((x+1)(x+2)) + 1/((x+2)(x+3))", "distinct"),
        ("1/(x^2+x+1) + 1/(x^2+3x+1) = 1/(x^2+5x+1) + 1/(x^2+4x+1)", "linear factors"),
    ]:
        result = analyze(text, CTX)
        assert result.applicable == () and result.recommended is None
        assert fragment in result.rejected[0].reason


def test_randomised_s11_roots_match_the_expanded_quartic():
    rng = random.Random(1111)
    for _ in range(120):
        m, n, p = rng.randint(-9, 9), rng.randint(0, 6), rng.randint(-50, 2000)
        first, second = m + n, m - n
        text = f"({lin(first)})^4 + ({lin(second)})^4 = {p}"
        result = analyze(text, CTX)
        assert [a.sutra_id for a in result.applicable] == ["S11"], text
        expected = sympy.Poly(sympy.expand((X + first) ** 4 + (X + second) ** 4 - p), X).nroots(n=30)
        got = [complex(getattr(r, "numeric_value", r)) for r in answer(result.applicable[0])["roots"]]
        for value in got:  # every reported root satisfies the original equation
            residual = (value + first) ** 4 + (value + second) ** 4 - p
            assert abs(residual) < 1e-6 * (1 + abs(value) ** 4), text
        for target in expected:  # and every true root is reported (as a set)
            assert any(abs(complex(target) - value) < 1e-6 for value in got), text


def test_randomised_s13_matches_sympy_solve_and_rejects_non_progressions():
    rng = random.Random(1313)
    accepted = 0
    for _ in range(80):
        a, d = rng.randint(-6, 6), rng.choice([-3, -2, -1, 1, 2, 3])
        text = s13_text(a, d)
        result = analyze(text, CTX)
        assert ids(result.applicable) == ["S13"], text
        value = sympy.Rational(answer(result.applicable[0]).numerator, answer(result.applicable[0]).denominator)
        expression = sympy.sympify(
            "1/(({0})*({1})) + 1/(({0})*({2})) - 1/(({0})*({3})) - 1/(({1})*({2}))".format(
                *(lin(a + k * d) for k in range(4))
            ),
            locals={"x": X},
        )
        assert sympy.simplify(expression.subs(X, value)) == 0, text
        assert value in sympy.solve(expression, X), text
        accepted += 1
    assert accepted == 80

    for _ in range(60):
        a = rng.randint(-5, 5)
        offsets = sorted(rng.sample(range(0, 9), 4))
        if offsets[1] - offsets[0] == offsets[2] - offsets[1] == offsets[3] - offsets[2]:
            continue
        A, B, C, D = (lin(a + o) for o in offsets)
        text = f"1/(({A})({B})) + 1/(({A})({C})) = 1/(({A})({D})) + 1/(({B})({C}))"
        result = analyze(text, CTX)
        assert result.applicable == () and result.recommended is None, text
        assert not any(x.status is Status.ERROR for x in result.assessments)
