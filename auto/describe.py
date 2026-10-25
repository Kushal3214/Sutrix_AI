"""Syntax-level description of a detected pattern (no sutra, no applicability).

Feeds the "Input Analysis" card: problem type, operands and plain facts that
follow from the text alone. Anything that depends on a sutra's conditions
(for example "close to a power of ten") is deliberately not stated here.
"""

from __future__ import annotations

from dataclasses import dataclass

from .algebra import _groups, _xy_text, polynomial_display
from .models import Pattern, PatternKind


@dataclass(frozen=True)
class PatternSummary:
    type_label: str
    rows: tuple[tuple[str, str], ...]
    facts: tuple[str, ...] = ()


def _digits(value: int) -> int:
    return len(str(abs(value)))


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" + ("" if count == 1 else "s")


def describe(pattern: Pattern) -> PatternSummary:
    kind, ops = pattern.kind, pattern.operands

    if kind is PatternKind.MULTIPLICATION:
        a, b = ops
        facts = [f"Digit counts: {_digits(a)} and {_digits(b)}"]
        if a == b:
            facts.append("Both operands are equal (a square form)")
        if a < 0 or b < 0:
            facts.append("At least one operand is negative")
        if any(v > 0 and set(str(v)) == {"9"} for v in (a, b)):
            facts.append("One operand consists only of the digit 9")
        return PatternSummary(
            "Multiplication (two integers)",
            (("Number 1", str(a)), ("Number 2", str(b)), ("Operation", "Multiplication")),
            tuple(facts),
        )

    if kind in (PatternKind.SQUARE, PatternKind.CUBE):
        n = ops[0]
        name = "Square" if kind is PatternKind.SQUARE else "Cube"
        facts = [f"Digit count: {_digits(n)}"]
        if n > 0 and n % 10 == 5:
            facts.append("The number ends in the digit 5")
        if n < 0:
            facts.append("The number is negative")
        return PatternSummary(
            f"{name} (one integer)", (("Number", str(n)), ("Operation", name)), tuple(facts)
        )

    if kind is PatternKind.DIVISION:
        a, b = ops
        facts = [f"Divisor has {_plural(_digits(b), 'digit')}"]
        if b != 0:
            facts.append(f"Leading digit of the divisor: {str(abs(b))[0]}")
        else:
            facts.append("The divisor is zero")
        return PatternSummary(
            "Division (two integers)",
            (("Dividend", str(a)), ("Divisor", str(b)), ("Operation", "Division with remainder")),
            tuple(facts),
        )

    if kind is PatternKind.UNIT_FRACTION:
        d = ops[0]
        facts = [
            "The denominator is divisible by 2 or 5"
            if d % 2 == 0 or d % 5 == 0
            else "The denominator has no factor 2 or 5"
        ]
        return PatternSummary(
            f"Unit fraction 1/{d}",
            (("Denominator", str(d)), ("Operation", "Recurring decimal of 1/D")),
            tuple(facts),
        )

    if kind is PatternKind.LINEAR_FACTOR_EQUATION:
        a, p, b, q = ops
        facts = [
            "The constants p and q are equal" if p == q else "The constants p and q differ",
            "The outer coefficients A and B are equal" if a == b else "The outer coefficients A and B differ",
        ]
        return PatternSummary(
            "Linear equation A(x + p) = B(x + q)",
            (("A", str(a)), ("p", str(p)), ("B", str(b)), ("q", str(q))),
            tuple(facts),
        )

    if kind is PatternKind.LINEAR_SYSTEM:
        a, b, c, d, e, f = ops
        return PatternSummary(
            "System of two linear equations in x and y",
            (("Equation 1", _xy_text(a, b, c)), ("Equation 2", _xy_text(d, e, f))),
            (f"Coefficient pairs: ({a}, {b}) and ({d}, {e})",),
        )

    if kind in (PatternKind.POLYNOMIAL_EQUATION, PatternKind.POLYNOMIAL_EXPRESSION):
        degree = len(ops) - 1
        shown = polynomial_display(ops)
        is_equation = kind is PatternKind.POLYNOMIAL_EQUATION
        facts = [
            "Monic (leading coefficient 1)" if ops[-1] == 1 else f"Leading coefficient {ops[-1]}",
            f"Coefficient sum P(1) = {sum(ops)}",
        ]
        return PatternSummary(
            f"Degree-{degree} polynomial {'equation' if is_equation else 'expression'}",
            (
                ("Polynomial", shown + (" = 0" if is_equation else "")),
                ("Degree", str(degree)),
                ("Leading coefficient", str(ops[-1])),
            ),
            tuple(facts),
        )

    if kind is PatternKind.FACTORED_PRODUCT:
        count = len(_groups(pattern.texts[0]) or [])
        return PatternSummary(
            "Product of factors",
            (("Expression", pattern.texts[0]), ("Number of factors", str(count))),
            (f"{_plural(count, 'parenthesised factor')} supplied",),
        )

    if kind is PatternKind.FACTORIZATION_CLAIM:
        factors, expanded = pattern.texts
        return PatternSummary(
            "Factorization claim",
            (("Factors", factors), ("Expanded polynomial", expanded), ("Degree", str(len(ops) - 1))),
            ("The claim is checked, not assumed",),
        )

    if kind is PatternKind.POLYNOMIAL_DIVISION:
        polynomial, divisor = pattern.texts
        return PatternSummary(
            "Polynomial divided by a known factor",
            (("Polynomial", polynomial), ("Divisor", divisor)),
            (f"Degrees: {ops[0]} and {ops[1]}",),
        )

    if kind is PatternKind.FOURTH_POWER_EQUATION:
        return PatternSummary(
            "Equation with two fourth powers", (("Equation", pattern.texts[0]),), ()
        )

    if kind is PatternKind.RECIPROCAL_EQUATION:
        return PatternSummary(
            "Equation of reciprocal products", (("Equation", pattern.texts[0]),), ()
        )

    return PatternSummary(pattern.description, (), ())
