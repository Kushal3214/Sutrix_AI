"""History-row formatting that mirrors the manual Solver's conventions."""

from __future__ import annotations

from typing import Any

from .models import Assessment


def history_fields(assessment: Assessment, explanation: Any) -> tuple[Any, Any, str]:
    """Return (input_a, input_b, result_text) as the manual page would record."""
    final_answer = explanation.final_answer
    sutra_id = assessment.sutra_id
    if sutra_id == "S04":
        result_text = f"Q={final_answer['quotient']} R={final_answer['remainder']}"
    elif sutra_id == "S12":
        result_text = f"{final_answer['recurring_decimal']} (period {final_answer['period_length']})"
    elif sutra_id in ("S07", "S08"):
        result_text = f"x={final_answer['x']} y={final_answer['y']}"
    elif sutra_id == "S10":
        result_text = (
            f"factor={final_answer['repeated_factor']} multiplicity={final_answer['multiplicity']}"
        )
    elif sutra_id in ("S09", "S11"):
        result_text = f"roots={final_answer['roots']}"
    else:
        result_text = str(final_answer)
    input_a, input_b = assessment.request.inputs
    return input_a, input_b, result_text
