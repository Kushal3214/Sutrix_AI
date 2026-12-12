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
from ui.styles import base_css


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


def test_s14_is_registered_and_routes_the_all_nines_pipeline() -> None:
    assert METHOD_METADATA["S14"] == {
        "implementation_method_number": 13,
        "sutra_number": 14,
        "sutra_id": "S14",
        "display_name": "Ekanyūnena Pūrveṇa",
    }
    assert "S14" in IMPLEMENTED_SUTRA_IDS
    assert ("Method 13 — Ekanyūnena Pūrveṇa", "S14") in METHOD_ORDER

    sanskrit, mathematics, solver, generator = build_pipeline("S14")
    solution = solver.solve(43, 9)
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert mathematics.primary_operation == "all_nines_multiplication"
    assert explanation.final_answer == 387
    assert explanation.verification["verified"] is True


def test_s14_ui_rejects_a_non_all_nines_multiplier() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py", default_timeout=15)
    app.session_state["selected_method"] = "Method 13 — Ekanyūnena Pūrveṇa"
    app.run()

    assert not app.exception
    assert [widget.label for widget in app.number_input] == ["Multiplicand", "All-9 multiplier"]
    app.number_input[0].set_value(11)
    app.number_input[1].set_value(98)
    next(item for item in app.button if item.label == "Solve step-by-step").click().run()

    assert "entirely of digit 9" in app.session_state["error_S14"]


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


def test_anurupye_ui_shows_input_requirements_without_initial_validation() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py")
    app.session_state["selected_method"] = "Method 06 — Anurupye Shunyamanyat"
    app.run()

    assert not app.exception
    assert not app.warning
    markdown = "\n".join(item.value for item in app.markdown)
    assert "Input Requirements" in markdown
    assert "ax + by = c" in markdown
    assert "dx + ey = f" in markdown
    assert "af = cd" in markdown
    assert "bd ≠ ae" in markdown
    assert "must not be fully proportional" in markdown
    assert "2x + 3y = 10" in markdown
    assert "4x + 5y = 20" in markdown


def test_anurupye_ui_shows_condition_comparison_only_after_invalid_solve() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py")
    app.session_state["selected_method"] = "Method 06 — Anurupye Shunyamanyat"
    app.run()
    for widget, value in zip(app.number_input, (2, 3, 10, 4, 5, 21)):
        widget.set_value(value)
    app.run()

    assert not app.exception
    assert not app.warning
    next(
        button for button in app.button if button.label == "Solve step-by-step"
    ).click().run()

    assert not app.exception
    assert len(app.warning) == 1
    assert "Required: a × f = c × d." in app.warning[0].value
    assert "2 × 21 = 42; 10 × 4 = 40." in app.warning[0].value
    assert "Could not solve this input" not in "\n".join(
        item.value for item in app.markdown
    )
    assert "solution_S07" not in app.session_state


def test_anurupye_ui_correction_clears_warning_and_runs_solver() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py")
    app.session_state["selected_method"] = "Method 06 — Anurupye Shunyamanyat"
    app.run()
    for widget, value in zip(app.number_input, (2, 3, 10, 4, 5, 21)):
        widget.set_value(value)
    app.run()
    next(
        button for button in app.button if button.label == "Solve step-by-step"
    ).click().run()

    assert app.warning
    assert "solution_S07" not in app.session_state
    app.number_input[5].set_value(20)
    app.run()
    next(
        button for button in app.button if button.label == "Solve step-by-step"
    ).click().run()

    assert not app.exception
    assert not app.warning
    assert app.session_state["solution_S07"].verification.verified is True
    assert app.session_state["explanation_S07"].final_answer == {"x": 5, "y": 0}


def test_sunyam_applicability_rejects_mismatched_factors() -> None:
    applicable, message, recommendation = check_sutra_applicability("S06", 9, 1, 7, 2)

    assert applicable is False
    assert "linear factors must be identical" in message
    assert recommendation is None


def test_sunyam_ui_initial_state_has_no_pq_warning_and_solve_is_clickable() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py")
    app.session_state["selected_method"] = "Method 05 — Śūnyam Sāmyasamuccaye"
    app.run()

    assert not app.exception
    assert not app.warning
    solve_button = next(
        button for button in app.button if button.label == "Solve step-by-step"
    )
    assert solve_button.disabled is False


