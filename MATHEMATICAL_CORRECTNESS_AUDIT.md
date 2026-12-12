# SutrixAI Mathematical Correctness and Reliability Audit

## Executive summary

This is a read-only audit of the 16 registered implementations, their local
knowledge records, the Auto Solver assessment pipeline, explanation generation,
verification paths, polynomial graph adapters, and the existing tests.

The registered internal implementation IDs are **S02 through S17**. S01 is not
registered. These IDs are not a contiguous numbering of traditional Sutras:
for example, S15 is the project's Yavadunam implementation (traditional Sutra
#10), while S16 and S17 map to traditional #15 and #16.

**No critical or high-severity mathematical error was confirmed.** The solver
procedures reviewed reduce to exact arithmetic identities and constrained
algebraic cases; representative cases were independently checked, and the
complete test suite passed. One medium-severity contract discrepancy exists:
S15's documented absolute half-base limit is enforced only for excesses above
the base, not deficiencies below it. The accepted out-of-bound calculations
tested still produce exact squares and cubes, but the Auto Solver can offer S15
outside the knowledge record's stated applicability.

The Auto Solver's secondary SymPy validation also has a low-severity coverage
gap for S16 coefficient-sum checks and S17 factor/differential claims. This
does not bypass the solver's own verified-result gate, but can overstate what
the secondary “Both results match” badge proves.

Validation executed:

- `python -m pytest -q`: **777 passed** in 69.89 seconds.
- Read-only independent runtime exercise: **118,504 accepted solver calls/cases**
  over bounded arithmetic and recurring-decimal ranges, plus representative
  cases for every algebraic solver. All returned verifications and independent
  expected values agreed.
- Independent SymPy roots check for the S11 example also passed.
- `git diff --check`: **passed**. Git emitted only LF-to-CRLF notices for
  existing worktree files.

The working tree was already dirty before this audit. No solver, test,
knowledge-base, UI, or graph file was edited for this audit; this report is the
only repository file created for it.

## Severity definitions

- **Critical**: a broadly exploitable result corruption or invalid result
  presented as correct across normal supported inputs.
- **High**: a material mathematical error or unsafe recommendation in a common
  supported case.
- **Medium**: a reproducible mismatch in documented applicability or a
  reliability issue that can affect method selection or result interpretation.
- **Low**: a narrow validation, provenance, or precision limitation that does
  not currently produce a confirmed incorrect solver result.

## Inventory of registered Sutras

The validation column distinguishes the solver's own verification from the
additional Auto Solver cross-check where relevant. Auto arithmetic inputs have
a 40-digit limit; S12 additionally has an Auto-only denominator cap of 1000.

