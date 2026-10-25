"""Stage 1: pattern detection recognises syntax only and never decides applicability."""

import pytest

from auto.detector import MAX_TEXT_LENGTH, detect
from auto.models import PatternKind


@pytest.mark.parametrize(
    "text",
    ["98 × 97", "98 x 97", "98X97", "98*97", "98 times 97", "98 multiplied by 97",
     "98 × 97 =", "(98) × (97)", "98 ✕ 97"],
)
def test_multiplication_forms(text):
    result = detect(text)
    assert [(p.kind, p.operands) for p in result.patterns] == [
        (PatternKind.MULTIPLICATION, (98, 97))
    ]
    assert not result.unsupported


@pytest.mark.parametrize(
    "text, kind, operand",
    [("25²", PatternKind.SQUARE, 25), ("25^2", PatternKind.SQUARE, 25),
     ("25**2", PatternKind.SQUARE, 25), ("25 squared", PatternKind.SQUARE, 25),
     ("square of 25", PatternKind.SQUARE, 25), ("the square of 25", PatternKind.SQUARE, 25),
     ("96³", PatternKind.CUBE, 96), ("96^3", PatternKind.CUBE, 96),
     ("96 cubed", PatternKind.CUBE, 96), ("cube of 96", PatternKind.CUBE, 96)],
)
def test_square_and_cube_forms(text, kind, operand):
    result = detect(text)
    assert [(p.kind, p.operands) for p in result.patterns] == [(kind, (operand,))]


@pytest.mark.parametrize("text", ["1234 ÷ 112", "1234 / 112", "1234 divided by 112"])
def test_division_forms(text):
    result = detect(text)
    assert [(p.kind, p.operands) for p in result.patterns] == [
        (PatternKind.DIVISION, (1234, 112))
    ]


def test_thousands_separators_are_read_strictly():
    assert detect("1,234 × 56").patterns[0].operands == (1234, 56)
    assert detect("1,23 × 56").unsupported  # malformed grouping is not guessed


def test_detection_is_independent_of_applicability():
    # A near-base pair, a far-apart pair and a negative pair are all just multiplications.
    for text in ("98 × 97", "5 × 3000", "-5 × 3", "0 × 0"):
        assert [p.kind for p in detect(text).patterns] == [PatternKind.MULTIPLICATION]


def test_unit_fraction_is_ambiguous_and_both_readings_are_reported():
    result = detect("1/19")
    assert [p.kind for p in result.patterns] == [
        PatternKind.DIVISION,
        PatternKind.UNIT_FRACTION,
    ]
    assert len(result.notes) == 1 and "both readings" in result.notes[0].lower()


def test_non_unit_slash_is_division_only_with_a_note():
    result = detect("3/7")
    assert [p.kind for p in result.patterns] == [PatternKind.DIVISION]
    assert "unit fractions" in result.notes[0]


@pytest.mark.parametrize(
    "text, fragment",
    [("", "Enter a problem"), ("   ", "Enter a problem"),
     ("12.5 × 3", "Decimal"), ("25", "single number"),
     ("7^4", "^4"), ("98 97", "does not match"), ("98 - 97", "does not match"),
     ("2x + 3 = 7", "algebraic"), ("hello", "algebraic"),
     ("1" * (MAX_TEXT_LENGTH + 1), "longer than")],
)
def test_unsupported_inputs_explain_themselves(text, fragment):
    result = detect(text)
    assert not result.patterns
    assert fragment.lower() in " ".join(result.unsupported).lower()


def test_space_separated_digits_are_never_merged_into_one_number():
    assert not detect("98 97").patterns
    assert not detect("9 8").patterns


def test_non_string_input_is_handled():
    assert detect(None).unsupported  # type: ignore[arg-type]
