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

    assert [segment.sanskrit for segment in interpretation.segments] == [
        "निखिलं",
        "नवतः",
        "चरमं",
        "दशतः",
    ]
    assert all(
        segment.sanskrit_status == "source_supported"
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


@pytest.mark.parametrize(
    ("sutra_id", "sanskrit", "transliteration", "translation"),
    [
        ("S03", "ऊर्ध्वतिर्यग्भ्याम्", "Ūrdhva-tiryagbhyām", "vertically and cross-wise"),
        ("S04", "परावर्त्य योजयेत्", "Parāvartya Yojayet", "Transpose and apply."),
    ],
)
def test_new_sutra_linguistic_decoding_is_populated(
    sutra_id, sanskrit, transliteration, translation
) -> None:
    decoded_sutra = SutraDecoder(KnowledgeBase.load()).decode(sutra_id)
    interpretation = SanskritInterpreter().interpret(decoded_sutra)

    assert interpretation.sanskrit == sanskrit
    assert interpretation.transliteration == transliteration
    assert interpretation.translation == translation
    assert len(interpretation.segments) == 1
    assert interpretation.segments[0].transliteration == transliteration
    assert interpretation.segments[0].sanskrit == sanskrit
    assert interpretation.segments[0].sanskrit_status == "source_supported"
    assert interpretation.segments[0].literal_meaning == translation


def test_invalid_sutra_request_is_handled_by_existing_architecture() -> None:
    decoder = SutraDecoder(KnowledgeBase.load())

    with pytest.raises(SutraNotFoundError, match="No sutra found"):
        decoder.decode("unknown")