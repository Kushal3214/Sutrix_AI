from types import SimpleNamespace
from fractions import Fraction
from sympy import symbols

from main import IMPLEMENTED_SUTRA_IDS
from ui import components
from ui.styles import base_css
from solvers import S11Root
from solvers.sopantyadvayamantyam_solver import LinearFactor


def _render_verification(
    monkeypatch,
    sutra_id: str,
    verified: bool = True,
    result: str = "independent-result",
    expression: str = "validation expression",
) -> str:
    markup: list[str] = []
    final_answers = {
        "S07": {"x": 1, "y": 2},
        "S08": {"x": 1, "y": 2},
        "S09": {"roots": (1, 2)},
        "S10": {
            "repeated_factor": "x + 1",
            "multiplicity": 2,
            "residual_factor": "x + 2",
        },
        "S11": {"roots": (1, 2)},
        "S12": {"recurring_decimal": "0.5", "period_length": 1},
    }
    monkeypatch.setattr(
        components.st,
        "markdown",
        lambda value, **kwargs: markup.append(value),
    )
    explanation = SimpleNamespace(
        sutra={"id": sutra_id},
        final_answer=final_answers.get(sutra_id, "sutrix-result"),
        verification={
            "verified": verified,
            "result": result,
            "expression": expression,
        },
    )

    components.render_verification(explanation)
    return "\n".join(markup)


def test_final_answer_renders_short_and_long_values_with_shared_card(
    monkeypatch,
) -> None:
    for sutra_id, final_answer in (
        ("S02", 9506),
        ("S11", {"roots": ("-12345678901234567890", "98765432109876543210")}),
    ):
        markup: list[str] = []
        monkeypatch.setattr(
            components.st,
            "markdown",
            lambda value, **kwargs: markup.append(value),
        )

        components.render_final_answer(
            SimpleNamespace(
                sutra={"id": sutra_id},
                final_answer=final_answer,
            )
        )

        answer_markup = "\n".join(markup)
        assert '<div class="sx-answer">' in answer_markup
        expected_values = (
            (str(final_answer),)
            if sutra_id == "S02"
            else final_answer["roots"]
        )
        assert all(value in answer_markup for value in expected_values)


def test_s09_final_answer_uses_smaller_font_only_for_s09(monkeypatch) -> None:
    css = base_css()
    rendered_markup: dict[str, str] = {}
    final_answers = {
        "S02": 9506,
        "S09": {"roots": (-3, 1, 5)},
        "S11": {"roots": (-3, 1, 5)},
    }

    for sutra_id, final_answer in final_answers.items():
        markup: list[str] = []
        monkeypatch.setattr(
            components.st,
            "markdown",
            lambda value, **kwargs: markup.append(value),
        )
        components.render_final_answer(
            SimpleNamespace(
                sutra={"id": sutra_id},
                final_answer=final_answer,
            )
        )
        rendered_markup[sutra_id] = "\n".join(markup)

    assert '<div class="sx-answer-value sx-answer-value-s09">' in rendered_markup["S09"]
    assert "sx-answer-value-s09" not in rendered_markup["S02"]
    assert "sx-answer-value-s09" not in rendered_markup["S11"]
    assert ".sx-answer-value-s09 { font-size: clamp(1.1rem, 2.5vw, 1.6rem); }" in css


def test_verification_heading_and_rows_are_consistent_for_all_sutras(
    monkeypatch,
) -> None:
    for sutra_id in IMPLEMENTED_SUTRA_IDS:
        markup = _render_verification(monkeypatch, sutra_id)

        assert "Mathematical Validation" in markup
        assert "Cross-check with an independently computed result" in markup
        assert "Sutrix AI (using sutra)" in markup
        assert "Mathematical validation" in markup
        assert "independent-result" in markup
        assert "sx-match-yes\">✓ Yes" in markup
        assert "sx-verified-strip" in markup


def test_verification_displays_mismatch_without_changing_result_values(
    monkeypatch,
) -> None:
    markup = _render_verification(monkeypatch, "S02", verified=False)

    assert "Sutrix AI (using sutra)</td><td class='sx-val-accent'>sutrix-result" in markup
    assert "Mathematical validation</td><td class='sx-val-accent'>independent-result" in markup
    assert "sx-match-no\">✗ No" in markup
    assert "sx-not-verified-strip" in markup
    assert "Verification did not match: validation expression" in markup


