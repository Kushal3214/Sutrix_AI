from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest

from auto.validation import ValidationResult
from main import METHOD_ORDER, build_pipeline
from ui import auto_solver

MAIN = Path(__file__).parent.parent / "main.py"
LABELS = {sutra_id: label for label, sutra_id in METHOD_ORDER}
ALL_SUTRAS = tuple(f"S{number:02}" for number in range(2, 18))
SUPPORTED_SUTRAS = {"S06", "S09", "S10", "S11", "S16", "S17"}
S13_TEXT = (
    "1/((x+2)(x+3)) + 1/((x+2)(x+4)) = "
    "1/((x+2)(x+5)) + 1/((x+3)(x+4))"
)
SOLVER_CASES = {
    "S02": ("solve", (98, 97)),
    "S03": ("solve", (12, 11)),
    "S04": ("solve", (1234, 112)),
    "S05": ("solve", (25,)),
    "S06": ("solve", (9, 1, 7, 1)),
    "S07": ("solve", (2, 3, 10, 4, 5, 20)),
    "S08": ("solve", (2, 3, 13, 12)),
    "S09": ("solve", (-6, 11, -6)),
    "S10": ("solve", (1, -4, 5, -2)),
    "S11": ("solve", ("(x+7)^4 + (x+5)^4 = 706",)),
    "S12": ("solve", (7,)),
    "S13": ("solve", (S13_TEXT,)),
    "S14": ("solve", (11, 99)),
    "S15": ("solve", (97,)),
    "S16": ("verify_factorization", ("(x+1)(x+2)(x+3)", "x^3+6x^2+11x+6")),
    "S17": ("solve", ("(x+1)(x+2)(x+3)(x+4)", None)),
}
AUTO_CASES = {
    "S06": "3(x+7) = 5(x+7)",
    "S09": "x^3 - 3x^2 - x + 3 = 0",
    "S10": "x^3 - 3x + 2 = 0",
    "S11": "(x+7)^4 + (x+5)^4 = 706",
    "S16": "x^2 - 3x + 2 = 0",
    "S17": "(x+1)(x+2)(x+3)(x+4)",
}


def new_app(page="Solver"):
    app = AppTest.from_file(MAIN, default_timeout=40)
    app.session_state["active_page"] = page
    app.run()
    assert not app.exception
    return app


def make_solution(sutra_id):
    sanskrit, mathematics, solver, generator = build_pipeline(sutra_id)
    method, arguments = SOLVER_CASES[sutra_id]
    solution = getattr(solver, method)(*arguments)
    explanation = generator.generate(sanskrit, mathematics, solution)
    return solution, explanation


def manual_app(sutra_id):
    solution, explanation = make_solution(sutra_id)
    app = AppTest.from_file(MAIN, default_timeout=40)
    app.session_state["active_page"] = "Solver"
    app.session_state["selected_method"] = LABELS[sutra_id]
    app.session_state[f"solution_{sutra_id}"] = solution
    app.session_state[f"explanation_{sutra_id}"] = explanation
    app.session_state["_manual_graph_run_id"] = 1
    app.run()
    assert not app.exception
    return app


def click(app, key):
    next(button for button in app.button if button.key == key).click().run()
    assert not app.exception
    return app


def analyse(app, text):
    app.text_input(key="auto_input").set_value(text)
    next(button for button in app.button if button.label == "Analyse Problem").click().run()
    assert not app.exception
    return app


def solve_auto(app, sutra_id):
    analysis = app.session_state["auto_analysis"]
    if analysis.recommended.sutra_id == sutra_id:
        return click(app, "auto_proceed")
    alternatives = [
        item for item in analysis.applicable if item is not analysis.recommended
    ]
    index = next(
        index for index, item in enumerate(alternatives) if item.sutra_id == sutra_id
    )
    return click(app, f"auto_solve_{index}")


@pytest.mark.parametrize("sutra_id", ALL_SUTRAS)
def test_manual_solver_exposes_graph_only_for_supported_verified_sutras(sutra_id):
    app = manual_app(sutra_id)
    graph_buttons = [button for button in app.button if button.label == "Visualize Solution"]
    assert bool(graph_buttons) == (sutra_id in SUPPORTED_SUTRAS)


def test_manual_solver_requires_solution_verification():
    solution, explanation = make_solution("S10")
    unverified = replace(
        solution,
        verification=replace(solution.verification, verified=False),
    )
    app = AppTest.from_file(MAIN, default_timeout=40)
    app.session_state["active_page"] = "Solver"
    app.session_state["selected_method"] = LABELS["S10"]
    app.session_state["solution_S10"] = unverified
    app.session_state["explanation_S10"] = explanation
    app.run()
    assert not app.exception
    assert "Visualize Solution" not in [button.label for button in app.button]


