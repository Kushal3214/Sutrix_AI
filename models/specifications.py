"""Declarative input and applicability specifications for sutras."""

from dataclasses import dataclass, field
from typing import Any, Mapping


def _string_tuple(values: Any) -> tuple[str, ...]:
    """Normalize JSON condition lists without evaluating their contents."""
    if values is None:
        return ()
    if isinstance(values, str):
        return (values,)
    return tuple(str(value) for value in values)


@dataclass(frozen=True)
class InputSpecification:
    """Describe the input shape a sutra expects, without validating it."""

    expected_object: str = ""
    input_format: str = ""
    input_count: int | None = None
    input_structure: str = ""
    degree: int | str | None = None
    dimensionality: int | str | None = None
    coefficient_type: str = ""
    value_type: str = ""
    required_conditions: tuple[str, ...] = ()
    example: str = ""
    description: str = ""
    additional_data: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> "InputSpecification":
        """Build an input specification from optional JSON metadata."""
        values = dict(data or {})
        known_fields = {
            "expected_object",
            "input_format",
            "input_count",
            "input_structure",
            "degree",
            "dimensionality",
            "coefficient_type",
            "value_type",
            "required_conditions",
            "example",
            "description",
        }
        return cls(
            expected_object=str(values.get("expected_object", "")),
            input_format=str(values.get("input_format", "")),
            input_count=values.get("input_count"),
            input_structure=str(values.get("input_structure", "")),
            degree=values.get("degree"),
            dimensionality=values.get("dimensionality"),
            coefficient_type=str(values.get("coefficient_type", "")),
            value_type=str(values.get("value_type", "")),
            required_conditions=_string_tuple(values.get("required_conditions")),
            example=str(values.get("example", "")),
            description=str(values.get("description", "")),
            additional_data={
                key: value for key, value in values.items() if key not in known_fields
            },
        )


@dataclass(frozen=True)
class ApplicabilitySpecification:
    """Describe when a sutra applies and where its implementation stops."""

    structural_conditions: tuple[str, ...] = ()
    mathematical_conditions: tuple[str, ...] = ()
    rejection_conditions: tuple[str, ...] = ()
    implementation_limitations: tuple[str, ...] = ()
    explanation: str = ""
    additional_data: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(
        cls, data: Mapping[str, Any] | None
    ) -> "ApplicabilitySpecification":
        """Build applicability metadata without evaluating any condition."""
        values = dict(data or {})
        known_fields = {
            "structural_conditions",
            "mathematical_conditions",
            "rejection_conditions",
            "implementation_limitations",
            "explanation",
        }
        return cls(
            structural_conditions=_string_tuple(values.get("structural_conditions")),
            mathematical_conditions=_string_tuple(
                values.get("mathematical_conditions")
            ),
            rejection_conditions=_string_tuple(values.get("rejection_conditions")),
            implementation_limitations=_string_tuple(
                values.get("implementation_limitations")
            ),
            explanation=str(values.get("explanation", "")),
            additional_data={
                key: value for key, value in values.items() if key not in known_fields
            },
        )