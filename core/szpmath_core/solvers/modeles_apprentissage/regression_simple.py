"""Régression simple (SPEC §11.7, §12.7): the line of least squares, its quality and a
prediction, and the models that a change of variable turns into a line.

For the line: the table of deviations, products and squares, the statistics, `â` and `b̂`, the
residuals, the decomposition of the variance, `R² = r²`, the error metrics and the cloud. For an
exponential, power or logarithmic model: the change of variable, the same line on the transformed
data, the return to `y` and `R²` recomputed on `y`. The solver returns data only.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from functools import lru_cache

from sympy import Abs, Expr, Function, Integer, N, Rational, Symbol, exp, log, sqrt, srepr
from sympy.core.evalf import prec_to_dps

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import descriptive, qualite
from ...methods.decimales import Decimals, grade
from ...methods.descriptive import TIMES, Series, Stat, indexed, mean_name, number, total
from ...parsing import parse_number, parse_table
from ...trace.figures import cell, plot, sample, table, words
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val
from . import regression_multiple

PAGE = "regression-simple"
TASKS = ("droite", "linearisable")
MODELS = ("exponentiel", "puissance", "logarithmique")
MAX_ROWS = 15
MAX_EXPONENT = 40  # beyond this an exponential is no longer a number one can read
STRONG, MODERATE = Rational(8, 10), Rational(5, 10)


@lru_cache(maxsize=4096)
def _number(expr: Expr, digits: int) -> Expr:
    return N(expr, digits)


@lru_cache(maxsize=4096)
def _serialised(expr: Expr) -> str:
    return srepr(expr)


class Kept(Function):
    """The identity, around a quantity that many others are built on.

    A fit on logarithms nests the means inside the variances, those inside the coefficients and
    those inside every fitted value. The expression stays exact; wrapped, each quantity is
    evaluated and serialised once instead of every time something that contains it is.
    """

    nargs = 1

    @classmethod
    def eval(cls, x: Expr) -> Expr | None:
        return x if x.is_Rational else None

    def _eval_evalf(self, prec: int) -> Expr:
        # evalf asks for many nearby precisions: computing at the next multiple of 50 digits lets them share one result.
        return _number(self.args[0], (prec_to_dps(prec) // 50 + 1) * 50)

    def _eval_is_extended_real(self) -> bool:
        return True

    def _sympyrepr(self, printer) -> str:
        return f"Kept({_serialised(self.args[0])})"


def _kept(stat: Stat) -> Stat:
    return Stat(stat.id, Kept(stat.value))


class Written(Decimals):
    """As on the calculator: a number that is not a fraction (a logarithm, a root) is written in decimals."""

    def exact(self, expr) -> str:
        return super().exact(expr) if isinstance(expr, Rational) else self.rounded(expr)[0]


@dataclass
class Problem:
    task: str
    model: str
    xs: list[Rational]
    ys: list[Rational]
    divisor: str
    point: Rational | None

    @property
    def n(self) -> int:
        return len(self.xs)

    def transformed(self) -> tuple[list[Expr], list[Expr]]:
        """The data the line is fitted to: `(X, Y)`."""
        if self.task == "droite":
            return list(self.xs), list(self.ys)
        take_x = self.model in ("puissance", "logarithmique")
        take_y = self.model in ("exponentiel", "puissance")
        return [Kept(log(x)) if take_x else x for x in self.xs], [Kept(log(y)) if take_y else y for y in self.ys]


def _parse(input: dict) -> Problem:
    task = input.get("task", "droite")
    if task not in TASKS:
        raise InvalidInput("rs.error.task", field="task")
    model = input.get("model") or "exponentiel"
    if task == "linearisable" and model not in MODELS:
        raise InvalidInput("rs.error.model", field="model")
    divisor = input.get("divisor", "n")
    if divisor not in descriptive.DIVISORS:
        raise InvalidInput("rs.error.divisor", field="divisor")
    data = input.get("data")
    rows = parse_table(data, 2, "data", min_rows=3, max_rows=MAX_ROWS)
    places = [r for r, row in enumerate(data) if any(str(c if c is not None else "").strip() for c in row)]
    logs = [] if task == "droite" else ([0] if model != "exponentiel" else []) + ([1] if model != "logarithmique" else [])
    for r, row in zip(places, rows, strict=True):
        for c in logs:
            if row[c] <= 0:
                raise InvalidInput("rs.error.positive", field=f"data.{r}.{c}")
    typed = str(input.get("predict") or "").strip()
    point = parse_number(typed, field="predict") if typed else None
    if point is not None and task == "linearisable" and model != "exponentiel" and point <= 0:
        raise InvalidInput("rs.error.positive", field="predict")
    return Problem(task, model, [row[0] for row in rows], [row[1] for row in rows], divisor, point)


def _line(problem: Problem) -> dict:
    """The exact line of `(X, Y)`, without a trace. `a` is None when `X` is constant."""
    X, Y = problem.transformed()
    n = problem.n
    d = n if problem.divisor == "n" else n - 1
    mx, my = Kept(sum(X, Integer(0)) / n), Kept(sum(Y, Integer(0)) / n)
    cov = sum(((u - mx) * (v - my) for u, v in zip(X, Y, strict=True)), Integer(0)) / d
    vx = sum(((u - mx) ** 2 for u in X), Integer(0)) / d
    vy = sum(((v - my) ** 2 for v in Y), Integer(0)) / d
    constant_x, constant_y = len(set(problem.xs)) == 1, len(set(problem.ys)) == 1
    out = {"mx": mx, "my": my, "cov": cov, "vx": vx, "vy": vy, "a": None, "b": None, "r": None}
    if constant_x:
        return out
    out["a"] = Kept(cov / vx)
    out["b"] = Kept(my - out["a"] * mx)
    out["r"] = None if constant_y else cov / sqrt(vx * vy)
    return out


def _plain(expr: Expr) -> str:
    return str(expr.replace(Kept, lambda inner: inner))


def _predicted(problem: Problem, a: Expr, b: Expr, x: Expr) -> Expr:
    """`ŷ` at `x` with the model in the original variables."""
    if problem.task == "droite":
        return a * x + b
    if problem.model == "exponentiel":
        return exp(b) * exp(a * x)
    if problem.model == "puissance":
        return exp(b) * x**a
    return a * log(x) + b


def _r2(problem: Problem, line: dict) -> Expr | None:
    my = sum(problem.ys, Integer(0)) / problem.n
    sst = sum(((v - my) ** 2 for v in problem.ys), Integer(0))
    if sst == 0 or line["a"] is None:
        return None
    sse = sum(((y - _predicted(problem, line["a"], line["b"], x)) ** 2 for x, y in zip(problem.xs, problem.ys, strict=True)), Integer(0))
    return 1 - sse / sst


def _strength(r: Expr) -> str:
    size = Abs(r)
    if N(size - STRONG, 30) >= 0:
        return "strong"
    return "moderate" if N(size - MODERATE, 30) >= 0 else "weak"


def _deviations(step: Step, dec: Decimals, X: Series, Y: Series, mx: Stat, my: Stat) -> None:
    """The table of deviations, products and squares, with its row of sums."""
    trace = step.trace
    rows, columns_ = [], [[], [], [], [], []]
    for i in range(X.n):
        u, v = X.values[i], Y.values[i]
        du, dv = u - mx.value, v - my.value
        found = (du, dv, du * dv, du**2, dv**2)
        derivations = (
            rf"{indexed(X.name)} - {mean_name(X.name)} = {dec.exact(u)} - {number(dec, mx.value)} {dec.tail(du)}",
            rf"{indexed(Y.name)} - {mean_name(Y.name)} = {dec.exact(v)} - {number(dec, my.value)} {dec.tail(dv)}",
            rf"{number(dec, du)}{TIMES}{number(dec, dv)} {dec.tail(du * dv)}",
            rf"{number(dec, du)}^2 {dec.tail(du**2)}",
            rf"{number(dec, dv)}^2 {dec.tail(dv**2)}",
        )
        roles = ("deviation", "deviation", "product", "product", "product")
        ids = [dec.value(step, value, role, derivation) for value, role, derivation in zip(found, roles, derivations, strict=True)]
        for column, value in zip(columns_, found, strict=True):
            column.append(value)
        rows.append([cell(str(i + 1)), cell(trace.ref(X.ids[i])), cell(trace.ref(Y.ids[i])), *[cell(trace.ref(k)) for k in ids]])
    sums = []
    for column in columns_:
        value = sum(column, Integer(0))
        sums.append(dec.value(step, value, "sum", rf"{total([number(dec, v) for v in column])} {dec.tail(value)}"))
    rows.append([words("ma.table.sum"), cell(""), cell(""), *[cell(trace.ref(k)) for k in sums]])
    x, y = indexed(X.name), indexed(Y.name)
    dx, dy = rf"{x} - {mean_name(X.name)}", rf"{y} - {mean_name(Y.name)}"
    head = [cell("i"), cell(x), cell(y), cell(dx), cell(dy), cell(rf"\left({dx}\right)\left({dy}\right)"), cell(rf"\left({dx}\right)^2"), cell(rf"\left({dy}\right)^2")]
    step.add(table(head, rows, [{"row": X.n, "role": "result"}]))


def _fitted(step: Step, dec: Decimals, problem: Problem, a: Expr, b: Expr, x: Series, y: Series, written) -> qualite.Fit:
    """Fitted values and residuals of a model that is not a line in `x`. `written(i)` is the computation of `ŷ_i`."""
    trace = step.trace
    rows, fit = [], qualite.Fit([], [], [], [], None, None, None)  # type: ignore[arg-type]
    squares, absolutes = [], []
    for i in range(y.n):
        value = Kept(_predicted(problem, a, b, x.values[i]))
        e = Kept(y.values[i] - value)
        fitted_id = dec.value(step, value, "fitted", rf"\hat y_{{{i + 1}}} = {written(x.values[i])} {dec.tail(value)}", concepts=("valeur-predite",))
        e_id = dec.value(step, e, "residual", rf"e_{{{i + 1}}} = {dec.exact(y.values[i])} - {number(dec, value)} {dec.tail(e)}", concepts=("residu",))
        square_id = dec.value(step, e**2, "squared_residual")
        size = -e if N(e, 30) < 0 else e
        abs_id = dec.value(step, size, "absolute_residual")
        rows.append([cell(str(i + 1)), cell(trace.ref(y.ids[i])), cell(trace.ref(fitted_id)), cell(trace.ref(e_id)), cell(trace.ref(square_id)), cell(trace.ref(abs_id))])
        fit.fitted.append(value)
        fit.residuals.append(e)
        fit.fitted_ids.append(fitted_id)
        fit.residual_ids.append(e_id)
        squares.append(e**2)
        absolutes.append(size)
    sum_e, sse, sum_abs = (Kept(sum(column, Integer(0))) for column in (fit.residuals, squares, absolutes))
    sum_id = dec.value(step, sum_e, "sum")
    sse_id = dec.value(step, sse, "sse", rf"SSE = \sum e_i^2 = {total([dec.exact(s) for s in squares])} {dec.tail(sse, True)}", final=True, concepts=("somme-des-carres",))
    abs_id = dec.value(step, sum_abs, "sum")
    rows.append([words("ma.table.sum"), cell(""), cell(""), cell(trace.ref(sum_id)), cell(trace.ref(sse_id)), cell(trace.ref(abs_id))])
    head = [cell("i"), cell(indexed(y.name)), cell(r"\hat y_i"), cell(r"e_i = y_i - \hat y_i"), cell("e_i^2"), cell(r"\left|e_i\right|")]
    step.add(table(head, rows, [{"row": y.n, "role": "result"}]))
    fit.sum_residuals, fit.sse, fit.sum_abs = Stat(sum_id, sum_e), Stat(sse_id, sse), Stat(abs_id, sum_abs)
    return fit


def _window(values: list[Rational], extra: Rational | None = None) -> tuple[Rational, Rational]:
    low, high = min(values), max(values)
    span = high - low if high > low else Integer(2)
    if extra is not None and low - span <= extra <= high + span:
        low, high = min(low, extra), max(high, extra)
    margin = (high - low if high > low else span) * Rational(3, 20)
    return (low - margin, high + margin)


def _cloud(problem: Problem, a: Expr, b: Expr) -> dict:
    """The observations with the fitted line or curve."""
    window = {"x": _window(problem.xs, problem.point), "y": _window(problem.ys)}
    points = [{"x": x, "y": y, "role": "point"} for x, y in zip(problem.xs, problem.ys, strict=True)]
    if problem.task == "droite":
        line = {"a": N(a, 15), "b": -1, "c": N(-b, 15), "role": "constraint", "latex": r"\hat y = \hat a x + \hat b"}
        return plot("rs.figure", window, "x", "y", lines=[line], points=points)
    u, v = Symbol("x"), Symbol("y")
    curve = v - _predicted(problem, N(a, 15), N(b, 15), u)
    contours = [{"grid": sample(curve, u, v, window, 61), "levels": [0], "role": "level"}]
    return plot("rs.figure.curve", window, "x", "y", contours=contours, points=points)


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    n, task = problem.n, problem.task
    linear = task == "droite"
    dec = Written(options)
    echo = {"task": task, "model": problem.model, "data": input["data"], "divisor": problem.divisor, "predict": str(input.get("predict") or "")}
    trace = Trace(PAGE, echo, options.get("locale", "fr"))
    x, y = descriptive.columns(trace, dec, ["x", "y"], [[a, b] for a, b in zip(problem.xs, problem.ys, strict=True)])
    data_rows = [[cell(str(i + 1)), cell(trace.ref(x.ids[i])), cell(trace.ref(y.ids[i]))] for i in range(n)]
    trace.intro = [
        paragraph("rs.intro.line" if linear else f"rs.intro.{problem.model}", n=plain(n)),
        table([cell("i"), cell("x_i"), cell("y_i")], data_rows),
    ]
    line = _line(problem)

    # ----- change of variable -----
    if linear:
        X, Y = x, y
    else:
        names = {"exponentiel": ("X = x", r"Y = \ln y"), "puissance": (r"X = \ln x", r"Y = \ln y"), "logarithmique": (r"X = \ln x", "Y = y")}[problem.model]
        general = {"exponentiel": r"y = k\,e^{\alpha x} \iff \ln y = \alpha x + \ln k", "puissance": r"y = k\,x^{\alpha} \iff \ln y = \alpha \ln x + \ln k",
                   "logarithmique": r"y = \alpha \ln x + \beta"}[problem.model]
        phase = trace.phase("change", "rs.phase.change")
        step = trace.step("rs.change", phase)
        step.title = text("rs.step.change")
        step.concept("changement-de-variable")
        transformed = problem.transformed()
        ids = []
        for name, source, values in (("X", x, transformed[0]), ("Y", y, transformed[1])):
            column = []
            for i, value in enumerate(values):
                derivation = None if value == source.values[i] else rf"{name}_{{{i + 1}}} = \ln {dec.exact(source.values[i])} {dec.tail(value)}"
                column.append(dec.value(step, value, "transformed", derivation))
            ids.append(column)
        X, Y = Series("X", transformed[0], ids[0]), Series("Y", transformed[1], ids[1])
        step.add(
            paragraph(f"rs.change.{problem.model}"),
            math(general),
            math(rf"{names[0]} \qquad {names[1]}"),
            table([cell("i"), cell("x_i"), cell("y_i"), cell("X_i"), cell("Y_i")],
                  [[cell(str(i + 1)), cell(trace.ref(x.ids[i])), cell(trace.ref(y.ids[i])), cell(trace.ref(X.ids[i])), cell(trace.ref(Y.ids[i]))] for i in range(n)]),
        )

    # ----- statistics -----
    phase = trace.phase("statistics", "rs.phase.statistics")
    table_step = trace.step("rs.table", phase)
    table_step.title = text("rs.step.table")
    table_step.concept("moyenne", "covariance")
    mx = _kept(descriptive.mean(table_step, dec, X))
    my = _kept(descriptive.mean(table_step, dec, Y))
    table_step.add(paragraph("rs.table.means", x=tex(mean_name(X.name)), mx=val(mx.id), y=tex(mean_name(Y.name)), my=val(my.id)))
    _deviations(table_step, dec, X, Y, mx, my)

    step = trace.step("rs.statistics", phase)
    step.title = text("rs.step.statistics")
    step.concept("variance", "ecart-type", "covariance", "coefficient-de-correlation")
    vx = _kept(descriptive.variance(step, dec, X, mx.value, problem.divisor))
    vy = _kept(descriptive.variance(step, dec, Y, my.value, problem.divisor))
    sx = descriptive.std(step, dec, X, vx, problem.divisor)
    sy = descriptive.std(step, dec, Y, vy, problem.divisor)
    cov = _kept(descriptive.covariance(step, dec, X, Y, mx.value, my.value, problem.divisor))
    step.add(paragraph(f"rs.statistics.intro.{problem.divisor}"))
    for name, stat in ((descriptive.variance_name(X.name, problem.divisor), vx), (descriptive.variance_name(Y.name, problem.divisor), vy),
                       (descriptive.std_name(X.name, problem.divisor), sx), (descriptive.std_name(Y.name, problem.divisor), sy),
                       (descriptive.cov_name(X.name, Y.name), cov)):
        step.add(math(rf"{name} {dec.shown(trace, stat.id)}", [stat.id]))
    constant_x = len(set(problem.xs)) == 1
    r = None if constant_x or len(set(problem.ys)) == 1 else descriptive.correlation(step, dec, X, Y, cov, vx, vy, problem.divisor)
    if r is None:
        step.add(callout("warning", "rs.correlation.undefined"))
    else:
        direction = "up" if N(r.value, 30) > 0 else "down" if N(r.value, 30) < 0 else "none"
        step.add(math(rf"{descriptive.r_name(X.name, Y.name)} {dec.shown(trace, r.id)}", [r.id]))
        step.add(paragraph(f"rs.correlation.{direction}"), paragraph(f"rs.correlation.{_strength(r.value)}", r=val(r.id)))
    step.add(callout("remark", f"rs.statistics.divisor.{problem.divisor}"))
    questions = [{"id": "cov", "kind": "rs.cov", "stepId": step.id, "answerType": "number", "prompt": text("rs.q.cov", name=tex(descriptive.cov_name(X.name, Y.name))), "decomposes": False}]
    if r is not None:
        questions.append({"id": "r", "kind": "rs.r", "stepId": step.id, "answerType": "number", "prompt": text("rs.q.r"), "decomposes": False})

    trace.summary = {"n": n, "task": task, "model": None if linear else problem.model, "cov": _plain(line["cov"]), "vx": _plain(line["vx"]),
                     "r": None if r is None else _plain(r.value), "a": None, "b": None, "r2": None, "prediction": None}
    if constant_x:
        step.add(callout("warning", "rs.line.none"))
        trace.conclusion = [result("rs.conclusion.none", tone="rejected")]
        trace.questions = questions
        return trace.to_dict()

    # ----- the line -----
    phase = trace.phase("estimation", "rs.phase.estimation")
    step = trace.step("rs.line", phase)
    step.title = text("rs.step.line")
    step.concept("droite-de-regression", "moindres-carres", "coefficient-de-regression")
    a_value, b_value = line["a"], line["b"]
    X_name, Y_name = ("x", "y") if linear else ("X", "Y")
    a_id = dec.value(step, a_value, "model_coefficient", rf"\hat a = \frac{{\operatorname{{cov}}}}{{V}} = \frac{{{dec.exact(cov.value)}}}{{{dec.exact(vx.value)}}} {dec.tail(a_value, True)}", final=True, concepts=("coefficient-de-regression",))
    b_id = dec.value(step, b_value, "model_coefficient", rf"\hat b = {dec.exact(my.value)} - {number(dec, a_value)}{TIMES}{number(dec, mx.value)} {dec.tail(b_value, True)}", final=True)
    equation = rf"\hat {Y_name} = {dec.exact(a_value)}\,{X_name} {'-' if N(b_value, 30) < 0 else '+'} {dec.exact(abs(b_value))}"
    step.add(
        paragraph("rs.line.intro"),
        math(rf"\hat a = \frac{{{descriptive.cov_name(X.name, Y.name)}}}{{{descriptive.variance_name(X.name, problem.divisor)}}} {dec.shown(trace, a_id)}", [a_id]),
        math(rf"\hat b = {mean_name(Y.name)} - \hat a\,{mean_name(X.name)} {dec.shown(trace, b_id)}", [b_id]),
        math(equation),
    )
    if linear:
        direction = "up" if a_value > 0 else "down" if a_value < 0 else "flat"
        step.add(paragraph(f"rs.line.reading.{direction}", a=val(a_id)), paragraph("rs.line.intercept", b=val(b_id)), callout("alternative", "rs.line.alternative"), _cloud(problem, a_value, b_value))
    line_step = step
    questions.append({"id": "line", "kind": "rs.line", "stepId": line_step.id, "answerType": "expressions", "prompt": text("rs.q.line" if linear else "rs.q.line.transformed"),
                      "decomposes": False, "options": [{"id": "a", "latex": r"\hat a"}, {"id": "b", "latex": r"\hat b"}]})

    # ----- back to y -----
    written = None
    model_latex = equation
    if not linear:
        phase = trace.phase("return", "rs.phase.return")
        step = trace.step("rs.back", phase)
        step.title = text("rs.step.back")
        step.concept("changement-de-variable")
        if problem.model == "logarithmique":
            model_latex = rf"\hat y = {dec.exact(a_value)} \ln x {'-' if N(b_value, 30) < 0 else '+'} {dec.exact(abs(b_value))}"
            step.add(paragraph("rs.back.logarithmique"), math(model_latex))
            written = lambda v: rf"{dec.exact(a_value)}{TIMES}\ln {dec.exact(v)} {'-' if N(b_value, 30) < 0 else '+'} {dec.exact(abs(b_value))}"
        else:
            k = exp(b_value)
            k_id = dec.value(step, k, "model_coefficient", rf"k = e^{{\hat b}} = e^{{{dec.exact(b_value)}}} {dec.tail(k, True)}", final=True)
            step.add(paragraph("rs.back.exponential"), math(rf"\alpha = \hat a {dec.shown(trace, a_id)} \qquad k = e^{{\hat b}} {dec.shown(trace, k_id)}", [a_id, k_id]))
            if problem.model == "exponentiel":
                model_latex = rf"\hat y = {dec.exact(k)}\, e^{{{dec.exact(a_value)} x}}"
                base = exp(a_value)
                step.add(math(model_latex), paragraph("rs.back.base"), math(rf"\hat y = {dec.exact(k)} \times {dec.exact(base)}^{{x}}"))
                written = lambda v: rf"{dec.exact(k)}{TIMES}e^{{{dec.exact(a_value)}{TIMES}{number(dec, v)}}}"
            else:
                model_latex = rf"\hat y = {dec.exact(k)}\, x^{{{dec.exact(a_value)}}}"
                step.add(math(model_latex))
                written = lambda v: rf"{dec.exact(k)}{TIMES}{dec.exact(v)}^{{{dec.exact(a_value)}}}"

    # ----- quality -----
    phase = trace.phase("quality", "rs.phase.quality")
    step = trace.step("rs.residuals", phase)
    step.title = text("rs.step.residuals")
    step.concept("valeur-predite", "residu")
    step.add(paragraph("rs.residuals.intro"), math(model_latex + r", \qquad e_i = y_i - \hat y_i"))
    if linear:
        fit = qualite.fitted(step, dec, [b_value, a_value], [x], y)
        qualite.residual_check(step, fit)
    else:
        fit = _fitted(step, dec, problem, a_value, b_value, x, y, written)

    step = trace.step("rs.quality", phase)
    step.title = text("rs.step.quality")
    step.concept("somme-des-carres", "coefficient-de-determination", "mae", "rmse")
    y_mean = my if linear else descriptive.mean(step, dec, y)
    if linear:
        parts = qualite.decomposition(step, dec, y, y_mean, fit)
    else:
        sst = sum(((v - y_mean.value) ** 2 for v in y.values), Integer(0))
        sst_id = dec.value(step, sst, "sst", rf"SST = \sum \left(y_i - \bar y\right)^2 {dec.tail(sst, True)}", final=True, concepts=("somme-des-carres",))
        step.add(paragraph("rs.quality.original"), math(rf"SST {dec.shown(trace, sst_id)} \qquad SSE {dec.shown(trace, fit.sse.id)}", [sst_id, fit.sse.id]))
        parts = {"sst": Stat(sst_id, sst), "sse": fit.sse, "holds": False}
    fitness = qualite.determination(step, dec, parts, n, 1)
    if linear and fitness["r2"] is not None:
        step.add(paragraph("rs.quality.square", r=val(r.id), r2=val(fitness["r2"].id)))
    errors = qualite.metrics(step, dec, fit, y)
    quality_step = step
    if fitness["r2"] is not None:
        questions.append({"id": "r2", "kind": "rs.r2", "stepId": quality_step.id, "answerType": "number", "prompt": text("rs.q.r2"), "decomposes": False})
    if not linear:
        quality_step.add(_cloud(problem, a_value, b_value))

    # ----- prediction -----
    prediction: Stat | None = None
    if problem.point is not None:
        exponent = a_value * problem.point + b_value if problem.model == "exponentiel" else a_value * log(problem.point) + b_value
        if not linear and problem.model != "logarithmique" and Abs(N(exponent, 15)) > MAX_EXPONENT:
            raise InvalidInput("rs.error.far", field="predict")
        phase = trace.phase("prediction", "rs.phase.prediction")
        step = trace.step("rs.prediction", phase)
        step.title = text("rs.step.prediction")
        step.concept("prediction", "extrapolation")
        value = _predicted(problem, a_value, b_value, problem.point)
        computation = written(problem.point) if written else qualite.substituted(dec, [b_value, a_value], [problem.point])
        prediction = Stat(dec.value(step, value, "prediction", rf"\hat y_0 = {computation} {dec.tail(value, True)}", final=True, concepts=("prediction",)), value)
        step.add(paragraph("rs.prediction.intro", point=tex(f"x = {dec.exact(problem.point)}")), math(rf"\hat y_0 = {computation} {dec.shown(trace, prediction.id)}", [prediction.id]))
        inside = min(problem.xs) <= problem.point <= max(problem.xs)
        step.add(paragraph("rs.prediction.inside") if inside else callout("warning", "rs.prediction.outside"))
        questions.append({"id": "prediction", "kind": "rs.prediction", "stepId": step.id, "answerType": "number",
                          "prompt": text("rs.q.prediction", point=tex(f"x = {dec.exact(problem.point)}")), "decomposes": False})

    trace.conclusion = [result("rs.conclusion", equation=tex(model_latex))]
    if fitness["r2"] is not None:
        trace.conclusion.append(paragraph("rs.conclusion.quality", r2=val(fitness["r2"].id), rmse=val(errors["rmse"].id)))
    if prediction is not None:
        trace.conclusion.append(paragraph("rs.conclusion.prediction", value=val(prediction.id)))
    trace.summary.update(a=_plain(a_value), b=_plain(b_value), r2=_plain(fitness["r2"].value) if fitness["r2"] else None,
                         prediction=_plain(prediction.value) if prediction else None)
    trace.questions = questions
    return trace.to_dict()


# ---------------------------------------------------------------------------
# Practice: checking and generation
# ---------------------------------------------------------------------------

def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    if wrong:
        out["wrong"] = wrong
    return out


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    line = _line(problem)
    dec = Decimals()
    name = kind.removeprefix("rs.")

    if name == "line" and line["a"] is not None:
        typed = answer.get("values", {}) or {}
        verdict, wrong = grade(dec, typed, {"a": line["a"], "b": line["b"]})
        if verdict != "incorrect":
            return _verdict(verdict, "ma.check.rounding" if verdict == "valid-alternative" else None)
        swapped = grade(dec, typed, {"a": line["b"], "b": line["a"]})[0] != "incorrect"
        return _verdict(verdict, "rs.check.line.swapped" if swapped else "rs.check.line", wrong)

    expected = None
    if name == "cov":
        expected = line["cov"]
    elif name == "r":
        expected = line["r"]
    elif name == "r2":
        expected = _r2(problem, line)
    elif name == "prediction" and line["a"] is not None and problem.point is not None:
        expected = _predicted(problem, line["a"], line["b"], problem.point)
    if expected is None:
        raise InvalidInput("rs.check.unknown", field="kind")
    verdict, _ = grade(dec, {"value": answer.get("value", "")}, {"value": expected}, field="value")
    given = parse_number(str(answer.get("value", "")), field="value")
    # The other divisor: the covariance changes, `r` does not (SPEC §11.7: practice accepts both).
    other = line["cov"] * (Rational(problem.n, problem.n - 1) if problem.divisor == "n" else Rational(problem.n - 1, problem.n))
    if name == "cov" and verdict == "incorrect" and dec.compare(given, other) != "wrong":
        return _verdict("valid-alternative", f"rs.check.cov.{problem.divisor}")
    if verdict != "incorrect":
        return _verdict(verdict, "ma.check.rounding" if verdict == "valid-alternative" else None)
    if name == "r" and line["r"] is not None and dec.compare(given, line["r"] ** 2) == "correct":
        return _verdict(verdict, "rs.check.r.square", ["value"])
    return _verdict(verdict, f"rs.check.{name}", ["value"])


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: whole coefficients and residuals. Level 2: any small data. Level 3: an exponential model."""
    rng = random.Random(seed)
    if level <= 1:
        source = regression_multiple.generate(1, seed)
        return {"task": "droite", "model": "exponentiel", "data": source["data"], "divisor": "n", "predict": source["predict"][0]}
    while True:
        xs = sorted(rng.sample(range(1, 12), 6 if level == 2 else 5))
        if level == 2:
            slope, start = rng.choice([-3, -2, 2, 3, 4]), rng.randint(10, 40)
            ys = [start + slope * x + rng.randint(-4, 4) for x in xs]
        else:
            start, rate = rng.randint(2, 6), rng.choice([0.2, 0.25, 0.3])
            ys = [round(start * 2.718281828 ** (rate * x)) + rng.randint(-1, 1) for x in xs]
        if min(ys) > 0 and len(set(ys)) > 2:
            break
    return {"task": "droite" if level == 2 else "linearisable", "model": "exponentiel", "data": [[str(x), str(y)] for x, y in zip(xs, ys, strict=True)],
            "divisor": "n", "predict": str(xs[-1] - 1 if xs[-1] - 1 > xs[0] else xs[-1])}
