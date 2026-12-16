"""Continuité (SPEC §12.2): a function defined by pieces at its junctions (with the constants that
make it continuous), the continuity of an expression on its domain, and the théorème des valeurs
intermédiaires on an interval.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from sympy import Expr, S, Symbol, diff, expand, factor, linsolve, oo, srepr, together
from sympy import solve as sym_solve

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods.etude import domain_latex, explain_domain, shown, value_of, window
from ...methods.fonctions import Interval, Unsupported, X, compare, conditions, contains, domain, limit_at, number, sample_curve, sign_of, tidy, zeros
from ...methods.reponses import real_number, same, typed, verdict, written
from ...parsing import parse_expression
from ...printing import to_latex
from ...trace.figures import plot
from ...trace.model import Step, Trace, callout, math, paragraph, result, tex, text, val

PAGE = "continuite"
TASKS = ("pieces", "expression", "tvi")
# Letters a student may use for the constants to find.
PARAMETERS = ("k", "m", "b", "c", "p")
NATURES = ("continuous", "removable", "jump", "infinite")


@dataclass
class Junction:
    at: Expr
    # Who gives f(a): the piece on the left, the piece on the right, or a value typed apart (None: undefined).
    owner: str
    value: Expr | None
    left: Expr | None = None
    right: Expr | None = None
    image: Expr | None = None
    nature: str = ""


@dataclass
class Pieces:
    exprs: list[Expr]
    junctions: list[Junction]
    parameters: list[Symbol]
    solutions: dict = field(default_factory=dict)


def _expression(raw: object, where: str, parameters: bool) -> Expr:
    names = {"x": X}
    if parameters:
        names.update({p: Symbol(p, real=True) for p in PARAMETERS})
    return parse_expression(str(raw or ""), field=where, names=names)


# ---------- pieces ----------


def _limit(expr: Expr, at: Expr, side: str) -> Expr | None:
    """The one-sided limit; with constants to find, a continuous piece takes its value."""
    if expr.free_symbols - {X}:
        value = expr.subs(X, at)
        if value.has(S.NaN, S.ComplexInfinity, oo, -oo):
            raise InvalidInput("ct.error.parameter_piece", field="f1")
        return tidy(value) if not value.free_symbols else expand(value)
    try:
        return limit_at(expr, at, side)
    except (Unsupported, NotImplementedError, TypeError, ValueError):
        return None


def _image(expr: Expr, at: Expr) -> Expr | None:
    value = expr.subs(X, at)
    if value.has(S.NaN, S.ComplexInfinity, oo, -oo):
        return None
    if not value.free_symbols:
        try:
            if not all(c.holds(at, X) for c in conditions(expr, X)):
                return None
        except (Unsupported, TypeError):
            pass
        return tidy(value)
    return expand(value)


def _nature(junction: Junction) -> str:
    left, right, image = junction.left, junction.right, junction.image
    if left is None or right is None or left in (oo, -oo) or right in (oo, -oo):
        return "infinite"
    if not same(left, right):
        return "jump"
    return "continuous" if image is not None and same(left, image) else "removable"


def _parse_pieces(input: dict) -> Pieces:
    count = int(input.get("count", 2))
    if count not in (2, 3):
        raise InvalidInput("ct.error.count", field="count")
    exprs = [_expression(input.get(f"f{n}"), f"f{n}", True) for n in range(1, count + 1)]
    junctions = []
    for n in range(1, count):
        at = real_number(input.get(f"a{n}"), f"a{n}")
        owner = input.get(f"at{n}", "right")
        if owner not in ("left", "right", "value"):
            raise InvalidInput("ct.error.owner", field=f"at{n}")
        value = None
        if owner == "value" and str(input.get(f"v{n}", "") or "").strip():
            value = _expression(input.get(f"v{n}"), f"v{n}", True)
            if value.has(X):
                raise InvalidInput("an.error.number", field=f"v{n}")
        junctions.append(Junction(at, owner, value))
    if count == 3 and compare(junctions[0].at, junctions[1].at) >= 0:
        raise InvalidInput("ct.error.order", field="a2")
    used = set()
    for expr in (*exprs, *(j.value for j in junctions if j.value is not None)):
        used |= expr.free_symbols - {X}
    parameters = sorted(used, key=lambda s: s.name)
    if len(parameters) > 2:
        raise InvalidInput("ct.error.parameters", field="f1")
    problem = Pieces(exprs, junctions, parameters)
    for n, junction in enumerate(junctions):
        junction.left = _limit(exprs[n], junction.at, "-")
        junction.right = _limit(exprs[n + 1], junction.at, "+")
        if junction.owner == "value":
            junction.image = junction.value
        else:
            junction.image = _image(exprs[n] if junction.owner == "left" else exprs[n + 1], junction.at)
    return problem


def _equations(problem: Pieces) -> list[tuple[Expr, Expr]]:
    """left limit = right limit (and = f(a)) at each junction."""
    out = []
    for junction in problem.junctions:
        if junction.left is None or junction.right is None:
            continue
        out.append((junction.left, junction.right))
        if junction.owner == "value" and junction.image is not None:
            out.append((junction.image, junction.right))
    return [(a, b) for a, b in out if (a - b).free_symbols]


def _conditions_text(problem: Pieces) -> list[str]:
    n = len(problem.exprs)
    bounds = [shown(j.at)[0] for j in problem.junctions]
    rows = []
    for i in range(n):
        lower = None
        if i > 0:
            owns = problem.junctions[i - 1].owner == "right"
            lower = (bounds[i - 1], r"\le" if owns else "<")
        upper = None
        if i < n - 1:
            owns = problem.junctions[i].owner == "left"
            upper = (bounds[i], r"\le" if owns else "<")
        if lower and upper:
            rows.append(f"{lower[0]} {lower[1]} x {upper[1]} {upper[0]}")
        elif upper:
            rows.append(f"x {upper[1]} {upper[0]}")
        else:
            rows.append(f"x {r'\ge' if lower[1] == r'\le' else '>'} {lower[0]}")
    return rows


def _definition(problem: Pieces) -> str:
    rows = [rf"{to_latex(e)} & ({c})" for e, c in zip(problem.exprs, _conditions_text(problem), strict=True)]
    for junction in problem.junctions:
        if junction.owner == "value" and junction.value is not None:
            rows.append(rf"{to_latex(junction.value)} & (x = {shown(junction.at)[0]})")
    return rf"f(x) = \begin{{cases}} {r' \\ '.join(rows)} \end{{cases}}"


def _one_sided(step: Step, expr: Expr, junction: Junction, side: str, value: Expr | None) -> str | None:
    where = shown(junction.at)[0] + ("^-" if side == "-" else "^+")
    head = rf"\lim_{{x \to {where}}} f(x)"
    if value is None:
        step.add(paragraph("ct.no_limit", side=tex(f"x \\to {where}")))
        return None
    value_id = step.value(value, "ct_side", derivation=rf"{head} = \lim_{{x \to {where}}} \left({to_latex(expr)}\right) = {shown(value)[0]}")
    step.add(math(rf"{head} = \lim_{{x \to {where}}} \left({to_latex(expr)}\right) = {step.trace.ref(value_id)}", [value_id]))
    return value_id


def _explain_junction(trace: Trace, problem: Pieces, n: int, phase: str) -> Step:
    junction = problem.junctions[n]
    at = shown(junction.at)[0]
    step = trace.step("ct.junction", phase)
    step.title = text("ct.step.junction", a=tex(f"x = {at}"))
    step.concept("continuite", "limite-laterale")
    step.add(paragraph("ct.junction.left"))
    left = _one_sided(step, problem.exprs[n], junction, "-", junction.left)
    step.add(paragraph("ct.junction.right"))
    right = _one_sided(step, problem.exprs[n + 1], junction, "+", junction.right)
    step.add(paragraph("ct.junction.value"))
    image = None
    if junction.image is None:
        step.add(paragraph("ct.undefined", a=tex(f"x = {at}")))
    else:
        image = step.value(junction.image, "ct_image", derivation=rf"f({at}) = {shown(junction.image)[0]}")
        step.add(math(rf"f({at}) = {trace.ref(image)}", [image]))
    step.data = {"left": left, "right": right, "image": image}
    return step


def _explain_nature(step: Step, junction: Junction) -> None:
    junction.nature = _nature(junction)
    at = tex(f"x = {shown(junction.at)[0]}")
    step.add(paragraph(f"ct.verdict.{junction.nature}", a=at))
    if junction.nature != "continuous":
        step.concept("discontinuite")
    if junction.nature == "removable":
        step.concept("prolongement-continuite")
        step.add(paragraph("ct.repair", value=tex(f"f({shown(junction.at)[0]}) = {shown(junction.left)[0]}")))


def _solve_parameters(step: Step, problem: Pieces) -> list[str]:
    """Writes the continuity conditions and solves them; returns the ids of the constants found."""
    equations = _equations(problem)
    names = tex(r",\ ".join(to_latex(p) for p in problem.parameters))
    step.add(paragraph("ct.param.conditions", names=names))
    step.add(math(r" \qquad ".join(f"{to_latex(a)} = {to_latex(b)}" for a, b in equations)))
    differences = [expand(a - b) for a, b in equations]
    if len(problem.parameters) == 1:
        p = problem.parameters[0]
        sets = [{tidy(v) for v in sym_solve(d, p) if v.is_real} for d in differences]
        common = sorted(set.intersection(*sets), key=number) if sets else []
        if len(common) != 1:
            step.add(result("ct.param.none" if not common else "ct.param.several", tone="rejected", names=names))
            return []
        problem.solutions = {p: common[0]}
    else:
        if any(d.as_poly(*problem.parameters) is None or d.as_poly(*problem.parameters).total_degree() > 1 for d in differences):
            step.add(result("ct.param.nonlinear", tone="rejected"))
            return []
        solutions = list(linsolve(differences, *problem.parameters))
        if not solutions:
            step.add(result("ct.param.none", tone="rejected", names=names))
            return []
        solution = dict(zip(problem.parameters, solutions[0], strict=True))
        bound = {p: v for p, v in solution.items() if v != p}
        if len(bound) < 2:
            (p, v), = bound.items()
            step.add(paragraph("ct.param.family"))
            step.add(math(f"{to_latex(p)} = {to_latex(v)}"))
            problem.solutions = bound
            return []
        problem.solutions = solution
    ids = []
    for p, v in problem.solutions.items():
        value_id = step.value(v, "ct_constant", derivation=rf"{to_latex(p)} = {to_latex(v)}")
        step.add(math(rf"{to_latex(p)} = {step.trace.ref(value_id)}", [value_id]))
        ids.append(value_id)
    return ids


def _pieces_figure(problem: Pieces, exprs: list[Expr]) -> dict | None:
    bounds = [-oo, *(j.at for j in problem.junctions), oo]
    try:
        marks = [j.at for j in problem.junctions]
        heights = [v.subs(problem.solutions) for j in problem.junctions for v in (j.left, j.right, j.image) if v is not None and not v.subs(problem.solutions).free_symbols and v.is_finite is not False]
        on = []
        for i, expr in enumerate(exprs):
            half = Interval(bounds[i], bounds[i + 1])
            inside = []
            for piece in domain(expr, X):
                lo = piece.lo if compare(piece.lo, half.lo) > 0 else half.lo
                hi = piece.hi if compare(piece.hi, half.hi) < 0 else half.hi
                if compare(lo, hi) < 0:
                    inside.append(Interval(lo, hi))
            on.append(inside)
        view = window(exprs[0], [Interval(-oo, oo)], marks, heights)
        curves = [{"branches": sample_curve(e, i, view), "role": ("main", "secondary", "third")[n], "latex": f"y = {to_latex(e)}"}
                  for n, (e, i) in enumerate(zip(exprs, on, strict=True)) if i]
        points = []
        for j in problem.junctions:
            image = None if j.image is None else j.image.subs(problem.solutions)
            if image is not None and not image.free_symbols:
                points.append({"x": number(j.at), "y": number(image), "role": "optimum"})
    except Exception:  # noqa: BLE001 - a drawing is a complement; never fail the page for it
        return None
    return plot("ct.figure", view, "x", "y", curves=curves, points=points)


def _explain_pieces(trace: Trace, problem: Pieces) -> None:
    trace.intro = [paragraph("ct.intro.pieces"), math(_definition(problem))]
    phase = trace.phase("junctions", "ct.phase.junctions")
    if not problem.parameters:
        usual = trace.step("ct.usual", phase)
        usual.title = text("ct.step.usual")
        usual.concept("continuite")
        usual.add(paragraph("ct.usual.pieces"))
    steps = [_explain_junction(trace, problem, n, phase) for n in range(len(problem.junctions))]

    if problem.parameters:
        solving = trace.step("ct.constants", trace.phase("constants", "ct.phase.constants"))
        solving.title = text("ct.step.constants")
        solving.concept("continuite")
        ids = _solve_parameters(solving, problem)
        for value_id, p in zip(ids, problem.solutions, strict=False):
            trace.conclusion.append(result("ct.conclusion.constant", name=tex(to_latex(p)), value=val(value_id)))
        if ids:
            trace.questions.append({"id": "constant", "kind": "ct.constant", "stepId": solving.id, "answerType": "expressions", "decomposes": False, "prompt": text("ct.q.constant"),
                                    "options": [{"id": p.name, "latex": to_latex(p)} for p in problem.solutions]})
            exprs = [e.subs(problem.solutions) for e in problem.exprs]
            drawing = _pieces_figure(problem, exprs)
            if drawing:
                solving.add(drawing)
        else:
            trace.conclusion.append(result("ct.conclusion.no_constant" if not problem.solutions else "ct.conclusion.family", tone="rejected" if not problem.solutions else "result"))
        trace.summary = {"status": "ok" if ids else "family" if problem.solutions else "none", "constants": {p.name: srepr(v) for p, v in problem.solutions.items()}}
        return

    for junction, step in zip(problem.junctions, steps, strict=True):
        _explain_nature(step, junction)
        trace.conclusion.append(result(f"ct.conclusion.{junction.nature}", tone="result" if junction.nature == "continuous" else "rejected", a=tex(f"x = {shown(junction.at)[0]}")))
    drawing = _pieces_figure(problem, problem.exprs)
    if drawing:
        steps[-1].add(drawing)
    first, step = problem.junctions[0], steps[0]
    where = tex(f"x = {shown(first.at)[0]}")
    if first.left is not None and first.right is not None:
        trace.questions.append({"id": "sides", "kind": "ct.sides", "stepId": step.id, "answerType": "expressions", "decomposes": False, "prompt": text("ct.q.sides", a=where),
                                "options": [{"id": "left", "key": "ct.answer.left"}, {"id": "right", "key": "ct.answer.right"}]})
    trace.questions.append({"id": "nature", "kind": "ct.nature", "stepId": step.id, "answerType": "choice", "decomposes": False, "prompt": text("ct.q.nature", a=where),
                            "options": [{"id": k, "key": f"ct.choice.{k}"} for k in NATURES]})
    trace.summary = {"status": "ok", "natures": [j.nature for j in problem.junctions]}


# ---------- an expression on its domain ----------


@dataclass
class Hole:
    at: Expr
    nature: str
    limits: dict


def _holes(f: Expr, on: list[Interval]) -> list[Hole]:
    """The isolated points, or ends of the domain, where the expression does not exist."""
    ends = []
    for interval in on:
        for bound, closed in ((interval.lo, interval.lo_closed), (interval.hi, interval.hi_closed)):
            if bound not in (-oo, oo) and not closed and not any(same(bound, e) for e in ends):
                ends.append(bound)
    out = []
    for at in ends:
        limits = {}
        for side, present in (("-", any(same(i.hi, at) for i in on)), ("+", any(same(i.lo, at) for i in on))):
            if present:
                try:
                    limits[side] = limit_at(f, at, side)
                except (Unsupported, NotImplementedError, TypeError, ValueError):
                    limits[side] = None
        found = list(limits.values())
        if any(v is None or v in (oo, -oo) for v in found):
            nature = "infinite"
        elif len(found) == 2:
            nature = "removable" if same(*found) else "jump"
        else:
            nature = "edge"
        out.append(Hole(at, nature, limits))
    return out


def _explain_expression(trace: Trace, f: Expr, on: list[Interval]) -> None:
    trace.intro = [paragraph("ct.intro.expression"), math(rf"f(x) = {to_latex(f)}")]
    phase = trace.phase("domain", "ct.phase.domain")
    step = trace.step("ct.domain", phase)
    step.title = text("ct.step.domain")
    explain_domain(step, f, on)
    usual = trace.step("ct.usual", phase)
    usual.title = text("ct.step.usual")
    usual.concept("continuite")
    usual.add(paragraph("ct.usual.expression"), math(domain_latex(on)))
    trace.conclusion = [result("ct.conclusion.domain", domain=tex(domain_latex(on)))]

    holes = _holes(f, on)
    inside = [h for h in holes if h.nature != "edge"]
    if holes:
        limits_phase = trace.phase("points", "ct.phase.points")
    for hole in holes:
        at = shown(hole.at)[0]
        point = trace.step("ct.point", limits_phase)
        point.title = text("ct.step.point", a=tex(f"x = {at}"))
        point.concept("discontinuite", "limite-laterale")
        point.add(paragraph("ct.undefined", a=tex(f"x = {at}")))
        for side, value in hole.limits.items():
            where = at + ("^-" if side == "-" else "^+")
            if value is None:
                point.add(paragraph("ct.no_limit", side=tex(f"x \\to {where}")))
                continue
            value_id = point.value(value, "ct_side", derivation=rf"\lim_{{x \to {where}}} {to_latex(f)} = {shown(value)[0]}")
            point.add(math(rf"\lim_{{x \to {where}}} f(x) = {trace.ref(value_id)}", [value_id]))
        point.add(paragraph(f"ct.hole.{hole.nature}", a=tex(f"x = {at}")))
        if hole.nature == "removable":
            point.concept("prolongement-continuite")
            value = next(iter(hole.limits.values()))
            simpler = factor(together(f))
            if to_latex(simpler) != to_latex(f):
                point.add(math(rf"f(x) = {to_latex(simpler)} \qquad (x \neq {at})"))
            point.add(paragraph("ct.repair", value=tex(f"f({at}) = {shown(value)[0]}")))
            trace.conclusion.append(result("ct.conclusion.repair", a=tex(f"x = {at}"), value=tex(f"f({at}) = {shown(value)[0]}")))
    if inside:
        hole = inside[0]
        where = tex(f"x = {shown(hole.at)[0]}")
        step_id = trace.steps[-len(holes) + holes.index(hole)].id if len(holes) > 1 else trace.steps[-1].id
        trace.questions.append({"id": "nature", "kind": "ct.hole", "stepId": step_id, "answerType": "choice", "decomposes": False, "prompt": text("ct.q.hole", a=where),
                                "options": [{"id": k, "key": f"ct.choice.{k}"} for k in ("removable", "jump", "infinite")]})
        if hole.nature == "removable":
            trace.questions.append({"id": "repair", "kind": "ct.repair", "stepId": step_id, "answerType": "expression", "decomposes": False, "prompt": text("ct.q.repair", a=where)})
    trace.summary = {"status": "ok", "holes": [{"at": srepr(h.at), "nature": h.nature} for h in holes]}


# ---------- valeurs intermédiaires ----------


@dataclass
class Tvi:
    f: Expr
    lo: Expr
    hi: Expr
    k: Expr
    continuous: bool
    images: tuple[Expr, Expr] | None
    between: bool


def _parse_tvi(input: dict) -> Tvi:
    f = _expression(input.get("f"), "f", False)
    if not f.has(X):
        raise InvalidInput("fn.error.constant", field="f")
    lo, hi = real_number(input.get("lo"), "lo"), real_number(input.get("hi"), "hi")
    if compare(lo, hi) >= 0:
        raise InvalidInput("ct.error.interval", field="hi")
    k = real_number(str(input.get("k", "") or "0"), "k")
    try:
        on = domain(f, X)
    except Unsupported as exc:
        raise InvalidInput("ct.error.domain_unknown", field="f") from exc
    continuous = any(contains([i], lo) and contains([i], hi) for i in on)
    images, between = None, False
    if continuous:
        images = (tidy(f.subs(X, lo)), tidy(f.subs(X, hi)))
        signs = [sign_of(v - k) for v in images]
        between = signs[0] * signs[1] <= 0
    return Tvi(f, lo, hi, k, continuous, images, between)


def _explain_tvi(trace: Trace, study: Tvi) -> None:
    f, lo, hi, k = study.f, study.lo, study.hi, study.k
    interval = rf"\left[ {shown(lo)[0]} \,;\, {shown(hi)[0]} \right]"
    equation = f"f(x) = {shown(k)[0]}"
    trace.intro = [paragraph("ct.intro.tvi", equation=tex(equation), interval=tex(interval)), math(rf"f(x) = {to_latex(f)}")]
    phase = trace.phase("tvi", "ct.phase.tvi")
    step = trace.step("ct.tvi_continuity", phase)
    step.title = text("ct.step.tvi.continuity")
    step.concept("continuite", "theoreme-valeurs-intermediaires")
    explain_domain(step, f, domain(f, X))
    step.add(paragraph("ct.tvi.continuous" if study.continuous else "ct.tvi.not_continuous", interval=tex(interval)))
    if not study.continuous:
        trace.conclusion = [result("ct.conclusion.tvi.not_continuous", tone="rejected", interval=tex(interval))]
        trace.summary = {"status": "not_continuous"}
        return
    images = trace.step("ct.tvi_images", phase)
    images.title = text("ct.step.tvi.images")
    ids = []
    for at, value in zip((lo, hi), study.images, strict=True):
        value_id = value_of(images, value, "ct_image", f"f({shown(at)[0]})")
        images.add(math(rf"f({shown(at)[0]}) = {trace.ref(value_id)}", [value_id]))
        ids.append(value_id)
    images.add(paragraph("ct.tvi.between" if study.between else "ct.tvi.outside", k=tex(shown(k)[0])))
    if study.between:
        images.add(paragraph("ct.tvi.exists", equation=tex(equation), interval=tex(interval)))
        derivative = diff(f, X)
        try:
            roots = [r for r in zeros(derivative, X) if compare(lo, r) < 0 < compare(hi, r)]
            if not roots and sign_of(derivative.subs(X, (lo + hi) / 2)) != 0:
                images.add(callout("remark", "ct.tvi.unique"))
        except (Unsupported, TypeError, ValueError):
            pass
        trace.conclusion = [result("ct.conclusion.tvi.exists", equation=tex(equation), interval=tex(interval))]
    else:
        images.add(callout("warning", "ct.tvi.nothing"))
        trace.conclusion = [result("ct.conclusion.tvi.nothing", tone="rejected", equation=tex(equation), interval=tex(interval))]
    try:
        view = window(f, [Interval(lo, hi, True, True)], [lo, hi], [*study.images, k])
        curves = [{"branches": sample_curve(f, [Interval(lo, hi, True, True)], view), "role": "main", "latex": "y = f(x)"}]
        points = [{"x": number(a), "y": number(v), "role": "point", "value": i} for a, v, i in zip((lo, hi), study.images, ids, strict=True)]
        lines = [{"a": 0, "b": 1, "c": number(k), "role": "level", "latex": f"y = {shown(k)[0]}"}]
        images.add(plot("ct.figure", view, "x", "y", curves=curves, lines=lines, points=points))
    except Exception:  # noqa: BLE001, S110 - a drawing is a complement; never fail the page for it
        pass
    trace.questions.append({"id": "images", "kind": "ct.images", "stepId": images.id, "answerType": "expressions", "decomposes": False, "prompt": text("ct.q.images"),
                            "options": [{"id": "lo", "latex": f"f({shown(lo)[0]})"}, {"id": "hi", "latex": f"f({shown(hi)[0]})"}]})
    trace.questions.append({"id": "tvi", "kind": "ct.tvi", "stepId": images.id, "answerType": "choice", "decomposes": False, "prompt": text("ct.q.tvi", equation=tex(equation)),
                            "options": [{"id": k_, "key": f"ct.choice.tvi.{k_}"} for k_ in ("yes", "nothing")]})
    trace.summary = {"status": "exists" if study.between else "nothing"}


# ---------- the page ----------


def _task(input: dict) -> str:
    task = input.get("task", "pieces")
    if task not in TASKS:
        raise InvalidInput("ct.error.task", field="task")
    return task


def _expression_study(input: dict) -> tuple[Expr, list[Interval]]:
    f = _expression(input.get("f"), "f", False)
    if not f.has(X):
        raise InvalidInput("fn.error.constant", field="f")
    try:
        return f, domain(f, X)
    except Unsupported as exc:
        raise InvalidInput("ct.error.domain_unknown", field="f") from exc


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    task = _task(input)
    trace = Trace(PAGE, input, options.get("locale", "fr"))
    if task == "pieces":
        _explain_pieces(trace, _parse_pieces(input))
    elif task == "expression":
        _explain_expression(trace, *_expression_study(input))
    else:
        _explain_tvi(trace, _parse_tvi(input))
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    values = answer.get("values", {}) or {}
    choice = str(answer.get("choice", ""))
    if kind in ("ct.nature", "ct.hole", "ct.tvi") and not choice:
        raise InvalidInput("an.error.no_choice", field="choice")
    if kind == "ct.sides":
        junction = _parse_pieces(context).junctions[0]
        wrong = [key for key, expected in (("left", junction.left), ("right", junction.right)) if not same(typed(values.get(key), f"values.{key}"), expected)]
        return verdict("incorrect", "ct.check.sides", wrong) if wrong else verdict("correct")
    if kind == "ct.nature":
        junction = _parse_pieces(context).junctions[0]
        return verdict("correct") if choice == _nature(junction) else verdict("incorrect", f"ct.check.{_nature(junction)}")
    if kind == "ct.constant":
        problem = _parse_pieces(context)
        _solve_parameters(Trace(PAGE, context, "fr").step("ct.constants", "constants"), problem)
        wrong = [p.name for p, v in problem.solutions.items() if not same(typed(values.get(p.name), f"values.{p.name}"), v)]
        return verdict("incorrect", "ct.check.constant", wrong) if wrong else verdict("correct")
    if kind in ("ct.hole", "ct.repair"):
        f, on = _expression_study(context)
        hole = next(h for h in _holes(f, on) if h.nature != "edge")
        if kind == "ct.hole":
            return verdict("correct") if choice == hole.nature else verdict("incorrect", f"ct.check.{hole.nature}")
        given = typed(answer.get("value"), "value")
        return verdict("correct") if same(given, next(iter(hole.limits.values()))) else verdict("incorrect", "ct.check.repair")
    study = _parse_tvi(context)
    if kind == "ct.images":
        wrong = [key for key, v in zip(("lo", "hi"), study.images, strict=True) if not same(typed(values.get(key), f"values.{key}"), v)]
        return verdict("incorrect", "ct.check.images", wrong) if wrong else verdict("correct")
    if kind == "ct.tvi":
        return verdict("correct") if choice == ("yes" if study.between else "nothing") else verdict("incorrect", "ct.check.tvi")
    raise InvalidInput("an.error.question", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: two pieces; 2: a constant to find; 3: three pieces. `lo`/`hi` serve the TVI task."""
    rng = random.Random(f"{PAGE}-{level}-{seed}")
    x = Symbol("x")
    a = rng.randint(-2, 3)
    m, p = rng.randint(1, 4), rng.randint(-5, 5)
    first = x**2 + p
    jump = rng.choice((0, 0, 3, -2))
    second = expand(m * (x - a) + a**2 + p + jump)
    out = {"task": "pieces", "count": 2, "f1": written(first), "f2": written(second), "a1": str(a), "at1": "right", "v1": "",
           "f3": "", "a2": "", "at2": "right", "v2": ""}
    if level == 2:
        out["f1"] = written(Symbol("k") * x + p)
        a = rng.choice((-2, -1, 1, 2, 3))
        out.update(a1=str(a), f2=written(x**2 + m))
    elif level >= 3:
        b = a + rng.randint(2, 4)
        end = expand(m * (b - a) + a**2 + p + jump)
        out.update(count=3, a2=str(b), f3=written(expand(-(x - b) + end + rng.choice((0, 0, 2)))))
    r = rng.randint(1, 4)
    cubic = x**3 + rng.randint(1, 4) * x - (r**3 + rng.randint(1, 3))
    out.update(f=written(cubic), lo="0", hi=str(r + 1), k="0")
    return out
