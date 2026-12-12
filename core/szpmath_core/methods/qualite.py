"""Fitted values, residuals and the quality of a linear model (SPEC §11.7): the table
`y_i, ŷ_i, e_i, e_i², |e_i|`, the sums of squares SST / SSR / SSE and their check, `R²`,
the adjusted `R²` and the error metrics. Works for a model that was just estimated or that
is supplied, with one or several explanatory variables.
"""

from __future__ import annotations

from dataclasses import dataclass

from sympy import Abs, Expr, Integer, sqrt

from ..trace.figures import cell, table, words
from ..trace.model import Step, callout, math, paragraph, tex, val
from .decimales import Decimals
from .descriptive import TIMES, Series, Stat, indexed, mean_name, number, total


@dataclass
class Fit:
    fitted: list[Expr]
    residuals: list[Expr]
    fitted_ids: list[str]
    residual_ids: list[str]
    sum_residuals: Stat
    sse: Stat
    sum_abs: Stat


def predict(betas: list[Expr], point: list[Expr]) -> Expr:
    return betas[0] + sum((b * x for b, x in zip(betas[1:], point, strict=True)), Integer(0))


def substituted(dec: Decimals, betas: list[Expr], point: list[Expr]) -> str:
    """`20 + 5 × 6 + 3 × 3`: the equation with the numbers in place of the variables."""
    out = dec.exact(betas[0])
    for b, x in zip(betas[1:], point, strict=True):
        out += f" {'-' if b < 0 else '+'} {dec.exact(abs(b))}{TIMES}{number(dec, x)}"
    return out


def equation(dec: Decimals, betas: list[Expr], names: list[str], left: str = r"\hat y") -> str:
    """`ŷ = 20 + 5 x_1 + 3 x_2`, coefficients in their exact writing."""
    out = dec.exact(betas[0])
    for b, name in zip(betas[1:], names, strict=True):
        out += f" {'-' if b < 0 else '+'} {dec.exact(abs(b))}\\,{name}"
    return f"{left} = {out}"


def fitted(step: Step, dec: Decimals, betas: list[Expr], xs: list[Series], y: Series) -> Fit:
    """The table of fitted values and residuals, with its row of sums."""
    trace = step.trace
    rows, values, residuals, fitted_ids, residual_ids, squares, absolutes = [], [], [], [], [], [], []
    for i in range(y.n):
        point = [s.values[i] for s in xs]
        value = predict(betas, point)
        e = y.values[i] - value
        fitted_id = dec.value(step, value, "fitted", rf"\hat y_{{{i + 1}}} = {substituted(dec, betas, point)} {dec.tail(value)}", concepts=("valeur-predite",))
        e_id = dec.value(step, e, "residual", rf"e_{{{i + 1}}} = {dec.exact(y.values[i])} - {number(dec, value)} {dec.tail(e)}", concepts=("residu",))
        square_id = dec.value(step, e**2, "squared_residual", rf"e_{{{i + 1}}}^2 = {number(dec, e)}^2 {dec.tail(e**2)}")
        abs_id = dec.value(step, Abs(e), "absolute_residual")
        rows.append([cell(str(i + 1)), cell(trace.ref(y.ids[i])), cell(trace.ref(fitted_id)), cell(trace.ref(e_id)), cell(trace.ref(square_id)), cell(trace.ref(abs_id))])
        values.append(value)
        residuals.append(e)
        fitted_ids.append(fitted_id)
        residual_ids.append(e_id)
        squares.append(e**2)
        absolutes.append(Abs(e))
    sum_e = sum(residuals, Integer(0))
    sse = sum(squares, Integer(0))
    sum_abs = sum(absolutes, Integer(0))
    sum_id = dec.value(step, sum_e, "sum", rf"\sum e_i = {total([number(dec, e) for e in residuals])} {dec.tail(sum_e)}")
    sse_id = dec.value(step, sse, "sse", rf"SSE = \sum e_i^2 = {total([dec.exact(s) for s in squares])} {dec.tail(sse, True)}", final=True, concepts=("somme-des-carres",))
    abs_id = dec.value(step, sum_abs, "sum", rf"\sum \left|e_i\right| = {total([dec.exact(a) for a in absolutes])} {dec.tail(sum_abs)}")
    rows.append([words("ma.table.sum"), cell(""), cell(""), cell(trace.ref(sum_id)), cell(trace.ref(sse_id)), cell(trace.ref(abs_id))])
    head = [cell("i"), cell(indexed(y.name)), cell(r"\hat y_i"), cell(r"e_i = y_i - \hat y_i"), cell("e_i^2"), cell(r"\left|e_i\right|")]
    step.add(table(head, rows, [{"row": y.n, "role": "result"}]))
    return Fit(values, residuals, fitted_ids, residual_ids, Stat(sum_id, sum_e), Stat(sse_id, sse), Stat(abs_id, sum_abs))


