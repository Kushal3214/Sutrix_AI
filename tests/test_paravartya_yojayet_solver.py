import pytest

from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import ParavartyaYojayetSolver, UnsupportedDivisionError


@pytest.fixture
def inputs():
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S04")
    mathematics = MathematicalInterpreter().interpret(decoded)
    sanskrit = SanskritInterpreter().interpret(decoded)
    return sanskrit, mathematics, ParavartyaYojayetSolver(mathematics)


@pytest.mark.parametrize("dividend, divisor, quotient, remainder", [(1234, 112, 11, 2), (1241, 112, 11, 9)])
def test_verified_divisions(inputs, dividend, divisor, quotient, remainder) -> None:
    _, _, solver = inputs
    solution = solver.solve(dividend, divisor)

    assert (solution.quotient, solution.remainder) == (quotient, remainder)
    assert solution.verification.verified is True
    assert solution.verification.verification_result == dividend


def test_negative_working_remainder_uses_borrow(inputs) -> None:
    _, _, solver = inputs
    solution = solver.solve(1000, 112)

    assert (solution.quotient, solution.remainder) == (8, 104)
    assert any(correction["type"] == "borrow" for correction in solution.corrections)
    assert solution.verification.verified is True


def test_unsupported_divisor_is_explicit(inputs) -> None:
    _, _, solver = inputs

    with pytest.raises(UnsupportedDivisionError, match="leading digit 1"):
        solver.solve(1234, 212)


def test_explanation_contains_readable_division_trace(inputs) -> None:
    sanskrit, mathematics, solver = inputs
    solution = solver.solve(1234, 112)
    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solution)

    assert explanation.sutra["sanskrit"] == "परावर्त्य योजयेत्"
    assert explanation.sutra["transliteration"] == "Parāvartya Yojayet"
    assert explanation.sutra["literal_meaning"] == "Transpose and apply."
    assert explanation.final_answer == {"quotient": 11, "remainder": 2}
    assert explanation.verification["verified"] is True
    assert all("{" not in step.expression for step in explanation.steps)
    assert explanation.steps[1].operation == "transpose_coefficients"
    assert explanation.steps[2].operation == "successive_quotients"
