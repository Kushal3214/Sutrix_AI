import json

import pytest

from knowledge import (
    KnowledgeBase,
    KnowledgeFileError,
    KnowledgeValidationError,
    SutraNotFoundError,
)


@pytest.fixture
def knowledge_base() -> KnowledgeBase:
    return KnowledgeBase.load()


def test_nikhilam_json_loads_successfully(knowledge_base: KnowledgeBase) -> None:
    assert len(knowledge_base.sutras) == 9
    assert knowledge_base.get_sutra("S02").name.startswith("Nikhilam")


def test_sankalana_metadata_is_available(knowledge_base: KnowledgeBase) -> None:
    sutra = knowledge_base.get_sutra("S08")

    assert sutra.name == "Sankalana-Vyavakalanabhyam"
    assert sutra.sanskrit == "सङ्कलनव्यवकलनाभ्याम्"
    assert sutra.operations["primary"] == "simultaneous_linear_equations"
    assert sutra.additional_data["implementation_method_number"] == 7
    assert sutra.additional_data["sutra_number"] == 7


def test_purnapurnabhyam_metadata_is_available(knowledge_base: KnowledgeBase) -> None:
    sutra = knowledge_base.get_sutra("S09")

    assert sutra.name == "Pūrṇāpūrṇābhyām"
    assert sutra.sanskrit == "पूर्णापूर्णाभ्याम्"
    assert sutra.operations["primary"] == "cubic_completion"
    assert sutra.additional_data["implementation_method_number"] == 8
    assert sutra.additional_data["sutra_number"] == 8


def test_ekadhikena_metadata_is_available(knowledge_base: KnowledgeBase) -> None:
    sutra = knowledge_base.get_sutra("S05")

    assert sutra.name == "Ekādhikena Pūrveṇa"
    assert sutra.transliteration == "Ekādhikena Pūrveṇa"
    assert sutra.operations["primary"] == "squaring"
    assert sutra.additional_data["implementation_method_number"] == 4


def test_sunyam_metadata_is_available(knowledge_base: KnowledgeBase) -> None:
    sutra = knowledge_base.get_sutra("S06")

    assert sutra.name == "Śūnyam Sāmyasamuccaye"
    assert sutra.sanskrit == "शून्यं साम्यसमुच्चये"
    assert sutra.operations["primary"] == "linear_equation"
    assert sutra.additional_data["implementation_method_number"] == 5
    assert sutra.additional_data["sutra_number"] == 5


def test_anurupye_metadata_is_available(knowledge_base: KnowledgeBase) -> None:
     sutra = knowledge_base.get_sutra("S07")

     assert sutra.name == "Anurupye Shunyamanyat"
     assert sutra.sanskrit == "अनुरूप्ये शून्यमन्यत्"
     assert sutra.operations["primary"] == "simultaneous_linear_equations"
     assert sutra.additional_data["implementation_method_number"] == 6
     assert sutra.additional_data["sutra_number"] == 6


def test_paravartya_metadata_is_available(knowledge_base: KnowledgeBase) -> None:
    sutra = knowledge_base.get_sutra("S04")

    assert sutra.name == "Parāvartya Yojayet"
    assert sutra.sanskrit == "परावर्त्य योजयेत्"
    assert sutra.additional_data["implementation_method_number"] == 3
    assert sutra.additional_data["sutra_number"] == 4


def test_sutra_can_be_retrieved_by_id(knowledge_base: KnowledgeBase) -> None:
    assert knowledge_base.get_sutra("S02").sutra_id == "S02"


def test_sutra_can_be_retrieved_by_name(knowledge_base: KnowledgeBase) -> None:
    sutra = knowledge_base.get_sutra("Nikhilam Navatashcaramam Dashatah")
    assert sutra.sutra_id == "S02"


def test_invalid_sutra_id_raises_useful_error(knowledge_base: KnowledgeBase) -> None:
    with pytest.raises(SutraNotFoundError, match="No sutra found"):
        knowledge_base.get_sutra("unknown")


def test_required_fields_are_available(knowledge_base: KnowledgeBase) -> None:
    sutra = knowledge_base.get_sutra("S02")
    assert sutra.name
    assert sutra.sanskrit
    assert sutra.transliteration
    assert sutra.translation
    assert sutra.linguistic_interpretation
    assert sutra.mathematical_interpretation
    assert sutra.operations
    assert sutra.applicability
    assert sutra.multiplication_cases
    assert sutra.examples
    assert sutra.limitations
    assert sutra.source


def test_invalid_json_raises_file_error(tmp_path) -> None:
    path = tmp_path / "invalid.json"
    path.write_text("{invalid", encoding="utf-8")

    with pytest.raises(KnowledgeFileError, match="invalid JSON"):
        KnowledgeBase.load(path)


def test_missing_required_field_raises_validation_error(tmp_path) -> None:
    path = tmp_path / "missing.json"
    path.write_text(json.dumps({"sutra_id": "S99"}), encoding="utf-8")

    with pytest.raises(KnowledgeValidationError, match="missing required fields"):
        KnowledgeBase.load(path)
