"""Solve the supported common-factor equation form of Śūnyam Sāmyasamuccaye."""

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class EquationApplicabilityError(SolverError):
    """Raised when an equation is outside the supported sutra form."""


class SunyamSamyasamuccayeSolver:
    """Solve A(x + p) = B(x + q) when the common factor is the same.

    This initial implementation deliberately covers the first application in
    the supplied source: a shared linear factor on both sides of an equation.
    """

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "linear_equation":
            raise SolverError(
                "SunyamSamyasamuccayeSolver requires a linear-equation interpretation"
            )

    def solve(
        self,
        left_coefficient: int,
        left_constant: int,
        right_coefficient: int,
        right_constant: int,
    ) -> Solution:
        """Solve the supported equation A(x + p) = B(x + p)."""
        self._validate_integer(left_coefficient, "left_coefficient")
        self._validate_integer(left_constant, "left_constant")
        self._validate_integer(right_coefficient, "right_coefficient")
        self._validate_integer(right_constant, "right_constant")
        self._validate_applicability(
            left_coefficient,
            left_constant,
            right_coefficient,
            right_constant,
        )

        root = -left_constant
        factor_text = self._factor_text(left_constant)
        equation_text = (
            f"{left_coefficient}({factor_text}) = {right_coefficient}({factor_text})"
        )
        normalization = {
            "left_coefficient": left_coefficient,
            "left_constant": left_constant,
            "right_coefficient": right_coefficient,
            "right_constant": right_constant,
            "common_factor": factor_text,
            "equation": equation_text,
        }
        steps = self._build_steps(
            left_coefficient,
            left_constant,
            right_coefficient,
            factor_text,
            equation_text,
            root,
        )
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="linear_equation",
            operand_a=left_coefficient,
            operand_b=right_coefficient,
            base=0,
            deviation_a=0,
            deviation_b=0,
            case="common_linear_factor",
            left_component=left_coefficient,
            right_component=right_coefficient,
            right_component_display="",
            normalization=normalization,
            result=root,
            steps=steps,
            verification=Verification(False, "", 0),
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError(
                "Śūnyam Sāmyasamuccaye result failed independent substitution verification"
            )
        return Solution(**{**solution.__dict__, "verification": verification})

    def verify(self, solution: Solution) -> Verification:
        """Independently substitute the candidate root into both equation sides."""
        data = solution.normalization
        left_coefficient = int(data["left_coefficient"])
        left_constant = int(data["left_constant"])
        right_coefficient = int(data["right_coefficient"])
        right_constant = int(data["right_constant"])
        left_value = left_coefficient * (solution.result + left_constant)
        right_value = right_coefficient * (solution.result + right_constant)
        expression = (
            f"{left_coefficient}({solution.result} + {left_constant}) = "
            f"{right_coefficient}({solution.result} + {right_constant}) = "
            f"{left_value} = {right_value}"
        )
        return Verification(
            verified=left_value == right_value and solution.result == -left_constant,
            verification_expression=expression,
            verification_result=left_value,
        )

    @staticmethod
    def _validate_integer(value: int, name: str) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidOperandError(f"{name} must be an integer")

    @staticmethod
    def _validate_applicability(
        left_coefficient: int,
        left_constant: int,
        right_coefficient: int,
        right_constant: int,
    ) -> None:
        if left_coefficient == 0 or right_coefficient == 0:
            raise EquationApplicabilityError(
                "Śūnyam Sāmyasamuccaye currently requires non-zero outer coefficients "
                "in the supported form A(x + p) = B(x + q)."
            )
        if left_constant != right_constant:
            raise EquationApplicabilityError(
                "Śūnyam Sāmyasamuccaye does not apply because the two linear factors "
                "must be identical: x + p must equal x + q."
            )
        if left_coefficient == right_coefficient:
            raise EquationApplicabilityError(
                "This equation does not produce a unique solution through the supported "
                "Śūnyam Sāmyasamuccaye rule because both sides are identical."
            )

    @staticmethod
    def _factor_text(constant: int) -> str:
        if constant == 0:
            return "x"
        if constant > 0:
            return f"x + {constant}"
        return f"x - {abs(constant)}"

    @staticmethod
    def _build_steps(
        left_coefficient: int,
        common_constant: int,
        right_coefficient: int,
        factor_text: str,
        equation_text: str,
        root: int,
    ) -> tuple[CalculationStep, ...]:
        return (
            CalculationStep(
                1,
                "Identify the equation",
                "identify_equation",
                equation_text,
                equation_text,
                equation_text,
                {"equation": equation_text},
            ),
            CalculationStep(
                2,
                "Identify the common factor",
                "identify_common_factor",
                f"Common factor = {factor_text}",
                factor_text,
                factor_text,
                {"common_factor": factor_text},
            ),
            CalculationStep(
                3,
                "Apply Śūnyam Sāmyasamuccaye",
                "apply_sunyam_rule",
                f"{left_coefficient} ≠ {right_coefficient}, so {factor_text} = 0",
                f"{factor_text} = 0",
                0,
                {"left_coefficient": left_coefficient, "right_coefficient": right_coefficient},
            ),
            CalculationStep(
                4,
                "Solve the common factor",
                "solve_common_factor",
                f"x + ({common_constant}) = 0",
                f"x = {root}",
                root,
                {"constant": common_constant, "root": root},
            ),
            CalculationStep(
                5,
                "Final result",
                "linear_equation_result",
                f"x = {root}",
                f"x = {root}",
                root,
                {},
            ),
            CalculationStep(
                6,
                "Independent verification",
                "substitution_verification",
                f"Substitute x = {root} into {equation_text}",
                "verified",
                root,
                {},
            ),
        )
