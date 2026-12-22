"""Moyenne d'échantillon (SPEC §12.4): the law of the sample mean through the TLC and the loi des grands nombres.

`X̄ ≈ N(m ; σ²/n)` for `n > 30`; a probability on `X̄` is centred and reduced with `σ/√n` and read with `Φ`
(the normal helpers of `methods/probabilites.py`). The illustration of the loi des grands nombres is exact:
a table of `σ/√n` and two densities, never a simulation. The solver returns data only.
"""

from __future__ import annotations

import math as _math
import random

from sympy import Expr, Integer, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import probabilites as pb
from ...methods import serie as series
from ...methods.decimales import Decimals, grade
from ...methods.kept import plain as _plain
from ...parsing import parse_number
from ...trace.figures import cell, plot, table
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "moyenne-echantillon"
LARGE = 30
SAME = {"lt": "le", "gt": "ge"}
CURVE_POINTS = 120
SIZES = (10, 100, 1000, 10000)
NAME = r"\overline{X}"


class Problem:
    def __init__(self, input: dict):
        self.m = parse_number(str(input.get("m") or ""), field="m")
        self.kind = str(input.get("kind") or "sigma")
        if self.kind not in ("sigma", "var"):
            raise InvalidInput("me.error.kind", field="kind")
        spread = parse_number(str(input.get("s") or ""), field="s")
        if spread <= 0:
            raise InvalidInput("me.error.spread", field="s")
        self.spread = spread
        n = parse_number(str(input.get("n") or ""), field="n")
        if n != int(n) or n < 2 or n > 10**7:
            raise InvalidInput("me.error.n", field="n")
        self.n = int(n)
        self.event = pb.parse_event(input.get("event"))
        if self.event is not None and self.event.op in SAME:
            self.event = pb.Event(SAME[self.event.op], self.event.a)

    @property
    def sigma(self) -> Expr:
        return self.spread if self.kind == "sigma" else sqrt(self.spread)

    @property
    def variance(self) -> Expr:
        return self.spread**2 if self.kind == "sigma" else self.spread

    @property
    def se(self) -> Expr:
        return self.sigma / sqrt(self.n)

    @property
    def large(self) -> bool:
        return self.n > LARGE

    def z(self, x: Expr) -> Expr:
        return (x - self.m) / self.se

    def probability(self, event: pb.Event) -> Expr:
        if event.op == "eq":
            return Integer(0)
        if event.op == "le":
            return pb.normal_cdf(self.z(event.a))
        if event.op == "ge":
            return 1 - pb.normal_cdf(self.z(event.a))
        assert event.b is not None
        return pb.normal_cdf(self.z(event.b)) - pb.normal_cdf(self.z(event.a))


def _echo(input: dict) -> dict:
    keys = ("m", "kind", "s", "n")
    return {**{key: str(input.get(key) or "") for key in keys}, "event": pb.echo_event(input.get("event"))}


def _event_latex(event: pb.Event, dec: Decimals) -> str:
    return event.latex(dec).replace("X", NAME)


def _event_name(event: pb.Event, dec: Decimals) -> str:
    return f"P({_event_latex(event, dec)})"


# ---------- the drawing ----------


def _density(m: float, s: float, x: float) -> float:
    return _math.exp(-((x - m) ** 2) / (2 * s * s)) / (s * _math.sqrt(2 * _math.pi))


def _curve(m: float, s: float, lo: float, hi: float, role: str, latex: str) -> dict:
    points = [(lo + (hi - lo) * i / (CURVE_POINTS - 1), 0.0) for i in range(CURVE_POINTS)]
    return {"branches": [[(x, _density(m, s, x)) for x, _ in points]], "role": role, "latex": latex}


def _drawing(problem: Problem, shade: tuple[float, float] | None, *, wide: bool = False) -> dict:
    m, s = float(problem.m), float(problem.se)
    lo, hi = m - 4 * s, m + 4 * s
    curves = [_curve(m, s, lo, hi, "main", rf"n = {problem.n}")]
    top = _density(m, s, m)
    if wide:
        s4 = s / 2
        curves.append(_curve(m, s4, lo, hi, "secondary", rf"n = {4 * problem.n}"))
        top = _density(m, s4, m)
    region = None
    if shade is not None:
        left, right = max(shade[0], lo), min(shade[1], hi)
        if left < right:
            xs = [left + (right - left) * i / (CURVE_POINTS - 1) for i in range(CURVE_POINTS)]
            region = [(left, 0.0), *[(x, _density(m, s, x)) for x in xs], (right, 0.0)]
    title = "me.chart.compare" if wide else "me.chart.density"
    return plot(title, {"x": (lo, hi), "y": (-0.08 * top, 1.2 * top)}, "x", "f(x)", curves=curves, region=region)


