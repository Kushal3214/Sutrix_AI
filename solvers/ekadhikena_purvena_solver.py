"""Deterministic squaring of numbers ending in 5 using Ekadhikena Purvena."""

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class ApplicabilityError(SolverError):
    """Raised when an input does not meet the implemented sutra conditions."""


class EkadhikenaPurvenaSolver:
    """Solve the supported ending-in-5 squaring procedure."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "squaring":
            raise SolverError(
                "EkadhikenaPurvenaSolver requires a squaring interpretation"
            )

    def solve(self, operand_a: int, operand_b: int | None = None) -> Solution:
        """Calculate n squared as a(a + 1) followed by 25."""
        self._validate_operand(operand_a, "operand_a")
        if operand_b is not None:
            self._validate_operand(operand_b, "operand_b")
            if operand_b != operand_a:
                raise ApplicabilityError(
                    "Ekadhikena Purvena applies only when the operation is squaring; "
                    f"received {operand_a} and {operand_b}."
                )
        if operand_a % 10 != 5:
            raise ApplicabilityError(
                "Ekadhikena Purvena applies only to squaring numbers ending in digit 5; "
                f"{operand_a} is not applicable."
            )

        previous_part = (operand_a - 5) // 10
        one_more = previous_part + 1
        leading_part = previous_part * one_more
        result = leading_part * 100 + 25
        steps = self._build_steps(
            operand_a, previous_part, one_more, leading_part, result
        )
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="squaring",
            operand_a=operand_a,
            operand_b=operand_a,
            base=10,
            deviation_a=0,
            deviation_b=0,
            case="ending_in_5_square",
            left_component=leading_part,
            right_component=25,
            right_component_display="25",
            normalization={"appended_value": 25, "previous_part": previous_part},
            result=result,
            steps=steps,
            verification=Verification(False, "", 0),
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError(
                f"Ekadhikena Purvena result failed independent verification: {result}"
            )
        return Solution(**{**solution.__dict__, "verification": verification})

    def verify(self, solution: Solution) -> Verification:
        """Verify the result with ordinary multiplication."""
        expected = solution.operand_a * solution.operand_a
        return Verification(
            verified=solution.result == expected,
            verification_expression=f"{solution.operand_a} x {solution.operand_a}",
            verification_result=expected,
        )

    @staticmethod
    def _validate_operand(value: int, name: str) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidOperandError(f"{name} must be an integer")
        if value < 0:
            raise InvalidOperandError(f"{name} must be non-negative")

    @staticmethod
    def _build_steps(
        operand: int,
        previous_part: int,
        one_more: int,
        leading_part: int,
        result: int,
    ) -> tuple[CalculationStep, ...]:
        return (
            CalculationStep(1, "Identify input", "input", f"n = {operand}", str(operand), operand, {}),
            CalculationStep(2, "Extract previous part", "previous_part", f"a = ({operand} - 5) / 10 = {previous_part}", str(previous_part), previous_part, {"input": operand}),
            CalculationStep(3, "Calculate one more", "one_more", f"{previous_part} + 1 = {one_more}", str(one_more), one_more, {"previous_part": previous_part}),
            CalculationStep(4, "Multiply the two parts", "multiplication", f"{previous_part} x {one_more} = {leading_part}", str(leading_part), leading_part, {"previous_part": previous_part, "one_more": one_more}),
            CalculationStep(5, "Append 25", "append_25", f"{leading_part} followed by 25 = {result}", str(result), result, {"leading_part": leading_part, "appended_value": 25}),
            CalculationStep(6, "Final result", "result", f"{operand}² = {result}", str(result), result, {}),
            CalculationStep(7, "Independent verification", "verification", f"{operand} x {operand} = {result}", "verified", result, {}),
        )