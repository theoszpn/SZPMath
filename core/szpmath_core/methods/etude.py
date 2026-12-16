"""What the pages of the analysis module show in common about a function: its values and limits,
its domain, the sign table of a factorised expression, and the window of its curve.

`fonctions` computes; this module writes blocks (`derivation` does it for derivatives).
"""

from __future__ import annotations

from sympy import CRootOf, Expr, Mul, N, S, Symbol, exp, oo

from ..printing import to_latex
from ..trace.figures import cell, table
from ..trace.model import Step, math, paragraph
from .fonctions import Interval, Sign, X, between, conditions, number, sample_curve, sign_of

APPROX = r"\approx"


def shown(value: Expr, decimals: int = 3) -> tuple[str, str | None]:
    """The writing of a value and, when that writing is rounded, the flag saying so."""
    if value == oo:
        return r"+\infty", None
    if value == -oo:
        return r"-\infty", None
    if value.has(CRootOf) or value.count_ops() > 12:
        rounded = f"{float(N(value, 30)):.{decimals}f}".replace(".", "{,}")
        return rounded, rounded
    return to_latex(value), None


def letter(at: Expr, used: list[str]) -> str:
    """The name of an abscissa in a table: the number, or a letter when it has no simple writing."""
    if at.has(CRootOf) or at.count_ops() > 8:
        name = (r"\alpha", r"\beta", r"\gamma", r"\delta")[len(used) % 4]
        used.append(name)
        return name
    return to_latex(at)


def value_of(step: Step, value: Expr, role: str, head: str, extra: tuple[str, ...] = ()) -> str:
    written, approx = shown(value)
    relation = APPROX if approx else "="
    return step.value(value, role, derivation=rf"{head} {relation} {written}", concepts=extra, latex=written if approx or value == oo else None, approx=approx)


def interval_latex(interval: Interval) -> str:
    return interval.latex(lambda v: shown(v)[0])


def domain_latex(intervals: list[Interval]) -> str:
    if len(intervals) == 1 and intervals[0].lo == -oo and intervals[0].hi == oo:
        return r"\mathbb{R}"
    return r" \cup ".join(interval_latex(i) for i in intervals)


def explain_domain(step: Step, f: Expr, on: list[Interval], restricted: bool = False, x: Symbol = X) -> None:
    """The conditions of existence and the domain they leave."""
    step.concept("domaine-definition")
    needed = conditions(f, x)
    if needed:
        step.add(paragraph("fn.domain.conditions"))
        relation = {"!=": r"\neq", ">": ">", ">=": r"\ge"}
        step.add(math(r" \qquad ".join(f"{to_latex(c.expr)} {relation[c.relation]} 0" for c in needed)))
    else:
        step.add(paragraph("fn.domain.all"))
    step.add(math(rf"D_f = {domain_latex(on)}"))
    if restricted:
        step.add(paragraph("fn.domain.within"))


def positive_reason(factor_: Expr) -> str | None:
    base, power = factor_.as_base_exp()
    if isinstance(factor_, exp) or base == S.Exp1:
        return "exp"
    if power.is_Integer and power % 2 == 0:
        return "square"
    if power.is_Rational and not power.is_Integer and power.q % 2 == 0:
        return "root"
    return None


def sign_table(g: Expr, sign: Sign, label: str, x: Symbol = X) -> dict:
    """The sign table of a factorised expression: one row per factor, one column per stretch of the
    domain, the product last and highlighted. `label` is the LaTeX heading of that last row."""
    inside = [(lo, hi, s) for lo, hi, s in zip(sign.points, sign.points[1:], sign.signs, strict=False) if s is not None]
    head = [cell(to_latex(x))] + [cell(interval_latex(Interval(lo, hi))) for lo, hi, _ in inside]
    rows = []
    parts = [p for p in Mul.make_args(g) if p.has(x)]
    constant = Mul(*[p for p in Mul.make_args(g) if not p.has(x)])
    if constant.could_extract_minus_sign():
        parts.insert(0, constant)
    if len(parts) > 1:
        for part in parts:
            row = [cell(to_latex(part))]
            row += [cell("+" if sign_of(part.subs(x, between(lo, hi))) > 0 else "-") for lo, hi, _ in inside]
            rows.append(row)
    rows.append([cell(label)] + [cell("+" if s > 0 else "-") for _, _, s in inside])
    return table(head, rows, [{"row": len(rows) - 1, "role": "result"}])


def window(f: Expr, on: list[Interval], marks: list[Expr], heights: list[Expr], x: Symbol = X) -> dict:
    """A window showing the abscissas `marks`, the ends of the domain and the ordinates `heights`."""
    marks = [number(m) for m in marks]
    marks += [number(b) for i in on for b in (i.lo, i.hi) if b not in (-oo, oo)]
    lo, hi = (min(marks), max(marks)) if marks else (0.0, 0.0)
    margin = max((hi - lo) * 0.6, 3.0)
    left = lo - margin
    right = hi + margin
    if on[0].lo != -oo:
        left = number(on[0].lo) - max((right - left) * 0.08, 0.5)
    if on[-1].hi != oo:
        right = number(on[-1].hi) + max((right - left) * 0.08, 0.5)
    wide = {"x": (left, right), "y": (-1e9, 1e9)}
    ys = sorted(y for branch in sample_curve(f, on, wide, x) for _, y in branch)
    keep = [number(v) for v in heights if v not in (-oo, oo) and abs(number(v)) < 1e6]
    if ys:
        keep += [ys[int(0.08 * (len(ys) - 1))], ys[int(0.92 * (len(ys) - 1))]]
    low, high = (min(keep), max(keep)) if keep else (-5.0, 5.0)
    pad = max((high - low) * 0.25, 1.0)
    return {"x": (round(left, 3), round(right, 3)), "y": (round(low - pad, 3), round(high + pad, 3))}
