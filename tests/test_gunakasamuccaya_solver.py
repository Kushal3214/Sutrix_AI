from dataclasses import replace
from fractions import Fraction
from pathlib import Path

from streamlit.testing.v1 import AppTest

from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from main import (
    METHOD_METADATA,
    METHOD_ORDER,
    build_pipeline,
    check_sutra_applicability,
)
from solvers import GunakasamuccayaApplicabilityError


def _pipeline():
    sanskrit, mathematics, solver, generator = build_pipeline("S17")
    return sanskrit, mathematics, solver, generator


def test_two_factors_give_first_differential_as_factor_sum() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.solve("(x+1)(x+2)")

    assert solution.normalization["expanded_polynomial"] == "x^2 + 3x + 2"
    assert solution.normalization["derivatives"][0]["derivative"] == (
        Fraction(3), Fraction(2)
    )
    assert solution.normalization["derivatives"][0]["relationship"] == (
        Fraction(3), Fraction(2)
    )
    assert solution.verification.verified is True
    assert solution.verification.verification_result["sympy_derivative_checks"] == (
        True,
        True,
    )


def test_four_source_factors_show_every_successive_relationship() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.solve(
        "(x+1)(x+2)(x+3)(x+4)",
        "x^4+10x^3+35x^2+50x+24",
    )

    assert solution.normalization["expanded_polynomial"] == (
        "x^4 + 10x^3 + 35x^2 + 50x + 24"
    )
    assert tuple(
        _format_for_test(record["derivative"])
        for record in solution.normalization["derivatives"]
    ) == (
        "4x^3 + 30x^2 + 70x + 50",
        "12x^2 + 60x + 70",
        "24x + 60",
        "24",
    )
    assert len(
        [
            step
            for step in solution.steps
            if step.operation == "s17_relationship_verification"
        ]
    ) == 4
    assert solution.verification.verified is True


def test_five_source_factors_verify_every_differential() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.solve("(x+1)(x+2)(x+3)(x+4)(x+5)")

    assert len(solution.normalization["derivatives"]) == 5
    assert solution.normalization["derivatives"][-1]["derivative"] == (
        Fraction(120),
    )
    assert solution.verification.verified is True


def test_nonconsecutive_source_factor_example_is_supported() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.solve("(x+2)(x+3)(x+4)(x+10)")

    assert solution.verification.verified is True
    assert all(solution.verification.verification_result["relationship_checks"])
    assert all(solution.verification.verification_result["sympy_derivative_checks"])


def test_negative_factor_is_supported() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.solve("(x-1)(x+2)")

    assert solution.normalization["expanded_polynomial"] == "x^2 + x - 2"
    assert solution.normalization["derivatives"][0]["derivative"] == (
        Fraction(1), Fraction(2)
    )
    assert solution.verification.verified is True


def test_mixed_linear_coefficients_use_correct_slope_weighting() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.solve("(2x+1)(x-3)")

    assert solution.normalization["expanded_polynomial"] == "2x^2 - 5x - 3"
    assert solution.normalization["derivatives"][0]["derivative"] == (
        Fraction(-5), Fraction(4)
    )
    assert solution.normalization["derivatives"][0]["relationship"] == (
        Fraction(-5), Fraction(4)
    )
    assert "slope-weighted product-rule extension" in solution.steps[3].details[
        "source_scope"
    ]
    assert solution.steps[7].expression == "D2 = 4 × (1)"
    assert solution.verification.verified is True


def test_incorrect_supplied_expansion_fails_verification() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.solve("(x+1)(x+2)", "x^2 + 4x + 1")

    assert solution.normalization["expansion_matches"] is False
    assert solution.verification.verified is False
    assert solution.steps[2].operation == "s17_compare_expansion"


