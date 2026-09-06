from dataclasses import replace

import pytest

from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import (
    InvalidOperandError,
    PurnapurnabhyamApplicabilityError,
    PurnapurnabhyamSolver,
)
from ui.copy import build_result_summary


@pytest.fixture
def pipeline():
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S09")
    sanskrit = SanskritInterpreter().interpret(decoded)
    mathematics = MathematicalInterpreter().interpret(decoded)
    return sanskrit, mathematics, PurnapurnabhyamSolver(mathematics)


@pytest.mark.parametrize(
    ("coefficients", "expected_roots"),
    [
        ((-6, 11, -6), (1, 2, 3)),
        ((-3, 2, 0), (0, 1, 2)),
        ((-9, 26, -24), (2, 3, 4)),
        ((-6, 8, 0), (0, 2, 4)),
    ],
)
def test_approved_completed_cube_examples(pipeline, coefficients, expected_roots) -> None:
    _, _, solver = pipeline
    solution = solver.solve(*coefficients)

    assert solution.roots == expected_roots
    assert solution.result == expected_roots[0]
    assert solution.verification.verified is True
    assert solution.verification.verification_result == (0, 0, 0)


@pytest.mark.parametrize(
    ("coefficients", "message"),
    [
        ((-5, 11, -6), "not applicable"),
        ((-6, 10, -6), "not applicable"),
        ((-6, 11, -5), "not applicable"),
        ((-6, 12, -6), "not applicable"),
    ],
)
def test_out_of_scope_cubics_are_rejected(pipeline, coefficients, message) -> None:
    _, _, solver = pipeline
    with pytest.raises(PurnapurnabhyamApplicabilityError, match=message):
        solver.solve(*coefficients)


def test_non_integer_coefficients_are_rejected(pipeline) -> None:
    _, _, solver = pipeline
    with pytest.raises(InvalidOperandError, match="B must be an integer"):
        solver.solve(-6, 11.0, -6)


def test_trace_exposes_completion_and_substitution_procedure(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(-6, 11, -6)

    assert [step.operation for step in solution.steps] == [
        "original_equation",
        "identify_shift",
        "complete_cube",
        "rearrange_equation",
        "substitute_variable",
        "transformed_equation",
        "factor_equation",
        "solve_transformed_equation",
        "convert_roots",
        "verify_all_roots",
    ]
    assert solution.steps[1].computed_value == 2
    assert "(x - 2)^3" in solution.steps[2].expression
    assert solution.steps[4].computed_value == "y = x - 2"
    assert solution.steps[5].computed_value == 1
    assert solution.steps[7].computed_value == (-1, 0, 1)
    assert solution.steps[8].computed_value == (1, 2, 3)


def test_verification_rejects_tampered_root_tuple(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(-6, 11, -6)
    tampered = solver.verify(replace(solution, roots=(1, 2, 4)))

    assert tampered.verified is False
    assert tampered.verification_result == (0, 0, 6)


def test_explanation_and_export_consume_s09_result(pipeline) -> None:
    sanskrit, mathematics, solver = pipeline
    solution = solver.solve(-6, 11, -6)
    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solution)
    summary = build_result_summary(explanation)

    assert explanation.final_answer == {"roots": (1, 2, 3)}
    assert explanation.steps[2].title == "Complete the cube"
    assert explanation.verification["verified"] is True
    assert "Final answer: roots = (1, 2, 3)" in summary
