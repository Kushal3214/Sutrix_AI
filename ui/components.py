"""Render functions for the Sutrix AI Streamlit frontend.

Every function here only formats and displays data already produced by
the existing backend packages (`decoder`, `reasoning`, `solvers`,
`explanation`, `knowledge`). Nothing here loads knowledge, interprets
sutras, performs a calculation, or invents data. In particular, no
confidence scores, no auto-detected sutra, no Sanskrit free-text
parsing, and no error-margin metrics are shown, because none of that
is exposed by the backend today.
"""

from __future__ import annotations

from html import escape
from fractions import Fraction
import re
from typing import Any

import streamlit as st
from sympy import Basic

from explanation import Explanation
from knowledge import KnowledgeBase
from models import Sutra

# Static UI convenience presets (operand pairs only). These do not
# affect solving — they only pre-fill the input fields.
EXAMPLE_PRESETS: dict[str, list[tuple[int, int]]] = {
    "S02": [(98, 97), (988, 998), (46, 48)],
    "S03": [(652, 43), (23, 23), (312, 27)],
    "S04": [(1234, 112), (2598, 103), (861, 121)],
}

PIPELINE_NODES = [
    ("📝", "Input"),
    ("🔍", "Method Selection"),
    ("🧮", "Calculation"),
    ("💡", "Explanation"),
    ("✅", "Answer"),
]


def example_pairs(sutra_id: str) -> list[tuple[int, int]]:
    """Return the example operand pairs for a method (display/autofill only)."""
    return EXAMPLE_PRESETS.get(sutra_id, [])


def render_topbar(is_verified: bool) -> None:
    badge_class = "sx-badge-verified" if is_verified else "sx-badge-neutral"
    badge_text = "✓ Verified<br>Explainable Result" if is_verified else "Not yet solved"
    st.markdown(
        '<div class="sx-topbar">'
        '<div class="sx-brand">'
        '<span class="sx-brand-glyph">सू</span>'
        '<div><div class="sx-brand-name">SUTRIX <span>AI</span></div>'
        '<div class="sx-brand-sub">Explainable Framework for Vedic Mathematical Sutras</div></div>'
        "</div>"
        '<div class="sx-nav">'
        '<span class="sx-nav-active">Solver</span>'
        "<span>Sutra Library</span>"
        "<span>History</span>"
        "<span>About</span>"
        "</div>"
        f'<div class="{badge_class}">{badge_text}</div>'
        "</div>",
        unsafe_allow_html=True,
    )


