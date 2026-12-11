"""Linear programme in two variables, solved by the vertex method (SPEC §11.6, §12.6).

The page reads an objective and a few inequality constraints, draws the feasible region,
computes its vertices, evaluates the objective at each of them and concludes; it then says
which constraints are binding at the optimum. Every dead end (empty region, objective
without bound, region without vertex) is a result with its explanation.
"""

from __future__ import annotations

import math as pymath
import random
from dataclasses import dataclass

from sympy import Expr, Integer, Rational, Symbol, ilcm, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...parsing import DECISION_NAMES, RELATION_LATEX, parse_expression, parse_number, parse_relation
from ...printing import decimal_latex, point_latex, to_latex
from ...trace.figures import cell, clip, plot, table, window_polygon, words
from ...trace.matrices import par
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "programmation-lineaire"
MAX_CONSTRAINTS = 5
FAMILIES = (("x", "y"), ("x1", "x2"))
VERTEX_NAMES = "ABCDEFGHIJKLMN"
APPROX = r"\approx"
Point = tuple[Rational, Rational]


@dataclass(frozen=True)
class Line:
    """The boundary `a x + b y = c` of a constraint, and the side that is kept."""

    a: Rational
    b: Rational
    c: Rational
    sign: str  # "<=" | ">="
    kind: str  # "constraint" | "sign"
    name: str  # LaTeX used in sentences: `D_{1}`, or the equation of an axis

    def at(self, p: Point) -> Rational:
        return self.a * p[0] + self.b * p[1]

    def holds(self, p: Point) -> bool:
        return self.at(p) <= self.c if self.sign == "<=" else self.at(p) >= self.c

    def allows(self, d: Point) -> bool:
        """True when moving along `d` never leaves the half-plane."""
        return self.at(d) <= 0 if self.sign == "<=" else self.at(d) >= 0


@dataclass
class Problem:
    sense: str
    symbols: tuple[Symbol, Symbol]
    p: Rational
    q: Rational
    k: Rational
    name: str
    lines: list[Line]
    typed: list[tuple[Expr, str, Expr]]
    nonneg: bool

    @property
    def objective(self) -> Expr:
        return self.p * self.symbols[0] + self.q * self.symbols[1] + self.k

    def value(self, point: Point) -> Rational:
        return self.p * point[0] + self.q * point[1] + self.k

    def better(self, a: Rational, b: Rational) -> bool:
        return a > b if self.sense == "max" else a < b


@dataclass
class Vertex:
    point: Point
    pair: tuple[int, int]
    name: str = ""


@dataclass
class Geometry:
    candidates: list[tuple[Point, tuple[int, int]]]
    vertices: list[Vertex]
    rejected: list[tuple[Point, tuple[int, int], int]]
    status: str  # optimal | infeasible | unbounded | no_vertex
    bounded: bool
    best: list[int]
    unique: bool
    direction: Point | None = None


# ---------- reading the input ----------


def _parse(input: dict) -> Problem:
    sense = input.get("sense", "max")
    if sense not in ("max", "min"):
        raise InvalidInput("pl.error.sense", field="sense")
    objective = parse_expression(str(input.get("objective", "")), DECISION_NAMES, field="objective")
    raw = input.get("constraints")
    if not isinstance(raw, list):
        raise InvalidInput("pl.error.no_constraint", field="constraints.0")
    typed: list[tuple[int, Expr, str, Expr]] = []
    for index, entry in enumerate(raw):
        if str(entry or "").strip():
            typed.append((index, *parse_relation(str(entry), DECISION_NAMES, field=f"constraints.{index}")))
    if not typed:
        raise InvalidInput("pl.error.no_constraint", field="constraints.0")
    if len(typed) > MAX_CONSTRAINTS:
        raise InvalidInput("pl.error.too_many", field=f"constraints.{typed[MAX_CONSTRAINTS][0]}")

    used = {s.name for s in objective.free_symbols} | {s.name for _, left, _, right in typed for s in (left - right).free_symbols}
    family = next((f for f in FAMILIES if used <= set(f)), None)
    if family is None:
        raise InvalidInput("pl.error.variables", field="objective")
    x, y = (Symbol(name, real=True) for name in family)

    def linear(expr: Expr, where: str) -> tuple[Rational, Rational, Rational]:
        poly = expr.as_poly(x, y)
        if poly is None or poly.total_degree() > 1 or not all(c.is_Rational for c in poly.coeffs()):
            raise InvalidInput("pl.error.not_linear", field=where)
        return poly.coeff_monomial((1, 0)), poly.coeff_monomial((0, 1)), poly.coeff_monomial((0, 0))

    p, q, k = linear(objective, "objective")
    if p == 0 and q == 0:
        raise InvalidInput("pl.error.constant_objective", field="objective")
    lines: list[Line] = []
    for index, left, sign, right in typed:
        a, b, constant = linear(left - right, f"constraints.{index}")
        if a == 0 and b == 0:
            raise InvalidInput("pl.error.constant_constraint", field=f"constraints.{index}")
        if sign == "=":
            raise InvalidInput("pl.error.equality", field=f"constraints.{index}")
        lines.append(Line(a, b, -constant, sign, "constraint", f"D_{{{len(lines) + 1}}}"))
    nonneg = bool(input.get("nonneg", True))
    if nonneg:
        lines.append(Line(Integer(1), Integer(0), Integer(0), ">=", "sign", f"{to_latex(x)} = 0"))
        lines.append(Line(Integer(0), Integer(1), Integer(0), ">=", "sign", f"{to_latex(y)} = 0"))
    name = "z" if family == FAMILIES[1] else "f"
    return Problem(sense, (x, y), p, q, k, name, lines, [(left, sign, right) for _, left, sign, right in typed], nonneg)


