"""Functions of one variable, as the analysis pages study them (SPEC §11.3, §12.2).

Domain, zeros, sign, values and limits, all exact. Nothing is guessed: a shape of function the
module cannot study completely raises `Unsupported` with the reason, and the page says so.

This module computes; it writes no explanation (`derivation` does, for derivatives).
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

from sympy import (
    Abs,
    AccumBounds,
    CRootOf,
    Expr,
    Integer,
    Mul,
    N,
    Poly,
    Pow,
    Rational,
    S,
    Symbol,
    ceiling,
    cos,
    exp,
    factor,
    fraction,
    limit,
    log,
    oo,
    radsimp,
    sin,
    sqrt,
    tan,
    together,
    zoo,
)

from ..errors import InvalidInput
from ..parsing import parse_expression

X = Symbol("x", real=True)
MAX_DEGREE = 8
_DIGITS = 40
_ZERO = Rational(1, 10**30)


class Unsupported(Exception):
    """The function cannot be studied completely; `reason` names a sentence of the locale."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def parse_function(text: str, field: str = "f", variable: str = "x") -> Expr:
    """A function of one variable typed by the student. Trigonometry and absolute values are
    accepted (derivatives use them); `check_studiable` refuses them for a full study."""
    x = Symbol(variable, real=True)
    f = parse_expression(text, names={variable: x}, field=field)
    if f.has(zoo, S.NaN, oo):
        raise InvalidInput("fn.error.undefined", field=field)
    return f


def check_studiable(f: Expr, x: Symbol = X) -> None:
    if f.has(sin, cos, tan):
        raise Unsupported("trigonometric")
    if f.has(Abs):
        raise Unsupported("absolute")
    if any(p.has(x) and e.has(x) for p, e in (q.args for q in f.atoms(Pow))):
        raise Unsupported("variable_exponent")
    if any(q.base.has(x) and q.exp.is_Rational and not q.exp.is_Integer and q.exp.q % 2 for q in f.atoms(Pow)):
        raise Unsupported("odd_root")
    poly = f.as_poly(x)
    if poly is not None and poly.degree() > MAX_DEGREE:
        raise Unsupported("degree")


# ---------- numbers ----------


def number(value: Expr) -> float:
    """For ordering and drawing only; never shown as a result."""
    return float(N(value, 20))


def sign_of(value: Expr) -> int:
    """The sign of a real constant."""
    if value.is_zero:
        return 0
    if value.is_positive:
        return 1
    if value.is_negative:
        return -1
    approx = N(value, _DIGITS, maxn=1000)
    if approx.is_real is False:
        real, imaginary = approx.as_real_imag()
        if abs(imaginary) > _ZERO:
            raise Unsupported("not_real")
        approx = real
    if abs(approx) < _ZERO:
        return 0
    return 1 if approx > 0 else -1


def compare(a: Expr, b: Expr) -> int:
    """-1, 0 or 1; infinities included."""
    if a == b:
        return 0
    if a in (oo, -oo) or b in (oo, -oo):
        return 1 if a == oo or b == -oo else -1
    return sign_of(a - b)


def tidy(value: Expr) -> Expr:
    """A constant written simply (no root left in a denominator)."""
    return radsimp(value) if not value.free_symbols and not value.has(CRootOf, log, exp) else value


# ---------- zeros ----------


def _ordered(values: list[Expr]) -> list[Expr]:
    out: list[Expr] = []
    for value in sorted(values, key=number):
        if not out or compare(out[-1], value) != 0:
            out.append(value)
    return out


def zeros(g: Expr, x: Symbol = X) -> list[Expr]:
    """Every real number where the numerator of `g` vanishes, ordered. The list is complete."""
    numerator, _ = fraction(factor(together(g)))
    return _ordered(_zeros_of(numerator, x))


def _zeros_of(g: Expr, x: Symbol) -> list[Expr]:
    if not g.has(x):
        return []
    if isinstance(g, Mul):
        return [z for part in g.args for z in _zeros_of(part, x)]
    if isinstance(g, exp):
        return []
    base, power = g.as_base_exp()
    if power != 1 and not power.has(x):
        return _zeros_of(base, x) if power > 0 else []
    poly = g.as_poly(x)
    if poly is not None:
        return _polynomial_zeros(poly, x)
    if isinstance(g, log):
        return _zeros_of(factor(g.args[0] - 1), x)
    return _zeros_in_one_function(g, x)


def _polynomial_zeros(poly: Poly, x: Symbol) -> list[Expr]:
    if poly.degree() == 1:
        a, b = poly.all_coeffs()
        return [tidy(-b / a)]
    if poly.degree() == 2 and not all(c.is_Rational for c in poly.coeffs()):
        a, b, c = poly.all_coeffs()
        discriminant = b**2 - 4 * a * c
        if sign_of(discriminant) < 0:
            return []
        return [tidy((-b + side * sqrt(discriminant)) / (2 * a)) for side in (1, -1)]
    if poly.degree() > MAX_DEGREE or not all(c.is_Rational for c in poly.coeffs()):
        raise Unsupported("equation")
    return [tidy(r) for r in poly.real_roots()]


