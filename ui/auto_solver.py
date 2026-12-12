"""Auto Solver page.

Presentation and wiring only. Pattern detection and applicability live in
the `auto` package; solving and explanation are the existing solvers and
`ExplanationGenerator`; sutra facts come from the knowledge base. Every
function main.py already owns (applicability checks, pipeline builder, step
formatter, history recorder) is injected, so this module never imports
`main` and the manual Solver is untouched.

Workflow (separate stages, nothing is solved before the user asks):
  input -> Analyse Problem -> recommendation (Best Match + alternatives)
        -> Proceed to Solve / Solve with this Sutra -> solution or error
  no applicable sutra -> explicit, optional "Compute with SymPy"

Session keys are all prefixed `auto_` so they cannot collide with the
manual Solver's per-sutra state.
"""

from __future__ import annotations

from html import escape
from typing import Any, Callable, Mapping

import streamlit as st

from auto import Assessment, AutoContext, Status, analyze, runner
from auto.describe import describe
from auto.fallback import compute_with_sympy
from auto.history import history_fields
from auto.validation import validate
from ui import components
from ui.auto_styles import page_css
from ui.copy import build_result_summary
from ui.decision_viewer import render_decision_viewer
from ui.solution_graph import clear_solution_graph_state, render_solution_graph

EXAMPLES = ("98 × 97", "25²", "47 × 99", "1234 ÷ 112", "1/19", "96³")
ALGEBRA_EXAMPLES = (
    "3(x+7) = 5(x+7)",
    "3x+2y=7, 2x+3y=8",
    "x^3 - 3x^2 - x + 3 = 0",
    "(x+7)^4 + (x+5)^4 = 706",
    "(x+1)(x+2)(x+3)(x+4)",
    "(x+1)(x+2)(x+3) = x^3+6x^2+11x+6",
    "(x^3+6x^2+11x+6)/(x+1)",
    "1/((x+2)(x+3)) + 1/((x+2)(x+4)) = 1/((x+2)(x+5)) + 1/((x+3)(x+4))",
)
_ALGEBRA_ROWS = (4, 3, 1)  # even grid; the longest expression gets the full width

_APPLICABILITY_LABELS = (
    ("primary", "Primary use"),
    ("good_cases", "Suited to"),
    ("required_conditions", "Required conditions"),
    ("rejection_conditions", "Does not apply when"),
)
_LIMITATION_LABELS = (
    ("known_from_source", "From the source"),
    ("implementation_restrictions", "Implementation restrictions"),
    ("not_established", "Not established by the source"),
)


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------

def _display_name(method_label: str) -> str:
    return method_label.split("— ", 1)[1] if "— " in method_label else method_label


def _title(item: Assessment, labels: Mapping[str, str]) -> str:
    """"S16 · Guṇitasamuccayaḥ — Verify factorization" (operation only when one exists)."""
    title = f"{item.sutra_id} · {_display_name(labels[item.sutra_id])}"
    operation = item.request.operation if item.request is not None else ""
    return f"{title} — {operation}" if operation else title


def _key(item: Assessment) -> str:
    operation = item.request.operation if item.request is not None else ""
    return f"{item.sutra_id}|{operation}|{item.pattern.description}"


def _as_list(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, (list, tuple)):
        return [str(v) for v in value if str(v).strip()]
    return []


def _sutra_info(knowledge_base: Any, sutra_id: str, labels: Mapping[str, str]) -> dict[str, Any]:
    """Facts from the knowledge record only; nothing is invented when a field is empty."""
    info: dict[str, Any] = {
        "sanskrit": "",
        "translit": _display_name(labels.get(sutra_id, sutra_id)),
        "meaning": "",
        "applicability": [],
        "limitations": [],
    }
    if knowledge_base is None:
        return info
    try:
        sutra = knowledge_base.get_sutra(sutra_id)
    except Exception:  # noqa: BLE001 - details are optional context
        return info
    info["sanskrit"] = sutra.sanskrit
    info["translit"] = sutra.transliteration or info["translit"]
    info["meaning"] = (sutra.translation or "").strip()
    for key, label in _APPLICABILITY_LABELS:
        items = _as_list(sutra.applicability.get(key))
        if items:
            info["applicability"].append((label, items))
    for key, label in _LIMITATION_LABELS:
        items = _as_list(sutra.limitations.get(key))
        if items:
            info["limitations"].append((label, items))
    return info


