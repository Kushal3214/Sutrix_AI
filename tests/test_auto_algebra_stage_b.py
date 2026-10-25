"""Phase 2, stage B: S06 (linear factor), S07 and S08 (two linear equations)."""

import random

import pytest

from auto import AutoContext, PatternKind, Status, analyze
from auto.algebra import detect_algebraic
from auto.detector import detect
from main import build_pipeline, check_sutra_applicability

CTX = AutoContext(check_sutra_applicability, build_pipeline)


def ids(items):
    return [item.sutra_id for item in items]


def answer(item):
    sanskrit, mathematics, _solver, generator = build_pipeline(item.sutra_id)
    return generator.generate(sanskrit, mathematics, item.solution).final_answer


@pytest.mark.parametrize(
    "text, operands",
    [("3(x+7) = 5(x+7)", (3, 7, 5, 7)), ("3 (x + 7) = 5 (x + 7)", (3, 7, 5, 7)),
     ("(x+7)=3(x-2)", (1, 7, 3, -2)), ("-2(x-4)=5(x-4)", (-2, -4, 5, -4)),
     ("3*(x+7)=5*(x+7)", (3, 7, 5, 7)), ("2(x)=3(x)", (2, 0, 3, 0))],
)
def test_linear_factor_equation_detection(text, operands):
    patterns = detect(text).patterns
    assert [(p.kind, p.operands) for p in patterns] == [(PatternKind.LINEAR_FACTOR_EQUATION, operands)]


@pytest.mark.parametrize(
    "text, operands",
    [("2x + 3y = 12, 4x + y = 14", (2, 3, 12, 4, 1, 14)), ("2x+3y=4; x-y=1", (2, 3, 4, 1, -1, 1)),
     ("2x+3y=5 and x-y=1", (2, 3, 5, 1, -1, 1)), ("y + 2x = 5, -x + y = 1", (2, 1, 5, -1, 1, 1)),
     ("x - y = -3, x + y = 7", (1, -1, -3, 1, 1, 7))],
)
def test_linear_system_detection(text, operands):
    patterns = detect(text).patterns
    assert [(p.kind, p.operands) for p in patterns] == [(PatternKind.LINEAR_SYSTEM, operands)]


@pytest.mark.parametrize(
    "text, fragment",
    [("2x+3y=4, x-y=1, x+y=2", "exactly two"), ("x + y = 3", "no unique solution"),
     ("2x + 3 = 7", "algebraic"), ("2x+3y=z, x=1", "algebraic"), ("hello x", "algebraic"),
     ("x*y = 3, x + y = 1", "algebraic"), ("2x+3y=4, x-y=", "algebraic")],
)
def test_unsupported_algebra_is_explained(text, fragment):
    result = detect(text)
    assert not result.patterns
    assert fragment in " ".join(result.unsupported).lower()


def test_s06_only_when_the_factor_really_is_shared():
    ok = analyze("3(x+7) = 5(x+7)", CTX)
    assert ids(ok.applicable) == ["S06"] and ok.recommended.sutra_id == "S06"
    assert answer(ok.recommended) == -7
    for text, fragment in [("3(x+7) = 5(x+2)", "identical"), ("3(x+7) = 3(x+7)", "A must not be equal"),
                           ("0(x+1) = 2(x+1)", "non-zero")]:
        result = analyze(text, CTX)
        assert result.applicable == () and result.recommended is None
        assert fragment in result.rejected[0].reason


def test_s07_and_s08_are_assessed_independently_on_the_same_system():
    s08 = analyze("3x+2y=7, 2x+3y=8", CTX)
    assert ids(s08.applicable) == ["S08"] and s08.recommended.sutra_id == "S08"
    assert answer(s08.applicable[0]) == {"x": 1, "y": 2}
    assert "S07" in ids(s08.rejected)

    s07 = analyze("3x+2y=12, 6x+5y=24", CTX)
    assert ids(s07.applicable) == ["S07"]
    assert answer(s07.applicable[0]) == {"x": 4, "y": 0}
    assert "swap" in next(a.reason for a in s07.rejected if a.sutra_id == "S08")


def test_neither_system_sutra_is_recommended_when_neither_applies():
    for text in ("2x + 3y = 12, 4x + y = 14", "x+y=5, 2x+2y=10", "4x+y=8, 3x+5y=0"):
        result = analyze(text, CTX)
        assert result.applicable == () and result.recommended is None
        assert {a.sutra_id for a in result.rejected} == {"S07", "S08"}


def test_s08_format_requirement_is_reported_before_the_solver_runs():
    item = next(a for a in analyze("2x+3y=12, 4x+y=14", CTX).rejected if a.sutra_id == "S08")
    assert item.status is Status.NOT_APPLICABLE and item.solution is None
    assert "(2, 3)" in item.reason and "(4, 1)" in item.reason


def test_randomised_independent_validation_of_s06_s07_s08():
    rng = random.Random(1022)
    for _ in range(300):
        a, p, b, q = (rng.randint(-9, 9) for _ in range(4))
        result = analyze(f"{a}(x{p:+d}) = {b}(x{q:+d})", CTX)
        expect = a != 0 and b != 0 and p == q and a != b
        assert ("S06" in ids(result.applicable)) == expect
        for item in result.applicable:
            x = answer(item)
            assert a * (x + p) == b * (x + q)

    def eq(a, b, c):
        return f"{a}x{b:+d}y={c}"

    applicable_counts = {"S07": 0, "S08": 0}

    def check(a, b, c, d, e, f):
        system = f"{eq(a, b, c)}, {eq(d, e, f)}"
        result = analyze(system, CTX)
        assert result.detection.patterns, system  # always reaches the assessment stage
        assert not any(x.status is Status.ERROR for x in result.assessments)
        for item in result.applicable:
            x, y = answer(item)["x"], answer(item)["y"]
            assert a * x + b * y == c and d * x + e * y == f, system
            applicable_counts[item.sutra_id] += 1
        if "S08" in ids(result.applicable):
            assert (d, e) == (b, a)
        if "S07" in ids(result.applicable):
            assert a * f == c * d
        assert result.recommended is None or result.recommended.sutra_id == ids(result.applicable)[0]

    for _ in range(400):  # unconstrained: mostly rejections
        check(*(rng.randint(-9, 9) for _ in range(6)))
    for _ in range(300):  # constructed S08-shaped: second equation swaps coefficients
        a, b, x0, y0 = (rng.randint(-9, 9) for _ in range(4))
        check(a, b, a * x0 + b * y0, b, a, b * x0 + a * y0)
    for _ in range(300):  # constructed S07-shaped: y = 0
        a, b, d, e, x0 = (rng.randint(-9, 9) for _ in range(5))
        check(a, b, a * x0, d, e, d * x0)
    assert applicable_counts["S08"] >= 50 and applicable_counts["S07"] >= 50, applicable_counts
