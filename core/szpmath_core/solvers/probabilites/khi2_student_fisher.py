"""Khi-deux, Student et Fisher (SPEC §12.4): the three laws built from the normal law, their distribution functions and quantiles.

The deck teaches software, not tables: a probability is the exact distribution function (regularised incomplete
gamma and beta functions, `methods/quantiles.py`) written at four decimals; a quantile `q` is found by inverting it.
The notation of the course for the khi-deux is the upper-tail quantile `t_{α,k}` (`P(X ≥ t_{α,k}) = α`).
The solver returns data only.
"""

from __future__ import annotations

import math as _math
import random

from sympy import Expr, Integer, N, Rational

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import probabilites as pb
from ...methods import serie as series
from ...methods.decimales import Decimals
from ...methods.quantiles import FisherCdf, FisherQuantile, Khi2Cdf, Khi2Quantile, StudentCdf, StudentPValue, StudentQuantile
from ...parsing import parse_number
from ...trace.figures import plot
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "khi2-student-fisher"
LAWS = ("khi2", "student", "fisher")
QUERIES = ("cdf", "tail", "quantile")
MAX_DF = 200
CURVE_POINTS = 140
CONCEPT = {"khi2": "loi-khi2", "student": "loi-student", "fisher": "loi-fisher"}


class Problem:
    def __init__(self, input: dict):
        self.law = str(input.get("law") or "khi2")
        if self.law not in LAWS:
            raise InvalidInput("ksf.error.law", field="law")
        self.k = self.d1 = self.d2 = Integer(1)
        if self.law == "fisher":
            self.d1, self.d2 = self._df(input, "d1"), self._df(input, "d2")
        else:
            self.k = self._df(input, "k")
        self.query = str(input.get("query") or "cdf")
        if self.query not in QUERIES:
            raise InvalidInput("ksf.error.query", field="query")
        self.x: Rational | None = None
        self.alpha: Rational | None = None
        if self.query == "quantile":
            self.alpha = parse_number(str(input.get("alpha") or ""), field="alpha")
            if not 0 < self.alpha < 1:
                raise InvalidInput("ksf.error.alpha", field="alpha")
        else:
            self.x = parse_number(str(input.get("x") or ""), field="x")
            if self.law != "student" and self.x < 0:
                raise InvalidInput("ksf.error.x_positive", field="x")
        raw = str(input.get("n") or "").strip()
        self.n = int(parse_number(raw, field="n")) if raw else None

    @staticmethod
    def _df(input: dict, field: str) -> Integer:
        value = parse_number(str(input.get(field) or ""), field=field)
        if value != int(value) or not 1 <= value <= MAX_DF:
            raise InvalidInput("ksf.error.df", field=field)
        return Integer(int(value))

    def cdf(self, x: Expr) -> Expr:
        if self.law == "khi2":
            return Khi2Cdf(x, self.k)
        if self.law == "student":
            return StudentCdf(x, self.k)
        return FisherCdf(x, self.d1, self.d2)

    def lower_quantile(self, p: Rational) -> Expr:
        """`q` with `P(X <= q) = p`."""
        if self.law == "khi2":
            return Khi2Quantile(p, self.k)
        if self.law == "student":
            if p == Rational(1, 2):
                return Integer(0)
            return StudentQuantile(p, self.k) if p > Rational(1, 2) else -StudentQuantile(1 - p, self.k)
        return FisherQuantile(p, self.d1, self.d2)

    @property
    def quantile(self) -> Expr:
        assert self.alpha is not None
        return self.lower_quantile(1 - self.alpha)

    @property
    def probability(self) -> Expr:
        assert self.x is not None
        lower = self.cdf(self.x)
        return lower if self.query == "cdf" else 1 - lower

    @property
    def freedom(self) -> list[tuple[str, Integer]]:
        return [("d_1", self.d1), ("d_2", self.d2)] if self.law == "fisher" else [("k", self.k)]

    def notation(self, dec: Decimals) -> str:
        if self.law == "khi2":
            return rf"\chi^2({self.k})"
        if self.law == "student":
            return rf"\mathcal{{T}}({self.k})"
        return rf"\mathcal{{F}}({self.d1}\,;\,{self.d2})"


def _echo(input: dict) -> dict:
    keys = ("law", "k", "d1", "d2", "query", "x", "alpha", "n")
    return {key: str(input.get(key) or "") for key in keys}


def _floating(value: Expr) -> float:
    return float(N(value, 15))


# ---------- the drawing ----------


