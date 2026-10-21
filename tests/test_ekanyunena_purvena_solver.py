import pytest

from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import (
    EkanyunenaPurvenaApplicabilityError,
    EkanyunenaPurvenaSolver,
    InvalidOperandError,
)


@pytest.fixture
def pipeline():
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S14")
    mathematics = MathematicalInterpreter().interpret(decoded)
    return SanskritInterpreter().interpret(decoded), mathematics, EkanyunenaPurvenaSolver(mathematics)


@pytest.mark.parametrize(
    ("multiplicand", "multiplier", "expected", "case"),
    [
        (9, 9, 81, "same_digit_count"),
        (11, 99, 1089, "same_digit_count"),
        (777, 999, 776223, "same_digit_count"),
        (7, 99, 693, "shorter_multiplicand"),
        (79, 999, 78921, "shorter_multiplicand"),
        (43, 9, 387, "longer_multiplicand"),
        (122, 9, 1098, "longer_multiplicand"),
        (112, 99, 11088, "longer_multiplicand"),
        (11119, 99, 1100781, "longer_multiplicand"),
        (15639, 99, 1548261, "longer_multiplicand"),
    ],
)
def test_source_derived_all_nines_cases(pipeline, multiplicand, multiplier, expected, case):
    _, _, solver = pipeline

    solution = solver.solve(multiplicand, multiplier)

    assert solution.result == expected
    assert solution.case == case
    assert solution.verification.verified is True


def test_shorter_case_preserves_leading_zeroes(pipeline):
    _, _, solver = pipeline

    solution = solver.solve(7, 99)

    assert solution.normalization["padded_multiplicand"] == "07"
    assert solution.right_component_display == "93"
    assert solution.steps[3].operation == "s14_padding"


def test_same_digit_case_preserves_leading_zeroes_in_complement(pipeline):
    _, _, solver = pipeline

    solution = solver.solve(979, 999)

    assert solution.right_component_display == "021"


@pytest.mark.parametrize("multiplier", [8, 98, 909, 9998, 0, -9])
def test_non_all_nines_multiplier_is_rejected(pipeline, multiplier):
    _, _, solver = pipeline

    with pytest.raises(EkanyunenaPurvenaApplicabilityError):
        solver.solve(11, multiplier)


@pytest.mark.parametrize("multiplicand", [0, -1])
def test_non_positive_multiplicand_is_rejected(pipeline, multiplicand):
    _, _, solver = pipeline

    with pytest.raises(EkanyunenaPurvenaApplicabilityError):
        solver.solve(multiplicand, 9)


def test_non_integer_input_is_rejected(pipeline):
    _, _, solver = pipeline

    with pytest.raises(InvalidOperandError):
        solver.solve(11.0, 99)
    with pytest.raises(InvalidOperandError):
        solver.solve(11, 99.0)


def test_explanation_uses_the_s14_trace(pipeline):
    sanskrit, mathematics, solver = pipeline

    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solver.solve(122, 9))

    assert explanation.final_answer == 1098
    assert explanation.steps[3].operation == "s14_split"
    assert explanation.steps[-1].operation == "s14_verification"
    assert explanation.verification["verified"] is True


def test_s14_knowledge_record_preserves_scope():
    sutra = KnowledgeBase.load().get_sutra("S14")

    assert sutra.operations["primary"] == "all_nines_multiplication"
    assert sutra.input_specification.input_count == 2
    assert sutra.additional_data["sutra_number"] == 14
