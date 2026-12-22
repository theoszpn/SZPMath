"""Lois continues (SPEC §12.4): uniforme, exponentielle, normale.

A probability is `F(b) - F(a)`; the normal law is centred and reduced and `Phi` is read by software (exact `erf`),
the table reading being accepted in practice. The inverse reading finds `x` from `P(X <= x) = p`.
The solver returns data only.
"""

from __future__ import annotations

import math as _math
import random

from sympy import Expr, Integer, Rational, exp, log, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import probabilites as pb
from ...methods import serie as series
from ...methods.decimales import Decimals, grade
from ...methods.kept import plain as _plain
from ...methods.quantiles import NormalQuantile
from ...parsing import parse_number
from ...trace.figures import plot
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "lois-continues"
LAWS = ("uniforme", "exponentielle", "normale")
CURVE_POINTS = 120
# `lt` and `gt` are the same events as `le` and `ge` for a continuous variable
CONCEPT = {"uniforme": "loi-uniforme", "exponentielle": "loi-exponentielle", "normale": "loi-normale"}
SAME = {"lt": "le", "gt": "ge"}


class Problem:
    def __init__(self, input: dict):
        self.law = str(input.get("law") or "normale")
        if self.law not in LAWS:
            raise InvalidInput("lc.error.law", field="law")
        self.a = self.b = self.lam = self.m = self.var = Rational(0)
        if self.law == "uniforme":
            self.a, self.b = parse_number(str(input.get("a") or ""), field="a"), parse_number(str(input.get("b") or ""), field="b")
            if self.b <= self.a:
                raise InvalidInput("lc.error.bounds", field="b")
        elif self.law == "exponentielle":
            self.lam = parse_number(str(input.get("lam") or ""), field="lam")
            if self.lam <= 0:
                raise InvalidInput("lc.error.lambda", field="lam")
        else:
            self.m = parse_number(str(input.get("m") or ""), field="m")
            self.var = parse_number(str(input.get("var") or ""), field="var")
            if self.var <= 0:
                raise InvalidInput("lc.error.variance", field="var")
        self.mode = str(input.get("mode") or "event")
        if self.mode not in ("event", "inverse"):
            raise InvalidInput("lc.error.mode", field="mode")
        self.event: pb.Event | None = None
        self.p: Rational | None = None
        if self.mode == "event":
            self.event = pb.parse_event(input.get("event"))
        else:
            raw = input.get("event") if isinstance(input.get("event"), dict) else {}
            self.op = str(raw.get("op") or "le")
            if self.op not in ("le", "lt", "ge", "gt"):
                raise InvalidInput("lc.error.inverse_op", field="event.op")
            self.op = SAME.get(self.op, self.op)
            self.p = parse_number(str(input.get("p") or ""), field="p")
            if not 0 < self.p < 1:
                raise InvalidInput("lc.error.p", field="p")
        if self.event is not None and self.event.op in SAME:
            self.event = pb.Event(SAME[self.event.op], self.event.a)

    @property
    def sigma(self) -> Expr:
        return sqrt(self.var)

    def cdf(self, x: Expr) -> Expr:
        if self.law == "uniforme":
            return Integer(0) if x <= self.a else Integer(1) if x >= self.b else (x - self.a) / (self.b - self.a)
        if self.law == "exponentielle":
            return Integer(0) if x <= 0 else 1 - exp(-self.lam * x)
        return pb.normal_cdf((x - self.m) / self.sigma)

    def probability(self, event: pb.Event) -> Expr:
        if event.op == "eq":
            return Integer(0)
        if event.op == "le":
            return self.cdf(event.a)
        if event.op == "ge":
            return 1 - self.cdf(event.a)
        assert event.b is not None
        return self.cdf(event.b) - self.cdf(event.a)

    def quantile(self, p: Expr, op: str) -> Expr:
        """`x` with `P(X <= x) = p` (or `P(X >= x) = p`)."""
        below = p if op == "le" else 1 - p
        if self.law == "uniforme":
            return self.a + below * (self.b - self.a)
        if self.law == "exponentielle":
            return -log(1 - below) / self.lam
        return self.m + self.sigma * NormalQuantile(below)

    def moments(self) -> tuple[Expr, Expr]:
        if self.law == "uniforme":
            return (self.a + self.b) / 2, (self.b - self.a) ** 2 / 12
        if self.law == "exponentielle":
            return 1 / self.lam, 1 / self.lam**2
        return self.m, self.var


