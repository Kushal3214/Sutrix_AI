"""Stage 1 (algebra): recognise algebraic problem shapes.

Like the arithmetic detector this module never mentions a sutra and never
decides applicability. It only answers "what shape is this text?". Strict
integer parsing is used where a pattern carries numbers (so adapters can
reason about them); string-input shapes keep the typed text, which the
existing solvers' own parsers then judge.
"""

from __future__ import annotations

import re

from .models import DetectionResult, Pattern, PatternKind

MAX_POLYNOMIAL_DEGREE = 12

SUPPORTED_ALGEBRA_FORMS = (
    "A(x+p) = B(x+q), e.g. 3(x+7) = 5(x+7)",
    "two linear equations in x and y, e.g. 2x + 3y = 12, 4x + y = 14",
    "a polynomial equation or expression with integer coefficients, e.g. x^3 - 6x^2 + 11x - 6 = 0",
    "a product of linear factors, e.g. (x+1)(x+2)(x+3)(x+4)",
    "a factorization claim, e.g. (x+1)(x+2)(x+3) = x^3 + 6x^2 + 11x + 6",
    "a polynomial divided by a known factor, e.g. (x^3+6x^2+11x+6) / (x+1)",
    "a symmetric fourth-power equation, e.g. (x+7)^4 + (x+5)^4 = 706",
    "a reciprocal equation, e.g. 1/((x+1)(x+3)) + 1/((x+1)(x+4)) = 1/((x+1)(x+5)) + 1/((x+3)(x+4))",
)

_SUPERSCRIPTS = {"²": "^2", "³": "^3", "⁴": "^4"}
_ALLOWED_LETTERS = set("xy")


class _TooHigh(Exception):
    """Degree beyond the Auto Solver's polynomial limit."""


def prepare(raw: str) -> str:
    """Normalise typography while keeping the user's spacing."""
    text = raw.strip().lower()
    for old, new in (("−", "-"), ("–", "-"), ("×", "*"), ("·", "*")):
        text = text.replace(old, new)
    for old, new in _SUPERSCRIPTS.items():
        text = text.replace(old, new)
    text = text.replace("**", "^")
    return text.rstrip("?").strip()


def _compact(text: str) -> str:
    return re.sub(r"\s+", "", text)


