"""Stage 2: applicability assessment, ranking and the no-forced-recommendation rules."""

import random

import pytest
import sympy

from auto import AutoContext, Status, analyze
from auto.adapters import MAX_INPUT_DIGITS, S12_MAX_DENOMINATOR
from auto.models import PatternKind
from main import build_pipeline, check_sutra_applicability

CTX = AutoContext(check_sutra_applicability, build_pipeline)


def ids(items):
    return [item.sutra_id for item in items]


def status_of(result, sutra_id):
    return next(a.status for a in result.assessments if a.sutra_id == sutra_id)


@pytest.mark.parametrize(
    "text, applicable, recommended",
    [
        ("98 × 97", ["S02", "S03"], "S02"),
        ("652 × 43", ["S03"], "S03"),
        ("99 × 47", ["S14", "S03"], "S14"),
        ("47 × 99", ["S14", "S03"], "S14"),
        ("99 × 99", ["S15", "S14", "S02", "S03"], "S15"),
        ("25²", ["S05", "S03"], "S05"),
        ("25 × 25", ["S05", "S03"], "S05"),
        ("98²", ["S15", "S02", "S03"], "S15"),
        ("96³", ["S15"], "S15"),
        ("1234 ÷ 112", ["S04"], "S04"),
        ("1/7", ["S12"], "S12"),
    ],
)
def test_only_valid_sutras_are_offered_in_specificity_order(text, applicable, recommended):
    result = analyze(text, CTX)
    assert ids(result.applicable) == applicable
    assert result.recommended.sutra_id == recommended
    assert not result.ambiguous


@pytest.mark.parametrize(
    ("number", "applicable"),
    [(4, False), (5, True), (15, True), (16, False), (49, False), (50, True),
     (150, True), (151, False), (450, False)],
)
def test_s15_manual_and_auto_applicability_share_the_half_base_boundary(
    number, applicable
):
    manual = check_sutra_applicability("S15", number, 0)
    automatic = analyze(f"{number}^2", CTX)
    s15 = next(item for item in automatic.assessments if item.sutra_id == "S15")

    assert manual[0] is applicable
    assert (s15.sutra_id in ids(automatic.applicable)) is applicable


@pytest.mark.parametrize(
    "text, operand, expected",
    [("25²", 25, 625), ("25^2", 25, 625), ("75²", 75, 5625), ("75^2", 75, 5625)],
)
def test_superscript_and_caret_squares_use_ekadhikena_and_match_sympy(
    text, operand, expected
):
    result = analyze(text, CTX)

    assert [(pattern.kind, pattern.operands) for pattern in result.detection.patterns] == [
        (PatternKind.SQUARE, (operand,))
    ]
    assert result.recommended.sutra_id == "S05"
    solution = result.recommended.solution
    assert solution.operation == "squaring"
    assert solution.result == expected
    assert solution.verification.verified
    assert sympy.Integer(solution.result) == sympy.Integer(operand) ** 2


def test_recognising_a_pattern_does_not_qualify_a_sutra():
    result = analyze("99 × 47", CTX)
    assert result.detection.patterns  # multiplication recognised...
    assert status_of(result, "S02") is Status.NOT_APPLICABLE  # ...but Nikhilam is rejected
    assert "S02" not in ids(result.applicable)
    assert "S02" in ids(result.rejected)


@pytest.mark.parametrize("text", ["1/5", "-5 × 3", "5/3", "5/0", "7 ÷ 0"])
def test_nothing_is_recommended_when_nothing_applies(text):
    result = analyze(text, CTX)
    assert result.applicable == ()
    assert result.recommended is None
    assert result.rejected  # reasons are available


def test_two_valid_readings_are_not_resolved_on_the_users_behalf():
    result = analyze("1/19", CTX)
    assert set(ids(result.applicable)) == {"S04", "S12"}
    assert result.ambiguous is True
    assert result.recommended is None
    assert len(result.readings) == 2


def test_alternatives_are_only_independently_valid_ones():
    result = analyze("98 × 97", CTX)
    for item in result.applicable:
        assert item.solution is not None and item.solution.verification.verified
    assert {"S14"}.isdisjoint(ids(result.applicable))


def test_rejection_reasons_never_point_at_another_sutra():
    # The existing checks carry "try another method" hints; those must not leak,
    # because the hinted sutra may itself be invalid (here: negatives).
    result = analyze("-5 × 3", CTX)
    reasons = " ".join(item.reason for item in result.rejected)
    assert "Recommended method" not in reasons
    assert "Ūrdhva" not in next(a.reason for a in result.rejected if a.sutra_id == "S02")


