from pathlib import Path

import streamlit as st
from streamlit.testing.v1 import AppTest

from main import (
    IMPLEMENTED_SUTRA_IDS,
    METHOD_METADATA,
    METHOD_ORDER,
    _record_history_entry,
    build_pipeline,
    check_sutra_applicability,
    format_step_presentation,
)


def test_s12_is_registered_and_routes_the_recurring_decimal_pipeline() -> None:
    assert METHOD_METADATA["S12"] == {
        "implementation_method_number": 11,
        "sutra_number": 12,
        "sutra_id": "S12",
        "display_name": "Śeṣāṇyaṅkena Carameṇa",
    }
    assert "S12" in IMPLEMENTED_SUTRA_IDS
    assert ("Method 11 — Śeṣāṇyaṅkena Carameṇa", "S12") in METHOD_ORDER

    sanskrit, mathematics, solver, generator = build_pipeline("S12")
    solution = solver.solve(19)
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert mathematics.primary_operation == "recurring_decimal"
    assert explanation.final_answer["recurring_decimal"] == "0.052631578947368421..."
    assert explanation.verification["verified"] is True


def test_s13_is_registered_and_routes_the_special_reciprocal_pipeline() -> None:
    assert METHOD_METADATA["S13"] == {
        "implementation_method_number": 12,
        "sutra_number": 13,
        "sutra_id": "S13",
        "display_name": "Sopāntyadvayamantyam",
    }
    assert "S13" in IMPLEMENTED_SUTRA_IDS
    assert ("Method 12 — Sopāntyadvayamantyam", "S13") in METHOD_ORDER

    sanskrit, mathematics, solver, generator = build_pipeline("S13")
    solution = solver.solve(
        "1/((x+2)(x+3)) + 1/((x+2)(x+4)) = 1/((x+2)(x+5)) + 1/((x+3)(x+4))"
    )
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert mathematics.primary_operation == "sopantyadvayamantyam_reciprocal_equation"
    assert str(explanation.final_answer) == "-13/3"
    assert explanation.verification["verified"] is True


def test_s13_ui_uses_equation_input_and_rejects_wrong_structure() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py", default_timeout=15)
    app.session_state["selected_method"] = "Method 12 — Sopāntyadvayamantyam"
    app.run()

    assert not app.exception
    assert app.text_input[0].label == "Equation"
    assert any("147, 148, 149" in item.value for item in app.markdown)
    app.text_input[0].set_value("1/((x+1)(x+2)) + 1/((x+1)(x+3)) = 1/((x+2)(x+4)) + 1/((x+2)(x+3))")
    next(item for item in app.button if item.label == "Solve step-by-step").click().run()

    assert "form AD" in app.session_state["error_S13"]


def test_s12_ui_applicability_rejects_non_recurring_denominators() -> None:
    assert check_sutra_applicability("S12", 19, 0) == (True, "", None)
    applicable, message, _ = check_sutra_applicability("S12", 20, 0)
    assert applicable is False
    assert "not divisible by 2 or 5" in message


def test_s11_is_marked_implemented_in_the_library_status_registry() -> None:
    assert "S11" in IMPLEMENTED_SUTRA_IDS
    assert METHOD_METADATA["S11"] == {
        "implementation_method_number": 10,
        "sutra_number": 11,
        "sutra_id": "S11",
        "display_name": "Vyaṣṭi-Samaṣṭi",
    }


def test_s11_is_registered_for_sutra_library_selection() -> None:
    assert ("Method 10 — Vyaṣṭi-Samaṣṭi", "S11") in METHOD_ORDER


def test_s11_ui_uses_equation_input_and_solves_source_example() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py", default_timeout=15)
    app.session_state["selected_method"] = "Method 10 — Vyaṣṭi-Samaṣṭi"
    app.run()

    assert not app.exception
    assert app.text_input[0].label == "Equation"
    assert app.text_input[0].value == "(x+7)^4 + (x+5)^4 = 706"
    assert not any("two numbers" in item.value for item in app.caption)

    app.text_input[0].set_value("(x+7)^4 + (x+5)^4 = 706")
    next(item for item in app.button if item.label == "Solve step-by-step").click().run()

    assert not app.exception
    solution = app.session_state["solution_S11"]
    assert solution.verification.verified is True
    assert tuple(str(root) for root in solution.roots) == (
        "-2",
        "-10",
        "-6 + sqrt(-22)",
        "-6 - sqrt(-22)",
    )