# ---------- geometry (exact) ----------


def _intersection(first: Line, second: Line) -> Point | None:
    det = first.a * second.b - second.a * first.b
    if det == 0:
        return None
    return (first.c * second.b - second.c * first.b) / det, (first.a * second.c - second.a * first.c) / det


def _geometry(problem: Problem) -> Geometry:
    lines = problem.lines
    candidates: list[tuple[Point, tuple[int, int]]] = []
    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            point = _intersection(lines[i], lines[j])
            if point is not None and all(point != seen for seen, _ in candidates):
                candidates.append((point, (i, j)))
    vertices = [Vertex(point, pair) for point, pair in candidates if all(line.holds(point) for line in lines)]
    rejected = [(point, pair, next(n for n, line in enumerate(lines) if not line.holds(point))) for point, pair in candidates if not all(line.holds(point) for line in lines)]

    # Directions along which one can go for ever without leaving the region.
    directions: list[Point] = []
    for line in lines:
        inward = (-line.a, -line.b) if line.sign == "<=" else (line.a, line.b)
        for d in ((line.b, -line.a), (-line.b, line.a), inward):
            if all(other.allows(d) for other in lines) and d not in directions:
                directions.append(d)
    gain = lambda d: (problem.p * d[0] + problem.q * d[1]) * (1 if problem.sense == "max" else -1)

    if not vertices:
        # Without a vertex the region is empty, or a strip or a half-plane (all boundaries parallel).
        on_boundary = [(line.c / line.a, Integer(0)) if line.a != 0 else (Integer(0), line.c / line.b) for line in lines]
        nonempty = not candidates and any(all(line.holds(point) for line in lines) for point in on_boundary)
        return Geometry(candidates, [], rejected, "no_vertex" if nonempty else "infeasible", False, [], False)

    # Counter-clockwise, starting from the origin when it is a vertex, otherwise from the lowest point on the left.
    cx = sum(float(v.point[0]) for v in vertices) / len(vertices)
    cy = sum(float(v.point[1]) for v in vertices) / len(vertices)
    vertices.sort(key=lambda v: pymath.atan2(float(v.point[1]) - cy, float(v.point[0]) - cx))
    start = min(range(len(vertices)), key=lambda n: (vertices[n].point != (0, 0), vertices[n].point[0] + vertices[n].point[1], vertices[n].point[0]))
    vertices = vertices[start:] + vertices[:start]
    letters = iter(VERTEX_NAMES)
    for vertex in vertices:
        vertex.name = "O" if vertex.point == (0, 0) else next(letters)

    improving = next((d for d in directions if gain(d) > 0), None)
    if improving is not None:
        return Geometry(candidates, vertices, rejected, "unbounded", False, [], False, improving)
    values = [problem.value(v.point) for v in vertices]
    top = max(values) if problem.sense == "max" else min(values)
    best = [n for n, value in enumerate(values) if value == top]
    flat = next((d for d in directions if gain(d) == 0), None)
    return Geometry(candidates, vertices, rejected, "optimal", not directions, best, len(best) == 1 and flat is None, flat)


def _window(problem: Problem, geometry: Geometry) -> dict:
    """The part of the plane to draw: the vertices, and the points where the lines cut the axes when they are near."""
    out = {}
    for axis in (0, 1):
        marks = [v.point[axis] for v in geometry.vertices]
        cap = 2 * max(marks) if marks and max(marks) > 0 else None
        for line in problem.lines:
            coefficient = line.a if axis == 0 else line.b
            if line.kind == "constraint" and coefficient != 0 and line.c / coefficient > 0 and (cap is None or line.c / coefficient <= cap):
                marks.append(line.c / coefficient)
        low = min([Integer(0), *marks])
        high = max([low + 1, *marks])
        span = high - low
        out["x" if axis == 0 else "y"] = (low - span * Rational(2, 25), high + span * Rational(3, 25))
    return out


