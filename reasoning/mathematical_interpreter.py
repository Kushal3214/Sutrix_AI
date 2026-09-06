"""Build mathematical interpretations without executing a numerical solver."""

from dataclasses import dataclass
from typing import Any, Mapping

from decoder import DecodedSutra


@dataclass(frozen=True)
class MathematicalInterpretation:
    """A structured, source-grounded explanation of a sutra's mathematics."""

    sutra_id: str
    principle: str
    primary_operation: str
    base_concept: Mapping[str, Any]
    deviation_concept: Mapping[str, Any]
    cases: Mapping[str, Mapping[str, Any]]
    left_component: Mapping[str, Any]
    right_component: Mapping[str, Any]
    normalization: Mapping[str, Any]
    applicability: tuple[str, ...]
    limitations: tuple[str, ...]
    algebraic_basis: Mapping[str, Any]
    source_references: tuple[Mapping[str, Any], ...]
    knowledge_status: str
    statement_statuses: Mapping[str, str]


class MathematicalInterpreter:
    """Interpret decoded sutra knowledge while leaving computation to a solver."""

    def interpret(self, decoded_sutra: DecodedSutra) -> MathematicalInterpretation:
        """Project source-backed mathematical knowledge into a structured explanation."""
        if decoded_sutra.sutra_id == "S03":
            algorithm = decoded_sutra.core_algorithm
            return MathematicalInterpretation(
                sutra_id=decoded_sutra.sutra_id,
                principle=decoded_sutra.mathematical_principle,
                primary_operation=decoded_sutra.primary_operation,
                base_concept={},
                deviation_concept={},
                cases={},
                left_component={},
                right_component={},
                normalization={},
                applicability=self._applicability_items(decoded_sutra.applicability),
                limitations=tuple(decoded_sutra.limitations.get("known_from_source", ())),
                algebraic_basis=decoded_sutra.algebraic_basis,
                source_references=(decoded_sutra.source_references,),
                knowledge_status="source_grounded",
                statement_statuses={
                    "principle": "source_supported",
                    "algebraic_basis": "source_supported",
                    "algorithm": "algorithmic_interpretation",
                    "algorithm_id": algorithm.get("algorithm_identifier", ""),
                },
            )
        if decoded_sutra.sutra_id == "S10":
            return MathematicalInterpretation(
                sutra_id=decoded_sutra.sutra_id,
                principle=decoded_sutra.mathematical_principle,
                primary_operation=decoded_sutra.primary_operation,
                base_concept={},
                deviation_concept={},
                cases={},
                left_component={},
                right_component={},
                normalization={},
                applicability=self._applicability_items(decoded_sutra.applicability),
                limitations=tuple(
                    decoded_sutra.limitations.get("implementation_restrictions", ())
                ),
                algebraic_basis=decoded_sutra.algebraic_basis,
                source_references=(decoded_sutra.source_references,),
                knowledge_status="source_grounded",
                statement_statuses={
                    "principle": "source_supported",
                    "algorithm": "source_supported_with_implementation_restrictions",
                },
            )
        cases = {
            "both_below_base": self._case_without_result(
                decoded_sutra.below_base_multiplication_case
            ),
            "both_above_base": self._case_without_result(
                decoded_sutra.above_base_multiplication_case
            ),
            "mixed": self._case_without_result(decoded_sutra.mixed_multiplication_case),
        }
        core_algorithm = decoded_sutra.core_algorithm
        right_component = decoded_sutra.carry_borrow_padding
        return MathematicalInterpretation(
            sutra_id=decoded_sutra.sutra_id,
            principle=decoded_sutra.mathematical_principle,
            primary_operation=decoded_sutra.primary_operation,
            base_concept=decoded_sutra.base_selection_guidance,
            deviation_concept=decoded_sutra.deviation_model,
            cases=cases,
            left_component={
                "description": core_algorithm.get("step_3", {}).get("description"),
                "below_base": cases["both_below_base"].get("left_operation"),
                "above_base": cases["both_above_base"].get("left_operation"),
                "mixed": cases["mixed"].get("left_operation"),
            },
            right_component=right_component,
            normalization={
                "normalize": core_algorithm.get("step_5", {}).get("description"),
                "carry_or_borrow": core_algorithm.get("step_6", {}).get("description"),
                "padding": core_algorithm.get("step_7", {}).get("description"),
            },
            applicability=self._applicability_items(decoded_sutra.applicability),
            limitations=tuple(
                decoded_sutra.limitations.get("known_from_source", ())
            ),
            algebraic_basis=decoded_sutra.algebraic_basis,
            source_references=(decoded_sutra.source_references,),
            knowledge_status="source_grounded",
            statement_statuses={
                "principle": "source_supported",
                "base_concept": "source_supported",
                "deviation_concept": "source_supported",
                "cases": "source_supported",
                "normalization": "source_supported",
                "algebraic_basis": "source_supported",
            },
        )

    @staticmethod
    def _case_without_result(case: Mapping[str, Any]) -> dict[str, Any]:
        """Keep procedural case guidance without exposing a worked numeric result."""
        return {
            key: value for key, value in case.items() if key not in {"example"}
        }

    @staticmethod
    def _applicability_items(applicability: Mapping[str, Any]) -> tuple[str, ...]:
        items: list[str] = []
        primary = applicability.get("primary")
        if isinstance(primary, str):
            items.append(primary)
        good_cases = applicability.get("good_cases", ())
        items.extend(item for item in good_cases if isinstance(item, str))
        return tuple(items)