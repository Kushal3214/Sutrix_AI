"""Stage 2 (algebra): per-sutra applicability adapters for S06-S11, S13, S16, S17.

Same contract as Phase 1: a sutra is offered only if (1) the supported input
format is met, (2) the project's existing applicability check accepts the
inputs, and (3) the existing solver accepts and verifies them. The solver's
own refusal is reported verbatim.
"""

from __future__ import annotations

from solvers import parse_s11_equation, parse_s13_equation

from .adapters import SutraAdapter
from .models import Pattern, PatternKind, SolverRequest


def _fraction_text(value) -> str:
    return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"


class SunyamAdapter(SutraAdapter):
    """S06 Śūnyam Sāmyasamuccaye: A(x + p) = B(x + q)."""

    sutra_id = "S06"

    def accepts(self, pattern: Pattern) -> bool:
        return pattern.kind is PatternKind.LINEAR_FACTOR_EQUATION

    def request(self, pattern: Pattern) -> SolverRequest:
        a, p, b, q = pattern.operands
        return SolverRequest("solve", (a, p, b, q), (a, p))

    def why_applicable(self, request, solution):
        factor = solution.normalization["common_factor"]
        return (
            f"Both sides contain the identical linear factor ({factor}) with different "
            "outer coefficients, so the equation can only hold when that factor is zero."
        )


class AnurupyeAdapter(SutraAdapter):
    """S07 Ānurūpye Śūnyam Anyat: two linear equations in x and y."""

    sutra_id = "S07"

    def accepts(self, pattern: Pattern) -> bool:
        return pattern.kind is PatternKind.LINEAR_SYSTEM

    def request(self, pattern: Pattern) -> SolverRequest:
        a, b, c, d, e, f = pattern.operands
        return SolverRequest("solve", (a, b, c, d, e, f), (a, b))

    def why_applicable(self, request, solution):
        a, _b, c, d, _e, f = request.args
        return (
            f"The x-coefficients and constants are proportional ({a}·{f} = {c}·{d}), "
            "the pattern Ānurūpye Śūnyam Anyat needs, so one unknown is zero."
        )


class SankalanaAdapter(SutraAdapter):
    """S08 Saṅkalana-Vyavakalanābhyām: ax + by = c and bx + ay = d."""

    sutra_id = "S08"

    def accepts(self, pattern: Pattern) -> bool:
        return pattern.kind is PatternKind.LINEAR_SYSTEM

    def format_violation(self, pattern: Pattern) -> str | None:
        a, b, _c, d, e, f = pattern.operands
        if (d, e) != (b, a):
            return (
                "S08 needs the second equation to swap the coefficients of the first "
                f"(ax + by = c and bx + ay = d). Here the first has ({a}, {b}) and the "
                f"second has ({d}, {e})."
            )
        return None

    def request(self, pattern: Pattern) -> SolverRequest:
        a, b, c, _d, _e, f = pattern.operands
        return SolverRequest("solve", (a, b, c, f), (a, b))

    def why_applicable(self, request, solution):
        a, b, _c, _f = request.args
        return (
            f"The second equation swaps the coefficients ({b}x + {a}y), so adding and "
            "subtracting the equations gives x + y and x − y directly."
        )


_POLYNOMIAL_KINDS = (PatternKind.POLYNOMIAL_EQUATION, PatternKind.POLYNOMIAL_EXPRESSION)


def _is_cubic(pattern: Pattern) -> bool:
    return pattern.kind in _POLYNOMIAL_KINDS and len(pattern.operands) == 4


