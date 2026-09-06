from dataclasses import replace

import pytest

from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import (
    AnurupyeApplicabilityError,
    AnurupyeShunyamanyatSolver,
    InvalidOperandError,
)
from ui.copy import build_result_summary


@pytest.fixture
def pipeline():
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S07")
    sanskrit = SanskritInterpreter().interpret(decoded)
    mathematics = MathematicalInterpreter().interpret(decoded)
    return sanskrit, mathematics, AnurupyeShunyamanyatSolver(mathematics)


@pytest.mark.parametrize(
    ("values", "expected_x"),
    [
        ((2, 3, 10, 4, 5, 20), 5),
        ((3, 2, 12, 6, 5, 24), 4),
        ((5, 4, 15, 10, 7, 30), 3),
        ((7, 3, 21, 14, 5, 42), 3),
    ],
)
def test_approved_examples_are_solved(pipeline, values, expected_x) -> None:
    _, _, solver = pipeline

    solution = solver.solve(*values)

    assert solution.result == expected_x
    assert solution.secondary_result == 0
    assert solution.operation == "simultaneous_linear_equations"
    assert solution.case == "proportional_x_coefficients_constants"
    assert solution.verification.verified is True


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ((2, 3, 10, 4, 6, 20), "fully proportional"),
        ((2, 3, 10, 4, 5, 21), "not proportional"),
        ((3, 2, 10, 6, 5, 20), "integer"),
        ((0, 3, 10, 4, 5, 20), "coefficient a"),
        ((2, 3, 10, 0, 5, 20), "coefficient d"),
        ((2, 3, 10, 5, 6, 20), "alternate orientation"),
    ],
)
def test_out_of_scope_systems_are_rejected(pipeline, values, message) -> None:
    _, _, solver = pipeline

    with pytest.raises(AnurupyeApplicabilityError, match=message):
        solver.solve(*values)


def test_non_integer_input_is_rejected(pipeline) -> None:
    _, _, solver = pipeline

    with pytest.raises(InvalidOperandError, match="must be an integer"):
        solver.solve(2, 3, 10.0, 4, 5, 20)


def test_trace_matches_reference_procedure(pipeline) -> None:
    _, _, solver = pipeline

    solution = solver.solve(2, 3, 10, 4, 5, 20)

    assert [step.operation for step in solution.steps] == [
        "identify_equations",
        "compare_proportional_terms",
        "apply_anurupye_rule",
        "substitute_zero",
        "solve_x",
        "simultaneous_equation_result",
        "simultaneous_substitution_verification",
    ]
    assert solution.steps[1].details == {"a_times_f": 40, "c_times_d": 40}
    assert solution.steps[2].computed_value == 0
    assert solution.steps[4].computed_value == 5
    assert solution.steps[5].computed_value == (5, 0)


def test_verification_checks_both_original_equations(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(2, 3, 10, 4, 5, 20)

    assert solver.verify(solution).verification_result == (10, 20)
    tampered = solver.verify(replace(solution, result=4))
    assert tampered.verified is False
    assert tampered.verification_result == (8, 16)


def test_explanation_and_export_consume_s07_result(pipeline) -> None:
    sanskrit, mathematics, solver = pipeline
    solution = solver.solve(2, 3, 10, 4, 5, 20)

    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solution)
    summary = build_result_summary(explanation)

    assert explanation.final_answer == {"x": 5, "y": 0}
    assert explanation.steps[2].title == "Apply Anurupye Shunyamanyat"
    assert explanation.verification["verified"] is True
    assert explanation.verification["result"] == (10, 20)
    assert "Final answer: x = 5, y = 0" in summary