def _head(number: str, title: str, subtitle: str = "", badge: str = "") -> None:
    sub = f'<div class="sxa-head-sub">{escape(subtitle)}</div>' if subtitle else ""
    badge_html = f'<span class="sxa-badge" style="margin-left:auto;">{escape(badge)}</span>' if badge else ""
    num_html = f'<span class="sxa-num">{escape(number)}</span>' if number else ""
    st.markdown(
        f'<div class="sxa-head">{num_html}<div><div class="sxa-head-title">{escape(title)}</div>{sub}</div>{badge_html}</div>',
        unsafe_allow_html=True,
    )


def _first_sentence(text: str) -> str:
    head, _sep, _rest = text.partition(". ")
    return head if head.endswith(".") else head + ("." if _sep else "")


def _bullets(items: list[str]) -> str:
    return '<ul class="sxa-bullets">' + "".join(f"<li>{escape(i)}</li>" for i in items) + "</ul>"


# --------------------------------------------------------------------------
# state transitions (callbacks run before the script reruns)
# --------------------------------------------------------------------------

def _clear_results() -> None:
    for key in (
        "auto_analysis",
        "auto_view",
        "auto_selected",
        "auto_error",
        "auto_fallback",
        "auto_decision_viewer_visible",
    ):
        st.session_state.pop(key, None)
    clear_solution_graph_state("auto_graph_")


def _toggle_decision_viewer() -> None:
    key = "auto_decision_viewer_visible"
    st.session_state[key] = not st.session_state.get(key, False)


def _start_analysis(text: str, ctx: AutoContext) -> None:
    st.session_state["auto_text"] = text
    st.session_state["auto_analysis"] = analyze(text, ctx)
    st.session_state["auto_run_id"] = st.session_state.get("auto_run_id", 0) + 1
    st.session_state["auto_view"] = "recommend"
    clear_solution_graph_state("auto_graph_")
    for key in ("auto_selected", "auto_error", "auto_fallback", "auto_decision_viewer_visible"):
        st.session_state.pop(key, None)


def _analyse_from_input(ctx: AutoContext) -> None:
    _start_analysis(st.session_state.get("auto_input", ""), ctx)


def _use_example(example: str) -> None:
    """Fill the input only. The example is never analysed or solved automatically."""
    st.session_state["auto_input"] = example
    _clear_results()


def _select(key: str) -> None:
    st.session_state["auto_selected"] = key
    st.session_state["auto_view"] = "solved"
    st.session_state.pop("auto_error", None)


def _back_to_recommendations() -> None:
    st.session_state["auto_view"] = "recommend"
    st.session_state.pop("auto_selected", None)
    st.session_state.pop("auto_error", None)
    clear_solution_graph_state("auto_graph_")


# --------------------------------------------------------------------------
# input + examples
# --------------------------------------------------------------------------

def _render_input(ctx: AutoContext) -> None:
    # Widget state is dropped while the widget is not on screen (solution view),
    # so the analysed text is restored when the input card comes back.
    if "auto_input" not in st.session_state:
        st.session_state["auto_input"] = st.session_state.get("auto_text", "")
    with st.container(key="auto_card_input"):
        _head("1", "Enter your problem")
        with st.form("auto_solve_form", border=False):
            field_col, button_col = st.columns([5, 1.35], vertical_alignment="center")
            with field_col:
                st.text_input(
                    "Problem",
                    key="auto_input",
                    placeholder="Enter a mathematical expression or problem (e.g. 98 × 97, x^3 + 3x = 0, etc.)",
                    label_visibility="collapsed",
                )
            with button_col:
                st.form_submit_button(
                    "Analyse Problem",
                    width="stretch",
                    on_click=_analyse_from_input,
                    args=(ctx,),
                )


def _example_grid(prefix: str, examples: tuple[str, ...], rows: tuple[int, ...]) -> None:
    index = 0
    for width in rows:
        chunk = examples[index : index + width]
        for column, example in zip(st.columns(len(chunk)), chunk):
            with column:
                st.button(
                    example,
                    key=f"auto_ex_{prefix}_{examples.index(example)}",
                    on_click=_use_example,
                    args=(example,),
                    width="stretch",
                )
        index += width


