"""Presentation of the Auto Solver's recorded decision flow."""

from __future__ import annotations

from typing import Mapping

import streamlit as st

from auto.models import AnalysisResult, Assessment, Status


_STATUS_LABELS = {
    Status.APPLICABLE: "Applicable",
    Status.NOT_APPLICABLE: "Rejected — not applicable",
    Status.OUTSIDE_AUTO_LIMITS: "Outside Auto Solver limits",
    Status.ERROR: "Solver error",
}


def _sutra_label(sutra_id: str, method_labels: Mapping[str, str]) -> str:
    label = method_labels.get(sutra_id, "")
    name = label.split("— ", 1)[1] if "— " in label else label
    return f"{sutra_id} · {name}" if name else sutra_id


def _assessment_label(assessment: Assessment, method_labels: Mapping[str, str]) -> str:
    label = _sutra_label(assessment.sutra_id, method_labels)
    if assessment.request is not None and assessment.request.operation:
        return f"{label} — {assessment.request.operation}"
    return label


def _candidate_classification(
    analysis: AnalysisResult, assessment: Assessment
) -> tuple[str, str, str, str]:
    if assessment is analysis.recommended:
        return "Selected recommendation", "selected", "green", ":material/check_circle:"
    if assessment.applicable:
        if analysis.ambiguous:
            return "Applicable reading", "ambiguous", "orange", ":material/help:"
        if analysis.recommended is not None:
            return "Applicable alternative", "alternative", "gray", ":material/check_circle:"
        return "Applicable — no selection recorded", "unselected", "gray", ":material/info:"
    if assessment.status is Status.OUTSIDE_AUTO_LIMITS:
        return "Outside Auto Solver limits", "outside", "orange", ":material/pause_circle:"
    if assessment.status is Status.ERROR:
        return "Solver error", "error", "red", ":material/error:"
    return "Rejected", "rejected", "gray", ":material/block:"


def _status_badge(assessment: Assessment) -> tuple[str, str]:
    if assessment.status is Status.APPLICABLE:
        return "green", ":material/check_circle:"
    if assessment.status is Status.OUTSIDE_AUTO_LIMITS:
        return "orange", ":material/pause_circle:"
    if assessment.status is Status.ERROR:
        return "red", ":material/error:"
    return "gray", ":material/block:"


def _render_assessment(
    analysis: AnalysisResult, assessment: Assessment, index: int, method_labels: Mapping[str, str]
) -> None:
    classification, tone, color, icon = _candidate_classification(analysis, assessment)
    status_color, status_icon = _status_badge(assessment)
    status = _STATUS_LABELS.get(assessment.status, assessment.status.value)
    with st.container(border=True, key=f"decision_candidate_{tone}_{index}"):
        st.text(_assessment_label(assessment, method_labels))
        st.badge(classification, color=color, icon=icon)
        st.badge(status, color=status_color, icon=status_icon)
        st.text(assessment.pattern.description)
        with st.expander("Recorded reasoning", expanded=False):
            if assessment.reason.strip():
                st.text(assessment.reason)
            else:
                st.caption("No reasoning text was recorded for this assessment.")
            if assessment.request is None:
                st.caption("No solver request was recorded.")
            elif assessment.request.operation:
                st.text(f"Recorded operation: {assessment.request.operation}")


def _render_outcome(analysis: AnalysisResult, method_labels: Mapping[str, str]) -> None:
    if analysis.recommended is not None:
        tone = "recommended"
        title = "Recommended Sutra"
        color = "green"
        icon = ":material/check_circle:"
    elif analysis.ambiguous:
        tone = "ambiguous"
        title = "Ambiguous — no Sutra selected"
        color = "orange"
        icon = ":material/help:"
    elif analysis.applicable:
        tone = "unselected"
        title = "Applicable candidates — no selection recorded"
        color = "gray"
        icon = ":material/info:"
    elif analysis.detection.unsupported:
        tone = "no_match"
        title = "No supported match"
        color = "orange"
        icon = ":material/search_off:"
    else:
        tone = "no_match"
        title = "No applicable Sutra"
        color = "gray"
        icon = ":material/block:"

    with st.container(border=True, key=f"decision_outcome_{tone}"):
        st.badge(title, color=color, icon=icon)
        if analysis.recommended is not None:
            st.text(_assessment_label(analysis.recommended, method_labels))
        elif analysis.ambiguous:
            st.text("Multiple applicable readings were recorded; no Sutra was selected.")
            for reading in analysis.readings:
                st.text(reading.description)
        elif analysis.applicable:
            st.text("The analysis recorded applicable candidates without a single recommendation.")
            for assessment in analysis.applicable:
                st.text(_assessment_label(assessment, method_labels))
        elif analysis.detection.unsupported:
            st.text("No supported mathematical pattern produced an applicable candidate.")
            for reason in analysis.detection.unsupported:
                st.text(reason)
        else:
            st.text("No applicable Sutra was recorded.")


def _render_connector(key: str) -> None:
    with st.container(key=key):
        st.caption("↓")


def render_decision_viewer(
    analysis: AnalysisResult, method_labels: Mapping[str, str], *, expanded: bool = False
) -> None:
    """Render only the detection and assessment evidence already recorded in ``analysis``."""
    with st.container(key="auto_decision_viewer"):
        with st.expander("Why This Sutra? — AI Decision Flow", expanded=expanded):
            with st.container(border=True, key="decision_input_card"):
                st.markdown("**Mathematical input**")
                st.code(analysis.detection.text, language=None, wrap_lines=True)

            _render_connector("decision_connector_input_pattern")

            with st.container(border=True, key="decision_pattern_card"):
                st.markdown("**Detected mathematical pattern**")
                if analysis.detection.patterns:
                    for pattern in analysis.detection.patterns:
                        st.text(pattern.description)
                        st.caption(pattern.kind.value.replace("_", " ").title())
                else:
                    st.text("No mathematical pattern was detected.")
                for note in analysis.detection.notes:
                    st.text(note)

            _render_connector("decision_connector_pattern_candidates")

            with st.container(key="decision_assessment_grid"):
                st.markdown("**Candidate applicability evaluation**")
                if analysis.assessments:
                    st.caption(f"{len(analysis.assessments)} recorded candidate assessment(s)")
                    for start in range(0, len(analysis.assessments), 3):
                        columns = st.columns(3, gap="small")
                        for offset, assessment in enumerate(analysis.assessments[start : start + 3]):
                            with columns[offset]:
                                _render_assessment(
                                    analysis, assessment, start + offset, method_labels
                                )
                else:
                    st.text("No candidate assessments were recorded.")

            _render_connector("decision_connector_candidates_outcome")

            st.markdown("**Recommendation outcome**")
            _render_outcome(analysis, method_labels)
