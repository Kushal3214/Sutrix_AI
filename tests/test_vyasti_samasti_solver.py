from fractions import Fraction

import pytest
import sympy

from decoder import SanskritInterpreter, SutraDecoder
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import (
    S11Root,
    VyastiSamastiApplicabilityError,
    VyastiSamastiSolver,
)
from solvers.nikhilam_solver import VerificationError

X = sympy.Symbol("x")


@pytest.fixture
def pipeline() -> tuple:
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S11")
    sanskrit = SanskritInterpreter().interpret(decoded)
    mathematics = MathematicalInterpreter().interpret(decoded)
    return sanskrit, mathematics, VyastiSamastiSolver(mathematics)


def test_source_example_returns_all_exact_display_roots(pipeline) -> None:
    _, _, solver = pipeline

    solution = solver.solve("(x+7)^4 + (x+5)^4 = 706")

    assert solution.s11_parameters == (Fraction(6), Fraction(1), Fraction(706))
    assert solution.roots[:2] == (Fraction(-2), Fraction(-10))
    assert str(solution.roots[2]) == "-6 + sqrt(-22)"
    assert str(solution.roots[3]) == "-6 - sqrt(-22)"
    assert solution.verification.verified is True
    assert solution.verification.verification_result


def test_second_symmetric_case_is_solved_without_example_constants(pipeline) -> None:
    _, _, solver = pipeline

    solution = solver.solve("(x+5)^4 + (x-1)^4 = 626")

    assert solution.s11_parameters == (Fraction(2), Fraction(3), Fraction(626))
    assert Fraction(0) in solution.roots
    assert solution.verification.verified is True


def test_fractional_parameters_are_supported(pipeline) -> None:
    _, _, solver = pipeline

    solution = solver.solve(
        "(x+3/4)^4 + (x+1/4)^4 = 41/128"
    )

    assert solution.s11_parameters == (
        Fraction(1, 2),
        Fraction(1, 4),
        Fraction(41, 128),
    )
    assert Fraction(0) in solution.roots
    assert solution.verification.verified is True


def test_large_magnitude_roots_pass_scale_aware_verification(pipeline) -> None:
    _, _, solver = pipeline
    p = 10**20

    solution = solver.solve(
        "(x+1)^4 + (x-1)^4 = 100000000000000000000"
    )
    expected = sympy.Poly((X + 1) ** 4 + (X - 1) ** 4 - p, X).nroots(n=40)
    roots = [
        complex(root.numeric_value if isinstance(root, S11Root) else root)
        for root in solution.roots
    ]

    assert solution.verification.verified is True
    assert all(
        min(abs(complex(expected_root) - root) for root in roots)
        <= 1e-6 * max(1.0, abs(complex(expected_root)))
        for expected_root in expected
    )


def test_ill_conditioned_large_offset_is_not_reported_as_verified(pipeline) -> None:
    _, _, solver = pipeline

    with pytest.raises(VerificationError, match="substitution verification"):
        solver.solve(
            "(x+10000000000000001)^4 + (x+9999999999999999)^4 = 16"
        )


def test_non_symmetric_x_coefficients_are_rejected(pipeline) -> None:
    _, _, solver = pipeline

    with pytest.raises(VyastiSamastiApplicabilityError, match="exactly two fourth-power"):
        solver.solve("(x+7)^4 + (2x+5)^4 = 706")


def test_general_quartic_is_rejected(pipeline) -> None:
    _, _, solver = pipeline

    with pytest.raises(VyastiSamastiApplicabilityError, match="exactly two fourth-power"):
        solver.solve("x^4 - 6x^3 + 11x^2 - 6x = 0")


def test_trace_matches_the_s11_procedure(pipeline) -> None:
    _, _, solver = pipeline

    solution = solver.solve("(x+7)^4 + (x+5)^4 = 706")

    assert [step.operation for step in solution.steps] == [
        "identify_equation",
        "identify_middle_binomial",
        "center_equation",
        "symmetric_expansion",
        "quadratic_in_a_squared",
        "solve_quadratic_in_a_squared",
        "recover_centered_values",
        "convert_roots",
        "s11_verification",
    ]
    assert solution.steps[1].computed_value == Fraction(6)
    assert solution.steps[3].computed_value == Fraction(1)
    assert solution.steps[5].computed_value == Fraction(1444)


def test_explanation_consumes_s11_trace(pipeline) -> None:
    sanskrit, mathematics, solver = pipeline
    solution = solver.solve("(x+7)^4 + (x+5)^4 = 706")

    from explanation import ExplanationGenerator

    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solution)

    assert explanation.final_answer["roots"] == solution.roots
    assert explanation.steps[2].title == "Center the equation"
    assert explanation.verification["verified"] is True


def test_s11_knowledge_metadata_is_populated() -> None:
    sutra = KnowledgeBase.load().get_sutra("S11")

    assert sutra.name == "Vyaṣṭi-Samaṣṭi"
    assert sutra.operations["primary"] == "symmetric_biquadratic"
    assert sutra.input_specification.expected_object == "special symmetric biquadratic equation"
    assert sutra.input_specification.input_count == 1
    assert sutra.input_specification.degree == 4
    assert sutra.applicability_specification.structural_conditions == (
        "exactly two fourth-power binomials",
        "common middle binomial",
        "equal and opposite offsets",
    )
    assert sutra.applicability_specification.implementation_limitations
    assert sutra.examples[0]["expression"].startswith("(x + 7)^4")