def test_manual_graph_opens_and_resets_after_input_and_sutra_changes():
    app = manual_app("S10")
    markdown = [item.value for item in app.markdown]
    verified_index = next(index for index, value in enumerate(markdown) if "sx-verified-strip" in value)
    card_index = next(index for index, value in enumerate(markdown) if "Mathematical Visualization" in value)
    assert card_index > verified_index
    assert any(
        "Explore the verified equation or polynomial" in item.value
        for item in app.get("caption")
    )

    click(app, "manual_graph_S10_1_open")
    assert app.session_state["manual_graph_S10_1_shown"] is True
    assert sum(button.label == "Visualize Solution" for button in app.button) == 1
    assert any("f(x) = x^3 - 4*x^2 + 5*x - 2" in item.value for item in app.code)

    for key, value in zip(
        ("operand_a_S10", "operand_b_S10", "operand_c_S10", "operand_d_S10"),
        (1, -6, 9, -4),
    ):
        app.number_input(key=key).set_value(value)
    next(button for button in app.button if button.label == "Solve step-by-step").click().run()
    assert not app.exception
    assert "manual_graph_S10_1_shown" not in app.session_state
    assert any(button.key == "manual_graph_S10_2_open" for button in app.button)

    click(app, "nav_Sutra Library")
    click(app, "library_select_S17")
    assert not app.exception
    assert "manual_graph_S10_2_shown" not in app.session_state
    assert "Visualize Solution" not in [button.label for button in app.button]
    solution, explanation = make_solution("S17")
    app.session_state["solution_S17"] = solution
    app.session_state["explanation_S17"] = explanation
    app.run()
    assert not app.exception
    assert any(button.key == "manual_graph_S17_2_open" for button in app.button)
    click(app, "manual_graph_S17_2_open")
    assert app.session_state["manual_graph_S17_2_shown"] is True
    assert any("f(x) = x^4 + 10*x^3 + 35*x^2 + 50*x + 24" in item.value for item in app.code)


@pytest.mark.parametrize("sutra_id,text", sorted(AUTO_CASES.items()))
def test_auto_solver_requires_verified_supported_solution_and_independent_match(
    sutra_id,
    text,
):
    app = analyse(new_app("Auto Solver"), text)
    app = solve_auto(app, sutra_id)
    assert not app.exception
    assert "Mathematical Validation" in "\n".join(item.value for item in app.markdown)
    assert "Visualize Solution" in [button.label for button in app.button]


def test_auto_solver_graph_is_hidden_when_independent_validation_fails(monkeypatch):
    monkeypatch.setattr(
        auto_solver,
        "validate",
        lambda _item, _explanation: ValidationResult(
            "solver result",
            "different result",
            False,
            "test validation",
        ),
    )
    app = analyse(new_app("Auto Solver"), AUTO_CASES["S10"])
    app = solve_auto(app, "S10")
    assert not app.exception
    assert "Visualize Solution" not in [button.label for button in app.button]


def test_auto_solver_graph_is_hidden_when_solution_verification_fails(monkeypatch):
    execute = auto_solver.runner.execute

    def execute_unverified(item, context):
        execution = execute(item, context)
        solution = replace(
            execution.solution,
            verification=replace(execution.solution.verification, verified=False),
        )
        return SimpleNamespace(solution=solution, explanation=execution.explanation)

    monkeypatch.setattr(auto_solver.runner, "execute", execute_unverified)
    app = analyse(new_app("Auto Solver"), AUTO_CASES["S10"])
    app = solve_auto(app, "S10")
    assert not app.exception
    assert "Visualize Solution" not in [button.label for button in app.button]


def test_auto_graph_state_clears_when_returning_and_analysing_a_new_problem():
    app = analyse(new_app("Auto Solver"), AUTO_CASES["S10"])
    app = solve_auto(app, "S10")
    run_id = app.session_state["auto_run_id"]
    click(app, f"auto_graph_{run_id}_S10_open")
    assert app.session_state[f"auto_graph_{run_id}_S10_shown"] is True

    click(app, "auto_back")
    assert f"auto_graph_{run_id}_S10_shown" not in app.session_state
    click(app, "auto_change")
    app = analyse(app, "98 × 97")
    assert app.session_state["auto_run_id"] == run_id + 1
    assert "Visualize Solution" not in [button.label for button in app.button]
