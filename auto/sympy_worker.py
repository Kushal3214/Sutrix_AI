"""Sandboxed worker for the optional conventional SymPy computation.

Runs in a separate process (see fallback.py) with CPU and memory limits.
The typed text is tokenised by SymPy's parser, converted to an AST and
checked against a strict whitelist BEFORE anything is evaluated. Unknown
identifiers become plain symbols; attribute access, subscripts, lambdas,
comprehensions, strings and dunder names are rejected; evaluation uses an
empty __builtins__. Output is one JSON object on stdout.
"""

import ast
import json
import re
import sys

MAX_OUTPUT = 3000


def _limits():
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (12, 12))
        resource.setrlimit(resource.RLIMIT_AS, (2 * 1024**3, 2 * 1024**3))
    except Exception:  # platforms without `resource`: the parent's timeout still applies
        pass


def _reply(**payload):
    sys.stdout.write(json.dumps(payload))
    sys.stdout.flush()
    raise SystemExit(0)


def main():
    _limits()
    text = json.load(sys.stdin)["text"]

    import sympy
    from sympy.parsing.sympy_parser import (
        convert_xor,
        implicit_multiplication_application,
        standard_transformations,
        stringify_expr,
    )

    allowed = {
        name: getattr(sympy, name)
        for name in (
            "integrate", "diff", "limit", "solve", "simplify", "expand", "factor", "series",
            "summation", "sin", "cos", "tan", "cot", "sec", "csc", "asin", "acos", "atan",
            "sinh", "cosh", "tanh", "exp", "log", "sqrt", "Abs", "floor", "ceiling",
            "factorial", "binomial", "gcd", "lcm", "Rational", "Integer", "Float", "Symbol",
            "Eq", "Sum", "Product", "oo", "pi", "E", "I",
        )
    }
    allowed["ln"] = sympy.log
    transforms = standard_transformations + (implicit_multiplication_application, convert_xor)

    cleaned = (
        text.replace("×", "*").replace("÷", "/").replace("−", "-").replace("²", "^2").replace("³", "^3")
    ).strip()
    if not cleaned:
        _reply(status="parse_error", note="The input is empty.")
    if len(cleaned) > 400:
        _reply(status="unsupported", note="The input is longer than 400 characters.")

    if re.search(r"[\'\"`]", cleaned):
        _reply(status="unsupported", note="Quotation marks are not supported.")
    for name in re.findall(r"[A-Za-z_][A-Za-z_0-9]*", cleaned):
        # SymPy would split an unknown name like "sum" into the product s*u*m, which
        # silently changes the problem. Only whitelisted names or xyz-products pass.
        if len(name) > 1 and name not in allowed and not re.fullmatch(r"[xyz]+", name):
            _reply(
                status="unsupported",
                note=f"'{name}' is not a recognised function. Use single-letter variables "
                f"and these functions: {', '.join(sorted(n for n in allowed if n[0].islower() and len(n) > 1))}.",
            )

    sides = re.split(r"(?<![=<>!])=(?!=)", cleaned)
    if len(sides) > 2:
        _reply(status="unsupported", note="Only one equals sign is supported.")

    ok_nodes = (
        ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Load, ast.Constant,
        ast.Tuple, ast.List, ast.keyword, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow,
        ast.Mod, ast.FloorDiv, ast.USub, ast.UAdd,
    )

    def evaluate(piece):
        try:
            code = stringify_expr(piece, dict(allowed), dict(allowed), transforms)
            tree = ast.parse(code, mode="eval")
        except Exception as error:
            _reply(status="parse_error", note=f"The input could not be parsed ({type(error).__name__}).")
        # A string constant is legitimate only as the argument SymPy's tokenizer itself writes:
        # Symbol('x') with a short alphabetic name, or Float('12.5') with a plain decimal number.
        approved_strings = set()
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and len(node.args) == 1
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                value = node.args[0].value
                if (node.func.id == "Symbol" and re.fullmatch(r"[A-Za-z]{1,3}", value)) or (
                    node.func.id == "Float" and re.fullmatch(r"\d{1,40}(\.\d{1,40})?", value)
                ):
                    approved_strings.add(id(node.args[0]))
        for node in ast.walk(tree):
            if not isinstance(node, ok_nodes):
                _reply(status="unsupported", note=f"Unsupported syntax ({type(node).__name__}).")
            if isinstance(node, ast.Name) and (node.id.startswith("_") or node.id not in allowed):
                _reply(status="unsupported", note=f"The name '{node.id}' is not allowed.")
            if isinstance(node, ast.Constant):
                value = node.value
                if isinstance(value, str):
                    if id(node) not in approved_strings:
                        _reply(status="unsupported", note="Text values are not supported.")
                elif not isinstance(value, (int, float)) or isinstance(value, bool):
                    _reply(status="unsupported", note="Unsupported constant.")
                elif isinstance(value, int) and abs(value) > 10**60:
                    _reply(status="unsupported", note="A number in the input is too large.")
        try:
            return eval(compile(tree, "<input>", "eval"), {"__builtins__": {}}, dict(allowed))
        except Exception as error:
            _reply(status="error", note=f"SymPy could not evaluate the input ({type(error).__name__}: {str(error)[:120]}).")

    notes = []
    if len(sides) == 2:
        equation = sympy.Eq(evaluate(sides[0]), evaluate(sides[1]))
        symbols = sorted(equation.free_symbols, key=str)
        if not symbols:
            _reply(status="solved", result=str(sympy.simplify(equation)), latex=sympy.latex(sympy.simplify(equation)),
                   kind="Truth value of the equation", notes=[])
        target = symbols[0]
        if len(symbols) > 1:
            notes.append(f"The equation has several symbols; it was solved for {target}.")
        result = sympy.solve(equation, target)
        kind = f"Solutions for {target}"
        if not result:
            _reply(status="implicit", result="[]", latex="\\varnothing", kind=kind,
                   notes=notes + ["SymPy returned no solutions it could express in closed form."])
    else:
        result = evaluate(sides[0])
        kind = "Evaluated expression"
        if hasattr(result, "free_symbols") and not result.has(sympy.Integral, sympy.Derivative, sympy.Limit, sympy.Sum, sympy.Product):
            simplified = sympy.simplify(result)
            if simplified != result:
                result, kind = simplified, "Simplified expression"

    items = result if isinstance(result, list) else [result]
    if any(hasattr(i, "has") and i.has(sympy.zoo, sympy.nan, sympy.oo, -sympy.oo) and not str(cleaned).count("oo") for i in items):
        _reply(status="error", note="The expression is undefined (for example a division by zero), so there is no finite result.")
    if any(hasattr(i, "has") and i.has(sympy.CRootOf) for i in items):
        notes.append("Roots are returned as exact algebraic-number objects (CRootOf), not radical expressions.")

    unevaluated = (sympy.Integral, sympy.Derivative, sympy.Limit, sympy.Sum, sympy.Product, sympy.Subs, sympy.Eq)
    holds = result.has(*unevaluated) if hasattr(result, "has") else False
    if isinstance(result, list):
        holds = any(hasattr(item, "has") and item.has(*unevaluated) for item in result)
    special = tuple(getattr(sympy, n) for n in ("Si", "Ci", "Ei", "li", "erf", "erfc", "gamma", "polylog", "LambertW", "fresnels", "fresnelc") if hasattr(sympy, n))
    if not isinstance(result, list) and hasattr(result, "has") and result.has(*special):
        notes.append("The result is expressed in terms of special functions.")
    if isinstance(result, list) and any(hasattr(i, "has") and i.has(*special) for i in result):
        notes.append("The result is expressed in terms of special functions.")
    if holds:
        notes.append("SymPy returned an unevaluated or implicit expression, not a fully solved closed form.")

    text_result, latex = str(result), sympy.latex(result)
    if len(text_result) > MAX_OUTPUT:
        text_result, latex = text_result[:MAX_OUTPUT] + " …", ""
        notes.append("The output was truncated.")
    _reply(status="implicit" if holds else "solved", result=text_result, latex=latex, kind=kind, notes=notes)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except MemoryError:
        _reply(status="error", note="SymPy ran out of memory on this input.")
    except Exception as error:  # noqa: BLE001
        _reply(status="error", note=f"Unexpected error ({type(error).__name__}).")
