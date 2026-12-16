"""The derivative of a function of one variable, obtained and explained by the rules of the
course: the structure is recognised (sum, product, quotient, composition, table line), the rule
is applied, and each piece that needs a rule of its own is a foldable child step (SPEC §11.3).

Shared by the pages of the analysis module.
"""

from __future__ import annotations

from dataclasses import dataclass

from sympy import Add, E, Expr, Integer, Mul, Pow, Rational, S, Symbol, cos, diff, exp, expand, factor, fraction, log, sin, tan, together

from ..printing import to_latex
from ..trace.model import Step, math, paragraph, rule, tex, text


@dataclass
class Node:
    """One application of one rule. `parts` are the functions it names `u` and `v`."""

    kind: str
    expr: Expr
    derivative: Expr
    parts: tuple[Expr, ...] = ()


def structure(f: Expr, x: Symbol) -> Node:
    """The last operation of `f`, which decides the rule, and the pieces it applies to."""
    d = diff(f, x)
    if not f.has(x):
        return Node("constant", f, Integer(0))
    if f == x:
        return Node("identity", f, Integer(1))
    if isinstance(f, Add):
        return Node("sum", f, d, f.args)
    if isinstance(f, Mul):
        constant = Mul(*[a for a in f.args if not a.has(x)])
        below, above = [], []
        for part in Mul.make_args(f / constant if constant != 1 else f):
            base, power = part.as_base_exp()
            if power.is_Rational and power < 0:
                below.append(Pow(base, -power))
            else:
                above.append(part)
        if below and above:
            top = constant * Mul(*above)
            return Node("quotient", f, d, (top, Mul(*below)))
        if constant != 1:
            return Node("scaled", f, d, (constant, f / constant))
        if below:
            return Node("inverse", f, d, (Mul(*below),))
        first = above[0]
        return Node("product", f, d, (first, Mul(*above[1:])))
    if isinstance(f, exp):
        return Node("exp", f, d, (f.args[0],))
    if isinstance(f, log):
        return Node("ln", f, d, (f.args[0],))
    for function, kind in ((sin, "sin"), (cos, "cos"), (tan, "tan")):
        if isinstance(f, function):
            return Node(kind, f, d, (f.args[0],))
    if isinstance(f, Pow):
        base, power = f.as_base_exp()
        if not power.has(x):
            if power == S.Half:
                return Node("sqrt", f, d, (base,))
            if power.is_Integer and power < 0:
                return Node("inverse_power" if power < -1 else "inverse", f, d, (base, -power) if power < -1 else (base,))
            if power == -S.Half:
                return Node("inverse", f, d, (Pow(base, S.Half),))
            return Node("power", f, d, (base, power))
        return Node("general", f, d)
    return Node("general", f, d)


def _immediate(f: Expr, x: Symbol) -> bool:
    """A line of the table read as is: no rule to name."""
    node = structure(f, x)
    if node.kind in ("constant", "identity"):
        return True
    if node.kind == "scaled":
        return _immediate(node.parts[1], x)
    return node.kind not in ("sum", "product", "quotient") and bool(node.parts) and node.parts[0] == x


RULES = {
    "sum": "(u + v)' = u' + v'",
    "scaled": r"(k\,u)' = k\,u'",
    "product": "(u\\,v)' = u'v + uv'",
    "quotient": r"\left(\dfrac{u}{v}\right)' = \dfrac{u'v - uv'}{v^2}",
    "inverse": r"\left(\dfrac{1}{u}\right)' = -\dfrac{u'}{u^2}",
    "inverse_power": r"\left(\dfrac{1}{u^n}\right)' = -\dfrac{n\,u'}{u^{n+1}}",
    "power": r"(u^n)' = n\,u'\,u^{n-1}",
    "sqrt": r"(\sqrt{u})' = \dfrac{u'}{2\sqrt{u}}",
    "exp": r"(e^{u})' = u'\,e^{u}",
    "ln": r"(\ln u)' = \dfrac{u'}{u}",
    "sin": r"(\sin u)' = u'\cos u",
    "cos": r"(\cos u)' = -u'\sin u",
    "tan": r"(\tan u)' = \dfrac{u'}{\cos^2 u}",
}
TABLE = {
    "inverse_power": r"\left(\dfrac{1}{x^n}\right)' = -\dfrac{n}{x^{n+1}}",
    "inverse": r"\left(\dfrac{1}{x}\right)' = -\dfrac{1}{x^2}",
    "power": r"(x^n)' = n\,x^{n-1}",
    "sqrt": r"(\sqrt{x})' = \dfrac{1}{2\sqrt{x}}",
    "exp": r"(e^{x})' = e^{x}",
    "ln": r"(\ln x)' = \dfrac{1}{x}",
    "sin": r"(\sin x)' = \cos x",
    "cos": r"(\cos x)' = -\sin x",
    "tan": r"(\tan x)' = 1 + \tan^2 x",
}
COMPOSED = ("power", "sqrt", "exp", "ln", "sin", "cos", "tan", "inverse", "inverse_power")