def test_long_validation_values_and_verified_message_use_wrapping_styles(
    monkeypatch,
) -> None:
    long_result = "1234567890" * 30
    long_expression = "substitute(" + "9876543210" * 50 + ")"
    markup = _render_verification(
        monkeypatch,
        "S02",
        result=long_result,
        expression=long_expression,
    )
    css = base_css()

    assert "sx-validation-table" in markup
    assert long_result in markup
    assert f"Verified via: {long_expression}" in markup
    assert ".sx-validation-table { table-layout: fixed; }" in css
    assert ".sx-validation-table td { max-width: 100%; overflow-wrap: anywhere;" in css
    assert ".sx-verified-strip {" in css
    assert "line-height: 1.5;" in css
    assert "overflow-wrap: anywhere;" in css


def test_display_formatter_handles_nested_values_and_exact_roots() -> None:
    roots = (
        Fraction(-2),
        Fraction(-10),
        S11Root("-6 + sqrt(-22)", complex(-6, 22**0.5)),
        S11Root("-6 - sqrt(-22)", complex(-6, -(22**0.5))),
    )

    assert components.format_display_value(Fraction(-13, 3)) == "-13/3"
    assert components.format_display_value(LinearFactor(1, 2)) == "x + 2"
    assert components.format_display_value({"checks": (True, False), "count": 2}) == (
        "Checks: Yes, No; Count: 2"
    )
    assert components.format_display_value(roots) == (
        "-2, -10, -6 + i√22, -6 - i√22"
    )
    x = symbols("x")
    assert components.format_display_value(x**2 + Fraction(1, 2)) == "x^2 + 1/2"


def test_s11_final_answer_separates_real_and_complex_roots(monkeypatch) -> None:
    markup: list[str] = []
    monkeypatch.setattr(
        components.st,
        "markdown",
        lambda value, **kwargs: markup.append(value),
    )
    roots = (
        Fraction(-2),
        Fraction(-10),
        S11Root("-6 + sqrt(-22)", complex(-6, 22**0.5)),
        S11Root("-6 - sqrt(-22)", complex(-6, -(22**0.5))),
    )

    components.render_final_answer(
        SimpleNamespace(sutra={"id": "S11"}, final_answer={"roots": roots})
    )
    rendered = "\n".join(markup)

    assert "Real roots: -2, -10" in rendered
    assert "Complex roots: -6 + i√22, -6 - i√22" in rendered
    assert "S11Root(" not in rendered
    assert "Fraction(" not in rendered
    assert "sx-answer-value-compact" in rendered


def test_nested_validation_values_are_readable_and_contained(monkeypatch) -> None:
    markup: list[str] = []
    monkeypatch.setattr(
        components.st,
        "markdown",
        lambda value, **kwargs: markup.append(value),
    )
    result = {
        "factorization_matches": True,
        "relationship_checks": (True, False),
    }
    explanation = SimpleNamespace(
        sutra={"id": "S17"},
        final_answer="Verified factor relationships",
        verification={
            "verified": True,
            "result": result,
            "expression": " × ".join(f"(x + {index})" for index in range(20)),
        },
    )

    components.render_verification(explanation)
    rendered = "\n".join(markup)
    css = base_css()

    assert "Factorization matches: Yes" in rendered
    assert "Relationship checks: Yes, No" in rendered
    assert "True" not in rendered
    assert "sx-validation-table" in rendered
    assert "overflow-wrap: anywhere;" in css
    assert "min-width: 0;" in css


def test_step_markup_keeps_long_text_in_separate_wrappable_areas(monkeypatch) -> None:
    markup: list[str] = []
    monkeypatch.setattr(
        components.st,
        "markdown",
        lambda value, **kwargs: markup.append(value),
    )
    step = SimpleNamespace(
        step_number=1,
        title="A very long step title " * 8,
        explanation="A long explanation " * 15,
    )

    components.render_steps(
        SimpleNamespace(steps=(step,)),
        lambda _: ("x^2 + " + " + ".join(["1/3"] * 40) + " <unsafe>", "1/3, " * 20),
    )
    rendered = "\n".join(markup)
    css = base_css()

    assert "sx-step-title" in rendered
    assert "sx-step-expr" in rendered
    assert "sx-step-tag" in rendered
    assert "&lt;unsafe&gt;" in rendered
    assert "<unsafe>" not in rendered
    assert ".sx-step-top { align-items: flex-start; display: flex; flex-wrap: wrap;" in css
    assert ".sx-step-expr { color: var(--ink);" in css
