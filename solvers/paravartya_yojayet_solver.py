"""Deterministic numerical division using transposed divisor coefficients."""

from typing import Any

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class UnsupportedDivisionError(SolverError):
    """Raised when the initial Paravartya divisor form is unsupported."""


class ParavartyaYojayetSolver:
    """Solve supported integer divisions using transposed synthetic division."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "division":
            raise SolverError("ParavartyaYojayetSolver requires a division interpretation")

    def solve(self, dividend: int, divisor: int) -> Solution:
        self._validate_operand(dividend, "dividend")
        self._validate_operand(divisor, "divisor")
        divisor_digits = tuple(int(digit) for digit in str(divisor))
        if divisor < 10 or divisor_digits[0] != 1:
            raise UnsupportedDivisionError(
                "Paravartya Yojayet currently supports divisors with leading digit 1"
            )
        divisor_degree = len(divisor_digits) - 1
        coefficients = tuple(-digit for digit in divisor_digits[1:])
        dividend_digits = tuple(int(digit) for digit in str(dividend))
        if len(dividend_digits) <= divisor_degree:
            raw_quotient = []
            remainder_digits = dividend_digits
            calculations = []
            intermediates = []
        else:
            raw_quotient = [dividend_digits[0]]
            calculations = [{"position": 0, "input_digit": dividend_digits[0], "quotient_coefficient": raw_quotient[0], "terms": ()}]
            intermediates = [raw_quotient[0]]
            for position in range(1, len(dividend_digits) - divisor_degree):
                input_digit = dividend_digits[position]
                terms = tuple(raw_quotient[position - offset] * coefficients[offset - 1] for offset in range(1, min(position, divisor_degree) + 1))
                value = input_digit + sum(terms)
                raw_quotient.append(value)
                intermediates.append(value)
                calculations.append({"position": position, "input_digit": input_digit, "quotient_coefficient": value, "terms": terms})
            product_digits = []
            divisor_digits = tuple(int(digit) for digit in str(divisor))
            for position in range(len(dividend_digits)):
                product_digits.append(
                    sum(
                        raw_quotient[quotient_index] * divisor_digits[position - quotient_index]
                        for quotient_index in range(len(raw_quotient))
                        if 0 <= position - quotient_index < len(divisor_digits)
                    )
                )
            remainder_digits = [
                dividend_digits[position] - product_digits[position]
                for position in range(len(raw_quotient), len(dividend_digits))
            ]
        quotient, quotient_corrections = self._normalize_quotient(raw_quotient)
        remainder = 0
        for digit in remainder_digits:
            remainder = remainder * 10 + digit
        corrections = list(quotient_corrections)
        while remainder < 0:
            quotient -= 1
            remainder += divisor
            corrections.append({"type": "borrow", "quotient": quotient, "remainder": remainder})
        while remainder >= divisor:
            quotient += 1
            remainder -= divisor
            corrections.append({"type": "carry", "quotient": quotient, "remainder": remainder})
        result = quotient
        steps = self._build_steps(dividend, divisor, coefficients, calculations, intermediates, remainder, corrections, quotient)
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="division",
            operand_a=dividend,
            operand_b=divisor,
            base=10,
            deviation_a=0,
            deviation_b=0,
            case="paravartya_division",
            left_component=quotient,
            right_component=remainder,
            right_component_display=str(remainder),
            normalization={},
            result=result,
            steps=steps,
            verification=Verification(False, "", 0),
            quotient=quotient,
            remainder=remainder,
            transformed_divisor_coefficients=coefficients,
            successive_quotient_calculations=tuple(calculations),
            intermediate_values=tuple(intermediates),
            corrections=tuple(corrections),
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError("Paravartya result failed independent verification")
        return Solution(**{**solution.__dict__, "verification": verification})

    def verify(self, solution: Solution) -> Verification:
        expected_quotient, expected_remainder = divmod(solution.operand_a, solution.operand_b)
        verified = solution.quotient == expected_quotient and solution.remainder == expected_remainder
        return Verification(
            verified=verified,
            verification_expression=f"{solution.operand_a} = {solution.operand_b} x {solution.quotient} + {solution.remainder}",
            verification_result=solution.operand_b * solution.quotient + solution.remainder,
        )

    @staticmethod
    def _normalize_quotient(raw_quotient: list[int]) -> tuple[int, list[dict[str, Any]]]:
        digits = list(raw_quotient)
        corrections = []
        for index in range(len(digits) - 1, 0, -1):
            carry, digits[index] = divmod(digits[index], 10)
            digits[index - 1] += carry
        while digits and digits[0] < 0:
            digits.insert(0, 0)
        quotient = 0
        for digit in digits:
            quotient = quotient * 10 + digit
        corrections.append({"type": "quotient_normalization", "raw_coefficients": tuple(raw_quotient), "normalized_quotient": quotient})
        return quotient, corrections

    @staticmethod
    def _validate_operand(value: int, name: str) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidOperandError(f"{name} must be an integer")
        if value < 0:
            raise InvalidOperandError(f"{name} must be non-negative")

    @staticmethod
    def _build_steps(dividend: int, divisor: int, coefficients: tuple[int, ...], calculations: list[dict[str, Any]], intermediates: list[int], remainder: int, corrections: list[dict[str, Any]], quotient: int) -> tuple[CalculationStep, ...]:
        return (
            CalculationStep(1, "Identify the divisor", "identify_divisor", f"divisor = {divisor}", str(divisor), divisor, {"dividend": dividend}),
            CalculationStep(2, "Transpose divisor components", "transpose_coefficients", f"{divisor} -> {coefficients}", str(coefficients), coefficients, {"transformed_coefficients": coefficients}),
            CalculationStep(3, "Calculate successive quotient terms", "successive_quotients", str(calculations), str(tuple(intermediates)), tuple(intermediates), {"calculations": calculations}),
            CalculationStep(4, "Calculate and correct the remainder", "remainder_correction", f"remainder = {remainder}", str(remainder), remainder, {"corrections": corrections}),
            CalculationStep(5, "Final quotient and remainder", "division_result", f"{dividend} / {divisor} = quotient {quotient}, remainder {remainder}", f"Q = {quotient}, R = {remainder}", (quotient, remainder), {"quotient": quotient, "remainder": remainder}),
            CalculationStep(6, "Independent verification", "verification", f"{dividend} = {divisor} x {quotient} + {remainder}", "verified", quotient, {}),
        )
