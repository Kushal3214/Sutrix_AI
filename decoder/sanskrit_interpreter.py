"""Interpret Sanskrit phrase data already present in the knowledge model."""

from dataclasses import dataclass
from typing import Any, Mapping

from decoder.sutra_decoder import DecodedSutra


@dataclass(frozen=True)
class SanskritSegment:
    """A source-grounded phrase segment and its interpretation metadata."""

    sanskrit: str | None
    sanskrit_status: str
    transliteration: str
    literal_meaning: str
    mathematical_significance: str | None
    mathematical_status: str
    computational_role: str | None
    computational_status: str
    source_reference: Mapping[str, Any] | None
    status: str


@dataclass(frozen=True)
class SanskritInterpretation:
    """Structured interpretation of the Sanskrit information for a sutra."""

    sutra: str
    sanskrit: str
    transliteration: str
    translation: str
    segments: tuple[SanskritSegment, ...]


class SanskritInterpreter:
    """Build Sanskrit interpretations from an existing decoded sutra."""

    def interpret(self, decoded_sutra: DecodedSutra) -> SanskritInterpretation:
        """Interpret the linguistic breakdown without loading data or doing arithmetic."""
        source_reference = decoded_sutra.source_references
        segments = tuple(
            self._segment_from_breakdown(item, source_reference)
            for item in decoded_sutra.word_by_word_meaning
        )
        return SanskritInterpretation(
            sutra=decoded_sutra.name,
            sanskrit=decoded_sutra.sanskrit,
            transliteration=decoded_sutra.transliteration,
            translation=decoded_sutra.translation,
            segments=segments,
        )

    @staticmethod
    def _segment_from_breakdown(
        item: Mapping[str, Any], source_reference: Mapping[str, Any]
    ) -> SanskritSegment:
        segment_sanskrit = item.get("sanskrit")
        return SanskritSegment(
            sanskrit=str(segment_sanskrit) if segment_sanskrit else None,
            sanskrit_status="source_supported" if segment_sanskrit else "not_established",
            transliteration=str(item.get("part", "")),
            literal_meaning=str(item.get("meaning", "")),
            mathematical_significance=None,
            mathematical_status="not_established",
            computational_role=None,
            computational_status="not_established",
            source_reference=source_reference or None,
            status="source_supported",
        )