def _echo(input: dict) -> dict:
    keys = ("law", "a", "b", "lam", "m", "var", "mode", "p", "situation")
    return {**{key: str(input.get(key) or "") for key in keys}, "event": pb.echo_event(input.get("event"))}


# ---------- the drawing ----------


def _density(problem: Problem, x: float, side: int = 0) -> float:
    eps = side * 1e-9
    x += eps
    if problem.law == "uniforme":
        a, b = float(problem.a), float(problem.b)
        return 1 / (b - a) if a <= x <= b else 0.0
    if problem.law == "exponentielle":
        lam = float(problem.lam)
        return lam * _math.exp(-lam * x) if x >= 0 else 0.0
    m, s = float(problem.m), float(problem.sigma)
    return _math.exp(-((x - m) ** 2) / (2 * s * s)) / (s * _math.sqrt(2 * _math.pi))


def _window(problem: Problem) -> tuple[float, float, float]:
    if problem.law == "uniforme":
        a, b = float(problem.a), float(problem.b)
        top = 1 / (b - a)
        return a - (b - a) / 4, b + (b - a) / 4, top
    if problem.law == "exponentielle":
        lam = float(problem.lam)
        return -0.5 / lam, 5 / lam, lam
    m, s = float(problem.m), float(problem.sigma)
    return m - 4 * s, m + 4 * s, 1 / (s * _math.sqrt(2 * _math.pi))


def _profile(problem: Problem, lo: float, hi: float) -> list[tuple[float, float]]:
    """Points of the density between `lo` and `hi`, with the jumps of a uniform or exponential density."""
    jumps = [float(problem.a), float(problem.b)] if problem.law == "uniforme" else [0.0] if problem.law == "exponentielle" else []
    xs = sorted({lo + (hi - lo) * i / (CURVE_POINTS - 1) for i in range(CURVE_POINTS)} | {j for j in jumps if lo < j < hi})
    points: list[tuple[float, float]] = []
    for x in xs:
        if x in jumps:
            points += [(x, _density(problem, x, -1)), (x, _density(problem, x, 1))]
        else:
            points.append((x, _density(problem, x)))
    return points


def _drawing(problem: Problem, shade: tuple[float, float] | None, marker: tuple[float, str] | None = None) -> dict:
    lo, hi, top = _window(problem)
    curve = {"branches": [_profile(problem, lo, hi)], "role": "main", "latex": "f(x)"}
    region = None
    if shade is not None:
        left, right = max(shade[0], lo), min(shade[1], hi)
        if left < right:
            region = [(left, 0.0), *_profile(problem, left, right), (right, 0.0)]
    points = [] if marker is None else [{"x": marker[0], "y": 0.0, "role": "optimum", "label": marker[1]}]
    return plot("lc.chart.density", {"x": (lo, hi), "y": (-0.08 * top, 1.2 * top)}, "x", "f(x)", curves=[curve], region=region, points=points)


# ---------- the explanation ----------


def _notation(problem: Problem, dec: Decimals) -> str:
    return {"uniforme": rf"\mathcal{{U}}([{dec.exact(problem.a)}\,;\,{dec.exact(problem.b)}])", "exponentielle": rf"\mathcal{{E}}({dec.exact(problem.lam)})",
            "normale": rf"\mathcal{{N}}({dec.exact(problem.m)}\,;\,{dec.exact(problem.var)})"}[problem.law]