def render_card_head(number: str, title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="sx-card-head"><div class="sx-card-num">{number}</div>'
        f'<div><div class="sx-card-title">{escape(title)}</div>'
        f'<div class="sx-card-sub">{escape(subtitle)}</div></div></div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Column 1: method selection, Sanskrit interpretation, mathematical
# interpretation — all sourced from the existing decoder/reasoning output.
# ---------------------------------------------------------------------------

def render_method_preview(sanskrit) -> None:
    """Read-only preview of the selected method's Sanskrit + transliteration.

    Note: the backend has no free-text Sanskrit parser, so this panel does
    not accept typed Sanskrit input. Sutra selection happens in the Sutra
    Library; this panel simply confirms what was decoded for that selection.
    """
    st.markdown(
        f'<div class="sx-method-preview">'
        f'<div class="sx-method-sanskrit">{escape(sanskrit.sanskrit)}</div>'
        f'<div class="sx-method-translit">{escape(sanskrit.transliteration)}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )


def render_sanskrit_interpretation(sanskrit) -> None:
    render_card_head("2", "Sanskrit Interpretation", "Word-by-word meaning")
    rows = []
    for segment in sanskrit.segments:
        word = escape(segment.transliteration)
        devanagari = escape(segment.sanskrit) if segment.sanskrit else "—"
        meaning = escape(segment.literal_meaning)
        rows.append(
            f"<tr><td>{word}</td><td class='sx-devanagari'>{devanagari}</td><td>{meaning}</td></tr>"
        )
    st.markdown(
        '<table class="sx-word-table"><thead><tr>'
        "<th>Word</th><th>Sanskrit</th><th>Meaning</th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table>"
        f'<div class="sx-overall-meaning">'
        f'<div class="sx-overall-meaning-label">Overall meaning</div>'
        f'<div class="sx-overall-meaning-text">{escape(sanskrit.translation)}</div></div>',
        unsafe_allow_html=True,
    )


def _readable_mapping(mapping) -> str:
    """Pull a human-readable summary out of a small metadata mapping.

    These mappings vary in shape between sutras (e.g. S02 has a
    'description'/'formula', S03/S04 mainly carry 'identity'). This only
    ever surfaces text already present in the mapping — nothing invented.
    """
    if not mapping:
        return ""
    for key in ("description", "formula", "identity"):
        if mapping.get(key):
            text = str(mapping[key])
            if mapping.get("purpose"):
                text += f" — {mapping['purpose']}"
            return text
    return ""


def render_mathematical_interpretation(mathematics) -> None:
    render_card_head("3", "Mathematical Interpretation", "How the sutra is applied")
    rows = [
        ("Concept", mathematics.principle),
        ("Primary operation", mathematics.primary_operation),
        ("Base concept", _readable_mapping(mathematics.base_concept)),
        ("Deviation concept", _readable_mapping(mathematics.deviation_concept)),
        ("Algebraic basis", _readable_mapping(mathematics.algebraic_basis)),
    ]
    row_html = "".join(
        f"<tr><td class='sx-key'>{escape(label)}</td><td>{escape(str(value))}</td></tr>"
        for label, value in rows
        if value
    )
    st.markdown(f'<table class="sx-table">{row_html}</table>', unsafe_allow_html=True)
    if mathematics.applicability:
        st.markdown('<div class="sx-list-label">Applies when</div>', unsafe_allow_html=True)
        items = "".join(f"<li>{escape(item)}</li>" for item in mathematics.applicability)
        st.markdown(f'<ul class="sx-list">{items}</ul>', unsafe_allow_html=True)


def render_s10_input_requirements() -> None:
    st.markdown(
        '<div class="sx-list-label">Input Requirements</div>'
        '<div class="sx-overall-meaning">'
        '<div class="sx-overall-meaning-label">Supported form</div>'
        '<div class="sx-overall-meaning-text">ax³ + bx² + cx + d = 0</div>'
        "</div>"
        '<table class="sx-table">'
        "<tr><td class='sx-key'>a</td><td>Coefficient of x³; must be non-zero.</td></tr>"
        "<tr><td class='sx-key'>b</td><td>Coefficient of x².</td></tr>"
        "<tr><td class='sx-key'>c</td><td>Coefficient of x.</td></tr>"
        "<tr><td class='sx-key'>d</td><td>Constant term.</td></tr>"
        "</table>"
        '<div class="sx-step-explanation">Enter integer coefficients (whole numbers); negative values are allowed.</div>'
        '<div class="sx-overall-meaning">'
        '<div class="sx-overall-meaning-label">Worked example</div>'
        '<div class="sx-overall-meaning-text">x³ − 4x² + 5x − 2 = 0</div>'
        '<table class="sx-word-table"><thead><tr>'
        "<th>a</th><th>b</th><th>c</th><th>d</th>"
        "</tr></thead><tbody><tr>"
        "<td>1</td><td>-4</td><td>5</td><td>-2</td>"
        "</tr></tbody></table>"
        "</div>"
        '<div class="sx-step-explanation">This implementation supports exact cubic polynomials with integer coefficients only when its successive-differentiation procedure establishes a repeated linear factor. Not every cubic polynomial satisfies this condition.</div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Column 2: solve panel + step-by-step solution.
# ---------------------------------------------------------------------------

def render_empty_state() -> None:
    st.caption("Enter two numbers and select “Solve step-by-step” to generate a source-grounded derivation.")


def render_error_state(message: str) -> None:
    st.markdown(
        f'<div class="sx-error"><div class="sx-error-title">Could not solve this input</div>'
        f"{escape(message)}</div>",
        unsafe_allow_html=True,
    )


def render_steps(explanation: Explanation, format_step) -> None:
    render_card_head("5", "Step-by-Step Solution", "Detailed reasoning using the sutra")
    for step in explanation.steps:
        expression, computed = format_step(step)
        tag_html = f'<div class="sx-step-tag">{escape(computed)}</div>' if computed else ""
        expression_html = escape(expression).replace("&lt;br&gt;", "<br>")
        st.markdown(
            f'<div class="sx-step"><div class="sx-step-top">'
            f'<div class="sx-step-left"><span class="sx-step-number">{step.step_number}</span>'
            f'<span class="sx-step-title">{escape(step.title)}</span></div>'
            f"{tag_html}</div>"
            f'<div class="sx-step-expr">{expression_html}</div>'
            f'<div class="sx-step-explanation">{escape(step.explanation)}</div></div>',
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# Column 3: result, verification, applicability & notes, source & provenance.
# ---------------------------------------------------------------------------

def render_principle_text(explanation: Explanation) -> None:
    """Render the backend-generated 'why this works' explanation text."""
    principle_text = explanation.principle["text"]
    st.markdown(
        f'<p style="color:var(--ink); font-size:.85rem; line-height:1.6;">{escape(principle_text)}</p>',
        unsafe_allow_html=True,
    )


def format_display_value(value: Any) -> str:
    """Format solver values as readable mathematics instead of Python reprs."""
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, Fraction):
        return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"
    if isinstance(value, complex):
        real = _format_real(value.real)
        imaginary = _format_real(abs(value.imag))
        if value.imag == 0:
            return real
        if value.real == 0:
            return f"{'-' if value.imag < 0 else ''}{imaginary}i"
        return f"{real} {'-' if value.imag < 0 else '+'} {imaginary}i"
    if isinstance(value, Basic):
        return _format_math_text(str(value))
    if isinstance(value, str):
        return value
    expression = getattr(value, "expression", None)
    if isinstance(expression, str):
        return _format_math_text(expression)
    display = getattr(value, "display", None)
    if callable(display):
        return str(display())
    if isinstance(value, dict):
        return "; ".join(
            f"{str(key).replace('_', ' ').capitalize()}: {format_display_value(item)}"
            for key, item in value.items()
        )
    if isinstance(value, (tuple, list)):
        return ", ".join(format_display_value(item) for item in value)
    return str(value)


def _format_real(value: float) -> str:
    rounded = round(value)
    return str(rounded) if abs(value - rounded) < 1e-10 else f"{value:.8g}"


def _format_math_text(value: str) -> str:
    value = re.sub(r"sqrt\(-([^()]*)\)", r"i√\1", value)
    return value.replace("sqrt(", "√(").replace("**", "^")


def _format_s11_roots(roots: Any) -> str:
    real_roots = []
    complex_roots = []
    for root in roots:
        numeric_value = getattr(root, "numeric_value", 0)
        formatted_root = format_display_value(root)
        if getattr(numeric_value, "imag", 0) == 0:
            real_roots.append(formatted_root)
        else:
            complex_roots.append(formatted_root)
    groups = []
    if real_roots:
        groups.append(f"Real roots: {', '.join(real_roots)}")
    if complex_roots:
        groups.append(f"Complex roots: {', '.join(complex_roots)}")
    return "\n".join(groups)


def render_final_answer(explanation: Explanation) -> None:
    final_answer = explanation.final_answer
    if explanation.sutra["id"] == "S10":
        result_value = (
            f"{final_answer['repeated_factor']}^{final_answer['multiplicity']} "
            f"× {final_answer['residual_factor']}"
        )
    elif explanation.sutra["id"] == "S11":
        result_value = _format_s11_roots(final_answer["roots"])
    elif explanation.sutra["id"] == "S09":
        result_value = f"roots = {format_display_value(final_answer['roots'])}"
    elif explanation.sutra["id"] in {"S07", "S08"}:
        result_value = f"x = {final_answer['x']}, y = {final_answer['y']}"
    elif explanation.sutra["id"] == "S12":
        result_value = (
            f"{final_answer['recurring_decimal']} "
            f"(period {final_answer['period_length']}, Caramāṅka {final_answer['caramanka']})"
        )
    elif explanation.sutra["id"] == "S04":
        result_value = format_display_value(final_answer)
    elif explanation.sutra["id"] in {"S06", "S13"}:
        result_value = f"x = {format_display_value(final_answer)}"
    else:
        result_value = format_display_value(final_answer)
    render_card_head("6", "Result", "Computed output")
    answer_value_class = (
        "sx-answer-value sx-answer-value-s09"
        if explanation.sutra["id"] == "S09"
        else "sx-answer-value sx-answer-value-compact"
        if explanation.sutra["id"] == "S11"
        else "sx-answer-value"
    )
    st.markdown(
        f'<div class="sx-answer"><div class="sx-answer-label">Final Answer</div>'
        f'<div class="{answer_value_class}">{escape(result_value)}</div></div>',
        unsafe_allow_html=True,
    )


def render_verification(explanation: Explanation) -> None:
    verification = explanation.verification
    final_answer = explanation.final_answer
    primary_result = (
        f"{final_answer['repeated_factor']}^{final_answer['multiplicity']} × {final_answer['residual_factor']}"
        if explanation.sutra["id"] == "S10"
        else
        f"roots = {format_display_value(final_answer['roots'])}"
        if explanation.sutra["id"] == "S09"
        else
        _format_s11_roots(final_answer["roots"])
        if explanation.sutra["id"] == "S11"
        else
        f"x = {final_answer['x']}, y = {final_answer['y']}"
        if explanation.sutra["id"] in {"S07", "S08"}
        else f"{final_answer['recurring_decimal']} (period {final_answer['period_length']})"
        if explanation.sutra["id"] == "S12"
        else format_display_value(final_answer)
        if isinstance(final_answer, dict)
        else f"x = {format_display_value(final_answer)}" if explanation.sutra["id"] in {"S06", "S13"} else format_display_value(final_answer)
    )
    verified = verification["verified"]
    match_html = (
        '<span class="sx-match-yes">✓ Yes</span>' if verified else '<span class="sx-match-no">✗ No</span>'
    )
    render_card_head(
        "7",
        "Mathematical Validation",
        "Cross-check with an independently computed result",
    )
    rows = (
        f"<tr><td class='sx-key'>Sutrix AI (using sutra)</td><td class='sx-val-accent'>{escape(primary_result)}</td></tr>"
        f"<tr><td class='sx-key'>Mathematical validation</td><td class='sx-val-accent'>{escape(format_display_value(verification['result']))}</td></tr>"
        f"<tr><td class='sx-key'>Match</td><td>{match_html}</td></tr>"
    )
    st.markdown(
        f'<table class="sx-table sx-validation-table">{rows}</table>',
        unsafe_allow_html=True,
    )
    strip_class = "sx-verified-strip" if verified else "sx-not-verified-strip"
    strip_text = (
        f"✓ Verified via: {escape(format_display_value(verification['expression']))}"
        if verified
        else f"✗ Verification did not match: {escape(format_display_value(verification['expression']))}"
    )
    st.markdown(f'<div class="{strip_class}">{strip_text}</div>', unsafe_allow_html=True)


def render_applicability_notes(mathematics) -> None:
    render_card_head("8", "Applicability & Notes", "When and how to use this sutra")
    if mathematics.applicability:
        st.markdown('<div class="sx-list-label">Applies when</div>', unsafe_allow_html=True)
        items = "".join(f"<li>{escape(item)}</li>" for item in mathematics.applicability)
        st.markdown(f'<ul class="sx-list">{items}</ul>', unsafe_allow_html=True)
    if mathematics.limitations:
        st.markdown('<div class="sx-list-label">Limitations</div>', unsafe_allow_html=True)
        items = "".join(f"<li>{escape(item)}</li>" for item in mathematics.limitations)
        st.markdown(f'<ul class="sx-list">{items}</ul>', unsafe_allow_html=True)


def render_source_and_provenance(sutra: Sutra) -> None:
    render_card_head("9", "Source & Provenance", "Where this knowledge comes from")
    source = sutra.source
    pages = source.get("pages") or source.get("page") or source.get("printed_pages")
    pages_text = ", ".join(str(p) for p in pages) if isinstance(pages, (list, tuple)) else str(pages or "—")
    rows = [
        ("Title", source.get("title", "—")),
        ("Author", source.get("author", "—")),
        ("Edition", source.get("edition", "—")),
        ("Chapter", source.get("chapter", "—")),
        ("Pages", pages_text),
    ]
    row_html = "".join(
        f"<tr><td class='sx-key'>{escape(label)}</td><td>{escape(str(value))}</td></tr>"
        for label, value in rows
    )
    st.markdown(f'<table class="sx-table">{row_html}</table>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Bottom sections.
# ---------------------------------------------------------------------------

def render_related_sutras(knowledge_base: KnowledgeBase, current_sutra_id: str) -> None:
    st.markdown('<div class="sx-card-title" style="margin-bottom:.5rem;">Related Sutras</div>', unsafe_allow_html=True)
    chips = "".join(
        f'<span class="sx-chip-static">{escape(other.name)}</span>'
        for other in knowledge_base.sutras
        if other.sutra_id != current_sutra_id
    )
    st.markdown(chips or '<span class="sx-muted">No related sutras recorded.</span>', unsafe_allow_html=True)


def render_pipeline_diagram() -> None:
    st.markdown('<div class="sx-card-title" style="margin-bottom:.6rem;">How Sutrix AI Works</div>', unsafe_allow_html=True)
    nodes_html = []
    for index, (icon, label) in enumerate(PIPELINE_NODES):
        nodes_html.append(
            f'<div class="sx-pipe-node"><div class="sx-pipe-icon">{icon}</div>'
            f'<div class="sx-pipe-label">{escape(label)}</div></div>'
        )
        if index < len(PIPELINE_NODES) - 1:
            nodes_html.append('<div class="sx-pipe-arrow">→</div>')
    st.markdown(f'<div class="sx-pipeline">{"".join(nodes_html)}</div>', unsafe_allow_html=True)


def render_sutra_library(knowledge_base: KnowledgeBase) -> None:
    st.markdown('<div class="sx-card-title" style="margin-bottom:.6rem;">Sutra Library</div>', unsafe_allow_html=True)
    columns = st.columns(len(knowledge_base.sutras))
    for column, sutra in zip(columns, knowledge_base.sutras):
        with column:
            examples = [item.get("expression", "") for item in sutra.examples if item.get("expression")]
            example_text = " · ".join(examples[:3]) or "No worked examples recorded."
            st.markdown(
                f'<div class="sx-lib-card"><div class="sx-lib-name">{escape(sutra.name)}</div>'
                f'<div class="sx-lib-translit">{escape(sutra.transliteration)}</div>'
                f'<p style="color:var(--muted); font-size:.82rem; margin-top:.5rem;">{escape(sutra.translation)}</p>'
                f'<p style="color:var(--muted); font-size:.74rem; margin-top:.5rem;">Examples: {escape(example_text)}</p></div>',
                unsafe_allow_html=True,
            )


def render_footer() -> None:
    st.markdown(
        '<div class="sx-footer">Sutrix AI · Final-year project · '
        "Source-grounded Vedic mathematics reasoning engine</div>",
        unsafe_allow_html=True,
    )