def _region(problem: Problem, window: dict) -> list[Point]:
    polygon = window_polygon(window["x"], window["y"])
    for line in problem.lines:
        polygon = clip(polygon, line.a, line.b, line.c) if line.sign == "<=" else clip(polygon, -line.a, -line.b, -line.c)
    return polygon


# ---------- notation ----------


def _signed(parts: list[tuple[bool, str]]) -> str:
    """Joins terms given as (negative, body) into a sum."""
    if not parts:
        return "0"
    out = ("-" if parts[0][0] else "") + parts[0][1]
    for negative, body in parts[1:]:
        out += (" - " if negative else " + ") + body
    return out


def _equation_side(problem: Problem, a: Rational, b: Rational, known: dict[int, Rational] | None = None) -> str:
    """`a x + b y`, with the known coordinates written in place of their variable (`3 \\times 4 + 2 y`)."""
    known = known or {}
    parts: list[tuple[bool, str]] = []
    for index, coefficient in enumerate((a, b)):
        if coefficient == 0:
            continue
        size = abs(coefficient)
        if index in known:
            body = par(known[index]) if size == 1 else rf"{to_latex(size)} \times {par(known[index])}"
        else:
            body = to_latex(size * problem.symbols[index])
        parts.append((coefficient < 0, body))
    return _signed(parts)


def _distinct(links: tuple[str, ...]) -> list[str]:
    return [link for n, link in enumerate(links) if n == 0 or links[n - 1] != link]


def _chain(*links: str) -> str:
    """Equations linked by `⟹`, without repeating one."""
    return r" \ \Longrightarrow\ ".join(_distinct(links))


def _equal(*links: str) -> str:
    """A computation and its result, written once when they are the same."""
    return " = ".join(_distinct(links))


def _line_equation(problem: Problem, line: Line) -> str:
    return f"{_equation_side(problem, line.a, line.b)} = {to_latex(line.c)}"


def _constraint_latex(problem: Problem, line: Line) -> str:
    return f"{_equation_side(problem, line.a, line.b)} {RELATION_LATEX[line.sign]} {to_latex(line.c)}"


def _in_table(line: Line) -> str:
    return line.name if line.kind == "constraint" else rf"\left({line.name}\right)"


def _statement(problem: Problem) -> str:
    x, y = (to_latex(s) for s in problem.symbols)
    rows = [f"{to_latex(left)} {RELATION_LATEX[sign]} {to_latex(right)}" for left, sign, right in problem.typed]
    if problem.nonneg:
        rows.append(rf"{x} \ge 0,\ {y} \ge 0")
    body = r" \\ ".join(rows)
    return rf"\{problem.sense}\ {_objective_name(problem)} = {to_latex(problem.objective)} \qquad \left\{{\begin{{array}}{{l}} {body} \end{{array}}\right."


def _objective_name(problem: Problem) -> str:
    return "z" if problem.name == "z" else rf"f({to_latex(problem.symbols[0])}, {to_latex(problem.symbols[1])})"


def _axis_label(symbol: Symbol) -> str:
    return symbol.name if len(symbol.name) == 1 else f"{symbol.name[0]}_{symbol.name[1:]}"


# ---------- the explanation ----------


def _explain_lines(step: Step, problem: Problem) -> None:
    origin = (Integer(0), Integer(0))
    for line in problem.lines:
        if line.kind != "constraint":
            continue
        step.add(math(rf"{line.name} :\ {_line_equation(problem, line)}"))
        if line.a == 0 or line.b == 0:
            axis = 1 if line.a == 0 else 0
            value = line.c / (line.b if line.a == 0 else line.a)
            step.add(paragraph("pl.line.horizontal" if axis == 1 else "pl.line.vertical", name=tex(line.name), value=tex(value)))
        else:
            if line.c == 0:
                first, second = origin, ((line.b, -line.a) if line.b * line.a < 0 else (-line.b, line.a))
            else:
                first, second = (line.c / line.a, Integer(0)), (Integer(0), line.c / line.b)
            step.add(paragraph("pl.line.points", name=tex(line.name), first=tex(point_latex(first)), second=tex(point_latex(second))))
        probe = origin if line.at(origin) != line.c else next(p for p in ((Integer(1), Integer(0)), (Integer(0), Integer(1))) if line.at(p) != line.c)
        value = line.at(probe)
        inside = line.holds(probe)
        relation = RELATION_LATEX[line.sign] if inside else ("<" if value < line.c else ">")
        side = _equation_side(problem, line.a, line.b, {0: probe[0], 1: probe[1]})
        check = f"{_equal(side, to_latex(value))} {relation} {to_latex(line.c)}"
        step.add(paragraph("pl.line.side.in" if inside else "pl.line.side.out", point=tex(point_latex(probe)), check=tex(check)))