def _statement(problem: Problem, dec: Decimals) -> str:
    """What is given and what is asked, as one line (the statement of a practice exercise)."""
    asked = ""
    if problem.mode == "event" and problem.event is not None:
        asked = problem.event.probability_latex(dec)
    elif problem.mode == "inverse" and problem.p is not None:
        asked = rf"P(X {r'\le' if problem.op == 'le' else r'\ge'} x) = {dec.exact(problem.p)}"
    return rf"X \sim {_notation(problem, dec)} \qquad {asked}" if asked else rf"X \sim {_notation(problem, dec)}"


def _law_step(trace: Trace, problem: Problem, dec: Decimals) -> None:
    trace.phase("law", "lc.phase.law")
    step = trace.step("lc.law", "law")
    step.title = text("lc.step.law")
    step.concept(CONCEPT[problem.law], "densite")
    law = problem.law
    notation = _notation(problem, dec)
    step.add(paragraph(f"lc.lawtext.{law}", law=tex(rf"X \sim {notation}")))
    density = {"uniforme": r"f(x) = \begin{cases} \dfrac{1}{b - a} & a \le x \le b \\ 0 & x \notin [a\,;\,b] \end{cases}", "exponentielle": r"f(x) = \begin{cases} \lambda e^{-\lambda x} & x \ge 0 \\ 0 & x < 0 \end{cases}",
               "normale": r"f(x) = \frac{1}{\sigma\sqrt{2\pi}} \, e^{-\frac{(x - m)^2}{2\sigma^2}}"}[law]
    step.add(math(density))
    if law == "uniforme":
        step.add(math(rf"f(x) = \frac{{1}}{{{dec.exact(problem.b)} - {pb.number(dec, problem.a)}}} = {dec.exact(1 / (problem.b - problem.a))}"))
    if law == "exponentielle":
        step.add(callout("remark", "lc.exp.memoryless", property=tex(r"P(X > s + t \mid X > s) = P(X > t)")))
    if law == "normale":
        step.add(callout("remark", "lc.normal.symmetry"))


def _cdf_step(trace: Trace, problem: Problem, dec: Decimals) -> None:
    """F(x) by integrating the density (uniform and exponential: closed forms)."""
    step = trace.step("lc.cdf", "law")
    step.title = text("lc.step.cdf")
    step.concept("fonction-de-repartition")
    step.add(paragraph("lc.cdf.intro"), math(r"F(x) = P(X \le x) = \int_{-\infty}^{x} f(t)\,dt"))
    if problem.law == "uniforme":
        step.add(math(r"F(x) = \int_a^x \frac{1}{b - a}\,dt = \frac{x - a}{b - a} \quad (a \le x \le b)"),
                 math(rf"F(x) = \frac{{x - {pb.number(dec, problem.a)}}}{{{dec.exact(problem.b - problem.a)}}} \quad \left(x \in [{dec.exact(problem.a)}\,;\,{dec.exact(problem.b)}]\right)"),
                 callout("remark", "lc.uniform.outside"))
    else:
        step.add(math(r"F(x) = \int_0^x \lambda e^{-\lambda t}\,dt = \left[-e^{-\lambda t}\right]_0^x = 1 - e^{-\lambda x} \quad (x \ge 0)"),
                 math(rf"F(x) = 1 - e^{{-{dec.exact(problem.lam)} x}} \qquad P(X > x) = e^{{-{dec.exact(problem.lam)} x}}"))


