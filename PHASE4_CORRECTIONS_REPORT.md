# Phase 4 Mathematical Reliability Corrections

## Summary

Evidence-supported corrections were made for S15 applicability, S16/S17
secondary validation, and S11 numerical residual checks. No recommendation
ranking logic or mathematical formula changed; S15's existing documented
applicability gate is now enforced symmetrically. S16/S17 solver algorithms
were not changed. This report does not claim complete mathematical correctness.

## Task 4.1 - S15 Yavadunam applicability

### Root cause and change

The knowledge record specifies the symmetric implementation bound
`abs(N - B) <= B / 2`, but `YavadunamSolver.validate_applicability` applied
that bound only when `N > B`. Below-base values outside the same bound were
therefore accepted. Manual and Auto Solver use this shared validation path.

The check is now symmetric, and its error message describes absolute
deviation. The square/cube formulas and exact result verification are
unchanged. Tests cover exact boundary values and the immediately excluded
integer values on both sides for bases 10 and 100. Auto tests also compare its
S15 applicability with the Manual Solver dispatcher.

### Reproductions

| Input N | Selected base B | Before | After | Reason |
|---:|---:|---|---|---|
| 1 | 10 | Accepted | Rejected | Deviation 9 exceeds 5 |
| 4 | 10 | Rejected | Rejected | Deviation 6 exceeds 5 |
| 5 | 10 | Accepted | Accepted | Exact lower boundary |
| 15 | 10 | Accepted | Accepted | Exact upper boundary |
| 16 | 10 | Rejected | Rejected | Deviation 6 exceeds 5 |
| 450 | 1000 | Accepted | Rejected | Deviation 550 exceeds 500 |
| 49 / 151 | 100 | Rejected | Rejected | Deviation 51 exceeds 50 |
| 50 / 150 | 100 | Accepted | Accepted | Exact half-base boundary |

`25^2` and `25 x 25` were previously offered to S15. The selected base is
100 and the deviation is 75, so S15 is now excluded by the recorded contract;
S05 remains the recommendation. This changes applicability, not the exact
arithmetic result those expressions have under ordinary exponentiation.

### Files changed

- `solvers/yavadunam_solver.py`
- `tests/test_yavadunam_solver.py`
- `tests/test_auto_engine.py`
- `tests/test_auto_robustness.py`

## Task 4.2 - S16/S17 secondary validation

### Root cause and change

- S16 coefficient-sum validation previously inferred factor indicators from
  answer phrases but did not check the displayed numeric coefficient sum.
- S17's check covered limited expansion/degree conditions, not every
  structured derivative and factor-relationship claim.

The secondary validator now reads the existing `Assessment.solution`
normalization and independently evaluates S16 polynomials at 1 and -1,
recomputes factorization checks, or performs exact polynomial division as
appropriate. For S17 it compares the requested product and polynomial against
the structured expansion and independently differentiates the product for
each recorded order, comparing the result with structured derivative and
factor-relationship fields. Missing structured data returns an indeterminate
result rather than a pass. No analysis is recomputed and no solver algorithm
or recommendation gate was changed.

The Auto Solver labels the value as an "Independent result" and states only
that the listed independent check passed; it no longer claims that the whole
solution is correct based on that check alone.

Regression tests forge an incorrect S16 displayed sum, S17 derivative and
relationship coefficients, and S17 expanded/supplied polynomial fields.

### Files changed

- `auto/validation.py`
- `ui/auto_solver.py` (validation wording only; this file also contains
  pre-existing UI work)
- `tests/test_auto_validation_fallback.py`
- `tests/test_auto_ui_workflow.py` (validation wording test only; this file
  also contains pre-existing UI tests)

## Task 4.3 - S11 numerical reliability

### Root cause and change

S11 constructs irrational roots as binary64 complex values and rejected any
substitution residual above a fixed absolute `1e-8`. For
`(x+1)^4 + (x-1)^4 = 10^20`, the computed roots matched the independent SymPy
roots to double precision, but the largest absolute residual was 32,768
(relative to the equation scale, approximately `3.28e-16`), so the solver
incorrectly rejected the solution.

The solver now checks finite values and uses a scale-aware residual tolerance.
The Auto secondary check uses the original symmetric terms for its scaled
residual and relative root-set comparison instead of a fixed absolute
root-distance threshold. This remains approximate numerical verification, not
an exact proof.

The large-magnitude case is now independently checked against SymPy. A
separate ill-conditioned case with middle offset `10^16` and centered roots
near `+/-1` still raises `VerificationError`: binary64 cannot distinguish
those returned x-values after subtracting the large offset. This confirms the
solver does not report those lost roots as verified. No arbitrary input bound
was added.

### Remaining limitations

Irrational roots and substitution checks still use finite-precision complex
values. Very large values can exceed floating-point range, and large offsets
can erase small root differences. Such inputs are not covered by an exact
verification guarantee; ill-conditioned roots may fail verification rather
than return. The supported structural form is unchanged.

### Files changed

- `solvers/vyasti_samasti_solver.py`
- `auto/validation.py`
- `tests/test_vyasti_samasti_solver.py`
- `tests/test_auto_validation_fallback.py`

## Task 4.4 - Research provenance

`MATHEMATICAL_CORRECTNESS_AUDIT.md` now has a "Provenance follow-up:
unresolved citations" section. It distinguishes missing/incomplete page
references from page numbers recorded but not checked against the source, and
states what edition and page evidence is required. No historical claim,
translation, or citation was invented, and no knowledge record was changed.
S17's generalized product-rule results remain identified as implementation
inferences rather than source-attributed procedures.

## Verification

- Focused S15-S17/S11 regression selection:
  `python -m pytest tests/test_yavadunam_solver.py tests/test_auto_engine.py tests/test_auto_robustness.py tests/test_gunitasamuccaya_solver.py tests/test_gunakasamuccaya_solver.py tests/test_auto_validation_fallback.py tests/test_auto_ui_workflow.py tests/test_vyasti_samasti_solver.py tests/test_auto_algebra_stage_d.py -q`
  - **298 passed**
- Full suite: `python -m pytest -q`
  - **806 passed**
- `git diff --check`
  - **Passed** (no whitespace errors; Git may emit line-ending conversion notices).

## Preservation

No S16/S17 solver algorithms, other Sutra solvers, recommendation ranking
logic, knowledge-base records, graphs, navigation, or unrelated pages were
changed for this task. S15 eligibility is the only intentional method-offering
change. Existing unrelated worktree changes were left untouched. No
dependencies were added, and no commits, pushes, or branches were created.
