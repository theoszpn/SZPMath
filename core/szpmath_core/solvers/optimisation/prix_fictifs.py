"""Prix fictifs: what one more unit of a resource changes (SPEC §11.6, §12.6).

First task: a linear programme in two variables is solved, then solved again with another
right-hand side for one constraint; the change of the optimal value gives its prix fictif.
The geometry and the explanation of a vertex are those of the linear programming page.
Second task: a programme with a single constraint, read through the gain (or cost) per unit
of the resource.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace

from sympy import Expr, Integer, Rational, Symbol, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...parsing import DECISION_NAMES, RELATION_LATEX, parse_expression, parse_number, parse_relation
from ...printing import point_latex, to_latex
from ...trace.figures import cell, table, words
from ...trace.matrices import par
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val
from .programmation_lineaire import (
    VERTEX_NAMES,
    Geometry,
    Point,
    Problem,
    Vertex,
    _constraint_latex,
    _equation_side,
    _explain_vertex,
    _figure,
    _geometry,
    _in_table,
    _intersection,
    _objective_name,
    _parse,
    _statement,
    _violation,
    _with_decimal,
)

PAGE = "prix-fictifs"
RATIO_FAMILIES = (("x", "y", "z"), ("x1", "x2", "x3"))
SMALL = Rational(1, 10**9)
STATUSES = ("optimal", "infeasible", "unbounded", "no_vertex")


@dataclass
class Sensitivity:
    """Everything the first task computes, shared by the explanation and the checks."""

    problem: Problem
    geometry: Geometry
    index: int  # line whose right-hand side changes
    change: Rational
    changed: Problem
    after: Geometry


@dataclass
class Ratios:
    sense: str
    symbols: list[Symbol]
    gains: list[Rational]
    uses: list[Rational]
    bound: Rational
    change: Rational
    sign: str
    objective: Expr

    @property
    def ratios(self) -> list[Rational]:
        return [gain / use for gain, use in zip(self.gains, self.uses, strict=True)]

    @property
    def best(self) -> Rational:
        return max(self.ratios) if self.sense == "max" else min(self.ratios)


# ---------- reading the input ----------


def _task(input: dict) -> str:
    task = input.get("task", "resolve")
    if task not in ("resolve", "ratios"):
        raise InvalidInput("pf.error.task", field="task")
    return task


def _change(input: dict) -> Rational:
    change = parse_number(str(input.get("change", "1")), field="change")
    if change == 0:
        raise InvalidInput("pf.error.change_zero", field="change")
    return change


def _upright(problem: Problem) -> Problem:
    """Writes every constraint with its constant on the right, so that raising `c` raises the right-hand side."""
    lines = list(problem.lines)
    for n, (left, _, right) in enumerate(problem.typed):
        if not left.free_symbols and right.free_symbols:
            line = lines[n]
            lines[n] = replace(line, a=-line.a, b=-line.b, c=-line.c, sign=">=" if line.sign == "<=" else "<=")
    return replace(problem, lines=lines)


def _with_bound(problem: Problem, index: int, bound: Rational) -> Problem:
    lines = list(problem.lines)
    lines[index] = replace(lines[index], c=bound, name=lines[index].name + "'")
    return replace(problem, lines=lines)


def _sensitivity(input: dict) -> Sensitivity:
    problem = _upright(_parse(input))
    filled = [n for n, entry in enumerate(input.get("constraints", [])) if str(entry or "").strip()]
    try:
        field = int(str(input.get("constraint", 1)).strip()) - 1
    except ValueError:
        raise InvalidInput("pf.error.constraint", field="constraint") from None
    if field not in filled:
        raise InvalidInput("pf.error.constraint", field="constraint")
    index = filled.index(field)
    change = _change(input)
    changed = _with_bound(problem, index, problem.lines[index].c + change)
    return Sensitivity(problem, _geometry(problem), index, change, changed, _geometry(changed))


def _ratios(input: dict) -> Ratios:
    sense = input.get("sense", "max")
    if sense not in ("max", "min"):
        raise InvalidInput("pl.error.sense", field="sense")
    objective = parse_expression(str(input.get("objective", "")), DECISION_NAMES, field="objective")
    typed = [(n, str(entry)) for n, entry in enumerate(input.get("constraints") or []) if str(entry or "").strip()]
    if not typed:
        raise InvalidInput("pl.error.no_constraint", field="constraints.0")
    if len(typed) > 1:
        raise InvalidInput("pf.error.ratio_one", field=f"constraints.{typed[1][0]}")
    where = f"constraints.{typed[0][0]}"
    left, sign, right = parse_relation(typed[0][1], DECISION_NAMES, field=where)
    if not bool(input.get("nonneg", True)):
        raise InvalidInput("pf.error.ratio_sign", field="nonneg")
    used = {s.name for s in objective.free_symbols | (left - right).free_symbols}
    family = next((f for f in RATIO_FAMILIES if used <= set(f)), None)
    if family is None or len(used) < 2:
        raise InvalidInput("pf.error.ratio_variables", field="objective")
    symbols = [Symbol(name, real=True) for name in family if name in used]

    def linear(expr: Expr, field: str) -> tuple[list[Rational], Rational]:
        poly = expr.as_poly(*symbols)
        if poly is None or poly.total_degree() > 1 or not all(c.is_Rational for c in poly.coeffs()):
            raise InvalidInput("pl.error.not_linear", field=field)
        zero = (0,) * len(symbols)
        units = [tuple(int(i == j) for i in range(len(symbols))) for j in range(len(symbols))]
        return [poly.coeff_monomial(u) for u in units], poly.coeff_monomial(zero)

    gains, constant = linear(objective, "objective")
    uses, shift = linear(left - right, where)
    bound = -shift
    if not left.free_symbols and right.free_symbols:
        uses, bound, sign = [-u for u in uses], -bound, {"<=": ">=", ">=": "<="}.get(sign, sign)
    shaped = sign == ("<=" if sense == "max" else ">=") and bound > 0 and all(u > 0 for u in uses)
    positive = all(g >= 0 for g in gains) and any(g > 0 for g in gains) if sense == "max" else all(g > 0 for g in gains)
    if not shaped or not positive or constant != 0:
        raise InvalidInput(f"pf.error.ratio_shape.{sense}", field=where)
    change = _change(input)
    if bound + change <= 0:
        raise InvalidInput("pf.error.ratio_change", field="change")
    return Ratios(sense, symbols, gains, uses, bound, change, sign, objective)


# ---------- the second resolution ----------


def _optimum(problem: Problem, geometry: Geometry) -> Point:
    return geometry.vertices[geometry.best[0]].point


def _binding(problem: Problem, point: Point) -> list[int]:
    return [n for n, line in enumerate(problem.lines) if line.at(point) == line.c]


def _price(problem: Problem, geometry: Geometry, index: int) -> Rational:
    """Change of the optimal value per unit for a small increase of one right-hand side (exact: it is linear there)."""
    start = problem.value(_optimum(problem, geometry))
    for step in (SMALL, -SMALL):
        lines = list(problem.lines)
        lines[index] = replace(lines[index], c=lines[index].c + step)
        nudged = replace(problem, lines=lines)
        after = _geometry(nudged)
        if after.status == "optimal":
            return (nudged.value(_optimum(nudged, after)) - start) / step
    return Integer(0)


def _pair(problem: Problem, point: Point, index: int) -> tuple[int, int] | None:
    """Two boundaries through the optimum, the changed one among them when it is binding there."""
    binding = _binding(problem, point)
    ordered = sorted(binding, key=lambda n: (n != index, problem.lines[n].kind != "constraint", n))
    for i, first in enumerate(ordered):
        for second in ordered[i + 1:]:
            if _intersection(problem.lines[first], problem.lines[second]) is not None:
                return tuple(sorted((first, second)))
    return None


def _new_point(data: Sensitivity) -> tuple[Point, tuple[int, int] | None, Point | None, bool]:
    """The optimum after the change, the old pair of lines, where they now cross, and whether the structure holds."""
    old = _optimum(data.problem, data.geometry)
    pair = _pair(data.problem, old, data.index)
    top = data.changed.value(_optimum(data.changed, data.after))
    feasible = lambda p: all(line.holds(p) for line in data.changed.lines)
    crossed = _intersection(data.changed.lines[pair[0]], data.changed.lines[pair[1]]) if pair else None
    if crossed is not None and feasible(crossed) and data.changed.value(crossed) == top:
        return crossed, pair, crossed, True
    return _optimum(data.changed, data.after), pair, crossed, False


def _name_of(data: Sensitivity, point: Point, pair: tuple[int, int], taken: set[str]) -> str:
    """Keeps the letter of the first resolution; a prime marks a vertex that has moved."""
    for vertex in data.geometry.vertices:
        if vertex.point == point:
            return vertex.name
    for vertex in data.geometry.vertices:
        if set(vertex.pair) == set(pair) and vertex.name + "'" not in taken:
            return vertex.name + "'"
    used = {v.name.rstrip("'") for v in data.geometry.vertices} | {n.rstrip("'") for n in taken}
    return next(letter for letter in VERTEX_NAMES if letter not in used)


# ---------- the explanation of the first task ----------


def _signed_number(value: Rational) -> str:
    return ("+" if value > 0 else "") + to_latex(value)


def _objective_parts(problem: Problem, point: Point) -> str:
    parts = _equation_side(problem, problem.p, problem.q, {0: point[0], 1: point[1]})
    if problem.k != 0:
        parts += (" - " if problem.k < 0 else " + ") + to_latex(abs(problem.k))
    return parts


def _vertex_table(step: Step, problem: Problem, vertices: list[Vertex], coordinates: dict, best: set[Point]) -> dict[Point, str]:
    trace = step.trace
    rows, marks, ids = [], [], {}
    for n, vertex in enumerate(vertices):
        total = problem.value(vertex.point)
        parts = _objective_parts(problem, vertex.point)
        ids[vertex.point] = step.value(total, "objective_value", derivation=f"{parts} = {to_latex(total)}")
        first, second = (problem.lines[i] for i in vertex.pair)
        rows.append([
            cell(rf"{vertex.name}\ {point_latex([trace.ref(i) for i in coordinates[vertex.point]])}"),
            cell(rf"{_in_table(first)} \cap {_in_table(second)}"),
            cell(f"{parts} = {trace.ref(ids[vertex.point])}"),
        ])
        if vertex.point in best:
            marks.append({"row": n, "role": "result"})
    name = _objective_name(problem)
    step.add(table([words("pl.table.vertex"), words("pl.table.from"), cell(f"{name} = {to_latex(problem.objective)}")], rows, marks))
    return ids


def _explain_child(parent: Step, problem: Problem, vertex: Vertex) -> tuple[str, str]:
    child = parent.child("pf.detail")
    first, second = (problem.lines[n] for n in vertex.pair)
    child.title = text("pl.vertex.title", name=tex(vertex.name), first=tex(first.name), second=tex(second.name))
    child.collapsed = True
    return _explain_vertex(child, problem, vertex)


def _status_question(step_id: str, prompt: str) -> dict:
    return {
        "id": "status", "kind": "pf.status", "stepId": step_id, "answerType": "choice", "prompt": text(prompt), "decomposes": False,
        "options": [{"id": status, "key": f"pf.status.{status}"} for status in STATUSES],
    }


def _drawing(data: Sensitivity, old: Point, new: Point, names: tuple[str, str], ids: tuple[str, str]) -> dict:
    """The wider of the two regions, with the other position of the moved line dashed, and both optima."""
    wider_after = data.change * (1 if data.problem.lines[data.index].sign == "<=" else -1) > 0
    shown, geometry = (data.changed, data.after) if wider_after else (data.problem, data.geometry)
    other = (data.problem if wider_after else data.changed).lines[data.index]
    figure = _figure(shown, geometry)
    figure["titleKey"] = "pf.figure"
    figure["lines"].append({
        "a": float(other.a), "b": float(other.b), "c": float(other.c), "role": "level",
        "latex": rf"{other.name} :\ {_equation_side(data.problem, other.a, other.b)} = {to_latex(other.c)}",
    })
    points = [(new, "optimum", names[1], ids[1])]
    if new != old:
        points.insert(0, (old, "vertex", names[0], ids[0]))
    figure["points"] = [{"x": float(p[0]), "y": float(p[1]), "role": role, "label": label, "value": value} for p, role, label, value in points]
    return figure


def _solve_resolve(trace: Trace, data: Sensitivity, rounding: int, locale: str) -> None:
    problem, geometry, changed, after = data.problem, data.geometry, data.changed, data.after
    line, moved_line = problem.lines[data.index], changed.lines[data.index]
    name, sense = _objective_name(problem), problem.sense
    change = _signed_number(data.change)
    trace.intro = [
        paragraph("pf.intro.resolve", line=tex(line.name), change=tex(change)),
        math(_statement(problem)),
        math(rf"{line.name} :\ {_constraint_latex(problem, line)} \quad \longrightarrow \quad {moved_line.name} :\ {_constraint_latex(changed, moved_line)}"),
    ]

    # 1. The programme as it is.
    base = trace.phase("base", "pf.phase.base")
    vertices_step = trace.step("pf.base_vertices", base)
    vertices_step.title = text("pf.step.base")
    vertices_step.concept("programme-lineaire", "methode-des-sommets", "sommet-region", "region-admissible")
    if geometry.status != "optimal":
        vertices_step.add(result(f"pf.dead.base.{geometry.status}", tone="rejected"))
        trace.conclusion = [result("pf.dead.conclusion", tone="rejected")]
        trace.questions.append(_status_question(vertices_step.id, "pf.q.status.base"))
        trace.summary["status"] = geometry.status
        return
    vertices_step.add(paragraph("pf.base.intro"))
    for item in problem.lines:
        if item.kind == "constraint":
            vertices_step.add(math(rf"{item.name} :\ {_equation_side(problem, item.a, item.b)} = {to_latex(item.c)}"))
    coordinates = {vertex.point: _explain_child(vertices_step, problem, vertex) for vertex in geometry.vertices}
    old = _optimum(problem, geometry)
    best_name = geometry.vertices[geometry.best[0]].name
    values = _vertex_table(vertices_step, problem, geometry.vertices, coordinates, {geometry.vertices[n].point for n in geometry.best})
    old_value, old_id = problem.value(old), values[old]

    optimum_step = trace.step("pf.base_optimum", base)
    optimum_step.title = text("pf.step.base_optimum")
    optimum_step.concept("contrainte-saturee")
    optimum_step.add(paragraph(f"pl.optimum.{sense}", value=val(old_id), name=tex(best_name)))
    if len(geometry.best) > 1 or not geometry.unique:
        optimum_step.add(callout("remark", "pf.base.not_unique", name=tex(best_name)))
    binding = [problem.lines[n] for n in _binding(problem, old) if problem.lines[n].kind == "constraint"]
    if binding:
        optimum_step.add(paragraph("pl.saturation.constraints", count=plain(len(binding)), list=tex(r",\ ".join(ln.name for ln in binding))))
    else:
        optimum_step.add(paragraph("pl.saturation.none"))

    # 2. The changed right-hand side.
    again = trace.phase("change", "pf.phase.change")
    vertex_step = trace.step("pf.vertex", again)
    vertex_step.title = text("pf.step.vertex", line=tex(moved_line.name))
    vertex_step.concept("sommet-region", "contrainte")
    vertex_step.add(paragraph("pf.change.bound", line=tex(line.name), before=tex(line.c), after=tex(moved_line.c)))
    if after.status != "optimal":
        vertex_step.add(result(f"pf.dead.new.{after.status}", tone="rejected"))
        trace.conclusion = [result("pf.dead.conclusion", tone="rejected")]
        trace.questions.append(_status_question(vertex_step.id, "pf.q.status.new"))
        trace.summary["status"] = after.status
        return

    new, pair, crossed, holds = _new_point(data)
    top = changed.value(new)
    saturated = line.at(old) == line.c
    taken: set[str] = set()
    new_name = best_name
    if new == old:
        vertex_step.add(paragraph("pf.vertex.same_saturated" if saturated else "pf.vertex.same", name=tex(best_name), line=tex(line.name)))
    else:
        if saturated and crossed is not None and pair is not None:
            first, second = (changed.lines[n] for n in pair)
            crossed_name = _name_of(data, crossed, pair, taken)
            taken.add(crossed_name)
            vertex_step.add(paragraph("pf.vertex.redo", first=tex(first.name), second=tex(second.name), name=tex(best_name)))
            ids = _explain_vertex(vertex_step, changed, Vertex(crossed, pair, crossed_name))
            if holds:
                new_name, coordinates[new] = crossed_name, ids
            else:
                broken = next((ln for ln in changed.lines if not ln.holds(crossed)), None)
                if broken is None:
                    vertex_step.add(callout("warning", "pf.vertex.not_best", name=tex(crossed_name)))
                else:
                    constraint = broken.name if broken.kind == "constraint" else to_latex(changed.symbols[0] if broken.b == 0 else changed.symbols[1]) + r" \ge 0"
                    vertex_step.add(callout("warning", "pf.vertex.outside", name=tex(crossed_name), check=tex(_violation(changed, broken, crossed)), line=tex(constraint)))
        if not holds:
            found = after.vertices[after.best[0]]
            new_name = _name_of(data, new, found.pair, taken)
            vertex_step.add(paragraph("pf.vertex.moved", name=tex(new_name)))
            if new not in coordinates:
                coordinates[new] = _explain_vertex(vertex_step, changed, Vertex(new, found.pair, new_name))

    # The new table.
    table_step = trace.step("pf.table", again)
    table_step.title = text("pf.step.table", name=tex(name))
    table_step.concept("fonction-objectif", "methode-des-sommets")
    table_step.add(paragraph("pf.table.intro"))
    taken = {new_name}
    vertices = []
    for vertex in after.vertices:
        label = new_name if vertex.point == new else _name_of(data, vertex.point, vertex.pair, taken)
        taken.add(label)
        vertices.append(Vertex(vertex.point, vertex.pair, label))
        if vertex.point not in coordinates:
            coordinates[vertex.point] = _explain_child(table_step, changed, vertices[-1])
    best = {after.vertices[n].point for n in after.best}
    new_values = _vertex_table(table_step, changed, vertices, coordinates, best)
    new_id = new_values[new]
    table_step.add(paragraph(f"pl.optimum.{sense}", value=val(new_id), name=tex(new_name)))

    # 3. Reading the difference.
    reading = trace.phase("reading", "pf.phase.reading")
    difference = top - old_value
    per_unit = difference / data.change
    price = _price(problem, geometry, data.index)
    binding_all = _binding(problem, old)
    # More than two boundaries through the optimum, or twice the same one: the multipliers are not unique.
    degenerate = len(binding_all) != 2 or _intersection(problem.lines[binding_all[0]], problem.lines[binding_all[1]]) is None

    diff_step = trace.step("pf.difference", reading)
    diff_step.title = text("pf.step.difference")
    diff_step.concept("prix-fictif")
    diff_id = diff_step.value(difference, "pf_difference", derivation=f"{to_latex(top)} - {par(old_value)} = {to_latex(difference)}")
    unit_id = diff_step.value(per_unit, "pf_per_unit", derivation=rf"\frac{{{to_latex(difference)}}}{{{to_latex(data.change)}}} = {to_latex(per_unit)}")
    diff_step.add(math(rf"{trace.ref(new_id)} - {to_latex(old_value) if old_value >= 0 else par(old_value)} = {trace.ref(diff_id)}", [new_id, diff_id]))
    diff_step.add(paragraph("pf.difference.total", change=tex(change), value=val(diff_id)))
    diff_step.add(paragraph("pf.difference.unit", value=val(unit_id)))
    if not holds or per_unit != price:
        diff_step.add(callout("warning", "pf.difference.moved", line=tex(line.name), price=tex(price)))

    prices_step = trace.step("pf.prices", reading)
    prices_step.title = text("pf.step.prices")
    prices_step.concept("prix-fictif", "contrainte-saturee")
    prices_step.add(paragraph("pf.prices.intro"))
    rows, marks, prices, price_ids = [], [], [], {}
    for n, item in enumerate(problem.lines):
        if item.kind != "constraint":
            continue
        value = item.at(old)
        slack = item.c - value if item.sign == "<=" else value - item.c
        unit = _price(problem, geometry, n)
        slack_id = prices_step.value(slack, "slack", derivation=(f"{to_latex(item.c)} - {par(value)}" if item.sign == "<=" else f"{to_latex(value)} - {par(item.c)}") + f" = {to_latex(slack)}")
        why = (rf"\text{{marge}} = {to_latex(slack)} > 0 \ \Longrightarrow\ " if slack != 0 else rf"\frac{{\Delta {name[0]}}}{{\Delta b}} = ") + to_latex(unit)
        price_ids[n] = prices_step.value(unit, "pf_price", derivation=why)
        rows.append([cell(rf"{item.name} :\ {_constraint_latex(problem, item)}"), cell(trace.ref(slack_id)), cell(trace.ref(price_ids[n]))])
        if n == data.index:
            marks.append({"row": len(rows) - 1, "role": "result"})
        prices.append(unit)
    prices_step.add(table([words("pl.table.constraint"), words("pl.table.slack"), words("pf.table.price")], rows, marks))
    if any(problem.lines[n].at(old) != problem.lines[n].c for n in price_ids):
        prices_step.add(paragraph("pf.prices.zero"))
    if degenerate:
        prices_step.add(callout("warning", "pf.prices.degenerate", name=tex(best_name)))
    else:
        _explain_gradients(trace, reading, problem, binding_all, old, best_name)

    drawing_step = trace.step("pf.drawing", reading)
    drawing_step.title = text("pf.step.drawing")
    drawing_step.concept("region-admissible")
    drawing_step.add(_drawing(data, old, new, (best_name, new_name), (old_id, new_id)))
    drawing_step.add(paragraph("pf.drawing.lines", before=tex(line.name), after=tex(moved_line.name)))
    if any(not c.is_Integer for c in new):
        drawing_step.add(callout("remark", "pl.optimum.fractional"))

    trace.conclusion = [
        result(f"pf.conclusion.{sense}", line=tex(line.name), change=tex(change), before=val(old_id), after=val(new_id), name=tex(name)),
        paragraph("pf.conclusion.price", line=tex(line.name), price=val(price_ids[data.index])),
    ]
    shown = [_with_decimal(v, rounding, locale) for v in (*new, top, price)]
    if any(shown):
        x, y, value, unit = (d or to_latex(v, locale) for d, v in zip(shown, (*new, top, price), strict=True))
        trace.conclusion.append(paragraph(
            "pf.conclusion.decimal", x=tex(f"{to_latex(problem.symbols[0])} = {x}"), y=tex(f"{to_latex(problem.symbols[1])} = {y}"),
            value=tex(f"{name} = {value}"), price=tex(unit),
        ))
    trace.summary.update({
        "status": "optimal", "optimum": {"point": [srepr(c) for c in old], "value": srepr(old_value)},
        "new": {"point": [srepr(c) for c in new], "value": srepr(top)}, "difference": srepr(difference),
        "per_unit": srepr(per_unit), "price": srepr(price), "prices": [srepr(p) for p in prices], "moved": not holds,
    })

    options = [{"id": "x", "latex": to_latex(problem.symbols[0])}, {"id": "y", "latex": to_latex(problem.symbols[1])}]
    params = {"line": tex(line.name), "change": tex(change), "constraint": tex(_constraint_latex(changed, moved_line))}
    trace.questions.extend([
        {"id": "vertex", "kind": "pf.vertex", "stepId": vertex_step.id, "answerType": "expressions", "decomposes": False, "prompt": text("pf.q.vertex", **params), "options": options},
        {"id": "value", "kind": "pf.value", "stepId": table_step.id, "answerType": "number", "decomposes": False, "prompt": text("pf.q.value", **params)},
        {"id": "price", "kind": "pf.price", "stepId": prices_step.id, "answerType": "number", "decomposes": False, "prompt": text("pf.q.price", line=tex(line.name))},
    ])


def _explain_gradients(trace: Trace, phase: str, problem: Problem, binding: list[int], point: Point, best_name: str) -> None:
    """∇f as a combination of the gradients of the two boundaries through the optimum."""
    step = trace.step("pf.gradients", phase)
    step.title = text("pf.step.gradients")
    step.concept("gradient", "prix-fictif")
    first, second = (problem.lines[n] for n in binding)
    labels, names = [], []
    for item in (first, second):
        if item.kind == "constraint":
            index = item.name[item.name.index("{") + 1:item.name.index("}")]
            labels.append(rf"\lambda_{{{index}}}")
            names.append(rf"g_{{{index}}}")
        else:
            axis = to_latex(problem.symbols[0] if item.b == 0 else problem.symbols[1])
            labels.append(rf"\mu_{{{axis}}}")
            names.append(axis)
    det = first.a * second.b - second.a * first.b
    found = ((problem.p * second.b - second.a * problem.q) / det, (first.a * problem.q - problem.p * first.b) / det)
    step.add(paragraph("pf.gradients.intro", name=tex(best_name)))
    step.add(math(rf"\nabla {problem.name} = {labels[0]} \nabla {names[0]} + {labels[1]} \nabla {names[1]}"))
    step.add(math(
        rf"\nabla {problem.name} = {point_latex((problem.p, problem.q))},\quad \nabla {names[0]} = {point_latex((first.a, first.b))},\quad \nabla {names[1]} = {point_latex((second.a, second.b))}"
    ))

    def equation(coefficients: tuple[Rational, Rational], total: Rational) -> str:
        terms = [f"{'' if c == 1 else '-' if c == -1 else to_latex(c)}{label}" for c, label in zip(coefficients, labels, strict=True) if c != 0]
        return " + ".join(terms).replace("+ -", "- ") + f" = {to_latex(total)}"

    system = rf"\begin{{cases}} {equation((first.a, second.a), problem.p)} \\ {equation((first.b, second.b), problem.q)} \end{{cases}}"
    step.add(math(system))
    ids = [step.value(v, "pf_multiplier", derivation=rf"{system} \ \Longrightarrow\ {label} = {to_latex(v)}") for v, label in zip(found, labels, strict=True)]
    step.add(math(",\\quad ".join(f"{label} = {trace.ref(i)}" for label, i in zip(labels, ids, strict=True)), ids))
    step.add(paragraph("pf.gradients.check"))
    if any(item.kind == "sign" for item in (first, second)):
        step.add(paragraph("pf.gradients.sign"))


# ---------- the explanation of the second task ----------


def _solve_ratios(trace: Trace, data: Ratios, rounding: int, locale: str) -> None:
    sense, symbols, ratios, best = data.sense, data.symbols, data.ratios, data.best
    names = [to_latex(s) for s in symbols]
    winners = [n for n, ratio in enumerate(ratios) if ratio == best]
    change = _signed_number(data.change)
    name = "z" if symbols[0].name.startswith("x") and len(symbols[0].name) > 1 else "f"
    head = name if name == "z" else rf"f({', '.join(names)})"
    left = " + ".join(f"{'' if u == 1 else to_latex(u)}{n}" for u, n in zip(data.uses, names, strict=True))
    constraint = f"{left} {RELATION_LATEX[data.sign]} {to_latex(data.bound)}"
    signs = r",\ ".join(rf"{n} \ge 0" for n in names)
    trace.intro = [
        paragraph(f"pf.intro.ratios.{sense}"),
        math(rf"\{sense}\ {head} = {to_latex(data.objective)} \qquad \left\{{\begin{{array}}{{l}} {constraint} \\ {signs} \end{{array}}\right."),
    ]

    phase = trace.phase("ratios", "pf.phase.ratios")
    ratio_step = trace.step("pf.ratios", phase)
    ratio_step.title = text(f"pf.step.ratios.{sense}")
    ratio_step.concept("rapport-par-unite", "contrainte")
    ratio_step.add(paragraph(f"pf.ratios.intro.{sense}"))
    rows, ratio_ids = [], []
    for n, symbol_latex in enumerate(names):
        ratio_ids.append(ratio_step.value(ratios[n], "pf_ratio", derivation=rf"\frac{{{to_latex(data.gains[n])}}}{{{to_latex(data.uses[n])}}} = {to_latex(ratios[n])}"))
        shown = _with_decimal(ratios[n], rounding, locale)
        tail = "" if shown is None else " " + shown[len(to_latex(ratios[n], locale)):].strip()
        rows.append([cell(symbol_latex), cell(to_latex(data.gains[n])), cell(to_latex(data.uses[n])), cell(trace.ref(ratio_ids[n]) + tail)])
    head_cells = [words("pf.table.variable"), words(f"pf.table.gain.{sense}"), words("pf.table.use"), words("pf.table.ratio")]
    ratio_step.add(table(head_cells, rows, [{"row": n, "role": "result"} for n in winners]))

    optimum_phase = trace.phase("optimum", "pf.phase.optimum")
    optimum_step = trace.step("pf.optimum", optimum_phase)
    optimum_step.title = text("pf.step.optimum")
    optimum_step.concept("rapport-par-unite", "contrainte-saturee")
    chosen = winners[0]
    optimum_step.add(paragraph(f"pf.optimum.{sense}", variable=tex(names[chosen]), ratio=val(ratio_ids[chosen])))
    point_ids = []
    for n, symbol_latex in enumerate(names):
        quantity = data.bound / data.uses[n] if n == chosen else Integer(0)
        why = rf"{symbol_latex} = \frac{{{to_latex(data.bound)}}}{{{to_latex(data.uses[n])}}} = {to_latex(quantity)}" if n == chosen else f"{symbol_latex} = 0"
        point_ids.append(optimum_step.value(quantity, "coordinate", derivation=why))
        optimum_step.add(math(f"{symbol_latex} = {trace.ref(point_ids[n])}", [point_ids[n]]))
    value = data.bound * best
    value_id = optimum_step.value(value, "objective_value", derivation=rf"{to_latex(data.bound)} \times {par(best)} = {to_latex(value)}")
    optimum_step.add(math(rf"{head} = {trace.ref(value_id)}", [value_id]))
    if len(winners) > 1:
        optimum_step.add(callout("remark", "pf.optimum.tie", list=tex(r",\ ".join(names[n] for n in winners))))

    unit_step = trace.step("pf.unit", optimum_phase)
    unit_step.title = text("pf.step.unit")
    unit_step.concept("prix-fictif")
    bound = data.bound + data.change
    new_value = bound * best
    new_id = unit_step.value(new_value, "objective_value", derivation=rf"{to_latex(bound)} \times {par(best)} = {to_latex(new_value)}")
    difference = new_value - value
    diff_id = unit_step.value(difference, "pf_difference", derivation=f"{to_latex(new_value)} - {par(value)} = {to_latex(difference)}")
    price_id = unit_step.value(best, "pf_price", derivation=rf"\frac{{{to_latex(difference)}}}{{{to_latex(data.change)}}} = {to_latex(best)}")
    unit_step.add(paragraph("pf.unit.bound", before=tex(data.bound), after=tex(bound), value=val(new_id)))
    unit_step.add(paragraph("pf.difference.total", change=tex(change), value=val(diff_id)))
    unit_step.add(paragraph("pf.unit.price", price=val(price_id)))

    trace.conclusion = [
        result(f"pf.conclusion.ratios.{sense}", name=tex(head), value=val(value_id), variable=tex(names[chosen])),
        paragraph("pf.conclusion.ratios.price", price=val(price_id)),
    ]
    shown = [(n, _with_decimal(v, rounding, locale)) for n, v in ((names[chosen], data.bound / data.uses[chosen]), (name, value))]
    for label, written in shown:
        if written:
            trace.conclusion.append(paragraph("pf.conclusion.ratios.decimal", value=tex(f"{label} = {written}")))
    trace.summary.update({
        "status": "optimal", "ratios": [srepr(r) for r in ratios], "optimum": {"point": [srepr(data.bound / data.uses[n] if n == chosen else Integer(0)) for n in range(len(names))], "value": srepr(value)},
        "price": srepr(best), "difference": srepr(difference), "unique": len(winners) == 1,
    })
    options = [{"id": s.name, "latex": to_latex(s)} for s in symbols]
    trace.questions.extend([
        {"id": "ratios", "kind": "pf.ratios", "stepId": ratio_step.id, "answerType": "expressions", "decomposes": False, "prompt": text(f"pf.q.ratios.{sense}"), "options": options},
        {"id": "optimum", "kind": "pf.optimum", "stepId": optimum_step.id, "answerType": "expressions", "decomposes": False,
         "prompt": text(f"pf.q.optimum.{sense}"), "options": [*options, {"id": "value", "latex": name}]},
        {"id": "price", "kind": "pf.price", "stepId": unit_step.id, "answerType": "number", "decomposes": False, "prompt": text("pf.q.price.ratios")},
    ])


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    task = _task(input)
    locale = options.get("locale", "fr")
    rounding = int(options.get("rounding", 2))
    echoed = {
        "task": task, "sense": input.get("sense", "max"), "objective": str(input.get("objective", "")),
        "constraints": [str(c or "") for c in input.get("constraints") or []], "nonneg": bool(input.get("nonneg", True)),
        "constraint": input.get("constraint", 1), "change": str(input.get("change", "1")),
    }
    data = _sensitivity(input) if task == "resolve" else _ratios(input)
    trace = Trace(PAGE, echoed, locale)
    trace.summary = {"task": task}
    if task == "resolve":
        _solve_resolve(trace, data, rounding, locale)
    else:
        _solve_ratios(trace, data, rounding, locale)
    return trace.to_dict()


# ---------- practice ----------


def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    if wrong:
        out["wrong"] = wrong
    return out


def _numbers(answer: dict, ids: list[str]) -> dict[str, Rational]:
    typed = answer.get("values", {}) or {}
    return {key: parse_number(str(typed.get(key, "")), field=f"values.{key}") for key in ids}


def _number(answer: dict) -> Rational:
    return parse_number(str(answer.get("value", "")), field="value")


def _check_ratios(kind: str, answer: dict, data: Ratios) -> dict:
    keys = [s.name for s in data.symbols]
    best = data.best
    if kind == "pf.ratios":
        given = _numbers(answer, keys)
        wrong = [key for key, ratio in zip(keys, data.ratios, strict=True) if given[key] != ratio]
        if not wrong:
            return _verdict("correct")
        inverted = all(given[key] == 1 / ratio for key, ratio in zip(keys, data.ratios, strict=True) if key in wrong and ratio != 0)
        return _verdict("incorrect", "pf.check.ratios.inverted" if inverted else "pf.check.ratios", wrong)
    if kind == "pf.optimum":
        given = _numbers(answer, [*keys, "value"])
        value = data.bound * best
        point = [given[k] for k in keys]
        used = sum(u * q for u, q in zip(data.uses, point, strict=True))
        total = sum(g * q for g, q in zip(data.gains, point, strict=True))
        if any(q < 0 for q in point) or used != data.bound or total != value:
            return _verdict("incorrect", "pf.check.optimum.ratios" if total != value else "pf.check.optimum.resource", keys)
        if given["value"] != value:
            return _verdict("incorrect", "pl.check.optimum.value", ["value"])
        chosen = data.ratios.index(best)
        if point[chosen] * data.uses[chosen] == data.bound:
            return _verdict("correct")
        return _verdict("valid-alternative", "pf.check.optimum.tie")
    if kind == "pf.price":
        given = _number(answer)
        if given == best:
            return _verdict("correct")
        return _verdict("incorrect", "pf.check.price.total" if given == best * data.change else "pf.check.price.ratios")
    raise InvalidInput("pf.check.unknown", field="kind")


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, `valid-alternative` (accepted, with a note), or `incorrect`."""
    if _task(context) == "ratios":
        return _check_ratios(kind, answer, _ratios(context))
    data = _sensitivity(context)

    if kind == "pf.status":
        choice = str(answer.get("choice", ""))
        if not choice:
            raise InvalidInput("pl.check.no_choice", field="choice")
        expected = data.geometry.status if data.geometry.status != "optimal" else data.after.status
        return _verdict("correct") if choice == expected else _verdict("incorrect", f"pf.check.status.{expected}")

    new, _, crossed, _ = _new_point(data)
    old = _optimum(data.problem, data.geometry)
    old_value = data.problem.value(old)
    top = data.changed.value(new)

    if kind == "pf.vertex":
        given = _numbers(answer, ["x", "y"])
        point = (given["x"], given["y"])
        feasible = all(line.holds(point) for line in data.changed.lines)
        if feasible and data.changed.value(point) == top:
            vertex = any(v.point == point for v in data.after.vertices)
            return _verdict("correct") if vertex else _verdict("valid-alternative", "pl.check.optimum.segment")
        if point == old:
            return _verdict("incorrect", "pf.check.vertex.old", ["x", "y"])
        if point == crossed:
            return _verdict("incorrect", "pf.check.vertex.crossed", ["x", "y"])
        wrong = [key for key, expected in zip(("x", "y"), new, strict=True) if given[key] != expected]
        return _verdict("incorrect", "pl.check.optimum.outside" if not feasible else "pf.check.vertex", wrong)

    if kind == "pf.value":
        given_value = _number(answer)
        if given_value == top:
            return _verdict("correct")
        if given_value == old_value:
            return _verdict("incorrect", "pf.check.value.old")
        if given_value == top - old_value:
            return _verdict("incorrect", "pf.check.value.difference")
        return _verdict("incorrect", "pf.check.value")

    if kind == "pf.price":
        given_value = _number(answer)
        price = _price(data.problem, data.geometry, data.index)
        if given_value == price:
            return _verdict("correct")
        if given_value == top - old_value and data.change != 1:
            return _verdict("incorrect", "pf.check.price.total")
        if given_value == (top - old_value) / data.change:
            return _verdict("incorrect", "pf.check.price.average")
        if given_value == -price:
            return _verdict("incorrect", "pf.check.price.sign")
        return _verdict("incorrect", "pf.check.price")

    raise InvalidInput("pf.check.unknown", field="kind")