def _moments_step(trace: Trace, problem: Problem, dec: Decimals) -> tuple[str, str, str]:
    trace.phase("moments", "lc.phase.moments")
    step = trace.step("lc.moments", "moments")
    step.title = text("lc.step.moments")
    step.concept("esperance", "variance-loi")
    mean, variance = problem.moments()
    sigma = sqrt(variance)
    law = problem.law
    forms = {"uniforme": (r"E(X) = \frac{a + b}{2}", r"V(X) = \frac{(b - a)^2}{12}"), "exponentielle": (r"E(X) = \frac{1}{\lambda}", r"V(X) = \frac{1}{\lambda^2}"),
             "normale": (r"E(X) = m", r"V(X) = \sigma^2")}[law]
    inserted = {"uniforme": (rf"\frac{{{dec.exact(problem.a)} + {pb.number(dec, problem.b)}}}{{2}}", rf"\frac{{({dec.exact(problem.b - problem.a)})^2}}{{12}}"),
                "exponentielle": (rf"\frac{{1}}{{{dec.exact(problem.lam)}}}", rf"\frac{{1}}{{{dec.exact(problem.lam)}^2}}"),
                "normale": (dec.exact(problem.m), dec.exact(problem.var))}[law]
    step.add(paragraph(f"lc.moments.{law}"))
    mean_id = dec.value(step, mean, "mean", rf"{forms[0]} = {inserted[0]} {dec.tail(mean, True)}", final=True, concepts=("esperance",))
    step.add(math(f"E(X) {dec.shown(trace, mean_id)}", [mean_id]))
    var_id = dec.value(step, variance, "variance", rf"{forms[1]} = {inserted[1]} {dec.tail(variance, True)}", final=True, concepts=("variance-loi",))
    step.add(math(f"V(X) {dec.shown(trace, var_id)}", [var_id]))
    std_id = dec.value(step, sigma, "std", rf"\sigma(X) = \sqrt{{V(X)}} = \sqrt{{{dec.exact(variance)}}} {dec.tail(sigma, True)}", final=True, concepts=("ecart-type-loi",))
    step.add(math(rf"\sigma(X) {dec.shown(trace, std_id)}", [std_id]))
    return mean_id, var_id, std_id


def _sigma_step(trace: Trace, problem: Problem, dec: Decimals):
    step = trace.step("lc.sigma", "law")
    step.title = text("lc.step.sigma")
    step.concept("loi-normale")
    sigma = problem.sigma
    derivation = rf"\sigma = \sqrt{{{dec.exact(problem.var)}}} {dec.tail(sigma, True)}"
    step.add(paragraph("lc.sigma.intro", var=tex(dec.exact(problem.var)), m=tex(dec.exact(problem.m))))
    sigma_id = dec.value(step, sigma, "std", derivation, final=True, concepts=("loi-normale",))
    step.add(math(rf"\sigma {dec.shown(trace, sigma_id)}", [sigma_id]))
    return step, sigma_id