def _zeros_in_one_function(g: Expr, x: Symbol) -> list[Expr]:
    """`a T + b = 0` where `T` is one logarithm, exponential or root and `a`, `b` are constants."""
    atoms = {a for a in g.atoms(log, exp) if a.has(x)}
    atoms |= {p for p in g.atoms(Pow) if p.base.has(x) and p.exp.is_Rational and not p.exp.is_Integer}
    if len(atoms) != 1:
        raise Unsupported("equation")
    atom = atoms.pop()
    t = Symbol("t", real=True)
    poly = g.xreplace({atom: t}).as_poly(t)
    if poly is None or poly.degree() != 1:
        raise Unsupported("equation")
    a, b = poly.all_coeffs()
    if a.has(x) or b.has(x):
        raise Unsupported("equation")
    target = -b / a
    if isinstance(atom, log):
        return _zeros_of(atom.args[0] - exp(target), x)
    if isinstance(atom, exp):
        return _zeros_of(atom.args[0] - log(target), x) if sign_of(target) > 0 else []
    root = atom.exp.q
    if atom.exp.p != 1 or (root % 2 == 0 and sign_of(target) < 0):
        if atom.exp.p == 1:
            return []
        raise Unsupported("equation")
    return _zeros_of(atom.base - target**root, x)


# ---------- domain ----------


@dataclass(frozen=True)
class Condition:
    """`expr ≠ 0`, `expr > 0` or `expr ≥ 0`, needed for the function to exist."""

    expr: Expr
    relation: str  # "!=" | ">" | ">="

    def holds(self, at: Expr, x: Symbol) -> bool:
        value = self.expr.subs(x, at)
        if value.has(zoo, S.NaN):
            return False
        sign = sign_of(value)
        return sign != 0 if self.relation == "!=" else sign > 0 if self.relation == ">" else sign >= 0


@dataclass(frozen=True)
class Interval:
    lo: Expr
    hi: Expr
    lo_closed: bool = False
    hi_closed: bool = False

    def latex(self, write) -> str:
        """French writing: `]a ; b[`, a closed end with its bracket turned inwards."""
        left = "[" if self.lo_closed else "]"
        right = "]" if self.hi_closed else "["
        return rf"\left{left} {write(self.lo)} \,;\, {write(self.hi)} \right{right}"


def conditions(f: Expr, x: Symbol = X) -> list[Condition]:
    out: list[Condition] = []

    def walk(node: Expr) -> None:
        if isinstance(node, log) and node.args[0].has(x):
            out.append(Condition(node.args[0], ">"))
        base, power = node.as_base_exp() if isinstance(node, Pow) else (None, None)
        if base is not None and base.has(x) and power.is_Rational:
            if not power.is_Integer and power.q % 2 == 0:
                out.append(Condition(base, ">" if power < 0 else ">="))
            elif power < 0:
                out.append(Condition(base, "!="))
        for child in node.args:
            walk(child)

    walk(f)
    return list(dict.fromkeys(out))


def between(a: Expr, b: Expr) -> Expr:
    """A simple number strictly between two bounds, to test what holds there."""
    if a == -oo and b == oo:
        return Integer(0)
    if a == -oo:
        return Integer(int(number(b)) - 2)
    if b == oo:
        return Integer(int(number(a)) + 2)
    low, high = N(a, _DIGITS), N(b, _DIGITS)
    width = high - low
    scale = Integer(2) ** max(1, int(ceiling(-log(width, 2))) + 2) if width < 1 else Integer(4)
    return Rational(int(((low + high) / 2 * scale).round()), scale)


def domain(f: Expr, x: Symbol = X, within: Interval | None = None) -> list[Interval]:
    """Where the function exists, inside `within` when the study is restricted to an interval."""
    needed = conditions(f, x)
    within = within or Interval(-oo, oo)
    cuts: list[Expr] = []
    for condition in needed:
        cuts += zeros(condition.expr, x)
        _, denominator = fraction(together(condition.expr))
        if denominator.has(x):
            cuts += zeros(denominator, x)
    inside = [c for c in _ordered(cuts) if compare(within.lo, c) < 0 and compare(c, within.hi) < 0]
    bounds = [within.lo, *inside, within.hi]

    def holds(at: Expr) -> bool:
        return all(c.holds(at, x) for c in needed)

    def at_point(i: int) -> bool:
        point = bounds[i]
        if point in (-oo, oo):
            return False
        if i == 0 and not within.lo_closed or i == len(bounds) - 1 and not within.hi_closed:
            return False
        return holds(point)

    out: list[Interval] = []
    for i in range(len(bounds) - 1):
        lo, hi = bounds[i], bounds[i + 1]
        if not holds(between(lo, hi)):
            continue
        if out and compare(out[-1].hi, lo) == 0 and at_point(i):
            previous = out.pop()
            out.append(Interval(previous.lo, hi, previous.lo_closed, at_point(i + 1)))
        else:
            out.append(Interval(lo, hi, at_point(i), at_point(i + 1)))
    if not out:
        raise Unsupported("empty_domain")
    return out