# ---------- the explanation ----------


def _sigma_step(trace: Trace, problem: Problem, dec: Decimals):
    step = trace.step("me.sigma", "model")
    step.title = text("me.step.sigma")
    step.concept("loi-normale")
    step.add(paragraph("me.sigma.intro", var=tex(dec.exact(problem.spread))))
    sigma_id = dec.value(step, problem.sigma, "std", rf"\sigma = \sqrt{{{dec.exact(problem.spread)}}} {dec.tail(problem.sigma, True)}", final=True, concepts=("loi-normale",))
    step.add(math(rf"\sigma {dec.shown(trace, sigma_id)}", [sigma_id]))
    return step


def _condition_step(trace: Trace, problem: Problem) -> None:
    step = trace.step("me.condition", "model")
    step.title = text("me.step.condition")
    step.concept("theoreme-limite-central", "moyenne-empirique")
    step.add(paragraph("me.condition.intro"), math(rf"n = {problem.n} \quad {'>' if problem.large else r'\le'} \quad 30"))
    step.add(paragraph("me.condition.ok" if problem.large else "me.condition.small", n=plain(problem.n)))
    if not problem.large:
        step.add(callout("warning", "me.condition.warning"))


def _law_step(trace: Trace, problem: Problem, dec: Decimals):
    step = trace.step("me.law", "model")
    step.title = text("me.step.law")
    step.concept("theoreme-limite-central", "ecart-type-moyenne")
    n = problem.n
    step.add(paragraph("me.law.intro"), math(rf"E({NAME}) = m \qquad V({NAME}) = \frac{{\sigma^2}}{{n}} \qquad \sigma({NAME}) = \frac{{\sigma}}{{\sqrt{{n}}}}"))
    variance = problem.variance / n
    var_id = dec.value(step, variance, "variance", rf"V({NAME}) = \frac{{\sigma^2}}{{n}} = \frac{{{dec.exact(problem.variance)}}}{{{n}}} {dec.tail(variance)}", concepts=("ecart-type-moyenne",))
    step.add(math(rf"V({NAME}) {dec.shown(trace, var_id)}", [var_id]))
    se = problem.se
    se_id = dec.value(step, se, "std", rf"\frac{{\sigma}}{{\sqrt{{n}}}} = \frac{{{dec.exact(problem.sigma)}}}{{\sqrt{{{n}}}}} {dec.tail(se)}", concepts=("ecart-type-moyenne",))
    step.add(math(rf"\sigma({NAME}) {dec.shown(trace, se_id)}", [se_id]))
    step.add(paragraph("me.law.result", law=tex(rf"{NAME} \approx \mathcal{{N}}\left({dec.exact(problem.m)}\,;\,{dec.exact(variance)}\right)")))
    return step, se_id