def _density(problem: Problem, x: float) -> float:
    if problem.law == "khi2":
        k = int(problem.k)
        if x <= 0:
            return 0.0
        return _math.exp((k / 2 - 1) * _math.log(x) - x / 2 - (k / 2) * _math.log(2) - _math.lgamma(k / 2))
    if problem.law == "student":
        k = int(problem.k)
        return _math.exp(_math.lgamma((k + 1) / 2) - _math.lgamma(k / 2) - 0.5 * _math.log(k * _math.pi) - (k + 1) / 2 * _math.log(1 + x * x / k))
    d1, d2 = int(problem.d1), int(problem.d2)
    if x <= 0:
        return 0.0
    log_beta = _math.lgamma(d1 / 2) + _math.lgamma(d2 / 2) - _math.lgamma((d1 + d2) / 2)
    return _math.exp((d1 / 2) * _math.log(d1 * x) + (d2 / 2) * _math.log(d2) - ((d1 + d2) / 2) * _math.log(d1 * x + d2) - _math.log(x) - log_beta)


def _window(problem: Problem, reach: float) -> tuple[float, float]:
    """The part of the axis drawn: the bulk of the law, widened to hold the point the question is about."""
    if problem.law == "student":
        half = max(4.0, 1.25 * abs(reach))
        return -half, half
    upper = problem.lower_quantile(Rational(99, 100))
    return 0.0, max(1.2 * _floating(upper), 1.25 * reach, 1.0)


def _drawing(problem: Problem, point: float, side: str, marker: tuple[float, str] | None = None) -> dict:
    lo, hi = _window(problem, point)
    xs = [lo + (hi - lo) * (i + (0.002 if lo == 0 and i == 0 else 0)) / (CURVE_POINTS - 1) for i in range(CURVE_POINTS)]
    ys = [_density(problem, x) for x in xs]
    top = max(ys[3:] or ys)
    if problem.law != "student":
        top = min(top, 1.2)
    ys = [min(y, 1.5 * top) for y in ys]
    curve = {"branches": [list(zip(xs, ys, strict=True))], "role": "main", "latex": "f(x)"}
    left, right = (lo, min(max(point, lo), hi)) if side == "lower" else (min(max(point, lo), hi), hi)
    region = None
    if left < right:
        inside = [(x, y) for x, y in zip(xs, ys, strict=True) if left < x < right]
        region = [(left, 0.0), (left, min(_density(problem, max(left, 1e-9)), 1.5 * top)), *inside, (right, min(_density(problem, right), 1.5 * top)), (right, 0.0)]
    points = [] if marker is None else [{"x": marker[0], "y": 0.0, "role": "optimum", "label": marker[1]}]
    return plot("ksf.chart.density", {"x": (lo, hi), "y": (-0.08 * top, 1.2 * top)}, "x", "f(x)", curves=[curve], region=region, points=points)


# ---------- the explanation ----------


def _definition_step(trace: Trace, problem: Problem, dec: Decimals):
    trace.phase("law", "ksf.phase.law")
    step = trace.step("ksf.definition", "law")
    step.title = text("ksf.step.definition")
    law = problem.law
    step.concept(CONCEPT[law], "degres-de-liberte")
    step.add(paragraph(f"ksf.definition.{law}", law=tex(rf"X \sim {problem.notation(dec)}")))
    if law == "khi2":
        step.add(math(rf"X = Z_1^2 + Z_2^2 + \dots + Z_{{{problem.k}}}^2 \qquad Z_i \sim \mathcal{{N}}(0\,;\,1)"))
        step.add(callout("remark", "ksf.khi2.mean", mean=tex(rf"E(X) = {problem.k}"), variance=tex(rf"V(X) = {2 * problem.k}")))
    elif law == "student":
        step.add(math(rf"T = \frac{{Z}}{{\sqrt{{U / {problem.k}}}}} \qquad Z \sim \mathcal{{N}}(0\,;\,1), \; U \sim \chi^2({problem.k})"))
        step.add(callout("remark", "ksf.student.symmetry"))
    else:
        step.add(math(rf"F = \frac{{U_1 / {problem.d1}}}{{U_2 / {problem.d2}}} \qquad U_1 \sim \chi^2({problem.d1}), \; U_2 \sim \chi^2({problem.d2})"))
        step.add(callout("remark", "ksf.fisher.order", d1=plain(problem.d1), d2=plain(problem.d2)))
        step.add(math(rf"F \sim \mathcal{{F}}({problem.d1}\,;\,{problem.d2}) \;\Longleftrightarrow\; \frac{{1}}{{F}} \sim \mathcal{{F}}({problem.d2}\,;\,{problem.d1})"))
    return step