def contains(intervals: list[Interval], at: Expr) -> bool:
    return any(compare(i.lo, at) < 0 < compare(i.hi, at) or (i.lo_closed and compare(i.lo, at) == 0) or (i.hi_closed and compare(i.hi, at) == 0) for i in intervals)


# ---------- sign ----------


@dataclass
class Sign:
    """The sign of a function on the pieces of its domain cut at its zeros.

    `points` are the ends of the pieces, ordered; `signs[i]` is the sign between `points[i]`
    and `points[i + 1]`, None where that stretch is outside the domain.
    """

    points: list[Expr]
    signs: list[int | None]
    zeros: list[Expr]


def sign_study(g: Expr, on: list[Interval], x: Symbol = X) -> Sign:
    """The sign of `g` on the domain `on` (usually the sign of `f'` or `f''` on the domain of `f`)."""
    _, denominator = fraction(factor(together(g)))
    roots = [z for z in zeros(g, x) if contains(on, z)]
    breaks = roots + (zeros(denominator, x) if denominator.has(x) else [])
    cuts = [b for interval in on for b in (interval.lo, interval.hi)]
    cuts += [b for b in breaks if any(compare(i.lo, b) < 0 < compare(i.hi, b) for i in on)]
    points = _ordered_extended(cuts)
    signs: list[int | None] = []
    for lo, hi in itertools.pairwise(points):
        sample = between(lo, hi)
        signs.append(sign_of(g.subs(x, sample)) if contains(on, sample) else None)
    return Sign(points, signs, roots)


def _ordered_extended(values: list[Expr]) -> list[Expr]:
    finite = _ordered([v for v in values if v not in (-oo, oo)])
    return ([-oo] if -oo in values else []) + finite + ([oo] if oo in values else [])


# ---------- values and limits ----------


def value_at(f: Expr, at: Expr, x: Symbol = X) -> Expr:
    """`f(at)`, written as simply as possible."""
    value = f.subs(x, at)
    if value.has(zoo, S.NaN):
        raise Unsupported("undefined_value")
    return tidy(value)


def limit_at(f: Expr, at: Expr, side: str = "+", x: Symbol = X) -> Expr:
    """The limit at an end of an interval of the domain; `side` is `+` (from the right) or `-`."""
    try:
        found = limit(f, x, at) if at in (-oo, oo) else limit(f, x, at, side)
    except Exception as exc:
        raise Unsupported("limit") from exc
    if found in (-oo, oo):
        return found
    if isinstance(found, AccumBounds) or found.has(zoo, S.NaN, oo) or found.is_extended_real is False or found.free_symbols:
        raise Unsupported("limit")
    return tidy(found)


# ---------- drawing ----------


def sample_curve(f: Expr, on: list[Interval], window: dict, x: Symbol = X, n: int = 240) -> list[list[tuple[float, float]]]:
    """Points of the curve inside the window, as separate branches (never joined across a gap or
    across an exit of the window). Screen geometry only."""
    from math import isfinite

    from sympy import lambdify

    fn = lambdify(x, f, modules="math")
    (x0, x1), (y0, y1) = window["x"], window["y"]
    x0, x1, y0, y1 = float(x0), float(x1), float(y0), float(y1)
    out: list[list[tuple[float, float]]] = []
    for interval in on:
        lo = x0 if interval.lo == -oo else max(x0, number(interval.lo))
        hi = x1 if interval.hi == oo else min(x1, number(interval.hi))
        if hi <= lo:
            continue
        count = max(8, round(n * (hi - lo) / (x1 - x0)))
        edge = (hi - lo) * 1e-6
        branch: list[tuple[float, float]] = []
        for i in range(count + 1):
            # Points crowd towards the ends, where a curve often turns sharply.
            t = i / count
            t = t * t * (3 - 2 * t) * 0.5 + t * 0.5
            at = min(max(lo + (hi - lo) * t, lo + edge), hi - edge)
            try:
                y = float(fn(at))
            except (ValueError, ZeroDivisionError, OverflowError, TypeError):
                y = float("nan")
            if isfinite(y) and y0 <= y <= y1:
                branch.append((at, y))
                continue
            if isfinite(y) and branch:
                branch.append((at, min(max(y, y0), y1)))
            if len(branch) > 1:
                out.append(branch)
            branch = [(at, min(max(y, y0), y1))] if isfinite(y) else []
        if len(branch) > 1 and any(y0 < p[1] < y1 for p in branch):
            out.append(branch)
    return [b for b in out if any(y0 < p[1] < y1 for p in b)]
