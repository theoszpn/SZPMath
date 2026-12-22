"""Correlation and linear regression of paired data (SPEC §11.4, §12.3).

Cloud, means, standard deviations, covariance by Koenig, `R` and `R²`, the Student test of the
correlation, the line of least squares, a forecast; on request the exponential, power and
logarithmic models by change of variable, the one with the largest `|R|` being kept.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import Abs, Expr, Integer, N, Rational, exp, log, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import serie
from ...methods.decimales import APPROX, Decimals, grade
from ...methods.descriptive import TIMES, number, total
from ...methods.kept import Kept
from ...methods.quantiles import StudentPValue, StudentQuantile
from ...parsing import parse_number, parse_table
from ...trace.charts import scatter
from ...trace.figures import cell, table, words
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "correlation-regression"
MIN_ROWS, MAX_ROWS = 3, 20
STRONG = Rational(8, 10)
MODELS = ("exponentiel", "puissance", "logarithmique")
MAX_EXPONENT = 40  # beyond this an exponential is no longer a number one can read
CURVE_POINTS = 60
AT_RISK = Rational(5, 100)


class Written(Decimals):
    """As on the calculator: a number that is not a fraction (a logarithm, a root) is written in decimals."""

    def exact(self, expr) -> str:
        return super().exact(expr) if isinstance(expr, Rational) else self.rounded(expr)[0]


@dataclass
class Problem:
    xs: list[Rational]
    ys: list[Rational]
    best: bool
    point: Rational | None

    @property
    def n(self) -> int:
        return len(self.xs)

    def usable(self, model: str) -> bool:
        """Whether the logarithms the model needs exist."""
        need_x = model != "exponentiel"
        need_y = model != "logarithmique"
        return not (need_x and min(self.xs) <= 0 or need_y and min(self.ys) <= 0)

    def transformed(self, model: str) -> tuple[list[Expr], list[Expr]]:
        xs = [Kept(log(x)) for x in self.xs] if model != "exponentiel" else list(self.xs)
        ys = [Kept(log(y)) for y in self.ys] if model != "logarithmique" else list(self.ys)
        return xs, ys


@dataclass
class Fit:
    """The statistics of a cloud `(X, Y)` and its line; `a`, `b` are None for a constant X, `r` for a constant X or Y."""

    mx: Expr
    my: Expr
    cov: Expr
    vx: Expr
    vy: Expr
    a: Expr | None
    b: Expr | None
    r: Expr | None


def _fit(xs: list, ys: list) -> Fit:
    n = len(xs)
    mx, my = Kept(sum(xs, Integer(0)) / n), Kept(sum(ys, Integer(0)) / n)
    cov = Kept(sum(((u - mx) * (v - my) for u, v in zip(xs, ys, strict=True)), Integer(0)) / n)
    vx = Kept(sum(((u - mx) ** 2 for u in xs), Integer(0)) / n)
    vy = Kept(sum(((v - my) ** 2 for v in ys), Integer(0)) / n)
    if len(set(xs)) == 1:
        return Fit(mx, my, cov, vx, vy, None, None, None)
    a = Kept(cov / vx)
    r = None if len(set(ys)) == 1 else Kept(cov / sqrt(vx * vy))
    return Fit(mx, my, cov, vx, vy, a, Kept(my - a * mx), r)


def _size(value: Expr) -> Expr:
    return Abs(N(value, 40))


def _choose(problem: Problem, linear: Fit) -> tuple[str, dict[str, Fit]]:
    """The model with the largest `|R|`; a tie keeps the first, the line."""
    fits = {"lineaire": linear}
    for model in MODELS:
        if problem.usable(model):
            fits[model] = _fit(*problem.transformed(model))
    chosen = "lineaire"
    for model, fit in fits.items():
        if fit.r is not None and _size(fit.r) - _size(fits[chosen].r) > Rational(1, 10**25):
            chosen = model
    return chosen, fits


def _predicted(model: str, fit: Fit, x: Expr) -> Expr:
    if model == "lineaire":
        return fit.a * x + fit.b
    if model == "exponentiel":
        return exp(fit.a * x + fit.b)
    if model == "puissance":
        return exp(fit.a * log(x) + fit.b)
    return fit.a * log(x) + fit.b


def _forecast(problem: Problem, model: str, fit: Fit) -> Expr:
    point = problem.point
    if model in ("puissance", "logarithmique") and point <= 0:
        raise InvalidInput("cr.error.positive", field="predict")
    if model in ("exponentiel", "puissance"):
        at = point if model == "exponentiel" else log(point)
        if _size(fit.a * at + fit.b) > MAX_EXPONENT:
            raise InvalidInput("cr.error.far", field="predict")
    return Kept(_predicted(model, fit, point))


def _parse(input: dict) -> Problem:
    model = input.get("model") or "lineaire"
    if model not in ("lineaire", "meilleur"):
        raise InvalidInput("cr.error.model", field="model")
    rows = parse_table(input.get("data"), 2, "data", min_rows=MIN_ROWS, max_rows=MAX_ROWS)
    typed = str(input.get("predict") or "").strip()
    point = parse_number(typed, field="predict") if typed else None
    return Problem([row[0] for row in rows], [row[1] for row in rows], model == "meilleur", point)


# ---------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------

def _signed(dec: Decimals, value: Expr) -> str:
    """`+ 3` or `- 3`, to append to an expression."""
    negative = N(value, 30) < 0
    return f"{'-' if negative else '+'} {dec.exact(-value if negative else value)}"


def _decimal_line(dec: Decimals, fit: Fit) -> str | None:
    """The line written with its coefficients rounded, when an exact one is a fraction (`y \\approx 1,32\\,x + 5,02`)."""
    if not (isinstance(fit.a, Rational) and isinstance(fit.b, Rational)) or (dec.rounded(fit.a, True)[1] and dec.rounded(fit.b, True)[1]):
        return None
    b = N(fit.b, 30)
    sign = "-" if b < 0 else "+"
    return rf"y {APPROX} {dec.rounded(fit.a, True)[0]}\,x {sign} {dec.rounded(abs(fit.b), True)[0]}"


def _equation(dec: Decimals, model: str, fit: Fit) -> str:
    if model == "lineaire":
        return rf"y = {dec.exact(fit.a)}\,x {_signed(dec, fit.b)}"
    if model == "logarithmique":
        return rf"y = {dec.exact(fit.a)}\,\ln x {_signed(dec, fit.b)}"
    k = dec.exact(Kept(exp(fit.b)))
    if model == "puissance":
        return rf"y = {k}\, x^{{{dec.exact(fit.a)}}}"
    return rf"y = {k} \times {dec.exact(Kept(exp(fit.a)))}^{{x}}"


def _points(problem: Problem) -> list[tuple[Rational, Rational]]:
    return list(zip(problem.xs, problem.ys, strict=True))


def _drawing(problem: Problem, model: str, fit: Fit) -> dict:
    """The cloud with the fitted line or curve."""
    if model == "lineaire":
        return scatter("cr.chart.line", _points(problem), line=(N(fit.a, 15), N(fit.b, 15)), x_key="cr.axis.x", y_key="cr.axis.y")
    a, b = N(fit.a, 15), N(fit.b, 15)
    near = Fit(fit.mx, fit.my, fit.cov, fit.vx, fit.vy, a, b, None)
    low, high = min(problem.xs), max(problem.xs)
    curve = []
    for i in range(CURVE_POINTS + 1):
        x = N(low + (high - low) * Rational(i, CURVE_POINTS), 15)
        curve.append((x, N(_predicted(model, near, x), 15)))
    return scatter("cr.chart.curve", _points(problem), curve=curve, x_key="cr.axis.x", y_key="cr.axis.y")


def _add(step: Step, dec: Decimals, value: Expr, role: str, derivation: str, *concepts: str) -> str:
    return dec.value(step, value, role, derivation, final=True, concepts=concepts)


def _shown(trace: Trace, step: Step, dec: Decimals, value: Expr, role: str, body: str, *concepts: str) -> tuple[str, dict]:
    """A value with its computation: the inspector gets `body = ...`, the page the same computation ending on the clickable value."""
    value_id = dec.value(step, value, role, f"{body} {dec.tail(value, True)}", final=True, concepts=concepts)
    # A fraction that is not a short decimal is reduced before it is rounded: `\\frac{15357/49}{388/49} = \\frac{15357}{388} \\approx 39,58`.
    reduced = dec.exact(value) if isinstance(value, Rational) and not dec.rounded(value, True)[1] else None
    middle = f" = {reduced}" if reduced and reduced not in body else ""
    return value_id, math(f"{body}{middle} {dec.shown(trace, value_id)}", [value_id])


# ---------------------------------------------------------------------------
# The trace
# ---------------------------------------------------------------------------

@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    n = problem.n
    dec = Written(options)
    linear = _fit(problem.xs, problem.ys)
    echo = {"data": input["data"], "predict": str(input.get("predict") or ""), "model": "meilleur" if problem.best else "lineaire"}
    trace = Trace(PAGE, echo, options.get("locale", "fr"))
    x_ids = [dec.value(trace, v, "data", style="exact") for v in problem.xs]
    y_ids = [dec.value(trace, v, "data", style="exact") for v in problem.ys]
    pairs = [[cell(str(i + 1)), cell(trace.ref(x_ids[i])), cell(trace.ref(y_ids[i]))] for i in range(n)]
    trace.intro = [paragraph("cr.intro", n=plain(n)), table([cell("i"), cell("x_i"), cell("y_i")], pairs)]
    trace.summary = {"n": n, "cov": str(_plain_value(linear.cov)), "vx": str(_plain_value(linear.vx)), "vy": str(_plain_value(linear.vy)), "r": None, "r2": None,
                     "a": None, "b": None, "t": None, "rejected": None, "model": None, "prediction": None}
    questions: list[dict] = []

    def done(*blocks: dict) -> dict:
        trace.conclusion = [*blocks]
        trace.questions = questions
        return trace.to_dict()

    # ----- the cloud -----
    phase = trace.phase("observation", "cr.phase.observation")
    step = trace.step("cr.cloud", phase)
    step.title = text("cr.step.cloud")
    step.concept("nuage-de-points")
    step.add(paragraph("cr.cloud.intro"), scatter("cr.chart.cloud", _points(problem), x_key="cr.axis.x", y_key="cr.axis.y"))

    # ----- means and standard deviations -----
    phase = trace.phase("statistics", "cr.phase.statistics")
    step = trace.step("cr.means", phase)
    step.title = text("cr.step.means")
    step.concept("moyenne", "ecart-type", "variance")
    columns = {"x": problem.xs, "y": problem.ys, "xy": [u * v for u, v in _points(problem)],
               "x2": [u**2 for u in problem.xs], "y2": [v**2 for v in problem.ys]}
    ids = {"x": x_ids, "y": y_ids}
    for name, role in (("xy", "product"), ("x2", "product"), ("y2", "product")):
        ids[name] = []
        for i, value in enumerate(columns[name]):
            u, v = problem.xs[i], problem.ys[i]
            written = {"xy": rf"{number(dec, u)}{TIMES}{number(dec, v)}", "x2": rf"{number(dec, u)}^2", "y2": rf"{number(dec, v)}^2"}[name]
            ids[name].append(dec.value(step, value, role, rf"{written} {dec.tail(value)}"))
    sums = {name: dec.value(step, sum(values, Integer(0)), "sum", rf"{total([number(dec, v) for v in values])} {dec.tail(sum(values, Integer(0)))}")
            for name, values in columns.items()}
    head = [cell("i"), cell("x_i"), cell("y_i"), cell("x_i y_i"), cell("x_i^2"), cell("y_i^2")]
    rows = [[cell(str(i + 1)), *[cell(trace.ref(ids[k][i])) for k in columns]] for i in range(n)]
    rows.append([words("cr.table.sum"), *[cell(trace.ref(sums[k])) for k in columns]])
    step.add(table(head, rows, [{"row": n, "role": "result"}]))

    names = {"x": r"\bar x", "y": r"\bar y", "xy": r"\overline{xy}", "x2": r"\overline{x^2}", "y2": r"\overline{y^2}"}
    means = {name: sum(values, Integer(0)) / n for name, values in columns.items()}
    step.add(paragraph("cr.means.intro"))
    mean_ids = {}
    for name, column in columns.items():
        mean_ids[name], block = _shown(trace, step, dec, means[name], "mean", rf"{names[name]} = \frac{{{dec.exact(sum(column, Integer(0)))}}}{{{n}}}", "moyenne")
        step.add(block)
    step.add(paragraph("cr.means.std"))
    for letter, value, mean, square in (("x", linear.vx, linear.mx, "x2"), ("y", linear.vy, linear.my, "y2")):
        v = _plain_value(value)
        _vid, block = _shown(trace, step, dec, v, "variance", rf"V_{letter} = \overline{{{letter}^2}} - \bar {letter}^2 = {dec.exact(means[square])} - {number(dec, means[letter])}^2", "variance")
        step.add(block)
        _, block = _shown(trace, step, dec, sqrt(v), "std", rf"\sigma_{letter} = \sqrt{{V_{letter}}} = \sqrt{{{dec.exact(v)}}}", "ecart-type")
        step.add(block)

    # ----- covariance -----
    cov = _plain_value(linear.cov)
    step = trace.step("cr.covariance", phase)
    step.title = text("cr.step.covariance")
    step.concept("covariance")
    _cov_id, block = _shown(trace, step, dec, cov, "covariance",
                           rf"C_{{xy}} = \overline{{xy}} - \bar x\,\bar y = {dec.exact(means['xy'])} - {number(dec, means['x'])}{TIMES}{number(dec, means['y'])}", "covariance")
    sign = "up" if cov > 0 else "down" if cov < 0 else "none"
    step.add(paragraph("cr.covariance.intro"), block, paragraph(f"cr.covariance.{sign}"))
    questions.append({"id": "cov", "kind": "cr.cov", "stepId": step.id, "answerType": "number", "prompt": text("cr.q.cov"), "decomposes": False})

    if linear.a is None:
        step.add(callout("warning", "cr.constant.x"))
        return done(result("cr.conclusion.none", tone="rejected"))

    # ----- correlation -----
    r = None if linear.r is None else linear.r.args[0] if isinstance(linear.r, Kept) else linear.r
    rid = r2_id = None
    r2 = None
    if r is None:
        step.add(callout("warning", "cr.constant.y"))
    else:
        step = trace.step("cr.correlation", phase)
        step.title = text("cr.step.correlation")
        step.concept("coefficient-de-correlation", "coefficient-de-determination", "causalite")
        vx, vy = _plain_value(linear.vx), _plain_value(linear.vy)
        r2 = cov**2 / (vx * vy)
        rid, r_block = _shown(trace, step, dec, r, "correlation",
                              rf"R_{{xy}} = \frac{{C_{{xy}}}}{{\sigma_x\,\sigma_y}} = \frac{{{dec.exact(cov)}}}{{\sqrt{{{dec.exact(vx)}}}{TIMES}\sqrt{{{dec.exact(vy)}}}}}", "coefficient-de-correlation")
        r2_id, r2_block = _shown(trace, step, dec, r2, "r2", rf"R_{{xy}}^2 = \frac{{C_{{xy}}^2}}{{V_x V_y}} = \frac{{{number(dec, cov)}^2}}{{{dec.exact(vx)}{TIMES}{dec.exact(vy)}}}", "coefficient-de-determination")
        percent = 100 * r2
        percent_id = _add(step, dec, percent, "r2", rf"100 \times R_{{xy}}^2 {dec.tail(percent, True)}", "coefficient-de-determination")
        strong = r2 >= STRONG**2
        direction = "none" if cov == 0 else ("up" if cov > 0 else "down")
        step.add(
            paragraph("cr.correlation.intro"),
            r_block,
            paragraph(f"cr.correlation.{'perfect' if r2 == 1 else 'strong' if strong else 'weak'}.{direction}" if direction != "none" else "cr.correlation.none", r=val(rid)),
            r2_block,
            paragraph("cr.correlation.determination", percent=val(percent_id)),
            callout("warning", "cr.correlation.causality"),
        )
        questions.append({"id": "r", "kind": "cr.r", "stepId": step.id, "answerType": "number", "prompt": text("cr.q.r"), "decomposes": False})
        trace.summary.update(r=str(r), r2=str(r2))

    # ----- significance -----
    rejected = None
    if r is not None:
        phase = trace.phase("test", "cr.phase.test")
        step = trace.step("cr.test", phase)
        step.title = text("cr.step.test")
        step.concept("test-de-correlation", "hypothese-nulle", "test-de-student")
        df = Integer(n - 2)
        three = Decimals({"rounding": 3})  # quantiles are read as in a table, at three decimals
        critical = StudentQuantile(Rational(39, 40), df)
        q_id = three.value(step, critical, "quantile", final=True, concepts=("test-de-student",))
        step.add(paragraph("cr.test.hypotheses"), math(r"H_0 : r = 0 \qquad H_1 : r \neq 0"),
                 paragraph("cr.test.risk"), paragraph("cr.test.law", df=plain(n - 2)),
                 math(r"T = \frac{R\,\sqrt{n-2}}{\sqrt{1-R^2}}"))
        if r2 == 1:
            rejected = True
            step.add(callout("remark", "cr.test.perfect"))
        else:
            t = r * sqrt(df) / sqrt(1 - r2)
            t_id, t_block = _shown(trace, step, dec, t, "t_statistic",
                                   rf"t = \frac{{{dec.exact(r)}{TIMES}\sqrt{{{n - 2}}}}}{{\sqrt{{1-{number(dec, r2)}}}}}", "test-de-student")
            square = r2 * df / (1 - r2)
            rejected = bool(N(square - critical**2, 40) >= 0)
            p = StudentPValue(square, df)
            four = Decimals({"rounding": 4})
            p_id = four.value(step, p, "cr_pvalue", final=True, concepts=("test-de-correlation",))
            step.add(t_block,
                     paragraph("cr.test.critical", df=plain(n - 2), quantile=val(q_id)),
                     paragraph("cr.test.reject" if rejected else "cr.test.keep", t=val(t_id), quantile=val(q_id)))
            if N(p, 20) < Rational(1, 10000):
                step.add(paragraph("cr.test.pvalue.tiny"))
            else:
                step.add(paragraph("cr.test.pvalue.below" if rejected else "cr.test.pvalue.above", p=val(p_id)))
            trace.summary["t"] = str(t)
        step.add(paragraph("cr.test.conclusion.reject" if rejected else "cr.test.conclusion.keep"))
        trace.summary["rejected"] = rejected

    # ----- the line -----
    a, b = _plain_value(linear.a), _plain_value(linear.b)
    phase = trace.phase("regression", "cr.phase.regression")
    line_step = step = trace.step("cr.line", phase)
    step.title = text("cr.step.line")
    step.concept("droite-de-regression", "moindres-carres", "point-moyen")
    vx = _plain_value(linear.vx)
    _a_id, a_block = _shown(trace, step, dec, a, "model_coefficient", rf"a = \frac{{C_{{xy}}}}{{\sigma_x^2}} = \frac{{{dec.exact(cov)}}}{{{dec.exact(vx)}}}", "droite-de-regression")
    _b_id, b_block = _shown(trace, step, dec, b, "model_coefficient", rf"b = \bar y - a\,\bar x = {dec.exact(means['y'])} - {number(dec, a)}{TIMES}{number(dec, means['x'])}", "droite-de-regression")
    equation = _equation(dec, "lineaire", linear)
    step.add(
        paragraph("cr.line.intro"),
        a_block,
        b_block,
        math(equation),
        *([math(decimal)] if (decimal := _decimal_line(dec, linear)) else []),
        paragraph("cr.line.point", x=val(mean_ids["x"]), y=val(mean_ids["y"])),
        _drawing(problem, "lineaire", linear),
    )
    questions.append({"id": "line", "kind": "cr.line", "stepId": line_step.id, "answerType": "expressions", "prompt": text("cr.q.line"),
                      "decomposes": False, "options": [{"id": "a", "latex": "a"}, {"id": "b", "latex": "b"}]})
    trace.summary.update(a=str(a), b=str(b), model="lineaire")

    # ----- other models -----
    model, fit = "lineaire", linear
    if problem.best and r is not None:
        phase = trace.phase("models", "cr.phase.models")
        step = trace.step("cr.models", phase)
        step.title = text("cr.step.models")
        step.concept("changement-de-variable")
        model, fits = _choose(problem, linear)
        fit = fits[model]
        step.add(paragraph("cr.models.intro"))
        forms = {"exponentiel": r"y = b\,a^{x} \iff \ln y = x \ln a + \ln b", "puissance": r"y = b\,x^{a} \iff \ln y = a \ln x + \ln b",
                 "logarithmique": r"y = a \ln x + b"}
        changes = {"lineaire": "X = x,\\; Y = y", "exponentiel": r"X = x,\; Y = \ln y", "puissance": r"X = \ln x,\; Y = \ln y", "logarithmique": r"X = \ln x,\; Y = y"}
        rows, winner = [], 0
        for name in ("lineaire", *MODELS):
            if name not in fits:
                step.add(callout("remark", f"cr.models.skipped.{name}"))
                continue
            found = fits[name]
            if name == "lineaire":
                value_id = rid
            else:
                step.add(math(forms[name]))
                value_id = _add(step, dec, found.r, "correlation",
                                rf"R_{{XY}} = \frac{{C_{{XY}}}}{{\sigma_X\,\sigma_Y}} = \frac{{{dec.exact(found.cov)}}}{{\sqrt{{{dec.exact(found.vx)}}}{TIMES}\sqrt{{{dec.exact(found.vy)}}}}} {dec.tail(found.r, True)}", "coefficient-de-correlation")
            if name == model:
                winner = len(rows)
            rows.append([words(f"cr.model.{name}"), cell(changes[name]), cell(trace.ref(value_id))])
            if name == model:
                chosen_r_id = value_id
        step.add(table([words("cr.models.head.model"), words("cr.models.head.change"), cell("R")], rows, [{"row": winner, "role": "result"}]),
                 paragraph("cr.models.chosen", model=text_param(model), r=val(chosen_r_id)))

        step = trace.step("cr.chosen", phase)
        step.title = text("cr.step.chosen")
        step.concept("changement-de-variable")
        if model == "lineaire":
            step.add(paragraph("cr.chosen.lineaire"), math(equation))
        else:
            A, B = fit.a, fit.b
            A_id = _add(step, dec, A, "model_coefficient", rf"A = \frac{{C_{{XY}}}}{{\sigma_X^2}} = \frac{{{dec.exact(fit.cov)}}}{{{dec.exact(fit.vx)}}} {dec.tail(A, True)}")
            B_id = _add(step, dec, B, "model_coefficient", rf"B = \bar Y - A\,\bar X = {dec.exact(fit.my)} - {number(dec, A)}{TIMES}{number(dec, fit.mx)} {dec.tail(B, True)}")
            step.add(paragraph("cr.chosen.transformed"), math(rf"A {dec.shown(trace, A_id)} \qquad B {dec.shown(trace, B_id)}", [A_id, B_id]))
            if model == "logarithmique":
                step.add(paragraph("cr.chosen.logarithmique"), math(_equation(dec, model, fit)))
            else:
                k = Kept(exp(B))
                k_id = _add(step, dec, k, "model_coefficient", rf"b = e^{{B}} = e^{{{dec.exact(B)}}} {dec.tail(k, True)}")
                if model == "puissance":
                    step.add(paragraph("cr.chosen.puissance"), math(rf"a = A {dec.shown(trace, A_id)} \qquad b = e^{{B}} {dec.shown(trace, k_id)}", [A_id, k_id]))
                else:
                    base = Kept(exp(A))
                    base_id = _add(step, dec, base, "model_coefficient", rf"a = e^{{A}} = e^{{{dec.exact(A)}}} {dec.tail(base, True)}")
                    step.add(paragraph("cr.chosen.exponentiel"), math(rf"a = e^{{A}} {dec.shown(trace, base_id)} \qquad b = e^{{B}} {dec.shown(trace, k_id)}", [base_id, k_id]))
                step.add(math(_equation(dec, model, fit)))
            step.add(_drawing(problem, model, fit))
        trace.summary["model"] = model

    # ----- forecast -----
    prediction_id = None
    if problem.point is not None:
        value = _forecast(problem, model, fit)
        phase = trace.phase("forecast", "cr.phase.forecast")
        step = trace.step("cr.forecast", phase)
        step.title = text("cr.step.forecast")
        step.concept("prediction", "extrapolation")
        x0 = number(dec, problem.point)
        k = None if model in ("lineaire", "logarithmique") else dec.exact(Kept(exp(fit.b)))
        if model == "lineaire":
            computation = rf"{dec.exact(a)}{TIMES}{x0} {_signed(dec, b)}"
        elif model == "logarithmique":
            computation = rf"{dec.exact(fit.a)}{TIMES}\ln {x0} {_signed(dec, fit.b)}"
        elif model == "puissance":
            computation = rf"{k}{TIMES}{x0}^{{{dec.exact(fit.a)}}}"
        else:
            computation = rf"{k}{TIMES}{dec.exact(Kept(exp(fit.a)))}^{{{dec.exact(problem.point)}}}"
        prediction_id = _add(step, dec, value, "prediction", rf"\hat y = {computation} {dec.tail(value, True)}", "prediction")
        point = tex(f"x = {dec.exact(problem.point)}")
        step.add(paragraph("cr.forecast.intro", point=point), math(rf"\hat y = {computation} {dec.shown(trace, prediction_id)}", [prediction_id]))
        inside = min(problem.xs) <= problem.point <= max(problem.xs)
        step.add(paragraph("cr.forecast.inside") if inside else callout("warning", "cr.forecast.outside"))
        if r2 is not None and N(_size(fit.r) - STRONG, 30) < 0:
            step.add(callout("warning", "cr.forecast.weak"))
        questions.append({"id": "prediction", "kind": "cr.prediction", "stepId": step.id, "answerType": "number",
                          "prompt": text("cr.q.prediction", point=point), "decomposes": False})
        # A forecast through logarithms is only referred to: writing it out whole would be slow.
        trace.summary["prediction"] = str(value) if value.is_Rational else prediction_id

    written = (_decimal_line(dec, fit) if model == "lineaire" else None) or _equation(dec, model, fit)
    blocks = [result("cr.conclusion", equation=tex(written))]
    if r is not None:
        blocks.append(paragraph("cr.conclusion.correlation", r=val(rid), r2=val(r2_id)))
        blocks.append(paragraph("cr.conclusion.significant" if rejected else "cr.conclusion.not_significant"))
    if prediction_id is not None:
        blocks.append(paragraph("cr.conclusion.prediction", value=val(prediction_id)))
    return done(*blocks)


def _plain_value(expr: Expr) -> Expr:
    """A statistic of the raw (rational) data without its wrapper."""
    return expr.args[0] if isinstance(expr, Kept) else expr


def text_param(model: str) -> dict:
    """The model's formula as a parameter of a sentence."""
    return tex({"lineaire": "y = ax + b", "exponentiel": r"y = b\,a^{x}", "puissance": r"y = b\,x^{a}", "logarithmique": r"y = a\ln x + b"}[model])


