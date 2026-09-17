from fractions import Fraction

import pytest

from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import (
    InvalidOperandError,
    SopantyadvayamantyamApplicabilityError,
    SopantyadvayamantyamSolver,
)


EXAMPLE_ONE = "1/((x+2)(x+3)) + 1/((x+2)(x+4)) = 1/((x+2)(x+5)) + 1/((x+3)(x+4))"
EXAMPLE_TWO = "1/(x²+7x+12) + 1/(x²+8x+15) = 1/(x²+9x+18) + 1/(x²+9x+20)"
EXAMPLE_THREE = "1/((2x+1)(3x+2)) + 1/((2x+1)(4x+3)) = 1/((2x+1)(5x+4)) + 1/((3x+2)(4x+3))"


@pytest.fixture
def pipeline():
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S13")
    mathematics = MathematicalInterpreter().interpret(decoded)
    return SanskritInterpreter().interpret(decoded), mathematics, SopantyadvayamantyamSolver(mathematics)


@pytest.mark.parametrize(
    ("equation", "expected"),
    [
        (EXAMPLE_ONE, Fraction(-13, 3)),
        (EXAMPLE_TWO, Fraction(-16, 3)),
        (EXAMPLE_THREE, Fraction(-10, 13)),
    ],
)
def test_source_examples_use_the_s13_rule(pipeline, equation, expected):
    _, _, solver = pipeline

    solution = solver.solve(equation)

    assert solution.result == expected
    assert solution.verification.verified is True
    assert solution.steps[4].operation == "s13_apply_rule"
    assert solution.steps[-1].operation == "s13_verification"


def test_non_arithmetic_progression_is_rejected(pipeline):
    _, _, solver = pipeline

    with pytest.raises(SopantyadvayamantyamApplicabilityError, match="arithmetic progression"):
        solver.solve("1/((x+1)(x+3)) + 1/((x+1)(x+4)) = 1/((x+1)(x+5)) + 1/((x+3)(x+4))")


def test_wrong_denominator_arrangement_is_rejected(pipeline):
    _, _, solver = pipeline

    with pytest.raises(SopantyadvayamantyamApplicabilityError, match="form AD"):
        solver.solve("1/((x+2)(x+3)) + 1/((x+2)(x+4)) = 1/((x+3)(x+5)) + 1/((x+2)(x+4))")


def test_insufficient_distinct_factors_are_rejected(pipeline):
    _, _, solver = pipeline

    with pytest.raises(SopantyadvayamantyamApplicabilityError, match="distinct"):
        solver.solve("1/((x+1)(x+2)) + 1/((x+1)(x+3)) = 1/((x+1)(x+2)) + 1/((x+2)(x+3))")


def test_zero_denominator_candidate_is_rejected(pipeline):
    _, _, solver = pipeline

    with pytest.raises(SopantyadvayamantyamApplicabilityError, match="denominator zero"):
        solver.solve("1/((x+1)(2x+2)) + 1/((x+1)(3x+3)) = 1/((x+1)(4x+4)) + 1/((2x+2)(3x+3))")


@pytest.mark.parametrize("value", ["", 42])
def test_empty_or_non_string_input_is_rejected(pipeline, value):
    _, _, solver = pipeline

    with pytest.raises(InvalidOperandError, match="non-empty equation string"):
        solver.solve(value)


def test_nonlinear_factor_is_rejected(pipeline):
    _, _, solver = pipeline

    with pytest.raises(SopantyadvayamantyamApplicabilityError, match="linear factor"):
        solver.solve("1/((x^2+1)(x+2)) + 1/((x^2+1)(x+3)) = 1/((x^2+1)(x+4)) + 1/((x+2)(x+3))")


def test_non_factorable_monic_quadratic_is_rejected(pipeline):
    _, _, solver = pipeline

    with pytest.raises(SopantyadvayamantyamApplicabilityError, match="integer linear factors"):
        solver.solve("1/(x^2+x+1) + 1/(x^2+3x+1) = 1/(x^2+5x+1) + 1/(x^2+4x+1)")


def test_rule_with_zero_x_coefficient_is_rejected(pipeline):
    _, _, solver = pipeline

    with pytest.raises(SopantyadvayamantyamApplicabilityError, match="does not produce a solvable linear equation"):
        solver.solve("1/((7x+1)(4x+2)) + 1/((7x+1)(x+3)) = 1/((7x+1)(-2x+4)) + 1/((4x+2)(x+3))")


def test_multiplication_outside_the_reciprocal_denominator_is_rejected(pipeline):
    _, _, solver = pipeline

    with pytest.raises(SopantyadvayamantyamApplicabilityError, match="complete denominator product"):
        solver.solve("1/(x+2)*(x+3) + 1/(x+2)*(x+4) = 1/(x+2)*(x+5) + 1/(x+3)*(x+4)")


def test_explanation_uses_the_solver_trace(pipeline):
    sanskrit, mathematics, solver = pipeline

    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solver.solve(EXAMPLE_ONE))

    assert explanation.final_answer == Fraction(-13, 3)
    assert [step.operation for step in explanation.steps] == [
        "s13_original_equation",
        "s13_identify_factors",
        "s13_verify_progression",
        "s13_identify_last_terms",
        "s13_apply_rule",
        "s13_substitute_terms",
        "s13_solve_linear",
        "s13_verification",
    ]
    assert explanation.verification["verified"] is True


def test_s13_knowledge_record_preserves_scope_and_provenance():
    sutra = KnowledgeBase.load().get_sutra("S13")

    assert sutra.operations["primary"] == "sopantyadvayamantyam_reciprocal_equation"
    assert sutra.input_specification.input_count == 1
    assert sutra.source["chapter"].startswith("Chapter XVI")
    assert sutra.source["printed_pages"] == [147, 148, 149]
    assert len(sutra.examples) == 3