def test_sunyam_ui_shows_warning_only_after_mismatched_solve_click() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py")
    app.session_state["selected_method"] = "Method 05 — Śūnyam Sāmyasamuccaye"
    app.run()

    app.number_input[0].set_value(9)
    app.number_input[1].set_value(4)
    app.number_input[2].set_value(7)
    app.number_input[3].set_value(1)
    app.run()

    assert not app.exception
    assert not app.warning
    next(
        button for button in app.button if button.label == "Solve step-by-step"
    ).click().run()

    assert not app.exception
    assert any(
        warning.value == "p must be equal to q for Śūnyam Sāmyasamuccaye."
        and warning.proto.icon == "⚠"
        for warning in app.warning
    )
    assert "error_S06" not in app.session_state
    assert "solution_S06" not in app.session_state
    assert not any(
        "Could not solve this input" in item.value for item in app.markdown
    )


def test_sunyam_ui_rejects_equal_coefficients_only_after_solve_click() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py")
    app.session_state["selected_method"] = "Method 05 — Śūnyam Sāmyasamuccaye"
    app.run()

    for widget, value in zip(app.number_input, (7, 1, 7, 1)):
        widget.set_value(value)
    app.run()

    assert not app.exception
    assert not app.warning
    assert "error_S06" not in app.session_state
    assert "solution_S06" not in app.session_state

    next(
        button for button in app.button if button.label == "Solve step-by-step"
    ).click().run()

    message = (
        "A must not be equal to B. For Śūnyam Sāmyasamuccaye, "
        "A ≠ B is required."
    )
    assert not app.exception
    assert app.session_state["error_S06"] == message
    assert any(message in item.value for item in app.markdown)
    assert not any(
        "both sides are identical" in item.value for item in app.markdown
    )
    assert "solution_S06" not in app.session_state


def test_sunyam_ui_equal_factors_solve_without_warning() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py")
    app.session_state["selected_method"] = "Method 05 — Śūnyam Sāmyasamuccaye"
    app.run()

    app.number_input[0].set_value(9)
    app.number_input[1].set_value(4)
    app.number_input[2].set_value(7)
    app.number_input[3].set_value(4)
    app.run()

    assert not app.exception
    assert not app.warning
    next(
        button for button in app.button if button.label == "Solve step-by-step"
    ).click().run()

    assert not app.exception
    assert app.session_state["solution_S06"].verification.verified is True
    assert "error_S06" not in app.session_state


def test_sunyam_ui_correction_clears_warning_and_solves() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py")
    app.session_state["selected_method"] = "Method 05 — Śūnyam Sāmyasamuccaye"
    app.run()
    app.number_input[0].set_value(9)
    app.number_input[1].set_value(4)
    app.number_input[2].set_value(7)
    app.number_input[3].set_value(1)
    app.run()
    next(
        button for button in app.button if button.label == "Solve step-by-step"
    ).click().run()

    assert any("p must be equal to q" in warning.value for warning in app.warning)
    assert "solution_S06" not in app.session_state

    app.number_input[3].set_value(4)
    app.run()

    assert any("p must be equal to q" in warning.value for warning in app.warning)
    next(
        button for button in app.button if button.label == "Solve step-by-step"
    ).click().run()

    assert not app.exception
    assert not app.warning
    assert app.session_state["solution_S06"].verification.verified is True
    assert "error_S06" not in app.session_state


def test_nikhilam_applicability_rejects_unsuitable_inputs() -> None:
    applicable, message, recommendation = check_sutra_applicability("S02", 132, 42)

    assert applicable is False
    assert "This sutra is not suitable for these inputs." in message
    assert recommendation == "Ūrdhva-Tiryagbhyām"

    applicable_ok, _, recommendation_ok = check_sutra_applicability("S02", 98, 97)
    assert applicable_ok is True
    assert recommendation_ok is None


def test_nikhilam_applicability_uses_dynamic_bases_but_keeps_threshold() -> None:
    applicable, _, recommendation = check_sutra_applicability(
        "S02", 9998, 9997
    )
    assert applicable is True
    assert recommendation is None

    applicable_large, _, recommendation_large = check_sutra_applicability(
        "S02", 99998, 99997
    )
    assert applicable_large is True
    assert recommendation_large is None

    applicable_unsuitable, message, recommendation_unsuitable = (
        check_sutra_applicability("S02", 132, 42)
    )
    assert applicable_unsuitable is False
    assert "selected power-of-ten base is 100" in message
    assert recommendation_unsuitable == "Ūrdhva-Tiryagbhyām"


