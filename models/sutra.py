"""Structured model for a sutra knowledge record."""

from dataclasses import dataclass, field
from typing import Any, Mapping

from .specifications import ApplicabilitySpecification, InputSpecification


@dataclass(frozen=True)
class Sutra:
    """A sutra and its source-backed knowledge sections."""

    sutra_id: str
    name: str
    sanskrit: str
    transliteration: str
    translation: str
    linguistic_interpretation: Mapping[str, Any]
    mathematical_interpretation: Mapping[str, Any]
    operations: Mapping[str, Any]
    applicability: Mapping[str, Any]
    multiplication_cases: Mapping[str, Any]
    examples: tuple[Mapping[str, Any], ...]
    limitations: Mapping[str, Any]
    source: Mapping[str, Any]
    additional_data: Mapping[str, Any]
    input_specification: InputSpecification = field(default_factory=InputSpecification)
    applicability_specification: ApplicabilitySpecification = field(
        default_factory=ApplicabilitySpecification
    )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Sutra":
        """Build a model while preserving fields not yet modeled explicitly."""
        known_fields = {
            "sutra_id",
            "name",
            "sanskrit",
            "transliteration",
            "translation",
            "linguistic_interpretation",
            "mathematical_interpretation",
            "operation",
            "applicability",
            "multiplication_cases",
            "worked_examples",
            "limitations",
            "source",
            "input_specification",
            "applicability_specification",
        }
        return cls(
            sutra_id=data["sutra_id"],
            name=data["name"],
            sanskrit=data["sanskrit"],
            transliteration=data["transliteration"],
            translation=data["translation"],
            linguistic_interpretation=data["linguistic_interpretation"],
            mathematical_interpretation=data["mathematical_interpretation"],
            operations=data["operation"],
            applicability=data["applicability"],
            multiplication_cases=data["multiplication_cases"],
            examples=tuple(data["worked_examples"]),
            limitations=data["limitations"],
            source=data["source"],
            input_specification=InputSpecification.from_dict(
                data.get("input_specification")
            ),
            applicability_specification=ApplicabilitySpecification.from_dict(
                data.get("applicability_specification")
            ),
            additional_data={
                key: value for key, value in data.items() if key not in known_fields
            },
        )