class PurnapurnabhyamAdapter(SutraAdapter):
    """S09 Pūrṇāpūrṇābhyām: monic cubic equation x^3 + Ax^2 + Bx + C = 0."""

    sutra_id = "S09"

    def accepts(self, pattern: Pattern) -> bool:
        return _is_cubic(pattern)

    def format_violation(self, pattern: Pattern) -> str | None:
        if pattern.kind is not PatternKind.POLYNOMIAL_EQUATION:
            return "S09 solves equations: write the cubic as an equation, for example x^3 - 3x^2 - x + 3 = 0."
        if pattern.operands[3] != 1:
            return (
                "S09 supports monic cubics x^3 + Ax^2 + Bx + C = 0; this cubic has "
                f"leading coefficient {pattern.operands[3]}."
            )
        return None

    def request(self, pattern: Pattern) -> SolverRequest:
        c0, c1, c2, _c3 = pattern.operands
        return SolverRequest("solve", (c2, c1, c0), (c2, c1))

    def why_applicable(self, request, solution):
        data = solution.normalization
        shift, k = data["shift"], data["k"]
        completed = (
            f"(x − {shift})^3 = 0" if k == 0 else f"(x − {shift})^3 = {k}(x − {shift})"
        )
        return (
            f"The monic cubic completes to {completed} with k = {k} a perfect square, "
            "the completion pattern Pūrṇāpūrṇābhyām supports."
        )


class CalanaAdapter(SutraAdapter):
    """S10 Calana-Kalanābhyām: a cubic with a repeated linear factor."""

    sutra_id = "S10"

    def accepts(self, pattern: Pattern) -> bool:
        return _is_cubic(pattern)

    def request(self, pattern: Pattern) -> SolverRequest:
        c0, c1, c2, c3 = pattern.operands
        return SolverRequest("solve", (c3, c2, c1, c0), (c3, c2))

    def why_applicable(self, request, solution):
        return (
            "Successive differentiation finds a root shared by the cubic and its "
            "derivative, so the cubic has a repeated linear factor."
        )


class GunitaCoefficientSumAdapter(SutraAdapter):
    """S16 Guṇitasamuccayaḥ: coefficient-sum check of a polynomial."""

    sutra_id = "S16"

    def accepts(self, pattern: Pattern) -> bool:
        return pattern.kind in _POLYNOMIAL_KINDS

    def request(self, pattern: Pattern) -> SolverRequest:
        text = pattern.texts[0]
        return SolverRequest(
            "coefficient_sum_check", (text,), (text, ""), "Coefficient-sum check"
        )

    def check_args(self, request):
        return (request.args[0], 0)

    def why_applicable(self, request, solution):
        return (
            "The coefficient sums P(1) and P(−1) can be computed for any polynomial; the "
            "check reports whether x − 1 or x + 1 is a factor. It is a general-purpose "
            "test, not a root-finder."
        )


class VyastiAdapter(SutraAdapter):
    """S11 Vyaṣṭi-Samaṣṭi: (x + m + n)^4 + (x + m - n)^4 = p."""

    sutra_id = "S11"

    def accepts(self, pattern: Pattern) -> bool:
        return pattern.kind is PatternKind.FOURTH_POWER_EQUATION

    def request(self, pattern: Pattern) -> SolverRequest:
        text = pattern.texts[0]
        return SolverRequest("solve", (text,), (text, ""))

    def check_args(self, request):
        return (request.args[0], 0)

    def why_applicable(self, request, solution):
        parsed = parse_s11_equation(request.args[0])
        return (
            "The equation has the form (x + m + n)^4 + (x + m − n)^4 = p with "
            f"m = {_fraction_text(parsed.m)} and n = {_fraction_text(parsed.n)}, so it becomes "
            "an even function after shifting by m."
        )


class SopantyaAdapter(SutraAdapter):
    """S13 Sopāntyadvayamantyam: 1/AB + 1/AC = 1/AD + 1/BC."""

    sutra_id = "S13"

    def accepts(self, pattern: Pattern) -> bool:
        return pattern.kind is PatternKind.RECIPROCAL_EQUATION

    def request(self, pattern: Pattern) -> SolverRequest:
        text = pattern.texts[0]
        return SolverRequest("solve", (text,), (text, ""))

    def check_args(self, request):
        return (request.args[0], 0)

    def why_applicable(self, request, solution):
        parsed = parse_s13_equation(request.args[0])
        return (
            "The denominators have the arrangement 1/AB + 1/AC = 1/AD + 1/BC with "
            f"A = {parsed.a.display()}, B = {parsed.b.display()}, C = {parsed.c.display()}, "
            f"D = {parsed.d.display()}, which form an arithmetic progression."
        )


