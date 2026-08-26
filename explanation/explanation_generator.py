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
            final_answer=solution.result,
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
            expression=step.expression,
            computed_value=step.computed_value,
            explanation=explanation,
            status="calculation",
        )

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
            return "This is the result produced by the preceding Nikhilam components."
        if operation == "verification":
            return "The completed Nikhilam result is checked independently using conventional multiplication."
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
        if solution.case == "mixed":
            return "The method applies with signed deviations, including the mixed-sign case."
        return "The method applies because the operands are related to a supported convenient base."