def test_frontend_builds_both_method_pipelines() -> None:
    sanskrit, mathematics, solver, generator = build_pipeline("S03")
    solution = solver.solve(652, 43)
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert sanskrit.sanskrit == "ऊर्ध्वतिर्यग्भ्याम्"
    assert sanskrit.transliteration == "Ūrdhva-tiryagbhyām"
    assert sanskrit.translation == "vertically and cross-wise"
    assert solution.result == 28036
    assert explanation.steps[0].operation == "alignment"
    assert explanation.steps[1].operation == "vertical_crosswise"
    product_expression, product_value = format_step_presentation(explanation.steps[1])
    assert product_expression == (
        "Units: 2 × 3 = 6<br>"
        "Tens: 5 × 3 + 2 × 4 = 15 + 8 = 23<br>"
        "Hundreds: 6 × 3 + 5 × 4 + 2 × 0 = 18 + 20 + 0 = 38<br>"
        "Thousands: 6 × 4 + 5 × 0 = 24 + 0 = 24<br>"
        "Ten-thousands: 6 × 0 = 0"
    )
    assert product_value == ""
    assert "position" not in product_expression
    assert "Nikhilam components" not in explanation.steps[5].explanation

    _, _, nikhilam_solver, _ = build_pipeline("S02")
    assert nikhilam_solver.solve(98, 97).result == 9506


def test_method_metadata_separates_implementation_order_from_sutra_id() -> None:
    assert METHOD_METADATA["S02"] == {
        "implementation_method_number": 1,
        "sutra_number": None,
        "sutra_id": "S02",
        "display_name": "Nikhilam Navatashcaramam Dashatah",
    }
    assert METHOD_METADATA["S03"] == {
        "implementation_method_number": 2,
        "sutra_number": None,
        "sutra_id": "S03",
        "display_name": "Ūrdhva-Tiryagbhyām",
    }
    assert METHOD_METADATA["S04"] == {
        "implementation_method_number": 3,
        "sutra_number": 4,
        "sutra_id": "S04",
        "display_name": "Parāvartya Yojayet",
    }
    assert METHOD_METADATA["S06"] == {
        "implementation_method_number": 5,
        "sutra_number": 5,
        "sutra_id": "S06",
        "display_name": "Śūnyam Sāmyasamuccaye",
    }
    assert METHOD_METADATA["S08"] == {
        "implementation_method_number": 7,
        "sutra_number": 7,
        "sutra_id": "S08",
        "display_name": "Sankalana-Vyavakalanabhyam",
    }
    assert METHOD_METADATA["S09"] == {
        "implementation_method_number": 8,
        "sutra_number": 8,
        "sutra_id": "S09",
        "display_name": "Pūrṇāpūrṇābhyām",
    }
    assert METHOD_METADATA["S10"] == {
        "implementation_method_number": 9,
        "sutra_number": 9,
        "sutra_id": "S10",
        "display_name": "Calana-Kalanābhyām",
    }


def test_frontend_routes_method_04_to_division_pipeline() -> None:
    sanskrit, mathematics, solver, generator = build_pipeline("S04")
    solution = solver.solve(1234, 112)
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert mathematics.primary_operation == "division"
    assert solution.quotient == 11
    assert solution.remainder == 2
    assert explanation.final_answer == {"quotient": 11, "remainder": 2}


def test_frontend_routes_method_05_to_ekadhikena_pipeline() -> None:
    sanskrit, mathematics, solver, generator = build_pipeline("S05")

    solution = solver.solve(25, 25)
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert mathematics.primary_operation == "squaring"
    assert solution.result == 625
    assert explanation.final_answer == 625


def test_frontend_routes_method_05_to_sunyam_pipeline() -> None:
    sanskrit, mathematics, solver, generator = build_pipeline("S06")

    solution = solver.solve(9, 1, 7, 1)
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert sanskrit.sanskrit == "शून्यं साम्यसमुच्चये"
    assert mathematics.primary_operation == "linear_equation"
    assert solution.result == -1
    assert solution.verification.verified is True
    assert explanation.final_answer == -1
    assert explanation.steps[-1].operation == "substitution_verification"


