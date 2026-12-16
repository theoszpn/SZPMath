"""Study of a function (SPEC §11.3, §12.2): domain, derivative, sign of `f'`, tableau de
variations with the limits, extrema and their nature, curve.

Extrema are read from the sign change of `f'`; no second-derivative test (SPEC §11.3).
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from sympy import CRootOf, Expr, Mul, Rational, Symbol, expand, oo, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import derivation
from ...methods.etude import APPROX, domain_latex, explain_domain, interval_latex, positive_reason, shown, sign_table, value_of, window
from ...methods.fonctions import (
    Interval,
    Sign,
    Unsupported,
    X,
    check_studiable,
    compare,
    contains,
    domain,
    limit_at,
    number,
    parse_function,
    sample_curve,
    sign_study,
    value_at,
)
from ...parsing import parse_expression, parse_number
from ...printing import to_latex
from ...trace.figures import plot
from ...trace.model import Step, Trace, callout, math, paragraph, result, tex, text, val
from ...trace.variations import column, stretch, variation_table

PAGE = "etude-fonction"

@dataclass
class Critical:
    at: Expr
    value: Expr
    name: str  # LaTeX of the abscissa: the number, or a letter when it has no simple writing
    nature: str = "none"  # min | max | none
    scope: str = "local"  # local | global


@dataclass
class Study:
    f: Expr
    within: Interval | None
    domain: list[Interval] = field(default_factory=list)
    derivative: Expr | None = None
    factored: Expr | None = None
    sign: Sign | None = None
    critical: list[Critical] = field(default_factory=list)
    # (point, side) -> value: the limit at an open end, the value at a closed one.
    ends: dict = field(default_factory=dict)


# ---------- reading the input ----------


def _bound(input: dict, key: str) -> Expr | None:
    raw = str(input.get(key, "") or "").strip()
    return parse_number(raw, field=key) if raw else None


def _parse(input: dict) -> Study:
    f = parse_function(str(input.get("f", "")), field="f")
    if not f.has(X):
        raise InvalidInput("fn.error.constant", field="f")
    lo, hi = _bound(input, "from"), _bound(input, "to")
    if lo is not None and hi is not None and lo >= hi:
        raise InvalidInput("ef.error.interval", field="to")
    within = None if lo is None and hi is None else Interval(-oo if lo is None else lo, oo if hi is None else hi, lo is not None, hi is not None)
    return Study(f, within)


# ---------- the mathematics ----------


def _letter(at: Expr, used: list[str]) -> str:
    if at.has(CRootOf) or at.count_ops() > 8:
        name = (r"\alpha", r"\beta", r"\gamma", r"\delta")[len(used) % 4]
        used.append(name)
        return name
    return to_latex(at)


def _solve(study: Study) -> None:
    f = study.f
    check_studiable(f)
    study.domain = domain(f, X, study.within)
    study.derivative = derivation.structure(f, X).derivative
    study.factored = derivation.factorised(study.derivative)
    if study.factored == 0:
        raise Unsupported("constant")
    study.sign = sign_study(study.factored, study.domain)
    used: list[str] = []
    for at in study.sign.zeros:
        if not any(compare(i.lo, at) < 0 < compare(i.hi, at) for i in study.domain):
            continue
        i = next(k for k, p in enumerate(study.sign.points) if compare(p, at) == 0)
        before, after = study.sign.signs[i - 1], study.sign.signs[i]
        nature = "min" if (before, after) == (-1, 1) else "max" if (before, after) == (1, -1) else "none"
        study.critical.append(Critical(at, value_at(f, at), _letter(at, used), nature))
    for interval in study.domain:
        for point, closed, side in ((interval.lo, interval.lo_closed, "+"), (interval.hi, interval.hi_closed, "-")):
            study.ends[(point, side)] = value_at(f, point) if closed else limit_at(f, point, side)
    reached = [*study.ends.values(), *(c.value for c in study.critical)]
    for c in study.critical:
        if c.nature == "none":
            continue
        worse = -1 if c.nature == "min" else 1
        # Global when nothing in the closure of the graph goes further than this value.
        if all(compare(other, c.value) != worse for other in reached):
            c.scope = "global"


# ---------- writing ----------


def _explain_derivative(step: Step, study: Study) -> str:
    step.concept("derivee")
    value = derivation.explain(step, study.f, X, "f")
    later = derivation.forms(study.derivative, X)
    if later:
        # A child, so that it is read after the pieces of the derivative.
        rewrite = step.child("ef.rewrite")
        rewrite.title = text("ef.step.rewrite")
        chain = " = ".join(to_latex(form) for form in later)
        rewrite.add(paragraph("ef.derivative.rewrite"), math(rf"f'(x) = {chain}"))
    return value


def _explain_zeros(step: Step, study: Study) -> list[str]:
    step.concept("point-critique")
    step.add(paragraph("ef.zeros.intro"), math(rf"f'(x) = 0 \ \Longleftrightarrow\ {to_latex(study.factored)} = 0"))
    reasons = {positive_reason(part) for part in Mul.make_args(study.factored)} - {None}
    for reason in sorted(reasons):
        step.add(paragraph(f"ef.zeros.never.{reason}"))
    ids = []
    for c in study.critical:
        written, _approx = shown(c.at)
        named = c.name != written
        value = step.value(c.at, "ef_zero", derivation=rf"f'({c.name}) = 0", latex=c.name if named else None)
        if named:
            step.add(math(rf"x = {step.trace.ref(value)} {APPROX} {written}", [value]))
        else:
            step.add(math(rf"x = {step.trace.ref(value)}", [value]))
        ids.append(value)
    if not study.critical:
        step.add(paragraph("ef.zeros.none"))
    return ids


def _explain_sign(step: Step, study: Study) -> None:
    step.concept("tableau-de-signes")
    step.add(paragraph("fn.sign.intro"), sign_table(study.factored, study.sign, "f'(x)"))


def _explain_limits(step: Step, study: Study) -> dict:
    """The value or limit at each end of each interval; returns the ids."""
    ids: dict = {}
    step.concept("limite")
    step.add(paragraph("ef.limits.intro"))
    asymptotes: list[tuple[str, str]] = []
    for (point, side), value in study.ends.items():
        where = shown(point)[0]
        closed = any((i.lo == point and i.lo_closed and side == "+") or (i.hi == point and i.hi_closed and side == "-") for i in study.domain)
        if closed:
            head = rf"f({where})"
            role = "ef_value"
        else:
            toward = where if point in (-oo, oo) else rf"{where}^{{{side}}}"
            head = rf"\lim_{{x \to {toward}}} f(x)"
            role = "ef_limit"
        ids[(point, side)] = value_of(step, value, role, head)
        written, approx = shown(value)
        step.add(math(rf"{head} {APPROX if approx else '='} {step.trace.ref(ids[(point, side)])}", [ids[(point, side)]]))
        if not closed and point in (-oo, oo) and value not in (-oo, oo):
            asymptotes.append(("horizontal", f"y = {written}"))
        if not closed and point not in (-oo, oo) and value in (-oo, oo):
            asymptotes.append(("vertical", f"x = {where}"))
    for kind, equation in dict.fromkeys(asymptotes):
        step.concept("asymptote")
        step.add(paragraph(f"ef.limits.asymptote.{kind}", equation=tex(equation)))
    return ids


def _variations(study: Study, trace: Trace, ends: dict, values: list[str]) -> dict:
    sign = study.sign
    ref = trace.ref
    points = []
    for i, at in enumerate(sign.points):
        written = shown(at)[0]
        critical = next((k for k, c in enumerate(study.critical) if compare(c.at, at) == 0), None)
        left, right = ends.get((at, "-")), ends.get((at, "+"))
        open_left = left is not None and not contains(study.domain, at)
        open_right = right is not None and not contains(study.domain, at)
        if critical is not None:
            c = study.critical[critical]
            points.append(column(c.name, "zero", ref(values[critical])))
        elif open_left and open_right:
            points.append(column(written, "forbidden", left=ref(left), right=ref(right)))
        elif left is not None or right is not None:
            points.append(column(written, "bound", ref(left if left is not None else right)))
        else:
            points.append(column(written, "forbidden" if i else "plain"))
    stretches = [stretch(s) for s in sign.signs]
    return variation_table("x", "f'(x)", "f(x)", points, stretches)


def _figure(study: Study, values: list[str]) -> dict:
    view = window(study.f, study.domain, [c.at for c in study.critical], [*(c.value for c in study.critical), *study.ends.values()])
    branches = sample_curve(study.f, study.domain, view)
    lines = []
    for (point, side), value in study.ends.items():
        if point in (-oo, oo) and value not in (-oo, oo):
            lines.append({"a": 0, "b": 1, "c": number(value), "role": "asymptote"})
        elif point not in (-oo, oo) and value in (-oo, oo):
            lines.append({"a": 1, "b": 0, "c": number(point), "role": "asymptote"})
    points = []
    for n, (c, value) in enumerate(zip(study.critical, values, strict=True)):
        points.append({"x": number(c.at), "y": number(c.value), "role": "optimum" if c.nature != "none" else "point", "label": f"M_{n + 1}", "value": value})
    return plot("ef.figure", view, "x", "y", curves=[{"branches": branches, "role": "main", "latex": "y = f(x)"}], lines=lines, points=points)


# ---------- the explanation ----------


def _stretches(study: Study) -> list[tuple[Interval, int]]:
    sign = study.sign
    return [(Interval(lo, hi), s) for lo, hi, s in zip(sign.points, sign.points[1:], sign.signs, strict=False) if s is not None]


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    study = _parse(input)
    trace = Trace(PAGE, input, options.get("locale", "fr"))
    trace.intro = [paragraph("ef.intro"), math(rf"f(x) = {to_latex(study.f)}")]
    if study.within:
        trace.intro.append(paragraph("ef.intro.within", interval=tex(interval_latex(study.within))))
    try:
        _solve(study)
    except Unsupported as dead:
        step = trace.step("ef.dead", trace.phase("domain", "ef.phase.domain"))
        step.title = text("ef.step.dead")
        step.add(result(f"fn.unsupported.{dead.reason}", tone="rejected"))
        trace.conclusion = [result("ef.conclusion.dead", tone="rejected")]
        trace.summary = {"status": dead.reason}
        return trace.to_dict()

    domain_phase = trace.phase("domain", "ef.phase.domain")
    domain_step = trace.step("ef.domain", domain_phase)
    domain_step.title = text("ef.step.domain")
    explain_domain(domain_step, study.f, study.domain, study.within is not None)

    derivative_phase = trace.phase("derivative", "ef.phase.derivative")
    derivative = trace.step("ef.derivative", derivative_phase)
    derivative.title = text("ef.step.derivative")
    _explain_derivative(derivative, study)
    trace.questions.append({"id": "derivative", "kind": "ef.derivative", "stepId": derivative.id, "answerType": "expression", "decomposes": False, "prompt": text("ef.q.derivative")})

    zeros = trace.step("ef.zeros", derivative_phase)
    zeros.title = text("ef.step.zeros")
    _explain_zeros(zeros, study)
    if study.critical:
        trace.questions.append({
            "id": "zeros", "kind": "ef.zeros", "stepId": zeros.id, "answerType": "expressions", "decomposes": False, "prompt": text("ef.q.zeros"),
            "options": [{"id": f"x{n + 1}", "latex": f"x_{{{n + 1}}}" if len(study.critical) > 1 else "x"} for n in range(len(study.critical))],
        })

    sign = trace.step("ef.sign", derivative_phase)
    sign.title = text("ef.step.sign")
    _explain_sign(sign, study)

    variations_phase = trace.phase("variations", "ef.phase.variations")
    limits = trace.step("ef.limits", variations_phase)
    limits.title = text("ef.step.limits")
    ends = _explain_limits(limits, study)

    variations = trace.step("ef.variations", variations_phase)
    variations.title = text("ef.step.variations")
    variations.concept("tableau-de-variations")
    values = []
    for c in study.critical:
        values.append(value_of(variations, c.value, "ef_value", f"f({c.name})"))
    variations.add(paragraph("ef.variations.intro"))
    for c, value in zip(study.critical, values, strict=True):
        approx = shown(c.value)[1]
        variations.add(math(rf"f({c.name}) {APPROX if approx else '='} {trace.ref(value)}", [value]))
    variations.add(_variations(study, trace, ends, values))
    pieces = _stretches(study)
    for interval, s in pieces:
        variations.add(paragraph("ef.variations.up" if s > 0 else "ef.variations.down", interval=tex(interval_latex(interval))))
    trace.questions.append({
        "id": "variations", "kind": "ef.variations", "stepId": variations.id, "answerType": "choices", "decomposes": False, "prompt": text("ef.q.variations"),
        "options": [{"id": f"i{n}", "latex": interval_latex(interval)} for n, (interval, _) in enumerate(pieces)],
    })

    extrema = trace.step("ef.extrema", variations_phase)
    extrema.title = text("ef.step.extrema")
    extrema.concept("extremum-local", "extremum-global")
    extrema.add(paragraph("ef.extrema.rule"))
    found = 0
    for c, value in zip(study.critical, values, strict=True):
        if c.nature == "none":
            extrema.add(paragraph("ef.extrema.none_at", at=tex(f"x = {c.name}")))
            continue
        found += 1
        extrema.add(paragraph(f"ef.extrema.{c.nature}.{c.scope}", at=tex(f"x = {c.name}"), value=val(value)))
        trace.conclusion.append(result(f"ef.conclusion.{c.nature}.{c.scope}", at=tex(f"x = {c.name}"), value=val(value)))
    if not found:
        extrema.add(paragraph("ef.extrema.none"))
        trace.conclusion.append(result("ef.conclusion.none"))
    if study.within:
        extrema.add(callout("remark", "ef.extrema.ends"))

    drawing = trace.step("ef.drawing", variations_phase)
    drawing.title = text("ef.step.drawing")
    drawing.add(paragraph("ef.drawing.intro"), _figure(study, values))

    if study.critical:
        n = _asked(study)
        trace.questions.append({
            "id": "nature", "kind": "ef.nature", "stepId": extrema.id, "answerType": "choice", "decomposes": False,
            "prompt": text("ef.q.nature", at=tex(f"x = {study.critical[n].name}")),
            "options": [{"id": kind, "key": f"ef.choice.{kind}"} for kind in ("min", "max", "none")],
        })
    trace.summary = {
        "status": "ok",
        "domain": domain_latex(study.domain),
        "derivative": srepr(study.derivative),
        "critical": [{"x": srepr(c.at), "value": srepr(c.value), "nature": c.nature, "scope": c.scope} for c in study.critical],
    }
    return trace.to_dict()


def _asked(study: Study) -> int:
    """The critical point the last checkpoint asks about: the last one, where the trap often is."""
    return next((n for n, c in enumerate(study.critical) if c.nature == "none"), 0)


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
    """`correct`, or `valid-alternative` for a decimal close to a number with no simple writing."""
    if expand(given - expected) == 0 or (given - expected).equals(0) is True:
        return "correct"
    if (expected.has(CRootOf) or not expected.is_rational) and given.is_rational and abs(number(given) - number(expected)) <= 0.005:
        return "valid-alternative"
    return None


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    study = _parse(context)
    _solve(study)
    if kind == "ef.derivative":
        given = parse_expression(str(answer.get("value", "")), names={"x": X}, field="value")
        if not derivation.same(given, study.derivative, X):
            return _verdict("incorrect", "ef.check.derivative")
        return _verdict("correct")

    if kind == "ef.zeros":
        values = answer.get("values", {}) or {}
        left = list(study.critical)
        wrong, close = [], False
        for n in range(len(study.critical)):
            key = f"x{n + 1}"
            given = parse_expression(str(values.get(key, "")), names={"x": X}, field=f"values.{key}")
            found = next(((c, verdict) for c in left if (verdict := _same_number(given, c.at))), None)
            if found:
                left.remove(found[0])
                close |= found[1] != "correct"
            else:
                wrong.append(key)
        if wrong:
            return _verdict("incorrect", "ef.check.zeros", wrong)
        return _verdict("valid-alternative", "ef.check.rounded") if close else _verdict("correct")

    if kind == "ef.variations":
        selected = set(answer.get("selected", []))
        expected = {f"i{n}" for n, (_, s) in enumerate(_stretches(study)) if s > 0}
        if selected == expected:
            return _verdict("correct")
        complement = {f"i{n}" for n, (_, s) in enumerate(_stretches(study)) if s < 0}
        return _verdict("incorrect", "ef.check.variations.reversed" if selected == complement else "ef.check.variations", sorted(selected ^ expected))

    if kind == "ef.nature":
        c = study.critical[_asked(study)]
        if answer.get("choice") == c.nature:
            return _verdict("correct")
        return _verdict("incorrect", "ef.check.nature.none" if c.nature == "none" else "ef.check.nature")

    raise ValueError(f"unknown question kind: {kind}")


# ---------- new exercises ----------


def _written(expr: Expr) -> str:
    return str(expr).replace("**", "^").replace("log", "ln")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: a quadratic; 2: a cubic or `x + k/x`; 3: a product with an exponential, a
    logarithm, or a rational function."""
    rng = random.Random(f"{PAGE}-{level}-{seed}")
    x = Symbol("x")
    nonzero = lambda limit_: rng.choice([n for n in range(-limit_, limit_ + 1) if n])
    if level == 1:
        a = rng.choice([1, -1, 2, -2, 3])
        top = rng.randint(-4, 4)
        text_ = _written(expand(a * (x - top) ** 2 + rng.randint(-6, 6)))
    elif level == 2 and rng.random() < 0.3:
        k = rng.randint(2, 6)
        return {"f": f"x + {k * k}/x", "from": "", "to": ""}
    elif level == 2:
        r, s_ = sorted(rng.sample(range(-3, 5), 2))
        if (r + s_) % 2:
            s_ += 1
        a = rng.choice([1, -1, 2])
        # f'(x) = 3a (x - r)(x - s)
        text_ = _written(expand(a * (x**3 - Rational(3, 2) * (r + s_) * x**2 + 3 * r * s_ * x) + rng.randint(-4, 6)))
    else:
        shape = rng.choice(["exp", "ln", "rational"])
        if shape == "exp":
            text_ = f"({_written(x + nonzero(4))})*exp({rng.choice(['x', '-x'])})"
        elif shape == "ln":
            text_ = f"{rng.choice([1, 2, 3])}*x - {rng.choice([2, 4, 6])}*ln(x)"
        else:
            pole, gap = nonzero(3), rng.randint(1, 3)
            numerator = expand((x - pole) ** 2 + gap**2)
            text_ = f"({_written(numerator)})/({_written(x - pole)})"
    return {"f": text_, "from": "", "to": ""}

