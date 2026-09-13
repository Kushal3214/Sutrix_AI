import pytest

from knowledge import KnowledgeBase
from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from reasoning import MathematicalInterpreter
from solvers import (
    InvalidOperandError,
    SesanyankenacaramenApplicabilityError,
    SesanyankenacaramenSolver,
)


@pytest.fixture
def solver_context():
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S12")
    mathematics = MathematicalInterpreter().interpret(decoded)
    return (
        SanskritInterpreter().interpret(decoded),
        mathematics,
        SesanyankenacaramenSolver(mathematics),
    )


@pytest.mark.parametrize(
    ("denominator", "caramanka", "period", "remainders"),
    [
        (7, 7, "142857", (3, 2, 6, 4, 5, 1)),
        (13, 3, "076923", (10, 9, 12, 3, 4, 1)),
        (17, 7, "0588235294117647", (10, 15, 14, 4, 6, 9, 5, 16, 7, 2, 3, 13, 11, 8, 12, 1)),
        (19, 1, "052631578947368421", (10, 5, 12, 6, 3, 11, 15, 17, 18, 9, 14, 7, 13, 16, 8, 4, 2, 1)),
    ],
)
def test_source_examples_use_exact_remainders_and_caramanka(
    solver_context, denominator, caramanka, period, remainders
):
    _, _, solver = solver_context
    solution = solver.solve(denominator)

    assert solution.caramanka == caramanka
    assert solution.remainder_sequence == remainders
    assert solution.recurring_decimal == f"0.{period}"
    assert solution.period_length == len(period)
    assert solution.verification.verified is True


def test_denominator_ending_in_nine_does_not_use_nine_as_caramanka(solver_context):
    _, _, solver = solver_context

    solution = solver.solve(19)

    assert solution.last_digit_of_denominator == 9
    assert solution.caramanka == 1
    assert solution.caramanka != solution.last_digit_of_denominator


@pytest.mark.parametrize("denominator", [3, 9, 11, 29, 39])
def test_additional_valid_denominators_are_verified(solver_context, denominator):
    _, _, solver = solver_context

    solution = solver.solve(denominator)

    assert solution.verification.verified is True
    assert (solution.last_digit_of_denominator * solution.caramanka) % 10 == 9


def test_explanation_exposes_structured_s12_answer(solver_context):
    sanskrit, mathematics, solver = solver_context
    solution = solver.solve(19)
    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solution)

    assert explanation.final_answer == {
        "recurring_decimal": "0.052631578947368421...",
        "period_length": 18,
        "caramanka": 1,
    }
    assert explanation.steps[2].operation == "generate_remainders"
    assert explanation.steps[3].computed_value == solution.quotient_digit_sequence


@pytest.mark.parametrize("value", [0, -7, 1, 10, 20, 25, 50, 100])
def test_invalid_denominators_are_rejected(solver_context, value):
    _, _, solver = solver_context

    with pytest.raises(SesanyankenacaramenApplicabilityError):
        solver.solve(value)


def test_non_integer_denominator_is_rejected(solver_context):
    _, _, solver = solver_context

    with pytest.raises(InvalidOperandError):
        solver.solve(7.0)