| ID / implementation | Supported operation and constraints | Result validation | Implementation / record / solver test |
|---|---|---|---|
| **S02 Nikhilam** | Non-negative integer multiplication, including squares. Selects a power-of-ten base; Auto applicability further requires both operands to be within `max(8, 25% of base)` of it. | Ordinary integer multiplication; exact carry/borrow normalization. | [solver](./solvers/nikhilam_solver.py) · [record](./knowledge/sutras/nikhilam.json) · [tests](./tests/test_nikhilam_solver.py) |
| **S03 Urdhva-Tiryagbhyam** | General non-negative decimal integer multiplication; no near-base condition. | Ordinary integer multiplication; positional products and carries are retained in the trace. | [solver](./solvers/urdhva_tiryagbhyam_solver.py) · [record](./knowledge/sutras/urdhva_tiryagbhyam.json) · [tests](./tests/test_urdhva_tiryagbhyam_solver.py) |
| **S04 Paravartya Yojayet** | Non-negative integer dividend; divisor must be at least 10 and have leading digit 1. This is a restricted numerical division procedure. | `divmod` comparison of quotient and remainder. | [solver](./solvers/paravartya_yojayet_solver.py) · [record](./knowledge/sutras/paravartya_yojayet.json) · [tests](./tests/test_paravartya_yojayet_solver.py) |
| **S05 Ekadhikena Purvena** | Square a non-negative integer ending in 5. | Ordinary integer multiplication of the input by itself. | [solver](./solvers/ekadhikena_purvena_solver.py) · [record](./knowledge/sutras/ekadhikena_purvena.json) · [tests](./tests/test_ekadhikena_purvena_solver.py) |
| **S06 Sunyam Samyasamuccaye** | Integer equation `A(x+p)=B(x+q)`; `A,B` non-zero, `p=q`, and `A != B`. | Substitute the proposed root into both original sides. | [solver](./solvers/sunyam_samyasamuccaye_solver.py) · [record](./knowledge/sutras/sunyam_samyasamuccaye.json) · [tests](./tests/test_sunyam_samyasamuccaye_solver.py) |
| **S07 Anurupye Shunyamanyat** | Two integer equations `ax+by=c`, `dx+ey=f`; `a,d != 0`, `af=cd`, `bd != ea`, and `c/a` integral. Only the orientation yielding `y=0` is implemented. | Substitute `(x,y)` into both original equations and require `y=0`. | [solver](./solvers/anurupye_shunyamanyat_solver.py) · [record](./knowledge/sutras/anurupye_shunyamanyat.json) · [tests](./tests/test_anurupye_shunyamanyat_solver.py) |
| **S08 Sankalana-Vyavakalanabhyam** | Integer system `ax+by=c`, `bx+ay=d`; `a+b` and `a-b` non-zero, intermediate sum/difference integral, and resulting `x,y` integral. | Substitute both results into both original equations. | [solver](./solvers/sankalana_vyavakalanabhyam_solver.py) · [record](./knowledge/sutras/sankalana_vyavakalanabhyam.json) · [tests](./tests/test_sankalana_vyavakalanabhyam_solver.py) |
| **S09 Purnapurnabhyam** | Monic integer cubic `x^3+Ax^2+Bx+C=0`; shift `h=-A/3` integral; transformed constant zero; `k=3h^2-B` a non-negative square. | Evaluate every returned root in the original cubic. | [solver](./solvers/purnapurnabhyam_solver.py) · [record](./knowledge/sutras/purnapurnabhyam.json) · [tests](./tests/test_purnapurnabhyam_solver.py) |
| **S10 Calana-Kalanabhyam** | Exact integer cubic with a repeated rational linear factor established by the cubic and its derivatives. | Exact reconstruction `repeated_factor^multiplicity * residual == original polynomial`; Auto also checks SymPy factorization over Q. | [solver](./solvers/calana_kalanabhyam_solver.py) · [record](./knowledge/sutras/calana_kalanabhyam.json) · [tests](./tests/test_calana_kalanabhyam_solver.py) |
| **S11 Vyasti-Samasti** | Rational symmetric biquadratic `(x+m+n)^4+(x+m-n)^4=p`, represented by two unit-leading binomials. Returns all four real/complex roots. | Substitutes numeric complex roots into the original equation with absolute tolerance `1e-8`; Auto also checks numeric roots/residuals with SymPy. | [solver](./solvers/vyasti_samasti_solver.py) · [record](./knowledge/sutras/vyasti_samasti.json) · [tests](./tests/test_vyasti_samasti_solver.py) |
| **S12 Sesanyankenacaramen** | Unit fraction `1/D`, integer `D>1`, not divisible by 2 or 5. Auto additionally caps `D` at 1000. | Recompute decimal digits by long division, verify the Caramanka relation, and check repetend integer times `D` equals `10^period-1`; Auto also uses multiplicative order. | [solver](./solvers/sesanyankenacaramen_solver.py) · [record](./knowledge/sutras/sesanyankenacaramen.json) · [tests](./tests/test_sesanyankenacaramen_solver.py) |
| **S13 Sopantyadvayamantyam** | Reciprocal equation `1/AB+1/AC=1/AD+1/BC`; four distinct integer linear factors in arithmetic progression, with nonzero original denominators at the solution. Monic quadratics are accepted only when they factor into integer linear factors. | Exact `Fraction` substitution into the original reciprocal equation; Auto also compares with SymPy solving. | [solver](./solvers/sopantyadvayamantyam_solver.py) · [record](./knowledge/sutras/sopantyadvayamantyam.json) · [tests](./tests/test_sopantyadvayamantyam_solver.py) |
| **S14 Ekanyunena Purvena** | Positive integer multiplicand times a positive all-9 multiplier; supports shorter, equal-width, and longer multiplicands. | Ordinary integer multiplication. | [solver](./solvers/ekanyunena_purvena_solver.py) · [record](./knowledge/sutras/ekanyunena_purvena.json) · [tests](./tests/test_ekanyunena_purvena_solver.py) |
| **S15 Yavadunam** | Positive integer square or cube using the power-of-ten base with smallest relative deviation. The record specifies `|N-B| <= B/2`; see Finding M-1 for an implementation mismatch. | Ordinary integer square or cube. | [solver](./solvers/yavadunam_solver.py) · [record](./knowledge/sutras/yavadunam.json) · [tests](./tests/test_yavadunam_solver.py) |
| **S16 Gunitasamuccaya** | Exact univariate rational/integer polynomial, degree at most 100: coefficient-sum check; supplied-factor verification; or monic cubic completion from a known monic `x+c`, where `c != 0` and the factor sum is nonzero. | Exact coefficient arithmetic and expansion/product checks; Auto has separate SymPy checks, with a coverage gap described in Finding L-1. | [solver](./solvers/gunitasamuccaya_solver.py) · [record](./knowledge/sutras/gunitasamuccaya.json) · [tests](./tests/test_gunitasamuccaya_solver.py) |
| **S17 Gunakasamuccaya** | Explicit product of 2–12 non-constant rational linear factors in `x`, optional expanded polynomial; degree at most 12. | Exact coefficient identities for every derivative order plus independent SymPy differentiation in the solver. Auto's secondary check is narrower; see Finding L-1. | [solver](./solvers/gunakasamuccaya_solver.py) · [record](./knowledge/sutras/gunakasamuccaya.json) · [tests](./tests/test_gunakasamuccaya_solver.py) |

