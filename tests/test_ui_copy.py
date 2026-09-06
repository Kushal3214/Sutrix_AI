from main import build_pipeline
from ui.copy import build_result_summary


def test_build_result_summary_contains_core_sections() -> None:
    sanskrit, mathematics, solver, generator = build_pipeline("S02")
    solution = solver.solve(98, 97)
    explanation = generator.generate(sanskrit, mathematics, solution)

    summary = build_result_summary(explanation)

    assert "Nikhilam" in summary or sanskrit.sutra in summary
    assert "Why this method applies:" in summary
    assert "Steps:" in summary
    assert "Understanding the sutra:" in summary
    assert "Final answer: 9506" in summary
    assert "Independent verification" in summary


def test_build_result_summary_formats_division_result() -> None:
    sanskrit, mathematics, solver, generator = build_pipeline("S04")
    solution = solver.solve(1234, 112)
    explanation = generator.generate(sanskrit, mathematics, solution)

    summary = build_result_summary(explanation)

    assert "Quotient = 11, Remainder = 2" in summary
