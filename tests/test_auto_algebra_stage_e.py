"""Phase 2, stage E: S16 (verify / known factor) and S17 (supplied linear factors)."""

import random
import re

import pytest
import sympy
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from auto import AutoContext, PatternKind, Status, analyze
from auto.algebra import polynomial_display
from auto.detector import detect
from main import build_pipeline, check_sutra_applicability

CTX = AutoContext(check_sutra_applicability, build_pipeline)
X = sympy.Symbol("x")
_TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)


def sym(text):
    return parse_expr(text, transformations=_TRANSFORMS, local_dict={"x": X})


def ids(items):
    return [item.sutra_id for item in items]


def answer(item):
    sanskrit, mathematics, _solver, generator = build_pipeline(item.sutra_id)
    return generator.generate(sanskrit, mathematics, item.solution).final_answer


def poly_text(expr):
    return polynomial_display(tuple(int(c) for c in reversed(sympy.Poly(sympy.expand(expr), X).all_coeffs())))


def factor_text(a, b):
    lead = "" if a == 1 else ("-" if a == -1 else str(a))
    return f"({lead}x{b:+d})" if b else f"({lead}x)"


@pytest.mark.parametrize(
    "text, kind",
    [("(x+1)(x+2)(x+3)(x+4)", PatternKind.FACTORED_PRODUCT),
     ("(x+1) * (x+2)", PatternKind.FACTORED_PRODUCT),
     ("(x+1)(x+2)(x+3) = x^3+6x^2+11x+6", PatternKind.FACTORIZATION_CLAIM),
     ("x^3+6x^2+11x+6 = (x+1)(x+2)(x+3)", PatternKind.FACTORIZATION_CLAIM),
     ("(x+1), (x+2) = x^2+3x+2", PatternKind.FACTORIZATION_CLAIM),
     ("(x^3+6x^2+11x+6)/(x+1)", PatternKind.POLYNOMIAL_DIVISION),
     ("(x^3+6x^2+11x+6) ÷ (x+1)", PatternKind.POLYNOMIAL_DIVISION),
     ("x^3+6x^2+11x+6 divided by (x+1)", PatternKind.POLYNOMIAL_DIVISION),
     ("x^3+6x^2+11x+6 ÷ x+1", PatternKind.POLYNOMIAL_DIVISION)],
)
def test_detection(text, kind):
    assert [p.kind for p in detect(text).patterns] == [kind], text


@pytest.mark.parametrize(
    "text",
    ["(x+1)^2", "(x+1)", "(x+1)(x+2) = (x+3)(x+4)", "(x+1)(x+2) = x^2 + 0.5x", "x^3+6x^2/(x+1)",
     "(x+1)(x+2 = x^2+3x+2", "(x+1)(y+2)"],
)
def test_unsupported_factor_shapes_are_not_guessed(text):
    result = detect(text)
    assert not result.patterns and result.unsupported, text


def test_a_product_of_linear_factors_goes_to_s17_only():
    result = analyze("(x+1)(x+2)(x+3)(x+4)", CTX)
    assert ids(result.applicable) == ["S17"] and ids(result.rejected) == []
    assert result.recommended.sutra_id == "S17"
    assert "4 supplied linear factors" in answer(result.recommended)


def test_true_claim_offers_both_independently_valid_sutras_in_order():
    result = analyze("(x+1)(x+2)(x+3) = x^3+6x^2+11x+6", CTX)
    assert ids(result.applicable) == ["S16", "S17"]
    assert result.recommended.request.operation == "Verify factorization"
    assert not result.ambiguous  # one reading, two valid methods


def test_false_claim_is_reported_as_false_and_nothing_is_recommended():
    result = analyze("(x+1)(x+2)(x+3) = x^3+6x^2+11x+7", CTX)
    assert result.applicable == () and result.recommended is None
    reasons = {a.sutra_id: a.reason for a in result.rejected}
    assert reasons["S16"].startswith("The claimed factorization does not hold")
    assert "does not equal the product" in reasons["S17"]


def test_s16_alone_handles_non_linear_factors_and_says_why_s17_cannot():
    result = analyze("(x^2+1)(x+1) = x^3+x^2+x+1", CTX)
    assert ids(result.applicable) == ["S16"]
    assert "linear polynomial" in next(a.reason for a in result.rejected if a.sutra_id == "S17")


def test_s17_solver_limits_are_reported_verbatim():
    too_many = "".join(f"(x+{i})" for i in range(1, 14))
    result = analyze(too_many, CTX)
    assert result.applicable == () and "at most 12" in result.rejected[0].reason


def test_known_factor_completion_cases():
    ok = analyze("(x^3+6x^2+11x+6)/(x+1)", CTX)
    assert ids(ok.applicable) == ["S16"] and ok.recommended.request.operation == "Complete known-factor cubic"
    assert answer(ok.recommended) == "x^3 + 6x^2 + 11x + 6 = (x + 1)(x^2 + 5x + 6)"
    cases = {
        "(x^3+6x^2+11x+6)/(x+4)": "does not divide",
        "(x^2+3x+2)/(x+1)": "monic cubic",
        "(2x^3+6x^2+11x+6)/(x+1)": "monic cubic",
        "(x^3+6x^2+11x+6)/(x-1)": "coefficient sum zero",  # solver limitation, reported honestly
        "(x^3+6x^2+11x+6)/(x)": "non-zero c",
    }
    for text, fragment in cases.items():
        result = analyze(text, CTX)
        assert result.applicable == () and result.recommended is None, text
        assert fragment in result.rejected[0].reason, (text, result.rejected[0].reason)


