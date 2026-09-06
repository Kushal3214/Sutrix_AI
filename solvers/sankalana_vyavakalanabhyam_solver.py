"""Solve the supported coefficient-interchange application of S08."""

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class SankalanaApplicabilityError(SolverError):
    """Raised when an equation is outside the supported S08 form."""


class SankalanaVyavakalanabhyamSolver:
    """Solve ax + by = c and bx + ay = d by addition and subtraction."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "simultaneous_linear_equations":
            raise SolverError(
                "SankalanaVyavakalanabhyamSolver requires a simultaneous-equations interpretation"
            )

    def solve(
        self,
        coefficient_a: int,
        coefficient_b: int,
        constant_c: int,
        constant_d: int,
    ) -> Solution:
        values = (
            (coefficient_a, "a"),
            (coefficient_b, "b"),
            (constant_c, "c"),
            (constant_d, "d"),
        )
        for value, name in values:
            self._validate_integer(value, name)
        self._validate_applicability(
            coefficient_a, coefficient_b, constant_c, constant_d
        )

        sum_numerator = constant_c + constant_d
        difference_numerator = constant_c - constant_d
        coefficient_sum = coefficient_a + coefficient_b
        coefficient_difference = coefficient_a - coefficient_b
        sum_value = sum_numerator // coefficient_sum
        difference_value = difference_numerator // coefficient_difference
        x_numerator = sum_value + difference_value
        y_numerator = sum_value - difference_value
        x_value = x_numerator // 2
        y_value = y_numerator // 2
        first_equation = self._equation_text(coefficient_a, coefficient_b, constant_c)
        second_equation = self._equation_text(coefficient_b, coefficient_a, constant_d)
        normalization = {
            "coefficient_a": coefficient_a,
            "coefficient_b": coefficient_b,
            "constant_c": constant_c,
            "constant_d": constant_d,
            "first_equation": first_equation,
            "second_equation": second_equation,
            "coefficient_sum": coefficient_sum,
            "coefficient_difference": coefficient_difference,
            "sum_numerator": sum_numerator,
            "difference_numerator": difference_numerator,
            "sum_value": sum_value,
            "difference_value": difference_value,
            "x_numerator": x_numerator,
            "y_numerator": y_numerator,
        }
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="simultaneous_linear_equations",
            operand_a=coefficient_a,
            operand_b=coefficient_b,
            base=0,
            deviation_a=0,
            deviation_b=0,
            case="interchanged_coefficients",
            left_component=x_value,
            right_component=y_value,
            right_component_display=f"y = {y_value}",
            normalization=normalization,
            result=x_value,
            secondary_result=y_value,
            steps=self._build_steps(
                coefficient_a,
                coefficient_b,
                constant_c,
                constant_d,
                first_equation,
                second_equation,
                sum_value,
                difference_value,
                x_value,
                y_value,
            ),
            verification=Verification(False, "", (0, 0)),
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError(
                "Sankalana-Vyavakalanabhyam result failed independent verification"
            )
        return Solution(**{**solution.__dict__, "verification": verification})

    def verify(self, solution: Solution) -> Verification:
        """Independently substitute x and y into both original equations."""
        data = solution.normalization
        a = int(data["coefficient_a"])
        b = int(data["coefficient_b"])
        c = int(data["constant_c"])
        d = int(data["constant_d"])
        y_value = solution.secondary_result
        if y_value is None:
            return Verification(False, "missing y result", (0, 0))
        first_value = a * solution.result + b * y_value
        second_value = b * solution.result + a * y_value
        expression = (
            f"{a}({solution.result}) + {b}({y_value}) = {c}; "
            f"{b}({solution.result}) + {a}({y_value}) = {d}; "
            f"{first_value} = {c}, {second_value} = {d}"
        )
        return Verification(
            verified=first_value == c and second_value == d,
            verification_expression=expression,
            verification_result=(first_value, second_value),
        )

    @staticmethod
    def _validate_integer(value: int, name: str) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidOperandError(f"{name} must be an integer")

    @staticmethod
    def _validate_applicability(
        coefficient_a: int,
        coefficient_b: int,
        constant_c: int,
        constant_d: int,
    ) -> None:
        if coefficient_a + coefficient_b == 0:
            raise SankalanaApplicabilityError(
                "S08 requires a + b to be non-zero so addition can determine x + y"
            )
        if coefficient_a - coefficient_b == 0:
            raise SankalanaApplicabilityError(
                "S08 requires a - b to be non-zero so subtraction can determine x - y"
            )
        if (constant_c + constant_d) % (coefficient_a + coefficient_b) != 0:
            raise SankalanaApplicabilityError(
                "S08 requires (c + d) / (a + b) to be an integer"
            )
        if (constant_c - constant_d) % (coefficient_a - coefficient_b) != 0:
            raise SankalanaApplicabilityError(
                "S08 requires (c - d) / (a - b) to be an integer"
            )
        sum_value = (constant_c + constant_d) // (coefficient_a + coefficient_b)
        difference_value = (constant_c - constant_d) // (coefficient_a - coefficient_b)
        if (sum_value + difference_value) % 2 != 0 or (sum_value - difference_value) % 2 != 0:
            raise SankalanaApplicabilityError(
                "S08 requires the resulting x and y values to be integers"
            )

    @staticmethod
    def _equation_text(coefficient_x: int, coefficient_y: int, constant: int) -> str:
        return f"{coefficient_x}x + {coefficient_y}y = {constant}"

    @staticmethod
    def _build_steps(
        coefficient_a: int,
        coefficient_b: int,
        constant_c: int,
        constant_d: int,
        first_equation: str,
        second_equation: str,
        sum_value: int,
        difference_value: int,
        x_value: int,
        y_value: int,
    ) -> tuple[CalculationStep, ...]:
        return (
            CalculationStep(
                1, "Identify the equations", "identify_equations",
                f"{first_equation}; {second_equation}",
                f"{first_equation}; {second_equation}",
                (first_equation, second_equation), {},
            ),
            CalculationStep(
                2, "Add the equations", "addition",
                f"({coefficient_a} + {coefficient_b})(x + y) = {constant_c} + {constant_d}",
                f"(x + y) = {sum_value}", sum_value,
                {"sum_numerator": constant_c + constant_d, "coefficient_sum": coefficient_a + coefficient_b},
            ),
            CalculationStep(
                3, "Subtract the equations", "subtraction",
                f"({coefficient_a} - {coefficient_b})(x - y) = {constant_c} - {constant_d}",
                f"(x - y) = {difference_value}", difference_value,
                {"difference_numerator": constant_c - constant_d, "coefficient_difference": coefficient_a - coefficient_b},
            ),
            CalculationStep(
                4, "Combine the sum and difference", "combine_sum_difference",
                f"x = ({sum_value} + {difference_value}) / 2; y = ({sum_value} - {difference_value}) / 2",
                f"x = {x_value}, y = {y_value}", (x_value, y_value),
                {"sum": sum_value, "difference": difference_value},
            ),
            CalculationStep(
                5, "Final result", "simultaneous_equation_result",
                f"x = {x_value}, y = {y_value}", f"x = {x_value}, y = {y_value}",
                (x_value, y_value), {},
            ),
            CalculationStep(
                6, "Independent verification", "simultaneous_substitution_verification",
                f"Substitute x = {x_value}, y = {y_value} into both equations",
                "verified", (constant_c, constant_d), {},
            ),
        )
