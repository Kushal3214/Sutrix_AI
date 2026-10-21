"""Deterministic Nikhilam multiplication using source-supported bases."""

from typing import Any, Mapping

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation


class SolverError(Exception):
    """Base error for Nikhilam solver failures."""


class InvalidOperandError(SolverError):
    """Raised when an operand is not a supported non-negative integer."""


class UnsupportedBaseError(SolverError):
    """Raised when no source-supported base can represent the operands."""


class NormalizationError(SolverError):
    """Raised when a component cannot be normalized for the selected base."""


class VerificationError(SolverError):
    """Raised when a calculated solution does not verify independently."""


class NikhilamSolver:
    """Solve multiplication through the decoded Nikhilam interpretation."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "multiplication":
            raise SolverError(
                "NikhilamSolver requires a multiplication interpretation"
            )

    def solve(self, operand_a: int, operand_b: int) -> Solution:
        """Calculate a product using deviations, normalization, and composition."""
        self._validate_operand(operand_a, "operand_a")
        self._validate_operand(operand_b, "operand_b")
        base = self._select_base(operand_a, operand_b)
        deviation_a = operand_a - base
        deviation_b = operand_b - base
        case = self._classify_case(deviation_a, deviation_b)
        left_raw = operand_a + deviation_b
        right_raw = deviation_a * deviation_b
        width = len(str(base)) - 1
        if width <= 0:
            raise NormalizationError(f"Base has no right-component width: {base}")

        carry, normalized_right = divmod(right_raw, base)
        normalized_left = left_raw + carry
        right_display = f"{normalized_right:0{width}d}"
        result = normalized_left * base + normalized_right
        normalization = {
            "base": base,
            "right_width": width,
            "raw_right_component": right_raw,
            "carry_or_borrow": carry,
            "normalized_left_component": normalized_left,
            "normalized_right_component": normalized_right,
            "right_component_display": right_display,
            "padding_applied": len(str(normalized_right)) < width,
        }
        steps = self._build_steps(
            operand_a,
            operand_b,
            base,
            deviation_a,
            deviation_b,
            left_raw,
            right_raw,
            normalized_left,
            normalized_right,
            right_display,
            result,
            normalization,
        )
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="multiplication",
            operand_a=operand_a,
            operand_b=operand_b,
            base=base,
            deviation_a=deviation_a,
            deviation_b=deviation_b,
            case=case,
            left_component=normalized_left,
            right_component=normalized_right,
            right_component_display=right_display,
            normalization=normalization,
            result=result,
            steps=steps,
            verification=Verification(False, "", 0),
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError(
                f"Nikhilam result failed independent verification: {solution.result}"
            )
        return Solution(
            **{
                **solution.__dict__,
                "verification": verification,
            }
        )

    def verify(self, solution: Solution) -> Verification:
        """Verify a completed Nikhilam result using ordinary multiplication only."""
        expected = solution.operand_a * solution.operand_b
        expression = f"{solution.operand_a} x {solution.operand_b}"
        return Verification(
            verified=solution.result == expected,
            verification_expression=expression,
            verification_result=expected,
        )

    @staticmethod
    def _validate_operand(value: int, name: str) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidOperandError(f"{name} must be an integer")
        if value < 0:
            raise InvalidOperandError(f"{name} must be non-negative")

    def _select_base(self, operand_a: int, operand_b: int) -> int:
        return self.select_base_for_operands(operand_a, operand_b)

    @staticmethod
    def select_base_for_operands(operand_a: int, operand_b: int) -> int:
        """Select among practical powers of ten up to the operands' digit scale."""
        largest_operand = max(operand_a, operand_b)
        digit_count = len(str(largest_operand))
        power_of_ten_bases = tuple(10**power for power in range(1, digit_count + 1))
        candidates = [
            base
            for base in power_of_ten_bases
            if largest_operand <= (base * 10) - 1
        ]
        if not candidates:
            raise UnsupportedBaseError(
                f"No supported base can represent operands {operand_a} and {operand_b}"
            )
        return min(
            candidates,
            key=lambda base: (max(abs(operand_a - base), abs(operand_b - base)), base),
        )

    @staticmethod
    def _classify_case(deviation_a: int, deviation_b: int) -> str:
        if deviation_a == 0 or deviation_b == 0:
            return "zero_deviation"
        if deviation_a < 0 and deviation_b < 0:
            return "both_below_base"
        if deviation_a > 0 and deviation_b > 0:
            return "both_above_base"
        if (deviation_a > 0 and deviation_b < 0) or (
            deviation_a < 0 and deviation_b > 0
        ):
            return "mixed"
        raise NormalizationError("Unexpected deviation sign case")

    @staticmethod
    def _build_steps(
        operand_a: int,
        operand_b: int,
        base: int,
        deviation_a: int,
        deviation_b: int,
        left_raw: int,
        right_raw: int,
        normalized_left: int,
        normalized_right: int,
        right_display: str,
        result: int,
        normalization: Mapping[str, Any],
    ) -> tuple[CalculationStep, ...]:
        return (
            CalculationStep(
                1,
                "Select base",
                "base_selection",
                f"base = {base}; right-component width = {normalization['right_width']} digits",
                f"Select base {base} ({normalization['right_width']}-digit right portion)",
                base,
                {
                    "source": "dynamic_power_of_ten_selection",
                    "right_component_width": normalization["right_width"],
                },
            ),
            CalculationStep(
                2,
                "Calculate deviations",
                "subtraction",
                f"{operand_a} - {base} = {deviation_a}; {operand_b} - {base} = {deviation_b}",
                f"{deviation_a}, {deviation_b}",
                (deviation_a, deviation_b),
                {"deviation_a": deviation_a, "deviation_b": deviation_b},
            ),
            CalculationStep(
                3,
                "Calculate cross component",
                "cross_adjustment",
                f"{operand_a} + ({deviation_b}) = {left_raw}",
                str(left_raw),
                left_raw,
                {"operand": operand_a, "other_deviation": deviation_b},
            ),
            CalculationStep(
                4,
                "Calculate deviation product",
                "deviation_product",
                f"({deviation_a}) x ({deviation_b}) = {right_raw}",
                str(right_raw),
                right_raw,
                {},
            ),
            CalculationStep(
                5,
                "Normalize right component",
                "normalization",
                f"{right_raw} -> {normalized_right} with carry/borrow {normalization['carry_or_borrow']}",
                right_display,
                normalized_right,
                normalization,
            ),
            CalculationStep(
                6,
                "Combine components",
                "composition",
                f"{normalized_left} | {right_display}",
                f"{normalized_left} | {right_display}",
                result,
                {"left_component": normalized_left, "right_component": normalized_right},
            ),
            CalculationStep(
                7,
                "Final result",
                "result",
                f"{normalized_left} * {base} + {normalized_right} = {result}",
                str(result),
                result,
                {},
            ),
            CalculationStep(
                8,
                "Independent verification",
                "verification",
                f"{operand_a} x {operand_b} = {result}",
                "verified",
                result,
                {},
            ),
        )