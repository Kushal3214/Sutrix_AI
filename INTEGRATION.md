# SutrixAI Option C — Verified Solution Graphs

The shared `ui.solution_graph` adapter is connected to both the Manual Solver
and Auto Solver. It consumes structured `Solution` data only, never parses
explanations or user-entered expressions, and does not invoke or change a
solver.

## Eligibility

The graph button is available after a verified result for:

- **S06:** graphs the exact difference between the two sides of the verified
  common-factor linear equation.
- **S09:** graphs the exact cubic whose roots were returned and verified.
- **S10:** graphs the verified cubic using its descending coefficients.
- **S11:** expands the parsed symmetric biquadratic parameters into its exact
  quartic polynomial, then graphs that polynomial.
- **S16:** graphs the exact polynomial from a coefficient-sum check,
  factorization verification, or known-factor completion.
- **S17:** graphs the verified product polynomial using its ascending
  coefficients.

Other Sutras do not currently expose a supported one-variable polynomial
expression. In particular, systems of equations and rational equations need
purpose-built adapters; ordinary arithmetic is not graphable. No unsupported
operation is inferred from explanation text or incidental numeric results.

The graph and its first derivative are sampled from the solver-produced exact
polynomial coefficients. Inputs are bounded to degree 12, 601 samples,
coefficients up to `10^12`, and x-ranges within `[-100, 100]`. Auto Solver
also requires its independent validation result to match before exposing the
button. Graph widget state is cleared when an analysis, result, or Sutra
selection changes.

## Dependency and validation

Plotly is declared in `requirements.txt` as `plotly>=5.20,<7` and imported
only when the user opens a supported graph.

Run focused tests with:

```powershell
python -m pytest tests/test_solution_graph.py tests/test_solution_graph_integration.py -q
```

Run the complete suite with:

```powershell
python -m pytest -q
```

For a manual UI check, solve supported S06, S09, S10, S11, S16, and S17
examples in both workflows, open **Visualize Solution**, and inspect the
displayed expression and plot. Confirm the button is absent for ordinary
arithmetic, unverified outputs, and Auto Solver results that fail independent
validation.
