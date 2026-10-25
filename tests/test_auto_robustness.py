"""Malformed, hostile and oversized inputs must be handled without errors or false recommendations."""

import random
import time

import pytest

from auto import AutoContext, Status, analyze
from auto.detector import MAX_TEXT_LENGTH, detect
from main import build_pipeline, check_sutra_applicability

CTX = AutoContext(check_sutra_applicability, build_pipeline)


def check_invariants(text):
    result = analyze(text, CTX)
    detection = result.detection
    assert bool(detection.patterns) != bool(detection.unsupported), repr(text)
    assert not any(a.status is Status.ERROR for a in result.assessments), repr(text)
    if result.recommended is not None:
        assert result.recommended.applicable and result.recommended in result.applicable
        assert result.recommended.solution.verification.verified
        assert not result.ambiguous
    for item in result.applicable:
        assert item.solution is not None and item.solution.verification.verified, repr(text)
    for item in result.rejected:
        assert item.solution is None and item.reason, repr(text)
    if not detection.patterns:
        assert result.assessments == () and result.recommended is None
    return result


MALFORMED = [
    "", " ", "\t", "\n", "=", "= 0", "==", "x==1", "x=", "(", ")", "()", "()()", "(x+1)(", "((x+1))(x+2)",
    "(x+1)(x+2))", "x^2+", "+", "-", "x^", "x^^2", "^2", "x^2 = ", "x^2 = = 0", "x^-2 + 1 = 0",
    "(x+1)(x+2) = ", "(x+1)(x+2) = (x+3)", "(x)(x)(x)", "((((x))))((x))", "1/(", "1/()", "1//2",
    "x/0", "(x+1)/(x-1)", "(x+1)/0", "(x^3+1)/(0)", "x^3+6x^2+11x+6 ÷", "÷ (x+1)", "divided by",
    "2x+3y=4,", ",2x+3y=4", ",,", ";;", "and", "x and y", "2x+3y=4 and", "2x+3y=4 and and x-y=1",
    "0x+0y=0, 0x+0y=0", "x+y=1, x+y=1", "x+y=1, x+y=2", "x=1, y=2", "2x=4, 3y=9",
    "x²−5x+6=0", "x³ + 6x² + 11x + 6", "٣x+1", "x" * 150, "(" * 60 + "x" + ")" * 60,
    "9" * 150, "x^" + "9" * 40, "(x+" + "9" * 60 + ")(x+1)", "1" + "0" * 60 + " × 7",
    "x^3 + 6x^2 + 11x + 6 = 0\x00", "😀", "x + 😀", "x^2\n+ 1 = 0", "(x+1)\t(x+2)",
    "__import__('os')", "(x+1)(__import__('os'))", "x**999999999", "(x+1)**999999999",
    "(x^99999)(x+1)", "(x^99999)(x+1) = x^3", "1/(x)(x)(x) = 1/(x)",
    "(x+7)^4 + (x+5)^4 = ", "(x+7)^4 + (x+5)^4 = 1e999", "(x+7)^4 + (x+5)^4 = 706 = 706",
    "(x+7)^4 + (x+5)^4 = 99999999999999999999999999999999999999999999",
    "(x+1/2)^4 + (x-1/2)^4 = 1", "(x+1/0)^4 + (x+5)^4 = 706",
]


@pytest.mark.parametrize("text", MALFORMED, ids=[f"m{i}" for i in range(len(MALFORMED))])
def test_malformed_inputs_never_raise_and_never_recommend_falsely(text):
    check_invariants(text)


def test_every_unsupported_message_is_nonempty_and_specific():
    for text in ("x^2 = 4x - 3", "x + y = 3", "(x+1)^2", "hello x", "x^13+1=0", "2x+3=7"):
        result = detect(text)
        assert result.unsupported and all(len(m) > 20 for m in result.unsupported), text


def test_oversized_text_is_refused_before_any_parsing():
    result = analyze("x" * (MAX_TEXT_LENGTH + 1), CTX)
    assert result.assessments == () and "longer than" in result.detection.unsupported[0]


