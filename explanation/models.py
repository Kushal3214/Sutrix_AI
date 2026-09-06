"""Structured models for solver explanations."""

from dataclasses import dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class ExplanationStep:
    """A human-readable view of one already-computed solution step."""

    step_number: int
    title: str
    operation: str
    expression: str
    computed_value: Any
    explanation: str
    status: str


@dataclass(frozen=True)
class Explanation:
    """Complete structured explanation for a verified or unverified solution."""

    sutra: Mapping[str, str]
    applicability: Mapping[str, Any]
    principle: Mapping[str, Any]
    steps: tuple[ExplanationStep, ...]
    final_answer: Any
    verification: Mapping[str, Any]