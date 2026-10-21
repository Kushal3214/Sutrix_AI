import pytest

from decoder import DecodedSutra, SutraDecoder
from knowledge import KnowledgeBase, SutraNotFoundError


@pytest.fixture
def decoder() -> SutraDecoder:
    return SutraDecoder(KnowledgeBase.load())


def test_nikhilam_can_be_decoded_by_id(decoder: SutraDecoder) -> None:
    decoded = decoder.decode("S02")

    assert isinstance(decoded, DecodedSutra)
    assert decoded.name == "Nikhilam Navatashcaramam Dashatah"


def test_nikhilam_can_be_decoded_by_name(decoder: SutraDecoder) -> None:
    decoded = decoder.decode("Nikhilam Navatashcaramam Dashatah")

    assert decoded.sanskrit == "निखिलं नवतश्चरमं दशतः"


def test_translation_and_mathematical_interpretation_are_returned(
    decoder: SutraDecoder,
) -> None:
    decoded = decoder.decode("S02")

    assert decoded.translation == "All from 9 and the last from 10"
    assert decoded.mathematical_interpretation["principle"].startswith("Use a convenient")
    assert decoded.mathematical_principle.startswith("Use a convenient")


def test_multiplication_cases_are_available(decoder: SutraDecoder) -> None:
    decoded = decoder.decode("S02")

    assert decoded.below_base_multiplication_case["description"]
    assert decoded.above_base_multiplication_case["description"]
    assert decoded.mixed_multiplication_case["description"]
    assert decoded.carry_borrow_padding["padding_required"] is True
    assert decoded.source_demonstrated_bases == (10, 100, 1000)


def test_source_references_are_available(decoder: SutraDecoder) -> None:
    decoded = decoder.decode("S02")

    assert decoded.source_references["source_id"] == "SRC001"
    assert decoded.worked_examples
    assert decoded.limitations["known_from_source"]
    assert decoded.uncertain_information


def test_invalid_sutra_request_is_propagated(decoder: SutraDecoder) -> None:
    with pytest.raises(SutraNotFoundError, match="No sutra found"):
        decoder.decode("unknown")