## Findings by Sutra

- **S02 — no mathematical defect found.** Deviations from base are combined by
  `(a-B)(b-B)` and cross-adjustment; `divmod` normalizes the right component
  with carry or borrow. Auto's 25%-or-8 applicability threshold is a software
  rule, not a mathematical requirement.
- **S03 — no mathematical defect found.** Digit-position convolution and carry
  propagation agree with ordinary multiplication. The test
  [test_urdhva_tiryagbhyam_solver.py](./tests/test_urdhva_tiryagbhyam_solver.py)
  explicitly corrects a reported example value: `87265 * 32117` is
  `2802690005`, not `280269005`.
- **S04 — no arithmetic defect found in the exercised range.** The constrained
  leading-1 divisor implementation agreed with `divmod` for 110,000
  dividend/divisor pairs across supported divisors. It does not claim general
  division support.
- **S05 — no mathematical defect found.** For numbers ending in 5, splitting
  `n=10a+5` gives `n^2=100a(a+1)+25`; the solver's formula and verification
  match this identity.
- **S06 — no mathematical defect found.** With equal factors and unequal
  outer coefficients, the unique root is `x=-p`; substitution verifies it.
- **S07 — no mathematical defect found in the supported orientation.** From
  `af=cd`, `x=c/a` satisfies the second equation when `y=0`; the determinant
  restriction rejects fully proportional systems. The alternate `x=0`
  orientation is explicitly unsupported.
- **S08 — no mathematical defect found.** Addition/subtraction derive `x+y`
  and `x-y`; divisibility and parity restrictions prevent truncating noninteger
  solutions.
- **S09 — no mathematical defect found.** The shift `h=-A/3` removes the
  quadratic term and the required residual condition gives
  `y^3=k*y`; all returned roots are substituted into the original cubic.
- **S10 — no mathematical defect found.** The derivative's rational roots are
  tested against both the original cubic and its derivative; exact synthetic
  division and reconstruction establish the repeated factor and multiplicity.
- **S11 — derivation verified for the stated structure; numeric limitation
  remains.** Centering with `z=x+m` gives
  `2z^4+12n^2*z^2+2n^4=p`, a quadratic in `z^2`. The example
  `(x+7)^4+(x+5)^4=706` yields `-2`, `-10`, and `-6 +/- i*sqrt(22)`;
  independent SymPy roots and substitution matched. The solver uses floating
  complex values and a fixed absolute tolerance, so very large or ill-
  conditioned rational inputs are not established by these checks.
