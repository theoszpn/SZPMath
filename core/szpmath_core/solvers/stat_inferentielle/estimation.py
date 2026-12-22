"""Estimation (SPEC §11.5, §12.5): point estimate and confidence interval of a mean, a proportion, a Poisson
intensity, an exponential parameter or a variance.

The course's interval `[θ̂ ± t_β √(V̂ / n)]` with the `V̂` of each parameter; a small sample of a mean uses Student's law with
the corrected variance; the exact khi-deux interval of a variance is given as the accepted alternative. This page does not end in a decision,
so it shares only the law (`NullLaw`) of `methods/tests.py`. The solver returns data only.
"""

from __future__ import annotations

import random

from sympy import Expr, Integer, Rational, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import serie as series
from ...methods import tests as ts
from ...methods.decimales import Decimals, grade
from ...methods.descriptive import Stat
from ...methods.kept import plain as _plain
from ...parsing import parse_number
from ...trace.figures import plot
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text

PAGE = "estimation"
PARAMS = ("mean", "proportion", "poisson", "exponential", "variance")
SOURCES = ("summary", "series")
LARGE = 30
SYMBOLS = {"mean": "m", "proportion": "p", "poisson": r"\lambda", "exponential": r"\alpha", "variance": r"\sigma^2"}
HATS = {"mean": r"\hat m", "proportion": r"\hat p", "poisson": r"\hat\lambda", "exponential": r"\hat\alpha", "variance": r"\hat{\sigma}^2"}


class Problem:
    def __init__(self, input: dict):
        self.param = str(input.get("param") or "mean")
        if self.param not in PARAMS:
            raise InvalidInput("es.error.param", field="param")
        self.source = str(input.get("source") or "summary")
        if self.source not in SOURCES:
            raise InvalidInput("es.error.source", field="source")
        beta = parse_number(str(input.get("beta") or ""), field="beta")
        if not 0 < beta < 1:
            raise InvalidInput("es.error.beta", field="beta")
        self.beta = beta
        self.serie = None
        if self.source == "series":
            serie = series.parse_serie(input)
            self.serie = serie
            self.n = serie.n
            self.mean: Expr = serie.mean()
            self.vx: Expr = serie.variance("n")
            if self.param == "proportion" and any(v not in (0, 1) for v in serie.values):
                raise InvalidInput("es.error.binary", field=serie.mode)
        else:
            n = parse_number(str(input.get("n") or ""), field="n")
            if n != int(n) or n < 2 or n > 10**7:
                raise InvalidInput("es.error.n", field="n")
            self.n = int(n)
            self.mean = parse_number(str(input.get("xbar") or ""), field="xbar") if self.param != "variance" else Integer(0)
            self.vx = parse_number(str(input.get("vx") or ""), field="vx") if self.param in ("mean", "variance") else Integer(0)
        if self.param in ("mean", "variance") and self.vx <= 0:
            raise InvalidInput("es.error.variance", field="vx" if self.source == "summary" else self.serie.mode)
        if self.param == "proportion" and not 0 <= self.mean <= 1:
            raise InvalidInput("es.error.phat", field="xbar")
        if self.param in ("poisson", "exponential") and self.mean <= 0:
            raise InvalidInput("es.error.positive", field="xbar" if self.source == "summary" else self.serie.mode)

    @property
    def small(self) -> bool:
        return self.n <= LARGE

    @property
    def student(self) -> bool:
        """A mean from a small sample: Student's law with the corrected variance."""
        return self.param == "mean" and self.small

    @property
    def law(self) -> ts.NullLaw:
        return ts.NullLaw("student", (self.n - 1,)) if self.student else ts.NullLaw("normal")

    @property
    def estimate(self) -> Expr:
        return {"mean": self.mean, "proportion": self.mean, "poisson": self.mean, "exponential": 1 / self.mean, "variance": self.vx}[self.param]

    @property
    def spread(self) -> Expr:
        """`V̂`: the variance of the estimator times `n`, as the course gives it."""
        theta = self.estimate
        if self.param == "mean":
            return self.vx * self.n / (self.n - 1) if self.student else self.vx
        return {"proportion": theta * (1 - theta), "poisson": theta, "exponential": theta**2, "variance": 2 * theta**2}[self.param]

    @property
    def quantile(self) -> Expr:
        return self.law.upper_quantile((1 - self.beta) / 2)

    @property
    def se(self) -> Expr:
        return sqrt(self.spread / self.n)

    @property
    def bounds(self) -> tuple[Expr, Expr]:
        half = self.quantile * self.se
        return self.estimate - half, self.estimate + half

    def exact_variance_interval(self) -> tuple[Expr, Expr]:
        chi = ts.NullLaw("khi2", (self.n - 1,))
        n_v = self.n * self.vx
        return n_v / chi.upper_quantile((1 - self.beta) / 2), n_v / chi.upper_quantile((1 + self.beta) / 2)