def _render_examples() -> None:
    st.markdown(
        '<div class="sxa-label" style="margin:.8rem 0 .4rem;">Try some examples (click to expand)</div>',
        unsafe_allow_html=True,
    )
    with st.container(key="auto_examples"):
        with st.expander(f"Arithmetic Examples · {len(EXAMPLES)} examples", expanded=False):
            _example_grid("ar", EXAMPLES, (len(EXAMPLES),))
        with st.expander(f"Algebra Examples · {len(ALGEBRA_EXAMPLES)} examples", expanded=False):
            _example_grid("al", ALGEBRA_EXAMPLES, _ALGEBRA_ROWS)


# --------------------------------------------------------------------------
# Sutra details (modal)
# --------------------------------------------------------------------------

@st.dialog("Sutra Details", width="large")
def _show_details(info: dict[str, Any], title: str, why: str, reading: str) -> None:
    if info["sanskrit"]:
        st.markdown(f'<div class="sxa-sanskrit">{escape(info["sanskrit"])}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sxa-translit">{escape(info["translit"])}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sxa-small">{escape(title)}</div>', unsafe_allow_html=True)

    st.markdown('<div class="sxa-sub-h">Meaning</div>', unsafe_allow_html=True)
    if info["meaning"]:
        st.markdown(escape(info["meaning"]))
    else:
        st.markdown("_The knowledge base stores no literal translation for this sutra._")

    st.markdown('<div class="sxa-sub-h">Applicable for</div>', unsafe_allow_html=True)
    if info["applicability"]:
        for label, items in info["applicability"]:
            st.markdown(f'<div class="sxa-label">{escape(label)}</div>{_bullets(items)}', unsafe_allow_html=True)
    else:
        st.markdown("_No applicability notes are stored for this sutra._")

    st.markdown('<div class="sxa-sub-h">Why it applies to this problem</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="sxa-text">{escape(why)}</div><div class="sxa-small">Reading: {escape(reading)}</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="sxa-sub-h">Limitations</div>', unsafe_allow_html=True)
    if info["limitations"]:
        for label, items in info["limitations"]:
            st.markdown(f'<div class="sxa-label">{escape(label)}</div>{_bullets(items)}', unsafe_allow_html=True)
    else:
        st.markdown("_No limitations are recorded in the knowledge base for this sutra._")

    st.markdown('<div style="height:1.1rem"></div>', unsafe_allow_html=True)
    if st.button("Close", key="auto_details_close"):
        st.rerun()


def _details_button(item: Assessment, knowledge_base: Any, labels: Mapping[str, str], key: str) -> None:
    with st.container(key="auto_outline_" + key):
        if st.button("View Sutra Details", key=key, width="stretch"):
            _show_details(
                _sutra_info(knowledge_base, item.sutra_id, labels),
                _title(item, labels),
                item.reason,
                item.pattern.description,
            )


# --------------------------------------------------------------------------
# recommendation stage
# --------------------------------------------------------------------------

def _render_analysis_card(analysis: Any) -> None:
    with st.container(key="auto_card_analysis"):
        _head("1", "Input Analysis")
        st.markdown('<div class="sxa-label">Your input:</div>', unsafe_allow_html=True)
        shown = st.session_state.get("auto_text", "")
        st.markdown(f'<div class="sxa-box">{escape(shown)}</div>', unsafe_allow_html=True)
        patterns = analysis.detection.patterns
        for index, pattern in enumerate(patterns):
            summary = describe(pattern)
            prefix = f"Reading {index + 1}: " if len(patterns) > 1 else ""
            st.markdown(
                f'<div class="sxa-label">Detected problem type</div>'
                f'<div class="sxa-text">{escape(prefix + summary.type_label)}</div>',
                unsafe_allow_html=True,
            )
            rows = "".join(f"<tr><td>{escape(a)}</td><td>{escape(b)}</td></tr>" for a, b in summary.rows)
            st.markdown(f'<table class="sxa-table">{rows}</table>', unsafe_allow_html=True)
            if summary.facts:
                st.markdown(
                    f'<div class="sxa-label">Key characteristics</div>{_bullets(list(summary.facts))}',
                    unsafe_allow_html=True,
                )
        for note in analysis.detection.notes:
            st.markdown(f'<div class="sxa-small" style="margin-top:.5rem;">{escape(note)}</div>', unsafe_allow_html=True)


