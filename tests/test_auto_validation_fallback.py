"""Independent validation, sandboxed SymPy fallback, pattern describer and re-execution runner."""

import dataclasses
import os
import tempfile
from fractions import Fraction
from types import SimpleNamespace

import pytest

from auto import AutoContext, Status, analyze
from auto.describe import describe
from auto.fallback import FallbackResult, compute_with_sympy
from auto.runner import ExecutionError, execute
from auto.validation import validate
from main import build_pipeline, check_sutra_applicability

CTX = AutoContext(check_sutra_applicability, build_pipeline)
S13 = "1/((x+2)(x+3)) + 1/((x+2)(x+4)) = 1/((x+2)(x+5)) + 1/((x+3)(x+4))"

INPUTS = [
    "98 × 97", "652 × 43", "25²", "47 × 99", "98²", "96³", "1234 ÷ 112", "1/7", "1/19",
    "3(x+7) = 5(x+7)", "3x+2y=12, 6x+5y=24", "3x+2y=7, 2x+3y=8", "x^3 - 3x^2 - x + 3 = 0",
    "x^3 - 3x + 2 = 0", "(x+7)^4 + (x+5)^4 = 706", S13, "x^2 - 3x + 2 = 0",
    "(x+1)(x+2)(x+3) = x^3+6x^2+11x+6", "(x^3+6x^2+11x+6)/(x+1)", "(x+1)(x+2)(x+3)(x+4)",
]


def all_executions():
    for text in INPUTS:
        for item in analyze(text, CTX).applicable:
            yield text, item, execute(item, CTX)


def test_independent_check_agrees_for_every_sutra_and_procedure():
    covered = set()
    for text, item, run in all_executions():
        result = validate(item, run.explanation)
        assert result.match is True, (text, item.sutra_id, result)
        assert result.independent != "Not available" and result.via
        covered.add(item.sutra_id + (":" + item.request.method if item.sutra_id == "S16" else ""))
    assert {f"S{n:02d}" for n in list(range(2, 16)) + [17]} <= covered
    assert {"S16:coefficient_sum_check", "S16:verify_factorization", "S16:complete_known_factor"} <= covered


def test_s11_large_magnitude_roots_pass_scale_aware_independent_validation():
    text = "(x+1)^4 + (x-1)^4 = 100000000000000000000"
    item = next(
        assessment
        for assessment in analyze(text, CTX).applicable
        if assessment.sutra_id == "S11"
    )

    result = validate(item, execute(item, CTX).explanation)

    assert result.match is True
    assert "numeric roots" in result.via


WRONG = {  # (input, sutra) -> a deliberately wrong answer in that sutra's real answer shape
    ("98 × 97", "S02"): 9507, ("652 × 43", "S03"): 28035, ("25²", "S05"): 626, ("47 × 99", "S14"): 4654,
    ("98²", "S15"): 9605, ("96³", "S15"): 884737,
    ("1234 ÷ 112", "S04"): {"quotient": 10, "remainder": 115},
    ("1/7", "S12"): {"recurring_decimal": "0.142858...", "period_length": 6, "caramanka": 8},
    ("3(x+7) = 5(x+7)", "S06"): -6,
    ("3x+2y=12, 6x+5y=24", "S07"): {"x": 5, "y": 0}, ("3x+2y=7, 2x+3y=8", "S08"): {"x": 2, "y": 1},
    ("x^3 - 3x^2 - x + 3 = 0", "S09"): {"roots": (1, 2, 3)},
    ("x^3 - 3x + 2 = 0", "S10"): {"repeated_factor": "(x + 1)", "multiplicity": 2, "residual_factor": "x - 2"},
    ("(x+7)^4 + (x+5)^4 = 706", "S11"): {"roots": (Fraction(-2), Fraction(-10))},
    (S13, "S13"): Fraction(1, 2),
    ("x^2 - 3x + 2 = 0", "S16"): "Coefficient sum = 0; x - 1 is not indicated as a factor; x + 1 is indicated as a factor.",
}


def test_a_wrong_answer_is_reported_as_a_mismatch_for_every_checkable_sutra():
    checked = 0
    for text, item, run in all_executions():
        wrong = WRONG.get((text, item.sutra_id))
        if wrong is None:
            continue
        fake = SimpleNamespace(final_answer=wrong)
        result = validate(item, fake)
        assert result.match is False, (text, item.sutra_id, result)
        checked += 1
    assert checked == len(WRONG)