def _explain_vertex(step: Step, problem: Problem, vertex: Vertex) -> tuple[str, str]:
    """Writes how the coordinates of a vertex are found; returns the ids of the two coordinates."""
    first, second = (problem.lines[n] for n in vertex.pair)
    symbols = problem.symbols
    point = vertex.point

    def single(line: Line) -> int | None:
        return 0 if line.b == 0 else 1 if line.a == 0 else None

    def solved(index: int, line: Line) -> str:
        coefficient = line.a if index == 0 else line.b
        return _chain(_line_equation(problem, line), f"{to_latex(symbols[index])} = {to_latex(line.c / coefficient)}")

    if single(first) is not None and single(second) is not None:
        step.add(paragraph("pl.vertex.direct"))
        derivations = {single(line): solved(single(line), line) for line in (first, second)}
    elif single(first) is not None or single(second) is not None:
        simple, other = (first, second) if single(first) is not None else (second, first)
        known = single(simple)
        unknown = 1 - known
        derivations = {known: solved(known, simple)}
        step.add(paragraph("pl.vertex.substitute", line=tex(simple.name), known=tex(f"{to_latex(symbols[known])} = {to_latex(point[known])}"), other=tex(other.name)))
        derivations[unknown] = _back(problem, other, known, point)
        step.add(math(derivations[unknown]))
    else:
        step.add(math(
            rf"\begin{{cases}} {_line_equation(problem, first)} & (1) \\ {_line_equation(problem, second)} & (2) \end{{cases}}"
        ))
        coefficients = lambda line: (line.a, line.b)
        gone = 0 if abs(first.a) == abs(second.a) and abs(first.b) != abs(second.b) else 1
        kept = 1 - gone
        e1, e2 = coefficients(first)[gone], coefficients(second)[gone]
        if e1.is_Integer and e2.is_Integer:
            common = ilcm(e1, e2)
            m1, m2 = common / abs(e1), common / abs(e2) * (1 if e1 * e2 > 0 else -1)
        else:
            m1, m2 = abs(e2), e1 * (1 if e2 > 0 else -1)
        scaled = lambda m: "" if m == 1 else rf"{to_latex(m)} \times "
        combination = rf"{scaled(m1)}(1) {'-' if m2 > 0 else '+'} {scaled(abs(m2))}(2)"
        left = m1 * coefficients(first)[kept] - m2 * coefficients(second)[kept]
        right = m1 * first.c - m2 * second.c
        step.add(paragraph("pl.vertex.eliminate", combination=tex(combination), variable=tex(symbols[gone])))
        derivations = {kept: _chain(f"{to_latex(left * symbols[kept])} = {to_latex(right)}", f"{to_latex(symbols[kept])} = {to_latex(point[kept])}")}
        step.add(math(derivations[kept]))
        use_second = abs(e2) == 1 and abs(e1) != 1
        step.add(paragraph("pl.vertex.back", equation=tex("(2)" if use_second else "(1)")))
        derivations[gone] = _back(problem, second if use_second else first, kept, point)
        step.add(math(derivations[gone]))

    ids = tuple(step.value(point[index], "coordinate", derivation=derivations[index]) for index in (0, 1))
    step.add(math(rf"{vertex.name}\ {point_latex([step.trace.ref(i) for i in ids])}", list(ids)))
    return ids


def _back(problem: Problem, line: Line, known: int, point: Point) -> str:
    """One coordinate being known, the other one from the equation of `line`."""
    unknown = 1 - known
    coefficients = (line.a, line.b)
    rest = line.c - coefficients[known] * point[known]
    replaced = _equation_side(problem, line.a, line.b, {known: point[known]} if point[known] != 0 else None)
    return _chain(
        f"{replaced if point[known] != 0 else to_latex(coefficients[unknown] * problem.symbols[unknown])} = {to_latex(line.c)}",
        f"{to_latex(coefficients[unknown] * problem.symbols[unknown])} = {to_latex(rest)}",
        f"{to_latex(problem.symbols[unknown])} = {to_latex(point[unknown])}",
    )


def _violation(problem: Problem, line: Line, point: Point) -> str:
    value = line.at(point)
    relation = "<" if value < line.c else ">"
    if line.kind == "sign":
        symbol = problem.symbols[0] if line.b == 0 else problem.symbols[1]
        return f"{to_latex(symbol)} = {to_latex(value)} {relation} 0"
    side = _equation_side(problem, line.a, line.b, {0: point[0], 1: point[1]})
    return f"{_equal(side, to_latex(value))} {relation} {to_latex(line.c)}"


