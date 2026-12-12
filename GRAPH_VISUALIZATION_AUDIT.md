# SutrixAI Graph Visualization Audit

## Summary

All 16 registered Sutras and their structured solver outputs were audited.
Six support a verified single-variable graph with the current adapter, three
could be supported by dedicated adapters, and seven do not have a meaningful
coordinate graph for their current operation. No graph integration failures
remain in automated checks.

| Sutra ID | Sutra Name | Mathematical Operation | Graph Applicable? | Button Status | Graph Correctness | Action Required |
|---|---|---|---|---|---|---|
| S02 | Nikhilam Navatashcaramam Dashatah | Base-complement multiplication | Not applicable | Absent | The result is a discrete product, not a variable function. | None |
| S03 | Ūrdhva-Tiryagbhyām | Vertical-and-crosswise multiplication | Not applicable | Absent | The result is a discrete product, not a variable function. | None |
| S04 | Parāvartya Yojayet | Integer division with quotient and remainder | Not applicable | Absent | Quotient/remainder output does not define a useful single-variable curve. | None |
| S05 | Ekādhikena Pūrveṇa | Squaring numbers ending in five | Not applicable | Absent | A computed square alone is not a variable function. | None |
| S06 | Śūnyam Sāmyasamuccaye | Common-factor linear equation | Supported | Shown after verification in Manual and Auto Solver | Plots the exact structured left-minus-right equation and its derivative; its verified root lies on the zero set. | None |
| S07 | Anurupye Shunyamanyat | Simultaneous two-variable linear equations | Potentially supported | Absent | Meaningful lines and their intersection require a multi-line, two-variable adapter. | Add a safe system adapter if desired. |
| S08 | Sankalana-Vyavakalanabhyam | Simultaneous two-variable linear equations | Potentially supported | Absent | Meaningful lines and their intersection require a multi-line, two-variable adapter. | Add a safe system adapter if desired. |
| S09 | Pūrṇāpūrṇābhyām | Cubic completion and roots | Supported | Shown after verification in Manual and Auto Solver | Plots the exact monic cubic reconstructed from structured coefficients; returned roots are tested against the polynomial. | None |
| S10 | Calana-Kalanābhyām | Repeated linear factor detection by differentiation | Supported | Shown after verification in Manual and Auto Solver | Uses the solver's descending polynomial coefficients and derives the first derivative from them. | None |
| S11 | Vyaṣṭi-Samaṣṭi | Symmetric biquadratic equation | Supported | Shown after verification in Manual and Auto Solver | Expands the exact parsed `(m,n,p)` parameters into the quartic equation difference and plots its derivative. | None |
| S12 | Śeṣāṇyaṅkena Carameṇa | Recurring decimal generation | Not applicable | Absent | Repeating digits and period length do not define a useful coordinate graph. | None |
| S13 | Sopāntyadvayamantyam | Reciprocal rational equation | Potentially supported | Absent | A rational-function graph is meaningful, but requires exact pole/domain handling. | Add a domain- and pole-safe adapter if desired. |
| S14 | Ekanyūnena Pūrveṇa | Multiplication by an all-nines number | Not applicable | Absent | The result is a discrete product, not a variable function. | None |
| S15 | Yāvadūnam | Near-base squaring/cubing | Not applicable | Absent | A computed power alone is not a variable function. | None |
| S16 | Guṇitasamuccayaḥ | Polynomial coefficient-sum, factorization, and known-factor verification | Supported | Shown after verification in Manual and Auto Solver | Uses the exact structured polynomial coefficients; unsupported degree or unsafe coefficients are rejected. | None |
| S17 | Guṇakasamuccayaḥ | Differential relationship of supplied polynomial factors | Supported | Shown after verification in Manual and Auto Solver | Uses the verified factor-product coefficients in their stored ascending order. | None |

## Counts and integration

- **Sutras audited:** 16
- **Supported graphs:** 6 (S06, S09, S10, S11, S16, S17)
- **Potentially supported:** 3 (S07, S08, S13)
- **Not applicable:** 7
- **Integration failures in automated checks:** 0

Manual Solver receives a graph button only when both the explanation and
structured `Solution` report successful verification. Auto Solver additionally
requires the independent validation result to match. Neither workflow passes
explanation text or raw input to the graph adapter. Graph widget state is
cleared on a new Manual Solver submission, Sutra switch, Auto analysis, or
return to Auto recommendations.

## Tests and verification evidence

Automated checks executed:

- `python -m pytest tests/test_solution_graph.py tests/test_solution_graph_integration.py -q` — **59 passed**.
- `python -m pytest -q` — **769 passed**.
- The parameterized graph tests construct verified examples for all 16
  registered Sutras and check button eligibility, finite plotting data, and
  exact polynomial/derivative agreement for supported methods.
- Streamlit AppTest covers Manual Solver eligibility for all 16 Sutras,
  Auto Solver rendering for the six supported methods, graph opening, state
  reset after changed input/Sutra/problem, and graph suppression when either
  solver verification or independent Auto validation fails.

These are automated app-rendering checks. A separate manual browser session
was **not** performed; visual inspection at different viewport sizes,
interactive hover behavior, and deployment-specific rendering remain manual
checks.

## Limitations

- S07/S08 need a two-dimensional system adapter to display both lines and a
  verified intersection.
- S13 needs rational-function plotting with explicit domain and pole handling.
- Current graphs show a polynomial or equation difference and its first
  derivative; they do not add root markers or claim additional Sutra results.
- Graphs are bounded to degree 12, coefficient magnitude `10^12`, at most 601
  samples, and x-values within `[-100, 100]`.
- Plotly must be installed from the updated `requirements.txt`.
