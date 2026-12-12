"""Optional, read-only visualization of verified SutrixAI polynomial solutions.

This module never parses user-entered mathematics and never calls a solver.
It adapts exact, structured solver outputs into bounded polynomial samples.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from typing import Any

_MAX_DEGREE = 12
_MAX_POINTS = 601
_MAX_COEFFICIENT = 10**12


@dataclass(frozen=True)
class GraphData:
    expression: str
    x: tuple[float, ...]
    y: tuple[float | None, ...]
    derivative: tuple[float | None, ...]
    method: str
    function_label: str


def _as_coefficients(values: Any, *, ascending: bool) -> tuple[Fraction, ...] | None:
    if not isinstance(values, (tuple, list)) or not 1 <= len(values) <= _MAX_DEGREE + 1:
        return None
    if any(isinstance(value, bool) or not isinstance(value, (int, Fraction)) for value in values):
        return None
    try:
        coeffs = tuple(Fraction(value) for value in values)
    except (TypeError, ValueError, ZeroDivisionError, OverflowError):
        return None
    if not ascending:
        coeffs = coeffs[::-1]
    while len(coeffs) > 1 and coeffs[-1] == 0:
        coeffs = coeffs[:-1]
    if any(
        abs(value.numerator) > _MAX_COEFFICIENT
        or value.denominator > _MAX_COEFFICIENT
        for value in coeffs
    ):
        return None
    return coeffs


def _evaluate(coeffs: tuple[Fraction, ...], x: float) -> float | None:
    result = 0.0
    for coeff in reversed(coeffs):
        result = result * x + float(coeff)
        if not isfinite(result) or abs(result) > _MAX_COEFFICIENT:
            return None
    return result


def _format_polynomial(coeffs: tuple[Fraction, ...]) -> str:
    terms = []
    for degree in range(len(coeffs) - 1, -1, -1):
        value = coeffs[degree]
        if value == 0:
            continue
        sign = "-" if value < 0 else "+"
        magnitude = abs(value)
        coefficient = (
            str(magnitude.numerator)
            if magnitude.denominator == 1
            else f"{magnitude.numerator}/{magnitude.denominator}"
        )
        if degree:
            variable = "x" if degree == 1 else f"x^{degree}"
            term = variable if magnitude == 1 else f"{coefficient}*{variable}"
        else:
            term = coefficient
        terms.append((sign, term))
    if not terms:
        return "0"
    first_sign, first_term = terms[0]
    expression = f"-{first_term}" if first_sign == "-" else first_term
    for sign, term in terms[1:]:
        expression += f" {sign} {term}"
    return expression


def _supported_polynomial(solution: Any) -> tuple[tuple[Fraction, ...], str, str] | None:
    sutra_id = getattr(solution, "sutra_id", None)
    operation = getattr(solution, "operation", None)
    normalization = getattr(solution, "normalization", {})
    if not isinstance(normalization, Mapping):
        normalization = {}

    if sutra_id == "S06" and operation == "linear_equation":
        try:
            values = _as_coefficients(
                (
                    normalization["left_coefficient"],
                    normalization["left_constant"],
                    normalization["right_coefficient"],
                    normalization["right_constant"],
                ),
                ascending=True,
            )
            if values is None:
                return None
            left_coefficient, left_constant, right_coefficient, right_constant = values
            coefficients = (
                left_coefficient * left_constant - right_coefficient * right_constant,
                left_coefficient - right_coefficient,
            )
        except (KeyError, TypeError):
            return None
        result = _as_coefficients(coefficients, ascending=True)
        return (result, "S06 · Śūnyam Sāmyasamuccaye", "Equation difference") if result else None

    if sutra_id == "S09" and operation == "cubic_completion":
        try:
            coefficients = (
                1,
                normalization["coefficient_a"],
                normalization["coefficient_b"],
                normalization["constant_c"],
            )
        except KeyError:
            return None
        result = _as_coefficients(coefficients, ascending=False)
        return (result, "S09 · Pūrṇāpūrṇābhyām", "Polynomial") if result else None

    if sutra_id == "S10" and operation == "successive_differentiation_repeated_factor_detection":
        result = _as_coefficients(
            getattr(solution, "polynomial_coefficients", ()),
            ascending=False,
        )
        return (result, "S10 · Cālana-Kalanābhyām", "Polynomial") if result else None

    if sutra_id == "S11" and operation == "symmetric_biquadratic":
        parameters = _as_coefficients(
            getattr(solution, "s11_parameters", ()),
            ascending=True,
        )
        if parameters is None or len(parameters) != 3:
            return None
        m, n, p = parameters
        coefficients = (
            2 * m**4 + 12 * m**2 * n**2 + 2 * n**4 - p,
            8 * m**3 + 24 * m * n**2,
            12 * m**2 + 12 * n**2,
            8 * m,
            2,
        )
        result = _as_coefficients(coefficients, ascending=True)
        return (result, "S11 · Vyasti-Samasti", "Polynomial") if result else None

    s16_operations = {
        "gunitasamuccaya_coefficient_sum_check",
        "gunitasamuccaya_factorization_verification",
        "gunitasamuccaya_known_factor_completion",
    }
    if sutra_id == "S16" and operation in s16_operations:
        result = _as_coefficients(
            normalization.get("polynomial_coefficients", ()),
            ascending=False,
        )
        return (result, "S16 · Gunitasamuccayaḥ", "Polynomial") if result else None

    if sutra_id == "S17" and operation == "successive_differential_factor_relationship":
        result = _as_coefficients(
            normalization.get("factor_product", ()),
            ascending=True,
        )
        return (result, "S17 · Guṇakasamuccayaḥ", "Polynomial") if result else None

    return None


def graph_data_from_solution(
    solution: Any,
    *,
    x_min: float = -5,
    x_max: float = 5,
    points: int = 201,
) -> GraphData | None:
    """Return bounded chart data only for verified, supported solver outputs."""
    if getattr(getattr(solution, "verification", None), "verified", False) is not True:
        return None
    supported = _supported_polynomial(solution)
    if supported is None:
        return None
    coeffs, method, function_label = supported
    if len(coeffs) < 2 or coeffs[-1] == 0:
        return None
    if not isinstance(points, int) or isinstance(points, bool) or not 21 <= points <= _MAX_POINTS:
        raise ValueError("points must be an integer from 21 to 601")
    try:
        valid_range = (
            not isinstance(x_min, bool)
            and not isinstance(x_max, bool)
            and isinstance(x_min, (int, float))
            and isinstance(x_max, (int, float))
            and isfinite(x_min)
            and isfinite(x_max)
            and -100 <= x_min < x_max <= 100
        )
    except (OverflowError, TypeError, ValueError):
        valid_range = False
    if not valid_range:
        raise ValueError("Graph range must be finite, increasing, and inside [-100, 100]")
    derivative = tuple((degree + 1) * coeffs[degree + 1] for degree in range(len(coeffs) - 1))
    xs = tuple(x_min + (x_max - x_min) * i / (points - 1) for i in range(points))
    ys = tuple(_evaluate(coeffs, x) for x in xs)
    derivatives = tuple(_evaluate(derivative, x) for x in xs)
    if all(value is None for value in ys):
        return None
    return GraphData(
        _format_polynomial(coeffs),
        xs,
        ys,
        derivatives,
        method,
        function_label,
    )


def clear_solution_graph_state(prefix: str) -> None:
    """Remove only graph-widget state belonging to a particular workflow."""
    if not prefix:
        raise ValueError("A graph state prefix is required")
    import streamlit as st

    for key in list(st.session_state.keys()):
        if key.startswith(prefix):
            del st.session_state[key]


def render_solution_graph_entry(solution: Any, *, key: str = "sutrix_graph") -> bool:
    """Render a compact, verified-result entry card and remember an open request."""
    data = graph_data_from_solution(solution)
    if data is None:
        return False
    import streamlit as st

    with st.container(border=True, key=f"{key}_entry_card"):
        st.markdown("#### Mathematical Visualization")
        st.caption("Explore the verified equation or polynomial and its first derivative.")
        with st.container(width=210):
            if st.button(
                "Visualize Solution",
                key=f"{key}_open",
                width="stretch",
            ):
                st.session_state[f"{key}_shown"] = True
    return True


def render_solution_graph_workspace(solution: Any, *, key: str = "sutrix_graph") -> bool:
    """Render the full-width graph workspace after its entry card has been opened."""
    data = graph_data_from_solution(solution)
    if data is None:
        return False
    import streamlit as st

    if not st.session_state.get(f"{key}_shown", False):
        return False
    import plotly.graph_objects as go

    with st.container(border=True):
        st.subheader("Solution Graph")
        st.caption(f"{data.method} · Verified {data.function_label.lower()} and first derivative")
        st.code(f"f(x) = {data.expression}", language=None)
        c1, c2 = st.columns(2)
        with c1:
            xmin = st.number_input(
                "X minimum",
                min_value=-100.0,
                max_value=99.0,
                value=-5.0,
                key=f"{key}_xmin",
            )
        with c2:
            xmax = st.number_input(
                "X maximum",
                min_value=-99.0,
                max_value=100.0,
                value=5.0,
                key=f"{key}_xmax",
            )
        if xmin >= xmax:
            st.warning("Choose an X maximum larger than X minimum.")
            return True
        data = graph_data_from_solution(solution, x_min=xmin, x_max=xmax)
        if data is None:
            st.info("A graph is not available for this result and range.")
            return True
        figure = go.Figure()
        figure.add_trace(
            go.Scatter(
                x=data.x,
                y=data.y,
                mode="lines",
                name="f(x)",
                line={"color": "#07886F", "width": 3},
            )
        )
        figure.add_trace(
            go.Scatter(
                x=data.x,
                y=data.derivative,
                mode="lines",
                name="f'(x)",
                line={"color": "#7C56C2", "width": 2},
            )
        )
        figure.update_layout(
            template="plotly_white",
            xaxis_title="x",
            yaxis_title="Value",
            height=440,
            margin={"l": 18, "r": 18, "t": 25, "b": 15},
            hovermode="x unified",
        )
        st.plotly_chart(figure, width="stretch", key=f"{key}_chart")
        st.caption(
            "Plots illustrate the verified equation or polynomial and its derivative; "
            "curves are sampled, not additional Sutra solutions."
        )
    return True


def render_solution_graph(solution: Any, *, key: str = "sutrix_graph") -> bool:
    """Render the graph entry and, when opened, its full-width workspace."""
    if not render_solution_graph_entry(solution, key=key):
        return False
    render_solution_graph_workspace(solution, key=key)
    return True