def test_wrong_known_factor_quotient_and_false_claims_are_mismatches():
    item = analyze("(x^3+6x^2+11x+6)/(x+1)", CTX).applicable[0]
    fake = SimpleNamespace(final_answer="x^3 + 6x^2 + 11x + 6 = (x + 1)(x^2 + 5x + 7)")
    assert validate(item, fake).match is False
    for text in ("(x+1)(x+2)(x+3) = x^3+6x^2+11x+6", "(x+1)(x+2)(x+3)(x+4)"):
        for assessment in analyze(text, CTX).applicable:
            args = list(assessment.request.args)
            args[-1 if assessment.request.method == "verify_factorization" or len(args) == 2 and args[-1] else 0] = (
                "x^3+6x^2+11x+7" if len(args) == 2 and args[-1] else args[0]
            )
            forged = dataclasses.replace(assessment, request=dataclasses.replace(assessment.request, args=tuple(args)))
            if assessment.sutra_id == "S16":
                assert validate(forged, SimpleNamespace(final_answer="")).match is False


def test_s16_secondary_check_rejects_an_incorrect_displayed_coefficient_sum():
    item = next(
        assessment
        for assessment in analyze("x^2 - 3x + 2", CTX).applicable
        if assessment.sutra_id == "S16"
    )
    correct_answer = item.solution.normalization["answer"]
    forged_answer = correct_answer.replace("Coefficient sum = 0", "Coefficient sum = 9")

    assert validate(item, SimpleNamespace(final_answer=forged_answer)).match is False


@pytest.mark.parametrize(
    "field", ["derivative_coefficients", "relationship_coefficients"]
)
def test_s17_secondary_check_rejects_incorrect_structured_derivative_claims(field):
    item = next(
        assessment
        for assessment in analyze("(x+1)(x+2)(x+3)", CTX).applicable
        if assessment.sutra_id == "S17"
    )
    normalization = dict(item.solution.normalization)
    claims = list(normalization[field])
    claims[0] = (999, *claims[0][1:])
    normalization[field] = tuple(claims)
    forged_solution = dataclasses.replace(
        item.solution, normalization=normalization
    )
    forged_assessment = dataclasses.replace(item, solution=forged_solution)
    explanation = execute(item, CTX).explanation

    assert validate(forged_assessment, explanation).match is False


@pytest.mark.parametrize("field", ["expanded_polynomial", "supplied_polynomial"])
def test_s17_secondary_check_rejects_incorrect_structured_expansion(field):
    item = next(
        assessment
        for assessment in analyze("(x+1)(x+2)(x+3)", CTX).applicable
        if assessment.sutra_id == "S17"
    )
    normalization = dict(item.solution.normalization)
    normalization[field] = "x^3 + 6x^2 + 11x + 7"
    forged_solution = dataclasses.replace(
        item.solution, normalization=normalization
    )
    forged_assessment = dataclasses.replace(item, solution=forged_solution)
    explanation = execute(item, CTX).explanation

    assert validate(forged_assessment, explanation).match is False


def test_validation_never_claims_a_pass_it_could_not_check():
    item = analyze("98 × 97", CTX).applicable[0]
    for answer in (None, {}, "garbage", object()):
        result = validate(item, SimpleNamespace(final_answer=answer))
        assert result.match is not True
    unreadable = validate(analyze("1234 ÷ 112", CTX).applicable[0], SimpleNamespace(final_answer={}))
    assert unreadable.match is None and unreadable.independent == "Not available" and "could not be completed" in unreadable.note


# ------------------------------------------------------------------ describer

def test_describer_states_only_syntactic_facts():
    banned = ("close to", "applies", "applicable", "sutra", "suitable", "best", "nikhilam")
    for text in INPUTS + ["1/5", "5/0", "-5 × 3", "99 × 99", "x^2 - 3x + 2", "(x+1)(x+2) = x^2+3x+2"]:
        for pattern in analyze(text, CTX).detection.patterns:
            summary = describe(pattern)
            assert summary.type_label and summary.rows, text
            blob = " ".join([summary.type_label, *summary.facts, *(v for _, v in summary.rows)]).lower()
            assert not any(word in blob for word in banned), (text, blob)


# ------------------------------------------------------------------ runner

def test_runner_reruns_the_existing_solver_and_matches_the_assessment():
    for text in ("98 × 97", "25²", "x^3 - 3x + 2 = 0"):
        for item in analyze(text, CTX).applicable:
            run = execute(item, CTX)
            assert run.solution == item.solution and run.explanation.verification["verified"]