# ---------- new exercises ----------


def _sum_text(coefficients: list[int], names: list[str]) -> str:
    return " + ".join(n if c == 1 else f"{c}{n}" for c, n in zip(coefficients, names, strict=True))


def _generate_ratios(rng: random.Random) -> dict:
    names = ["x1", "x2", "x3"]
    uses = [rng.randint(1, 5) for _ in names]
    while True:
        ratios = rng.sample(range(2, 10), 3)
        gains = [r * u for r, u in zip(ratios, uses, strict=True)]
        if max(gains) <= 40:
            break
    top = max(range(3), key=lambda n: ratios[n])
    return {
        "task": "ratios", "sense": "max", "objective": _sum_text(gains, names),
        "constraints": [f"{_sum_text(uses, names)} <= {uses[top] * rng.randint(4, 12)}"],
        "nonneg": True, "constraint": 1, "change": "1",
    }


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Two resources that cross at a whole point; level 3 takes larger changes or three variables and one resource."""
    rng = random.Random(seed)
    if level >= 3 and rng.random() < 0.4:
        return _generate_ratios(rng)
    names = ["x", "y"] if level <= 1 else rng.choice([["x", "y"], ["x1", "x2"]])
    while True:
        px, py = rng.randint(2, 7), rng.randint(2, 7)
        normals = [(rng.randint(1, 4), rng.randint(1, 4)) for _ in range(2)]
        exercise = {
            "task": "resolve", "sense": "max", "objective": _sum_text([rng.randint(2, 9), rng.randint(2, 9)], names),
            "constraints": [f"{_sum_text([a, b], names)} <= {a * px + b * py}" for a, b in normals],
            "nonneg": True, "constraint": rng.randint(1, 2),
            "change": str(1 if level <= 1 else rng.choice([1, 2] if level == 2 else [3, 4, 6, -2])),
        }
        if normals[0][0] * normals[1][1] == normals[1][0] * normals[0][1]:
            continue
        data = _sensitivity(exercise)
        if data.geometry.status != "optimal" or data.after.status != "optimal" or not data.geometry.unique or not data.after.unique:
            continue
        if _optimum(data.problem, data.geometry) != (px, py) or len(data.geometry.vertices) != 4:
            continue
        points = [c for v in (*data.geometry.vertices, *data.after.vertices) for c in v.point]
        if any(c.q > 10 or abs(c) > 60 for c in points):
            continue
        if level <= 1 and not all(c.is_Integer for v in data.geometry.vertices for c in v.point):
            continue
        if level <= 2 and not _new_point(data)[3]:
            continue
        return exercise
