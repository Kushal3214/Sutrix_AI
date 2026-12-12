"""Phase 2 end-to-end: every algebraic sutra through the Auto Solver page, compared with the manual Solver."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from main import METHOD_ORDER

MAIN = Path(__file__).parent.parent / "main.py"
LABELS = {sutra_id: label for label, sutra_id in METHOD_ORDER}

S13_TEXT = "1/((x+2)(x+3)) + 1/((x+2)(x+4)) = 1/((x+2)(x+5)) + 1/((x+3)(x+4))"


def new_app(page="Auto Solver"):
    app = AppTest.from_file(MAIN, default_timeout=30)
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


def page_text(app):
    return "\n".join(item.value for item in app.markdown)


def history_entry(app, sutra_id):
    return next(e for e in app.session_state["history"] if e["sutra_id"] == sutra_id)


def manual_history_entry(sutra_id, numbers=(), texts=None, operation=None):
    app = AppTest.from_file(MAIN, default_timeout=30)
    app.session_state["selected_method"] = LABELS[sutra_id]
    # Set form-backed widget keys before first render: this also ensures the
    # correct conditional S16 inputs exist for the chosen operation.
    if operation is not None:
        app.session_state[f"operation_{sutra_id}"] = operation
    for name, value in numbers:
        app.session_state[f"operand_{name}_{sutra_id}"] = value
    for key, value in (texts or {}).items():
        app.session_state[key] = value
    app.run()
    assert not app.exception
    next(b for b in app.button if b.label == "Solve step-by-step").click().run()
    assert not app.exception
    assert f"explanation_{sutra_id}" in app.session_state, "manual solve did not produce a result"
    return app.session_state["history"][0]


# (sutra, manual numbers, manual texts, manual operation, auto text, radio prefix or None)
CASES = [
    ("S06", [("a", 3), ("b", 7), ("c", 5), ("d", 7)], {}, None, "3(x+7) = 5(x+7)", None),
    ("S07", [("a", 3), ("b", 2), ("c", 12), ("d", 6), ("e", 5), ("f", 24)], {}, None,
     "3x+2y=12, 6x+5y=24", None),
    ("S08", [("a", 3), ("b", 2), ("c", 7), ("d", 8)], {}, None, "3x+2y=7, 2x+3y=8", None),
    ("S09", [("a", -3), ("b", -1), ("c", 3)], {}, None, "x^3 - 3x^2 - x + 3 = 0", None),
    ("S10", [("a", 1), ("b", 0), ("c", -3), ("d", 2)], {}, None, "x^3 - 3x + 2 = 0", None),
    ("S11", [], {"equation_S11": "(x+7)^4 + (x+5)^4 = 706"}, None, "(x+7)^4 + (x+5)^4 = 706", None),
    ("S13", [], {"equation_S13": S13_TEXT}, None, S13_TEXT, None),
    ("S16", [], {"factors_S16": "(x+1)(x+2)(x+3)", "polynomial_S16": "x^3+6x^2+11x+6"},
     "Verify factorization", "(x+1)(x+2)(x+3) = x^3+6x^2+11x+6", None),
    ("S16", [], {"polynomial_S16": "x^2 - 3x + 2"}, "Check coefficient sums", "x^2 - 3x + 2 = 0", None),
    ("S16", [], {"polynomial_S16": "x^3+6x^2+11x+6", "known_factor_S16": "x+1"},
     "Complete known-factor cubic", "(x^3+6x^2+11x+6)/(x+1)", None),
    ("S17", [], {"factorized_polynomial_S17": "(x+1)(x+2)(x+3)(x+4)"}, None,
     "(x+1)(x+2)(x+3)(x+4)", None),
    ("S17", [], {"factorized_polynomial_S17": "(x+1)(x+2)", "expanded_polynomial_S17": "x^2+3x+2"}, None,
     "(x+1)(x+2) = x^2+3x+2", "S17"),
]


@pytest.mark.parametrize(
    "sutra_id, numbers, texts, operation, auto_text, radio_prefix",
    CASES,
    ids=[f"{c[0]}-{(c[3] or 'default').replace(' ', '_')}-{i}" for i, c in enumerate(CASES)],
)
def test_auto_matches_the_manual_solver(sutra_id, numbers, texts, operation, auto_text, radio_prefix):
    expected = manual_history_entry(sutra_id, numbers, texts, operation)
    assert expected["verified"] is True

    app = analyse(new_app(), auto_text)
    if radio_prefix is not None:  # two valid sutras for this input: solve the alternative under test
        solve_alternative(app, radio_prefix)
    else:
        proceed(app)
    actual = history_entry(app, sutra_id)
    for field in ("sutra_id", "input_a", "input_b", "result", "verified"):
        assert actual[field] == expected[field], (field, actual[field], expected[field])
    assert actual["method"] == f"{LABELS[sutra_id]} · Auto"
    assert "Final Answer" in page_text(app)  # the solution was actually rendered


def test_every_one_of_the_sixteen_sutras_is_covered_by_a_parity_case():
    covered = {case[0] for case in CASES}
    phase1 = {"S02", "S03", "S04", "S05", "S12", "S14", "S15"}  # covered in test_auto_page.py
    assert covered | phase1 == {sutra_id for _label, sutra_id in METHOD_ORDER}


def test_s16_procedure_is_named_on_the_page():
    app = analyse(new_app(), "(x+1)(x+2)(x+3) = x^3+6x^2+11x+6")
    text = page_text(app)
    assert "Best Match" in text and "Procedure: Verify factorization" in text
    assert "S17" in text  # the independently valid alternative is listed
    assert app.session_state["auto_analysis"].recommended.request.operation == "Verify factorization"


def test_no_applicable_algebraic_sutra_shows_reasons_and_no_solution():
    for text in ("3(x+7) = 5(x+2)", "2x + 3y = 12, 4x + y = 14", "(x+1)(x+2)(x+3) = x^3+6x^2+11x+7"):
        app = submit(new_app(), text)
        page = page_text(app)
        assert "No implemented sutra applies" in page, text
        assert "Final Answer" not in page, text
        assert "history" not in app.session_state or not app.session_state["history"], text
        assert any(e.label == "Why This Sutra? — AI Decision Flow" for e in app.expander), text
        assert not any(e.label.startswith("Checked but not applicable") for e in app.expander), text


def test_unsupported_algebra_is_explained_on_the_page():
    app = submit(new_app(), "x^2 = 4x - 3")
    page = page_text(app)
    assert "Not recognised" in page and "Move all terms" in page
    assert "Final Answer" not in page


def test_algebraic_example_buttons_fill_the_input_only():
    app = new_app()
    next(b for b in app.button if b.label == "3(x+7) = 5(x+7)").click().run()
    assert not app.exception
    assert app.text_input(key="auto_input").value == "3(x+7) = 5(x+7)"
    assert "Final Answer" not in page_text(app) and "Recommended Sutra" not in page_text(app)
    analyse(app, "3(x+7) = 5(x+7)")
    assert "S06" in page_text(app) and "Best Match" in page_text(app)
    proceed(app)
    assert "-7" in page_text(app)


def test_manual_solver_and_other_pages_are_untouched_by_auto_algebra():
    app = submit(new_app(), "3x+2y=7, 2x+3y=8")
    manual_keys = [
        f"{prefix}{sutra_id}"
        for _label, sutra_id in METHOD_ORDER
        for prefix in ("solution_", "explanation_", "error_")
        if f"{prefix}{sutra_id}" in app.session_state
    ]
    assert manual_keys == []
    for page in ("Solver", "Sutra Library", "History", "About"):
        next(b for b in app.button if b.key == f"nav_{page}").click().run()
        assert not app.exception, page