def test_randomised_garbage_over_the_algebra_alphabet():
    rng = random.Random(20261022)
    pieces = ["x", "y", "x^2", "x^3", "x^4", "(", ")", "+", "-", "*", "/", "=", ",", ";", " ", "0", "1", "2",
              "3", "7", "12", "(x+1)", "(x-2)", "(2x+3)", "1/(x+1)", " and ", " ÷ ", "²", "³", "^4", "."]
    for _ in range(1500):
        text = "".join(rng.choice(pieces) for _ in range(rng.randint(1, 14)))
        check_invariants(text)


def test_randomised_garbage_near_valid_shapes():
    rng = random.Random(77)
    seeds = ["3(x+7) = 5(x+7)", "2x+3y=12, 4x+y=14", "x^3 - 3x^2 - x + 3 = 0", "(x+7)^4 + (x+5)^4 = 706",
             "(x+1)(x+2)(x+3) = x^3+6x^2+11x+6", "(x^3+6x^2+11x+6)/(x+1)", "(x+1)(x+2)(x+3)(x+4)",
             "1/((x+2)(x+3)) + 1/((x+2)(x+4)) = 1/((x+2)(x+5)) + 1/((x+3)(x+4))", "98 × 97", "1/19"]
    for _ in range(1500):
        text = list(rng.choice(seeds))
        for _ in range(rng.randint(1, 3)):  # corrupt: delete, duplicate or replace a character
            position = rng.randrange(len(text))
            action = rng.choice(["delete", "dup", "replace"])
            if action == "delete":
                del text[position]
            elif action == "dup":
                text.insert(position, text[position])
            else:
                text[position] = rng.choice("x0129+-*/()=^ ,")
            if not text:
                text = ["x"]
        check_invariants("".join(text))


def test_worst_case_inputs_stay_responsive():
    twelve = "".join(f"(x+{i})" for i in range(1, 13))
    cases = [twelve, f"{twelve} = " + "x^12", "x^12 + x^11 + x^10 + x^9 + x^8 + x^7 + x^6 + x^5 + x^4 + x^3 + x^2 + 1 = 0",
             "1/999", "9" * 40 + " × " + "9" * 40, "(" + "9" * 38 + "x+1)(x+2)"]
    for text in cases:
        started = time.perf_counter()
        check_invariants(text)
        assert time.perf_counter() - started < 5, text


def test_analysis_is_deterministic():
    for text in ("(x+1)(x+2)(x+3) = x^3+6x^2+11x+6", "x^3 - 3x^2 + 3x - 1 = 0", "1/19", "99 × 99", "3x+2y=7, 2x+3y=8"):
        first, second = analyze(text, CTX), analyze(text, CTX)
        key = lambda r: [(a.sutra_id, a.status, a.reason, a.request.operation if a.request else "") for a in r.assessments]
        assert key(first) == key(second)
        assert [a.sutra_id for a in first.applicable] == [a.sutra_id for a in second.applicable]


def test_arithmetic_phase_one_behaviour_is_unchanged_for_plain_inputs():
    # Spot checks that the Phase 2 changes to the detector did not alter Phase 1 readings.
    expectations = {
        "98 × 97": ["S02", "S03"], "25²": ["S05", "S15", "S03"], "99 × 47": ["S14", "S03"],
        "1234 ÷ 112": ["S04"], "1/7": ["S12"], "96³": ["S15"],
    }
    for text, expected in expectations.items():
        assert [a.sutra_id for a in analyze(text, CTX).applicable] == expected, text


def test_zero_denominator_in_s11_is_reported_as_invalid_input():
    """The existing S11 solver raises ZeroDivisionError here (the manual page crashes);
    the Auto Solver turns it into a clear rejection."""
    result = analyze("(x+1/0)^4 + (x+5)^4 = 706", CTX)
    assert result.applicable == () and result.recommended is None
    item = result.rejected[0]
    assert item.sutra_id == "S11" and item.status is Status.NOT_APPLICABLE
    assert "denominator 0" in item.reason


def test_zero_denominator_does_not_crash_the_auto_page():
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(Path(__file__).parent.parent / "main.py", default_timeout=30)
    app.session_state["active_page"] = "Auto Solver"
    app.run()
    app.text_input(key="auto_input").set_value("(x+1/0)^4 + (x+5)^4 = 706")
    next(b for b in app.button if b.label == "Analyse Problem").click().run()
    assert not app.exception
    assert "No implemented sutra applies" in "\n".join(m.value for m in app.markdown)
