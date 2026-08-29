"""Deterministic decimal multiplication using vertical and cross-wise products."""

from typing import Any

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class UrdhvaTiryagbhyamSolver:
    """Solve non-negative integer multiplication by digit-position convolution."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "multiplication":
            raise SolverError(
                "UrdhvaTiryagbhyamSolver requires a multiplication interpretation"
            )

    def solve(self, operand_a: int, operand_b: int) -> Solution:
        """Calculate a product and retain every positional contribution and carry."""
        self._validate_operand(operand_a, "operand_a")
        self._validate_operand(operand_b, "operand_b")
        width = max(len(str(operand_a)), len(str(operand_b)))
        aligned_a = f"{operand_a:0{width}d}"
        aligned_b = f"{operand_b:0{width}d}"
        digits_a = tuple(int(digit) for digit in reversed(aligned_a))
        digits_b = tuple(int(digit) for digit in reversed(aligned_b))

        positional_products = []
        raw_sums = []
        for position in range((width * 2) - 1):
            terms = []
            for index_a, digit_a in enumerate(digits_a):
                index_b = position - index_a
                if 0 <= index_b < width:
                    digit_b = digits_b[index_b]
                    terms.append(
                        {
                            "position": position,
                            "kind": "vertical" if index_a == index_b else "cross-wise",
                            "left_index": width - 1 - index_a,
                            "right_index": width - 1 - index_b,
                            "left_digit": digit_a,
                            "right_digit": digit_b,
                            "product": digit_a * digit_b,
                        }
                    )
            positional_products.append(tuple(terms))
            raw_sums.append(sum(term["product"] for term in terms))

        output_digits = []
        carries = []
        positional_sums = []
        carry = 0
        for raw_sum in raw_sums:
            positional_sum = raw_sum + carry
            positional_sums.append(positional_sum)
            output_digits.append(positional_sum % 10)
            carry = positional_sum // 10
            carries.append(carry)
        while carry:
            positional_sums.append(carry)
            output_digits.append(carry % 10)
            carry //= 10
            carries.append(carry)

        result = sum(digit * (10**position) for position, digit in enumerate(output_digits))
        steps = self._build_steps(
            operand_a,
            operand_b,
            aligned_a,
            aligned_b,
            positional_products,
            raw_sums,
            positional_sums,
            carries,
            output_digits,
            result,
        )
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="multiplication",
            operand_a=operand_a,
            operand_b=operand_b,
            base=10,
            deviation_a=0,
            deviation_b=0,
            case="vertical_crosswise",
            left_component=0,
            right_component=0,
            right_component_display="",
            normalization={},
            result=result,
            steps=steps,
            verification=Verification(False, "", 0),
            aligned_operands=(aligned_a, aligned_b),
            positional_products=tuple(
                {"position": position, "terms": terms}
                for position, terms in enumerate(positional_products)
            ),
            positional_sums=tuple(positional_sums),
            carries=tuple(carries),
            output_digits=tuple(output_digits),
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError(
                f"Urdhva-Tiryagbhyam result failed independent verification: {result}"
            )
        return Solution(**{**solution.__dict__, "verification": verification})

    def verify(self, solution: Solution) -> Verification:
        """Verify the algorithm result using ordinary multiplication only."""
        expected = solution.operand_a * solution.operand_b
        return Verification(
            verified=solution.result == expected,
            verification_expression=f"{solution.operand_a} x {solution.operand_b}",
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
        operand_a: int,
        operand_b: int,
        aligned_a: str,
        aligned_b: str,
        products: list[tuple[dict[str, Any], ...]],
        raw_sums: list[int],
        positional_sums: list[int],
        carries: list[int],
        output_digits: list[int],
        result: int,
    ) -> tuple[CalculationStep, ...]:
        return (
            CalculationStep(1, "Align the numbers", "alignment", f"{aligned_a} x {aligned_b}", f"{aligned_a} x {aligned_b}", (aligned_a, aligned_b), {"original_operands": (operand_a, operand_b)}),
            CalculationStep(2, "Vertical and cross-wise products", "vertical_crosswise", "digit products by output position", str(products), products, {"products": products}),
            CalculationStep(3, "Sum positional contributions", "positional_sums", str(raw_sums), str(tuple(raw_sums)), tuple(raw_sums), {"raw_sums": raw_sums}),
            CalculationStep(4, "Propagate carries", "carry_propagation", str(positional_sums), str(tuple(carries)), tuple(carries), {"positional_sums": positional_sums, "carries": carries}),
            CalculationStep(5, "Combine the digits", "digit_composition", str(tuple(reversed(output_digits))), str(result), result, {"output_digits_least_significant_first": output_digits}),
            CalculationStep(6, "Final result", "result", f"{operand_a} x {operand_b} = {result}", str(result), result, {}),
            CalculationStep(7, "Independent verification", "verification", f"{operand_a} x {operand_b} = {result}", "verified", result, {}),
        )
