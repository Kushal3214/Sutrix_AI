"""Apply Yāvadūnam to source-grounded near-base squaring."""

from fractions import Fraction

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class YavadunamApplicabilityError(SolverError):
    """Raised when a number is outside the supported near-base scope."""


class YavadunamSolver:
    """Square positive integers using their signed deviation from a power of ten."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "squaring":
            raise SolverError("YavadunamSolver requires a squaring interpretation")

    def solve(self, number: int) -> Solution:
        """Calculate a square from the base adjustment and squared deviation."""
        base = self.validate_applicability(number)
        deviation = number - base
        width = len(str(base)) - 1

        if deviation < 0:
            case = "below_base"
            deviation_name = "deficiency"
            magnitude = -deviation
            left_raw = number - magnitude
        elif deviation > 0:
            case = "above_base"
            deviation_name = "excess"
            magnitude = deviation
            left_raw = number + magnitude
        else:
            case = "exact_base"
            deviation_name = "zero deviation"
            magnitude = 0
            left_raw = number

        right_raw = magnitude * magnitude
        carry, normalized_right = divmod(right_raw, base)
        normalized_left = left_raw + carry
        right_display = f"{normalized_right:0{width}d}"
        result = normalized_left * base + normalized_right
        normalization = {
            "base": base,
            "case": case,
            "deviation": deviation,
            "deviation_name": deviation_name,
            "deviation_magnitude": magnitude,
            "raw_left_part": left_raw,
            "raw_right_part": right_raw,
            "right_width": width,
            "carry": carry,
            "left_part": normalized_left,
            "right_part": normalized_right,
            "right_part_display": right_display,
            "padding_applied": len(str(normalized_right)) < width,
        }
        steps = self._build_steps(
            number,
            base,
            case,
            deviation,
            deviation_name,
            magnitude,
            left_raw,
            right_raw,
            width,
            carry,
            normalized_left,
            right_display,
            result,
        )
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="squaring",
            operand_a=number,
            operand_b=number,
            base=base,
            deviation_a=deviation,
            deviation_b=deviation,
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
                f"Yāvadūnam result failed independent verification: {result}"
            )
        return Solution(**{**solution.__dict__, "verification": verification})

    def cube(self, number: int) -> Solution:
        """Calculate a near-base cube using three fixed-width positional portions."""
        base = self.validate_applicability(number)
        deviation = number - base
        width = len(str(base)) - 1

        left_raw = number + 2 * deviation
        middle_raw = 3 * deviation * deviation
        right_raw = deviation**3
        right_carry, normalized_right = divmod(right_raw, base)
        middle_with_carry = middle_raw + right_carry
        middle_carry, normalized_middle = divmod(middle_with_carry, base)
        normalized_left = left_raw + middle_carry
        result = (
            normalized_left * base * base
            + normalized_middle * base
            + normalized_right
        )
        right_display = f"{normalized_right:0{width}d}"
        middle_display = f"{normalized_middle:0{width}d}"
        case = "below_base_cube" if deviation < 0 else (
            "above_base_cube" if deviation > 0 else "exact_base_cube"
        )
        normalization = {
            "base": base,
            "case": case,
            "deviation": deviation,
            "deviation_name": "deficiency" if deviation < 0 else "excess",
            "deviation_magnitude": abs(deviation),
            "raw_left_part": left_raw,
            "raw_middle_part": middle_raw,
            "raw_right_part": right_raw,
            "right_width": width,
            "right_carry": right_carry,
            "middle_carry": middle_carry,
            "left_part": normalized_left,
            "middle_part": normalized_middle,
            "right_part": normalized_right,
            "middle_part_display": middle_display,
            "right_part_display": right_display,
            "padding_applied": (
                len(str(normalized_middle)) < width
                or len(str(normalized_right)) < width
            ),
        }
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="cubing",
            operand_a=number,
            operand_b=number,
            base=base,
            deviation_a=deviation,
            deviation_b=deviation,
            case=case,
            left_component=normalized_left,
            right_component=normalized_right,
            right_component_display=right_display,
            normalization=normalization,
            result=result,
            steps=self._build_cube_steps(
                number,
                base,
                deviation,
                left_raw,
                middle_raw,
                right_raw,
                right_carry,
                middle_carry,
                normalized_left,
                middle_display,
                right_display,
                result,
                width,
            ),
            verification=Verification(False, "", 0),
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError(
                f"Yāvadūnam cube failed independent verification: {result}"
            )
        return Solution(**{**solution.__dict__, "verification": verification})

    @staticmethod
    def select_base(number: int) -> int:
        """Select the power of ten with the smallest relative deviation."""
        digit_count = len(str(number))
        candidates = (10**power for power in range(1, digit_count + 2))
        return min(
            candidates,
            key=lambda base: (Fraction(abs(number - base), base), base),
        )

    @classmethod
    def validate_applicability(cls, number: int) -> int:
        """Validate positive input and require a practical nearby power-of-ten base."""
        if isinstance(number, bool) or not isinstance(number, int):
            raise InvalidOperandError("Yāvadūnam requires an integer to square")
        if number <= 0:
            raise YavadunamApplicabilityError(
                "Yāvadūnam applies only to positive integers in this implementation"
            )

        base = cls.select_base(number)
        deviation = abs(number - base)
        if number > base and 2 * deviation > base:
            raise YavadunamApplicabilityError(
                f"{number} is not sufficiently close to a practical power-of-ten "
                f"base; the nearest supported base is {base} with deviation "
                f"{deviation}. For inputs above the base, this implementation "
                "requires the excess to be no greater than half the selected base."
            )
        return base

    @staticmethod
    def verify(solution: Solution) -> Verification:
        """Independently check the result using ordinary integer arithmetic."""
        expected = (
            solution.operand_a**3
            if solution.operation == "cubing"
            else solution.operand_a * solution.operand_a
        )
        expression = (
            f"{solution.operand_a}³ = {expected}"
            if solution.operation == "cubing"
            else f"{solution.operand_a}² = {expected}"
        )
        return Verification(
            verified=solution.result == expected,
            verification_expression=expression,
            verification_result=expected,
        )

    @staticmethod
    def _build_steps(
        number: int,
        base: int,
        case: str,
        deviation: int,
        deviation_name: str,
        magnitude: int,
        left_raw: int,
        right_raw: int,
        width: int,
        carry: int,
        normalized_left: int,
        right_display: str,
        result: int,
    ) -> tuple[CalculationStep, ...]:
        if case == "below_base":
            deviation_expression = f"deficiency = {base} - {number} = {magnitude}"
            adjustment_expression = f"{number} - {magnitude} = {left_raw}"
            adjustment_explanation = (
                "Reduce the number by its deficiency to form the left portion."
            )
        elif case == "above_base":
            deviation_expression = f"excess = {number} - {base} = {magnitude}"
            adjustment_expression = f"{number} + {magnitude} = {left_raw}"
            adjustment_explanation = (
                "Increase the number by its excess to form the left portion."
            )
        else:
            deviation_expression = f"{number} - {base} = 0"
            adjustment_expression = f"{number} + 0 = {left_raw}"
            adjustment_explanation = (
                "The input equals the selected base, so its adjustment is zero."
            )

        normalized_expression = (
            f"{left_raw}|{right_raw} -> {normalized_left}|{right_display}; "
            f"carry {carry}; right width {width}"
        )
        if len(str(right_raw)) < width and carry == 0:
            normalized_explanation = (
                f"Pad the squared {deviation_name} to exactly {width} digits."
            )
        elif carry:
            normalized_explanation = (
                f"Move the carry {carry} from the squared {deviation_name} "
                "into the left portion, then retain the fixed-width right portion."
            )
        else:
            normalized_explanation = (
                f"Keep the right portion at exactly {width} digits."
            )

        return (
            CalculationStep(
                1, "Input number", "s15_input", f"N = {number}", str(number), number, {}
            ),
            CalculationStep(
                2,
                "Select the base",
                "s15_base",
                f"B = {base}",
                str(base),
                base,
                {"selection": "nearest power of ten by relative deviation"},
            ),
            CalculationStep(
                3,
                "Find the deficiency or excess",
                "s15_deviation",
                deviation_expression,
                f"{deviation_name} = {magnitude}",
                deviation,
                {"signed_deviation": deviation, "magnitude": magnitude},
            ),
            CalculationStep(
                4,
                "Adjust the number",
                "s15_adjustment",
                adjustment_expression,
                str(left_raw),
                left_raw,
                {"explanation": adjustment_explanation},
            ),
            CalculationStep(
                5,
                "Square the deviation",
                "s15_square_deviation",
                f"{magnitude}² = {right_raw}",
                str(right_raw),
                right_raw,
                {"deviation_name": deviation_name, "magnitude": magnitude},
            ),
            CalculationStep(
                6,
                "Normalize the right portion",
                "s15_normalization",
                normalized_expression,
                f"{normalized_left}|{right_display}",
                (normalized_left, right_display),
                {
                    "base": base,
                    "width": width,
                    "carry": carry,
                    "raw_right_part": right_raw,
                    "explanation": normalized_explanation,
                },
            ),
            CalculationStep(
                7,
                "Assemble the portions",
                "s15_assembly",
                f"{normalized_left}|{right_display}",
                f"{normalized_left}|{right_display}",
                result,
                {"left_part": normalized_left, "right_part": right_display},
            ),
            CalculationStep(
                8,
                "Result",
                "s15_result",
                f"{number}² = {result}",
                str(result),
                result,
                {},
            ),
            CalculationStep(
                9,
                "Independent verification",
                "s15_verification",
                f"{number}² = {result}",
                "verified",
                result,
                {},
            ),
        )

    @staticmethod
    def _build_cube_steps(
        number: int,
        base: int,
        deviation: int,
        left_raw: int,
        middle_raw: int,
        right_raw: int,
        right_carry: int,
        middle_carry: int,
        left: int,
        middle_display: str,
        right_display: str,
        result: int,
        width: int,
    ) -> tuple[CalculationStep, ...]:
        deviation_name = "excess" if deviation >= 0 else "deficiency"
        magnitude = abs(deviation)
        adjustment = f"{number} + 2({deviation}) = {left_raw}"
        normalization = (
            f"carry {right_carry} from right; carry {middle_carry} from middle; "
            f"portions = {left}|{middle_display}|{right_display}"
        )
        return (
            CalculationStep(
                1, "Input number", "s15_cube_input",
                f"N = {number}", str(number), number, {},
            ),
            CalculationStep(
                2, "Select the base", "s15_cube_base",
                f"B = {base}", str(base), base,
                {"selection": "nearest power of ten by relative deviation"},
            ),
            CalculationStep(
                3, "Find the deficiency or excess", "s15_cube_deviation",
                f"d = {number} - {base} = {deviation}",
                f"{deviation_name} = {magnitude}", deviation,
                {"deviation_name": deviation_name, "magnitude": magnitude},
            ),
            CalculationStep(
                4, "Adjust the first portion", "s15_cube_adjustment",
                adjustment, str(left_raw), left_raw,
                {"rule": "N + 2d"},
            ),
            CalculationStep(
                5, "Form the middle portion", "s15_cube_middle",
                f"3 × {magnitude}² = {middle_raw}",
                str(middle_raw), middle_raw,
                {"rule": "3d²"},
            ),
            CalculationStep(
                6, "Form the right portion", "s15_cube_right",
                f"({deviation})³ = {right_raw}",
                str(right_raw), right_raw,
                {"rule": "d³"},
            ),
            CalculationStep(
                7, "Normalize the portions", "s15_cube_normalization",
                normalization,
                f"{left}|{middle_display}|{right_display}",
                (left, middle_display, right_display),
                {
                    "right_carry": right_carry,
                    "middle_carry": middle_carry,
                    "width": width,
                    "raw_middle_part": middle_raw,
                    "raw_right_part": right_raw,
                },
            ),
            CalculationStep(
                8, "Assemble the portions", "s15_cube_assembly",
                f"{left}|{middle_display}|{right_display}",
                f"{left}|{middle_display}|{right_display}",
                result,
                {},
            ),
            CalculationStep(
                9, "Result", "s15_cube_result",
                f"{number}³ = {result}", str(result), result, {},
            ),
            CalculationStep(
                10, "Independent verification", "s15_cube_verification",
                f"{number}³ = {result}", "verified", result, {},
            ),
        )
