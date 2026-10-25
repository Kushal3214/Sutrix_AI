"""Stage 2: per-sutra applicability assessment.

Each adapter answers one question for one detected pattern: *may this sutra
be applied to these exact inputs?* A sutra is marked applicable only when
both of the following hold:

1. the project's existing applicability check (`check_sutra_applicability`,
   injected through the context) accepts the inputs, and
2. the existing solver accepts the inputs and verifies its own result.

Solver requirements are not duplicated here: the solver itself is called
(a dry run) and its own `SolverError` is reported verbatim when it refuses.

Adapters never apply a rule of their own except the explicit *auto-page
limits* below, which are reported separately from sutra applicability.
"""

from __future__ import annotations

from typing import Any, Callable

from solvers import SolverError

from .models import (
    Assessment,
    AutoContext,
    Pattern,
    PatternKind,
    SolverRequest,
    Status,
)

# Auto-page safety limits. These are NOT sutra rules; the manual Solver has
# no such limits. They keep free-text input responsive and readable.
MAX_INPUT_DIGITS = 40
S12_MAX_DENOMINATOR = 1000


def _digits(value: int) -> int:
    return len(str(abs(value)))


def _is_all_nines(value: int) -> bool:
    return value > 0 and set(str(value)) == {"9"}


class SutraAdapter:
    """Base class: subclasses define relevance, request and rationale."""

    sutra_id = ""

    def accepts(self, pattern: Pattern) -> bool:
        raise NotImplementedError

    def request(self, pattern: Pattern) -> SolverRequest:
        raise NotImplementedError

    def check_args(self, request: SolverRequest) -> tuple[Any, ...]:
        """Arguments for the project's existing applicability check."""
        return request.args

    def limit_violation(self, pattern: Pattern) -> str | None:
        operands = [value for value in pattern.operands if isinstance(value, int)]
        if any(_digits(value) > MAX_INPUT_DIGITS for value in operands):
            return (
                f"Auto Solver limit: numbers longer than {MAX_INPUT_DIGITS} digits are "
                "not processed here (this is not a sutra rule; the manual Solver has no such limit)."
            )
        return None

    def format_violation(self, pattern: Pattern) -> str | None:
        """Supported-input-format requirement beyond the pattern itself."""
        return None

    def unverified_reason(self, solution: Any) -> str:
        return (
            "The solver result did not pass its independent verification, "
            "so it is not offered."
        )

    def why_applicable(self, request: SolverRequest, solution: Any) -> str:
        raise NotImplementedError

    def assess(self, pattern: Pattern, ctx: AutoContext) -> Assessment:
        request = self.request(pattern)

        def reject(status: Status, reason: str) -> Assessment:
            # The request is kept on rejections so the page can name the exact
            # procedure (e.g. which S16 operation) that was ruled out.
            return Assessment(self.sutra_id, pattern, status, reason, request)

        violation = self.limit_violation(pattern)
        if violation:
            return reject(Status.OUTSIDE_AUTO_LIMITS, violation)

        format_problem = self.format_violation(pattern)
        if format_problem:
            return reject(Status.NOT_APPLICABLE, format_problem)

        # The existing check may also return a "try another sutra" hint. It is
        # deliberately discarded: the Auto Solver never recommends a sutra
        # that has not itself passed assessment.
        applicable, message, _hint = ctx.check_applicability(
            self.sutra_id, *self.check_args(request)
        )
        if not applicable:
            return reject(
                Status.NOT_APPLICABLE,
                message.strip() or "The applicability conditions are not met.",
            )

        _, _, solver, _ = ctx.build_pipeline(self.sutra_id)
        try:
            solution = getattr(solver, request.method)(*request.args)
        except SolverError as error:
            return reject(
                Status.NOT_APPLICABLE,
                f"The solver's input requirements are not met: {error}",
            )
        except (ZeroDivisionError, ValueError) as error:
            # A solver choked on a number it was handed (e.g. the fraction 1/0).
            # That is invalid user input, not an Auto Solver fault.
            return reject(
                Status.NOT_APPLICABLE,
                "The solver cannot read a number in this input "
                f"(for example a fraction with denominator 0): {error}",
            )
        except Exception as error:  # noqa: BLE001 - surfaced, never recommended
            return reject(
                Status.ERROR,
                f"Unexpected solver failure ({type(error).__name__}): {error}",
            )
        if not solution.verification.verified:
            return reject(Status.NOT_APPLICABLE, self.unverified_reason(solution))
        return Assessment(
            self.sutra_id,
            pattern,
            Status.APPLICABLE,
            self.why_applicable(request, solution),
            request,
            solution,
        )


def _pair(pattern: Pattern) -> tuple[int, int] | None:
    """Operands as (a, b) for multiplication, or (n, n) for a square."""
    if pattern.kind is PatternKind.MULTIPLICATION:
        return pattern.operands[0], pattern.operands[1]
    if pattern.kind is PatternKind.SQUARE:
        return pattern.operands[0], pattern.operands[0]
    return None


def _square_form(pattern: Pattern) -> int | None:
    """n when the pattern is n² or a product n × n; otherwise None."""
    pair = _pair(pattern)
    if pair is not None and pair[0] == pair[1]:
        return pair[0]
    return None


