from fractions import Fraction

import pytest

from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import (
    CalanaKalanabhyamApplicabilityError,
    CalanaKalanabhyamSolver,
    InvalidOperandError,
)


@pytest.fixture
def pipeline():
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S10")
    sanskrit = SanskritInterpreter().interpret(decoded)
    mathematics = MathematicalInterpreter().interpret(decoded)
    return sanskrit, mathematics, CalanaKalanabhyamSolver(mathematics)


def test_primary_source_example_detects_repeated_factor(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(1, -4, 5, -2)

    assert solution.repeated_factor == (1, -1)
    assert solution.factor_multiplicity == 2
    assert solution.residual_factor == (1, -2)
    assert solution.repeated_factor_display == "(x - 1)"
    assert solution.residual_factor_display == "x - 2"
    assert solution.verification.verified is True
    assert solution.verification.verification_result == (1, -4, 5, -2)


def test_second_supported_example_detects_repeated_factor(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(1, -5, 8, -4)

    assert solution.repeated_factor == (1, -2)
    assert solution.factor_multiplicity == 2
    assert solution.residual_factor == (1, -1)
    assert solution.verification.verified is True
    assert solution.verification.verification_result == (1, -5, 8, -4)


def test_cubic_with_three_distinct_roots_is_not_supported(pipeline) -> None:
    _, _, solver = pipeline

    with pytest.raises(CalanaKalanabhyamApplicabilityError, match="no repeated linear factor"):
        solver.solve(1, -6, 11, -6)


def test_primary_trace_explains_successive_differentials(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(1, -4, 5, -2)

    assert [step.operation for step in solution.steps] == [
        "original_polynomial",
        "first_differential",
        "analyse_first_differential",
        "identify_candidate_factor",
        "second_differential",
        "test_factor_persistence",
        "determine_multiplicity",
        "divide_repeated_factor",
        "final_factorisation",
        "polynomial_verification",
    ]
    assert solution.steps[1].computed_value == (3, -8, 5)
    assert solution.steps[2].computed_value == (1, Fraction(5, 3))
    assert solution.steps[3].computed_value == "(x - 1)"
    assert solution.steps[4].computed_value == (6, -8)
    assert solution.steps[5].computed_value == 2
    assert solution.steps[8].expression == "P(x) = (x - 1)^2 * x - 2"


def test_no_repeated_factor_is_rejected(pipeline) -> None:
    _, _, solver = pipeline

    with pytest.raises(CalanaKalanabhyamApplicabilityError, match="no repeated linear factor"):
        solver.solve(1, 0, 0, -1)


def test_constructed_double_repeated_factor_is_detected(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(1, -3, 0, 4)

    assert solution.repeated_factor == (1, -2)
    assert solution.factor_multiplicity == 2
    assert solution.residual_factor == (1, 1)
    assert solution.verification.verified is True


def test_constructed_triple_repeated_factor_is_detected(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(1, -6, 12, -8)

    assert solution.repeated_factor == (1, -2)
    assert solution.factor_multiplicity == 3
    assert solution.residual_factor == (1,)
    assert solution.verification.verified is True
    assert len(solution.polynomial_derivatives) == 3


def test_invalid_input_is_rejected(pipeline) -> None:
    _, _, solver = pipeline

    with pytest.raises(InvalidOperandError, match="integer coefficients \\(whole numbers\\)"):
        solver.solve("x", 0, 0, -1)

    with pytest.raises(InvalidOperandError, match="negative values are allowed"):
        solver.solve(1.5, -4, 5, -2)

    with pytest.raises(CalanaKalanabhyamApplicabilityError, match="leading coefficient a must be non-zero"):
        solver.solve(0, 1, 0, -1)


def test_explanation_and_pipeline_consume_s10_result(pipeline) -> None:
    sanskrit, mathematics, solver = pipeline
    solution = solver.solve(1, -4, 5, -2)
    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solution)

    assert sanskrit.transliteration == "Calana-Kalanābhyām"
    assert mathematics.primary_operation == "successive_differentiation_repeated_factor_detection"
    assert explanation.final_answer == {
        "repeated_factor": "(x - 1)",
        "multiplicity": 2,
        "residual_factor": "x - 2",
    }
    assert explanation.steps[2].title == "Analyse first differential"
    assert explanation.verification["verified"] is True
    assert "persists" in explanation.steps[5].explanation
