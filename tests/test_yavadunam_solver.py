from dataclasses import replace
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from main import IMPLEMENTED_SUTRA_IDS, METHOD_METADATA, METHOD_ORDER, build_pipeline
from reasoning import MathematicalInterpreter
from solvers import (
    InvalidOperandError,
    YavadunamApplicabilityError,
    YavadunamSolver,
)


@pytest.fixture
def pipeline():
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S15")
    sanskrit = SanskritInterpreter().interpret(decoded)
    mathematics = MathematicalInterpreter().interpret(decoded)
    return sanskrit, mathematics, YavadunamSolver(mathematics)


@pytest.mark.parametrize(
    ("number", "expected"),
    [
        (9, 81),
        (8, 64),
        (7, 49),
        (97, 9409),
        (87, 7569),
        (91, 8281),
        (113, 12769),
        (965, 931225),
        (996, 992016),
        (998, 996004),
        (9997, 99940009),
        (1007, 1014049),
        (1017, 1034289),
        (9996, 99920016),
    ],
)
def test_source_scoped_squaring_examples(pipeline, number, expected) -> None:
    _, _, solver = pipeline

    solution = solver.solve(number)

    assert solution.result == expected
    assert solution.operation == "squaring"
    assert solution.operand_a == solution.operand_b == number
    assert solution.verification.verified is True


@pytest.mark.parametrize(
    ("number", "expected_square", "expected_cube"),
    [(5, 25, 125), (6, 36, 216), (9, 81, 729)],
)
def test_small_positive_inputs_normalize_square_and_cube(
    pipeline, number, expected_square, expected_cube
) -> None:
    _, _, solver = pipeline

    square = solver.solve(number)
    cube = solver.cube(number)

    assert square.base == cube.base == 10
    assert square.normalization["right_width"] == 1
    assert cube.normalization["right_width"] == 1
    assert square.normalization["right_part_display"] == f"{expected_square % 10}"
    assert cube.normalization["middle_part_display"] == f"{expected_cube // 10 % 10}"
    assert cube.normalization["right_part_display"] == f"{expected_cube % 10}"
    assert cube.normalization["right_carry"] < 0
    assert square.result == expected_square
    assert cube.result == expected_cube
    assert square.verification.verified is True
    assert cube.verification.verified is True
    assert square.verification.verification_result == expected_square
    assert cube.verification.verification_result == expected_cube


@pytest.mark.parametrize(("number", "expected"), [(10, 100), (100, 10000), (1000, 1000000)])
def test_exact_power_of_ten_uses_zero_deviation(pipeline, number, expected) -> None:
    _, _, solver = pipeline

    solution = solver.solve(number)

    assert solution.base == number
    assert solution.case == "exact_base"
    assert solution.deviation_a == 0
    assert solution.result == expected
    assert solution.right_component_display == "0" * (len(str(number)) - 1)


def test_deficiency_square_is_padded_and_carries_when_needed(pipeline) -> None:
    _, _, solver = pipeline

    padded = solver.solve(996)
    carried = solver.solve(87)

    assert padded.right_component_display == "016"
    assert padded.normalization["padding_applied"] is True
    assert carried.normalization["raw_right_part"] == 169
    assert carried.normalization["carry"] == 1
    assert carried.left_component == 75
    assert carried.right_component_display == "69"
    assert carried.result == 7569


def test_excess_square_carry_and_near_base_transition(pipeline) -> None:
    _, _, solver = pipeline

    carried = solver.solve(113)
    below = solver.solve(99)
    exact = solver.solve(100)
    above = solver.solve(101)

    assert carried.case == "above_base"
    assert carried.normalization["carry"] == 1
    assert carried.result == 12769
    assert (below.result, exact.result, above.result) == (9801, 10000, 10201)
    assert (below.case, exact.case, above.case) == (
        "below_base",
        "exact_base",
        "above_base",
    )


@pytest.mark.parametrize("number", [0, -1, 1, 4, 16, 450, 1600])
def test_non_applicable_input_is_rejected(pipeline, number) -> None:
    _, _, solver = pipeline

    with pytest.raises(YavadunamApplicabilityError):
        solver.solve(number)


@pytest.mark.parametrize(
    ("number", "expected_base", "applicable"),
    [
        (5, 10, True),
        (15, 10, True),
        (4, 10, False),
        (16, 10, False),
        (50, 100, True),
        (150, 100, True),
        (49, 100, False),
        (151, 100, False),
    ],
)
def test_symmetric_half_base_applicability_boundary(
    pipeline, number, expected_base, applicable
) -> None:
    _, _, solver = pipeline

    if applicable:
        assert solver.validate_applicability(number) == expected_base
    else:
        with pytest.raises(YavadunamApplicabilityError):
            solver.validate_applicability(number)