def _echo(input: dict, problem: Problem) -> dict:
    base = {"param": problem.param, "source": problem.source, "beta": str(input.get("beta") or ""), "n": str(input.get("n") or ""),
            "xbar": str(input.get("xbar") or ""), "vx": str(input.get("vx") or "")}
    if problem.serie is not None:
        return series.echo(input, problem.serie, **base)
    return base


def _data_step(trace: Trace, problem: Problem, dec: Decimals):
    """The data the estimate needs, as values of the trace: computed from a series or given."""
    step = trace.step("es.data", "data")
    step.title = text("es.step.data")
    step.concept("moyenne", "variance")
    ids: dict[str, str] = {}
    if problem.serie is not None:
        serie = problem.serie
        step.add(paragraph(f"es.data.series.{problem.param}"))
        if problem.param != "variance":
            step.add(math(series.mean_formula(serie)))
            ids["mean"] = series.mean_value(step, dec, serie).id
            step.add(math(rf"\bar x {dec.shown(trace, ids['mean'])}", [ids["mean"]]))
        if problem.param in ("mean", "variance"):
            if problem.param == "variance":
                ids["mean"] = series.mean_value(step, dec, serie).id
            stat = series.variance_value(step, dec, serie, Stat(ids["mean"], problem.mean))
            ids["vx"] = stat.id
            step.add(math(rf"V_x {dec.shown(trace, ids['vx'])}", [ids["vx"]]))
    else:
        step.add(paragraph(f"es.data.summary.{problem.param}", n=plain(problem.n)))
        if problem.param != "variance":
            ids["mean"] = dec.value(trace, problem.mean, "data", style="exact")
            step.add(math(rf"\bar x = {trace.ref(ids["mean"])}", [ids["mean"]]))
        if problem.param in ("mean", "variance"):
            ids["vx"] = dec.value(trace, problem.vx, "data", style="exact")
            step.add(math(rf"V_x = {trace.ref(ids["vx"])}", [ids["vx"]]))
    return step, ids


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = Problem(input)
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input, problem), options.get("locale", "fr"))
    param, n = problem.param, problem.n
    if problem.serie is not None:
        series.statement(trace, problem.serie, dec)

    trace.phase("data", "es.phase.data")
    step = trace.step("es.model", "data")
    step.title = text("es.step.model")
    step.concept("estimation-ponctuelle", "intervalle-de-confiance")
    step.add(paragraph(f"es.model.{param}", n=plain(n)))
    warning = None
    if param == "mean" and problem.small:
        warning = "es.condition.mean_small"
    elif param == "variance" and problem.small:
        warning = "es.condition.variance_small"
    elif param in ("proportion", "poisson", "exponential") and problem.small:
        warning = "es.condition.small"
    if warning:
        step.add(callout("warning", warning))
    data_step, ids = _data_step(trace, problem, dec)

    trace.phase("estimate", "es.phase.estimate")
    step = trace.step("es.estimate", "estimate")
    step.title = text("es.step.estimate")
    step.concept("estimation-ponctuelle", "estimateur")
    theta = problem.estimate
    hat = HATS[param]
    formula = {"mean": r"\hat m = \bar x", "proportion": r"\hat p = \bar x", "poisson": r"\hat\lambda = \bar x",
               "exponential": r"\hat\alpha = \frac{1}{\bar x}", "variance": r"\hat{\sigma}^2 = V_x"}[param]
    ref_mean = trace.ref(ids["mean"]) if "mean" in ids else ""
    ref_vx = trace.ref(ids["vx"]) if "vx" in ids else ""
    derivation = {
        "mean": rf"\hat m = \bar x = {ref_mean} {dec.tail(theta)}",
        "proportion": rf"\hat p = \bar x = {ref_mean} {dec.tail(theta)}",
        "poisson": rf"\hat\lambda = \bar x = {ref_mean} {dec.tail(theta)}",
        "exponential": rf"\hat\alpha = \frac{{1}}{{{ref_mean}}} {dec.tail(theta)}",
        "variance": rf"\hat{{\sigma}}^2 = V_x = {ref_vx} {dec.tail(theta)}",
    }[param]
    est_id = dec.value(step, theta, "es_estimate", derivation, concepts=("estimation-ponctuelle",))
    step.add(paragraph(f"es.estimate.{param}"), math(formula), math(rf"{hat} {dec.shown(trace, est_id)}", [est_id]))
    if param == "variance":
        step.add(callout("remark", "es.estimate.biased"))
    est_step = step

    trace.phase("interval", "es.phase.interval")
    step = trace.step("es.quantile", "interval")
    step.title = text("es.step.quantile")
    step.concept("niveau-de-confiance", "quantile-loi")
    law = problem.law
    beta_id = dec.value(trace, problem.beta, "es_level", style="exact", concepts=("niveau-de-confiance",))
    t_value = problem.quantile
    level = (1 + problem.beta) / 2
    symbol = rf"t_{{{n - 1};\,\beta}}" if problem.student else r"t_{\beta}"
    t_id = dec.value(step, t_value, "ts_critical", rf"{symbol} = {law.inverse_latex}\left({dec.exact(level)}\right) {dec.tail(t_value)}", concepts=("quantile-loi",))
    step.add(paragraph("es.quantile.intro", beta=tex(trace.ref(beta_id))), math(rf"P(-{symbol} \le {law.variable} \le {symbol}) = \beta"),
             paragraph(f"es.quantile.{'student' if problem.student else 'normal'}", law=tex(law.law_latex)),
             math(rf"{symbol} = {law.inverse_latex}\left(\frac{{1 + \beta}}{{2}}\right) {dec.shown(trace, t_id)}", [t_id]))
    quantile_step = step

    step = trace.step("es.se", "interval")
    step.title = text("es.step.se")
    step.concept("erreur-standard")
    spread = problem.spread
    spread_formula = {
        "mean": r"V_x" if not problem.student else r"V'_x = \frac{n}{n - 1} V_x",
        "proportion": r"\hat p (1 - \hat p)", "poisson": r"\hat\lambda", "exponential": r"\hat\alpha^2", "variance": r"2 \hat{\sigma}^4",
    }[param]
    step.add(paragraph(f"es.se.intro.{param}"), math(rf"\widehat{{V}} = {spread_formula}"))
    if problem.student:
        step.add(callout("remark", "es.se.corrected"))
    sp_id = dec.value(step, spread, "es_variance", rf"\widehat{{V}} = {dec.exact(spread)} {dec.tail(spread)}" if not isinstance(spread, Rational) else rf"\widehat{{V}} {dec.tail(spread)}")
    se = problem.se
    se_id = dec.value(step, se, "ts_se", rf"\sqrt{{\frac{{\widehat{{V}}}}{{n}}}} = \sqrt{{\frac{{{trace.ref(sp_id)}}}{{{n}}}}} {dec.tail(se)}", concepts=("erreur-standard",))
    step.add(paragraph("es.se.value"), math(rf"\sqrt{{\frac{{\widehat{{V}}}}{{n}}}} {dec.shown(trace, se_id)}", [sp_id, se_id]))
    se_step = step

    step = trace.step("es.interval", "interval")
    step.title = text("es.step.interval")
    step.concept("intervalle-de-confiance")
    low, high = problem.bounds
    half = problem.quantile * problem.se
    step.add(paragraph("es.interval.intro"), math(rf"\left[\, {hat} - {symbol}\sqrt{{\frac{{\widehat{{V}}}}{{n}}}} \; ; \; {hat} + {symbol}\sqrt{{\frac{{\widehat{{V}}}}{{n}}}} \,\right]"))
    half_id = dec.value(step, half, "es_half", rf"{symbol}\sqrt{{\frac{{\widehat{{V}}}}{{n}}}} = {trace.ref(t_id)} \times {trace.ref(se_id)} {dec.tail(half)}")
    low_id = dec.value(step, low, "es_bound", rf"{trace.ref(est_id)} - {trace.ref(half_id)} {dec.tail(low)}", concepts=("intervalle-de-confiance",))
    high_id = dec.value(step, high, "es_bound", rf"{trace.ref(est_id)} + {trace.ref(half_id)} {dec.tail(high)}", concepts=("intervalle-de-confiance",))
    step.add(paragraph("es.interval.half"), math(rf"{symbol}\sqrt{{\frac{{\widehat{{V}}}}{{n}}}} {dec.shown(trace, half_id)}", [half_id]),
             paragraph("es.interval.value"), math(rf"IC_{{\beta}}({SYMBOLS[param]}) = \left[\, {trace.ref(low_id)} \; ; \; {trace.ref(high_id)} \,\right]", [low_id, high_id]))
    outside = (param == "proportion" and (low < 0 or high > 1)) or (param != "proportion" and param != "mean" and low <= 0)
    if outside:
        step.add(callout("warning", "es.interval.outside"))
    step.add(_interval_plot(problem, theta, low, high, est_id, low_id, high_id))
    interval_step = step

    step = trace.step("es.width", "interval")
    step.title = text("es.step.width")
    width = 2 * half
    width_id = dec.value(step, width, "es_width", rf"{trace.ref(high_id)} - {trace.ref(low_id)} = 2 \times {trace.ref(half_id)} {dec.tail(width)}")
    step.add(paragraph("es.width.value"), math(rf"\ell {dec.shown(trace, width_id)}", [width_id]), paragraph("es.width.narrower"),
             callout("remark", "es.reading"))

    if param == "variance":
        child = interval_step.child("es.exact")
        child.title = text("es.step.exact")
        child.collapsed = True
        child.concept("loi-khi2")
        chi = ts.NullLaw("khi2", (n - 1,))
        q_hi, q_lo = chi.upper_quantile((1 - problem.beta) / 2), chi.upper_quantile((1 + problem.beta) / 2)
        q1_id = dec.value(child, q_lo, "ts_critical", rf"q_1 = F_{{\chi^2}}^{{-1}}\left({dec.exact((1 - problem.beta) / 2)}\right) {dec.tail(q_lo)}")
        q2_id = dec.value(child, q_hi, "ts_critical", rf"q_2 = F_{{\chi^2}}^{{-1}}\left({dec.exact((1 + problem.beta) / 2)}\right) {dec.tail(q_hi)}")
        lo2, hi2 = problem.exact_variance_interval()
        lo_id = dec.value(child, lo2, "es_bound", rf"\frac{{n V_x}}{{q_2}} = \frac{{{n} \times {ref_vx}}}{{{trace.ref(q2_id)}}} {dec.tail(lo2)}")
        hi_id = dec.value(child, hi2, "es_bound", rf"\frac{{n V_x}}{{q_1}} = \frac{{{n} \times {ref_vx}}}{{{trace.ref(q1_id)}}} {dec.tail(hi2)}")
        child.add(paragraph("es.exact.intro", k=plain(n - 1)), math(rf"q_1 {dec.shown(trace, q1_id)} \qquad q_2 {dec.shown(trace, q2_id)}", [q1_id, q2_id]),
                  math(r"\left[\, \frac{n V_x}{q_2} \; ; \; \frac{n V_x}{q_1} \,\right]"),
                  math(rf"\left[\, {trace.ref(lo_id)} \; ; \; {trace.ref(hi_id)} \,\right]", [lo_id, hi_id]), paragraph("es.exact.note"))

    trace.conclusion = [result("es.conclusion", "result", param=tex(SYMBOLS[param]), beta=tex(trace.ref(beta_id)), low=tex(trace.ref(low_id)), high=tex(trace.ref(high_id))),
                        callout("remark", "es.conclusion.reading")]
    if warning:
        trace.conclusion.append(callout("warning", f"{warning}.conclusion"))
    trace.summary = {"param": param, "n": n, "estimate": _plain(theta), "quantile": _plain(t_value), "se": _plain(se), "low": _plain(low), "high": _plain(high), "law": law.kind}
    trace.questions = [
        {"id": "estimate", "kind": "es.estimate", "stepId": est_step.id, "answerType": "number", "prompt": text(f"es.q.estimate.{param}"), "decomposes": False},
        {"id": "quantile", "kind": "es.quantile", "stepId": quantile_step.id, "answerType": "number", "prompt": text("es.q.quantile"), "decomposes": False},
        {"id": "se", "kind": "es.se", "stepId": se_step.id, "answerType": "number", "prompt": text("es.q.se"), "decomposes": False},
        {"id": "interval", "kind": "es.interval", "stepId": interval_step.id, "answerType": "expressions", "prompt": text("es.q.interval"),
         "options": [{"id": "low", "latex": r"\theta_{\min}"}, {"id": "high", "latex": r"\theta_{\max}"}], "decomposes": False},
    ]
    assert data_step
    return trace.to_dict()


