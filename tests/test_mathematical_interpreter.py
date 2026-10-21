import pytest

from knowledge import KnowledgeBase, SutraNotFoundError
from reasoning import MathematicalInterpretation, MathematicalInterpreter
from decoder import SutraDecoder


@pytest.fixture
def interpretation() -> MathematicalInterpretation:
    decoded = SutraDecoder(KnowledgeBase.load()).decode("S02")
    return MathematicalInterpreter().interpret(decoded)


def test_nikhilam_interpretation_is_generated(interpretation) -> None:
    assert isinstance(interpretation, MathematicalInterpretation)
    assert interpretation.sutra_id == "S02"


def test_principle_and_primary_operation_are_exposed(interpretation) -> None:
    assert interpretation.primary_operation == "multiplication"
    assert interpretation.principle.startswith("Use a convenient")


def test_base_and_deviation_information_are_returned(interpretation) -> None:
    assert interpretation.base_concept["description"].startswith("Select a convenient")
    assert interpretation.base_concept["source_demonstrated_bases"] == [10, 100, 1000]
    assert interpretation.base_concept["general_pattern"] == "10^n"
    assert interpretation.deviation_concept["below_base"] == "negative deviation"
    assert interpretation.deviation_concept["above_base"] == "positive deviation"


def test_all_multiplication_cases_are_available(interpretation) -> None:
    assert interpretation.cases["both_below_base"]["deviation_pattern"] == "negative, negative"
    assert interpretation.cases["both_above_base"]["deviation_pattern"] == "positive, positive"
    assert interpretation.cases["mixed"]["deviation_pattern"] == "positive, negative"


def test_components_normalization_and_algebraic_basis_are_available(
    interpretation,
) -> None:
    assert interpretation.left_component["description"]
    assert interpretation.right_component["formula"] == "dA × dB"
    assert interpretation.right_component["width_rule"]
    assert interpretation.normalization["padding"]
    assert interpretation.normalization["carry_or_borrow"]
    assert interpretation.algebraic_basis["identity"]


def test_applicability_limitations_sources_and_statuses_are_preserved(
    interpretation,
) -> None:
    assert "Numbers close to 100" in interpretation.applicability
    assert interpretation.limitations
    assert interpretation.source_references[0]["source_id"] == "SRC001"
    assert interpretation.knowledge_status == "source_grounded"
    assert all(
        status == "source_supported"
        for status in interpretation.statement_statuses.values()
    )


def test_interpretation_does_not_expose_a_calculated_result(interpretation) -> None:
    assert "example" not in interpretation.cases["both_below_base"]
    assert "9506" not in repr(interpretation)


def test_invalid_sutra_request_is_handled_by_existing_architecture() -> None:
    knowledge_base = KnowledgeBase.load()

    with pytest.raises(SutraNotFoundError, match="No sutra found"):
        SutraDecoder(knowledge_base).decode("unknown")