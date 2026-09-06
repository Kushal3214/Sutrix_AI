from dataclasses import replace

import pytest

from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import (
    InvalidOperandError,
    SankalanaApplicabilityError,
    SankalanaVyavakalanabhyamSolver,
)
from ui.copy import build_result_summary


@pytest.fixture
def pipeline():
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S08")
    sanskrit = SanskritInterpreter().interpret(decoded)
    mathematics = MathematicalInterpreter().interpret(decoded)
    return sanskrit, mathematics, SankalanaVyavakalanabhyamSolver(mathematics)


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ((2, 3, 13, 12), (2, 3)),
        ((4, 7, 26, 29), (3, 2)),
        ((5, 2, 26, 23), (4, 3)),
        ((8, 3, 31, 46), (2, 5)),
    ],
)
def test_approved_examples_are_solved(pipeline, values, expected) -> None:
    _, _, solver = pipeline
    solution = solver.solve(*values)

    assert (solution.result, solution.secondary_result) == expected
    assert solution.operation == "simultaneous_linear_equations"
    assert solution.case == "interchanged_coefficients"
    assert solution.verification.verified is True


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ((4, 7, 13, 20), r"\(c - d\) / \(a - b\)"),
        ((2, -2, 4, 6), r"a \+ b"),
        ((3, 3, 12, 12), "a - b"),
        ((2, 4, 1, 5), "resulting x and y"),
        ((2, 4, 1, 2), r"\(c \+ d\) / \(a \+ b\)"),
    ],
)
def test_out_of_scope_inputs_are_rejected(pipeline, values, message) -> None:
    _, _, solver = pipeline
    with pytest.raises(SankalanaApplicabilityError, match=message):
        solver.solve(*values)


def test_non_integer_and_missing_inputs_are_rejected(pipeline) -> None:
    _, _, solver = pipeline

    with pytest.raises(InvalidOperandError, match="c must be an integer"):
        solver.solve(2, 3, 13.0, 12)
    with pytest.raises(InvalidOperandError, match="d must be an integer"):
        solver.solve(2, 3, 13, None)


def test_trace_contains_addition_subtraction_and_combination(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(2, 3, 13, 12)

    assert [step.operation for step in solution.steps] == [
        "identify_equations",
        "addition",
        "subtraction",
        "combine_sum_difference",
        "simultaneous_equation_result",
        "simultaneous_substitution_verification",
    ]
    assert solution.steps[1].computed_value == 5
    assert solution.steps[1].details == {"sum_numerator": 25, "coefficient_sum": 5}
    assert solution.steps[2].computed_value == -1
    assert solution.steps[2].details == {"difference_numerator": 1, "coefficient_difference": -1}
    assert solution.steps[3].computed_value == (2, 3)


def test_verification_checks_both_original_equations(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(2, 3, 13, 12)

    assert solver.verify(solution).verification_result == (13, 12)
    tampered = solver.verify(replace(solution, result=3))
    assert tampered.verified is False
    assert tampered.verification_result == (15, 15)


def test_explanation_consumes_s08_trace(pipeline) -> None:
    sanskrit, mathematics, solver = pipeline
    solution = solver.solve(2, 3, 13, 12)
    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solution)

    assert explanation.final_answer == {"x": 2, "y": 3}
    assert explanation.steps[1].title == "Add the equations"
    assert explanation.steps[2].title == "Subtract the equations"
    assert explanation.steps[3].title == "Combine the sum and difference"
    assert explanation.verification["verified"] is True
    assert explanation.verification["result"] == (13, 12)
    summary = build_result_summary(explanation)
    assert "Final answer: x = 2, y = 3" in summary
