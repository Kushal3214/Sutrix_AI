from dataclasses import replace

import pytest

from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import ApplicabilityError, EkadhikenaPurvenaSolver


@pytest.fixture
def pipeline():
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S05")
    sanskrit = SanskritInterpreter().interpret(decoded)
    mathematics = MathematicalInterpreter().interpret(decoded)
    return sanskrit, mathematics, EkadhikenaPurvenaSolver(mathematics)


@pytest.mark.parametrize(
    ("number", "expected"),
    [(15, 225), (25, 625), (35, 1225), (105, 11025), (125, 15625)],
)
def test_ending_in_5_examples(pipeline, number, expected) -> None:
    _, _, solver = pipeline

    solution = solver.solve(number)

    assert solution.result == expected
    assert solution.operand_b == number
    assert solution.operation == "squaring"
    assert solution.verification.verified is True


def test_existing_two_operand_shape_accepts_equal_operands(pipeline) -> None:
    _, _, solver = pipeline

    assert solver.solve(25, 25).result == 625


@pytest.mark.parametrize("number", [14, 24, 100, 126])
def test_non_ending_in_5_input_is_rejected(pipeline, number) -> None:
    _, _, solver = pipeline

    with pytest.raises(ApplicabilityError, match="ending in digit 5"):
        solver.solve(number)


def test_non_square_operation_is_rejected(pipeline) -> None:
    _, _, solver = pipeline

    with pytest.raises(ApplicabilityError, match="only when the operation is squaring"):
        solver.solve(25, 35)


def test_trace_exposes_each_ekadhikena_stage(pipeline) -> None:
    _, _, solver = pipeline

    solution = solver.solve(25)

    assert [step.operation for step in solution.steps] == [
        "input",
        "previous_part",
        "one_more",
        "multiplication",
        "append_25",
        "result",
        "verification",
    ]
    assert solution.steps[0].computed_value == 25
    assert solution.steps[1].computed_value == 2
    assert solution.steps[2].computed_value == 3
    assert solution.steps[3].computed_value == 6
    assert solution.steps[4].computed_value == 625


def test_verification_is_independent(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(25)

    verification = solver.verify(replace(solution, result=626))

    assert verification.verified is False
    assert verification.verification_expression == "25 x 25"
    assert verification.verification_result == 625


def test_explanation_consumes_ekadhikena_trace(pipeline) -> None:
    sanskrit, mathematics, solver = pipeline

    explanation = ExplanationGenerator().generate(
        sanskrit, mathematics, solver.solve(25)
    )

    assert explanation.final_answer == 625
    assert explanation.steps[1].computed_value == 2
    assert explanation.steps[4].operation == "append_25"
    assert explanation.verification["verified"] is True