def _render_reco_card(item: Assessment, info: dict[str, Any], knowledge_base: Any, labels: Mapping[str, str]) -> None:
    with st.container(key="auto_card_reco"):
        _head("2", "Recommended Sutra", badge="Best Match")
        if info["sanskrit"]:
            st.markdown(f'<div class="sxa-sanskrit">{escape(info["sanskrit"])}</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="sxa-translit"><span class="sxa-id">{escape(item.sutra_id)}</span> {escape(info["translit"])}</div>',
            unsafe_allow_html=True,
        )
        if item.request is not None and item.request.operation:
            st.markdown(f'<div class="sxa-small">Procedure: {escape(item.request.operation)}</div>', unsafe_allow_html=True)
        st.markdown('<div class="sxa-sub-h">Why this sutra?</div>', unsafe_allow_html=True)
        reasons = [item.reason]
        primary = next((items[0] for label, items in info["applicability"] if label == "Primary use"), "")
        if primary:
            reasons.append(f"Designed for: {primary}")
        reasons.append(
            "Its applicability conditions, its solver's input requirements and the solver's own "
            "verification are all satisfied for this input."
        )
        st.markdown(
            '<ol class="sxa-why">'
            + "".join(f"<li><span>{n}</span><div>{escape(r)}</div></li>" for n, r in enumerate(reasons, 1))
            + "</ol>",
            unsafe_allow_html=True,
        )
        viewer_visible = st.session_state.get("auto_decision_viewer_visible", False)
        st.button(
            "Hide decision flow ↑" if viewer_visible else "Why This Sutra? ↓",
            key="auto_decision_viewer_toggle",
            on_click=_toggle_decision_viewer,
            type="tertiary",
            width="content",
        )
        left, right = st.columns(2)
        with left:
            _details_button(item, knowledge_base, labels, "auto_details_reco")
        with right:
            st.button(
                "Proceed to Solve →",
                key="auto_proceed",
                on_click=_select,
                args=(_key(item),),
                width="stretch",
                type="primary",
            )


def _render_choose_card() -> None:
    with st.container(key="auto_card_warn"):
        _head("2", "Choose a reading")
        st.markdown(
            '<div class="sxa-text">More than one reading of this input is valid, so no sutra is chosen '
            "for you. Pick the reading you meant below.</div>",
            unsafe_allow_html=True,
        )


def _render_alternatives(
    items: tuple[Assessment, ...], knowledge_base: Any, labels: Mapping[str, str], ambiguous: bool
) -> None:
    with st.container(key="auto_card_alts"):
        title = (
            "Applicable sutras (select to solve immediately)"
            if ambiguous
            else "Other applicable sutras (select to solve immediately)"
        )
        _head("3", title)
        for index, item in enumerate(items):
            info = _sutra_info(knowledge_base, item.sutra_id, labels)
            with st.container(key=f"auto_alt_{index}"):
                name_col, why_col, button_col = st.columns([1.15, 1.6, 0.95], vertical_alignment="center")
                with name_col:
                    if info["sanskrit"]:
                        st.markdown(f'<div class="sxa-sanskrit-sm">{escape(info["sanskrit"])}</div>', unsafe_allow_html=True)
                    st.markdown(f'<div class="sxa-translit-sm">{escape(_title(item, labels))}</div>', unsafe_allow_html=True)
                with why_col:
                    st.markdown(_bullets([_first_sentence(item.reason), f"Reading: {item.pattern.description}"]), unsafe_allow_html=True)
                with button_col:
                    st.button(
                        "Solve with this Sutra →",
                        key=f"auto_solve_{index}",
                        on_click=_select,
                        args=(_key(item),),
                        width="stretch",
                    )