def _probability_step(trace: Trace, problem: Problem, dec: Decimals):
    trace.phase("query", "ksf.phase.query")
    assert problem.x is not None
    x = problem.x
    step = trace.step("ksf.probability", "query")
    step.title = text("ksf.step.probability")
    step.concept("fonction-de-repartition", CONCEPT[problem.law])
    shown_x = dec.exact(x)
    event = rf"X \le {shown_x}" if problem.query == "cdf" else rf"X \ge {shown_x}"
    step.add(paragraph("ksf.probability.intro", event=tex(rf"P({event})")))
    lower = problem.cdf(x)
    lower_id = dec.value(step, lower, "pb_probability", rf"F({shown_x}) = P(X \le {shown_x}) {dec.tail(lower)}", concepts=("fonction-de-repartition",))
    if problem.query == "cdf":
        step.add(math(rf"P(X \le {shown_x}) {dec.shown(trace, lower_id)}", [lower_id]))
        value, prob_id, side = lower, lower_id, "lower"
        upper = 1 - lower
        upper_id = dec.value(step, upper, "pb_probability", rf"P(X \ge {shown_x}) = 1 - {trace.ref(lower_id)} {dec.tail(upper)}")
        step.add(paragraph("ksf.probability.complement"), math(rf"P(X \ge {shown_x}) {dec.shown(trace, upper_id)}", [upper_id]))
    else:
        step.add(paragraph("ksf.probability.tail"), math(rf"P(X \le {shown_x}) {dec.shown(trace, lower_id)}", [lower_id]))
        value = 1 - lower
        prob_id = dec.value(step, value, "pb_probability", rf"P(X \ge {shown_x}) = 1 - P(X \le {shown_x}) = 1 - {trace.ref(lower_id)} {dec.tail(value)}", concepts=("evenement",))
        step.add(math(rf"P(X \ge {shown_x}) {dec.shown(trace, prob_id)}", [prob_id]))
        side = "upper"
    if problem.law == "student":
        if x < 0:
            step.add(callout("remark", "ksf.student.negative", x=tex(shown_x)))
        square = x * x
        two_sided = StudentPValue(square, problem.k)
        two_id = dec.value(step, two_sided, "pb_probability", rf"P(|T| \ge {dec.exact(abs(x))}) = 2\,P(T \ge {dec.exact(abs(x))}) {dec.tail(two_sided)}", concepts=("fonction-de-repartition",))
        step.add(callout("remark", "ksf.student.twosided", x=tex(dec.exact(abs(x))), p=val(two_id)))
    step.add(_drawing(problem, float(x), side))
    return step, prob_id, value


def _quantile_step(trace: Trace, problem: Problem, dec: Decimals):
    trace.phase("query", "ksf.phase.query")
    assert problem.alpha is not None
    alpha = problem.alpha
    step = trace.step("ksf.quantile", "query")
    step.title = text("ksf.step.quantile")
    step.concept("quantile-loi", CONCEPT[problem.law])
    below = 1 - alpha
    step.add(paragraph("ksf.quantile.intro", question=tex(rf"P(X \le q) = 1 - \alpha = {dec.exact(below)}"), alpha=tex(dec.exact(alpha))))
    if problem.law == "khi2":
        step.add(paragraph("ksf.quantile.khi2", name=tex(rf"t_{{{dec.exact(alpha)},\,{problem.k}}}")), math(rf"P(X \ge q) = \alpha = {dec.exact(alpha)}"))
    elif problem.law == "student":
        if below < Rational(1, 2):
            step.add(paragraph("ksf.quantile.negative"), math(rf"q = -t \quad P(T \le t) = 1 - {dec.exact(below)} = {dec.exact(alpha)}"))
        elif below == Rational(1, 2):
            step.add(paragraph("ksf.quantile.median"))
    else:
        step.add(paragraph("ksf.quantile.fisher", d1=plain(problem.d1), d2=plain(problem.d2)))
    value = problem.quantile
    q_id = dec.value(step, value, "pb_quantile", rf"q = F^{{-1}}({dec.exact(below)}) {dec.tail(value, True)}", final=True, concepts=("quantile-loi",))
    step.add(math(f"q {dec.shown(trace, q_id)}", [q_id]))
    check = problem.cdf(value)
    check_id = dec.value(step, check, "pb_probability", rf"P(X \le q) {dec.tail(check)}", concepts=("fonction-de-repartition",))
    step.add(paragraph("ksf.quantile.verify", p=val(check_id)))
    point = _floating(value)
    step.add(_drawing(problem, point, "upper", (point, "q")))
    return step, q_id, value


