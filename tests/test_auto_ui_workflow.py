"""Auto Solver UI workflow: staged recommendation, alternatives, failure handling, examples,
details modal, no-match + explicit SymPy fallback, Home/navigation, and state preservation."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from auto import AutoContext, analyze
from auto.fallback import FallbackResult
from auto.models import Status
from auto.runner import ExecutionError
from auto.validation import ValidationResult
from main import METHOD_ORDER, NAV_ITEMS, build_pipeline, check_sutra_applicability
from ui import auto_solver

MAIN = Path(__file__).parent.parent / "main.py"
CTX = AutoContext(check_sutra_applicability, build_pipeline)


def new_app(page="Auto Solver"):
    app = AppTest.from_file(MAIN, default_timeout=40)
    app.session_state["active_page"] = page
    app.run()
    assert not app.exception
    return app


def analyse(app, text):
    app.text_input(key="auto_input").set_value(text)
    next(b for b in app.button if b.label == "Analyse Problem").click().run()
    assert not app.exception
    return app


def click(app, key):
    next(b for b in app.button if b.key == key).click().run()
    assert not app.exception
    return app


def page_text(app):
    return "\n".join(item.value for item in app.markdown)


def solved_expanders(app):
    return [e for e in app.expander if "verification" in e.label.lower()]


def history_of(app):
    return app.session_state["history"] if "history" in app.session_state else []


# ------------------------------------------------------------------ navigation and Home

def test_navigation_order_and_active_state():
    assert NAV_ITEMS == ("Home", "Auto Solver", "Solver", "Sutra Library", "History", "About")
    app = new_app("Auto Solver")
    nav = [b for b in app.button if b.key and b.key.startswith("nav_")]
    assert [b.label for b in nav] == list(NAV_ITEMS)
    assert [b.proto.type for b in nav] == ["primary" if b.label == "Auto Solver" else "secondary" for b in nav]


def test_existing_default_landing_page_is_unchanged():
    app = AppTest.from_file(MAIN, default_timeout=40).run()
    assert app.session_state["active_page"] == "Solver"
    assert "Solve step-by-step" in [b.label for b in app.button]


def test_home_page_content_and_links():
    app = new_app("Home")
    text = page_text(app)
    assert "SutrixAI" in text
    assert "Explainable Vedic Mathematical Intelligence" in text
    assert "Explainable" in text and "Interactive" in text and "Verified" in text
    assert "Sutra in Action" in text and "Live Demo — See It in Action" not in text
    assert "Explore Example" in text and "See Live Demo" not in text
    assert "🏆 Expo Edition" not in text
    for item in ("निखिलं", "98 × 97", "100", "−2, −3", "Cross-subtraction", "06", "9506"):
        assert item in text
    assert "How SutrixAI Works" in text and "SymPy" in text
    assert "16 Sutra Modules" in text and "Symbolic AI" in text
    assert "Step-by-Step Reasoning" in text
    for item in (
        "16 Sutra Modules",
        "SymPy Verification",
        "Registered mathematical methods with structured knowledge.",
        "Rule-based identification of applicable Vedic methods.",
        "Independent mathematical checking of computed results.",
        "Clear explanations of how solutions are derived.",
    ):
        assert item in text
    labels = [b.label for b in app.button]
    assert "Try Auto Solver" in labels and "Solve This Example" in labels and labels.count("Open") == 4
    click(app, "home_try_auto")
    assert app.session_state["active_page"] == "Auto Solver"
    for card, page in (("Manual_Solver", "Solver"), ("Sutra_Library", "Sutra Library"), ("History", "History"), ("Auto_Solver", "Auto Solver")):
        app = new_app("Home")
        click(app, f"home_open_{card}" if card != "Manual_Solver" else "home_open_Solver")
        assert app.session_state["active_page"] == page


def test_solve_this_example_opens_existing_nikhilam_solver_with_example():
    app = new_app("Home")
    click(app, "home_run_demo")
    assert app.session_state["active_page"] == "Solver"
    assert app.session_state["selected_method"] == "Method 01 — Nikhilam Navatashcaramam Dashatah"
    assert app.number_input(key="operand_a_S02").value == 98
    assert app.number_input(key="operand_b_S02").value == 97


def test_every_page_renders_without_error():
    for page in NAV_ITEMS:
        new_app(page)


def test_auto_css_is_injected_only_on_home_and_auto_pages():
    assert "sxa-" in page_text(new_app("Auto Solver"))
    assert "sxa-" in page_text(new_app("Home"))
    for page in ("Solver", "Sutra Library", "History", "About"):
        assert "sxa-" not in page_text(new_app(page)), page


# ------------------------------------------------------------------ input and examples

def test_two_collapsed_example_groups_with_full_untruncated_text():
    app = new_app()
    labels = [e.label for e in app.expander if "Examples" in e.label]
    assert labels == ["Arithmetic Examples · 6 examples", "Algebra Examples · 8 examples"]
    assert all(not e.proto.expanded for e in app.expander if "Examples" in e.label)
    buttons = {b.label for b in app.button}
    for example in auto_solver.EXAMPLES + auto_solver.ALGEBRA_EXAMPLES:
        assert example in buttons  # every expression, including the longest, appears in full
    assert not any("…" in label for label in buttons if label)


def test_every_displayed_example_is_actually_supported():
    for example in auto_solver.EXAMPLES + auto_solver.ALGEBRA_EXAMPLES:
        result = analyze(example, CTX)
        assert result.applicable, example
        assert not any(a.status is Status.ERROR for a in result.assessments), example


def test_selecting_an_example_fills_the_input_without_analysing_or_solving():
    app = new_app()
    click(app, "auto_ex_al_2")
    assert app.text_input(key="auto_input").value == auto_solver.ALGEBRA_EXAMPLES[2]
    assert "auto_analysis" not in app.session_state and not history_of(app)
    assert "Recommended Sutra" not in page_text(app)


def test_selecting_an_example_clears_a_stale_analysis():
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_change")
    click(app, "auto_ex_ar_1")
    assert app.text_input(key="auto_input").value == "25²"
    assert "auto_analysis" not in app.session_state


# ------------------------------------------------------------------ recommendation and solving stages

def test_analysis_shows_syntax_only_and_a_best_match_with_sourced_reasons():
    app = analyse(new_app(), "98 × 97")
    text = page_text(app)
    assert "Input Analysis" in text and "Multiplication (two integers)" in text
    assert "Best Match" in text and "S02" in text and "Why this sutra?" in text
    assert "Other applicable sutras" in text and "S03" in text
    assert "Final Answer" not in text and not history_of(app)
    assert "%" not in text.split("Why this sutra?")[1].split("Other applicable")[0]  # no invented confidence


def test_decision_viewer_entry_opens_one_full_width_flow_and_resets_on_new_input():
    app = analyse(new_app(), "98 × 97")
    viewer_label = "Why This Sutra? — AI Decision Flow"
    assert not any(expander.label == viewer_label for expander in app.expander)
    assert any(button.key == "auto_decision_viewer_toggle" for button in app.button)

    click(app, "auto_decision_viewer_toggle")
    viewers = [expander for expander in app.expander if expander.label == viewer_label]
    assert len(viewers) == 1 and viewers[0].proto.expanded
    assert not any(expander.label.startswith("Checked but not applicable") for expander in app.expander)
    assert "Candidate applicability evaluation" in page_text(app)
    assert app.session_state["auto_decision_viewer_visible"] is True

    click(app, "auto_decision_viewer_toggle")
    assert not any(expander.label == viewer_label for expander in app.expander)
    assert app.session_state["auto_decision_viewer_visible"] is False

    click(app, "auto_decision_viewer_toggle")
    assert len([expander for expander in app.expander if expander.label == viewer_label]) == 1

    click(app, "auto_change")
    assert "auto_decision_viewer_visible" not in app.session_state
    assert not any(expander.label == viewer_label for expander in app.expander)

    analyse(app, "1/19")
    viewers = [expander for expander in app.expander if expander.label == viewer_label]
    assert len(viewers) == 1 and not viewers[0].proto.expanded
    assert "Ambiguous — no Sutra selected" in page_text(app)


def test_primary_recommendation_requires_proceed_to_solve():
    app = analyse(new_app(), "98 × 97")
    assert "auto_selected" not in app.session_state
    click(app, "auto_proceed")
    text = page_text(app)
    assert "Solved using: S02" in text and "9506" in text and "Step-by-step solution" in text
    assert "Mathematical Validation" in text and "✓ Yes" in text
    assert len(history_of(app)) == 1 and history_of(app)[0]["sutra_id"] == "S02"


def test_workflow_numbering_is_consistent_and_separate_from_step_numbers():
    reco = page_text(analyse(new_app(), "98 × 97"))
    assert reco.index('sxa-num">1<') < reco.index('sxa-num">2<') < reco.index('sxa-num">3<')
    solved = new_app()
    analyse(solved, "98 × 97")
    click(solved, "auto_proceed")
    text = page_text(solved)
    # the shared renderer's "6 Result" header is hidden inside the Auto Solver's own container
    from ui.auto_styles import page_css

    assert ".st-key-auto_final_answer .sx-card-head { display: none; }" in page_css()
    assert 'sxa-num">1<' in text and 'sx-step-number">1<' in text  # workflow "1" vs solution step "1" are distinct elements


def test_alternative_is_solved_immediately_and_labelled_with_the_method_used():
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_solve_0")
    text = page_text(app)
    assert "Solved using: S03" in text and "9506" in text and "S02" not in text.split("Solved using")[1][:60]
    assert history_of(app)[0]["sutra_id"] == "S03" and history_of(app)[0]["verified"] is True


def test_rejected_sutras_are_never_offered_as_alternatives():
    app = analyse(new_app(), "98 × 97")
    analysis = app.session_state["auto_analysis"]
    offered = {i.sutra_id for i in analysis.applicable}
    assert offered == {"S02", "S03"}
    assert "S14" not in {b.key for b in app.button}  # S14 was rejected: no solve button for it
    assert sum(1 for b in app.button if b.label == "Solve with this Sutra →") == 1


# ------------------------------------------------------------------ details modal

def test_sutra_details_open_in_place_with_sourced_content_and_close():
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_details_reco")
    text = page_text(app)
    assert app.session_state["active_page"] == "Auto Solver"  # nothing navigated away
    for needle in ("Meaning", "All from 9 and the last from 10", "Applicable for", "Why it applies to this problem",
                   "Limitations", "close to the power-of-ten base 100", "Nikhilam Navatashcaramam Dashatah"):
        assert needle in text, needle
    click(app, "auto_details_close")
    assert "Why it applies to this problem" not in page_text(app)
    assert "Best Match" in page_text(app)  # the recommendation is still there


def test_details_never_invent_content_when_the_knowledge_record_is_silent():
    info = auto_solver._sutra_info(None, "S02", {"S02": "Method 01 — Nikhilam"})
    assert info["meaning"] == "" and info["applicability"] == [] and info["limitations"] == []


# ------------------------------------------------------------------ alternative failure

def _failing_execute(monkeypatch, failing_sutra="S03", message="Synthetic solver failure."):
    from auto import runner

    original = runner.execute

    def fake(assessment, ctx):
        if assessment.sutra_id == failing_sutra:
            raise ExecutionError(message)
        return original(assessment, ctx)

    monkeypatch.setattr(runner, "execute", fake)


def test_failed_alternative_shows_error_and_never_substitutes_another_method(monkeypatch):
    _failing_execute(monkeypatch)
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_solve_0")
    text = page_text(app)
    assert "Could not solve using selected Sutra" in text and "Synthetic solver failure." in text
    assert "No other method was substituted" in text and "Final Answer" not in text
    assert not history_of(app)  # nothing was recorded for a failed solve
    assert "98 × 97" in text  # the original input is still shown


def test_return_to_recommendations_restores_the_choice_screen(monkeypatch):
    _failing_execute(monkeypatch)
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_solve_0")
    click(app, "auto_return")
    text = page_text(app)
    assert "Best Match" in text and "Other applicable sutras" in text and "Could not solve" not in text
    assert app.session_state["auto_text"] == "98 × 97"
    click(app, "auto_proceed")  # the user can still choose the primary method
    assert "Solved using: S02" in page_text(app) and len(history_of(app)) == 1


def test_error_view_offers_sutra_details(monkeypatch):
    _failing_execute(monkeypatch)
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_solve_0")
    click(app, "auto_details_error")
    assert "Why it applies to this problem" in page_text(app)


def test_failure_of_the_primary_method_is_also_reported(monkeypatch):
    _failing_execute(monkeypatch, failing_sutra="S02")
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_proceed")
    assert "Could not solve using selected Sutra" in page_text(app) and not history_of(app)


# ------------------------------------------------------------------ state preservation

def test_input_survives_review_solve_back_and_change_problem():
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_proceed")
    click(app, "auto_back")
    assert "Best Match" in page_text(app)
    click(app, "auto_change")
    assert app.text_input(key="auto_input").value == "98 × 97"


def test_new_analysis_resets_the_previous_selection():
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_proceed")
    click(app, "auto_back")
    click(app, "auto_change")
    analyse(app, "25²")
    assert "auto_selected" not in app.session_state
    assert "S05" in page_text(app) and "Final Answer" not in page_text(app)


# ------------------------------------------------------------------ validation panel is honest

def test_validation_panel_reports_a_mismatch_instead_of_a_pass(monkeypatch):
    bad = ValidationResult("9506", "9999", False, "SymPy exact integer arithmetic: 98 × 97")
    monkeypatch.setattr(auto_solver, "validate", lambda item, explanation: bad)
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_proceed")
    text = page_text(app)
    assert "✗ No" in text and "Do not rely on this answer" in text
    assert 'class="sxa-ok"' not in text and "The solution is correct" not in text  # no SymPy pass is claimed
    assert [e.label for e in solved_expanders(app)] == ["Solver's own verification (details)"]  # a separate, labelled check


def test_validation_panel_reports_not_checked_when_the_check_cannot_run(monkeypatch):
    unavailable = ValidationResult("9506", "Not available", None, "SymPy", "The independent check could not be completed (X).")
    monkeypatch.setattr(auto_solver, "validate", lambda item, explanation: unavailable)
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_proceed")
    text = page_text(app)
    assert "Not checked" in text and "could not be completed" in text
    assert 'class="sxa-ok"' not in text and "The solution is correct" not in text


def test_validation_panel_scopes_its_success_message_to_the_independent_check(monkeypatch):
    passed = ValidationResult(
        "9506", "9506", True, "SymPy exact integer arithmetic: 98 × 97"
    )
    monkeypatch.setattr(auto_solver, "validate", lambda item, explanation: passed)
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_proceed")
    text = page_text(app)

    assert "Independent result" in text
    assert "Independent check passed for the claims shown above" in text
    assert "Both results match" not in text and "The solution is correct" not in text


# ------------------------------------------------------------------ no match and the SymPy fallback

def test_no_match_state_offers_sympy_but_never_runs_it_automatically(monkeypatch):
    calls = []
    monkeypatch.setattr(auto_solver, "compute_with_sympy", lambda text: calls.append(text) or FallbackResult("solved", "Si(x)", "Si(x)"))
    app = analyse(new_app(), "integrate(sin(x)/x, x)")
    text = page_text(app)
    assert "No supported Vedic method found" in text and "Conventional symbolic solution (using SymPy)" in text
    assert "not</b> a Vedic Sutra solution" in text
    assert [b.label for b in app.button if b.label == "Compute with SymPy"]
    assert calls == [] and "auto_fallback" not in app.session_state
    click(app, "auto_sympy")
    assert calls == ["integrate(sin(x)/x, x)"]
    assert "SymPy result (conventional computation, not a Vedic method)" in page_text(app)
    assert "No supported Vedic method found" in page_text(app)  # the explanation stays visible


def test_real_sympy_fallback_result_and_labelling():
    app = analyse(new_app(), "integrate(sin(x)/x, x)")
    click(app, "auto_sympy")
    assert any("Si(x)" in c.value for c in app.code)
    assert "special functions" in page_text(app)
    assert not history_of(app)  # a SymPy computation is not a recorded Sutra solution


def test_fallback_reports_unsupported_and_timeout_gracefully(monkeypatch):
    app = analyse(new_app(), "sum(x)")
    click(app, "auto_sympy")
    assert not app.exception and app.warning and "not a recognised function" in page_text(app)
    monkeypatch.setattr(auto_solver, "compute_with_sympy", lambda text: FallbackResult("timeout", notes=("SymPy did not finish within 10 seconds, so the computation was stopped.",)))
    app = analyse(new_app(), "integrate(sin(x)/x, x)")
    click(app, "auto_sympy")
    assert "The computation timed out" in "\n".join(w.value for w in app.warning) and not app.exception


def test_implicit_sympy_result_is_flagged_not_presented_as_solved(monkeypatch):
    monkeypatch.setattr(auto_solver, "compute_with_sympy", lambda text: FallbackResult("implicit", "Integral(x**x, x)", "\\int x^{x}\\, dx", "Evaluated expression", ("SymPy returned an unevaluated or implicit expression, not a fully solved closed form.",)))
    app = analyse(new_app(), "integrate(x**x, x)")
    click(app, "auto_sympy")
    assert "implicit or unevaluated result, not a fully solved answer" in page_text(app)


def test_no_match_keeps_the_input_editable_and_the_reasons_visible():
    app = analyse(new_app(), "5/3")
    assert app.text_input(key="auto_input").value == "5/3"
    text = page_text(app)
    assert "No implemented sutra applies" in text
    assert any(
        expander.label == "Why This Sutra? — AI Decision Flow"
        for expander in app.expander
    )
    assert app.session_state["auto_analysis"].rejected
    assert not any(expander.label.startswith("Checked but not applicable") for expander in app.expander)


# ------------------------------------------------------------------ invalid and unsupported input

@pytest.mark.parametrize("text, offers_fallback", [("", False), ("   ", False), ("x" * 201, False), ("12.5 × 3", True), ("hello", True), ("2x + 3 = 7", True)])
def test_invalid_and_unsupported_inputs_are_explained_without_errors(text, offers_fallback):
    app = analyse(new_app(), text)
    page = page_text(app)
    assert "No supported Vedic method found" in page and "Final Answer" not in page and not history_of(app)
    assert ("Compute with SymPy" in [b.label for b in app.button]) is offers_fallback


def test_state_keys_stay_isolated_from_the_manual_solver():
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_proceed")
    leaked = [
        f"{prefix}{sutra_id}"
        for _label, sutra_id in METHOD_ORDER
        for prefix in ("solution_", "explanation_", "error_")
        if f"{prefix}{sutra_id}" in app.session_state
    ]
    assert leaked == []


def test_choosing_an_alternative_after_an_earlier_selection_uses_the_new_choice():
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_proceed")
    assert "Solved using: S02" in page_text(app)
    click(app, "auto_back")
    assert app.session_state["auto_view"] == "recommend" and "auto_selected" not in app.session_state
    click(app, "auto_solve_0")
    text = page_text(app)
    assert "Solved using: S03" in text and "Solved using: S02" not in text
    assert [e["sutra_id"] for e in history_of(app)] == ["S03", "S02"]  # newest first, each recorded once


def test_return_from_an_error_clears_the_selection_state(monkeypatch):
    _failing_execute(monkeypatch)
    app = analyse(new_app(), "98 × 97")
    click(app, "auto_solve_0")
    assert "auto_selected" in app.session_state
    click(app, "auto_return")
    assert app.session_state["auto_view"] == "recommend"
    assert "auto_selected" not in app.session_state and "auto_error" not in app.session_state
