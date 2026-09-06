"""Structured model for a sutra knowledge record."""

from dataclasses import dataclass
from typing import Any, Mapping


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
            additional_data={
                key: value for key, value in data.items() if key not in known_fields
            },
        )