def _split_top_level(text: str, separators: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    start = 0
    for index, character in enumerate(text):
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
        elif depth == 0 and character in separators:
            parts.append(text[start:index])
            start = index + 1
    parts.append(text[start:])
    return parts


def _balanced(text: str) -> bool:
    depth = 0
    for character in text:
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def _groups(text: str) -> list[str] | None:
    """Inner texts of consecutive parenthesised groups, or None for any other shape."""
    compact = _compact(text)
    groups: list[str] = []
    position = 0
    while position < len(compact):
        if compact[position] in "*,;":
            position += 1
            continue
        if compact[position] != "(":
            return None
        depth = 1
        start = position + 1
        position += 1
        while position < len(compact) and depth:
            if compact[position] == "(":
                depth += 1
            elif compact[position] == ")":
                depth -= 1
            position += 1
        if depth:
            return None
        groups.append(compact[start : position - 1])
    return groups or None


def parse_integer_polynomial(text: str) -> tuple[int, ...] | None:
    """Ascending integer coefficients of a polynomial in x, else None.

    Raises _TooHigh when the degree exceeds MAX_POLYNOMIAL_DEGREE.
    """
    compact = _compact(text)
    if not compact or re.search(r"[^0-9x^+\-*]", compact):
        return None
    terms = re.findall(r"[+-]?[^+-]+", compact)
    if "".join(terms) != compact:
        return None
    coefficients: dict[int, int] = {}
    for term in terms:
        sign = -1 if term.startswith("-") else 1
        body = term.lstrip("+-")
        variable = re.fullmatch(r"(\d*)\*?x(?:\^(\d+))?", body)
        if variable:
            coefficient = int(variable.group(1)) if variable.group(1) else 1
            power = int(variable.group(2)) if variable.group(2) else 1
        elif re.fullmatch(r"\d+", body):
            coefficient, power = int(body), 0
        else:
            return None
        if power > MAX_POLYNOMIAL_DEGREE:
            raise _TooHigh
        coefficients[power] = coefficients.get(power, 0) + sign * coefficient
    degree = max(coefficients)
    values = [coefficients.get(power, 0) for power in range(degree + 1)]
    while len(values) > 1 and values[-1] == 0:
        values.pop()
    return tuple(values)


def polynomial_display(coefficients: tuple[int, ...]) -> str:
    terms: list[str] = []
    for power in range(len(coefficients) - 1, -1, -1):
        value = coefficients[power]
        if value == 0:
            continue
        magnitude = abs(value)
        if power == 0:
            body = str(magnitude)
        else:
            coefficient = "" if magnitude == 1 else str(magnitude)
            body = f"{coefficient}x" + (f"^{power}" if power > 1 else "")
        if not terms:
            terms.append(f"-{body}" if value < 0 else body)
        else:
            terms.append(f"{'-' if value < 0 else '+'} {body}")
    return " ".join(terms) or "0"


def _parse_xy_side(compact: str) -> tuple[int, int] | None:
    terms = re.findall(r"[+-]?[^+-]+", compact)
    if not terms or "".join(terms) != compact:
        return None
    seen: dict[str, int] = {}
    for term in terms:
        match = re.fullmatch(r"([+-]?)(\d*)\*?([xy])", term)
        if match is None or match.group(3) in seen:
            return None
        magnitude = int(match.group(2)) if match.group(2) else 1
        seen[match.group(3)] = -magnitude if match.group(1) == "-" else magnitude
    return seen.get("x", 0), seen.get("y", 0)


def _parse_xy_equation(equation: str) -> tuple[int, int, int] | None:
    compact = _compact(equation)
    if compact.count("=") != 1:
        return None
    left, right = compact.split("=")
    if not re.fullmatch(r"[+-]?\d+", right):
        return None
    sides = _parse_xy_side(left)
    if sides is None:
        return None
    return sides[0], sides[1], int(right)


def _coefficient(text: str) -> int | None:
    if text in ("", "+"):
        return 1
    if text == "-":
        return -1
    if re.fullmatch(r"[+-]?\d+", text):
        return int(text)
    return None


def _unsupported(raw: str, message: str) -> DetectionResult:
    return DetectionResult(raw, unsupported=(message,))


def _generic_message() -> str:
    return (
        "This algebraic input does not match a supported form. Supported: "
        + "; ".join(SUPPORTED_ALGEBRA_FORMS)
        + "."
    )


def _detect_system(raw: str, text: str) -> DetectionResult | None:
    parts = [
        part.strip()
        for part in re.split(r"\band\b|;", ";".join(_split_top_level(text.replace("\n", ";"), ";,")))
        if part.strip()
    ]
    if len(parts) < 2 or any("=" not in part for part in parts):
        return None
    if len(parts) != 2:
        return _unsupported(
            raw,
            "Only systems of exactly two linear equations in x and y are supported; "
            f"{len(parts)} equations were given.",
        )
    first, second = (_parse_xy_equation(part) for part in parts)
    if first is None or second is None:
        return _unsupported(
            raw,
            "Each equation of a system must be linear in x and y with a whole-number "
            "right-hand side, for example 2x + 3y = 12 (this algebraic input does not match).",
        )
    a, b, c = first
    d, e, f = second
    return DetectionResult(
        raw,
        (
            Pattern(
                PatternKind.LINEAR_SYSTEM,
                (a, b, c, d, e, f),
                f"System of two linear equations: {_xy_text(a, b, c)}; {_xy_text(d, e, f)}",
            ),
        ),
    )


def _xy_text(a: int, b: int, c: int) -> str:
    pieces: list[str] = []
    for coefficient, name in ((a, "x"), (b, "y")):
        if coefficient == 0:
            continue
        magnitude = abs(coefficient)
        body = f"{'' if magnitude == 1 else magnitude}{name}"
        if not pieces:
            pieces.append(f"-{body}" if coefficient < 0 else body)
        else:
            pieces.append(f"{'-' if coefficient < 0 else '+'} {body}")
    return f"{' '.join(pieces) or '0'} = {c}"


def _detect_equation(raw: str, text: str) -> DetectionResult:
    compact = _compact(text)
    left_text, right_text = (side.strip() for side in text.split("="))

    if re.fullmatch(r"\(.+\)\^4\+\(.+\)\^4=[^=]+", compact):
        return DetectionResult(
            raw,
            (Pattern(PatternKind.FOURTH_POWER_EQUATION, (), f"Fourth-power equation: {text}", (text,)),),
        )

    if compact.count("1/(") >= 3:
        return DetectionResult(
            raw,
            (Pattern(PatternKind.RECIPROCAL_EQUATION, (), f"Reciprocal equation: {text}", (text,)),),
        )

    match = re.fullmatch(
        r"([+-]?\d*)\*?\(x([+-]\d+)?\)=([+-]?\d*)\*?\(x([+-]\d+)?\)", compact
    )
    if match:
        outer_a, outer_b = _coefficient(match.group(1)), _coefficient(match.group(3))
        p = int(match.group(2)) if match.group(2) else 0
        q = int(match.group(4)) if match.group(4) else 0
        return DetectionResult(
            raw,
            (
                Pattern(
                    PatternKind.LINEAR_FACTOR_EQUATION,
                    (outer_a, p, outer_b, q),
                    f"Linear equation A(x + p) = B(x + q) with A = {outer_a}, p = {p}, B = {outer_b}, q = {q}",
                ),
            ),
        )

    left_groups, right_groups = _groups(left_text), _groups(right_text)
    if left_groups and right_groups:
        return _unsupported(
            raw,
            "Both sides are factor products; one side must be the expanded polynomial "
            "for a factorization claim (this algebraic input does not match).",
        )
    for groups, factors_side, poly_side in (
        (left_groups, left_text, right_text),
        (right_groups, right_text, left_text),
    ):
        if groups is not None and len(groups) >= 2 and "x" in poly_side:
            try:
                expanded = parse_integer_polynomial(poly_side)
            except _TooHigh:
                expanded = None
            if expanded is None or len(expanded) < 2:
                return _unsupported(
                    raw,
                    "The expanded side must be a polynomial in x with whole-number "
                    "coefficients (this algebraic input does not match).",
                )
            return DetectionResult(
                raw,
                (
                    Pattern(
                        PatternKind.FACTORIZATION_CLAIM,
                        expanded,
                        f"Factorization claim: {factors_side} = {poly_side}",
                        (factors_side, poly_side),
                    ),
                ),
            )

    try:
        sides = [
            (left_text, parse_integer_polynomial(left_text)),
            (right_text, parse_integer_polynomial(right_text)),
        ]
    except _TooHigh:
        return _unsupported(
            raw, f"Polynomial degree above {MAX_POLYNOMIAL_DEGREE} is not supported by the Auto Solver."
        )
    (lhs_text, lhs), (rhs_text, rhs) = sides
    if lhs is not None and rhs is not None:
        if len(rhs) == 1 and len(lhs) >= 3:
            polynomial, constant, polynomial_text = lhs, rhs[0], lhs_text
        elif len(lhs) == 1 and len(rhs) >= 3:
            polynomial, constant, polynomial_text = rhs, lhs[0], rhs_text
        else:
            return _unsupported(
                raw,
                "Move all terms to one side so the other side is a single number "
                "(this algebraic input does not match).",
            )
        notes: tuple[str, ...] = ()
        if constant != 0:
            adjusted = (polynomial[0] - constant,) + polynomial[1:]
            polynomial = adjusted
            polynomial_text = polynomial_display(adjusted)
            notes = (
                f"Moved {constant} to the left so the equation reads P(x) = 0 with "
                f"P(x) = {polynomial_text}.",
            )
        shown = polynomial_display(polynomial)
        return DetectionResult(
            raw,
            (
                Pattern(
                    PatternKind.POLYNOMIAL_EQUATION,
                    polynomial,
                    f"Degree-{len(polynomial) - 1} polynomial equation: {shown} = 0",
                    (polynomial_text,),
                ),
            ),
            notes,
        )
    return _unsupported(raw, _generic_message())


def _detect_without_equals(raw: str, text: str) -> DetectionResult:
    division = re.fullmatch(r"\((?P<num>.+)\)\s*(?:/|÷|divided\s+by)\s*\((?P<den>[^()]+)\)", text) or re.fullmatch(
        r"(?P<num>[^()]+?)\s*(?:÷|divided\s+by)\s*\(?(?P<den>[^()]+?)\)?", text
    )
    if division:
        try:
            numerator = parse_integer_polynomial(division.group("num"))
            denominator = parse_integer_polynomial(division.group("den"))
        except _TooHigh:
            numerator = denominator = None
        if numerator is not None and denominator is not None and len(numerator) >= 2 and len(denominator) >= 2:
            return DetectionResult(
                raw,
                (
                    Pattern(
                        PatternKind.POLYNOMIAL_DIVISION,
                        (len(numerator) - 1, len(denominator) - 1),
                        f"Polynomial division: ({division.group('num').strip()}) ÷ ({division.group('den').strip()})",
                        (division.group("num").strip(), division.group("den").strip()),
                    ),
                ),
            )

    groups = _groups(text)
    if groups is not None and len(groups) >= 2:
        return DetectionResult(
            raw,
            (Pattern(PatternKind.FACTORED_PRODUCT, (), f"Product of factors: {text}", (text,)),),
        )

    try:
        polynomial = parse_integer_polynomial(text)
    except _TooHigh:
        return _unsupported(
            raw, f"Polynomial degree above {MAX_POLYNOMIAL_DEGREE} is not supported by the Auto Solver."
        )
    if polynomial is not None:
        if len(polynomial) < 3:
            return _unsupported(
                raw,
                "A polynomial of degree below 2 is not offered to any sutra here "
                "(this algebraic input does not match).",
            )
        return DetectionResult(
            raw,
            (
                Pattern(
                    PatternKind.POLYNOMIAL_EXPRESSION,
                    polynomial,
                    f"Degree-{len(polynomial) - 1} polynomial: {polynomial_display(polynomial)}",
                    (text,),
                ),
            ),
        )
    return _unsupported(raw, _generic_message())


def detect_algebraic(raw: str) -> DetectionResult:
    """Recognise algebraic shapes; `raw` is known to contain letters."""
    text = prepare(raw)
    letters = set(re.findall(r"[a-z]", re.sub(r"\bdivided\s+by\b|\band\b", "", text)))
    if not letters <= _ALLOWED_LETTERS:
        return _unsupported(
            raw,
            "Only the variables x and y are recognised, so this algebraic input "
            "cannot be read (words and other letters are not supported).",
        )
    if not _balanced(text):
        return _unsupported(raw, "The parentheses are unbalanced (this algebraic input cannot be read).")

    if "y" in letters:
        system = _detect_system(raw, text)
        if system is not None:
            return system
        if text.count("=") == 1:
            return _unsupported(
                raw,
                "A single equation in x and y has no unique solution; give two linear "
                "equations (this algebraic input does not match).",
            )
        return _unsupported(raw, _generic_message())

    separated = _detect_system(raw, text)
    if separated is not None:
        return separated

    equals = text.count("=")
    if equals == 1:
        return _detect_equation(raw, text)
    if equals == 0:
        return _detect_without_equals(raw, text)
    return _unsupported(
        raw, "More than one equals sign was found (this algebraic input does not match)."
    )
