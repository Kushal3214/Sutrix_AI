import pytest

from decoder import SanskritInterpreter, SutraDecoder
from knowledge import KnowledgeBase, SutraNotFoundError


@pytest.fixture
def interpreter() -> SanskritInterpreter:
    return SanskritInterpreter()


@pytest.fixture
def decoded_sutra():
    return SutraDecoder(KnowledgeBase.load()).decode("S02")


def test_nikhilam_sanskrit_text_is_returned(interpreter, decoded_sutra) -> None:
    interpretation = interpreter.interpret(decoded_sutra)

    assert interpretation.sanskrit == "निखिलं नवतश्चरमं दशतः"


def test_transliteration_and_translation_are_returned(
    interpreter, decoded_sutra
) -> None:
    interpretation = interpreter.interpret(decoded_sutra)

    assert interpretation.transliteration == "Nikhilam Navatashcaramam Dashatah"
    assert interpretation.translation == "All from 9 and the last from 10"


def test_sanskrit_segments_and_literal_meanings_are_preserved(
    interpreter, decoded_sutra
) -> None:
    interpretation = interpreter.interpret(decoded_sutra)

    assert len(interpretation.segments) == 4
    assert [segment.transliteration for segment in interpretation.segments] == [
        "Nikhilam",
        "Navatah",
        "Charamam",
        "Dashatah",
    ]
    assert [segment.literal_meaning for segment in interpretation.segments] == [
        "all",
        "from 9",
        "the last",
        "from 10",
    ]


def test_source_supported_status_is_distinguished(interpreter, decoded_sutra) -> None:
    interpretation = interpreter.interpret(decoded_sutra)

    assert all(segment.status == "source_supported" for segment in interpretation.segments)
    assert interpretation.segments[0].source_reference["source_id"] == "SRC001"


def test_unsupported_word_level_mathematics_is_safe(
    interpreter, decoded_sutra
) -> None:
    interpretation = interpreter.interpret(decoded_sutra)

    assert all(segment.sanskrit is None for segment in interpretation.segments)
    assert all(
        segment.sanskrit_status == "not_established"
        for segment in interpretation.segments
    )
    assert all(segment.mathematical_significance is None for segment in interpretation.segments)
    assert all(
        segment.mathematical_status == "not_established"
        for segment in interpretation.segments
    )
    assert all(segment.computational_role is None for segment in interpretation.segments)
    assert all(
        segment.computational_status == "not_established"
        for segment in interpretation.segments
    )


def test_interpreter_works_through_knowledge_base_and_sutra_decoder() -> None:
    knowledge_base = KnowledgeBase.load()
    decoded_sutra = SutraDecoder(knowledge_base).decode("Nikhilam Navatashcaramam Dashatah")

    interpretation = SanskritInterpreter().interpret(decoded_sutra)

    assert interpretation.sutra == "Nikhilam Navatashcaramam Dashatah"


def test_invalid_sutra_request_is_handled_by_existing_architecture() -> None:
    decoder = SutraDecoder(KnowledgeBase.load())

    with pytest.raises(SutraNotFoundError, match="No sutra found"):
        decoder.decode("unknown")