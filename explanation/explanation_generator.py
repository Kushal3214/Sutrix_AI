"""Generate explanations from interpretation and solver output."""

from typing import Any, Mapping

from decoder import SanskritInterpretation
from models import Solution
from reasoning import MathematicalInterpretation

from .models import Explanation, ExplanationStep


class ExplanationGenerator:
    """Translate existing structured outputs into a human-readable explanation."""

    def generate(
        self,
        sanskrit: SanskritInterpretation,
        mathematics: MathematicalInterpretation,
        solution: Solution,
    ) -> Explanation:
        """Generate an explanation without performing any mathematical calculation."""
        if solution.sutra_id != mathematics.sutra_id:
            raise ValueError("Solution and mathematical interpretation must share a sutra ID")

        steps = tuple(
            self._explain_step(step, solution, mathematics)
            for step in solution.steps
        )
        return Explanation(
            sutra={
                "id": solution.sutra_id,
                "name": sanskrit.sutra,
                "sanskrit": sanskrit.sanskrit,
                "transliteration": sanskrit.transliteration,
                "literal_meaning": sanskrit.translation,
                "status": "source_supported",
            },
            applicability={
                "statements": mathematics.applicability,
                "explanation": self._applicability_explanation(solution, mathematics),
                "status": "source_supported",
            },
            principle={
                "text": mathematics.principle,
                "status": mathematics.statement_statuses.get(
                    "principle", "source_supported"
                ),
            },
            steps=steps,
            final_answer=(
                {"quotient": solution.quotient, "remainder": solution.remainder}
                if solution.operation == "division"
                else solution.result
            ),
            verification={
                "verified": solution.verification.verified,
                "expression": solution.verification.verification_expression,
                "result": solution.verification.verification_result,
                "status": "calculation",
            },
        )

    def _explain_step(
        self,
        step: Any,
        solution: Solution,
        mathematics: MathematicalInterpretation,
    ) -> ExplanationStep:
        explanation = self._step_explanation(step.operation, solution, mathematics)
        return ExplanationStep(
            step_number=step.number,
            title=self._step_title(step.operation, step.name),
            operation=step.operation,
            expression=self._step_expression(step, solution),
            computed_value=step.computed_value,
            explanation=explanation,
            status="calculation",
        )

    @staticmethod
    def _step_expression(step: Any, solution: Solution) -> str:
        if step.operation == "successive_quotients":
            calculations = solution.successive_quotient_calculations
            return " ; ".join(
                f"digit {item['position'] + 1}: {item['input_digit']} + "
                f"{item['terms']} = {item['quotient_coefficient']}"
                for item in calculations
            ) or "No quotient terms are required."
        if step.operation == "remainder_correction":
            if not solution.corrections:
                return f"working remainder = {solution.remainder}"
            return " ; ".join(
                f"{correction['type']}: Q = {correction.get('quotient', solution.quotient)}, "
                f"R = {correction.get('remainder', solution.remainder)}"
                for correction in solution.corrections
            )
        return step.expression

    @staticmethod
    def _step_title(operation: str, fallback: str) -> str:
        titles = {
            "base_selection": "Select base",
            "subtraction": "Calculate deviations",
            "cross_adjustment": "Cross operation",
            "deviation_product": "Deviation multiplication",
            "normalization": "Normalize right component",
            "composition": "Combine components",
            "result": "Result",
            "verification": "Independent verification",
            "alignment": "Align the numbers",
            "vertical_crosswise": "Vertical and cross-wise products",
            "positional_sums": "Sum positional contributions",
            "carry_propagation": "Propagate carries",
            "digit_composition": "Combine the digits",
        }
        return titles.get(operation, fallback)

    @staticmethod
    def _step_explanation(
        operation: str,
        solution: Solution,
        mathematics: MathematicalInterpretation,
    ) -> str:
        if operation == "base_selection":
            return "The solver selected this source-supported power-of-ten base for both operands."
        if operation == "subtraction":
            return (
                f"Operand A is {solution.deviation_a:+d} from the base and operand B is "
                f"{solution.deviation_b:+d} from the base."
            )
        if operation == "cross_adjustment":
            return ExplanationGenerator._cross_explanation(solution, mathematics)
        if operation == "deviation_product":
            return "The signed deviations are multiplied to form the raw right component."
        if operation == "normalization":
            carry = solution.normalization["carry_or_borrow"]
            if carry > 0:
                return "The right component exceeds its width, so its carry is added to the left component."
            if carry < 0:
                return "The negative right component requires a borrow from the left component before padding."
            if solution.normalization["padding_applied"]:
                return "The right component fits its width and is left-padded with zeroes."
            return "The right component fits its fixed width without carry or borrow."
        if operation == "composition":
            return "The normalized left and right components are combined using the selected base."
        if operation == "result":
            if solution.sutra_id == "S02":
                return "This is the result produced by the preceding Nikhilam components."
            return "This is the result produced by vertical and cross-wise digit multiplication."
        if operation == "verification":
            return "The completed result is checked independently using conventional multiplication."
        if operation == "alignment":
            return "The operands are aligned by place value, padding the shorter operand with leading zeroes."
        if operation == "vertical_crosswise":
            return "Each output position receives its vertical or cross-wise digit products from the solver trace."
        if operation == "positional_sums":
            return "Products contributing to each output position are added before carries are propagated."
        if operation == "carry_propagation":
            return "Each positional total is split into an output digit and a carry to the next position."
        if operation == "digit_composition":
            return "The output digits are combined by place value into the solver result."
        if operation == "identify_divisor":
            return "The divisor is identified as the main divisor component for the supported Parāvartya procedure."
        if operation == "transpose_coefficients":
            return "The non-leading divisor digits are transposed into the signed coefficients used successively."
        if operation == "successive_quotients":
            return "Successive quotient coefficients are calculated from the dividend digits and transposed coefficients."
        if operation == "remainder_correction":
            return "The working remainder is normalized; a negative remainder is corrected by borrowing one divisor from the quotient."
        if operation == "division_result":
            return "The final quotient and remainder are produced by the Parāvartya calculation."
        return "This explanation reflects the corresponding structured solver step."

    @staticmethod
    def _cross_explanation(
        solution: Solution, mathematics: MathematicalInterpretation
    ) -> str:
        case = solution.case
        case_guidance = mathematics.cases.get(case)
        if case == "mixed":
            return (
                "The operands have opposite-signed deviations; the cross operation uses "
                f"the other operand's signed deviation ({solution.deviation_b:+d})."
            )
        if case == "both_above_base":
            return "Both deviations are positive, so the cross operation adds the excess to the operand."
        if case == "both_below_base":
            return "Both deviations are negative, so the cross operation subtracts the other deviation's magnitude."
        if case == "zero_deviation":
            return "One operand equals the base, so its zero deviation leaves the cross component equal to the other operand."
        if case_guidance:
            return "The cross component follows the source-backed case guidance."
        return "The cross component follows the computed solver step."

    @staticmethod
    def _applicability_explanation(
        solution: Solution, mathematics: MathematicalInterpretation
    ) -> str:
        if solution.sutra_id == "S04":
            return "Parāvartya Yojayet applies here as supported numerical division using transposed divisor coefficients."
        if solution.case == "mixed":
            return "The method applies with signed deviations, including the mixed-sign case."
        return "The method applies because the operands are related to a supported convenient base."