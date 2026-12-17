"""Advisory only: identities of univariate polynomials over R, no restricted domains."""

import ast, re
from fractions import Fraction


def coefficients(text: str) -> dict:
    if len(text) > 96 or not re.fullmatch(r"[0-9x()+*/ ^-]+", text) or "//" in text:
        raise ValueError()

    def mul(a, b):
        out = {}
        for i, c in a.items():
            for j, d in b.items():
                if i + j > 16:
                    raise ValueError()
                out[i + j] = out.get(i + j, 0) + c * d
        return out

    def visit(node):
        if isinstance(node, ast.Name) and node.id == "x":
            return {1: Fraction(1)}
        if isinstance(node, ast.Constant) and type(node.value) == int:
            return {0: Fraction(node.value)}
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return {i: -c for i, c in visit(node.operand).items()}
        if not isinstance(node, ast.BinOp):
            raise ValueError()
        a = visit(node.left)
        if isinstance(node.op, ast.Pow):
            if (
                not isinstance(node.right, ast.Constant)
                or not 1 <= node.right.value <= 8
            ):
                raise ValueError()
            p = {0: Fraction(1)}
            for _ in range(node.right.value):
                p = mul(a, p)
                if any(
                    max(v.numerator.bit_length(), v.denominator.bit_length()) > 1024
                    for v in p.values()
                ):
                    raise ValueError()
            return p
        b = visit(node.right)
        if isinstance(node.op, ast.Mult):
            return mul(a, b)
        if (
            isinstance(node.op, ast.Div)
            and isinstance(node.right, ast.Constant)
            and b[0]
        ):
            return {i: v / b[0] for i, v in a.items()}
        if isinstance(node.op, (ast.Add, ast.Sub)):
            for i, v in b.items():
                a[i] = a.get(i, 0) + (v if isinstance(node.op, ast.Add) else -v)
            return a
        raise ValueError()

    try:
        return {
            i: v
            for i, v in visit(
                ast.parse(text.strip().replace("^", "**"), mode="eval").body
            ).items()
            if v
        }
    except SyntaxError as err:
        raise ValueError() from err