def test_incorrect_stored_factor_relationship_fails_verification() -> None:
    _, _, solver, _ = _pipeline()
    solution = solver.solve("(x+1)(x+2)")
    altered = dict(solution.normalization)
    derivatives = list(altered["derivative_coefficients"])
    derivatives[0] = (Fraction(0), Fraction(0))
    altered["derivative_coefficients"] = tuple(derivatives)

    verification = solver.verify(replace(solution, normalization=altered))

    assert verification.verified is False
    assert verification.verification_result["relationship_checks"][0] is False
    assert verification.verification_result["sympy_derivative_checks"][0] is False


def test_tampered_factor_combination_fails_independent_reconstruction() -> None:
    _, _, solver, _ = _pipeline()
    solution = solver.solve("(x+1)(x+2)")
    altered = dict(solution.normalization)
    relationships = list(altered["relationship_coefficients"])
    relationships[0] = (Fraction(0), Fraction(0))
    altered["relationship_coefficients"] = tuple(relationships)

    verification = solver.verify(replace(solution, normalization=altered))

    assert verification.verified is False
    assert verification.verification_result["relationship_checks"][0] is False


def test_arbitrary_polynomial_without_factors_is_not_applicable() -> None:
    _, _, solver, _ = _pipeline()

    applicable, message, _ = check_sutra_applicability(
        "S17", "x^4 + 10x^3 + 35x^2 + 50x + 24", 0
    )

    assert applicable is False
    assert "at least two explicitly supplied linear factors" in message
    try:
        solver.solve("x^4 + 10x^3 + 35x^2 + 50x + 24")
    except GunakasamuccayaApplicabilityError as error:
        assert "at least two" in str(error)
    else:
        raise AssertionError("An un-factorized polynomial must be rejected.")


def test_final_constant_derivative_and_sympy_verification_are_recorded() -> None:
    _, _, solver, _ = _pipeline()

    solution = solver.solve("(x+1)(x+2)")

    final_record = solution.normalization["derivatives"][-1]
    assert final_record["order"] == 2
    assert final_record["derivative"] == (Fraction(2),)
    assert final_record["relationship"] == (Fraction(2),)
    assert any(
        step.operation == "s17_sympy_verification"
        and step.details["order"] == 2
        for step in solution.steps
    )
    assert solution.verification.verified is True


def test_s17_routes_through_explanation_and_registered_method() -> None:
    sanskrit, mathematics, solver, generator = _pipeline()
    solution = solver.solve("(x+1)(x+2)")
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert METHOD_METADATA["S17"] == {
        "implementation_method_number": 16,
        "sutra_number": 16,
        "sutra_id": "S17",
        "display_name": "Guṇakasamuccayaḥ",
    }
    assert ("Method 16 — Guṇakasamuccayaḥ", "S17") in METHOD_ORDER
    assert explanation.sutra["id"] == "S17"
    assert "explicitly supplied product" in explanation.applicability["explanation"]
    assert explanation.final_answer == solution.normalization["result"]
    assert explanation.verification["verified"] is True
    assert any("SymPy" in step.title for step in explanation.steps)


def test_streamlit_s17_factorization_flow() -> None:
    app = AppTest.from_file(
        Path(__file__).parent.parent / "main.py", default_timeout=20
    )
    app.session_state["selected_method"] = "Method 16 — Guṇakasamuccayaḥ"
    app.run()

    assert not app.exception
    assert app.text_input[0].label == "Factorized polynomial"
    app.text_input[0].set_value("(x+1)(x+2)")
    next(item for item in app.button if item.label == "Solve step-by-step").click().run()

    assert not app.exception
    assert app.session_state["solution_S17"].verification.verified is True
    assert app.session_state["explanation_S17"].sutra["id"] == "S17"


def test_knowledge_loader_loads_s17_source_metadata() -> None:
    sutra = KnowledgeBase.load().get_sutra("S17")

    assert sutra.sutra_id == "S17"
    assert sutra.additional_data["traditional_number"] == 16
    assert sutra.source["chapter"] == (
        "Chapter XXII — Factorisation & Differential Calculus"
    )
    assert sutra.source["printed_pages"] == [182]


def _format_for_test(polynomial) -> str:
    from solvers.gunakasamuccaya_solver import _format_polynomial

    return _format_polynomial(polynomial)