def _render_recommendation(analysis: Any, knowledge_base: Any, labels: Mapping[str, str]) -> None:
    left, right = st.columns([0.85, 1.35], gap="medium")
    with left:
        _render_analysis_card(analysis)
    with right:
        if analysis.recommended is not None:
            _render_reco_card(
                analysis.recommended,
                _sutra_info(knowledge_base, analysis.recommended.sutra_id, labels),
                knowledge_base,
                labels,
            )
            alternatives = tuple(i for i in analysis.applicable if i is not analysis.recommended)
        else:
            _render_choose_card()
            alternatives = analysis.applicable

    if analysis.recommended is None:
        render_decision_viewer(analysis, labels)
    elif st.session_state.get("auto_decision_viewer_visible", False):
        render_decision_viewer(analysis, labels, expanded=True)
    if alternatives:
        _render_alternatives(alternatives, knowledge_base, labels, analysis.recommended is None)


# --------------------------------------------------------------------------
# solution / error stage
# --------------------------------------------------------------------------

def _render_steps(explanation: Any, format_step: Callable) -> None:
    for step in explanation.steps:
        expression, computed = format_step(step)
        tag_html = f'<div class="sx-step-tag">{escape(computed)}</div>' if computed else ""
        expression_html = escape(expression).replace("&lt;br&gt;", "<br>")
        st.markdown(
            f'<div class="sx-step"><div class="sx-step-top"><div class="sx-step-left">'
            f'<span class="sx-step-number">{step.step_number}</span>'
            f'<span class="sx-step-title">{escape(step.title)}</span></div>{tag_html}</div>'
            f'<div class="sx-step-expr">{expression_html}</div>'
            f'<div class="sx-step-explanation">{escape(step.explanation)}</div></div>',
            unsafe_allow_html=True,
        )


def _render_validation(result: Any, explanation: Any) -> None:
    with st.container(key="auto_card_valid"):
        _head("", "Mathematical Validation")
        if result.match is True:
            verdict, css = "✓ Yes", "sxa-ok"
        elif result.match is False:
            verdict, css = "✗ No", "sxa-bad"
        else:
            verdict, css = "Not checked", "sxa-na"
        st.markdown(
            '<table class="sxa-valid">'
            f"<tr><td>SutrixAI result</td><td>{escape(result.sutrix)}</td></tr>"
            f"<tr><td>Independent result</td><td>{escape(result.independent)}</td></tr>"
            f'<tr><td>Match</td><td class="{css}">{verdict}</td></tr></table>',
            unsafe_allow_html=True,
        )
        if result.match is True:
            note = f"Independent check passed for the claims shown above ({escape(result.via)})."
            css_note = "sxa-note-ok"
        elif result.match is False:
            note = (
                f"The independent check ({escape(result.via)}) does not match the sutra's result. "
                "Do not rely on this answer."
            )
            css_note = "sxa-note-bad"
        else:
            note = f"The independent check could not be completed. {escape(result.note)}"
            css_note = "sxa-note-na"
        st.markdown(f'<div class="sxa-note {css_note}">{note}</div>', unsafe_allow_html=True)
        st.markdown('<div style="height:.4rem"></div>', unsafe_allow_html=True)
        with st.expander("Solver's own verification (details)"):
            components.render_verification(explanation)


def _render_error(item: Assessment, message: str, knowledge_base: Any, labels: Mapping[str, str]) -> None:
    text = st.session_state.get("auto_text", "")
    st.markdown('<div class="sxa-title">Auto Solver</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sxa-problem">{escape(text)}</div>', unsafe_allow_html=True)
    with st.container(key="auto_card_error"):
        st.markdown('<div class="sxa-err-title">⚠ Could not solve using selected Sutra</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="sxa-text">The selected sutra <b>{escape(_title(item, labels))}</b> could not solve '
            "this problem. No other method was substituted.</div>"
            f'<div class="sxa-label">Reason:</div><div class="sxa-box">{escape(message)}</div>',
            unsafe_allow_html=True,
        )
        left, right = st.columns(2)
        with left:
            with st.container(key="auto_outline_return"):
                st.button(
                    "← Return to Recommendations",
                    key="auto_return",
                    on_click=_back_to_recommendations,
                    width="stretch",
                )
        with right:
            _details_button(item, knowledge_base, labels, "auto_details_error")