def _primed(name: str) -> str:
    return f"{name}'"


def explain(step: Step, f: Expr, x: Symbol, name: str = "f", depth: int = 0) -> str:
    """Writes the derivative of `f` in the step and returns the id of its value.

    The value is the derivative as the rule gives it; `forms` rewrites it for the sign study.
    """
    v = to_latex(x)
    node = structure(f, x)
    head = f"{_primed(name)}({v})"
    if node.kind == "constant":
        step.add(paragraph("diff.constant"))
    elif node.kind == "sum":
        step.concept("derivee")
        step.add(paragraph("diff.sum"), rule("diff.rule.sum", RULES["sum"]))
        for term in node.parts:
            if _immediate(term, x):
                step.add(math(rf"\left({to_latex(term)}\right)' = {to_latex(diff(term, x))}"))
            else:
                _piece(step, term, x, rf"\left({to_latex(term)}\right)", depth)
    elif _immediate(f, x):
        step.concept("derivee")
        line = node if node.kind != "scaled" else structure(node.parts[1], x)
        step.add(paragraph("diff.table"))
        if line.kind in TABLE:
            step.add(rule("diff.rule.table", TABLE[line.kind]))
    elif node.kind == "scaled":
        constant, rest = node.parts
        step.concept("derivee")
        step.add(paragraph("diff.scaled", k=tex(constant)), rule("diff.rule.scaled", RULES["scaled"]))
        _piece(step, rest, x, rf"\left({to_latex(rest)}\right)", depth)
    elif node.kind in ("product", "quotient"):
        step.concept("derivee")
        u, w = node.parts
        step.add(paragraph(f"diff.{node.kind}"), rule(f"diff.rule.{node.kind}", RULES[node.kind]))
        step.add(math(rf"u({v}) = {to_latex(u)} \qquad v({v}) = {to_latex(w)}"))
        for letter, part in (("u", u), ("v", w)):
            if _immediate(part, x):
                step.add(math(rf"{letter}'({v}) = {to_latex(diff(part, x))}"))
            else:
                _piece(step, part, x, letter, depth)
    elif node.kind in COMPOSED:
        step.concept("derivee")
        u = node.parts[0]
        composed = u != x
        if composed:
            step.concept("fonction-composee")
        step.add(paragraph(f"diff.{node.kind}" if composed else "diff.table", u=tex(u)), rule(f"diff.rule.{node.kind}", RULES[node.kind] if composed else TABLE[node.kind]))
        if composed:
            extra = rf" \qquad n = {to_latex(node.parts[1])}" if len(node.parts) > 1 else ""
            step.add(math(rf"u({v}) = {to_latex(u)}{extra}"))
            if _immediate(u, x):
                step.add(math(rf"u'({v}) = {to_latex(diff(u, x))}"))
            else:
                _piece(step, u, x, "u", depth)
    else:
        step.add(paragraph("diff.direct"))
    value = step.value(node.derivative, "derivative", derivation=rf"{head} = {to_latex(node.derivative)}")
    step.add(math(rf"{head} = {step.trace.ref(value)}", [value]))
    return value


def _piece(step: Step, part: Expr, x: Symbol, name: str, depth: int) -> None:
    """A piece that needs a rule of its own: a child step, folded below the first level."""
    child = step.child("diff.piece")
    child.title = text("diff.piece.title", name=tex(f"{name}'({to_latex(x)})"), expr=tex(part))
    child.collapsed = depth > 0
    explain(child, part, x, name, depth + 1)


# ---------- rewriting ----------


def forms(derivative: Expr, x: Symbol) -> list[Expr]:
    """The writings that follow the raw derivative: over one denominator with the numerator
    developed, then factorised (the one the sign is read from). Repeats are left out."""
    numerator, denominator = fraction(together(derivative))
    powers = sorted(numerator.atoms(exp), key=str)
    developed = expand(numerator, power_exp=False)
    if powers and developed.has(*powers):
        developed = factor(developed)
    out: list[Expr] = []
    previous = to_latex(derivative)
    for candidate in (developed / denominator, factor(together(derivative))):
        if to_latex(candidate) != previous:
            out.append(candidate)
            previous = to_latex(candidate)
    return out


def factorised(derivative: Expr) -> Expr:
    return factor(together(derivative))


def same(a: Expr, b: Expr, x: Symbol) -> bool:
    """Whether two writings are the same function (used to mark a typed derivative)."""
    difference = together(a - b)
    if difference == 0 or factor(difference) == 0:
        return True
    if difference.equals(0):
        return True
    # Numerical fallback on points where both sides exist.
    agreed = 0
    for at in (Rational(3, 7), Rational(13, 5), Rational(31, 3), Rational(-9, 7), E + 1):
        value = difference.subs(x, at).evalf(30)
        if value.is_real:
            if abs(value) > Rational(1, 10**15):
                return False
            agreed += 1
    return agreed >= 2