def _figure(problem: Problem, geometry: Geometry, values: dict[str, str] | None = None) -> dict:
    """The drawing: the region and the lines; with `values`, also the vertices and the optimal level line."""
    window = _window(problem, geometry)
    lines = [
        {"a": line.a, "b": line.b, "c": line.c, "role": "constraint", "label": line.name.replace("{", "").replace("}", ""), "latex": rf"{line.name} :\ {_line_equation(problem, line)}"}
        for line in problem.lines if line.kind == "constraint"
    ]
    points = []
    if values is not None:
        for n, vertex in enumerate(geometry.vertices):
            points.append({"x": vertex.point[0], "y": vertex.point[1], "role": "optimum" if n in geometry.best else "vertex", "label": vertex.name, "value": values[vertex.name]})
        if geometry.best:
            top = problem.value(geometry.vertices[geometry.best[0]].point)
            lines.append({"a": problem.p, "b": problem.q, "c": top - problem.k, "role": "level", "latex": f"{_objective_name(problem)} = {to_latex(top)}"})
    return plot(
        "pl.figure", window, _axis_label(problem.symbols[0]), _axis_label(problem.symbols[1]),
        region=_region(problem, window) if geometry.status != "infeasible" else None, lines=lines, points=points,
    )


def _with_decimal(value: Rational, decimals: int, locale: str) -> str | None:
    decimal = decimal_latex(value, decimals, locale)
    if decimal is None:
        return None
    return rf"{to_latex(value, locale)} {'=' if decimal[1] else APPROX} {decimal[0]}"


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    geometry = _geometry(problem)
    locale = options.get("locale", "fr")
    echoed = {"sense": problem.sense, "objective": str(input.get("objective", "")), "constraints": [str(c or "") for c in input.get("constraints", [])], "nonneg": problem.nonneg}
    trace = Trace(PAGE, echoed, locale)
    sense = problem.sense
    name = _objective_name(problem)
    trace.intro = [paragraph(f"pl.intro.{sense}"), math(_statement(problem))]
    trace.summary = {
        "status": geometry.status, "sense": sense, "variables": [s.name for s in problem.symbols], "objective": srepr(problem.objective),
        "vertices": [{"name": v.name, "point": [srepr(c) for c in v.point], "value": srepr(problem.value(v.point))} for v in geometry.vertices],
        "optimum": None, "saturated": [],
    }

    # 1. The lines and the region.
    region = trace.phase("region", "pl.phase.region")
    lines_step = trace.step("pl.lines", region)
    lines_step.title = text("pl.step.lines")
    lines_step.concept("contrainte", "demi-plan", "region-admissible")
    lines_step.add(paragraph("pl.lines.intro"))
    _explain_lines(lines_step, problem)
    if problem.nonneg:
        x, y = (to_latex(s) for s in problem.symbols)
        lines_step.concept("contraintes-de-signe")
        lines_step.add(paragraph("pl.lines.sign", signs=tex(rf"{x} \ge 0,\ {y} \ge 0")))
    lines_step.add(_figure(problem, geometry))
    status_question = {
        "id": "status", "kind": "pl.status", "stepId": lines_step.id, "answerType": "choice", "prompt": text("pl.q.status"), "decomposes": False,
        "options": [{"id": status, "key": f"pl.status.{status}"} for status in ("optimal", "infeasible", "unbounded")],
    }
    if geometry.status in ("infeasible", "no_vertex"):
        lines_step.add(result(f"pl.region.{geometry.status}", tone="rejected"))
        trace.conclusion = [result(f"pl.conclusion.{geometry.status}", tone="rejected")]
        if geometry.status == "infeasible":
            trace.questions.append(status_question)
        else:
            trace.questions.append({**status_question, "kind": "pl.status_no_vertex", "prompt": text("pl.q.no_vertex"), "options": [{"id": choice, "key": f"pl.choice.{choice}"} for choice in ("yes", "no")]})
        return trace.to_dict()
    lines_step.add(paragraph("pl.region.bounded" if geometry.bounded else "pl.region.unbounded"))

    # 2. The vertices.
    vertices_step = trace.step("pl.vertices", region)
    vertices_step.title = text("pl.step.vertices")
    vertices_step.concept("sommet-region", "methode-des-sommets")
    vertices_step.add(paragraph("pl.vertices.intro"))
    coordinates: dict[str, tuple[str, str]] = {}
    vertex_steps: dict[str, str] = {}
    for vertex in geometry.vertices:
        child = vertices_step.child("pl.vertex")
        first, second = (problem.lines[n] for n in vertex.pair)
        child.title = text("pl.vertex.title", name=tex(vertex.name), first=tex(first.name), second=tex(second.name))
        coordinates[vertex.name] = _explain_vertex(child, problem, vertex)
        vertex_steps[vertex.name] = child.id
    if geometry.rejected:
        child = vertices_step.child("pl.rejected")
        child.title = text("pl.rejected.title")
        for point, pair, violated in geometry.rejected:
            first, second, broken = problem.lines[pair[0]], problem.lines[pair[1]], problem.lines[violated]
            constraint = broken.name if broken.kind == "constraint" else rf"{to_latex(problem.symbols[0] if broken.b == 0 else problem.symbols[1])} \ge 0"
            child.add(paragraph("pl.rejected.item", point=tex(point_latex(point)), first=tex(first.name), second=tex(second.name), check=tex(_violation(problem, broken, point)), line=tex(constraint)))
    vertices_step.add(paragraph("pl.vertices.count", count=plain(len(geometry.vertices)), list=tex(r",\ ".join(v.name for v in geometry.vertices))))

    # 3. The objective at each vertex.
    optimum_phase = trace.phase("optimum", "pl.phase.optimum")
    table_step = trace.step("pl.evaluate", optimum_phase)
    table_step.title = text("pl.step.evaluate", name=tex(name))
    table_step.concept("fonction-objectif", "methode-des-sommets")
    table_step.add(paragraph("pl.evaluate.intro", name=tex(name)))
    value_ids: dict[str, str] = {}
    rows = []
    for vertex in geometry.vertices:
        total = problem.value(vertex.point)
        parts = _equation_side(problem, problem.p, problem.q, {0: vertex.point[0], 1: vertex.point[1]})
        if problem.k != 0:
            parts += (" - " if problem.k < 0 else " + ") + to_latex(abs(problem.k))
        value_ids[vertex.name] = table_step.value(total, "objective_value", derivation=f"{parts} = {to_latex(total)}")
        first, second = (problem.lines[n] for n in vertex.pair)
        rows.append([
            cell(rf"{vertex.name}\ {point_latex([trace.ref(i) for i in coordinates[vertex.name]])}"),
            cell(rf"{_in_table(first)} \cap {_in_table(second)}"),
            cell(f"{parts} = {trace.ref(value_ids[vertex.name])}"),
        ])
    head = [words("pl.table.vertex"), words("pl.table.from"), cell(f"{name} = {to_latex(problem.objective)}")]
    table_step.add(table(head, rows, [{"row": n, "role": "result"} for n in geometry.best]))

    vertices_question = {
        "id": "vertices", "kind": "pl.vertices", "stepId": vertices_step.id, "answerType": "choices", "prompt": text("pl.q.vertices"), "decomposes": False,
        "options": [{"id": str(n), "latex": point_latex(point)} for n, (point, _) in enumerate(_ordered_candidates(geometry))],
    }
    trace.questions.append(vertices_question)

    if geometry.status == "unbounded":
        table_step.add(callout("warning", f"pl.unbounded.{sense}", name=tex(name), direction=tex(point_latex(geometry.direction))))
        table_step.add(_figure(problem, geometry, value_ids))
        trace.conclusion = [result(f"pl.conclusion.unbounded.{sense}", tone="rejected", name=tex(name))]
        trace.questions.append(status_question)
        return trace.to_dict()

    # 4. The optimum.
    best = [geometry.vertices[n] for n in geometry.best]
    top = problem.value(best[0].point)
    top_id = value_ids[best[0].name]
    optimum_step = trace.step("pl.optimum", optimum_phase)
    optimum_step.title = text("pl.step.optimum")
    optimum_step.concept("droite-de-niveau", "programme-lineaire")
    optimum_step.add(paragraph(f"pl.optimum.{sense}", value=val(top_id), name=tex(best[0].name)))
    optimum_step.add(_figure(problem, geometry, value_ids))
    optimum_step.add(callout("alternative", f"pl.alternative.level.{sense}", name=tex(name), level=tex(f"{name} = {to_latex(top)}")))
    if len(best) > 1:
        optimum_step.add(callout("remark", "pl.optimum.segment", first=tex(best[0].name), second=tex(best[1].name), value=val(top_id)))
    elif not geometry.unique:
        optimum_step.add(callout("remark", "pl.optimum.ray", name=tex(best[0].name), direction=tex(point_latex(geometry.direction))))
    if any(not c.is_Integer for c in best[0].point):
        optimum_step.add(callout("remark", "pl.optimum.fractional"))

    # 5. The binding constraints, at the first optimal vertex.
    point = best[0].point
    saturation = trace.step("pl.saturation", optimum_phase)
    saturation.title = text("pl.step.saturation")
    saturation.concept("contrainte-saturee")
    saturation.add(paragraph("pl.saturation.intro", name=tex(best[0].name)))
    rows, marks, saturated = [], [], []
    for n, line in enumerate(problem.lines):
        value = line.at(point)
        slack = line.c - value if line.sign == "<=" else value - line.c
        side = _equation_side(problem, line.a, line.b, {0: point[0], 1: point[1]})
        slack_id = saturation.value(slack, "slack", derivation=(f"{to_latex(line.c)} - {par(value)}" if line.sign == "<=" else f"{to_latex(value)} - {par(line.c)}") + f" = {to_latex(slack)}")
        label = rf"{line.name} :\ {_constraint_latex(problem, line)}" if line.kind == "constraint" else _constraint_latex(problem, line)
        rows.append([cell(label), cell(_equal(side, to_latex(value))), cell(trace.ref(slack_id))])
        if slack == 0:
            saturated.append(n)
            marks.append({"row": n, "role": "pivot"})
    saturation.add(table([words("pl.table.constraint"), words("pl.table.at", name=tex(best[0].name)), words("pl.table.slack")], rows, marks))
    binding = [problem.lines[n] for n in saturated if problem.lines[n].kind == "constraint"]
    zero = [problem.lines[n] for n in saturated if problem.lines[n].kind == "sign"]
    resources = [line for line in problem.lines if line.kind == "constraint"]
    if binding:
        saturation.add(paragraph("pl.saturation.constraints", count=plain(len(binding)), list=tex(r",\ ".join(line.name for line in binding))))
    else:
        saturation.add(paragraph("pl.saturation.none"))
    if zero:
        saturation.add(paragraph("pl.saturation.sign", list=tex(r",\ ".join(line.name for line in zero))))
    if len(binding) < len(resources):
        saturation.add(paragraph("pl.saturation.slack"))

    # Conclusion.
    trace.conclusion = [result(f"pl.conclusion.{sense}", name=tex(name), value=val(top_id), vertex=tex(best[0].name), point=tex(point_latex(point)))]
    decimals = [_with_decimal(c, int(options.get("rounding", 2)), locale) for c in (*point, top)]
    if any(decimals):
        shown = [d or to_latex(c, locale) for d, c in zip(decimals, (*point, top), strict=True)]
        trace.conclusion.append(paragraph("pl.conclusion.decimal", x=tex(f"{to_latex(problem.symbols[0])} = {shown[0]}"), y=tex(f"{to_latex(problem.symbols[1])} = {shown[1]}"), value=tex(f"{name} = {shown[2]}")))
    trace.summary["optimum"] = {"point": [srepr(c) for c in point], "value": srepr(top), "unique": geometry.unique, "vertices": [v.name for v in best]}
    trace.summary["saturated"] = saturated

    # Checkpoints: the vertices, the vertex where two constraints meet, the optimum, the binding constraints.
    crossing = next((v for v in geometry.vertices if all(problem.lines[n].kind == "constraint" and problem.lines[n].a != 0 and problem.lines[n].b != 0 for n in v.pair)), None)
    if crossing is not None:
        first, second = (problem.lines[n] for n in crossing.pair)
        trace.questions.append({
            "id": "vertex", "kind": "pl.vertex", "stepId": vertex_steps[crossing.name], "answerType": "expressions", "decomposes": False,
            "prompt": text("pl.q.vertex", first=tex(first.name), second=tex(second.name)),
            "options": [{"id": "x", "latex": to_latex(problem.symbols[0])}, {"id": "y", "latex": to_latex(problem.symbols[1])}],
        })
    trace.questions.append({
        "id": "optimum", "kind": "pl.optimum", "stepId": optimum_step.id, "answerType": "expressions", "decomposes": False, "prompt": text(f"pl.q.optimum.{sense}"),
        "options": [{"id": "x", "latex": to_latex(problem.symbols[0])}, {"id": "y", "latex": to_latex(problem.symbols[1])}, {"id": "value", "latex": problem.name}],
    })
    if geometry.unique:
        trace.questions.append({
            "id": "saturated", "kind": "pl.saturated", "stepId": saturation.id, "answerType": "choices", "decomposes": False, "prompt": text("pl.q.saturated"),
            "options": [{"id": str(n), "latex": _constraint_latex(problem, line)} for n, line in enumerate(problem.lines)],
        })
    return trace.to_dict()


