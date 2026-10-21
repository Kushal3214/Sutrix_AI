"""Apply S14 Ekanyunena Purvena to multiplication by an all-9 multiplier."""

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class EkanyunenaPurvenaApplicabilityError(SolverError):
    """Raised when inputs are outside the source-supported all-9 scope."""


class EkanyunenaPurvenaSolver:
    """Solve multiplication by 9, 99, 999, and related all-9 multipliers."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "all_nines_multiplication":
            raise SolverError(
                "EkanyunenaPurvenaSolver requires an all_nines_multiplication interpretation"
            )

    def solve(self, multiplicand: int, multiplier: int) -> Solution:
        self._validate_multiplicand(multiplicand)
        self._validate_multiplier(multiplier)
        width = len(str(multiplier))
        multiplicand_text = str(multiplicand)
        if len(multiplicand_text) == width:
            case = "same_digit_count"
            padded = multiplicand_text
            left = multiplicand - 1
            right = multiplier - left
            result = left * (10**width) + right
            steps = self._same_or_shorter_steps(
                multiplicand, multiplier, width, case, padded, left, right, result
            )
            normalization = {
                "case": "Case 1", "padded_multiplicand": padded,
                "left_portion": left, "right_portion": right,
            }
        elif len(multiplicand_text) < width:
            case = "shorter_multiplicand"
            padded = multiplicand_text.zfill(width)
            padded_value = int(padded)
            left = padded_value - 1
            right = multiplier - left
            result = left * (10**width) + right
            steps = self._same_or_shorter_steps(
                multiplicand, multiplier, width, case, padded, left, right, result
            )
            normalization = {
                "case": "Case 2", "padded_multiplicand": padded,
                "left_portion": left, "right_portion": right,
            }
        else:
            case = "longer_multiplicand"
            base = 10**width
            excess_width = len(multiplicand_text) - width
            excess_text = multiplicand_text[:excess_width]
            right_source_text = multiplicand_text[excess_width:]
            excess = int(excess_text)
            right_source = int(right_source_text)
            ekanyuna = right_source - 1
            left = ekanyuna - excess
            right = multiplier - right_source
            # This is the minimal positional reconstruction of the source's
            # split intermediates: E*B² + (R-1-E)*B + complement(R) + 1.
            result = excess * base * base + left * base + right + 1
            steps = self._longer_steps(
                multiplicand, multiplier, width, excess_text, right_source_text,
                excess, right_source, ekanyuna, left, right, result,
            )
            normalization = {
                "case": "Case 3", "excess_part": excess_text,
                "right_source": right_source_text, "ekanyuna": ekanyuna,
                "left_portion": left, "right_portion": right,
                "assembly": "excess*B² + left*B + right + 1",
            }

        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="multiplication",
            operand_a=multiplicand,
            operand_b=multiplier,
            base=10**width,
            deviation_a=0,
            deviation_b=0,
            case=case,
            left_component=left,
            right_component=right,
            right_component_display=f"{right:0{width}d}",
            normalization=normalization,
            result=result,
            steps=steps,
            verification=Verification(False, "", 0),
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError("S14 Ekanyunena Purvena result failed independent verification")
        return Solution(**{**solution.__dict__, "verification": verification})

    @staticmethod
    def verify(solution: Solution) -> Verification:
        expected = solution.operand_a * solution.operand_b
        return Verification(
            verified=solution.result == expected,
            verification_expression=f"{solution.operand_a} x {solution.operand_b}",
            verification_result=expected,
        )

    @staticmethod
    def _validate_multiplicand(value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidOperandError("S14 multiplicand must be a positive integer")
        if value <= 0:
            raise EkanyunenaPurvenaApplicabilityError(
                "S14 applies only to positive integer multiplicands"
            )

    @staticmethod
    def _validate_multiplier(value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidOperandError("S14 multiplier must be an integer")
        if value <= 0 or any(digit != "9" for digit in str(value)):
            raise EkanyunenaPurvenaApplicabilityError(
                "S14 applies only when the multiplier is a positive integer consisting entirely of digit 9"
            )

    @staticmethod
    def _same_or_shorter_steps(
        multiplicand: int, multiplier: int, width: int, case: str, padded: str,
        left: int, right: int, result: int,
    ) -> tuple[CalculationStep, ...]:
        case_label = "Case 1" if case == "same_digit_count" else "Case 2"
        steps = [
            CalculationStep(1, "Identify multiplication", "s14_input", f"{multiplicand} x {multiplier}", f"{multiplicand} x {multiplier}", (multiplicand, multiplier), {}),
            CalculationStep(2, "Count multiplier nines", "s14_multiplier_width", f"multiplier = {'9' * width}; n = {width}", str(width), width, {}),
            CalculationStep(3, "Select case", "s14_select_case", f"{case_label}: multiplicand has {'the same' if case == 'same_digit_count' else 'fewer'} digits", case_label, case_label, {}),
        ]
        if case == "shorter_multiplicand":
            steps.append(CalculationStep(4, "Pad multiplicand", "s14_padding", f"{multiplicand} -> {padded}", padded, padded, {"width": width}))
        number = len(steps) + 1
        steps.extend((
            CalculationStep(number, "Apply Ekanyuna", "s14_ekanyuna", f"{padded} - 1 = {left:0{width}d}", f"{left:0{width}d}", left, {}),
            CalculationStep(number + 1, "Take 9's complement", "s14_complement", f"9's complement of {left:0{width}d} = {right:0{width}d}", f"{right:0{width}d}", right, {"width": width}),
            CalculationStep(number + 2, "Assemble result", "s14_assemble", f"{left:0{width}d} | {right:0{width}d} = {result}", str(result), result, {}),
            CalculationStep(number + 3, "Independent verification", "s14_verification", f"{multiplicand} x {multiplier} = {result}", "verified", result, {}),
        ))
        return tuple(steps)

    @staticmethod
    def _longer_steps(
        multiplicand: int, multiplier: int, width: int, excess_text: str,
        right_source_text: str, excess: int, right_source: int, ekanyuna: int,
        left: int, right: int, result: int,
    ) -> tuple[CalculationStep, ...]:
        base = 10**width
        return (
            CalculationStep(1, "Identify multiplication", "s14_input", f"{multiplicand} x {multiplier}", f"{multiplicand} x {multiplier}", (multiplicand, multiplier), {}),
            CalculationStep(2, "Count multiplier nines", "s14_multiplier_width", f"multiplier = {'9' * width}; n = {width}", str(width), width, {}),
            CalculationStep(3, "Select case", "s14_select_case", "Case 3: multiplicand has more digits than multiplier", "Case 3", "Case 3", {}),
            CalculationStep(4, "Split multiplicand", "s14_split", f"{multiplicand} = {excess_text} | {right_source_text}", f"excess = {excess_text}; right source = {right_source_text}", (excess, right_source), {"width": width}),
            CalculationStep(5, "Apply Ekanyuna", "s14_ekanyuna", f"{right_source_text} - 1 = {ekanyuna}", str(ekanyuna), ekanyuna, {}),
            CalculationStep(6, "Calculate left portion", "s14_left_portion", f"{ekanyuna} - {excess} = {left}", str(left), left, {}),
            CalculationStep(7, "Take 9's complement", "s14_complement", f"9's complement of {right_source_text} = {right:0{width}d}", f"{right:0{width}d}", right, {"width": width}),
            CalculationStep(8, "Assemble result", "s14_assemble", f"{excess} x {base}² + ({left}) x {base} + {right:0{width}d} + 1 = {result}", str(result), result, {"assembly_status": "minimal_implementation_reconstruction"}),
            CalculationStep(9, "Independent verification", "s14_verification", f"{multiplicand} x {multiplier} = {result}", "verified", result, {}),
        )