def _statement(problem: Problem, dec: Decimals) -> str:
    """What is given and what is asked, as one line (the statement of a practice exercise).

    When the exercise asks for the degrees of freedom the law is not stated: it would give the answer away."""
    given = "" if problem.n is not None and problem.law != "fisher" else rf"X \sim {problem.notation(dec)}"
    if problem.query == "quantile":
        asked = rf"P(X \ge q) = {dec.exact(problem.alpha)}"
    else:
        asked = rf"P(X {r'\le' if problem.query == 'cdf' else r'\ge'} {dec.exact(problem.x)})"
    return rf"{given} \qquad {asked}" if given else asked


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = Problem(input)
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input), options.get("locale", "fr"))
    trace.intro = [math(_statement(problem, dec))]
    definition = _definition_step(trace, problem, dec)
    questions: list[dict] = []
    if problem.n is not None and problem.law != "fisher":
        questions.append({"id": "df", "kind": "ksf.df", "stepId": definition.id, "answerType": "number", "prompt": text("ksf.q.df", n=plain(problem.n)), "decomposes": False})
    trace.summary = {"law": problem.law}
    if problem.query == "quantile":
        step, q_id, value = _quantile_step(trace, problem, dec)
        trace.summary["quantile"] = str(N(value, 12))
        questions.append({"id": "quantile", "kind": "ksf.quantile", "stepId": step.id, "answerType": "number", "prompt": text("ksf.q.quantile", alpha=plain(dec.exact(problem.alpha).replace("{,}", ","))), "decomposes": False})
        trace.conclusion = [result("ksf.conclusion.quantile", q=val(q_id), alpha=tex(dec.exact(problem.alpha)))]
    else:
        step, p_id, value = _probability_step(trace, problem, dec)
        trace.summary["probability"] = str(N(value, 12))
        questions.append({"id": "probability", "kind": "ksf.probability", "stepId": step.id, "answerType": "number", "prompt": text("ksf.q.probability"), "decomposes": False})
        trace.conclusion = [result("ksf.conclusion.probability", event=tex(rf"P(X {r'\le' if problem.query == 'cdf' else r'\ge'} {dec.exact(problem.x)})"), p=val(p_id))]
    trace.questions = questions
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = Problem(context)
    name = kind.removeprefix("ksf.")
    if name == "df" and problem.n is not None:
        return series.check_number(answer, Integer(problem.n - 1), note="ksf.check.df", traps=[(Integer(problem.n), "ksf.check.df.n")])
    if name == "probability" and problem.x is not None:
        value = problem.probability
        traps = [(1 - value, "ksf.check.probability.complement")]
        if problem.law == "student":
            traps.append((StudentPValue(problem.x**2, problem.k), "ksf.check.probability.twosided"))
        return pb.check_probability(answer, value, note="ksf.check.probability", traps=traps)
    if name == "quantile" and problem.alpha is not None:
        value = problem.quantile
        traps = [(problem.lower_quantile(problem.alpha), "ksf.check.quantile.side")]
        if problem.law == "student":
            traps.append((StudentQuantile(1 - problem.alpha / 2, problem.k) if problem.alpha < 1 else value, "ksf.check.quantile.twosided"))
        return series.check_number(answer, value, note="ksf.check.quantile", traps=traps)
    raise InvalidInput("ksf.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 5309 + level)
    law = LAWS[(seed + level) % 3] if level < 3 else rng.choice(LAWS)
    base = {"law": law, "k": "", "d1": "", "d2": "", "query": "cdf", "x": "", "alpha": "", "n": ""}
    if law == "fisher":
        base.update(d1=str(rng.choice([2, 3, 4, 5, 8])), d2=str(rng.choice([6, 10, 12, 20])))
    else:
        size = rng.choice([6, 9, 11, 16, 21, 26])
        base.update(k=str(size - 1), n=str(size))
    if level == 1:
        base["query"] = rng.choice(["cdf", "tail"])
    else:
        base["query"] = rng.choice(["quantile", "tail"] if level == 2 else ["quantile", "cdf", "tail"])
    if base["query"] == "quantile":
        base["alpha"] = rng.choice(["0,05", "0,01", "0,025", "0,1"] if law != "student" or level < 3 else ["0,05", "0,025", "0,9"])
    else:
        top = {"khi2": 20, "student": 3, "fisher": 6}[law]
        base["x"] = str(rng.randint(1, top)).replace(".", ",")
        if law == "student" and rng.random() < 0.4:
            base["x"] = "-" + base["x"]
    return base