def _interval_plot(problem: Problem, theta: Expr, low: Expr, high: Expr, est_id: str, low_id: str, high_id: str) -> dict:
    a, b, c = (float(x.evalf(15)) for x in (low, high, theta))
    margin = (b - a) * 0.35 or 1.0
    lo, hi = a - margin, b + margin
    region = [(a, -0.12), (b, -0.12), (b, 0.12), (a, 0.12)]
    points = [{"x": a, "y": 0.0, "role": "vertex", "label": "a", "value": low_id}, {"x": b, "y": 0.0, "role": "vertex", "label": "b", "value": high_id},
              {"x": c, "y": 0.0, "role": "point", "label": "θ̂", "value": est_id}]
    axis = {"mean": "m", "proportion": "p", "poisson": "λ", "exponential": "α", "variance": "σ²"}[problem.param]
    return plot("es.chart.interval", {"x": (lo, hi), "y": (-0.6, 0.6)}, axis, "", region=region, points=points, pin=False)


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = Problem(context)
    name = kind.split(".", 1)[1]
    theta, t, se = problem.estimate, problem.quantile, problem.se
    if name == "estimate":
        traps = []
        if problem.param == "exponential":
            traps.append((problem.mean, "es.check.estimate.inverse"))
        return series.check_number(answer, theta, note="es.check.estimate", traps=traps)
    if name == "quantile":
        traps = [(problem.law.upper_quantile(1 - problem.beta), "es.check.quantile.beta")]
        return series.check_number(answer, t, note="es.check.quantile", traps=traps)
    if name == "se":
        traps = [(sqrt(problem.spread), "es.check.se.root")]
        return series.check_number(answer, se, note="es.check.se", traps=traps)
    if name == "interval":
        dec = Decimals()
        values = answer.get("values") or {}
        low, high = problem.bounds
        outcome, wrong = grade(dec, values, {"low": low, "high": high}, final=False)
        if outcome == "incorrect":
            note = "es.check.interval.half" if _half_width_answer(dec, values, problem) else "es.check.interval"
            return series.verdict("incorrect", note, wrong)
        return series.verdict(outcome, "sd.check.rounding" if outcome == "valid-alternative" else None)
    raise InvalidInput("es.check.unknown", field="kind")