- **S12 — no mathematical defect found.** For `gcd(D,10)=1`, the remainder
  recurrence returns to 1; the Caramanka digits and repetend identity were
  checked against exact fractions. The Auto denominator cap is explicitly an
  explanation/readability limit, not a mathematical restriction.
- **S13 — no mathematical defect found.** Under the required arithmetic
  progression, clearing denominators reduces the equation to `D+2C=0`;
  the implementation solves that linear equation and checks that no original
  denominator vanishes. It then verifies the original equation exactly.
- **S14 — no mathematical defect found in all three width cases.** The
  positional reconstruction simplifies to `multiplicand*(10^k-1)` for a
  `k`-digit all-9 multiplier; padding and complement widths are preserved.
- **S15 — exact arithmetic, but applicability mismatch.** See Finding M-1.
  The signed-deviation square/cube identities themselves are correct.
- **S16 — no solver arithmetic defect found.** `P(1)` equals the coefficient
  sum, `P(-1)` determines the `x+1` factor indicator, and exact expansion is
  checked for factor claims and known-factor completion. The secondary
  validation's numeric-sum gap is in Finding L-1.
- **S17 — no solver arithmetic defect found.** The generated order-`k`
  derivative identity is the product-rule expansion: choose the `n-k`
  undifferentiated factors and multiply by `k!` times the omitted slopes.
  Exact coefficients are compared with SymPy derivatives at every order.
  The knowledge record correctly labels the generalized subset formula as an
  inference from the source's narrower examples; the secondary Auto check is
  limited as described in Finding L-1.

## Reproducible representative inputs

These are deterministic examples checked against conventional arithmetic,
exact substitution, or SymPy—not merely copied expected values from the
knowledge records.

| ID | Input | Expected result |
|---|---|---|
| S02 | `98 * 97` | `9506` |
| S03 | `652 * 43` | `28036` |
| S04 | `1234 / 112` | quotient `11`, remainder `2` |
| S05 | `25^2` | `625` |
| S06 | `9(x+1)=7(x+1)` | `x=-1` |
| S07 | `2x+3y=10; 4x+5y=20` | `(x,y)=(5,0)` |
| S08 | `2x+3y=13; 3x+2y=12` | `(x,y)=(2,3)` |
| S09 | `x^3-6x^2+11x-6=0` | roots `1,2,3` |
| S10 | `x^3-4x^2+5x-2` | `(x-1)^2*(x-2)` |
| S11 | `(x+7)^4+(x+5)^4=706` | `-2`, `-10`, `-6 +/- i*sqrt(22)` |
| S12 | `1/7` | repeating decimal `0.(142857)` |
| S13 | `1/((x+2)(x+3))+1/((x+2)(x+4))=1/((x+2)(x+5))+1/((x+3)(x+4))` | `x=-13/3` |
| S14 | `11*99` | `1089` |
| S15 | `97^2`; `104^3` | `9409`; `1124864` |
| S16 | `(x+1)(x+2)(x+3)` against `x^3+6x^2+11x+6` | exact expansion; factor-sum product and polynomial coefficient sum both `24` |
| S17 | `(x+1)(x+2)(x+3)(x+4)` | `x^4+10x^3+35x^2+50x+24`; all four derivative relationships agree |

## Applicability pipeline and explanations

The pipeline inspected in [auto/engine.py](./auto/engine.py) is
detection -> adapter assessment -> ranking. An adapter requires the existing
applicability check, a successful dry-run through the existing solver, and
`solution.verification.verified`. Ranking only orders already-applicable
methods. Multiple valid readings, such as `1/19` as division and as a unit
fraction, produce no forced recommendation.

Runtime observations:

- `98*97`: S02 is recommended; S02 and S03 are independently applicable; S14
  is rejected.
- `1/19`: S04 and S12 are applicable to different readings; result is
  ambiguous and no method is recommended.
- Unsupported text: no detected patterns, assessments, or recommendations.