def test_rejections_name_which_s16_procedure_was_ruled_out():
    rejected = analyze("(x^3+6x^2+11x+6)/(x+4)", CTX).rejected[0]
    assert rejected.request.operation == "Complete known-factor cubic"


def test_randomised_claims_agree_with_sympy():
    rng = random.Random(1717)
    counts = {"true": 0, "false": 0}
    for _ in range(250):
        count = rng.randint(2, 5)
        factors = []
        while len(factors) < count:
            a, b = rng.choice([1, 1, 2, -1, 3]), rng.randint(-6, 6)
            if b == 0 and a != 1:
                continue  # "(3x)": see test_s17_refuses_pure_multiple_factors
            factors.append((a, b))
        product = sympy.prod([a * X + b for a, b in factors])
        truth = sympy.expand(product)
        claimed = truth if rng.random() < 0.5 else truth + rng.choice([1, -1, 2]) * X ** rng.randint(0, count)
        is_true = sympy.expand(claimed - truth) == 0
        counts["true" if is_true else "false"] += 1
        text = f"{''.join(factor_text(a, b) for a, b in factors)} = {poly_text(claimed)}"
        result = analyze(text, CTX)
        assert result.detection.patterns, text
        assert not any(x.status is Status.ERROR for x in result.assessments), text
        found = set(ids(result.applicable))
        assert found == ({"S16", "S17"} if is_true else set()), text
        if is_true:
            assert answer(result.applicable[0]).startswith("Verified by Guṇitasamuccayaḥ")
        # a bare product of the same factors is always a valid S17 input
        bare = analyze("".join(factor_text(a, b) for a, b in factors), CTX)
        assert ids(bare.applicable) == ["S17"], text
    assert counts["true"] >= 80 and counts["false"] >= 80, counts


def test_randomised_known_factor_matches_polynomial_division():
    rng = random.Random(1618)
    accepted = 0
    for _ in range(250):
        a, b, c = (rng.randint(-6, 6) for _ in range(3))
        poly = sympy.expand((X + a) * (X + b) * (X + c))
        t = a if rng.random() < 0.6 else rng.randint(-6, 6)
        text = f"({poly_text(poly)}) / ({poly_text(X + t)})"
        result = analyze(text, CTX)
        assert result.detection.patterns, text
        divides = sympy.rem(poly, X + t, X) == 0
        expect = divides and t not in (0, -1)
        assert (ids(result.applicable) == ["S16"]) == expect, (text, [x.reason for x in result.rejected])
        if expect:
            accepted += 1
            quotient = sympy.quo(poly, X + t, X)
            left, right = re.fullmatch(r".* = \((.*)\)\((.*)\)", answer(result.applicable[0])).groups()
            assert sympy.expand(sym(left) * sym(right) - poly) == 0
            assert sympy.expand(sym(right) - quotient) == 0
    assert accepted >= 80, accepted


def test_s17_refuses_pure_multiple_factors_but_s16_still_verifies_the_claim():
    """Existing S17 behaviour: "(3x)" parses as 3 * x, so it is refused. Reported, not worked around."""
    product = analyze("(3x)(x+1)", CTX)
    assert product.applicable == () and "non-constant linear" in product.rejected[0].reason
    claim = analyze("(3x)(x+1) = 3x^2+3x", CTX)
    assert ids(claim.applicable) == ["S16"]
    assert "linear polynomial" in next(a.reason for a in claim.rejected if a.sutra_id == "S17")
    assert ids(analyze("(x)(x+1)", CTX).applicable) == ["S17"]  # a bare (x) is fine


def test_divisor_without_parentheses_after_a_slash_is_an_unsupported_shape():
    result = analyze("(x^3+6x^2+11x+6)/x", CTX)
    assert result.assessments == () and result.detection.unsupported


def test_regression_algebraic_x_is_not_read_as_a_times_sign():
    """Phase 1 normaliser used to turn "3x-4" into 3 * -4 and drop the variable."""
    assert not [p for p in detect("3x-4").patterns if p.kind is PatternKind.MULTIPLICATION]
    assert detect("(3x-4)(2x-1)").patterns[0].kind is PatternKind.FACTORED_PRODUCT
    assert detect("(3x-4)(2x-1) = 6x^2-11x+4").patterns[0].kind is PatternKind.FACTORIZATION_CLAIM
    # arithmetic spellings keep working
    for text in ("98 x 97", "98x97", "98X97", "98 x -5", "98 x (97)", "98 x(97)"):
        assert detect(text).patterns[0].kind is PatternKind.MULTIPLICATION, text
    assert detect("98 x -5").patterns[0].operands == (98, -5)
