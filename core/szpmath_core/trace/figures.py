"""Tables, trees and drawings of the plane inside a trace (SPEC §6.3).

A `table` block has cells of notation or of words; a `tree` block is a tree of boxes with the
same kinds of cells; a `plot` block describes a drawing of the
plane: a shaded region, straight lines, level curves, arrows and points. Positions in a plot
are screen geometry: they are sent as decimal numbers, computed from the exact values, and
are never read back as results.
"""

from __future__ import annotations

import math

from sympy import Expr, Rational, Symbol, lambdify

from .model import text


def cell(latex: str) -> dict:
    """A cell of notation. A value is made clickable with `trace.ref(id)` inside the LaTeX."""
    return {"latex": latex}


def words(key: str, **params: dict) -> dict:
    """A cell of words: a sentence of the locale."""
    return {"text": text(key, **params)}


def tree(title_key: str, nodes: list[dict]) -> dict:
    """A drawn tree, from the root down.

    nodes   `{"id", "parent": id or None, "name": LaTeX, "lines": [cell(...) | words(...)], "leaf": bool,
            "branch"?: cell or words written on the branch that leads to the node, "marked"?: True on the
            path being followed}`; a parent comes before its children, which are drawn left to right
            in the order of the list
    """
    return {"type": "tree", "titleKey": title_key, "nodes": nodes}


def table(head: list[dict], rows: list[list[dict]], highlight: list[dict] | None = None) -> dict:
    """`highlight` items are `{"row": i, "role": pivot | target | changed | result | rejected}`."""
    out: dict = {"type": "table", "head": head, "rows": rows}
    if highlight:
        out["highlight"] = highlight
    return out


Point = tuple[Rational, Rational]


def clip(polygon: list[Point], a: Rational, b: Rational, c: Rational) -> list[Point]:
    """The part of a convex polygon where `a x + b y <= c` (exact)."""
    out: list[Point] = []
    for i, current in enumerate(polygon):
        previous = polygon[i - 1]
        side_current = a * current[0] + b * current[1] - c
        side_previous = a * previous[0] + b * previous[1] - c
        if (side_current < 0 < side_previous) or (side_previous < 0 < side_current):
            t = side_previous / (side_previous - side_current)
            out.append((previous[0] + t * (current[0] - previous[0]), previous[1] + t * (current[1] - previous[1])))
        if side_current <= 0:
            out.append(current)
    return out


def window_polygon(x: tuple[Rational, Rational], y: tuple[Rational, Rational]) -> list[Point]:
    return [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])]


def sample(expr: Expr, x: Symbol, y: Symbol, window: dict, n: int = 41) -> dict:
    """Values of `expr` on an n × n grid of the window, row by row from the bottom, for level curves.

    A point where the expression is not defined gives null.
    """
    f = lambdify((x, y), expr, modules="math")
    (x0, x1), (y0, y1) = window["x"], window["y"]
    values: list[float | None] = []
    for j in range(n):
        for i in range(n):
            try:
                value = float(f(x0 + (x1 - x0) * i / (n - 1), y0 + (y1 - y0) * j / (n - 1)))
            except (ValueError, ZeroDivisionError, OverflowError, TypeError):
                value = math.nan
            values.append(value if math.isfinite(value) else None)
    return {"nx": n, "ny": n, "values": values}


def plot(title_key: str, window: dict, x_label: str, y_label: str, *, region: list[Point] | None = None, lines: list[dict] | None = None,
         contours: list[dict] | None = None, arrows: list[dict] | None = None, points: list[dict] | None = None,
         curves: list[dict] | None = None, pin: bool = True, region_key: str | None = None) -> dict:
    """A drawing of the plane.

    window    `{"x": (lo, hi), "y": (lo, hi)}`
    region    the vertices of the shaded polygon, already limited to the window
    curves    `{"branches": [[(x, y), ...]], "role": main | secondary | third | fourth, "latex"?}`: graphs of functions,
              already limited to the window; separate branches are never joined
    lines     `{"a", "b", "c", "role": constraint | level | tangent | asymptote, "label"?, "latex"?}` for the line `a x + b y = c`;
              `label` is a short name drawn next to the line (`D_1`), `latex` its entry in the legend
    contours  `{"grid": sample(...), "levels": [...], "role": level | constraint}`
    arrows    `{"from": (x, y), "to": (x, y), "role": gradient | path}`
    points    `{"x", "y", "role": vertex | optimum | point, "label"?, "value"?}`; `value` is the id of the
              value the inspector opens when the point is clicked
    region_key  what the shaded polygon is, for the legend (a key of the locale)
    pin       False for a drawing that only belongs to its step (the decision of a test): the interface
              never pins it beside the explanation
    """
    number = float
    pair = lambda p: [number(p[0]), number(p[1])]
    out: dict = {
        "type": "plot",
        "titleKey": title_key,
        "window": {"x": pair(window["x"]), "y": pair(window["y"])},
        "xLabel": x_label,
        "yLabel": y_label,
        "lines": [{**line, "a": number(line["a"]), "b": number(line["b"]), "c": number(line["c"])} for line in lines or []],
        "contours": [{**contour, "levels": [number(level) for level in contour["levels"]]} for contour in contours or []],
        "arrows": [{**arrow, "from": pair(arrow["from"]), "to": pair(arrow["to"])} for arrow in arrows or []],
        "points": [{**point, "x": number(point["x"]), "y": number(point["y"])} for point in points or []],
    }
    if curves:
        out["curves"] = [{**curve, "branches": [[pair(p) for p in branch] for branch in curve["branches"]]} for curve in curves]
    if region:
        out["region"] = [pair(p) for p in region]
        if region_key:
            out["regionKey"] = region_key
    if not pin:
        out["pin"] = False
    return out