The dispatcher in `main.py` defaults to “applicable” for IDs without a
specialized UI check, including general-purpose or parser-driven cases. This
was not found to permit unsupported results: the adapter still invokes the
solver, and the solver's own input checks and verified result are required.

`ExplanationGenerator` consumes the structured `Solution.steps` and
verification fields; it does not recalculate solver results. The traces for the
representative examples agree with their stored intermediate values. No
fabricated confidence scores or unsupported candidate outcomes were found.

## Verification independence and coverage

The solver-level checks generally use a different form from the procedure:
ordinary multiplication for S02/S03/S05/S14, `divmod` for S04, substitution for
equations, exact polynomial evaluation/reconstruction for S09/S10/S13, exact
long division and repetend arithmetic for S12, and SymPy differentiation for
S17. S11 is the notable approximate check: numeric substitution with tolerance.

The additional Auto validation in [auto/validation.py](./auto/validation.py)
uses SymPy or exact arithmetic for all registered IDs, and returns
`match=None` rather than a pass if it cannot complete. However, the S16/S17
checks do not compare all asserted output fields; this is documented as
Finding L-1.

The graph adapter in [ui/solution_graph.py](./ui/solution_graph.py) only accepts
verified structured outputs, limits polynomial degree/coefficient/range/sample
size, and samples values with floating-point Horner evaluation. Tests compare
the plotted expressions and derivatives against SymPy for the supported graph
cases S06, S09, S10, S11, S16, and S17. The graph is a sampled visualization,
not an additional proof of a solver result.

## Boundary and test coverage

There is a solver test module for each of the 16 implementations. The wider
suite also covers:

- zero, negative, boolean, noninteger, and unsupported arithmetic inputs;
- divisor restrictions, negative working remainders, and the S12
  non-recurring denominator conditions;
- S14 short/equal/long multiplicand widths and leading-zero formatting;
- S15 exact bases, small inputs, excess/deficiency behavior, and an above-base
  rejected example;
- S06-S08 coefficient/uniqueness/integrality constraints;
- S09 completed-cube restrictions; S10 absent, double, and triple repeated
  roots;
- S11/S13 malformed structures, invalid denominator roots, and randomized
  SymPy comparisons;
- S16 incorrect expansions and unsupported known factors; S17 false claims,
  factor-count limits, and randomized comparisons;
- Auto selection, ambiguity, solver refusals, limits, and independent
  validation; and
- graph coefficient handling, exact polynomial identity, invalid ranges, and
  unverified-result suppression.

The complete suite passed, but passing tests are not treated as proof for every
input. The S15 test suite currently accepts small deficiencies (including
`N=1`) while the knowledge record states a symmetric half-base restriction;
this is part of Finding M-1.

## Severity findings

### Medium

**M-1 — S15 documented half-base applicability is only enforced above the
base.**

- The record [yavadunam.json](./knowledge/sutras/yavadunam.json) requires
  `|N-B| <= B/2` and says inputs beyond that are rejected.
- [yavadunam_solver.py](./solvers/yavadunam_solver.py) checks the half-base
  condition only when `number > base`.
- Reproduced: `N=1` selects `B=10`, deviation `9 > 5`, but is accepted;
  `N=450` selects `B=1000`, deviation `550 > 500`, but is accepted.
  Conversely, `N=16`, `B=10`, deviation `6 > 5`, is rejected.
- The accepted results remain exact (`1^2=1`, `450^2=202500`, and their cubes
  were also checked). The defect is therefore the applicability contract and
  possible method recommendation, not the arithmetic output.
- **Recommended priority:** decide the intended scope. If the record's
  symmetric bound is normative, enforce it for both sides and update small
  input tests. If the current one-sided rule is intentional, revise the record
  and explain the deficiency-side rationale. No implementation change was made
  during this audit.

### Low

**L-1 — The secondary S16/S17 Auto “SymPy match” is narrower than its UI
wording.**

- `_check_s16_sums` checks whether the displayed `x-1`/`x+1` indicators agree
  with SymPy values at `1` and `-1`, but it does not compare the displayed
  coefficient-sum number with SymPy's `P(1)`.
