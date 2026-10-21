import pytest
from decoder import SanskritInterpreter, SutraDecoder
from explanation import Explanation, ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import NikhilamSolver, UrdhvaTiryagbhyamSolver


@pytest.fixture
def generator_inputs():
    knowledge_base = KnowledgeBase.load()
    decoded = SutraDecoder(knowledge_base).decode("S02")
    sanskrit = SanskritInterpreter().interpret(decoded)
    mathematics = MathematicalInterpreter().interpret(decoded)
    solver = NikhilamSolver(mathematics)
    return sanskrit, mathematics, solver


def explain(generator_inputs, operand_a: int, operand_b: int) -> Explanation:
    sanskrit, mathematics, solver = generator_inputs
    return ExplanationGenerator().generate(
        sanskrit, mathematics, solver.solve(operand_a, operand_b)
    )


def test_explanation_for_98_by_97_has_structured_trace(generator_inputs) -> None:
    explanation = explain(generator_inputs, 98, 97)

    assert isinstance(explanation, Explanation)
    assert explanation.sutra["name"] == "Nikhilam Navatashcaramam Dashatah"
    assert explanation.steps[0].step_number == 1
    assert explanation.steps[0].operation == "base_selection"
    assert explanation.steps[0].computed_value == 100
    assert explanation.steps[0].expression == (
        "base = 100; right-component width = 2 digits"
    )
    assert explanation.steps[0].status == "calculation"
    assert explanation.final_answer == 9506


def test_explanation_includes_sanskrit_information(generator_inputs) -> None:
    explanation = explain(generator_inputs, 98, 97)

    assert explanation.sutra["sanskrit"] == "निखिलं नवतश्चरमं दशतः"
    assert explanation.sutra["transliteration"] == "Nikhilam Navatashcaramam Dashatah"
    assert explanation.sutra["literal_meaning"] == "All from 9 and the last from 10"


def test_applicability_and_principle_are_source_marked(generator_inputs) -> None:
    explanation = explain(generator_inputs, 98, 97)

    assert explanation.applicability["statements"]
    assert explanation.applicability["status"] == "source_supported"
    assert explanation.principle["text"].startswith("Use a convenient")
    assert explanation.principle["status"] == "source_supported"


@pytest.mark.parametrize(
    ("operand_a", "operand_b", "case", "expected_description"),
    [
        (98, 97, "both_below_base", "Both deviations are negative"),
        (103, 104, "both_above_base", "Both deviations are positive"),
        (103, 97, "mixed", "opposite-signed deviations"),
        (100, 97, "zero_deviation", "equals the base"),
    ],
)
def test_explanation_describes_each_case(
    generator_inputs, operand_a, operand_b, case, expected_description
) -> None:
    explanation = explain(generator_inputs, operand_a, operand_b)

    assert explanation.steps[1].computed_value == (
        operand_a - explanation.steps[0].computed_value,
        operand_b - explanation.steps[0].computed_value,
    )
    cross_step = next(step for step in explanation.steps if step.operation == "cross_adjustment")
    assert explanation.steps[0].computed_value == 100
    assert case in {"both_below_base", "both_above_base", "mixed", "zero_deviation"}
    assert expected_description in cross_step.explanation


def test_padding_carry_and_borrow_are_explained(generator_inputs) -> None:
    padded = explain(generator_inputs, 98, 97)
    carried = explain(generator_inputs, 199, 199)
    borrowed = explain(generator_inputs, 103, 97)

    assert "left-padded with zeroes" in padded.steps[4].explanation
    assert padded.steps[4].computed_value == 6
    assert "carry is added" in carried.steps[4].explanation
    assert carried.steps[4].computed_value == 1
    assert "requires a borrow" in borrowed.steps[4].explanation
    assert borrowed.steps[4].computed_value == 91


def test_base_1000_explanation_preserves_solution_values(generator_inputs) -> None:
    explanation = explain(generator_inputs, 1003, 1007)

    assert explanation.steps[0].computed_value == 1000
    assert explanation.steps[4].computed_value == 21
    assert explanation.steps[4].expression == "21 -> 21 with carry/borrow 0"
    assert explanation.final_answer == 1010021


def test_verification_information_is_included(generator_inputs) -> None:
    explanation = explain(generator_inputs, 98, 97)

    assert explanation.verification == {
        "verified": True,
        "expression": "98 x 97",
        "result": 9506,
        "status": "calculation",
    }
    assert explanation.steps[-1].operation == "verification"


def test_explanation_does_not_calculate_independently(generator_inputs) -> None:
    explanation = explain(generator_inputs, 98, 97)

    assert explanation.final_answer == 9506
    assert explanation.steps[5].computed_value == 9506
    assert explanation.steps[6].computed_value == 9506
    assert explanation.verification["result"] == 9506
    assert explanation.steps[6].expression == "95 * 100 + 6 = 9506"


def test_explanation_remains_consistent_with_solution(generator_inputs) -> None:
    sanskrit, mathematics, solver = generator_inputs
    solution = solver.solve(103, 97)
    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solution)

    assert explanation.final_answer == solution.result
    assert explanation.steps[1].computed_value == (
        solution.deviation_a,
        solution.deviation_b,
    )
    assert explanation.steps[2].computed_value == solution.steps[2].computed_value
    assert explanation.steps[3].computed_value == solution.steps[3].computed_value
    assert explanation.steps[4].computed_value == solution.right_component
    assert explanation.verification["verified"] == solution.verification.verified


def test_urdhva_explanation_uses_solver_trace() -> None:
    knowledge_base = KnowledgeBase.load()
    decoded = SutraDecoder(knowledge_base).decode("S03")
    sanskrit = SanskritInterpreter().interpret(decoded)
    mathematics = MathematicalInterpreter().interpret(decoded)
    solution = UrdhvaTiryagbhyamSolver(mathematics).solve(652, 43)

    explanation = ExplanationGenerator().generate(sanskrit, mathematics, solution)

    assert explanation.sutra["name"] == "Ūrdhva-Tiryagbhyām"
    assert explanation.sutra["literal_meaning"] == "vertically and cross-wise"
    assert explanation.steps[0].computed_value == ("652", "043")
    assert explanation.steps[1].computed_value == solution.steps[1].computed_value
    assert explanation.steps[3].computed_value == solution.carries
    assert explanation.final_answer == solution.result == 28036
    assert explanation.verification["verified"] is True