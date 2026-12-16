"""The curve plotter (SPEC §12.2), a `visual` page: up to four functions in one window, with
their roots, extrema and intersections.

Zeros are exact when the analysis module can give the complete list; otherwise they are searched
numerically inside the window and marked as approximate.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from sympy import Abs, Expr, Rational, cos, diff, lambdify, oo, sin, srepr, tan

from ...api import register
from ...errors import InvalidInput
from ...methods.etude import APPROX, shown
from ...methods.fonctions import Interval, Unsupported, X, compare, contains, domain, number, parse_function, sample_curve, tidy, zeros
from ...parsing import parse_number
from ...printing import to_latex
from ...trace.figures import plot
from ...trace.model import Step, Trace, math, paragraph, tex, text

PAGE = "traceur"
ROLES = ("main", "secondary", "third", "fourth")
MAX_FEATURES = 12
MAX_WIDTH = 1000
_SAMPLES = 800


@dataclass
class Curve:
    name: str  # LaTeX: f_1
    f: Expr
    domain: list[Interval]
    role: str


def _window_bound(input: dict, key: str) -> Rational | None:
    raw = str(input.get(key, "") or "").strip()
    return parse_number(raw, field=key) if raw else None


def _range(input: dict, low: str, high: str) -> tuple[Rational, Rational] | None:
    lo, hi = _window_bound(input, low), _window_bound(input, high)
    if lo is None or hi is None:
        return None
    if hi <= lo:
        raise InvalidInput("tc.error.window", field=high)
    if hi - lo > MAX_WIDTH:
        raise InvalidInput("tc.error.wide", field=high)
    return lo, hi


def _parse(input: dict) -> tuple[list[Curve], tuple[Rational, Rational], tuple[Rational, Rational] | None]:
    curves = []
    for i, raw in enumerate(list(input.get("functions", []))[: len(ROLES)]):
        if not str(raw).strip():
            continue
        f = parse_function(str(raw), field=f"functions.{i}")
        try:
            on = domain(f, X)
        except Unsupported:
            on = [Interval(-oo, oo)]
        curves.append(Curve(f"f_{i + 1}", f, on, ROLES[i]))
    if not curves:
        raise InvalidInput("tc.error.empty", field="functions.0")
    x = _range(input, "xmin", "xmax") or (Rational(-10), Rational(10))
    return curves, x, _range(input, "ymin", "ymax")


# ---------- searching ----------


def _at(fn, value: float) -> float:
    try:
        y = float(fn(value))
    except (ValueError, ZeroDivisionError, OverflowError, TypeError):
        return float("nan")
    return y if isfinite(y) else float("nan")


def _numeric_zeros(g: Expr, lo: float, hi: float) -> list[Rational]:
    """Sign changes of `g` on a fine grid, refined by bisection. A pole is not a zero."""
    fn = lambdify(X, g, modules="math")
    found: list[float] = []
    previous_x, previous = lo, _at(fn, lo)
    for i in range(1, _SAMPLES + 1):
        here = lo + (hi - lo) * i / _SAMPLES
        value = _at(fn, here)
        if value == 0:
            found.append(here)
        elif previous * value < 0:
            a, b, fa = previous_x, here, previous
            for _ in range(60):
                middle = (a + b) / 2
                fm = _at(fn, middle)
                if not isfinite(fm):
                    break
                if fa * fm <= 0:
                    b = middle
                else:
                    a, fa = middle, fm
            if abs(_at(fn, (a + b) / 2)) < 1e-6:
                found.append((a + b) / 2)
        previous_x, previous = here, value
    return [Rational(f"{v:.6f}") for v in found]


def _zeros_in(g: Expr, x: tuple[Rational, Rational], on: list[Interval]) -> tuple[list[Expr], bool]:
    """The zeros of `g` inside the window and the domain, and whether they are approximate."""
    approximate = g.has(sin, cos, tan, Abs)
    found: list[Expr] = []
    if not approximate:
        try:
            found = zeros(g, X)
        except Unsupported:
            approximate = True
    if approximate:
        found = _numeric_zeros(g, float(x[0]), float(x[1]))
    kept = []
    for at in found:
        try:
            if compare(x[0], at) <= 0 <= compare(x[1], at) and contains(on, at):
                kept.append(at)
        except Unsupported:
            continue
    return kept[:MAX_FEATURES], approximate


def _value(f: Expr, at: Expr, approximate: bool) -> Expr | None:
    if approximate:
        y = _at(lambdify(X, f, modules="math"), float(at))
        return Rational(f"{y:.6f}") if isfinite(y) else None
    value = f.subs(X, at)
    if value.is_extended_real is False or value.has(oo, -oo) or not value.evalf().is_real:
        return None
    return tidy(value)


def _writing(value: Expr, approximate: bool) -> tuple[str, str | None]:
    """How a coordinate is written, and the flag saying it is rounded."""
    if not approximate:
        return shown(value)
    rounded = f"{float(value):.3f}".replace(".", "{,}")
    return rounded, rounded


def _coordinate(step: Step, value: Expr, approximate: bool, role: str, how: str) -> tuple[str, str]:
    written, rough = _writing(value, approximate)
    value_id = step.value(value, role, derivation=how, latex=written if rough else None, approx=rough)
    return value_id, APPROX if rough else "="


def _feature(step: Step, at: Expr, y: Expr, approximate: bool, label: str, kind: str, how: str) -> dict:
    """Writes one point of interest and returns it for the drawing."""
    trace = step.trace
    x_id, x_is = _coordinate(step, at, approximate, "tc_abscissa", how)
    # A root is on the axis exactly, however its abscissa was found.
    y_id, y_is = _coordinate(step, y, approximate and kind != "R", "tc_ordinate", how)
    step.add(math(rf"{label}: \quad x {x_is} {trace.ref(x_id)} \qquad y {y_is} {trace.ref(y_id)}", [x_id, y_id]))
    return {"x": number(at), "y": number(y), "role": {"R": "vertex", "M": "optimum", "I": "point"}[kind], "label": label, "value": y_id if kind == "M" else x_id}


# ---------- the explanation ----------


def _study_curve(trace: Trace, phase: str, curve: Curve, x: tuple[Rational, Rational], counts: dict) -> list[dict]:
    step = trace.step("tc.curve", phase)
    step.title = text("tc.step.curve", name=tex(f"{curve.name}(x) = {to_latex(curve.f)}"))
    name = curve.name
    points = []

    if not curve.f.has(X):
        step.add(paragraph("tc.constant"))
        return points

    step.concept("racine")
    roots, approximate = _zeros_in(curve.f, x, curve.domain)
    step.add(paragraph("tc.roots" if roots else "tc.roots.none"))
    for at in roots:
        counts["R"] += 1
        points.append(_feature(step, at, Rational(0), approximate, f"R_{counts['R']}", "R", rf"{name}(x) = 0"))

    step.concept("extremum-local")
    slope = diff(curve.f, X)
    turning, approximate = _zeros_in(slope, x, curve.domain) if slope != 0 and not curve.f.has(Abs) else ([], False)
    found = []
    fn = lambdify(X, curve.f, modules="math")
    for at in turning:
        y = _value(curve.f, at, approximate)
        if y is None:
            continue
        # An extremum, not a flat inflection: the curve is on the same side on both sides.
        a, gap = float(at), float(x[1] - x[0]) * 1e-4
        before, after, here = _at(fn, a - gap), _at(fn, a + gap), float(y)
        if (before - here) * (after - here) > 0:
            found.append((at, y, before > here))
    step.add(paragraph("tc.extrema" if found else "tc.extrema.none"))
    for at, y, minimum in found:
        counts["M"] += 1
        step.add(paragraph("tc.minimum" if minimum else "tc.maximum"))
        points.append(_feature(step, at, y, approximate, f"M_{counts['M']}", "M", rf"{name}'(x) = 0"))
    if approximate:
        step.add(paragraph("tc.approximate"))
    return points


def _intersections(trace: Trace, phase: str, curves: list[Curve], x: tuple[Rational, Rational], counts: dict) -> list[dict]:
    step = trace.step("tc.crossings", phase)
    step.title = text("tc.step.crossings")
    step.concept("point-intersection")
    step.add(paragraph("tc.crossings"))
    points = []
    rough = False
    for i, first in enumerate(curves):
        for second in curves[i + 1 :]:
            pair = {"first": tex(first.name), "second": tex(second.name)}
            gap = first.f - second.f
            if gap.equals(0):
                step.add(paragraph("tc.crossings.same", **pair))
                continue
            on = first.domain
            found, approximate = _zeros_in(gap, x, on)
            found = [at for at in found if contains(second.domain, at)] if found else []
            if not found:
                step.add(paragraph("tc.crossings.none", **pair))
                continue
            step.add(paragraph("tc.crossings.pair", **pair))
            rough = rough or approximate
            for at in found:
                y = _value(first.f, at, approximate)
                if y is None:
                    continue
                counts["I"] += 1
                points.append(_feature(step, at, y, approximate, f"I_{counts['I']}", "I", rf"{first.name}(x) = {second.name}(x)"))
    if rough:
        step.add(paragraph("tc.approximate"))
    return points


def _heights(curves: list[Curve], x: tuple[Rational, Rational], points: list[dict]) -> tuple[float, float]:
    """A window in y that shows the points found and the bulk of the curves."""
    wide = {"x": x, "y": (-1e9, 1e9)}
    keep = [p["y"] for p in points if abs(p["y"]) < 1e6]
    for curve in curves:
        ys = sorted(y for branch in sample_curve(curve.f, curve.domain, wide) for _, y in branch)
        if ys:
            keep += [ys[int(0.05 * (len(ys) - 1))], ys[int(0.95 * (len(ys) - 1))]]
    low, high = (min(keep), max(keep)) if keep else (-5.0, 5.0)
    pad = max((high - low) * 0.1, 1.0)
    return round(low - pad, 3), round(high + pad, 3)


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    curves, x, y = _parse(input)
    trace = Trace(PAGE, input, options.get("locale", "fr"))
    phase = trace.phase("reading", "tc.phase.reading")
    counts = {"R": 0, "M": 0, "I": 0}
    points: list[dict] = []
    for curve in curves:
        points += _study_curve(trace, phase, curve, x, counts)
    if len(curves) > 1:
        points += _intersections(trace, phase, curves, x, counts)
    ys = y or _heights(curves, x, points)
    window = {"x": x, "y": ys}
    # Sampled one window further on every side, so that dragging does not uncover a blank.
    width, height = x[1] - x[0], Rational(str(ys[1])) - Rational(str(ys[0]))
    around = {"x": (x[0] - width, x[1] + width), "y": (Rational(str(ys[0])) - height, Rational(str(ys[1])) + height)}
    drawn = [
        {"branches": sample_curve(c.f, c.domain, around, n=1440), "role": c.role, "latex": rf"y = {c.name}(x)"}
        for c in curves
    ]
    inside = [p for p in points if ys[0] <= p["y"] <= ys[1]]
    trace.summary = {
        "status": "ok",
        "plot": plot("tc.figure", window, "x", "y", curves=drawn, points=inside),
        "points": [{"label": p["label"], "x": p["x"], "y": p["y"]} for p in points],
        "functions": [srepr(c.f) for c in curves],
    }
    return trace.to_dict()