def _normal_event(trace: Trace, problem: Problem, dec: Decimals, event: pb.Event) -> tuple[str, Expr, object, object, dict]:
    bounds = [event.a] if event.op in ("le", "ge") else [event.a, event.b]
    reduce_step = trace.step("lc.reduce", "event")
    reduce_step.title = text("lc.step.reduce")
    reduce_step.concept("centrer-reduire", "loi-normale-centree-reduite")
    reduce_step.add(paragraph("lc.reduce.intro"), math(r"Z = \frac{X - m}{\sigma} \sim \mathcal{N}(0\,;\,1)"))
    zs = []
    for i, x in enumerate(bounds):
        z_id, z = pb.reduce_value(trace, dec, reduce_step, x, problem.m, problem.sigma)
        # Each bound is named with its own value, so that the two results of an interval are not confused.
        index = f"_{i + 1}" if len(bounds) > 1 else ""
        reduce_step.add(math(rf"x{index} = {dec.exact(x)} \quad\Rightarrow\quad z{index} {dec.shown(trace, z_id)}", [z_id]))
        zs.append((z_id, z))
    reduce_step.add(callout("tip", "lc.reduce.table"))
    phi_step = trace.step("lc.phi", "event")
    phi_step.title = text("lc.step.phi")
    phi_step.concept("loi-normale-centree-reduite")
    phi_step.add(paragraph("lc.phi.intro"), math(r"\Phi(z) = P(Z \le z) \qquad \Phi(-z) = 1 - \Phi(z)"))
    phis = []
    for z_id, z in zs:
        phi_id, phi = pb.phi_value(trace, dec, phi_step, z)
        phi_step.add(math(rf"\Phi\left({dec.rounded(z, True)[0]}\right) {dec.shown(trace, phi_id)}", [phi_id]))
        phis.append((phi_id, phi))
        if z < 0:
            phi_step.add(callout("remark", "lc.phi.negative"))
    event_step = trace.step("lc.event", "event")
    event_step.title = text("lc.step.event")
    event_step.concept("evenement", "fonction-de-repartition")
    name = event.probability_latex(dec)
    event_step.add(paragraph("lc.event.intro", event=tex(event.latex(dec))))
    if event.op == "le":
        value, derivation = phis[0][1], rf"{name} = \Phi(z) = {trace.ref(phis[0][0])} {dec.tail(phis[0][1])}"
    elif event.op == "ge":
        value = 1 - phis[0][1]
        derivation = rf"{name} = 1 - \Phi(z) = 1 - {trace.ref(phis[0][0])} {dec.tail(value)}"
    else:
        value = phis[1][1] - phis[0][1]
        derivation = rf"{name} = \Phi(z_2) - \Phi(z_1) = {trace.ref(phis[1][0])} - {trace.ref(phis[0][0])} {dec.tail(value)}"
    prob_id = dec.value(event_step, value, "pb_event", derivation, concepts=("evenement",))
    event_step.add(math(f"{name} {dec.shown(trace, prob_id)}", [prob_id]))
    # the table reading: the same computation from z written at two decimals
    tabled = [pb.table_z(z) for _, z in zs]
    if any(t != z for t, (_, z) in zip(tabled, zs, strict=True)):
        table_values = [pb.normal_cdf(t) for t in tabled]
        table_value = table_values[0] if event.op == "le" else 1 - table_values[0] if event.op == "ge" else table_values[1] - table_values[0]
        table_id = dec.value(event_step, table_value, "pb_event", rf"{name} {dec.tail(table_value)}")
        event_step.add(callout("remark", "lc.table.note", table=val(table_id)))
    # 68 - 95 - 99,7 rule
    if event.op == "between" and event.b is not None and (event.a + event.b) / 2 == problem.m:
        k = (event.b - problem.m) / problem.sigma
        if k in (1, 2, 3):
            event_step.add(callout("remark", f"lc.rule.{int(k)}", k=plain(int(k))))
    shade = (float(event.a) if event.op != "le" else -_math.inf, float(event.b) if event.op == "between" and event.b is not None else float(event.a) if event.op == "le" else _math.inf)
    event_step.add(_drawing(problem, shade))
    return prob_id, value, zs, event_step, {"reduce": reduce_step, "phi": phi_step}


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = Problem(input)
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input), options.get("locale", "fr"))
    trace.intro = [math(_statement(problem, dec))]
    law = problem.law
    sigma_step = None
    _law_step(trace, problem, dec)
    if law == "normale":
        sigma_step, _ = _sigma_step(trace, problem, dec)
    else:
        _cdf_step(trace, problem, dec)

    questions: list[dict] = []
    answer_step = None
    headline: list[dict] = []
    trace.summary = {"law": law}
    if problem.mode == "event" and problem.event is not None:
        event = problem.event
        trace.phase("event", "lc.phase.event")
        reduce_step = None
        if event.op == "eq":
            answer_step = trace.step("lc.event", "event")
            answer_step.title = text("lc.step.event")
            answer_step.add(callout("remark", "lc.event.point"))
            value = Integer(0)
            prob_id = dec.value(answer_step, value, "pb_event", rf"{event.probability_latex(dec)} = 0")
            answer_step.add(math(f"{event.probability_latex(dec)} {dec.shown(trace, prob_id)}", [prob_id]))
        elif law == "normale":
            prob_id, value, _, answer_step, steps = _normal_event(trace, problem, dec, event)
            reduce_step = steps["reduce"]
        else:
            answer_step = trace.step("lc.event", "event")
            answer_step.title = text("lc.step.event")
            answer_step.concept("evenement", "fonction-de-repartition")
            name = event.probability_latex(dec)
            value = problem.probability(event)
            answer_step.add(paragraph("lc.event.intro", event=tex(event.latex(dec))))
            inside_a = problem.a < event.a < problem.b if law == "uniforme" else event.a > 0
            if law == "uniforme" and not inside_a or law == "exponentielle" and not inside_a:
                answer_step.add(callout("remark", "lc.event.outside"))
            derivation = _continuous_derivation(problem, event, dec, name, value)
            prob_id = dec.value(answer_step, value, "pb_event", derivation, concepts=("evenement", "fonction-de-repartition"))
            answer_step.add(math(f"{name} {dec.shown(trace, prob_id)}", [prob_id]))
            shade = (float(event.a) if event.op != "le" else -_math.inf, float(event.b) if event.op == "between" and event.b is not None else float(event.a) if event.op == "le" else _math.inf)
            answer_step.add(_drawing(problem, shade))
        trace.summary["event"] = _plain(value)
        headline = [result("lc.conclusion.event", event=tex(event.probability_latex(dec)), p=val(prob_id))]
        if law == "normale" and reduce_step is not None:
            questions.append({"id": "z", "kind": "lc.z", "stepId": reduce_step.id, "answerType": "number", "prompt": text("lc.q.z", x=plain(dec.exact(event.a).replace("{,}", ","))), "decomposes": False})
        if sigma_step is not None:
            questions.insert(0, {"id": "sigma", "kind": "lc.sigma", "stepId": sigma_step.id, "answerType": "number", "prompt": text("lc.q.sigma"), "decomposes": False})
        questions.append({"id": "probability", "kind": "lc.probability", "stepId": answer_step.id, "answerType": "number", "prompt": text("lc.q.probability"), "decomposes": False})
    elif problem.mode == "inverse" and problem.p is not None:
        trace.phase("event", "lc.phase.event")
        p = problem.p
        step = trace.step("lc.quantile", "event")
        step.title = text("lc.step.quantile")
        step.concept("quantile-loi")
        side = r"\le" if problem.op == "le" else r"\ge"
        step.add(paragraph("lc.quantile.intro", question=tex(rf"P(X {side} x) = {dec.exact(p)}")))
        below = p if problem.op == "le" else 1 - p
        if problem.op == "ge":
            step.add(paragraph("lc.quantile.complement", below=tex(rf"P(X \le x) = 1 - {dec.exact(p)} = {dec.exact(below)}")))
        if law == "uniforme":
            value = problem.quantile(p, problem.op)
            derivation = rf"x = a + p\,(b - a) = {dec.exact(problem.a)} + {dec.exact(below)} \times {dec.exact(problem.b - problem.a)} {dec.tail(value, True)}"
        elif law == "exponentielle":
            value = problem.quantile(p, problem.op)
            derivation = rf"1 - e^{{-\lambda x}} = {dec.exact(below)} \;\Rightarrow\; x = \frac{{-\ln(1 - {dec.exact(below)})}}{{{dec.exact(problem.lam)}}} {dec.tail(value, True)}"
        else:
            z_exact = NormalQuantile(below)
            shown_p = dec.exact(below)
            if below < Rational(1, 2):
                step.add(paragraph("lc.quantile.negative"))
            z_id = dec.value(step, z_exact, "pb_z", rf"\Phi(z) = {shown_p} \;\Rightarrow\; z = \Phi^{{-1}}({shown_p}) {dec.tail(z_exact, True)}", final=True, concepts=("quantile-loi",))
            step.add(math(rf"z {dec.shown(trace, z_id)}", [z_id]))
            value = problem.quantile(p, problem.op)
            derivation = rf"x = m + \sigma z = {dec.exact(problem.m)} + {dec.exact(problem.sigma)} \times {trace.ref(z_id)} {dec.tail(value, True)}"
            answer_step = step
            assert sigma_step is not None
            questions.append({"id": "sigma", "kind": "lc.sigma", "stepId": sigma_step.id, "answerType": "number", "prompt": text("lc.q.sigma"), "decomposes": False})
            questions.append({"id": "z", "kind": "lc.z", "stepId": step.id, "answerType": "number", "prompt": text("lc.q.zp", p=plain(dec.exact(below).replace("{,}", ","))), "decomposes": False})
        x_id = dec.value(step, value, "pb_quantile", derivation, final=True, concepts=("quantile-loi",))
        step.add(math(f"x {dec.shown(trace, x_id)}", [x_id]), _drawing(problem, (-_math.inf, float(value.evalf())), (float(value.evalf()), "x")))
        answer_step = step
        headline = [result("lc.conclusion.quantile", question=tex(rf"P(X {side} x) = {dec.exact(p)}"), x=val(x_id))]
        trace.summary["quantile"] = _plain(value) if value.is_Rational else str(float(value.evalf()))
        questions.append({"id": "quantile", "kind": "lc.quantile", "stepId": step.id, "answerType": "number", "prompt": text("lc.q.quantile"), "decomposes": False})
    else:
        trace.phase("event", "lc.phase.event")
        step = trace.step("lc.draw", "event")
        step.title = text("lc.step.draw")
        step.add(paragraph("lc.draw.intro"), _drawing(problem, None))
    mean_id, var_id, std_id = _moments_step(trace, problem, dec)
    moments_step = trace.steps[-1]
    if law != "normale":
        questions.append({"id": "mean", "kind": "lc.mean", "stepId": moments_step.id, "answerType": "number", "prompt": text("lc.q.mean"), "decomposes": False})
        questions.append({"id": "variance", "kind": "lc.variance", "stepId": moments_step.id, "answerType": "number", "prompt": text("lc.q.variance"), "decomposes": False})
    mean, variance = problem.moments()
    trace.summary.update({"mean": _plain(mean), "variance": _plain(variance)})
    trace.conclusion = [*headline, result("lc.conclusion", mean=val(mean_id), variance=val(var_id), std=val(std_id))]
    trace.questions = questions
    return trace.to_dict()


