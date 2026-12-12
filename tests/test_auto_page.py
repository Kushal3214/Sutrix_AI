"""End-to-end Auto Solver page tests, including parity with the manual Solver."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from main import METHOD_ORDER, NAV_ITEMS

MAIN = Path(__file__).parent.parent / "main.py"
LABELS = {sutra_id: label for label, sutra_id in METHOD_ORDER}


def new_app(page="Auto Solver"):
    app = AppTest.from_file(MAIN, default_timeout=20)
    app.session_state["active_page"] = page
    app.run()
    assert not app.exception
    return app


def analyse(app, text):
    """First user action: Analyse Problem. Nothing is solved yet."""
    app.text_input(key="auto_input").set_value(text)
    next(b for b in app.button if b.label == "Analyse Problem").click().run()
    assert not app.exception
    return app


def proceed(app):
    """Second user action: Proceed to Solve on the recommended sutra."""
    next(b for b in app.button if b.key == "auto_proceed").click().run()
    assert not app.exception
    return app


def solve_alternative(app, sutra_id):
    """Select a valid alternative sutra by id (alternatives are solved immediately)."""
    analysis = app.session_state["auto_analysis"]
    shown = [i for i in analysis.applicable if i is not analysis.recommended]
    index = next(n for n, item in enumerate(shown) if item.sutra_id == sutra_id)
    next(b for b in app.button if b.key == f"auto_solve_{index}").click().run()
    assert not app.exception
    return app


def submit(app, text):
    """Analyse, then take the primary recommendation when there is one."""
    analyse(app, text)
    return proceed(app) if any(b.key == "auto_proceed" for b in app.button) else app


def history_of(app):
    return app.session_state["history"] if "history" in app.session_state else []


def page_text(app):
    return "\n".join(item.value for item in app.markdown)


def test_nav_has_auto_solver_and_keeps_every_existing_page():
    assert NAV_ITEMS == ("Home", "Auto Solver", "Solver", "Sutra Library", "History", "About")
    app = new_app("Solver")
    labels = [b.label for b in app.button if b.key and b.key.startswith("nav_")]
    assert labels == list(NAV_ITEMS)
    for page in NAV_ITEMS:
        next(b for b in app.button if b.key == f"nav_{page}").click().run()
        assert not app.exception
        assert app.session_state["active_page"] == page


def test_initial_auto_page_renders_without_running_anything():
    app = new_app()
    assert "Auto Solver" in page_text(app)
    assert not history_of(app)


def test_near_base_product_is_recommended_first_and_solved_only_on_request():
    app = analyse(new_app(), "98 × 97")
    text = page_text(app)
    assert "Best Match" in text and "S02" in text and "Final Answer" not in text
    assert not history_of(app)  # analysing never solves or records anything
    assert not any(e.label.startswith("Checked but not applicable") for e in app.expander)

    next(b for b in app.button if b.key == "auto_decision_viewer_toggle").click().run()
    text = page_text(app)
    assert "Rejected — not applicable" in text

    proceed(app)
    text = page_text(app)
    assert "9506" in text and "Solved using: S02" in text
    assert "✓ Yes" in text  # the independent SymPy cross-check agreed
    assert not app.warning


def test_example_button_only_fills_the_input_and_never_solves():
    app = new_app()
    next(b for b in app.button if b.label == "25²").click().run()
    assert not app.exception
    assert app.text_input(key="auto_input").value == "25²"
    text = page_text(app)
    assert "Recommended Sutra" not in text and "Final Answer" not in text
    assert not history_of(app)
    analyse(app, "25²")  # the user still has to ask for the analysis...
    assert "S05" in page_text(app) and "Final Answer" not in page_text(app)
    proceed(app)  # ...and then for the solution
    assert "625" in page_text(app)


def test_no_applicable_sutra_shows_reasons_and_no_solution():
    app = submit(new_app(), "5/3")
    text = page_text(app)
    assert "No implemented sutra applies" in text
    assert "Final Answer" not in text
    assert not history_of(app)


def test_unsupported_text_is_explained_not_guessed():
    app = submit(new_app(), "12.5 × 3")
    text = page_text(app)
    assert "Not recognised" in text and "Decimal" in text
    assert "Final Answer" not in text


def test_ambiguous_reading_waits_for_the_user_then_solves():
    app = analyse(new_app(), "1/19")
    text = page_text(app)
    assert "no sutra is chosen for you" in text and "Best Match" not in text
    assert "Final Answer" not in text and not history_of(app)
    assert not any(b.key == "auto_proceed" for b in app.button)  # nothing is pre-selected

    analysis = app.session_state["auto_analysis"]
    index = next(n for n, item in enumerate(analysis.applicable) if item.sutra_id == "S12")
    next(b for b in app.button if b.key == f"auto_solve_{index}").click().run()
    assert not app.exception
    assert "0.052631578947368421" in page_text(app)
    assert len(history_of(app)) == 1


def test_auto_state_does_not_touch_manual_solver_state():
    app = submit(new_app(), "98 × 97")
    manual_keys = [
        f"{prefix}{sutra_id}"
        for _label, sutra_id in METHOD_ORDER
        for prefix in ("solution_", "explanation_", "error_")
        if f"{prefix}{sutra_id}" in app.session_state
    ]
    assert manual_keys == []
    next(b for b in app.button if b.key == "nav_Solver").click().run()
    assert not app.exception
    assert "Solve step-by-step" in [b.label for b in app.button]


def test_history_page_lists_auto_solves_with_an_auto_tag():
    app = submit(new_app(), "98 × 97")
    next(b for b in app.button if b.key == "nav_History").click().run()
    assert not app.exception
    frame = app.dataframe[0].value
    assert "Auto" in frame.iloc[0]["Sutra"]
    assert frame.iloc[0]["Verified"] == "Verified"


def test_re_rendering_does_not_duplicate_history():
    app = submit(new_app(), "98 × 97")
    app.run()
    app.run()
    assert len(app.session_state["history"]) == 1


# (sutra, manual widget values, auto text) -- one per Phase 1 sutra.
PARITY = [
    ("S02", {"operand_a_S02": 98, "operand_b_S02": 97}, "98 × 97"),
    ("S03", {"operand_a_S03": 652, "operand_b_S03": 43}, "652 × 43"),
    ("S04", {"operand_a_S04": 1234, "operand_b_S04": 112}, "1234 ÷ 112"),
    ("S05", {"operand_a_S05": 25, "operand_b_S05": 25}, "25²"),
    ("S12", {"operand_a_S12": 7}, "1/7"),
    ("S14", {"operand_a_S14": 47, "operand_b_S14": 99}, "47 × 99"),
    ("S15", {"operand_a_S15": 98, "operation_S15": "Square"}, "98²"),
    ("S15", {"operand_a_S15": 96, "operation_S15": "Cube"}, "96³"),
]


@pytest.mark.parametrize("sutra_id, manual_values, text", PARITY)
def test_auto_matches_the_manual_solver_exactly(sutra_id, manual_values, text):
    manual = AppTest.from_file(MAIN, default_timeout=20)
    manual.session_state["selected_method"] = LABELS[sutra_id]
    manual.run()
    for key, value in manual_values.items():
        if key.startswith("operation_"):
            manual.selectbox(key=key).set_value(value)
        else:
            manual.number_input(key=key).set_value(value)
    next(b for b in manual.button if b.label == "Solve step-by-step").click().run()
    assert not manual.exception
    expected = manual.session_state["history"][0]
    expected_answer = manual.session_state[f"explanation_{sutra_id}"].final_answer

    auto = submit(new_app(), text)
    actual = auto.session_state["history"][0]
    assert actual["sutra_id"] == sutra_id == expected["sutra_id"]
    for field in ("input_a", "input_b", "result", "verified"):
        assert actual[field] == expected[field], field
    assert actual["method"] == f"{LABELS[sutra_id]} · Auto"
    assert expected["verified"] is True
    assert expected_answer is not None