def _event_steps(trace: Trace, problem: Problem, dec: Decimals, event: pb.Event, se_id: str):
    trace.phase("event", "me.phase.event")
    name = _event_name(event, dec)
    if event.op == "eq":
        step = trace.step("me.event", "event")
        step.title = text("me.step.event")
        step.add(callout("remark", "me.event.point"))
        prob_id = dec.value(step, Integer(0), "pb_event", rf"{name} = 0")
        step.add(math(f"{name} {dec.shown(trace, prob_id)}", [prob_id]))
        return step, step, prob_id, Integer(0)
    bounds = [event.a] if event.op in ("le", "ge") else [event.a, event.b]
    reduce_step = trace.step("me.reduce", "event")
    reduce_step.title = text("me.step.reduce")
    reduce_step.concept("centrer-reduire", "loi-normale-centree-reduite")
    reduce_step.add(paragraph("me.reduce.intro"), math(rf"Z = \frac{{{NAME} - m}}{{\sigma / \sqrt{{n}}}} \approx \mathcal{{N}}(0\,;\,1)"))
    zs = []
    for i, x in enumerate(bounds):
        z = problem.z(x)
        derivation = rf"z = \frac{{{dec.exact(x)} - {pb.number(dec, problem.m)}}}{{{dec.exact(problem.se)}}} {dec.tail(z, True)}"
        z_id = dec.value(reduce_step, z, "pb_z", derivation, final=True, concepts=("centrer-reduire",))
        index = f"_{i + 1}" if len(bounds) > 1 else ""
        reduce_step.add(math(rf"{NAME}{index} = {dec.exact(x)} \quad\Rightarrow\quad z{index} {dec.shown(trace, z_id)}", [z_id]))
        zs.append((z_id, z))
    reduce_step.add(callout("tip", "me.reduce.table"))
    phi_step = trace.step("me.phi", "event")
    phi_step.title = text("me.step.phi")
    phi_step.concept("loi-normale-centree-reduite")
    phi_step.add(paragraph("me.phi.intro"), math(r"\Phi(z) = P(Z \le z) \qquad \Phi(-z) = 1 - \Phi(z)"))
    phis = []
    for _, z in zs:
        phi_id, phi = pb.phi_value(trace, dec, phi_step, z)
        phi_step.add(math(rf"\Phi\left({dec.rounded(z, True)[0]}\right) {dec.shown(trace, phi_id)}", [phi_id]))
        phis.append((phi_id, phi))
        if z < 0:
            phi_step.add(callout("remark", "me.phi.negative"))
    step = trace.step("me.event", "event")
    step.title = text("me.step.event")
    step.concept("evenement", "theoreme-limite-central")
    step.add(paragraph("me.event.intro", event=tex(_event_latex(event, dec))))
    if event.op == "le":
        value, derivation = phis[0][1], rf"{name} \approx \Phi(z) = {trace.ref(phis[0][0])} {dec.tail(phis[0][1])}"
    elif event.op == "ge":
        value = 1 - phis[0][1]
        derivation = rf"{name} \approx 1 - \Phi(z) = 1 - {trace.ref(phis[0][0])} {dec.tail(value)}"
    else:
        value = phis[1][1] - phis[0][1]
        derivation = rf"{name} \approx \Phi(z_2) - \Phi(z_1) = {trace.ref(phis[1][0])} - {trace.ref(phis[0][0])} {dec.tail(value)}"
    prob_id = dec.value(step, value, "pb_event", derivation, concepts=("evenement",))
    step.add(math(f"{name} {dec.shown(trace, prob_id)}", [prob_id]))
    tabled = _tabled_probability(problem, event)
    if tabled != value and any(pb.table_z(z) != z for _, z in zs):
        table_id = dec.value(step, tabled, "pb_event", rf"{name} {dec.tail(tabled)}")
        step.add(callout("remark", "me.table.note", table=val(table_id)))
    shade = (float(event.a) if event.op != "le" else -_math.inf, float(event.b) if event.op == "between" and event.b is not None else float(event.a) if event.op == "le" else _math.inf)
    step.add(_drawing(problem, shade))
    return reduce_step, step, prob_id, value


def _tabled_probability(problem: Problem, event: pb.Event) -> Expr:
    """The probability computed from `z` written at two decimals, as with the table."""
    xs = [event.a] if event.op in ("le", "ge") else [event.a, event.b]
    values = [pb.normal_cdf(pb.table_z(problem.z(x))) for x in xs]
    return values[0] if event.op == "le" else 1 - values[0] if event.op == "ge" else values[1] - values[0]


def _lgn_step(trace: Trace, problem: Problem, dec: Decimals) -> None:
    trace.phase("lgn", "me.phase.lgn")
    step = trace.step("me.lgn", "lgn")
    step.title = text("me.step.lgn")
    step.concept("loi-grands-nombres", "ecart-type-moyenne")
    step.add(paragraph("me.lgn.intro"))
    rows = []
    for size in SIZES:
        se = problem.sigma / sqrt(size)
        se_id = dec.value(step, se, "std", rf"\frac{{\sigma}}{{\sqrt{{{size}}}}} = \frac{{{dec.exact(problem.sigma)}}}{{\sqrt{{{size}}}}} {dec.tail(se)}", concepts=("ecart-type-moyenne",))
        rows.append([cell(str(size)), cell(trace.ref(se_id))])
    step.add(table([cell("n"), cell(r"\sigma / \sqrt{n}")], rows))
    step.add(paragraph("me.lgn.reading"), _drawing(problem, None, wide=True), callout("remark", "me.lgn.tlc"))