def test_non_integer_input_is_rejected(pipeline) -> None:
    _, _, solver = pipeline

    with pytest.raises(InvalidOperandError):
        solver.solve(97.0)
    with pytest.raises(InvalidOperandError):
        solver.solve(True)


def test_trace_shows_yavadunam_procedure_and_independent_verification(pipeline) -> None:
    sanskrit, mathematics, solver = pipeline

    solution = solver.solve(97)
    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solution)

    assert [step.operation for step in solution.steps] == [
        "s15_input",
        "s15_base",
        "s15_deviation",
        "s15_adjustment",
        "s15_square_deviation",
        "s15_normalization",
        "s15_assembly",
        "s15_result",
        "s15_verification",
    ]
    assert [step.expression for step in solution.steps][2:7] == [
        "deficiency = 100 - 97 = 3",
        "97 - 3 = 94",
        "3² = 9",
        "94|9 -> 94|09; carry 0; right width 2",
        "94|09",
    ]
    assert explanation.final_answer == 9409
    assert explanation.steps[1].explanation.endswith("base is 100; the solver chooses by relative deviation.")
    assert "deficiency" in explanation.steps[2].explanation
    assert "Reduce the number" in explanation.steps[3].explanation
    assert "Square the deficiency" in explanation.steps[4].explanation
    assert "Pad the right portion" in explanation.steps[5].explanation
    assert "Yāvadūnam" in explanation.steps[7].explanation
    assert explanation.verification["verified"] is True
    assert explanation.verification["expression"] == "97² = 9409"


def test_source_cubing_example_has_separate_three_portion_trace(pipeline) -> None:
    sanskrit, mathematics, solver = pipeline

    solution = solver.cube(104)
    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solution)

    assert solution.operation == "cubing"
    assert solution.result == 1124864
    assert solution.normalization["left_part"] == 112
    assert solution.normalization["middle_part"] == 48
    assert solution.normalization["right_part"] == 64
    assert [step.operation for step in solution.steps] == [
        "s15_cube_input",
        "s15_cube_base",
        "s15_cube_deviation",
        "s15_cube_adjustment",
        "s15_cube_middle",
        "s15_cube_right",
        "s15_cube_normalization",
        "s15_cube_assembly",
        "s15_cube_result",
        "s15_cube_verification",
    ]
    assert solution.steps[3].expression == "104 + 2(4) = 112"
    assert solution.steps[4].expression == "3 × 4² = 48"
    assert solution.steps[5].expression == "(4)³ = 64"
    assert explanation.final_answer == 1124864
    assert explanation.verification["expression"] == "104³ = 1124864"
    assert explanation.verification["verified"] is True


def test_verification_detects_a_changed_result(pipeline) -> None:
    _, _, solver = pipeline
    solution = solver.solve(97)

    verification = solver.verify(replace(solution, result=9408))

    assert verification.verified is False
    assert verification.verification_result == 9409


def test_s15_registration_and_streamlit_solver_integration() -> None:
    assert METHOD_METADATA["S15"] == {
        "implementation_method_number": 14,
        "sutra_number": 10,
        "sutra_id": "S15",
        "display_name": "Yāvadūnam",
    }
    assert "S15" in IMPLEMENTED_SUTRA_IDS
    assert ("Method 14 — Yāvadūnam", "S15") in METHOD_ORDER

    app = AppTest.from_file(Path(__file__).parent.parent / "main.py", default_timeout=15)
    app.session_state["selected_method"] = "Method 14 — Yāvadūnam"
    app.run()

    assert not app.exception
    assert [widget.label for widget in app.number_input] == ["Number"]
    assert app.number_input[0].value == 97
    next(item for item in app.button if item.label == "Solve step-by-step").click().run()

    assert not app.exception
    assert app.session_state["solution_S15"].result == 9409
    assert app.session_state["explanation_S15"].verification["verified"] is True


def test_streamlit_routes_the_source_cubing_operation() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py", default_timeout=15)
    app.session_state["selected_method"] = "Method 14 — Yāvadūnam"
    app.run()

    app.selectbox[0].set_value("Cube")
    app.number_input[0].set_value(104)
    next(item for item in app.button if item.label == "Solve step-by-step").click().run()

    assert not app.exception
    assert app.session_state["solution_S15"].operation == "cubing"
    assert app.session_state["solution_S15"].result == 1124864
    assert app.session_state["explanation_S15"].verification["verified"] is True


def test_pipeline_dispatches_the_s15_solver() -> None:
    _, mathematics, solver, _ = build_pipeline("S15")

    assert mathematics.primary_operation == "squaring"
    assert isinstance(solver, YavadunamSolver)
    assert solver.solve(113).result == 12769
    assert solver.cube(104).result == 1124864
