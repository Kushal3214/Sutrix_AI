from dataclasses import replace

import pytest

from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import (
    EquationApplicabilityError,
    SunyamSamyasamuccayeSolver,
)


@pytest.fixture
def pipeline():
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S06")
    sanskrit = SanskritInterpreter().interpret(decoded)
    mathematics = MathematicalInterpreter().interpret(decoded)
    return sanskrit, mathematics, SunyamSamyasamuccayeSolver(mathematics)


@pytest.mark.parametrize(
    ("left_coefficient", "constant", "right_coefficient", "expected"),
    [(9, 1, 7, -1), (12, 0, 4, 0), (3, -2, 8, 2)],
)
def test_common_factor_examples_are_solved(pipeline, left_coefficient, constant, right_coefficient, expected) -> None:
    _, _, solver = pipeline

    solution = solver.solve(left_coefficient, constant, right_coefficient, constant)

    assert solution.result == expected
    assert solution.case == "common_linear_factor"
    assert solution.operation == "linear_equation"
    assert solution.verification.verified is True
    assert solution.verification.verification_result == 0


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ((9, 1, 7, 2), "linear factors"),
        ((9, 1, 9, 1), "unique solution"),
        ((0, 1, 7, 1), "non-zero outer coefficients"),
    ],
)
def test_inapplicable_equations_are_rejected(pipeline, values, message) -> None:
    _, _, solver = pipeline

    with pytest.raises(EquationApplicabilityError, match=message):
        solver.solve(*values)


def test_trace_contains_source_procedure_and_verification(pipeline) -> None:
    _, _, solver = pipeline

    solution = solver.solve(9, 1, 7, 1)

    assert [step.operation for step in solution.steps] == [
        "identify_equation",
        "identify_common_factor",
        "apply_sunyam_rule",
        "solve_common_factor",
        "linear_equation_result",
        "substitution_verification",
    ]
    assert solution.steps[2].computed_value == 0
    assert solution.steps[3].computed_value == -1
    assert solution.steps[2].details["left_coefficient"] == 9
    assert solution.steps[-1].display == "verified"


def test_verification_rejects_tampered_result(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(9, 1, 7, 1)

    verification = solver.verify(replace(solution, result=0))

    assert verification.verified is False
    assert verification.verification_result == 9
    assert "9(0 + 1)" in verification.verification_expression


def test_explanation_consumes_sunyam_trace(pipeline) -> None:
    sanskrit, mathematics, solver = pipeline

    explanation = ExplanationGenerator().generate(
        sanskrit, mathematics, solver.solve(15, 4, 9, 4)
    )

    assert explanation.sutra["id"] == "S06"
    assert explanation.principle["status"] == "source_supported"
    assert explanation.final_answer == -4
    assert explanation.steps[2].title == "Apply Śūnyam Sāmyasamuccaye"
    assert "shared Samuccaya is set to zero" in explanation.steps[2].explanation
    assert explanation.verification["verified"] is True