def _render_solved(
    item: Assessment,
    ctx: AutoContext,
    *,
    format_step: Callable,
    record_history: Callable,
    knowledge_base: Any,
    labels: Mapping[str, str],
) -> None:
    try:
        execution = runner.execute(item, ctx)
    except runner.ExecutionError as error:
        st.session_state["auto_error"] = str(error)
        _render_error(item, str(error), knowledge_base, labels)
        return
    explanation = execution.explanation
    text = st.session_state.get("auto_text", "")
    info = _sutra_info(knowledge_base, item.sutra_id, labels)

    head_col, chip_col = st.columns([3, 1.6], vertical_alignment="bottom")
    with head_col:
        st.markdown('<div class="sxa-title">Auto Solver</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="sxa-problem">{escape(text)}</div>', unsafe_allow_html=True)
    with chip_col:
        operation = f" — {item.request.operation}" if item.request.operation else ""
        st.markdown(
            '<div style="text-align:right;margin-bottom:.8rem;">'
            f'<span class="sxa-chip">Solved using: {escape(item.sutra_id)} · {escape(info["translit"] + operation)}</span></div>',
            unsafe_allow_html=True,
        )

    run_id = st.session_state.get("auto_run_id", 0)
    recorded = st.session_state.setdefault("auto_recorded", set())
    marker = (run_id, item.sutra_id, item.request.operation)
    if marker not in recorded:
        recorded.add(marker)
        input_a, input_b, result_text = history_fields(item, explanation)
        record_history(
            f"{labels[item.sutra_id]} · Auto",
            item.sutra_id,
            input_a,
            input_b,
            result_text,
            explanation.verification["verified"],
        )

    left_col, right_col = st.columns([1.45, 1], gap="medium")
    validation = validate(item, explanation)
    with left_col:
        with st.container(key="auto_card_steps"):
            _head("1", "Step-by-step solution")
            _render_steps(explanation, format_step)
            st.markdown('<div class="sxa-sub-h">Why this works</div>', unsafe_allow_html=True)
            components.render_principle_text(explanation)
    with right_col:
        with st.container(key="auto_final_answer"):  # CSS hides the shared renderer's "6 Result" header
            components.render_final_answer(explanation)
        _render_validation(validation, explanation)
        st.markdown('<div class="sxa-small" style="margin:.2rem 0 .5rem;">✓ Saved to History</div>', unsafe_allow_html=True)
        with st.container(key="auto_outline_download"):
            st.download_button(
                "Download explanation (.txt)",
                data=build_result_summary(explanation),
                file_name=f"sutrix_ai_auto_{item.sutra_id}_explanation.txt",
                mime="text/plain",
                key=f"auto_download_{run_id}_{item.sutra_id}",
                width="stretch",
            )
        with st.container(key="auto_outline_back"):
            st.button(
                "← Back to recommendations",
                key="auto_back",
                on_click=_back_to_recommendations,
                width="stretch",
            )

    if (
        execution.solution.verification.verified is True
        and explanation.verification.get("verified") is True
        and validation.match is True
    ):
        render_solution_graph(
            execution.solution,
            key=f"auto_graph_{run_id}_{item.sutra_id}",
        )


# --------------------------------------------------------------------------
# no applicable sutra: honest explanation + optional SymPy fallback
# --------------------------------------------------------------------------

def _render_fallback_result(result: Any) -> None:
    st.markdown(
        '<div class="sxa-label">SymPy result (conventional computation, not a Vedic method)</div>',
        unsafe_allow_html=True,
    )
    if result.has_result:
        if result.kind:
            st.markdown(f'<div class="sxa-small">{escape(result.kind)}</div>', unsafe_allow_html=True)
        if result.latex:
            st.latex(result.latex)
        st.code(result.result, language=None)
    else:
        titles = {
            "unsupported": "SymPy could not handle this input",
            "parse_error": "The input could not be parsed",
            "timeout": "The computation timed out",
            "error": "SymPy could not produce a result",
        }
        st.warning(titles.get(result.status, "SymPy could not produce a result"))
    for note in result.notes:
        st.markdown(f'<div class="sxa-small">{escape(note)}</div>', unsafe_allow_html=True)
    if result.status == "implicit":
        st.markdown(
            '<div class="sxa-note sxa-note-na">This is an implicit or unevaluated result, not a fully solved answer.</div>',
            unsafe_allow_html=True,
        )


