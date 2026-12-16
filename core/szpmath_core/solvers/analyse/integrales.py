"""Integrals (SPEC §12.2, hors programme): a primitive by the recognised forms (`u'uⁿ`, `u'/u`,
`u'eᵘ`, sums) or by parts (polynomial times exponential or logarithm), the definite integral with
the bracket, the valeur moyenne and the area under the curve.

Every primitive is checked by differentiating it; what is not recognised is said, not guessed.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

from sympy import Abs, Add, Expr, Integer, Mul, N, S, Symbol, diff, exp, expand, log, oo, powsimp, simplify, srepr, zoo

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import derivation
from ...methods.etude import APPROX, window
from ...methods.fonctions import Interval, Unsupported, compare, contains, domain, number, parse_function, sample_curve, tidy, zeros
from ...parsing import parse_expression
from ...printing import to_latex
from ...trace.figures import plot
from ...trace.model import Step, Trace, callout, math, paragraph, result, tex, text, val

PAGE = "integrales"
MAX_PARTS = 6


@dataclass
class Primitive:
    """How one term is integrated. `form`: sum | power | log | exp | parts | develop."""

    form: str
    term: Expr
    F: Expr
    u: Expr | None = None
    n: Expr | None = None
    k: Expr | None = None
    v: Expr | None = None
    dv: Expr | None = None
    children: list[Primitive] = field(default_factory=list)


@dataclass
class Study:
    f: Expr
    x: Symbol
    lo: Expr | None
    hi: Expr | None


def _bound(input: dict, key: str) -> Expr | None:
    raw = str(input.get(key, "") or "").strip()
    if not raw:
        return None
    value = parse_expression(raw, field=key, names={})
    if value.has(zoo, S.NaN, oo) or value.is_extended_real is False:
        raise InvalidInput("ig.error.bound", field=key)
    return value


def _parse(input: dict) -> Study:
    variable = "t" if input.get("variable") == "t" else "x"
    f = parse_function(str(input.get("f", "")), field="f", variable=variable)
    lo, hi = _bound(input, "from"), _bound(input, "to")
    if (lo is None) != (hi is None):
        raise InvalidInput("ig.error.both", field="from" if lo is None else "to")
    if lo is not None and compare(lo, hi) >= 0:
        raise InvalidInput("ig.error.order", field="to")
    return Study(f, Symbol(variable, real=True), lo, hi)


# ---------- the primitive ----------


def _ln(u: Expr) -> Expr:
    return log(u) if u.is_positive else log(Abs(u))


def _constant(r: Expr, x: Symbol) -> Expr | None:
    r = simplify(powsimp(r))
    return r if not r.has(x) and not r.has(zoo, S.NaN) else None


def _composite(term: Expr, x: Symbol) -> Primitive | None:
    """`k u' uⁿ`, `k u'/u` or `k u' eᵘ`."""
    for part in Mul.make_args(term):
        if not part.has(x):
            continue
        if isinstance(part, exp):
            u = part.args[0]
            du = diff(u, x)
            if du != 0 and (k := _constant(term / (du * part), x)) is not None:
                return Primitive("exp", term, k * part, u=u, k=k)
            continue
        u, n = part.as_base_exp()
        if not n.is_Rational or isinstance(u, exp):
            continue
        du = diff(u, x)
        if du == 0 or (k := _constant(term / (du * u**n), x)) is None:
            continue
        if n == -1:
            return Primitive("log", term, k * _ln(u), u=u, k=k)
        return Primitive("power", term, k * u ** (n + 1) / (n + 1), u=u, n=n, k=k)
    return None


def _powers(p: Expr, x: Symbol) -> bool:
    """A sum of multiples of powers of x, none of them 1/x."""
    for term in Add.make_args(expand(p)):
        base, power = term.as_independent(x)[1].as_base_exp()
        if base != S.One and (base != x or not power.is_Rational or power == -1):
            return False
    return True


def _by_parts(term: Expr, x: Symbol, depth: int) -> Primitive | None:
    exponentials = [p for p in Mul.make_args(term) if isinstance(p, exp)]
    logarithms = [p for p in Mul.make_args(term) if isinstance(p, log)]
    if len(exponentials) == 1 and not logarithms:
        dv = exponentials[0]
        poly = term / dv
        slope = diff(dv.args[0], x)
        if slope.has(x) or slope == 0 or not poly.is_polynomial(x) or not poly.has(x):
            return None
        v = dv / slope
        rest = _find(expand(diff(poly, x)) * v, x, depth + 1)
        if rest is None:
            return None
        return Primitive("parts", term, poly * v - rest.F, u=poly, v=v, dv=dv, children=[rest])
    if len(logarithms) == 1 and not exponentials:
        u = logarithms[0]
        poly = term / u
        if simplify(diff(u, x) - 1 / x) != 0 or not _powers(poly, x):
            return None
        primitive = _find(expand(poly), x, depth + 1)
        if primitive is None:
            return None
        v = primitive.F
        rest = _find(expand(v / x), x, depth + 1)
        if rest is None:
            return None
        return Primitive("parts", term, u * v - rest.F, u=u, v=v, dv=poly, children=[rest])
    return None


def _find(term: Expr, x: Symbol, depth: int = 0) -> Primitive | None:
    if depth > MAX_PARTS:
        return None
    if not term.has(x):
        return Primitive("power", term, term * x, k=term, n=Integer(0))
    if isinstance(term, Add):
        children = [_find(part, x, depth) for part in term.as_ordered_terms()]
        if any(c is None for c in children):
            return None
        return Primitive("sum", term, Add(*[c.F for c in children]), children=children)
    found = _composite(term, x) or _by_parts(term, x, depth)
    if found:
        return found
    developed = expand(term)
    if developed != term and isinstance(developed, Add):
        inner = _find(developed, x, depth + 1)
        if inner:
            return Primitive("develop", term, inner.F, children=[inner])
    return None


def _primitive(study: Study) -> Primitive | None:
    node = _find(study.f, study.x)
    if node is None:
        return None
    plain_F = node.F.replace(Abs, lambda a: a)
    return node if derivation.same(diff(plain_F, study.x), study.f, study.x) else None


# ---------- the definite integral ----------


def _interval(study: Study) -> list[Interval] | None:
    """The piece of the domain that holds both bounds, or None."""
    try:
        on = domain(study.f, study.x)
    except Unsupported:
        return None
    for piece in on:
        if contains([piece], study.lo) and contains([piece], study.hi):
            return on
    return None


def _definite(study: Study, F: Expr) -> tuple[Expr, Expr] | None:
    values = [F.subs(study.x, at) for at in (study.hi, study.lo)]
    if any(v.has(zoo, S.NaN, oo, -oo) for v in values):
        return None
    return tidy(values[0]), tidy(values[1])


def _changes_sign(study: Study) -> bool:
    try:
        return any(compare(study.lo, z) < 0 < compare(study.hi, z) for z in zeros(study.f, study.x))
    except Unsupported:
        return False


def _decimal(value: Expr) -> str | None:
    """The rounded writing to add to an exact value that is not an integer."""
    if value.is_Integer:
        return None
    return f"{float(N(value, 30)):.3f}".replace(".", "{,}")


# ---------- writing ----------


def _write(step: Step, node: Primitive, study: Study) -> str:
    x = study.x
    v = to_latex(x)
    trace = step.trace
    if node.form in ("sum", "develop"):
        if node.form == "develop":
            step.add(paragraph("ig.form.develop"), math(rf"{to_latex(node.term)} = {to_latex(node.children[0].term)}"))
            _write_child(step, node.children[0], study)
        else:
            step.add(paragraph("ig.form.sum"))
            for child in node.children:
                _write_child(step, child, study)
    elif node.form == "parts":
        step.concept("integration-par-parties")
        u, dv = node.u, node.dv
        step.add(paragraph("ig.form.parts"), math(r"\int u\,v' = u\,v - \int u'\,v"))
        step.add(math(rf"u({v}) = {to_latex(u)} \qquad v'({v}) = {to_latex(dv)}"))
        step.add(math(rf"u'({v}) = {to_latex(diff(u, x))} \qquad v({v}) = {to_latex(node.v)}"))
        rest = node.children[0]
        step.add(paragraph("ig.parts.rest"), math(rf"\int {to_latex(rest.term)}\,d{v}"))
        _write_child(step, rest, study)
    elif not node.term.has(x):
        step.add(paragraph("ig.form.constant"))
    else:
        u = node.u
        if node.form == "log":
            shape = r"\dfrac{u'}{u} \ \longrightarrow\ \ln|u|"
        elif node.form == "exp":
            shape = r"u'\,e^{u} \ \longrightarrow\ e^{u}"
        else:
            shape = r"u'\,u^{n} \ \longrightarrow\ \dfrac{u^{n+1}}{n+1}"
        table = u == x and node.form != "exp"
        step.add(paragraph(f"ig.form.table.{node.form}" if table else f"ig.form.{node.form}", u=tex(u)), math(shape))
        if not table:
            extra = rf" \qquad n = {to_latex(node.n)}" if node.form == "power" else ""
            step.add(math(rf"u({v}) = {to_latex(u)} \qquad u'({v}) = {to_latex(diff(u, x))}{extra}"))
            if node.k != 1:
                step.add(paragraph("ig.form.factor", k=tex(node.k)))
    value = step.value(node.F, "primitive", derivation=rf"\int {to_latex(node.term)}\,d{v} = {to_latex(node.F)}")
    step.add(math(rf"\int {to_latex(node.term)}\,d{v} = {trace.ref(value)}", [value]))
    return value


def _write_child(step: Step, node: Primitive, study: Study) -> None:
    child = step.child("ig.piece")
    child.title = text("ig.piece.title", expr=tex(node.term))
    child.collapsed = step.parent is not None
    child.concept("primitive")
    _write(child, node, study)


def _figure(study: Study, on: list[Interval]) -> dict:
    x = study.x
    heights = [S.Zero, *(tidy(study.f.subs(x, at)) for at in (study.lo, study.hi))]
    view = window(study.f, on, [study.lo, study.hi], heights, x)
    a, b = number(study.lo), number(study.hi)
    under = sample_curve(study.f, [Interval(study.lo, study.hi, True, True)], {"x": (a, b), "y": view["y"]}, x)
    region = [(a, 0.0)] + [point for branch in under for point in branch] + [(b, 0.0)]
    curves = [{"branches": sample_curve(study.f, on, view, x), "role": "main", "latex": f"y = f({to_latex(x)})"}]
    return plot("ig.figure", view, to_latex(x), "y", region=region, curves=curves)


def _expected_form(node: Primitive) -> str:
    return "sum" if node.form == "develop" else node.form


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    study = _parse(input)
    x = study.x
    v = to_latex(x)
    trace = Trace(PAGE, input, options.get("locale", "fr"))
    body = rf"f({v})\,d{v}"
    head = rf"\int_{{{to_latex(study.lo)}}}^{{{to_latex(study.hi)}}} {body}" if study.lo is not None else rf"\int {body}"
    trace.intro = [paragraph("ig.intro"), math(rf"f({v}) = {to_latex(study.f)} \qquad {head}")]

    phase = trace.phase("primitive", "ig.phase.primitive")
    step = trace.step("ig.form", phase)
    step.title = text("ig.step.form")
    step.concept("primitive")
    node = _primitive(study)
    if node is None:
        step.add(result("ig.unknown", tone="rejected"))
        step.add(callout("remark", "ig.unknown.remark"))
        trace.conclusion = [result("ig.conclusion.dead", tone="rejected")]
        trace.summary = {"status": "unknown"}
        return trace.to_dict()
    value = _write(step, node, study)
    check_step = trace.step("ig.check", phase)
    check_step.title = text("ig.step.check")
    check_step.concept("derivee")
    final = check_step.value(node.F, "primitive", derivation=rf"F'({v}) = f({v})")
    check_step.add(paragraph("ig.check"), math(rf"F({v}) = {trace.ref(final)} + C", [final]))
    trace.questions.append({
        "id": "form", "kind": "ig.form", "stepId": step.id, "answerType": "choice", "decomposes": False, "prompt": text("ig.q.form"),
        "options": [{"id": kind, "key": f"ig.choice.{kind}"} for kind in ("sum", "power", "log", "exp", "parts")],
    })
    trace.questions.append({"id": "primitive", "kind": "ig.primitive", "stepId": check_step.id, "answerType": "expression", "decomposes": False, "prompt": text("ig.q.primitive")})
    trace.conclusion = [result("ig.conclusion.primitive", value=val(value))]
    trace.summary = {"status": "ok", "primitive": srepr(node.F)}
    if study.lo is not None:
        trace.summary.update(_explain_definite(trace, study, node.F))
    return trace.to_dict()


def _explain_definite(trace: Trace, study: Study, F: Expr) -> dict:
    x = study.x
    v = to_latex(x)
    a, b = to_latex(study.lo), to_latex(study.hi)
    phase = trace.phase("integral", "ig.phase.integral")
    step = trace.step("ig.integral", phase)
    step.title = text("ig.step.integral")
    step.concept("integrale")
    on = _interval(study)
    ends = _definite(study, F) if on else None
    if on is None or ends is None:
        step.add(result("ig.refused", tone="rejected"))
        trace.conclusion.append(result("ig.refused", tone="rejected"))
        return {"status": "refused"}
    upper, lower = ends
    total = tidy(upper - lower)
    step.add(paragraph("ig.bracket"), math(rf"\int_{{{a}}}^{{{b}}} f({v})\,d{v} = \Big[F({v})\Big]_{{{a}}}^{{{b}}} = F({b}) - F({a})"))
    step.add(math(rf"F({b}) = {to_latex(upper)} \qquad F({a}) = {to_latex(lower)}"))
    result_id = step.value(total, "integral", derivation=rf"F({b}) - F({a}) = {to_latex(total)}", concepts=("integrale",))
    step.add(math(rf"\int_{{{a}}}^{{{b}}} f({v})\,d{v} = {trace.ref(result_id)}", [result_id]))
    if rough := _decimal(total):
        step.add(math(rf"{APPROX} {rough}"))
    trace.conclusion.append(result("ig.conclusion.integral", value=val(result_id)))
    trace.questions.append({"id": "value", "kind": "ig.value", "stepId": step.id, "answerType": "number", "decomposes": False, "prompt": text("ig.q.value", a=tex(a), b=tex(b))})

    mean = tidy(total / (study.hi - study.lo))
    average = trace.step("ig.mean", phase)
    average.title = text("ig.step.mean")
    average.concept("valeur-moyenne")
    mean_id = average.value(mean, "mean_value", derivation=rf"\mu = \dfrac{{1}}{{{b} - \left({a}\right)}} \int_{{{a}}}^{{{b}}} f({v})\,d{v}")
    average.add(paragraph("ig.mean"), math(rf"\mu = \dfrac{{1}}{{b - a}} \int_a^b f({v})\,d{v} = {trace.ref(mean_id)}", [mean_id]))
    if rough := _decimal(mean):
        average.add(math(rf"{APPROX} {rough}"))

    drawing = trace.step("ig.drawing", phase)
    drawing.title = text("ig.step.drawing")
    drawing.concept("integrale")
    drawing.add(paragraph("ig.drawing"), _figure(study, on))
    if _changes_sign(study):
        drawing.add(callout("warning", "ig.drawing.signed"))
    return {"integral": srepr(total), "mean": srepr(mean)}


# ---------- practice ----------


def _verdict(value: str, note: str | None = None) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    return out


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    study = _parse(context)
    node = _primitive(study)
    if kind == "ig.form":
        return _verdict("correct") if answer.get("choice") == _expected_form(node) else _verdict("incorrect", "ig.check.form")
    if kind == "ig.primitive":
        # Any constant is accepted, written as a number or as `+ C`.
        raw = re.sub(r"\+\s*[CcKk]\s*$", "", str(answer.get("value", "")))
        given = parse_expression(raw, names={str(study.x): study.x}, field="value")
        if derivation.same(diff(given, study.x), study.f, study.x):
            return _verdict("correct")
        return _verdict("incorrect", "ig.check.primitive")
    if kind == "ig.value":
        upper, lower = _definite(study, node.F)
        expected = upper - lower
        given = parse_expression(str(answer.get("value", "")), names={}, field="value")
        if (given - expected).equals(0) is True:
            return _verdict("correct")
        if given.is_rational and abs(number(given) - number(expected)) <= 0.005:
            return _verdict("valid-alternative", "ig.check.rounded")
        return _verdict("incorrect", "ig.check.value")
    raise ValueError(f"unknown question kind: {kind}")


# ---------- new exercises ----------


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: a polynomial; 2: a recognised composed form; 3: by parts."""
    rng = random.Random(f"{PAGE}-{level}-{seed}")
    lo, hi = 0, rng.randint(1, 3)
    if level == 1:
        a, b, c = (rng.choice([-3, -2, -1, 1, 2, 3]) for _ in range(3))
        f = f"{a}*x^2 + {b}*x + {c}"
    elif level == 2:
        k = rng.randint(1, 4)
        f = rng.choice([f"(2x + {k})^{rng.randint(2, 4)}", f"2x/(x^2 + {k})", f"x*exp(x^2 + {k})", f"exp({rng.choice([2, 3, -1])}x + {k})", f"x*sqrt(x^2 + {k})"])
        hi = rng.randint(1, 2)
    else:
        k = rng.randint(1, 3)
        f = rng.choice([f"(x + {k})*exp(x)", f"{k}x*exp(-x)", f"{k}x*ln(x)", f"(x^2 + {k})*ln(x)"])
        if "ln" in f:
            lo, hi = 1, rng.randint(2, 4)
    return {"f": f, "variable": "x", "from": str(lo), "to": str(hi)}