def _ordered_candidates(geometry: Geometry) -> list[tuple[Point, tuple[int, int]]]:
    return sorted(geometry.candidates, key=lambda item: item[0])


# ---------- practice ----------


def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None, **params: str) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = params
    if wrong:
        out["wrong"] = wrong
    return out


def _numbers(answer: dict, ids: tuple[str, ...]) -> dict[str, Rational]:
    typed = answer.get("values", {}) or {}
    return {key: parse_number(str(typed.get(key, "")), field=f"values.{key}") for key in ids}


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, `valid-alternative` (accepted, with a note), or `incorrect`."""
    problem = _parse(context)
    geometry = _geometry(problem)

    if kind in ("pl.status", "pl.status_no_vertex"):
        choice = str(answer.get("choice", ""))
        if not choice:
            raise InvalidInput("pl.check.no_choice", field="choice")
        expected = "no" if kind == "pl.status_no_vertex" else geometry.status
        return _verdict("correct") if choice == expected else _verdict("incorrect", f"pl.check.status.{geometry.status}")

    if kind in ("pl.vertices", "pl.saturated"):
        selected = {str(s) for s in answer.get("selected", []) or []}
        if not selected:
            raise InvalidInput("pl.check.no_choice", field="selected")
        if kind == "pl.vertices":
            points = [point for point, _ in _ordered_candidates(geometry)]
            expected = {str(n) for n, point in enumerate(points) if any(v.point == point for v in geometry.vertices)}
            if selected == expected:
                return _verdict("correct")
            return _verdict("incorrect", "pl.check.vertices.outside" if selected - expected else "pl.check.vertices.missing")
        point = geometry.vertices[geometry.best[0]].point
        expected = {str(n) for n, line in enumerate(problem.lines) if line.at(point) == line.c}
        if selected == expected:
            return _verdict("correct")
        return _verdict("incorrect", "pl.check.saturated.extra" if selected - expected else "pl.check.saturated.missing")

    if kind == "pl.vertex":
        crossing = next(v for v in geometry.vertices if all(problem.lines[n].kind == "constraint" and problem.lines[n].a != 0 and problem.lines[n].b != 0 for n in v.pair))
        given = _numbers(answer, ("x", "y"))
        wrong = [key for key, expected in zip(("x", "y"), crossing.point, strict=True) if given[key] != expected]
        if not wrong:
            return _verdict("correct")
        on_one = any(problem.lines[n].at((given["x"], given["y"])) == problem.lines[n].c for n in crossing.pair)
        return _verdict("incorrect", "pl.check.vertex.one_line" if on_one else "pl.check.vertex", wrong)

    if kind == "pl.optimum":
        given = _numbers(answer, ("x", "y", "value"))
        point = (given["x"], given["y"])
        top = problem.value(geometry.vertices[geometry.best[0]].point)
        feasible = all(line.holds(point) for line in problem.lines)
        if feasible and problem.value(point) == top:
            if given["value"] != top:
                return _verdict("incorrect", "pl.check.optimum.value", ["value"])
            if any(v.point == point for v in geometry.vertices):
                return _verdict("correct")
            return _verdict("valid-alternative", "pl.check.optimum.segment")
        if not feasible:
            return _verdict("incorrect", "pl.check.optimum.outside", ["x", "y"])
        if any(v.point == point for v in geometry.vertices):
            return _verdict("incorrect", "pl.check.optimum.not_best", ["x", "y"])
        return _verdict("incorrect", "pl.check.optimum.inside", ["x", "y"])

    raise InvalidInput("pl.check.unknown", field="kind")


# ---------- new exercises ----------


def _term(coefficient: int, name: str) -> str:
    return name if coefficient == 1 else f"{coefficient}{name}"


def _linear_text(a: int, b: int, names: tuple[str, str]) -> str:
    return " + ".join(_term(c, n) for c, n in zip((a, b), names, strict=True) if c)


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """An exercise of the size of the course's: integer data, two or three constraints, a hand-drawn region."""
    rng = random.Random(seed)
    while True:
        names = FAMILIES[0] if level <= 1 else rng.choice(FAMILIES)
        minimise = level >= 3 and rng.random() < 0.5
        px, py = rng.randint(1, 7), rng.randint(1, 7)
        normals = [(rng.randint(1, 5), rng.randint(1, 5)) for _ in range(2)]
        constraints = [(a, b, a * px + b * py) for a, b in normals]
        if level >= 3 and not minimise:
            # A third constraint on one variable, and a crossing that need not be a whole point.
            constraints[1] = (constraints[1][0], constraints[1][1], constraints[1][2] + rng.randint(0, 2))
            constraints.append((1, 0, rng.randint(px, px + 2)) if rng.random() < 0.5 else (0, 1, rng.randint(py, py + 2)))
        elif level == 2 and rng.random() < 0.5:
            constraints.append((1, 0, rng.randint(px, px + 3)))
        sign = ">=" if minimise else "<="
        exercise = {
            "sense": "min" if minimise else "max",
            "objective": _linear_text(rng.randint(1, 9), rng.randint(1, 9), names),
            "constraints": [f"{_linear_text(a, b, names)} {sign} {c}" for a, b, c in constraints],
            "nonneg": True,
        }
        problem = _parse(exercise)
        geometry = _geometry(problem)
        if geometry.status != "optimal" or not geometry.unique or len(geometry.vertices) < 3:
            continue
        best = geometry.vertices[geometry.best[0]]
        crossing = all(problem.lines[n].kind == "constraint" for n in best.pair)
        whole = all(c.is_Integer for v in geometry.vertices for c in v.point)
        if level <= 1 and not (crossing and whole and len(geometry.vertices) == 4):
            continue
        if level == 2 and not (whole or crossing):
            continue
        if any(c.q > 5 for v in geometry.vertices for c in v.point) or any(abs(c) > 40 for v in geometry.vertices for c in v.point):
            continue
        if len({(c[0] * 1000) // c[1] for c in constraints if c[1]}) < len([c for c in constraints if c[1]]):
            continue  # two parallel constraints
        return exercise