class NikhilamAdapter(SutraAdapter):
    sutra_id = "S02"

    def accepts(self, pattern):
        return _pair(pattern) is not None

    def request(self, pattern):
        a, b = _pair(pattern)
        return SolverRequest("solve", (a, b), (a, b))

    def why_applicable(self, request, solution):
        return (
            f"Both numbers are close to the power-of-ten base {solution.base} "
            f"(deviations {solution.deviation_a:+d} and {solution.deviation_b:+d}), "
            "the situation Nikhilam is designed for."
        )


class UrdhvaAdapter(SutraAdapter):
    sutra_id = "S03"

    def accepts(self, pattern):
        return _pair(pattern) is not None

    def request(self, pattern):
        a, b = _pair(pattern)
        return SolverRequest("solve", (a, b), (a, b))

    def why_applicable(self, request, solution):
        return (
            "Ūrdhva-Tiryagbhyām has no closeness condition in this implementation: it "
            "multiplies any two non-negative integers by digit-position products. It is a "
            "general-purpose method, so it is valid here whether or not a special-case sutra fits."
        )


class EkadhikenaAdapter(SutraAdapter):
    sutra_id = "S05"

    def accepts(self, pattern):
        return _square_form(pattern) is not None

    def request(self, pattern):
        n = _square_form(pattern)
        return SolverRequest("solve", (n, n), (n, n))

    def why_applicable(self, request, solution):
        n = request.args[0]
        return f"{n} ends in the digit 5 and the operation is a square, the case Ekādhikena Pūrveṇa handles."


class EkanyunenaAdapter(SutraAdapter):
    sutra_id = "S14"

    def accepts(self, pattern):
        return _pair(pattern) is not None

    def request(self, pattern):
        a, b = _pair(pattern)
        # Orientation: the all-9 operand is the multiplier. If neither is
        # all 9s the order as typed is kept, and the check reports why it fails.
        if not _is_all_nines(b) and _is_all_nines(a):
            a, b = b, a
        return SolverRequest("solve", (a, b), (a, b))

    def why_applicable(self, request, solution):
        multiplicand, multiplier = request.args
        return (
            f"The multiplier {multiplier} consists only of the digit 9 "
            f"({len(str(multiplier))} nine{'s' if len(str(multiplier)) > 1 else ''}), "
            f"so {multiplicand} × {multiplier} can be done with Ekanyūnena Pūrveṇa."
        )


class YavadunamAdapter(SutraAdapter):
    sutra_id = "S15"

    def accepts(self, pattern):
        return pattern.kind is PatternKind.CUBE or _square_form(pattern) is not None

    def request(self, pattern):
        if pattern.kind is PatternKind.CUBE:
            n = pattern.operands[0]
            return SolverRequest("cube", (n,), (n, ""))
        n = _square_form(pattern)
        return SolverRequest("solve", (n,), (n, ""))

    def check_args(self, request):
        return (request.args[0], 0)

    def why_applicable(self, request, solution):
        n = request.args[0]
        operation = "cube" if request.method == "cube" else "square"
        side = "below" if solution.deviation_a < 0 else "above" if solution.deviation_a > 0 else "exactly at"
        distance = abs(solution.deviation_a)
        where = f"{distance} {side} the base" if distance else "exactly at the base"
        return (
            f"{n} is {where} {solution.base}; the project's Yāvadūnam rule accepts it, "
            f"so its {operation} can be built from that deviation."
        )


class ParavartyaAdapter(SutraAdapter):
    sutra_id = "S04"

    def accepts(self, pattern):
        return pattern.kind is PatternKind.DIVISION

    def request(self, pattern):
        a, b = pattern.operands
        return SolverRequest("solve", (a, b), (a, b))

    def why_applicable(self, request, solution):
        divisor = request.args[1]
        return (
            f"The divisor {divisor} has at least two digits and leading digit 1, the divisor "
            "form Parāvartya Yojayet supports in this implementation."
        )


class SesanyankenacaramenAdapter(SutraAdapter):
    sutra_id = "S12"

    def accepts(self, pattern):
        return pattern.kind is PatternKind.UNIT_FRACTION

    def request(self, pattern):
        d = pattern.operands[0]
        return SolverRequest("solve", (d,), (d, ""))

    def check_args(self, request):
        return (request.args[0], 0)

    def limit_violation(self, pattern):
        base = super().limit_violation(pattern)
        if base:
            return base
        if pattern.operands[0] > S12_MAX_DENOMINATOR:
            return (
                f"Auto Solver limit: denominators above {S12_MAX_DENOMINATOR} are not processed "
                "here, to keep the explanation readable (not a sutra rule; the manual Solver has no such cap)."
            )
        return None

    def why_applicable(self, request, solution):
        d = request.args[0]
        return (
            f"{d} is not divisible by 2 or 5, so 1/{d} is a purely recurring decimal, "
            "the case Śeṣāṇyaṅkena Carameṇa covers."
        )


ADAPTERS: tuple[SutraAdapter, ...] = (
    NikhilamAdapter(),
    UrdhvaAdapter(),
    ParavartyaAdapter(),
    EkadhikenaAdapter(),
    SesanyankenacaramenAdapter(),
    EkanyunenaAdapter(),
    YavadunamAdapter(),
)

# Order used only to sort sutras that are *each independently valid* for the
# same reading: narrow special-case sutras before general-purpose ones. It
# never makes an inapplicable sutra eligible.
SPECIFICITY_ORDER: tuple[str, ...] = (
    "S05", "S15", "S14", "S02", "S03",
    "S04", "S12",
)
