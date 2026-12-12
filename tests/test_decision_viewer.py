from contextlib import nullcontext
from unittest.mock import patch

from auto import AutoContext, analyze
from auto.models import (
    AnalysisResult,
    Assessment,
    DetectionResult,
    Pattern,
    PatternKind,
    Status,
)
from main import METHOD_ORDER, build_pipeline, check_sutra_applicability
from ui.decision_viewer import render_decision_viewer


CTX = AutoContext(check_sutra_applicability, build_pipeline)
LABELS = {sutra_id: label for label, sutra_id in METHOD_ORDER}


def _assessment(sutra_id, pattern, status, reason, request=None):
    return Assessment(sutra_id, pattern, status, reason, request=request)


def _render(analysis):
    rendered = {
        "badges": [],
        "captions": [],
        "code": [],
        "containers": [],
        "columns": [],
        "expanders": [],
        "markdown": [],
        "markdown_options": [],
        "text": [],
    }

    def container(*_args, **kwargs):
        rendered["containers"].append(kwargs)
        return nullcontext()

    def expander(label, *_args, **_kwargs):
        rendered["expanders"].append(label)
        return nullcontext()

    def columns(count, *_args, **_kwargs):
        rendered["columns"].append(count)
        return [nullcontext() for _ in range(count)]

    def record(target):
        return lambda value, *_args, **_kwargs: rendered[target].append(str(value))

    def badge(label, **kwargs):
        rendered["badges"].append({"label": label, **kwargs})

    def markdown(value, *args, **kwargs):
        rendered["markdown"].append(str(value))
        rendered["markdown_options"].append(kwargs)

    with (
        patch("ui.decision_viewer.st.container", side_effect=container),
        patch("ui.decision_viewer.st.expander", side_effect=expander),
        patch("ui.decision_viewer.st.columns", side_effect=columns),
        patch("ui.decision_viewer.st.markdown", side_effect=markdown),
        patch("ui.decision_viewer.st.badge", side_effect=badge),
        patch("ui.decision_viewer.st.caption", side_effect=record("captions")),
        patch("ui.decision_viewer.st.code", side_effect=record("code")),
        patch("ui.decision_viewer.st.text", side_effect=record("text")),
    ):
        render_decision_viewer(analysis, LABELS)
    return rendered


def _candidate_keys(rendered):
    return [
        container["key"]
        for container in rendered["containers"]
        if container.get("key", "").startswith("decision_candidate_")
    ]


def test_98_by_97_cards_reflect_selected_alternative_and_rejected_assessments():
    analysis = analyze("98 × 97", CTX)
    rendered = _render(analysis)

    assert [(item.sutra_id, item.status) for item in analysis.assessments] == [
        ("S02", Status.APPLICABLE),
        ("S03", Status.APPLICABLE),
        ("S14", Status.NOT_APPLICABLE),
    ]
    assert analysis.recommended.sutra_id == "S02"
    assert _candidate_keys(rendered) == [
        "decision_candidate_selected_0",
        "decision_candidate_alternative_1",
        "decision_candidate_rejected_2",
    ]
    assert rendered["columns"] == [3]
    assert {
        container.get("key")
        for container in rendered["containers"]
    } >= {"decision_input_card", "decision_pattern_card", "decision_assessment_grid"}
    assert {badge["label"] for badge in rendered["badges"]} >= {
        "Selected recommendation",
        "Applicable alternative",
        "Applicable",
        "Rejected — not applicable",
        "Rejected",
    }
    assert any("S14 applies only when the multiplier consists entirely of digit 9" in reason for reason in rendered["text"])
    assert "Recorded reasoning" in rendered["expanders"]


def test_1_over_19_shows_both_engine_readings_without_selecting_a_sutra():
    analysis = analyze("1/19", CTX)
    rendered = _render(analysis)

    assert analysis.ambiguous and analysis.recommended is None
    assert {item.sutra_id for item in analysis.applicable} == {"S04", "S12"}
    assert _candidate_keys(rendered) == [
        "decision_candidate_ambiguous_0",
        "decision_candidate_ambiguous_1",
    ]
    assert "Ambiguous — no Sutra selected" in {badge["label"] for badge in rendered["badges"]}
    assert any("Division: 1 ÷ 19" in text for text in rendered["text"])
    assert any("Unit fraction: 1/19" in text for text in rendered["text"])
    assert "Selected recommendation" not in {badge["label"] for badge in rendered["badges"]}


def test_unsupported_input_shows_engine_message_without_invented_candidates():
    analysis = analyze("unrecognized input", CTX)
    rendered = _render(analysis)

    assert analysis.assessments == () and analysis.detection.unsupported
    assert _candidate_keys(rendered) == []
    assert "No supported match" in {badge["label"] for badge in rendered["badges"]}
    assert any(analysis.detection.unsupported[0] == text for text in rendered["text"])


def test_new_analysis_does_not_render_previous_candidates():
    _render(analyze("98 × 97", CTX))
    current = _render(analyze("1/19", CTX))

    assert current["code"] == ["1/19"]
    assert _candidate_keys(current) == [
        "decision_candidate_ambiguous_0",
        "decision_candidate_ambiguous_1",
    ]
    assert not any("S02" in text or "S03" in text or "S14" in text for text in current["text"])


def test_missing_reason_and_solver_request_are_explained_without_failure():
    pattern = Pattern(PatternKind.POLYNOMIAL_EXPRESSION, (), "Polynomial expression")
    item = _assessment("S02", pattern, Status.APPLICABLE, "")
    analysis = AnalysisResult(
        detection=DetectionResult("x + 1"),
        assessments=(item,),
        applicable=(item,),
        recommended=item,
    )

    rendered = _render(analysis)

    assert "No reasoning text was recorded for this assessment." in rendered["captions"]
    assert "No solver request was recorded." in rendered["captions"]


def test_user_input_and_reason_are_rendered_as_plain_text():
    user_text = "<script>alert('not executed')</script>"
    pattern = Pattern(PatternKind.POLYNOMIAL_EXPRESSION, (), user_text)
    item = _assessment("S02", pattern, Status.APPLICABLE, user_text)
    analysis = AnalysisResult(
        detection=DetectionResult(user_text, patterns=(pattern,)),
        assessments=(item,),
        applicable=(item,),
        recommended=item,
    )

    rendered = _render(analysis)

    assert rendered["code"] == [user_text]
    assert user_text in rendered["text"]
    assert all(user_text not in markdown for markdown in rendered["markdown"])
    assert all(not options.get("unsafe_allow_html", False) for options in rendered["markdown_options"])