def _half_width_answer(dec: Decimals, values: dict, problem: Problem) -> bool:
    """The student typed the half-width `t·se` as the lower bound (forgot to add and subtract)."""
    half = problem.quantile * problem.se
    try:
        return grade(dec, {"low": values.get("low", ""), "high": values.get("high", "")}, {"low": half, "high": half}, final=False)[0] != "incorrect"
    except InvalidInput:
        return False


def _french(value: float, digits: int) -> str:
    return str(round(value, digits)).replace(".", ",")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 32452843 + level)
    beta = rng.choice(["0,95", "0,95", "0,90", "0,99"])
    if level == 1:
        n = rng.choice([40, 64, 100, 144])
        return {"param": "mean", "source": "summary", "beta": beta, "n": str(n), "xbar": _french(rng.uniform(20, 80), 1), "vx": str(rng.choice([4, 9, 16, 25, 36]))}
    if level == 2:
        kind = rng.choice(["proportion", "poisson", "exponential"])
        n = rng.choice([100, 200, 400])
        if kind == "proportion":
            return {"param": "proportion", "source": "summary", "beta": beta, "n": str(n), "xbar": _french(rng.uniform(0.15, 0.6), 2)}
        return {"param": kind, "source": "summary", "beta": beta, "n": str(n), "xbar": _french(rng.uniform(1.5, 6), 2)}
    if rng.random() < 0.5:
        n = rng.choice([8, 12, 16, 20])
        return {"param": "mean", "source": "summary", "beta": beta, "n": str(n), "xbar": _french(rng.uniform(10, 40), 1), "vx": str(rng.choice([4, 9, 16]))}
    return {"param": "variance", "source": "summary", "beta": beta, "n": str(rng.choice([40, 60, 100])), "vx": _french(rng.uniform(4, 25), 1)}