def _continuous_derivation(problem: Problem, event: pb.Event, dec: Decimals, name: str, value: Expr) -> str:
    def f(x: Expr) -> str:
        return rf"F({dec.exact(x)})"

    def inserted(x: Expr) -> str:
        if problem.law == "uniforme":
            clipped = min(max(x, problem.a), problem.b)
            return rf"\frac{{{dec.exact(clipped)} - {pb.number(dec, problem.a)}}}{{{dec.exact(problem.b - problem.a)}}}"
        return rf"\left(1 - e^{{-{dec.exact(problem.lam)} \times {pb.number(dec, max(x, Integer(0)))}}}\right)"

    if event.op == "le":
        return rf"{name} = {f(event.a)} = {inserted(event.a)} {dec.tail(value)}"
    if event.op == "ge":
        return rf"{name} = 1 - {f(event.a)} = 1 - {inserted(event.a)} {dec.tail(value)}"
    assert event.b is not None
    return rf"{name} = {f(event.b)} - {f(event.a)} = {inserted(event.b)} - {inserted(event.a)} {dec.tail(value)}"


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = Problem(context)
    name = kind.removeprefix("lc.")
    mean, variance = problem.moments()
    dec = Decimals()
    if name == "mean":
        return series.check_number(answer, mean, note="lc.check.mean")
    if name == "variance":
        return series.check_number(answer, variance, note="lc.check.variance", traps=[(mean, "lc.check.variance.mean")])
    if name == "sigma":
        return series.check_number(answer, problem.sigma, note="lc.check.sigma", traps=[(problem.var, "lc.check.sigma.variance")])
    if name == "z":
        if problem.mode == "inverse" and problem.p is not None:
            below = problem.p if problem.op == "le" else 1 - problem.p
            return _with_table(answer, NormalQuantile(below), pb.table_z(NormalQuantile(below)), "lc.check.z")
        event = problem.event
        if event is None:
            raise InvalidInput("lc.check.unknown", field="kind")
        z = (event.a - problem.m) / problem.sigma
        wrong_scale = (event.a - problem.m) / problem.var
        return series.check_number(answer, z, note="lc.check.z", traps=[(wrong_scale, "lc.check.z.variance")])
    if name == "probability" and problem.event is not None:
        event = problem.event
        value = problem.probability(event)
        traps = [(1 - value, "lc.check.probability.complement")]
        if problem.law == "normale":
            as_variance = Problem({**context, "var": str(problem.var**2)})
            traps.append((as_variance.probability(event), "lc.check.probability.variance"))
        out = pb.check_probability(answer, value, note="lc.check.probability", traps=traps)
        if out["verdict"] == "incorrect" and problem.law == "normale":
            tabled = _tabled_probability(problem, event)
            if grade(dec, {"value": answer.get("value", "")}, {"value": tabled}, final=False, field="value")[0] != "incorrect":
                return {"verdict": "valid-alternative", "noteKey": "lc.check.table", "params": {}}
        return out
    if name == "quantile" and problem.p is not None:
        value = problem.quantile(problem.p, problem.op)
        if problem.law == "normale":
            below = problem.p if problem.op == "le" else 1 - problem.p
            tabled = problem.m + problem.sigma * pb.table_z(NormalQuantile(below))
            return _with_table(answer, value, tabled, "lc.check.quantile")
        return series.check_number(answer, value, note="lc.check.quantile")
    raise InvalidInput("lc.check.unknown", field="kind")