def _statement(problem: Problem, dec: Decimals) -> str:
    """What is given and what is asked, as one line (the statement of a practice exercise)."""
    spread = r"\sigma" if problem.kind == "sigma" else r"\sigma^2"
    given = rf"m = {dec.exact(problem.m)} \quad {spread} = {dec.exact(problem.spread)} \quad n = {problem.n}"
    return rf"{given} \qquad {_event_name(problem.event, dec)}" if problem.event is not None else given


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = Problem(input)
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input), options.get("locale", "fr"))
    trace.intro = [math(_statement(problem, dec))]
    trace.phase("model", "me.phase.model")
    if problem.kind == "var":
        _sigma_step(trace, problem, dec)
    _condition_step(trace, problem)
    law_step, se_id = _law_step(trace, problem, dec)
    trace.summary = {"se": _plain(problem.se), "large": problem.large}
    questions = [{"id": "se", "kind": "me.se", "stepId": law_step.id, "answerType": "number", "prompt": text("me.q.se"), "decomposes": False}]
    prob_id = None
    event = problem.event
    if event is not None:
        reduce_step, event_step, prob_id, value = _event_steps(trace, problem, dec, event, se_id)
        trace.summary["event"] = _plain(value)
        if event.op != "eq":
            trace.summary["z"] = _plain(problem.z(event.a))
            questions.append({"id": "z", "kind": "me.z", "stepId": reduce_step.id, "answerType": "number", "prompt": text("me.q.z", x=plain(dec.exact(event.a).replace("{,}", ","))), "decomposes": False})
        questions.append({"id": "probability", "kind": "me.probability", "stepId": event_step.id, "answerType": "number", "prompt": text("me.q.probability"), "decomposes": False})
    _lgn_step(trace, problem, dec)
    if event is not None and prob_id is not None:
        trace.conclusion = [result("me.conclusion.event", event=tex(_event_latex(event, dec)), p=val(prob_id), se=val(se_id))]
    else:
        trace.conclusion = [result("me.conclusion.law", se=val(se_id))]
    if not problem.large:
        trace.conclusion.append(callout("warning", "me.conclusion.small"))
    trace.questions = questions
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = Problem(context)
    name = kind.removeprefix("me.")
    if name == "se":
        return pb.check_probability(answer, problem.se, note="me.check.se", traps=[(problem.sigma, "me.check.se.sigma"), (problem.variance / problem.n, "me.check.se.variance")])
    event = problem.event
    if event is None:
        raise InvalidInput("me.check.unknown", field="kind")
    if name == "z":
        z = problem.z(event.a)
        return series.check_number(answer, z, note="me.check.z", traps=[((event.a - problem.m) / problem.sigma, "me.check.z.population")])
    if name == "probability":
        value = problem.probability(event)
        traps = [(1 - value, "me.check.probability.complement")]
        out = pb.check_probability(answer, value, note="me.check.probability", traps=traps)
        if out["verdict"] == "incorrect":
            dec = Decimals()
            if grade(dec, {"value": answer.get("value", "")}, {"value": _tabled_probability(problem, event)}, final=False, field="value")[0] != "incorrect":
                return {"verdict": "valid-alternative", "noteKey": "me.check.table", "params": {}}
        return out
    raise InvalidInput("me.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 4421 + level)
    m = rng.choice([5, 20, 40, 75, 100, 250])
    sizes = [36, 49, 64, 100, 144, 400] if level < 3 else [40, 50, 60, 75, 120]
    n = rng.choice(sizes)
    sigma = rng.choice([2, 3, 4, 5, 6, 12])
    kind = "sigma" if level < 3 else rng.choice(["sigma", "var"])
    s = sigma if kind == "sigma" else sigma * sigma
    se = sigma / _math.sqrt(n)
    step = max(se, 0.01)
    digits = 2 if step >= 0.1 else 3

    def at(k: float) -> str:
        return str(round(m + k * step, digits)).replace(".", ",")

    if level == 1:
        event = {"op": rng.choice(["le", "ge"]), "a": at(rng.choice([-2, -1, 1, 2])), "b": ""}
    else:
        event = {"op": "between", "a": at(rng.choice([-2, -1])), "b": at(rng.choice([1, 2]))}
    return {"m": str(m), "kind": kind, "s": str(s), "n": str(n), "event": event}