# ---------------------------------------------------------------------------
# Practice: checking and generation
# ---------------------------------------------------------------------------

@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    linear = _fit(problem.xs, problem.ys)
    dec = Decimals()
    name = kind.removeprefix("cr.")

    if name == "line" and linear.a is not None:
        a, b = _plain_value(linear.a), _plain_value(linear.b)
        typed = answer.get("values", {}) or {}
        outcome, wrong = grade(dec, typed, {"a": a, "b": b})
        if outcome != "incorrect":
            return serie.verdict(outcome, "sd.check.rounding" if outcome == "valid-alternative" else None)
        swapped = grade(dec, typed, {"a": b, "b": a})[0] != "incorrect"
        return serie.verdict(outcome, "cr.check.line.swapped" if swapped else "cr.check.line", wrong)
    if name == "cov":
        cov = _plain_value(linear.cov)
        traps = [(cov * Rational(problem.n, problem.n - 1), "cr.check.cov.divisor"),
                 (sum((u * v for u, v in _points(problem)), Integer(0)) / problem.n, "cr.check.cov.koenig")]
        return serie.check_number(answer, cov, note="cr.check.cov", traps=traps)
    if name == "r" and linear.r is not None:
        r = _plain_value(linear.r)
        return serie.check_number(answer, r, note="cr.check.r", traps=[(r**2, "cr.check.r.square")])
    if name == "prediction" and linear.a is not None and problem.point is not None:
        model, fit = "lineaire", linear
        if problem.best and linear.r is not None:
            model, fits = _choose(problem, linear)
            fit = fits[model]
        return serie.check_number(answer, _forecast(problem, model, fit), note="cr.check.prediction")
    raise InvalidInput("cr.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: five points near an increasing line. Level 2: any sign, more points. Level 3: the best model of a curved cloud."""
    rng = random.Random(seed)
    while True:
        xs = sorted(rng.sample(range(1, 13), 5 if level <= 1 else 7))
        if level <= 1:
            slope, start = rng.choice([2, 3, 4]), rng.randint(3, 20)
            ys = [start + slope * x + rng.randint(-2, 2) for x in xs]
        elif level == 2:
            slope, start = rng.choice([-4, -3, -2, 2, 3, 5]), rng.randint(55, 90)
            ys = [start + slope * x + rng.randint(-6, 6) for x in xs]
        else:
            scale, power = rng.randint(8, 20), rng.choice([0.4, 0.5, 1.7, 2.0])
            ys = [round(scale * x**power) + rng.randint(-2, 2) for x in xs]
        if min(ys) > 0 and len(set(ys)) > 2:
            break
    return {"data": [[str(x), str(y)] for x, y in zip(xs, ys, strict=True)], "predict": str(xs[-1] - 1), "model": "meilleur" if level >= 3 else "lineaire"}