def residual_check(step: Step, fit: Fit) -> bool:
    """Says whether the residuals sum to zero, as they must for a least squares model with a constant."""
    zero = fit.sum_residuals.value == 0
    step.add(paragraph("ma.residuals.sum_zero" if zero else "ma.residuals.sum_nonzero", sum=val(fit.sum_residuals.id)))
    return zero


def decomposition(step: Step, dec: Decimals, y: Series, y_mean: Stat, fit: Fit) -> dict:
    """SST, SSR and SSE with the check `SST = SSR + SSE`. Returns the three `Stat`s and `holds`."""
    trace = step.trace
    m = y_mean.value
    sst = sum(((v - m) ** 2 for v in y.values), Integer(0))
    ssr = sum(((v - m) ** 2 for v in fit.fitted), Integer(0))
    name = mean_name(y.name)
    sst_terms = total([rf"\left({dec.exact(v)} - {number(dec, m)}\right)^2" for v in y.values], 4)
    ssr_terms = total([rf"\left({dec.rounded(v)[0]} - {number(dec, m)}\right)^2" for v in fit.fitted], 4)
    sst_id = dec.value(step, sst, "sst", rf"SST = \sum \left(y_i - {name}\right)^2 = {sst_terms} {dec.tail(sst, True)}", final=True, concepts=("somme-des-carres",))
    ssr_id = dec.value(step, ssr, "ssr", rf"SSR = \sum \left(\hat y_i - {name}\right)^2 = {ssr_terms} {dec.tail(ssr, True)}", final=True, concepts=("somme-des-carres",))
    holds = sst == ssr + fit.sse.value
    step.add(
        paragraph("ma.ss.total", mean=val(y_mean.id)),
        math(rf"SST = \sum \left(y_i - {name}\right)^2 {dec.shown(trace, sst_id)}", [sst_id]),
        paragraph("ma.ss.explained"),
        math(rf"SSR = \sum \left(\hat y_i - {name}\right)^2 {dec.shown(trace, ssr_id)}", [ssr_id]),
        paragraph("ma.ss.residual"),
        math(rf"SSE = \sum \left(y_i - \hat y_i\right)^2 = \sum e_i^2 {dec.shown(trace, fit.sse.id)}", [fit.sse.id]),
    )
    both = ssr + fit.sse.value
    step.add(math(rf"SSR + SSE {dec.tail(both, True)} {'=' if holds else r'\neq'} SST"))
    step.add(paragraph("ma.ss.holds") if holds else callout("warning", "ma.ss.fails"))
    step.add(callout("remark", "ma.ss.names"))
    return {"sst": Stat(sst_id, sst), "ssr": Stat(ssr_id, ssr), "sse": fit.sse, "holds": holds}