def _after_prefix(text: str, prefix: str) -> str:
    return text[len(prefix):].strip() if text.startswith(prefix) else text


class GunitaVerifyAdapter(SutraAdapter):
    """S16 Guṇitasamuccayaḥ: verify a claimed factorization."""

    sutra_id = "S16"

    def accepts(self, pattern: Pattern) -> bool:
        return pattern.kind is PatternKind.FACTORIZATION_CLAIM

    def request(self, pattern: Pattern) -> SolverRequest:
        factors, polynomial = pattern.texts
        return SolverRequest(
            "verify_factorization", (factors, polynomial), (factors, ""), "Verify factorization"
        )

    def check_args(self, request):
        return (request.args[0], 0)

    def unverified_reason(self, solution):
        detail = _after_prefix(str(solution.normalization.get("answer", "")), "Not verified:")
        return f"The claimed factorization does not hold: {detail}"

    def why_applicable(self, request, solution):
        data = solution.normalization
        return (
            f"The product of the factors' coefficient sums ({data['factor_sum_expression']} = "
            f"{_fraction_text(data['factor_sum_product'])}) equals the polynomial's coefficient sum, "
            "and the exact expansion matches."
        )


class GunitaKnownFactorAdapter(SutraAdapter):
    """S16 Guṇitasamuccayaḥ: complete a monic cubic from a known linear factor."""

    sutra_id = "S16"

    def accepts(self, pattern: Pattern) -> bool:
        return pattern.kind is PatternKind.POLYNOMIAL_DIVISION

    def request(self, pattern: Pattern) -> SolverRequest:
        polynomial, factor = pattern.texts
        return SolverRequest(
            "complete_known_factor",
            (polynomial, factor),
            (polynomial, ""),
            "Complete known-factor cubic",
        )

    def check_args(self, request):
        return (request.args[0], 0)

    def unverified_reason(self, solution):
        detail = _after_prefix(str(solution.normalization.get("answer", "")), "Not verified:")
        return f"The given factor does not divide the polynomial: {detail}"

    def why_applicable(self, request, solution):
        quotient = solution.normalization["quotient_display"]
        return (
            "A monic cubic with a known monic linear factor: the quotient's coefficient sum "
            f"comes from dividing coefficient sums, giving the quotient {quotient}, and the "
            "product is checked by exact expansion."
        )


class GunakasamuccayaAdapter(SutraAdapter):
    """S17 Guṇakasamuccayaḥ: a product of explicitly supplied linear factors."""

    sutra_id = "S17"

    def accepts(self, pattern: Pattern) -> bool:
        return pattern.kind in (PatternKind.FACTORED_PRODUCT, PatternKind.FACTORIZATION_CLAIM)

    def request(self, pattern: Pattern) -> SolverRequest:
        if pattern.kind is PatternKind.FACTORIZATION_CLAIM:
            factors, polynomial = pattern.texts
            return SolverRequest("solve", (factors, polynomial), (factors, ""))
        text = pattern.texts[0]
        return SolverRequest("solve", (text, None), (text, ""))

    def check_args(self, request):
        return (request.args[0], 0)

    def unverified_reason(self, solution):
        return "The supplied expanded polynomial does not equal the product of the factors."

    def why_applicable(self, request, solution):
        if request.args[1] is None:
            return (
                "The input is a product of two or more explicitly supplied linear factors, "
                "the form Guṇakasamuccayaḥ works with."
            )
        return (
            "The input is a product of explicitly supplied linear factors, and the supplied "
            "expansion matches their product."
        )


ALGEBRA_ADAPTERS: tuple[SutraAdapter, ...] = (
    SunyamAdapter(),
    SankalanaAdapter(),
    AnurupyeAdapter(),
    PurnapurnabhyamAdapter(),
    CalanaAdapter(),
    VyastiAdapter(),
    SopantyaAdapter(),
    GunitaCoefficientSumAdapter(),
    GunitaVerifyAdapter(),
    GunitaKnownFactorAdapter(),
    GunakasamuccayaAdapter(),
)