def _tabled_probability(problem: Problem, event: pb.Event) -> Expr:
    """The probability computed from `z` read to two decimals, as with the table."""
    zs = [pb.table_z((x - problem.m) / problem.sigma) for x in ([event.a] if event.op in ("le", "ge") else [event.a, event.b])]
    values = [pb.normal_cdf(z) for z in zs]
    return values[0] if event.op == "le" else 1 - values[0] if event.op == "ge" else values[1] - values[0]


def _with_table(answer: dict, expected: Expr, tabled: Expr, note: str) -> dict:
    dec = Decimals()
    outcome, _ = grade(dec, {"value": answer.get("value", "")}, {"value": expected}, field="value")
    if outcome != "incorrect":
        return series.verdict(outcome, "sd.check.rounding" if outcome == "valid-alternative" else None)
    if grade(dec, {"value": answer.get("value", "")}, {"value": tabled}, field="value")[0] != "incorrect":
        return {"verdict": "valid-alternative", "noteKey": "lc.check.table", "params": {}}
    return series.verdict("incorrect", note, ["value"])


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 3209 + level)
    law = ["uniforme", "exponentielle", "normale"][(seed + level) % 3] if level < 3 else rng.choice(LAWS)
    base = {"law": law, "a": "", "b": "", "lam": "", "m": "", "var": "", "mode": "event", "p": "", "situation": ""}
    if law == "uniforme":
        lo = rng.randint(0, 10)
        width = rng.choice([4, 5, 8, 10])
        base.update(a=str(lo), b=str(lo + width))
        point = lo + rng.randint(1, width - 1)
        event = {"op": rng.choice(["le", "ge"]), "a": str(point), "b": ""} if level == 1 else {"op": "between", "a": str(lo + 1), "b": str(point + 1 if point + 1 < lo + width else point), }
    elif law == "exponentielle":
        base.update(lam=rng.choice(["1/2", "2", "1/4", "3", "0,5"]))
        event = {"op": rng.choice(["le", "ge"]), "a": str(rng.randint(1, 4)), "b": ""} if level == 1 else {"op": "between", "a": "1", "b": str(rng.randint(2, 5))}
    else:
        m = rng.choice([100, 150, 170, 60, 25])
        sd = rng.choice([4, 5, 10, 15])
        base.update(m=str(m), var=str(sd * sd))
        if level == 3 and rng.random() < 0.5:
            base.update(mode="inverse", p=rng.choice(["0,9", "0,95", "0,1", "0,975", "0,8"]))
            event = {"op": rng.choice(["le", "ge"]), "a": "", "b": ""}
            return {**base, "event": event}
        x = m + sd * rng.choice([-2, -1, 1, 2]) + (rng.choice([0, 0, sd // 3]))
        event = {"op": rng.choice(["le", "ge"]), "a": str(x), "b": ""} if level < 3 else {"op": "between", "a": str(m - sd), "b": str(m + 2 * sd), }
        if level == 2:
            event = {"op": "between", "a": str(x), "b": str(x + sd)}
    return {**base, "event": event}