def test_frontend_routes_method_06_to_anurupye_pipeline() -> None:
    sanskrit, mathematics, solver, generator = build_pipeline("S07")

    solution = solver.solve(2, 3, 10, 4, 5, 20)
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert sanskrit.sanskrit == "अनुरूप्ये शून्यमन्यत्"
    assert mathematics.primary_operation == "simultaneous_linear_equations"
    assert explanation.final_answer == {"x": 5, "y": 0}
    assert explanation.verification["result"] == (10, 20)


def test_frontend_routes_method_07_to_sankalana_pipeline() -> None:
    sanskrit, mathematics, solver, generator = build_pipeline("S08")

    solution = solver.solve(2, 3, 13, 12)
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert sanskrit.sanskrit == "सङ्कलनव्यवकलनाभ्याम्"
    assert mathematics.primary_operation == "simultaneous_linear_equations"
    assert explanation.final_answer == {"x": 2, "y": 3}
    assert explanation.verification["result"] == (13, 12)


def test_frontend_routes_method_08_to_purnapurnabhyam_pipeline() -> None:
    sanskrit, mathematics, solver, generator = build_pipeline("S09")

    solution = solver.solve(-6, 11, -6)
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert sanskrit.sanskrit == "पूर्णापूर्णाभ्याम्"
    assert mathematics.primary_operation == "cubic_completion"
    assert explanation.final_answer == {"roots": (1, 2, 3)}
    assert explanation.verification["result"] == (0, 0, 0)


def test_sankalana_applicability_requires_integer_intermediates() -> None:
    applicable, message, recommendation = check_sutra_applicability(
        "S08", 2, 3, 13, 12
    )

    assert applicable is True
    assert message == ""
    assert recommendation is None

    invalid, invalid_message, _ = check_sutra_applicability("S08", 2, 4, 1, 2)
    assert invalid is False
    assert "(c + d) / (a + b)" in invalid_message


def test_anurupye_applicability_uses_exact_proportionality() -> None:
    applicable, message, recommendation = check_sutra_applicability(
        "S07", 2, 3, 10, 4, 5, 20
    )

    assert applicable is True
    assert message == ""
    assert recommendation is None

    invalid, invalid_message, _ = check_sutra_applicability(
        "S07", 2, 3, 10, 4, 5, 21
    )
    assert invalid is False
    assert "not proportional" in invalid_message


def test_sunyam_applicability_rejects_mismatched_factors() -> None:
    applicable, message, recommendation = check_sutra_applicability("S06", 9, 1, 7, 2)

    assert applicable is False
    assert "linear factors must be identical" in message
    assert recommendation is None


def test_nikhilam_applicability_rejects_unsuitable_inputs() -> None:
    applicable, message, recommendation = check_sutra_applicability("S02", 132, 42)

    assert applicable is False
    assert "This sutra is not suitable for these inputs." in message
    assert recommendation == "Ūrdhva-Tiryagbhyām"

    applicable_ok, _, recommendation_ok = check_sutra_applicability("S02", 98, 97)
    assert applicable_ok is True
    assert recommendation_ok is None


def test_history_records_successful_solves() -> None:
    st.session_state.clear()
    _record_history_entry(
        "Method 01 — Nikhilam Navatashcaramam Dashatah",
        "S02",
        98,
        97,
        "9506",
        True,
    )

    history = st.session_state["history"]
    assert len(history) == 1
    assert history[0]["result"] == "9506"
    assert history[0]["verified"] is True


def test_s10_user_coefficients_survive_solve_rerun() -> None:
    app = AppTest.from_file(Path(__file__).parents[1] / "main.py")
    app.session_state["selected_method"] = "Method 09 — Calana-Kalanābhyām"
    app.run()

    for widget, value in zip(app.number_input, (1, -1, -5, 3)):
        widget.set_value(value)
    next(button for button in app.button if button.label == "Solve step-by-step").click()
    app.run()

    assert [widget.value for widget in app.number_input] == [1, -1, -5, 3]