- Reproduced for `x^2-3x+2`: a forged answer saying `Coefficient sum = 999`
  but retaining the correct factor-indicator phrases still yields
  `match=True`.
- `_check_s17` checks the expanded product (when one is supplied) and/or that
  its degree equals the number of factors; without a supplied expansion it
  does not independently recompute the displayed successive-differential
  relationships or compare the final answer text. A deliberately unrelated
  answer string still yields `match=True`.
- [ui/auto_solver.py](./ui/auto_solver.py) renders `match=True` as “Both
  results match. The solution is correct.” This is stronger than those
  secondary checks establish.
- This does **not** presently bypass recommendation gating: the adapter
  requires the solver's own `verification.verified`, and S17's solver
  independently checks all derivative relationships with SymPy.
- **Recommended priority:** compare structured result fields rather than
  answer prose; make S16 compare the reported coefficient sum with `P(1)`;
  make S17 recompute derivative relationships or label the independent check
  as expansion-only. Add wrong-answer regression cases for these shapes.

## Source and evidence limitations

- The mathematical identities above were checked from the implementation and
  exact/runtime evidence. This audit did **not** independently inspect the
  cited 1965 source edition, so it does not certify historical attribution,
  Sanskrit translation, or page-level provenance.
- Several JSON records explicitly lack exact page references (including S04
  and S07); S11 records an ambiguity in the generalized printed formula and
  documents the implementation's algebraic derivation. S17 distinguishes
  source examples from its generalized product-rule inference. These are
  honestly marked in the records, but remain provenance limits.
- S11's float-based root verification was exercised on randomized small
  coefficients and one independently solved example, not on extreme
  precision/conditioning cases. No incorrect root was observed; such cases
  remain unverified.
- This audit is bounded evidence, not a formal proof for all possible inputs.

## Recommended fixes in priority order

1. **M-1:** resolve S15's symmetric-versus-one-sided half-base applicability
   contract and make implementation, knowledge record, and tests agree.
2. **L-1:** strengthen or accurately label S16/S17's secondary Auto validation
   and add forged-answer tests.
3. **Provenance:** when source material is available, complete missing chapter
   and page citations and keep source claims distinct from implementation
   inferences.
4. **S11 precision:** if very large rational inputs are a supported use case,
   consider exact or scale-aware verification; otherwise document and test an
   explicit numeric input bound.

## Explicit evidence status

- **Verified in this audit:** all 16 registry mappings and local JSON records
  were inspected; representative examples for every solver were checked;
  arithmetic and recurring-decimal ranges were exercised; the S11 example was
  independently compared with SymPy; Auto behavior was observed for
  multiplication, ambiguous unit-fraction/division, and unsupported text; the
  full test suite and diff check passed.
- **Reported by project metadata, not independently source-verified:** source
  interpretations, page references, and the scope narratives in JSON.
- **Not established:** correctness for every unbounded input, S11 numerical
  conditioning extremes, and the historical accuracy of source/translation
  claims that lack verifiable page citations.

## Provenance follow-up: unresolved citations

The records identify SRC001 as the 1965 edition, but this audit did not verify
that attribution or any page number against a copy of the source. Before
treating the following as verified citations, compare the edition and printed
pages with the source itself:

- **Page-level citations missing or incomplete:** S02, S04, S05, S06, S07, S08,
  S09, S10, S12, S14, S15, and S16. Existing notes specifically identify the
  missing S04/S07 pages; S08 identifies Chapter XV but not the page; S09 gives
  Chapter start page 168 but not the example page; and S15 gives no page-level
  location. S17 records Chapter XXII's start at page 182, not exact pages for
  the examples.
- **Page numbers recorded but not independently checked:** S03 (1, 41–43, and
  45–46), S11 (172–173), S13 (147–149), and S17 (182 as a chapter start).
  S11's generalized formula remains textually ambiguous in the record.

Evidence required: a verifiable copy of the stated edition, its title/edition
page, and legible images or scans of the exact printed pages supporting each
specific interpretation or example. Check OCR against those pages before
assigning precise citations. Keep S17's product-rule generalizations identified
as implementation inferences unless the source directly supports them; do not
attribute them to the text by implication.