def _render_no_match(analysis: Any, labels: Mapping[str, str]) -> None:
    text = st.session_state.get("auto_text", "")
    detection = analysis.detection
    with st.container(key="auto_card_warn"):
        st.markdown('<div class="sxa-warn-title">⚠ No supported Vedic method found</div>', unsafe_allow_html=True)
        if detection.unsupported:
            body = "<b>Not recognised.</b> " + " ".join(escape(m) for m in detection.unsupported)
        else:
            body = (
                "No implemented sutra applies to this input: the current Auto Solver could not match this "
                "problem to a supported Sutra and input pattern. The reasons are listed below."
            )
        st.markdown(f'<div class="sxa-text">{body}</div>', unsafe_allow_html=True)
        for pattern in detection.patterns:
            st.markdown(
                f'<div class="sxa-small" style="margin-top:.4rem;">Detected: {escape(pattern.description)}</div>',
                unsafe_allow_html=True,
            )
        for note in detection.notes:
            st.markdown(f'<div class="sxa-small">{escape(note)}</div>', unsafe_allow_html=True)
    render_decision_viewer(analysis, labels)

    if not text.strip() or len(text) > 200:
        return  # nothing sensible to hand to SymPy
    with st.container(key="auto_card_info"):
        st.markdown('<div class="sxa-info-title">Conventional symbolic solution (using SymPy)</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="sxa-text">You can still view a conventional symbolic solution using SymPy. '
            "This is <b>not</b> a Vedic Sutra solution. It runs only when you ask for it.</div>",
            unsafe_allow_html=True,
        )
        if st.button("Compute with SymPy", key="auto_sympy", type="primary"):
            with st.spinner("Computing with SymPy…"):
                st.session_state["auto_fallback"] = compute_with_sympy(text)
        result = st.session_state.get("auto_fallback")
        if result is not None:
            _render_fallback_result(result)


# --------------------------------------------------------------------------
# page
# --------------------------------------------------------------------------

def render_auto_solver_page(
    *,
    check_applicability: Callable[..., tuple[bool, str, str | None]],
    build_pipeline: Callable[[str], tuple],
    format_step: Callable,
    record_history: Callable,
    method_labels: Mapping[str, str],
    knowledge_base: Any = None,
) -> None:
    ctx = AutoContext(check_applicability, build_pipeline)
    st.markdown(page_css(), unsafe_allow_html=True)

    analysis = st.session_state.get("auto_analysis")
    selected = None
    if analysis is not None and st.session_state.get("auto_view") == "solved":
        selected = next(
            (i for i in analysis.applicable if _key(i) == st.session_state.get("auto_selected")), None
        )
        if selected is None:
            st.session_state["auto_view"] = "recommend"

    if selected is not None:  # solution or error stage: the reference shows no input card here
        _render_solved(
            selected,
            ctx,
            format_step=format_step,
            record_history=record_history,
            knowledge_base=knowledge_base,
            labels=method_labels,
        )
        return

    st.markdown('<div class="sxa-title">Auto Solver</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sxa-sub">Enter a mathematical expression or problem. SutrixAI will analyse it, '
        "recommend the relevant Vedic Sutra and solve it step-by-step.</div>",
        unsafe_allow_html=True,
    )
    if analysis is None:
        _render_input(ctx)
        _render_examples()
        st.caption(
            "Recognised: multiplication, squares, cubes, divisions and unit fractions; "
            "A(x+p) = B(x+q); two linear equations in x and y; cubic and other polynomials; "
            "products of linear factors and factorization claims; a polynomial divided by a "
            "known factor; symmetric fourth-power and reciprocal equations. Only sutras whose "
            "own conditions are met are offered."
        )
        return
    if not analysis.applicable:
        _render_input(ctx)  # editable, as in the reference's no-match panel
        _render_no_match(analysis, method_labels)
        return
    with st.container(key="auto_outline_change"):
        st.button("← Change problem", key="auto_change", on_click=_clear_results)
    _render_recommendation(analysis, knowledge_base, method_labels)