def test_nikhilam_ui_solves_with_dynamic_10000_base() -> None:
    app = AppTest.from_file(Path(__file__).parent.parent / "main.py")
    app.session_state["selected_method"] = (
        "Method 01 — Nikhilam Navatashcaramam Dashatah"
    )
    app.run()

    assert not app.exception
    app.number_input[0].set_value(9998)
    app.number_input[1].set_value(9997)
    next(button for button in app.button if button.label == "Solve step-by-step").click()
    app.run()

    assert not app.exception
    solution = app.session_state["solution_S02"]
    assert solution.base == 10000
    assert solution.right_component_display == "0006"
    assert solution.result == 99950006
    assert solution.verification.verified is True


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


def test_history_dataframe_displays_mixed_inputs_as_strings() -> None:
    app = AppTest.from_file(Path(__file__).parents[1] / "main.py")
    history = [
        {
            "method": "Expression",
            "sutra_id": "S13",
            "input_a": "1/(x+1)",
            "input_b": "",
            "result": "1",
            "verified": True,
        },
        {
            "method": "Arithmetic",
            "sutra_id": "S02",
            "input_a": 98,
            "input_b": 97,
            "result": "9506",
            "verified": True,
        },
    ]
    app.session_state["active_page"] = "History"
    app.session_state["history"] = history
    app.run()

    assert not app.exception
    frame = app.dataframe[0].value
    assert frame["Input 1"].tolist() == ["1/(x+1)", "98"]
    assert frame["Input 2"].tolist() == ["", "97"]
    assert frame["Result"].tolist() == ["1", "9506"]
    assert app.session_state["history"][1]["input_a"] == 98
    assert app.session_state["history"][1]["input_b"] == 97


def test_s10_user_coefficients_survive_solve_rerun() -> None:
    app = AppTest.from_file(Path(__file__).parents[1] / "main.py")
    app.session_state["selected_method"] = "Method 09 — Calana-Kalanābhyām"
    app.run()

    for widget, value in zip(app.number_input, (1, -1, -5, 3)):
        widget.set_value(value)
    next(button for button in app.button if button.label == "Solve step-by-step").click()
    app.run()

    assert [widget.value for widget in app.number_input] == [1, -1, -5, 3]


def test_s10_use_example_fills_fields_without_submitting() -> None:
    app = AppTest.from_file(Path(__file__).parents[1] / "main.py")
    app.session_state["selected_method"] = "Method 09 — Calana-Kalanābhyām"
    app.run()

    guidance = "\n".join(item.value for item in app.markdown)
    assert "Input Requirements" in guidance
    assert "ax³ + bx² + cx + d = 0" in guidance
    assert "x³ − 4x² + 5x − 2 = 0" in guidance
    assert "Not every cubic polynomial satisfies this condition." in guidance
    next(button for button in app.button if button.label == "Use Example").click().run()

    assert not app.exception
    assert [widget.value for widget in app.number_input] == [1, -4, 5, -2]
    assert "solution_S10" not in app.session_state

    next(button for button in app.button if button.label == "Solve step-by-step").click().run()
    assert app.session_state["solution_S10"].verification.verified is True
    result_text = "\n".join(item.value for item in app.markdown)
    assert "Mathematical Validation" in result_text
    assert "sx-verified-strip" in result_text


def test_s10_shows_actionable_cubic_and_applicability_errors() -> None:
    app = AppTest.from_file(Path(__file__).parents[1] / "main.py")
    app.session_state["selected_method"] = "Method 09 — Calana-Kalanābhyām"
    app.run()

    solve_button = next(button for button in app.button if button.label == "Solve step-by-step")
    for widget, value in zip(app.number_input, (1, -6, 11, -6)):
        widget.set_value(value)
    solve_button.click().run()
    assert "no repeated linear factor" in app.session_state["error_S10"]

    for widget, value in zip(app.number_input, (0, 0, 0, 0)):
        widget.set_value(value)
    next(button for button in app.button if button.label == "Solve step-by-step").click().run()
    assert "leading coefficient a must be non-zero" in app.session_state["error_S10"]
    rendered_text = "\n".join(item.value for item in app.markdown).lower()
    assert "related sutras" in rendered_text
    assert "export & share" in rendered_text
    assert "how sutrix ai works" in rendered_text


def test_s10_applicability_message_explains_integer_coefficients() -> None:
    applicable, message, _ = check_sutra_applicability("S10", 1, -4, 5, -2.5)

    assert not applicable
    assert "integers (whole numbers)" in message
    assert "negative values are allowed" in message


def test_s10_guidance_and_error_markdown_keep_full_height_in_layout() -> None:
    css = base_css()

    assert (
        ".st-key-s10_input_requirements [data-testid=\"stMarkdownContainer\"],"
        "\n    .st-key-s10_validation_error [data-testid=\"stMarkdownContainer\"] "
        "{ margin-bottom: 0 !important; }"
    ) in css
