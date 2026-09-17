"""Plain-text formatting helpers for the Copy / Share actions.

These functions only reformat fields already present on an
`Explanation` object (from the existing `explanation` package). They
never compute, infer, or invent new values.
"""

from __future__ import annotations

from explanation import Explanation


def _final_answer_text(explanation: Explanation) -> str:
    final_answer = explanation.final_answer
    if explanation.sutra["id"] == "S10":
        return (
            f"Repeated factor = {final_answer['repeated_factor']}, "
            f"Multiplicity = {final_answer['multiplicity']}, "
            f"Residual factor = {final_answer['residual_factor']}"
        )
    if explanation.sutra["id"] in {"S09", "S11"}:
        return f"roots = {final_answer['roots']}"
    if explanation.sutra["id"] in {"S07", "S08"}:
        return f"x = {final_answer['x']}, y = {final_answer['y']}"
    if explanation.sutra["id"] == "S12":
        return (
            f"Recurring decimal = {final_answer['recurring_decimal']}, "
            f"Period length = {final_answer['period_length']}, "
            f"Caramāṅka = {final_answer['caramanka']}"
        )
    if isinstance(final_answer, dict):
        return f"Quotient = {final_answer['quotient']}, Remainder = {final_answer['remainder']}"
    if explanation.sutra["id"] in {"S06", "S13"}:
        return f"x = {final_answer}"
    return str(final_answer)


def build_result_summary(explanation: Explanation) -> str:
    """Build a plain-text summary of a solved explanation for copy/share."""
    lines: list[str] = []
    sutra = explanation.sutra
    lines.append(f"Sutrix AI — {sutra['name']} ({sutra['transliteration']})")
    lines.append(f"\"{sutra['sanskrit']}\" — {sutra['literal_meaning']}")
    lines.append("")
    lines.append("Why this method applies:")
    lines.append(explanation.applicability["explanation"])
    lines.append("")
    lines.append("Steps:")
    for step in explanation.steps:
        lines.append(f"  {step.step_number}. {step.title}: {step.expression}")
        if step.explanation:
            lines.append(f"     {step.explanation}")
    lines.append("")
    lines.append("Understanding the sutra:")
    lines.append(explanation.principle["text"])
    lines.append("")
    lines.append(f"Final answer: {_final_answer_text(explanation)}")
    verification = explanation.verification
    status = "verified" if verification["verified"] else "not verified"
    lines.append(f"Independent verification ({status}): {verification['expression']}")
    return "\n".join(lines)
