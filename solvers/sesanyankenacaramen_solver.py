"""Apply S12 to purely recurring unit fractions 1/D."""

from models import CalculationStep, Solution, Verification
from reasoning import MathematicalInterpretation

from .nikhilam_solver import InvalidOperandError, SolverError, VerificationError


class SesanyankenacaramenApplicabilityError(SolverError):
    """Raised when a denominator is outside S12's source-supported scope."""


_CARAMANKA_BY_LAST_DIGIT = {9: 1, 3: 3, 7: 7, 1: 9}


class SesanyankenacaramenSolver:
    """Generate the recurring period of the unit fraction 1/D."""

    def __init__(self, interpretation: MathematicalInterpretation) -> None:
        self._interpretation = interpretation
        if interpretation.primary_operation != "recurring_decimal":
            raise SolverError(
                "SesanyankenacaramenSolver requires a recurring_decimal interpretation"
            )

    def solve(self, denominator: int) -> Solution:
        self._validate_denominator(denominator)
        last_digit = denominator % 10
        caramanka = _CARAMANKA_BY_LAST_DIGIT[last_digit]
        if (last_digit * caramanka) % 10 != 9:
            raise VerificationError("S12 Caramāṅka relationship failed internal verification")

        remainders = []
        remainder = 1
        while True:
            remainder = (remainder * 10) % denominator
            remainders.append(remainder)
            if remainder == 1:
                break

        products = tuple(remainder * caramanka for remainder in remainders)
        digits = tuple(product % 10 for product in products)
        recurring_decimal = "0." + "".join(str(digit) for digit in digits)
        sutra_solution = Solution(
            sutra_id=self._interpretation.sutra_id,
            operation="recurring_decimal",
            operand_a=denominator,
            operand_b=0,
            base=10,
            deviation_a=0,
            deviation_b=0,
            case="purely_recurring_unit_fraction",
            left_component=0,
            right_component=0,
            right_component_display="",
            normalization={},
            result=int("".join(str(digit) for digit in digits)),
            steps=self._build_steps(denominator, last_digit, caramanka, remainders, products, digits, recurring_decimal),
            verification=Verification(False, "", {}),
            input_denominator=denominator,
            last_digit_of_denominator=last_digit,
            caramanka=caramanka,
            caramanka_rule="d × c ≡ 9 (mod 10), using the source mapping 9→1, 3→3, 7→7, 1→9",
            remainder_sequence=tuple(remainders),
            product_sequence=products,
            quotient_digit_sequence=digits,
            recurring_decimal=recurring_decimal,
            period_length=len(digits),
        )
        verification = self.verify(sutra_solution)
        if not verification.verified:
            raise VerificationError("Śeṣāṇyaṅkena Carameṇa result failed independent verification")
        return Solution(**{**sutra_solution.__dict__, "verification": verification})

    def verify(self, solution: Solution) -> Verification:
        denominator = solution.input_denominator
        if denominator is None or solution.caramanka is None:
            return Verification(False, "S12 solution is missing denominator or Caramāṅka", {})
        conventional_digits = []
        remainder = 1
        for _ in solution.remainder_sequence:
            quotient_digit, remainder = divmod(remainder * 10, denominator)
            conventional_digits.append(quotient_digit)
        period_integer = int("".join(str(digit) for digit in solution.quotient_digit_sequence))
        relationship_ok = (solution.last_digit_of_denominator * solution.caramanka) % 10 == 9
        digits_match = tuple(conventional_digits) == solution.quotient_digit_sequence
        algebraic_value = period_integer * denominator
        algebraic_expected = 10 ** solution.period_length - 1
        verified = relationship_ok and digits_match and algebraic_value == algebraic_expected
        return Verification(
            verified=verified,
            verification_expression=(
                f"long division digits match; {period_integer} × {denominator} = "
                f"10^{solution.period_length} - 1"
            ),
            verification_result={
                "caramanka_relationship": relationship_ok,
                "conventional_digits": tuple(conventional_digits),
                "digits_match": digits_match,
                "period_product": algebraic_value,
                "expected_period_product": algebraic_expected,
            },
        )

    @staticmethod
    def _validate_denominator(denominator: int) -> None:
        if isinstance(denominator, bool) or not isinstance(denominator, int):
            raise InvalidOperandError("S12 denominator must be an integer")
        if denominator <= 1:
            raise SesanyankenacaramenApplicabilityError(
                "S12 applies only to denominators greater than 1 for 1/D"
            )
        if denominator % 2 == 0 or denominator % 5 == 0:
            raise SesanyankenacaramenApplicabilityError(
                "S12 applies only to denominators not divisible by 2 or 5, so 1/D is purely recurring"
            )

    @staticmethod
    def _build_steps(denominator, last_digit, caramanka, remainders, products, digits, recurring_decimal):
        remainder_text = " → ".join(str(value) for value in remainders)
        product_text = " ; ".join(
            f"{remainder} × {caramanka} = {product} → {digit}"
            for remainder, product, digit in zip(remainders, products, digits)
        )
        return (
            CalculationStep(1, "Identify denominator", "identify_denominator", f"D = {denominator}", str(denominator), denominator, {"fraction": f"1/{denominator}"}),
            CalculationStep(2, "Determine Caramāṅka", "determine_caramanka", f"last digit = {last_digit}; {last_digit} × c ≡ 9 (mod 10)", str(caramanka), caramanka, {"last_digit": last_digit, "mapping": _CARAMANKA_BY_LAST_DIGIT}),
            CalculationStep(3, "Generate remainders", "generate_remainders", f"Rnext = (Rcurrent × 10) mod {denominator}", remainder_text, tuple(remainders), {"sequence": tuple(remainders)}),
            CalculationStep(4, "Apply Śeṣāṇyaṅkena Carameṇa", "apply_caramanka", product_text, tuple(digits), tuple(digits), {"products": products, "digits": digits}),
            CalculationStep(5, "Construct recurring decimal", "construct_recurring_decimal", f"0.{''.join(str(digit) for digit in digits)}...", recurring_decimal + "...", recurring_decimal, {"period_length": len(digits)}),
            CalculationStep(6, "Independent verification", "s12_verification", "Compare with long division and verify period × D = 10^period - 1", "verified", True, {}),
        )