def test_unsupported_input_yields_no_assessments():
    for text in ("12.5 × 3", "25", "7^4", "x + 1 = 0", ""):
        result = analyze(text, CTX)
        assert result.assessments == () and result.recommended is None
        assert result.detection.unsupported


def test_auto_page_limits_are_reported_separately_from_sutra_rules():
    huge = "9" * (MAX_INPUT_DIGITS + 1)
    result = analyze(f"{huge} × 7", CTX)
    assert result.applicable == ()
    assert {a.status for a in result.assessments} == {Status.OUTSIDE_AUTO_LIMITS}

    over = analyze(f"1/{S12_MAX_DENOMINATOR + 1}", CTX)
    assert status_of(over, "S12") is Status.OUTSIDE_AUTO_LIMITS
    at_limit = analyze("1/999", CTX)  # 999 = 27 * 37, coprime to 10, within the cap
    assert "S12" in ids(at_limit.applicable)


def test_solver_refusal_is_reported_verbatim_not_hidden():
    result = analyze("-5 × 3", CTX)
    s03 = next(a for a in result.assessments if a.sutra_id == "S03")
    assert s03.status is Status.NOT_APPLICABLE
    assert "non-negative" in s03.reason


def test_adapter_requests_are_the_exact_existing_solver_calls():
    for text in ("98 × 97", "25²", "96³", "1234 ÷ 112", "1/7", "47 × 99"):
        for item in analyze(text, CTX).applicable:
            _, _, solver, _ = build_pipeline(item.sutra_id)
            assert getattr(solver, item.request.method)(*item.request.args) == item.solution


def _all_nines(n):
    return n > 0 and set(str(n)) == {"9"}


def test_randomised_agreement_with_independent_rules():
    rng = random.Random(20261022)

    def number():
        kind = rng.choice(["small", "near100", "near1000", "nines", "five", "mid", "neg"])
        if kind == "small":
            return rng.randint(0, 30)
        if kind == "near100":
            return rng.randint(85, 118)
        if kind == "near1000":
            return rng.randint(985, 1015)
        if kind == "nines":
            return int("9" * rng.randint(1, 4))
        if kind == "five":
            return rng.randint(0, 200) * 10 + 5
        if kind == "mid":
            return rng.randint(100, 99999)
        return -rng.randint(1, 500)

    for _ in range(250):
        a, b = number(), number()
        result = analyze(f"{a} × {b}", CTX)
        found = set(ids(result.applicable))
        assert not any(x.status is Status.ERROR for x in result.assessments)
        for item in result.applicable:
            assert item.solution.result == a * b
            assert item.solution.verification.verified
        nonneg = a >= 0 and b >= 0
        assert ("S03" in found) == nonneg
        assert ("S14" in found) == ((_all_nines(b) and a > 0) or (_all_nines(a) and not _all_nines(b) and b > 0))
        assert ("S05" in found) == (a == b and a % 10 == 5 and a >= 0)
        if "S02" in found:
            assert nonneg
        assert result.recommended is None or result.recommended.sutra_id == ids(result.applicable)[0]

    for _ in range(150):
        n = number()
        sq, cu = analyze(f"{n}^2", CTX), analyze(f"{n}^3", CTX)
        for item in sq.applicable:
            assert item.solution.result == n * n and item.solution.verification.verified
        for item in cu.applicable:
            assert item.solution.result == n**3 and item.solution.verification.verified
        assert ids(cu.applicable) in ([], ["S15"])

    for _ in range(200):
        a, b = rng.randint(-50, 99999), rng.choice([0, 1, 7, 10, 11, 19, 112, 103, 121, 250, 1000, -12])
        result = analyze(f"{a} / {b}", CTX)
        expect_s04 = a >= 0 and b >= 10 and str(b)[0] == "1"
        assert ("S04" in ids(result.applicable)) == expect_s04
        for item in result.applicable:
            if item.sutra_id == "S04":
                assert (item.solution.quotient, item.solution.remainder) == divmod(a, b)

    for d in range(-3, 1101):
        result = analyze(f"1/{d}", CTX)
        expect_s12 = 1 < d <= S12_MAX_DENOMINATOR and d % 2 and d % 5
        assert ("S12" in ids(result.applicable)) == bool(expect_s12)
        assert not any(x.status is Status.ERROR for x in result.assessments)


def test_garbage_text_never_raises():
    rng = random.Random(7)
    alphabet = "0123456789 x×*/÷^²³-+=(),.abc"
    for _ in range(500):
        text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 25)))
        result = analyze(text, CTX)
        assert result.recommended is None or result.recommended.applicable
        assert not any(x.status is Status.ERROR for x in result.assessments)