def test_runner_refuses_assessments_that_were_not_applicable():
    rejected = analyze("98 × 97", CTX).rejected[0]
    with pytest.raises(ExecutionError):
        execute(rejected, CTX)


def test_runner_reports_solver_failures_and_unverified_results():
    item = analyze("98 × 97", CTX).applicable[0]

    def broken_pipeline(sutra_id):
        sanskrit, mathematics, solver, generator = build_pipeline(sutra_id)
        return sanskrit, mathematics, SimpleNamespace(solve=lambda *a: (_ for _ in ()).throw(RuntimeError("boom"))), generator

    with pytest.raises(ExecutionError, match="boom"):
        execute(item, AutoContext(check_sutra_applicability, broken_pipeline))

    def unverified_pipeline(sutra_id):
        sanskrit, mathematics, solver, generator = build_pipeline(sutra_id)
        bad = SimpleNamespace(verification=SimpleNamespace(verified=False))
        return sanskrit, mathematics, SimpleNamespace(solve=lambda *a: bad), generator

    with pytest.raises(ExecutionError, match="verification"):
        execute(item, AutoContext(check_sutra_applicability, unverified_pipeline))


# ------------------------------------------------------------------ SymPy fallback

@pytest.mark.parametrize(
    "text, status, fragment",
    [
        ("integrate(sin(x)/x, x)", "solved", "Si(x)"),
        ("x^2 - 5x + 6 = 0", "solved", "[2, 3]"),
        ("integrate(x**2, x)", "solved", "x**3/3"),
        ("diff(x^3 + 2x, x)", "solved", "3*x**2 + 2"),
        ("limit(sin(x)/x, x, 0)", "solved", "1"),
        ("12.5 × 3", "solved", "37.5"),
    ],
)
def test_fallback_solves_conventional_problems(text, status, fragment):
    result = compute_with_sympy(text)
    assert result.status == status and fragment in result.result, result


def test_fallback_flags_special_functions_and_implicit_results():
    assert any("special functions" in n for n in compute_with_sympy("integrate(sin(x)/x, x)").notes)
    implicit = compute_with_sympy("integrate(x**x, x)")
    assert implicit.status == "implicit" and any("unevaluated" in n for n in implicit.notes)


@pytest.mark.parametrize(
    "text, status",
    [
        ("sum(x)", "unsupported"), ("'abc'", "unsupported"), ("x.__class__", "unsupported"),
        ("__import__('os')", "unsupported"), ("open('/etc/passwd')", "unsupported"),
        ("exec('1')", "unsupported"), ("x = = 2", "unsupported"), ("1/0", "error"),
        ("", "parse_error"), ("   ", "parse_error"), ("x" * 401, "unsupported"), ("1 + * 2", "parse_error"),
    ],
)
def test_fallback_rejects_unsupported_or_invalid_input_gracefully(text, status):
    result = compute_with_sympy(text)
    assert result.status == status and not result.has_result and result.notes, result


def test_fallback_never_executes_hostile_input():
    canary = os.path.join(tempfile.gettempdir(), "sutrix_canary_should_not_exist")
    if os.path.exists(canary):
        os.remove(canary)
    for hostile in (
        f"__import__('os').system('touch {canary}')",
        f"exec(\"open('{canary}','w')\")",
        f"[c for c in ().__class__.__bases__[0].__subclasses__()]",
        f"(lambda: open('{canary}','w'))()",
    ):
        assert not compute_with_sympy(hostile).has_result
    assert not os.path.exists(canary)


def test_fallback_timeout_is_reported_not_raised():
    result = compute_with_sympy("integrate(sin(x)/x, x)", timeout=0.01)
    assert result.status == "timeout" and "stopped" in result.notes[0]


def test_fallback_result_type_is_stable():
    assert FallbackResult("solved", "1").has_result and not FallbackResult("timeout").has_result


@pytest.mark.parametrize("text", ["x.T", "x.n", "x[0]", "(x).T"])
def test_fallback_ast_layer_blocks_syntax_that_the_name_scan_cannot_see(text):
    """Single-letter attributes pass the identifier scan, so only the AST whitelist stops them."""
    result = compute_with_sympy(text)
    assert result.status == "unsupported" and not result.has_result, (text, result)
    assert any("Unsupported syntax" in note for note in result.notes), result
