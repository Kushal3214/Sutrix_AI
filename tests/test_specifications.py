from models import ApplicabilitySpecification, InputSpecification, Sutra


def test_input_specification_preserves_declared_metadata() -> None:
    specification = InputSpecification.from_dict(
        {
            "expected_object": "univariate polynomial",
            "input_format": "ax^3 + bx^2 + cx + d = 0",
            "input_count": 4,
            "input_structure": "one equation",
            "degree": 3,
            "coefficient_type": "integer",
            "value_type": "integer",
            "required_conditions": ["leading coefficient is 1"],
            "example": "x^3 - 6x^2 + 11x - 6 = 0",
            "description": "A monic cubic equation.",
            "future_field": {"validator": "later"},
        }
    )

    assert specification.expected_object == "univariate polynomial"
    assert specification.input_count == 4
    assert specification.value_type == "integer"
    assert specification.required_conditions == ("leading coefficient is 1",)
    assert specification.additional_data == {"future_field": {"validator": "later"}}


def test_applicability_specification_keeps_conditions_declarative() -> None:
    specification = ApplicabilitySpecification.from_dict(
        {
            "structural_conditions": ["exactly two equations"],
            "mathematical_conditions": ["af = cd"],
            "rejection_conditions": ["fully proportional system"],
            "implementation_limitations": ["only integer coefficients"],
            "explanation": "Applies when the supported orientation is present.",
        }
    )

    assert specification.structural_conditions == ("exactly two equations",)
    assert specification.mathematical_conditions == ("af = cd",)
    assert specification.rejection_conditions == ("fully proportional system",)
    assert specification.implementation_limitations == ("only integer coefficients",)
    assert specification.explanation.startswith("Applies when")


def test_existing_sutra_records_get_empty_optional_specifications() -> None:
    sutra = Sutra.from_dict(
        {
            "sutra_id": "S99",
            "name": "Example",
            "sanskrit": "",
            "transliteration": "Example",
            "translation": "Example",
            "linguistic_interpretation": {},
            "mathematical_interpretation": {},
            "operation": {},
            "applicability": {"primary": "legacy metadata"},
            "multiplication_cases": {},
            "worked_examples": [],
            "limitations": {},
            "source": {},
        }
    )

    assert sutra.applicability == {"primary": "legacy metadata"}
    assert sutra.input_specification == InputSpecification()
    assert sutra.applicability_specification == ApplicabilitySpecification()