"""Orchestrates detection -> assessment and decides what may be recommended."""

from __future__ import annotations

from .registry import ADAPTERS, SPECIFICITY_ORDER
from .detector import detect
from .models import AnalysisResult, Assessment, AutoContext


def _rank(assessment: Assessment) -> int:
    try:
        return SPECIFICITY_ORDER.index(assessment.sutra_id)
    except ValueError:
        return len(SPECIFICITY_ORDER)


def analyze(text: str, ctx: AutoContext) -> AnalysisResult:
    """Detect patterns, assess every relevant sutra, and rank only valid ones.

    A recommendation exists only when at least one sutra is applicable and
    all applicable sutras belong to a single reading of the input. If two
    different readings are both valid (for example 1/19 as a division and as
    a unit fraction), no reading is chosen on the user's behalf.
    """
    detection = detect(text)
    assessments: list[Assessment] = []
    for pattern in detection.patterns:
        for adapter in ADAPTERS:
            if adapter.accepts(pattern):
                assessments.append(adapter.assess(pattern, ctx))

    pattern_order = {pattern: index for index, pattern in enumerate(detection.patterns)}
    applicable = tuple(
        sorted(
            (item for item in assessments if item.applicable),
            key=lambda item: (pattern_order[item.pattern], _rank(item)),
        )
    )
    rejected = tuple(item for item in assessments if not item.applicable)
    readings = tuple(dict.fromkeys(item.pattern for item in applicable))
    ambiguous = len(readings) > 1
    recommended = applicable[0] if applicable and not ambiguous else None
    return AnalysisResult(
        detection=detection,
        assessments=tuple(assessments),
        applicable=applicable,
        rejected=rejected,
        ambiguous=ambiguous,
        recommended=recommended,
        readings=readings,
    )
