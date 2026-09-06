import pytest

from decoder import SutraDecoder
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import InvalidOperandError, UrdhvaTiryagbhyamSolver


@pytest.fixture
def solver() -> UrdhvaTiryagbhyamSolver:
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S03")
    interpretation = MathematicalInterpreter().interpret(decoded)
    return UrdhvaTiryagbhyamSolver(interpretation)


@pytest.mark.parametrize(
    ("operand_a", "operand_b", "expected"),
    [
        (12, 11, 132),
        (16, 11, 176),
        (21, 14, 294),
        (23, 21, 483),
        (41, 41, 1681),
        (111, 111, 12321),
        (108, 108, 11664),
        (109, 111, 12099),
        (116, 114, 13224),
        (116, 116, 13456),
        (582, 231, 134442),
        (532, 472, 251104),
        (785, 362, 284170),
        (795, 362, 287790),
        (321, 52, 16692),
        (1021, 2103, 2147163),
        (621, 547, 339687),
        (6471, 6212, 40197852),
        # Source/research reported 280269005; independent arithmetic verifies 2802690005.
        (87265, 32117, 2802690005),
        (652, 43, 28036),
    ],
)
def test_source_examples(solver, operand_a, operand_b, expected) -> None:
    solution = solver.solve(operand_a, operand_b)

    assert solution.result == expected
    assert solution.result == operand_a * operand_b
    assert solution.verification.verified is True


def test_unequal_lengths_are_padded_without_changing_inputs(solver) -> None:
    solution = solver.solve(652, 43)

    assert solution.aligned_operands == ("652", "043")
    assert (solution.operand_a, solution.operand_b) == (652, 43)


def test_vertical_and_crosswise_products_are_structured(solver) -> None:
    solution = solver.solve(12, 11)

    assert solution.positional_products[0]["terms"][0]["kind"] == "vertical"
    assert solution.positional_products[1]["terms"][0]["kind"] == "cross-wise"
    assert solution.positional_sums == (2, 3, 1)
    assert solution.output_digits == (2, 3, 1)


def test_carries_are_propagated(solver) -> None:
    solution = solver.solve(999, 999)

    assert solution.result == 999 * 999
    assert max(solution.carries) > 0
    assert solution.steps[3].operation == "carry_propagation"


@pytest.mark.parametrize("operands", [(0, 0), (0, 12345), (1, 98765), (True, 2), (-1, 2)])
def test_edge_cases(solver, operands) -> None:
    if isinstance(operands[0], bool) or operands[0] < 0:
        with pytest.raises(InvalidOperandError):
            solver.solve(*operands)
        return
    solution = solver.solve(*operands)
    assert solution.result == operands[0] * operands[1]
    assert solution.verification.verified is True
