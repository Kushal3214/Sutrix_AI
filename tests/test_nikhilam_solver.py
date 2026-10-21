from dataclasses import replace

import pytest

from decoder import SutraDecoder
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import (
    InvalidOperandError,
    NikhilamSolver,
)


@pytest.fixture
def solver() -> NikhilamSolver:
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S02")
    interpretation = MathematicalInterpreter().interpret(decoded)
    return NikhilamSolver(interpretation)


@pytest.mark.parametrize(
    ("operand_a", "operand_b", "expected", "base", "case"),
    [
        (98, 97, 9506, 100, "both_below_base"),
        (96, 94, 9024, 100, "both_below_base"),
        (103, 104, 10712, 100, "both_above_base"),
        (103, 97, 9991, 100, "mixed"),
        (995, 997, 992015, 1000, "both_below_base"),
        (1003, 1007, 1010021, 1000, "both_above_base"),
    ],
)
def test_supported_nikhilam_cases(
    solver, operand_a, operand_b, expected, base, case
) -> None:
    solution = solver.solve(operand_a, operand_b)

    assert solution.result == expected
    assert solution.base == base
    assert solution.case == case
    assert solution.verification.verified is True


@pytest.mark.parametrize(
    ("operand_a", "operand_b", "expected", "base", "right_display"),
    [
        (9998, 9997, 99950006, 10000, "0006"),
        (9999, 9998, 99970002, 10000, "0002"),
        (99998, 99997, 9999500006, 100000, "00006"),
        (999, 998, 997002, 1000, "002"),
        (98, 97, 9506, 100, "06"),
        (102, 103, 10506, 100, "06"),
        (97, 103, 9991, 100, "91"),
        (100, 98, 9800, 100, "00"),
    ],
)
def test_dynamic_power_of_ten_bases_preserve_width_and_result(
    solver, operand_a, operand_b, expected, base, right_display
) -> None:
    solution = solver.solve(operand_a, operand_b)

    assert solution.result == expected
    assert solution.base == base
    assert solution.right_component_display == right_display
    assert solution.normalization["right_width"] == len(str(base)) - 1
    assert solution.steps[0].details["right_component_width"] == len(str(base)) - 1
    assert solution.steps[0].expression.endswith(
        f"right-component width = {len(str(base)) - 1} digits"
    )
    assert solution.verification.verified is True


def test_exact_base_and_zero_deviation(solver) -> None:
    solution = solver.solve(100, 97)

    assert solution.case == "zero_deviation"
    assert solution.deviation_a == 0
    assert solution.result == 9700
    assert solution.right_component_display == "00"


def test_zero_padding_is_structured(solver) -> None:
    solution = solver.solve(98, 97)

    assert solution.right_component == 6
    assert solution.right_component_display == "06"
    assert solution.normalization["padding_applied"] is True


def test_right_component_carry_is_normalized(solver) -> None:
    solution = solver.solve(199, 199)

    assert solution.result == 39601
    assert solution.right_component == 1
    assert solution.right_component_display == "01"
    assert solution.normalization["carry_or_borrow"] == 98
    assert solution.left_component == 396


def test_mixed_negative_right_component_uses_borrow(solver) -> None:
    solution = solver.solve(103, 97)

    assert solution.right_component == -9 % 100
    assert solution.normalization["carry_or_borrow"] == -1
    assert solution.result == 9991


def test_different_digit_widths_are_supported(solver) -> None:
    solution = solver.solve(9, 10)

    assert solution.base == 10
    assert solution.result == 90


def test_trace_contains_structured_stages(solver) -> None:
    solution = solver.solve(98, 97)

    assert [step.number for step in solution.steps] == list(range(1, 9))
    assert solution.steps[2].computed_value == 95
    assert solution.steps[3].computed_value == 6
    assert solution.steps[5].operation == "composition"
    assert solution.steps[7].operation == "verification"


def test_verification_is_separate_and_can_report_failure(solver) -> None:
    solution = solver.solve(98, 97)
    incorrect = replace(solution, result=9507)

    verification = solver.verify(incorrect)

    assert verification.verified is False
    assert verification.verification_result == 9506


@pytest.mark.parametrize("operands", [(1.5, 2), (True, 2), (-1, 2), ("98", 97)])
def test_invalid_operands_raise_clear_error(solver, operands) -> None:
    with pytest.raises(InvalidOperandError, match="must be"):
        solver.solve(*operands)


def test_solver_selects_dynamic_base_for_exact_five_digit_power(solver) -> None:
    solution = solver.solve(10000, 10000)

    assert solution.base == 10000
    assert solution.result == 100000000
    assert solution.right_component_display == "0000"