from math import isfinite
from types import SimpleNamespace

import pytest
import sympy

from main import build_pipeline
from ui.solution_graph import graph_data_from_solution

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


def solve_case(sutra_id):
    _, _, solver, _ = build_pipeline(sutra_id)
    method, arguments = SOLVER_CASES[sutra_id]
    return getattr(solver, method)(*arguments)


@pytest.fixture(scope="module")
def solutions():
    return {sutra_id: solve_case(sutra_id) for sutra_id in ALL_SUTRAS}


@pytest.mark.parametrize("sutra_id", ALL_SUTRAS)
def test_graph_eligibility_and_numeric_samples_cover_all_sutras(sutra_id, solutions):
    solution = solutions[sutra_id]
    assert solution.verification.verified is True
    data = graph_data_from_solution(solution)
    assert (data is not None) == (sutra_id in SUPPORTED_SUTRAS)
    if data is not None:
        assert len(data.x) == len(data.y) == len(data.derivative) == 201
        assert all(isfinite(value) for value in data.x)
        assert all(value is None or isfinite(value) for value in data.y)
        assert all(value is None or isfinite(value) for value in data.derivative)


@pytest.mark.parametrize("sutra_id", sorted(SUPPORTED_SUTRAS))
def test_graph_samples_represent_the_exact_structured_expression(sutra_id, solutions):
    solution = solutions[sutra_id]
    data = graph_data_from_solution(solution)
    x = sympy.Symbol("x")
    plotted = sympy.sympify(data.expression.replace("^", "**"), locals={"x": x})
    normalization = solution.normalization

    if sutra_id == "S06":
        expected = (
            normalization["left_coefficient"] * (x + normalization["left_constant"])
            - normalization["right_coefficient"] * (x + normalization["right_constant"])
        )
    elif sutra_id == "S09":
        expected = (
            x**3
            + normalization["coefficient_a"] * x**2
            + normalization["coefficient_b"] * x
            + normalization["constant_c"]
        )
    elif sutra_id == "S10":
        expected = sympy.Poly.from_list(solution.polynomial_coefficients, x).as_expr()
    elif sutra_id == "S11":
        m, n, p = solution.s11_parameters
        expected = (x + m + n) ** 4 + (x + m - n) ** 4 - p
    elif sutra_id == "S16":
        expected = sympy.Poly.from_list(
            normalization["polynomial_coefficients"],
            x,
        ).as_expr()
    else:
        expected = sum(
            coefficient * x**degree
            for degree, coefficient in enumerate(normalization["factor_product"])
        )

    assert sympy.expand(plotted - expected) == 0
    derivative = sympy.diff(expected, x)
    for sample_x, sample_y, sample_derivative in zip(data.x, data.y, data.derivative):
        if sample_y is not None:
            assert sample_y == pytest.approx(float(expected.subs(x, sample_x)))
        if sample_derivative is not None:
            assert sample_derivative == pytest.approx(float(derivative.subs(x, sample_x)))


@pytest.mark.parametrize(
    "method, arguments",
    [
        ("coefficient_sum_check", ("x^2 - 3x + 2",)),
        ("verify_factorization", ("(x+1)(x+2)(x+3)", "x^3+6x^2+11x+6")),
        ("complete_known_factor", ("x^3+6x^2+11x+6", "x+1")),
    ],
)
def test_all_s16_polynomial_operations_use_the_verified_polynomial(method, arguments):
    _, _, solver, _ = build_pipeline("S16")
    solution = getattr(solver, method)(*arguments)
    data = graph_data_from_solution(solution)
    assert solution.verification.verified is True
    assert data is not None
    assert data.method.startswith("S16")


def test_graph_is_suppressed_for_unverified_wrong_sutra_and_arithmetic_results(solutions):
    unverified = SimpleNamespace(
        sutra_id="S10",
        operation=solutions["S10"].operation,
        verification=SimpleNamespace(verified=False),
        polynomial_coefficients=solutions["S10"].polynomial_coefficients,
    )
    wrong_sutra = SimpleNamespace(
        sutra_id="S02",
        operation=solutions["S10"].operation,
        verification=SimpleNamespace(verified=True),
        polynomial_coefficients=solutions["S10"].polynomial_coefficients,
    )
    assert graph_data_from_solution(unverified) is None
    assert graph_data_from_solution(wrong_sutra) is None
    assert graph_data_from_solution(solutions["S02"]) is None


@pytest.mark.parametrize(
    "coefficients",
    [
        (1, "invalid", 3, -1),
        (1, 1.5, 2),
        (1, True, 2),
        (1,) * 14,
    ],
)
def test_malformed_or_unsafe_coefficients_are_rejected(coefficients):
    invalid = SimpleNamespace(
        sutra_id="S10",
        operation="successive_differentiation_repeated_factor_detection",
        verification=SimpleNamespace(verified=True),
        polynomial_coefficients=coefficients,
    )
    assert graph_data_from_solution(invalid) is None


def test_invalid_ranges_and_sample_counts_are_rejected(solutions):
    solution = solutions["S10"]
    with pytest.raises(ValueError):
        graph_data_from_solution(solution, x_min=5, x_max=1)
    with pytest.raises(ValueError):
        graph_data_from_solution(solution, x_min=float("nan"))
    with pytest.raises(ValueError):
        graph_data_from_solution(solution, x_min="left")
    with pytest.raises(ValueError):
        graph_data_from_solution(solution, x_min=10**1000)
    with pytest.raises(ValueError):
        graph_data_from_solution(solution, points=1000000)


def test_s11_and_s17_use_their_exact_structured_polynomial_coefficients(solutions):
    s11 = graph_data_from_solution(solutions["S11"])
    s17 = graph_data_from_solution(solutions["S17"])
    assert s11.expression == "2*x^4 + 48*x^3 + 444*x^2 + 1872*x + 2320"
    assert s17.expression == "x^4 + 10*x^3 + 35*x^2 + 50*x + 24"
