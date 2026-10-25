"""Re-run the existing solver for one assessed sutra and build its explanation.

Used when the user picks a sutra: the solver is called again (the same call
the adapter made during assessment) so a failure at that moment is reported
honestly instead of silently falling back to another method.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .models import Assessment, AutoContext


class ExecutionError(Exception):
    """The selected sutra could not produce a verified solution."""


@dataclass(frozen=True)
class Execution:
    solution: Any
    explanation: Any


def execute(assessment: Assessment, ctx: AutoContext) -> Execution:
    request = assessment.request
    if request is None or not assessment.applicable:
        raise ExecutionError("This sutra was not assessed as applicable to the input.")
    sanskrit, mathematics, solver, generator = ctx.build_pipeline(assessment.sutra_id)
    try:
        solution = getattr(solver, request.method)(*request.args)
    except Exception as error:  # noqa: BLE001 - reported to the user, never swallowed
        raise ExecutionError(str(error) or type(error).__name__) from error
    if not solution.verification.verified:
        raise ExecutionError("The solver's result did not pass its own verification.")
    try:
        explanation = generator.generate(sanskrit, mathematics, solution)
    except Exception as error:  # noqa: BLE001
        raise ExecutionError(f"The explanation could not be generated: {error}") from error
    return Execution(solution, explanation)
