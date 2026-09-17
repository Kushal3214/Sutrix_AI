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

import streamlit as st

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
        st.markdown(
            f'<div class="sx-step"><div class="sx-step-top">'
            f'<div class="sx-step-left"><span class="sx-step-number">{step.step_number}</span>'
            f'<span class="sx-step-title">{escape(step.title)}</span></div>'
            f"{tag_html}</div>"
            f'<div class="sx-step-expr">{expression}</div>'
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


def render_final_answer(explanation: Explanation) -> None:
    final_answer = explanation.final_answer
    if explanation.sutra["id"] == "S10":
        result_value = (
            f"{final_answer['repeated_factor']}^{final_answer['multiplicity']} "
            f"× {final_answer['residual_factor']}"
        )
    elif explanation.sutra["id"] in {"S09", "S11"}:
        result_value = f"roots = {final_answer['roots']}"
    elif explanation.sutra["id"] in {"S07", "S08"}:
        result_value = f"x = {final_answer['x']}, y = {final_answer['y']}"
    elif explanation.sutra["id"] == "S12":
        result_value = (
            f"{final_answer['recurring_decimal']} "
            f"(period {final_answer['period_length']}, Caramāṅka {final_answer['caramanka']})"
        )
    elif isinstance(final_answer, dict):
        result_value = f"Q={final_answer['quotient']} R={final_answer['remainder']}"
    elif explanation.sutra["id"] in {"S06", "S13"}:
        result_value = f"x = {final_answer}"
    else:
        result_value = str(final_answer)
    render_card_head("6", "Result", "Computed output")
    st.markdown(
        f'<div class="sx-answer"><div class="sx-answer-label">Final Answer</div>'
        f'<div class="sx-answer-value">{escape(result_value)}</div></div>',
        unsafe_allow_html=True,
    )


def render_verification(explanation: Explanation) -> None:
    verification = explanation.verification
    final_answer = explanation.final_answer
    primary_result = (
        f"{final_answer['repeated_factor']}^{final_answer['multiplicity']} × {final_answer['residual_factor']}"
        if explanation.sutra["id"] == "S10"
        else
        f"roots = {final_answer['roots']}"
        if explanation.sutra["id"] in {"S09", "S11"}
        else
        f"x = {final_answer['x']}, y = {final_answer['y']}"
        if explanation.sutra["id"] in {"S07", "S08"}
        else f"{final_answer['recurring_decimal']} (period {final_answer['period_length']})"
        if explanation.sutra["id"] == "S12"
        else f"Q={final_answer['quotient']} R={final_answer['remainder']}"
        if isinstance(final_answer, dict)
        else f"x = {final_answer}" if explanation.sutra["id"] in {"S06", "S13"} else str(final_answer)
    )
    verified = verification["verified"]
    match_html = (
        '<span class="sx-match-yes">✓ Yes</span>' if verified else '<span class="sx-match-no">✗ No</span>'
    )
    render_card_head("7", "Verification", "Cross-check with an independently computed result")
    rows = (
        f"<tr><td class='sx-key'>Sutrix AI (using sutra)</td><td class='sx-val-accent'>{escape(primary_result)}</td></tr>"
        f"<tr><td class='sx-key'>Independent check</td><td class='sx-val-accent'>{escape(str(verification['result']))}</td></tr>"
        f"<tr><td class='sx-key'>Match</td><td>{match_html}</td></tr>"
    )
    st.markdown(f'<table class="sx-table">{rows}</table>', unsafe_allow_html=True)
    strip_class = "sx-verified-strip" if verified else "sx-not-verified-strip"
    strip_text = (
        f"✓ Verified via: {escape(verification['expression'])}"
        if verified
        else f"✗ Verification did not match: {escape(verification['expression'])}"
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
