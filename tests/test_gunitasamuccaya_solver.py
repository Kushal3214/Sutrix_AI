from fractions import Fraction
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from explanation import ExplanationGenerator
from main import METHOD_METADATA, METHOD_ORDER, build_pipeline
from solvers import GunitasamuccayaApplicabilityError


def _pipeline():
    sanskrit, mathematics, solver, generator = build_pipeline("S16")
    return sanskrit, mathematics, solver, generator


def test_factorization_uses_coefficient_sums_and_checks_exact_expansion() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.verify_factorization(
        "(x + 1), (x + 2), (x + 3)", "x^3 + 6x^2 + 11x + 6"
    )

    assert solution.sutra_id == "S16"
    assert solution.verification.verified is True
    assert solution.normalization["factor_sum_product"] == 24
    assert solution.normalization["polynomial_sum"] == 24
    assert solution.normalization["expanded_product_display"] == "x^3 + 6x^2 + 11x + 6"
    assert any(step.operation == "s16_factor_sum_product" for step in solution.steps)
    assert any(step.operation == "s16_exact_expansion" for step in solution.steps)


def test_factorization_handles_negative_coefficients_and_zero_coefficients() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.verify_factorization(
        "(x - 1), (x + 2)", "x^2 + x - 2"
    )

    assert solution.verification.verified is True
    assert solution.normalization["factor_sum_product"] == 0
    assert solution.normalization["polynomial_sum"] == 0

    sparse = solver.verify_factorization(
        "(x^2 + 1), (x - 1)", "x^3 - x^2 + x - 1"
    )
    assert sparse.verification.verified is True
    assert sparse.normalization["polynomial_coefficients"] == (
        Fraction(1), Fraction(-1), Fraction(1), Fraction(-1)
    )


def test_factorization_handles_constant_and_more_than_two_factors() -> None:
    _, _, solver, _ = _pipeline()

    constant_factor = solver.verify_factorization("(2), (x + 1)", "2x + 2")
    assert constant_factor.verification.verified is True

    many_factors = solver.verify_factorization(
        "(x + 1), (x + 2), (x + 3), (x + 4)",
        "x^4 + 10x^3 + 35x^2 + 50x + 24",
    )
    assert many_factors.verification.verified is True
    assert many_factors.normalization["factor_sum_product"] == 120


def test_factorization_supports_exact_rational_coefficients() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.verify_factorization(
        "(1/2x + 1/2), (x - 1/3)",
        "1/2x^2 + 1/3x - 1/6",
    )

    assert solution.verification.verified is True
    assert solution.normalization["factor_sum_product"] == Fraction(2, 3)
    assert solution.normalization["polynomial_sum"] == Fraction(2, 3)


def test_equal_coefficient_sums_do_not_hide_an_incorrect_expansion() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.verify_factorization(
        "(x + 1), (x + 2)", "x^2 + 4x + 1"
    )

    assert solution.normalization["sutra_match"] is True
    assert solution.normalization["expansion_match"] is False
    assert solution.verification.verified is False


def test_coefficient_sum_indicates_x_minus_one_and_x_plus_one_factors() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.coefficient_sum_check("x^2 - 3x + 2")

    assert solution.normalization["coefficient_sum"] == 0
    assert solution.normalization["has_x_minus_one_factor"] is True
    assert solution.normalization["has_x_plus_one_factor"] is False
    assert solution.verification.verified is True
    assert any(step.operation == "s16_x_minus_one" for step in solution.steps)


def test_coefficient_sum_detects_x_plus_one_factor() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.coefficient_sum_check("x^2 - 1")

    assert solution.normalization["has_x_minus_one_factor"] is True
    assert solution.normalization["has_x_plus_one_factor"] is True


def test_known_factor_completion_derives_missing_middle_coefficient() -> None:
    sanskrit, mathematics, solver, generator = _pipeline()

    solution = solver.complete_known_factor("x^3 + 6x^2 + 11x + 6", "x + 1")
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert solution.normalization["quotient_sum"] == 12
    assert solution.normalization["quotient_middle_coefficient"] == 5
    assert solution.normalization["quotient_display"] == "x^2 + 5x + 6"
    assert solution.verification.verified is True
    assert explanation.final_answer == solution.normalization["answer"]
    assert "known monic linear factor" in explanation.applicability["explanation"]
    assert any("missing middle coefficient" in step.title.lower() for step in explanation.steps)


def test_wrong_known_factor_is_reported_by_exact_verification() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.complete_known_factor("x^3 + 6x^2 + 11x + 6", "x + 4")

    assert solution.normalization["sutra_match"] is True
    assert solution.normalization["expansion_match"] is False
    assert solution.verification.verified is False


@pytest.mark.parametrize(
    ("polynomial", "known_factor"),
    [
        ("x^2 + 3x + 2", "x + 1"),
        ("2x^3 + 6x^2 + 6x + 2", "x + 1"),
        ("x^3 + 6x^2 + 11x + 6", "2x + 2"),
        ("x^3 + 6x^2 + 11x + 6", "x - 1"),
    ],
)
def test_known_factor_completion_rejects_unsupported_inputs(
    polynomial: str, known_factor: str
) -> None:
    _, _, solver, _ = _pipeline()

    with pytest.raises(GunitasamuccayaApplicabilityError):
        solver.complete_known_factor(polynomial, known_factor)


def test_parser_rejects_unsupported_multivariate_and_high_degree_input() -> None:
    _, _, solver, _ = _pipeline()

    with pytest.raises(GunitasamuccayaApplicabilityError):
        solver.coefficient_sum_check("x + y")
    with pytest.raises(GunitasamuccayaApplicabilityError):
        solver.coefficient_sum_check("x^101 + 1")
    with pytest.raises(GunitasamuccayaApplicabilityError):
        solver.coefficient_sum_check("x + 1/0")


def test_s16_is_registered_in_the_pipeline_and_method_library() -> None:
    assert METHOD_METADATA["S16"] == {
        "implementation_method_number": 15,
        "sutra_number": 15,
        "sutra_id": "S16",
        "display_name": "Guṇitasamuccayaḥ",
    }
    assert ("Method 15 — Guṇitasamuccayaḥ", "S16") in METHOD_ORDER

    _, mathematics, solver, _ = _pipeline()
    assert mathematics.primary_operation == "coefficient_sum_verification"
    assert solver.verify_factorization(
        "(x + 1), (x + 2)", "x^2 + 3x + 2"
    ).verification.verified is True


def test_s16_ui_routes_factor_verification() -> None:
    app = AppTest.from_file(
        Path(__file__).parent.parent / "main.py", default_timeout=15
    )
    app.session_state["selected_method"] = "Method 15 — Guṇitasamuccayaḥ"
    app.run()

    assert not app.exception
    assert app.selectbox[0].value == "Verify factorization"
    next(item for item in app.button if item.label == "Solve step-by-step").click().run()

    assert not app.exception
    assert app.session_state["solution_S16"].verification.verified is True
    assert "Verified by Guṇitasamuccayaḥ" in app.session_state[
        "solution_S16"
    ].normalization["answer"]
