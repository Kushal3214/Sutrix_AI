"""Create structured interpretations from knowledge-base sutras."""

from dataclasses import dataclass
from typing import Any, Mapping

from knowledge import KnowledgeBase


@dataclass(frozen=True)
class DecodedSutra:
    """A user-facing interpretation assembled from one stored sutra."""

    sutra_id: str
    name: str
    sanskrit: str
    transliteration: str
    translation: str
    word_by_word_meaning: tuple[Mapping[str, Any], ...]
    overall_meaning: str
    mathematical_interpretation: Mapping[str, Any]
    mathematical_principle: str
    primary_operation: str
    applicability: Mapping[str, Any]
    base_selection_guidance: Mapping[str, Any]
    deviation_model: Mapping[str, Any]
    below_base_multiplication_case: Mapping[str, Any]
    above_base_multiplication_case: Mapping[str, Any]
    mixed_multiplication_case: Mapping[str, Any]
    carry_borrow_padding: Mapping[str, Any]
    core_algorithm: Mapping[str, Any]
    algebraic_basis: Mapping[str, Any]
    source_demonstrated_bases: tuple[Any, ...]
    worked_examples: tuple[Mapping[str, Any], ...]
    limitations: Mapping[str, Any]
    source_references: Mapping[str, Any]
    uncertain_information: tuple[Any, ...]


class SutraDecoder:
    """Decode sutras by projecting knowledge into a structured interpretation."""

    def __init__(self, knowledge_base: KnowledgeBase) -> None:
        self._knowledge_base = knowledge_base

    def decode(self, identifier: str) -> DecodedSutra:
        """Retrieve and interpret a sutra without executing its mathematics."""
        sutra = self._knowledge_base.get_sutra(identifier)
        linguistic = sutra.linguistic_interpretation
        mathematical = sutra.mathematical_interpretation
        operation = sutra.operations
        additional_data = sutra.additional_data
        limitations = sutra.limitations
        return DecodedSutra(
            sutra_id=sutra.sutra_id,
            name=sutra.name,
            sanskrit=sutra.sanskrit,
            transliteration=sutra.transliteration,
            translation=sutra.translation,
            word_by_word_meaning=tuple(linguistic.get("word_breakdown", ())),
            overall_meaning=linguistic.get("overall_meaning", sutra.translation),
            mathematical_interpretation=mathematical,
            mathematical_principle=mathematical.get("principle", ""),
            primary_operation=operation.get("primary", ""),
            applicability=sutra.applicability,
            base_selection_guidance=additional_data.get("base_selection", {}),
            deviation_model=additional_data.get("deviation_model", {}),
            below_base_multiplication_case=sutra.multiplication_cases.get(
                "both_below_base", {}
            ),
            above_base_multiplication_case=sutra.multiplication_cases.get(
                "both_above_base", {}
            ),
            mixed_multiplication_case=sutra.multiplication_cases.get("mixed", {}),
            carry_borrow_padding=additional_data.get("right_component", {}),
            core_algorithm=additional_data.get("core_algorithm", {}),
            algebraic_basis=additional_data.get("algebraic_basis", {}),
            source_demonstrated_bases=tuple(
                additional_data.get("base_selection", {}).get(
                    "source_demonstrated_bases", ()
                )
            ),
            worked_examples=sutra.examples,
            limitations=limitations,
            source_references=sutra.source,
            uncertain_information=tuple(limitations.get("not_established", ())),
        )