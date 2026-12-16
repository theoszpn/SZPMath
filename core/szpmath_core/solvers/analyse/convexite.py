"""Convexity (SPEC §12.2): the second derivative, its sign, the convex and concave intervals and
the points d'inflexion, with the tangent there."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from sympy import Expr, Mul, Symbol, expand, oo, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import derivation
from ...methods.etude import APPROX, explain_domain, interval_latex, letter, positive_reason, shown, sign_table, value_of, window
from ...methods.fonctions import (
    Interval,
    Sign,
    Unsupported,
    X,
    check_studiable,
    compare,
    contains,
    domain,
    number,
    parse_function,
    sample_curve,
    sign_study,
    value_at,
)
from ...parsing import parse_expression
from ...printing import to_latex
from ...trace.figures import plot
from ...trace.model import Step, Trace, callout, math, paragraph, result, tex, text, val
from ...trace.variations import column, stretch, variation_table

PAGE = "convexite"


@dataclass
class Zero:
    at: Expr
    name: str
    inflection: bool
    value: Expr
    slope: Expr


@dataclass
class Study:
    f: Expr
    domain: list[Interval] = field(default_factory=list)
    first: Expr | None = None
    second: Expr | None = None
    factored: Expr | None = None
    sign: Sign | None = None
    zeros: list[Zero] = field(default_factory=list)


def _parse(input: dict) -> Study:
    f = parse_function(str(input.get("f", "")), field="f")
    if not f.has(X):
        raise InvalidInput("fn.error.constant", field="f")
    return Study(f)


def _solve(study: Study) -> None:
    check_studiable(study.f)
    study.domain = domain(study.f, X)
    raw = derivation.structure(study.f, X).derivative
    later = derivation.forms(raw, X)
    # A polynomial is differentiated developed, term by term; otherwise the factorised form is simpler.
    study.first = raw if raw.is_polynomial(X) or not later else later[-1]
    study.second = derivation.structure(study.first, X).derivative
    study.factored = derivation.factorised(study.second)
    if study.factored == 0:
        return
    study.sign = sign_study(study.factored, study.domain)
    used: list[str] = []
    for at in study.sign.zeros:
        if not any(compare(i.lo, at) < 0 < compare(i.hi, at) for i in study.domain):
            continue
        i = next(k for k, p in enumerate(study.sign.points) if compare(p, at) == 0)
        changes = study.sign.signs[i - 1] != study.sign.signs[i]
        study.zeros.append(Zero(at, letter(at, used), changes, value_at(study.f, at), value_at(study.first, at)))


def _stretches(study: Study) -> list[tuple[Interval, int]]:
    sign = study.sign
    return [(Interval(lo, hi), s) for lo, hi, s in zip(sign.points, sign.points[1:], sign.signs, strict=False) if s is not None]


def _merged(study: Study, wanted: int) -> list[Interval]:
    """The intervals of one convexity, joined across a zero where `f''` keeps its sign."""
    out: list[Interval] = []
    for interval, s in _stretches(study):
        if s != wanted:
            continue
        if out and out[-1].hi == interval.lo and contains(study.domain, interval.lo):
            out[-1] = Interval(out[-1].lo, interval.hi)
        else:
            out.append(interval)
    return out


# ---------- writing ----------


def _derivative(trace: Trace, phase: str, kind: str, function: Expr, name: str) -> Step:
    step = trace.step(f"cv.{kind}", phase)
    step.title = text(f"cv.step.{kind}")
    step.concept("derivee")
    derivation.explain(step, function, X, name)
    later = derivation.forms(derivation.structure(function, X).derivative, X)
    if later:
        child = step.child("cv.rewrite")
        child.title = text("cv.step.rewrite")
        chain = " = ".join(to_latex(form) for form in later)
        child.add(paragraph("cv.rewrite"), math(rf"{name}'(x) = {chain}"))
    return step


def _table(study: Study, trace: Trace, values: list[str]) -> dict:
    sign = study.sign
    points = []
    for at in sign.points:
        written = shown(at)[0]
        n = next((k for k, z in enumerate(study.zeros) if compare(z.at, at) == 0), None)
        if n is not None:
            points.append(column(study.zeros[n].name, "zero", trace.ref(values[n])))
        elif at in (-oo, oo):
            points.append(column(written, "plain"))
        elif contains(study.domain, at):
            points.append(column(written, "bound"))
        else:
            points.append(column(written, "forbidden"))
    shapes = [stretch(s, None if s is None else "convex" if s > 0 else "concave") for s in sign.signs]
    return variation_table("x", "f''(x)", "f(x)", points, shapes)


def _figure(study: Study, values: list[str]) -> dict:
    turning = [(z, v) for z, v in zip(study.zeros, values, strict=True) if z.inflection]
    view = window(study.f, study.domain, [z.at for z, _ in turning], [z.value for z, _ in turning])
    lines = [{"a": -number(z.slope), "b": 1, "c": number(z.value) - number(z.slope) * number(z.at), "role": "tangent"} for z, _ in turning]
    points = [{"x": number(z.at), "y": number(z.value), "role": "optimum", "label": f"I_{n + 1}", "value": v} for n, (z, v) in enumerate(turning)]
    curves = [{"branches": sample_curve(study.f, study.domain, view), "role": "main", "latex": "y = f(x)"}]
    return plot("cv.figure", view, "x", "y", curves=curves, lines=lines, points=points)


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    study = _parse(input)
    trace = Trace(PAGE, input, options.get("locale", "fr"))
    trace.intro = [paragraph("cv.intro"), math(rf"f(x) = {to_latex(study.f)}")]
    try:
        _solve(study)
    except Unsupported as dead:
        step = trace.step("cv.dead", trace.phase("domain", "cv.phase.domain"))
        step.title = text("cv.step.dead")
        step.add(result(f"fn.unsupported.{dead.reason}", tone="rejected"))
        trace.conclusion = [result("cv.conclusion.dead", tone="rejected")]
        trace.summary = {"status": dead.reason}
        return trace.to_dict()

    phase = trace.phase("domain", "cv.phase.domain")
    step = trace.step("cv.domain", phase)
    step.title = text("cv.step.domain")
    explain_domain(step, study.f, study.domain)

    phase = trace.phase("derivatives", "cv.phase.derivatives")
    _derivative(trace, phase, "first", study.f, "f")
    second = _derivative(trace, phase, "second", study.first, "f'")
    second.concept("derivee-seconde")
    trace.questions.append({"id": "second", "kind": "cv.second", "stepId": second.id, "answerType": "expression", "decomposes": False, "prompt": text("cv.q.second")})

    if study.factored == 0:
        second.add(result("cv.affine"))
        trace.conclusion = [result("cv.affine")]
        trace.summary = {"status": "affine", "second": srepr(study.second), "convex": [], "concave": [], "inflections": []}
        return trace.to_dict()

    phase = trace.phase("sign", "cv.phase.sign")
    zeros = trace.step("cv.zeros", phase)
    zeros.title = text("cv.step.zeros")
    zeros.add(paragraph("cv.zeros.intro"), math(rf"f''(x) = 0 \ \Longleftrightarrow\ {to_latex(study.factored)} = 0"))
    for reason in sorted({positive_reason(part) for part in Mul.make_args(study.factored)} - {None}):
        zeros.add(paragraph(f"cv.zeros.never.{reason}"))
    for z in study.zeros:
        written = shown(z.at)[0]
        named = z.name != written
        value = zeros.value(z.at, "cv_zero", derivation=rf"f''({z.name}) = 0", latex=z.name if named else None)
        tail = rf" {APPROX} {written}" if named else ""
        zeros.add(math(rf"x = {trace.ref(value)}{tail}", [value]))
    if not study.zeros:
        zeros.add(paragraph("cv.zeros.none"))
    else:
        choices = [{"id": f"x{n + 1}", "latex": f"x_{{{n + 1}}}" if len(study.zeros) > 1 else "x"} for n in range(len(study.zeros))]
        trace.questions.append({"id": "zeros", "kind": "cv.zeros", "stepId": zeros.id, "answerType": "expressions", "decomposes": False, "prompt": text("cv.q.zeros"), "options": choices})

    signs = trace.step("cv.sign", phase)
    signs.title = text("cv.step.sign")
    signs.concept("tableau-de-signes")
    signs.add(paragraph("cv.sign.intro"), sign_table(study.factored, study.sign, "f''(x)"))

    phase = trace.phase("convexity", "cv.phase.convexity")
    table = trace.step("cv.table", phase)
    table.title = text("cv.step.table")
    table.concept("convexe", "concave")
    values = [value_of(table, z.value, "cv_image", f"f({z.name})") for z in study.zeros]
    table.add(paragraph("cv.rule"))
    for z, value in zip(study.zeros, values, strict=True):
        table.add(math(rf"f({z.name}) {APPROX if shown(z.value)[1] else '='} {trace.ref(value)}", [value]))
    table.add(_table(study, trace, values))
    for wanted, key in ((1, "convex"), (-1, "concave")):
        for interval in _merged(study, wanted):
            table.add(paragraph(f"cv.{key}.on", interval=tex(interval_latex(interval))))
            trace.conclusion.append(result(f"cv.conclusion.{key}", interval=tex(interval_latex(interval))))
    pieces = _stretches(study)
    trace.questions.append({
        "id": "convex", "kind": "cv.convex", "stepId": table.id, "answerType": "choices", "decomposes": False, "prompt": text("cv.q.convex"),
        "options": [{"id": f"i{n}", "latex": interval_latex(interval)} for n, (interval, _) in enumerate(pieces)],
    })

    turning = trace.step("cv.inflection", phase)
    turning.title = text("cv.step.inflection")
    turning.concept("point-inflexion", "tangente")
    turning.add(paragraph("cv.inflection.rule"))
    found = 0
    for z, value in zip(study.zeros, values, strict=True):
        at = tex(f"x = {z.name}")
        if not z.inflection:
            turning.add(paragraph("cv.inflection.no", at=at))
            continue
        found += 1
        turning.add(paragraph("cv.inflection.yes", at=at, value=val(value)))
        slope, rough_slope = shown(z.slope)
        where, rough_at = shown(z.at)
        level, rough_level = shown(z.value)
        rate = value_of(turning, z.slope, "cv_slope", f"f'({z.name})")
        turning.add(math(rf"f'({z.name}) {APPROX if rough_slope else '='} {trace.ref(rate)}", [rate]))
        relation = APPROX if rough_slope or rough_at or rough_level else "="
        turning.add(math(rf"T : y {relation} {slope}\left(x - \left({where}\right)\right) + \left({level}\right)"))
        trace.conclusion.append(result("cv.conclusion.inflection", at=at, value=val(value)))
    if not found:
        turning.add(paragraph("cv.inflection.none"))
        trace.conclusion.append(result("cv.conclusion.none"))
    if study.zeros:
        choices = [{"id": f"x{n + 1}", "latex": f"x = {z.name}"} for n, z in enumerate(study.zeros)]
        choices.append({"id": "none", "key": "cv.choice.none"})
        trace.questions.append({"id": "inflection", "kind": "cv.inflection", "stepId": turning.id, "answerType": "choices", "decomposes": False, "prompt": text("cv.q.inflection"), "options": choices})

    drawing = trace.step("cv.drawing", phase)
    drawing.title = text("cv.step.drawing")
    drawing.add(paragraph("cv.drawing.intro" if found else "cv.drawing.plain"), _figure(study, values))
    if not found:
        drawing.add(callout("remark", "cv.drawing.no_point"))

    trace.summary = {
        "status": "ok",
        "second": srepr(study.second),
        "convex": [interval_latex(i) for i in _merged(study, 1)],
        "concave": [interval_latex(i) for i in _merged(study, -1)],
        "inflections": [srepr(z.at) for z in study.zeros if z.inflection],
    }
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


def _same_number(given: Expr, expected: Expr) -> str | None:
    if expand(given - expected) == 0 or (given - expected).equals(0) is True:
        return "correct"
    if not expected.is_rational and given.is_rational and abs(number(given) - number(expected)) <= 0.005:
        return "valid-alternative"
    return None


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    study = _parse(context)
    _solve(study)
    if kind == "cv.second":
        given = parse_expression(str(answer.get("value", "")), names={"x": X}, field="value")
        return _verdict("correct") if derivation.same(given, study.second, X) else _verdict("incorrect", "cv.check.second")
    if kind == "cv.zeros":
        values = answer.get("values", {}) or {}
        left = list(study.zeros)
        wrong, close = [], False
        for n in range(len(study.zeros)):
            key = f"x{n + 1}"
            given = parse_expression(str(values.get(key, "")), names={"x": X}, field=f"values.{key}")
            found = next(((z, verdict) for z in left if (verdict := _same_number(given, z.at))), None)
            if found:
                left.remove(found[0])
                close |= found[1] != "correct"
            else:
                wrong.append(key)
        if wrong:
            return _verdict("incorrect", "cv.check.zeros", wrong)
        return _verdict("valid-alternative", "cv.check.rounded") if close else _verdict("correct")
    selected = set(answer.get("selected", []))
    if kind == "cv.convex":
        pieces = _stretches(study)
        expected = {f"i{n}" for n, (_, s) in enumerate(pieces) if s > 0}
        if selected == expected:
            return _verdict("correct")
        swapped = selected == {f"i{n}" for n, (_, s) in enumerate(pieces) if s < 0}
        return _verdict("incorrect", "cv.check.convex.reversed" if swapped else "cv.check.convex", sorted(selected ^ expected))
    if kind == "cv.inflection":
        expected = {f"x{n + 1}" for n, z in enumerate(study.zeros) if z.inflection} or {"none"}
        return _verdict("correct") if selected == expected else _verdict("incorrect", "cv.check.inflection", sorted(selected ^ expected))
    raise ValueError(f"unknown question kind: {kind}")


# ---------- new exercises ----------


def _written(expr: Expr) -> str:
    return str(expr).replace("**", "^").replace("log", "ln")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: a cubic; 2: a quartic with two inflections; 3: an exponential, a logarithm or a quotient."""
    rng = random.Random(f"{PAGE}-{level}-{seed}")
    x = Symbol("x")
    nonzero = lambda limit_: rng.choice([n for n in range(-limit_, limit_ + 1) if n])
    if level == 1:
        a, root = nonzero(3), rng.randint(-3, 3)
        return {"f": _written(expand(a * (x - root) ** 3 + nonzero(5) * x + rng.randint(-4, 4)))}
    if level == 2:
        r, s = sorted(rng.sample(range(-3, 4), 2))
        a = rng.choice([1, -1])
        # f'' = 12 a (x - r)(x - s)
        return {"f": _written(expand(a * (x**4 - 2 * (r + s) * x**3 + 6 * r * s * x**2) + nonzero(4) * x))}
    shape = rng.choice(["exp", "ln", "rational"])
    if shape == "exp":
        return {"f": f"({_written(x + nonzero(4))})*exp({rng.choice(['x', '-x'])})"}
    if shape == "ln":
        return {"f": f"ln(x^2 + {rng.choice([1, 4, 9])})"}
    return {"f": f"{rng.choice([1, 2, 4])}/(x^2 + {rng.choice([3, 12])})"}
