"""Solve the approved proportional-coefficient application of S07."""

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class AnurupyeApplicabilityError(SolverError):
    """Raised when an equation system is outside the approved S07 scope."""


class AnurupyeShunyamanyatSolver:
    """Solve ax + by = c and dx + ey = f when the rule derives y = 0."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "simultaneous_linear_equations":
            raise SolverError(
                "AnurupyeShunyamanyatSolver requires a simultaneous-equations interpretation"
            )

    def solve(
        self,
        coefficient_a: int,
        coefficient_b: int,
        constant_c: int,
        coefficient_d: int,
        coefficient_e: int,
        constant_f: int,
    ) -> Solution:
        """Solve the supported system and return x, y=0, and its trace."""
        values = (
            (coefficient_a, "a"),
            (coefficient_b, "b"),
            (constant_c, "c"),
            (coefficient_d, "d"),
            (coefficient_e, "e"),
            (constant_f, "f"),
        )
        for value, name in values:
            self._validate_integer(value, name)
        self._validate_applicability(
            coefficient_a,
            coefficient_b,
            constant_c,
            coefficient_d,
            coefficient_e,
            constant_f,
        )

        x_value = constant_c // coefficient_a
        y_value = 0
        first_equation = self._equation_text(coefficient_a, coefficient_b, constant_c)
        second_equation = self._equation_text(coefficient_d, coefficient_e, constant_f)
        normalization = {
            "coefficient_a": coefficient_a,
            "coefficient_b": coefficient_b,
            "constant_c": constant_c,
            "coefficient_d": coefficient_d,
            "coefficient_e": coefficient_e,
            "constant_f": constant_f,
            "first_equation": first_equation,
            "second_equation": second_equation,
            "proportionality_left": coefficient_a * constant_f,
            "proportionality_right": constant_c * coefficient_d,
            "determinant": coefficient_a * coefficient_e - coefficient_b * coefficient_d,
        }
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="simultaneous_linear_equations",
            operand_a=coefficient_a,
            operand_b=coefficient_d,
            base=0,
            deviation_a=0,
            deviation_b=0,
            case="proportional_x_coefficients_constants",
            left_component=x_value,
            right_component=y_value,
            right_component_display="y = 0",
            normalization=normalization,
            result=x_value,
            secondary_result=y_value,
            steps=self._build_steps(
                coefficient_a,
                coefficient_b,
                constant_c,
                coefficient_d,
                coefficient_e,
                constant_f,
                first_equation,
                second_equation,
                x_value,
            ),
            verification=Verification(False, "", (0, 0)),
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError(
                "Anurupye Shunyamanyat result failed independent verification"
            )
        return Solution(**{**solution.__dict__, "verification": verification})

    def verify(self, solution: Solution) -> Verification:
        """Independently substitute x and y into both original equations."""
        data = solution.normalization
        a = int(data["coefficient_a"])
        b = int(data["coefficient_b"])
        c = int(data["constant_c"])
        d = int(data["coefficient_d"])
        e = int(data["coefficient_e"])
        f = int(data["constant_f"])
        y_value = solution.secondary_result
        if y_value is None:
            return Verification(False, "missing y result", (0, 0))
        left_value = a * solution.result + b * y_value
        right_value = d * solution.result + e * y_value
        expression = (
            f"{a}({solution.result}) + {b}({y_value}) = {c}; "
            f"{d}({solution.result}) + {e}({y_value}) = {f}; "
            f"{left_value} = {c}, {right_value} = {f}"
        )
        return Verification(
            verified=left_value == c and right_value == f and y_value == 0,
            verification_expression=expression,
            verification_result=(left_value, right_value),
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
        coefficient_d: int,
        coefficient_e: int,
        constant_f: int,
    ) -> None:
        if coefficient_a == 0:
            raise AnurupyeApplicabilityError("S07 requires a non-zero coefficient a")
        if coefficient_d == 0:
            raise AnurupyeApplicabilityError("S07 requires a non-zero coefficient d")
        if coefficient_a * constant_f != constant_c * coefficient_d:
            if coefficient_b * constant_f == constant_c * coefficient_e:
                raise AnurupyeApplicabilityError(
                    "S07 alternate orientation is not supported; proportional y-coefficients would derive x = 0"
                )
            raise AnurupyeApplicabilityError(
                "S07 does not apply because x-coefficients and constants are not proportional"
            )
        if coefficient_b * coefficient_d == coefficient_e * coefficient_a:
            raise AnurupyeApplicabilityError(
                "S07 does not apply because both equations are fully proportional"
            )
        if constant_c % coefficient_a != 0:
            raise AnurupyeApplicabilityError(
                "S07 initial scope requires c / a to be an integer"
            )

    @staticmethod
    def _equation_text(coefficient_x: int, coefficient_y: int, constant: int) -> str:
        return f"{coefficient_x}x + {coefficient_y}y = {constant}"

    @staticmethod
    def _build_steps(
        coefficient_a: int,
        coefficient_b: int,
        constant_c: int,
        coefficient_d: int,
        coefficient_e: int,
        constant_f: int,
        first_equation: str,
        second_equation: str,
        x_value: int,
    ) -> tuple[CalculationStep, ...]:
        return (
            CalculationStep(
                1,
                "Identify the equations",
                "identify_equations",
                f"{first_equation}; {second_equation}",
                f"{first_equation}; {second_equation}",
                (first_equation, second_equation),
                {},
            ),
            CalculationStep(
                2,
                "Compare proportional terms",
                "compare_proportional_terms",
                f"a × f = {coefficient_a * constant_f}; c × d = {constant_c * coefficient_d}",
                "proportional",
                coefficient_a * constant_f,
                {
                    "a_times_f": coefficient_a * constant_f,
                    "c_times_d": constant_c * coefficient_d,
                },
            ),
            CalculationStep(
                3,
                "Apply Anurupye Shunyamanyat",
                "apply_anurupye_rule",
                f"{coefficient_a}f = {constant_c}d and the equations are not fully proportional, so y = 0",
                "y = 0",
                0,
                {"variable": "y"},
            ),
            CalculationStep(
                4,
                "Substitute y = 0",
                "substitute_zero",
                f"{coefficient_a}x + {coefficient_b}(0) = {constant_c}",
                f"{coefficient_a}x = {constant_c}",
                constant_c,
                {"y": 0},
            ),
            CalculationStep(
                5,
                "Solve x",
                "solve_x",
                f"x = {constant_c} / {coefficient_a} = {x_value}",
                f"x = {x_value}",
                x_value,
                {"x": x_value},
            ),
            CalculationStep(
                6,
                "Final result",
                "simultaneous_equation_result",
                f"x = {x_value}, y = 0",
                f"x = {x_value}, y = 0",
                (x_value, 0),
                {},
            ),
            CalculationStep(
                7,
                "Independent verification",
                "simultaneous_substitution_verification",
                f"Substitute x = {x_value}, y = 0 into both equations",
                "verified",
                (constant_c, constant_f),
                {},
            ),
        )
