"""Solve the approved completed-cube application of S09."""

from math import isqrt

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class PurnapurnabhyamApplicabilityError(SolverError):
    """Raised when a cubic is outside the supported S09 completion pattern."""


class PurnapurnabhyamSolver:
    """Solve approved monic cubics that reduce to y^3 = k y."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "cubic_completion":
            raise SolverError(
                "PurnapurnabhyamSolver requires a cubic-completion interpretation"
            )

    def solve(self, coefficient_a: int, coefficient_b: int, constant_c: int) -> Solution:
        values = (
            (coefficient_a, "A"),
            (coefficient_b, "B"),
            (constant_c, "C"),
        )
        for value, name in values:
            self._validate_integer(value, name)

        shift_numerator = -coefficient_a
        if shift_numerator % 3 != 0:
            raise PurnapurnabhyamApplicabilityError(self._not_applicable_message())
        shift = shift_numerator // 3
        k = 3 * shift * shift - coefficient_b
        constant_residual = constant_c - 2 * shift**3 + coefficient_b * shift
        if constant_residual != 0 or k < 0 or not self._is_square(k):
            raise PurnapurnabhyamApplicabilityError(self._not_applicable_message())

        y_root = isqrt(k)
        y_roots = (0,) if k == 0 else (-y_root, 0, y_root)
        roots = tuple(sorted(shift + y_value for y_value in y_roots))
        polynomial = self._polynomial_text(coefficient_a, coefficient_b, constant_c)
        normalization = {
            "coefficient_a": coefficient_a,
            "coefficient_b": coefficient_b,
            "constant_c": constant_c,
            "shift": shift,
            "k": k,
            "constant_residual": constant_residual,
            "y_roots": y_roots,
            "polynomial": polynomial,
        }
        solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="cubic_completion",
            operand_a=coefficient_a,
            operand_b=coefficient_b,
            base=0,
            deviation_a=0,
            deviation_b=0,
            case="completed_cube_linear_factor",
            left_component=shift,
            right_component=k,
            right_component_display=f"y^3 = {k}y",
            normalization=normalization,
            result=roots[0],
            roots=roots,
            steps=self._build_steps(
                coefficient_a,
                coefficient_b,
                constant_c,
                shift,
                k,
                y_roots,
                roots,
                polynomial,
            ),
            verification=Verification(False, "", ()),
        )
        verification = self.verify(solution)
        if not verification.verified:
            raise VerificationError(
                "Purnapurnabhyam result failed independent verification"
            )
        return Solution(**{**solution.__dict__, "verification": verification})

    def verify(self, solution: Solution) -> Verification:
        """Evaluate every returned root in the original cubic."""
        data = solution.normalization
        coefficient_a = int(data["coefficient_a"])
        coefficient_b = int(data["coefficient_b"])
        constant_c = int(data["constant_c"])
        values = tuple(
            root**3 + coefficient_a * root**2 + coefficient_b * root + constant_c
            for root in solution.roots
        )
        expression = "; ".join(
            f"P({root}) = {value}" for root, value in zip(solution.roots, values)
        )
        return Verification(
            verified=bool(solution.roots) and all(value == 0 for value in values),
            verification_expression=expression,
            verification_result=values,
        )

    @staticmethod
    def _validate_integer(value: int, name: str) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidOperandError(f"{name} must be an integer")

    @staticmethod
    def _is_square(value: int) -> bool:
        root = isqrt(value)
        return root * root == value

    @staticmethod
    def _not_applicable_message() -> str:
        return (
            "S09 Pūrṇāpūrṇābhyām is not applicable to this equation under the current "
            "supported completion pattern."
        )

    @staticmethod
    def _polynomial_text(coefficient_a: int, coefficient_b: int, constant_c: int) -> str:
        return f"x^3 + ({coefficient_a})x^2 + ({coefficient_b})x + ({constant_c}) = 0"

    @staticmethod
    def _build_steps(
        coefficient_a: int,
        coefficient_b: int,
        constant_c: int,
        shift: int,
        k: int,
        y_roots: tuple[int, ...],
        roots: tuple[int, ...],
        polynomial: str,
    ) -> tuple[CalculationStep, ...]:
        completed_cube = f"(x - {shift})^3 = x^3 - {3 * shift}x^2 + {3 * shift * shift}x - {shift**3}"
        return (
            CalculationStep(1, "Original equation", "original_equation", polynomial, polynomial, polynomial, {"A": coefficient_a, "B": coefficient_b, "C": constant_c}),
            CalculationStep(2, "Identify the completion shift", "identify_shift", f"h = -A / 3 = {-coefficient_a} / 3 = {shift}", f"h = {shift}", shift, {"shift": shift}),
            CalculationStep(3, "Complete the cube", "complete_cube", completed_cube, completed_cube, completed_cube, {"shift": shift}),
            CalculationStep(4, "Rearrange the equation", "rearrange_equation", f"(x - {shift})^3 = {k}(x - {shift})", f"(x - {shift})^3 = {k}(x - {shift})", k, {"k": k}),
            CalculationStep(5, "Apply substitution", "substitute_variable", f"y = x - {shift}", "y = x - h", f"y = x - {shift}", {"substitution": f"y = x - {shift}"}),
            CalculationStep(6, "Show transformed equation", "transformed_equation", f"y^3 = {k}y", f"y^3 = {k}y", k, {"k": k}),
            CalculationStep(7, "Factor the equation", "factor_equation", f"y(y^2 - {k}) = 0", f"y(y^2 - {k}) = 0", 0, {"k": k}),
            CalculationStep(8, "Obtain y roots", "solve_transformed_equation", f"y = {y_roots}", str(y_roots), y_roots, {"y_roots": y_roots}),
            CalculationStep(9, "Convert roots back to x", "convert_roots", f"x = y + {shift}", str(roots), roots, {"shift": shift}),
            CalculationStep(10, "Independent verification", "verify_all_roots", f"Verify roots {roots} in {polynomial}", "verified", roots, {"roots": roots}),
        )