def determination(step: Step, dec: Decimals, parts: dict, n: int, p: int) -> dict:
    """`R²` (as `1 - SSE/SST`, and `SSR/SST` when the decomposition holds) and the adjusted `R²`.

    Returns `{"r2": Stat | None, "adjusted": Stat | None}`; None when `y` is constant or too few observations remain.
    """
    trace = step.trace
    sst, sse = parts["sst"], parts["sse"]
    if sst.value == 0:
        step.add(paragraph("ma.r2.undefined"))
        return {"r2": None, "adjusted": None}
    r2 = 1 - sse.value / sst.value
    r2_id = dec.value(step, r2, "r2", rf"R^2 = 1 - \frac{{SSE}}{{SST}} = 1 - \frac{{{dec.exact(sse.value)}}}{{{dec.exact(sst.value)}}} {dec.tail(r2, True)}", final=True, concepts=("coefficient-de-determination",))
    same = r" = \frac{SSR}{SST}" if parts["holds"] else ""
    step.add(math(rf"R^2 = 1 - \frac{{SSE}}{{SST}}{same} = 1 - \frac{{{trace.ref(sse.id)}}}{{{trace.ref(sst.id)}}} {dec.shown(trace, r2_id)}", [sse.id, sst.id, r2_id]))
    step.add(paragraph("ma.r2.reading", percent=tex(dec.rounded(100 * r2, True)[0] + r"\,\%"), r2=val(r2_id)))
    out = {"r2": Stat(r2_id, r2), "adjusted": None}
    if n - p - 1 > 0:
        adjusted = 1 - (1 - r2) * (n - 1) / (n - p - 1)
        derivation = rf"R^2_{{\text{{aj}}}} = 1 - \frac{{\left(1 - R^2\right)\left(n - 1\right)}}{{n - p - 1}} = 1 - \frac{{\left(1 - {dec.rounded(r2)[0]}\right){TIMES}{n - 1}}}{{{n - p - 1}}} {dec.tail(adjusted, True)}"
        adjusted_id = dec.value(step, adjusted, "r2_adjusted", derivation, final=True, concepts=("r2-ajuste",))
        step.add(callout("remark", "ma.r2.adjusted", value=val(adjusted_id)))
        out["adjusted"] = Stat(adjusted_id, adjusted)
    return out


def metrics(step: Step, dec: Decimals, fit: Fit, y: Series) -> dict[str, Stat]:
    """MAE, MSE and RMSE (and MAPE when no observed value is zero), as a table metric, formula, computation, value."""
    trace, n = step.trace, y.n
    mae = fit.sum_abs.value / n
    mse = fit.sse.value / n
    rmse = sqrt(mse)
    out = {
        "mae": Stat(dec.value(step, mae, "metric", rf"MAE = \frac{{{dec.exact(fit.sum_abs.value)}}}{{{n}}} {dec.tail(mae, True)}", final=True, concepts=("mae",)), mae),
        "mse": Stat(dec.value(step, mse, "metric", rf"MSE = \frac{{{dec.exact(fit.sse.value)}}}{{{n}}} {dec.tail(mse, True)}", final=True, concepts=("mse",)), mse),
        "rmse": Stat(dec.value(step, rmse, "metric", rf"RMSE = \sqrt{{MSE}} = \sqrt{{{dec.exact(mse)}}} {dec.tail(rmse, True)}", final=True, concepts=("rmse",)), rmse),
    }
    rows = [
        [cell("MAE"), cell(r"\frac{1}{n}\sum \left|e_i\right|"), cell(rf"\frac{{{trace.ref(fit.sum_abs.id)}}}{{{n}}}"), cell(trace.ref(out["mae"].id))],
        [cell("MSE"), cell(r"\frac{1}{n}\sum e_i^2"), cell(rf"\frac{{{trace.ref(fit.sse.id)}}}{{{n}}}"), cell(trace.ref(out["mse"].id))],
        [cell("RMSE"), cell(r"\sqrt{MSE}"), cell(rf"\sqrt{{{trace.ref(out['mse'].id)}}}"), cell(trace.ref(out["rmse"].id))],
    ]
    if all(v != 0 for v in y.values):
        ratios = [Abs(e / v) for e, v in zip(fit.residuals, y.values, strict=True)]
        mape = 100 * sum(ratios, Integer(0)) / n
        terms = total([rf"\left|\frac{{{dec.rounded(e)[0]}}}{{{dec.exact(v)}}}\right|" for e, v in zip(fit.residuals, y.values, strict=True)], 4)
        out["mape"] = Stat(dec.value(step, mape, "metric", rf"MAPE = \frac{{100}}{{{n}}}\left({terms}\right) {dec.tail(mape, True)}", final=True, concepts=("mape",)), mape)
        rows.append([cell("MAPE"), cell(r"\frac{100}{n}\sum \left|\frac{e_i}{y_i}\right|"), cell(r"\text{--}"), cell(trace.ref(out["mape"].id) + r"\,\%")])
    head = [words("ma.head.metric"), words("ma.head.formula"), words("ma.head.computation"), words("ma.head.value")]
    step.add(table(head, rows))
    return out
