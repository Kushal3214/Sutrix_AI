"""Stage 1: recognise the syntactic shape of a problem.

Nothing here refers to a sutra or decides applicability. A recognised
multiplication, square, cube or division is only a *pattern*; whether any
sutra may handle it is decided later by the adapters.
"""

from __future__ import annotations

import re

from .algebra import detect_algebraic
from .models import DetectionResult, Pattern, PatternKind

MAX_TEXT_LENGTH = 200

_NUM = r"(?:\d{1,3}(?:,\d{3})+|\d+)"
_INT = rf"-?{_NUM}"

SUPPORTED_FORMS = (
    "multiplication: 98 × 97, 98 x 97, 98 * 97, 98 times 97",
    "square: 25², 25^2, 25 squared, square of 25",
    "cube: 96³, 96^3, 96 cubed, cube of 96",
    "division: 1234 ÷ 112, 1234 / 112, 1234 divided by 112",
    "unit fraction: 1/19 (assessed as a division and as a unit fraction)",
)


def _to_int(token: str) -> int:
    return int(token.replace(",", ""))


def _normalise(text: str) -> str:
    s = text.strip().lower()
    for old, new in (("×", "*"), ("✕", "*"), ("✖", "*"), ("·", "*"), ("÷", "/"),
                     ("−", "-"), ("–", "-")):
        s = s.replace(old, new)
    s = s.replace("**", "^").replace("²", "^2").replace("³", "^3")
    s = re.sub(r"\bmultiplied\s+by\b|\btimes\b", "*", s)
    s = re.sub(r"\bdivided\s+by\b", "/", s)
    # "x" means multiplication between a digit and a digit or "(". A following
    # minus counts only when spaces separate it ("98 x -5"): in "3x-4" the x is
    # an algebraic variable, not a times sign.
    s = re.sub(r"(?<=\d)\s*x\s*(?=[\d(])|(?<=\d)\s+x\s+(?=-)", "*", s)
    s = s.rstrip("=? ")
    s = re.sub(rf"^(?:the\s+)?square\s+of\s+({_INT})$", r"\1^2", s)
    s = re.sub(rf"^(?:the\s+)?cube\s+of\s+({_INT})$", r"\1^3", s)
    s = re.sub(rf"^({_INT})\s+squared$", r"\1^2", s)
    s = re.sub(rf"^({_INT})\s+cubed$", r"\1^3", s)
    s = re.sub(rf"\(\s*({_INT})\s*\)", r"\1", s)
    s = re.sub(r"\s*([*/^])\s*", r"\1", s)
    return s


def detect(text: str) -> DetectionResult:
    """Recognise arithmetic problem shapes in free text."""
    raw = text if isinstance(text, str) else ""
    if not raw.strip():
        return DetectionResult(raw, unsupported=("Enter a problem to analyse.",))
    if len(raw) > MAX_TEXT_LENGTH:
        return DetectionResult(
            raw, unsupported=(f"Input is longer than {MAX_TEXT_LENGTH} characters.",)
        )

    s = _normalise(raw)

    # Decimals are rejected only for arithmetic; algebraic inputs (S11, S16) are
    # judged by their own solvers, which accept fractions and decimals.
    has_letters = bool(re.search(r"[a-z]", raw.lower()))
    if re.search(r"\d\.\d", s) and not has_letters:
        return DetectionResult(
            raw,
            unsupported=(
                "Decimal numbers are not supported: every implemented sutra works on integers.",
            ),
        )

    match = re.fullmatch(rf"({_INT})\*({_INT})", s)
    if match:
        a, b = _to_int(match.group(1)), _to_int(match.group(2))
        return DetectionResult(
            raw, (Pattern(PatternKind.MULTIPLICATION, (a, b), f"Multiplication: {a} × {b}"),)
        )

    match = re.fullmatch(rf"({_INT})\^(\d+)", s)
    if match:
        n, power = _to_int(match.group(1)), int(match.group(2))
        if power == 2:
            return DetectionResult(
                raw, (Pattern(PatternKind.SQUARE, (n,), f"Square: {n}²"),)
            )
        if power == 3:
            return DetectionResult(
                raw, (Pattern(PatternKind.CUBE, (n,), f"Cube: {n}³"),)
            )
        return DetectionResult(
            raw,
            unsupported=(
                f"Only squares (^2) and cubes (^3) are recognised; ^{power} is not supported.",
            ),
        )

    match = re.fullmatch(rf"({_INT})/({_INT})", s)
    if match:
        a, b = _to_int(match.group(1)), _to_int(match.group(2))
        patterns = [Pattern(PatternKind.DIVISION, (a, b), f"Division: {a} ÷ {b}")]
        notes: list[str] = []
        if a == 1:
            patterns.append(
                Pattern(PatternKind.UNIT_FRACTION, (b,), f"Unit fraction: 1/{b}")
            )
            notes.append(
                f"“1/{b}” can mean the division 1 ÷ {b} (quotient and remainder) or the "
                f"recurring decimal of the unit fraction 1/{b}. Both readings are assessed "
                "independently; nothing is assumed."
            )
        else:
            notes.append(
                f"{a}/{b} is assessed only as an integer division: the recurring-decimal "
                "sutra handles unit fractions 1/D only."
            )
        return DetectionResult(raw, tuple(patterns), tuple(notes))

    if re.fullmatch(_INT, s):
        return DetectionResult(
            raw,
            unsupported=(
                "A single number does not say what to compute. Write an operation, "
                "for example 25², 25 × 25 or 1/25.",
            ),
        )

    if has_letters:
        return detect_algebraic(raw)

    return DetectionResult(
        raw,
        unsupported=(
            "This input does not match a supported form. Supported: "
            + "; ".join(SUPPORTED_FORMS)
            + ".",
        ),
    )
