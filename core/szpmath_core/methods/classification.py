"""Binary classification in the learning-models module (MA) (SPEC §11.7): scores and
probabilities of a logistic model, predicted classes, the confusion matrix, its metrics and
the log-loss. Shared by the logistic pages and the confusion-matrix page.

Probabilities are exact SymPy expressions (`1/(1 + e^{-z})`); only their writing is decimal.
"""

from __future__ import annotations

from dataclasses import dataclass

from sympy import Expr, Integer, N, Rational, exp, log

from ..trace.figures import cell, table, words
from ..trace.model import Step, Trace, math, paragraph, plain, val
from .decimales import Decimals
from .descriptive import TIMES, Series, Stat, indexed, number, total
from .qualite import predict, substituted

LABELS = ("VN", "FP", "FN", "VP")
HALF = Rational(1, 2)


def sigmoid(z: Expr) -> Expr:
    return 1 / (1 + exp(-z))


def is_positive_class(z: Expr, p: Expr, threshold: Expr = HALF) -> bool:
    """Class 1 when `p >= s`. With `s = 1/2` this is `z >= 0`, decided exactly so that `p = 0,5` gives class 1."""
    gap = z if threshold == HALF else p - threshold
    return bool(gap >= 0) if gap.is_Rational else bool(N(gap, 30) >= 0)


def label(real: int, predicted: int) -> str:
    return LABELS[2 * real + predicted]


@dataclass
class Scores:
    z: list[Stat]
    p: list[Stat]
    classes: list[int]
    labels: list[str]


def scores(step: Step, dec: Decimals, betas: list[Expr], xs: list[Series], y: Series | None = None, threshold: Expr = HALF, *, detail: bool = True) -> Scores:
    """The table `x_i, (y_i,) z_i, p_i, classe (, VP / VN / FP / FN)` of a logistic model.

    With `detail`, the first probability is also written out in the three calculator steps.
    """
    trace, n = step.trace, xs[0].n
    out = Scores([], [], [], [])
    rows = []
    for i in range(n):
        point = [s.values[i] for s in xs]
        z = predict(betas, point)
        p = sigmoid(z)
        z_id = dec.value(step, z, "score", rf"z_{{{i + 1}}} = {substituted(dec, betas, point)} {dec.tail(z)}", concepts=("score-lineaire",))
        p_id = dec.value(step, p, "probability", rf"p_{{{i + 1}}} = \sigma\left({dec.rounded(z)[0]}\right) = \frac{{1}}{{1 + e^{{{dec.rounded(-z)[0]}}}}} {dec.tail(p)}", concepts=("sigmoide",))
        predicted = 1 if is_positive_class(z, p, threshold) else 0
        row = [cell(str(i + 1)), *[cell(trace.ref(s.ids[i])) for s in xs]]
        if y is not None:
            row.append(cell(trace.ref(y.ids[i])))
        row += [cell(trace.ref(z_id)), cell(trace.ref(p_id)), cell(str(predicted))]
        if y is not None:
            out.labels.append(label(int(y.values[i]), predicted))
            row.append(cell(rf"\mathrm{{{out.labels[-1]}}}"))
        rows.append(row)
        out.z.append(Stat(z_id, z))
        out.p.append(Stat(p_id, p))
        out.classes.append(predicted)
    head = [cell("i"), *[cell(indexed(s.name)) for s in xs]]
    if y is not None:
        head.append(cell(indexed(y.name)))
    head += [cell("z_i"), cell(r"p_i = \sigma(z_i)"), words("ma.head.class")]
    if y is not None:
        head.append(words("ma.head.case"))
    if detail:
        z0 = out.z[0]
        step.add(
            paragraph("ma.logit.first", z=val(z0.id), p=val(out.p[0].id)),
            math(rf"e^{{-z_1}} = e^{{{dec.rounded(-z0.value)[0]}}} {dec.tail(exp(-z0.value))} \quad\longrightarrow\quad 1 + e^{{-z_1}} {dec.tail(1 + exp(-z0.value))} \quad\longrightarrow\quad p_1 = \frac{{1}}{{1 + e^{{-z_1}}}} {dec.shown(trace, out.p[0].id)}", [out.p[0].id]),
        )
    step.add(table(head, rows))
    return out


def counts(labels: list[str]) -> dict[str, int]:
    return {name: labels.count(name) for name in LABELS}


def confusion(step: Step, dec: Decimals, tally: dict[str, int], derivations: dict[str, str] | None = None) -> dict[str, str]:
    """The confusion matrix in the course's layout (rows real 0 then 1, columns predicted 0 then 1). Returns the value ids."""
    trace = step.trace
    ids = {name: dec.value(step, Integer(tally[name]), "count", (derivations or {}).get(name), style="exact", concepts=("matrice-de-confusion",)) for name in LABELS}
    entry = lambda name: cell(rf"\mathrm{{{name}}} = {trace.ref(ids[name])}")
    step.add(table(
        [cell(""), words("ma.confusion.predicted", k=plain(0)), words("ma.confusion.predicted", k=plain(1))],
        [[words("ma.confusion.real", k=plain(0)), entry("VN"), entry("FP")], [words("ma.confusion.real", k=plain(1)), entry("FN"), entry("VP")]],
    ))
    return ids


# name -> (formula, numerator labels, denominator labels)
METRICS: dict[str, tuple[str, tuple[str, ...], tuple[str, ...]]] = {
    "exactitude": (r"\frac{VP + VN}{VP + VN + FP + FN}", ("VP", "VN"), ("VP", "VN", "FP", "FN")),
    "erreur": (r"\frac{FP + FN}{VP + VN + FP + FN}", ("FP", "FN"), ("VP", "VN", "FP", "FN")),
    "precision": (r"\frac{VP}{VP + FP}", ("VP",), ("VP", "FP")),
    "rappel": (r"\frac{VP}{VP + FN}", ("VP",), ("VP", "FN")),
    "specificite": (r"\frac{VN}{VN + FP}", ("VN",), ("VN", "FP")),
    "f1": (r"\frac{2\,VP}{2\,VP + FP + FN}", ("VP", "VP"), ("VP", "VP", "FP", "FN")),
    "tfp": (r"\frac{FP}{FP + VN}", ("FP",), ("FP", "VN")),
    "tfn": (r"\frac{FN}{FN + VP}", ("FN",), ("FN", "VP")),
    "omissions": (r"\frac{FN}{FN + VN}", ("FN",), ("FN", "VN")),
}


def _written(keys: tuple[str, ...], tally: dict[str, int], ids: dict[str, str] | None = None, trace: Trace | None = None) -> str:
    """A sum of counts as written in a computation; a count that appears twice is written `2 × count`."""
    terms = []
    for key in dict.fromkeys(keys):
        shown = trace.ref(ids[key]) if trace and ids else str(tally[key])
        terms.append(rf"2{TIMES}{shown}" if keys.count(key) == 2 else shown)
    return " + ".join(terms)


def metric(tally: dict[str, int], name: str) -> Expr | None:
    """The exact value of a metric, or None when its denominator is zero."""
    _, top, bottom = METRICS[name]
    denominator = sum(tally[k] for k in bottom)
    return Rational(sum(tally[k] for k in top), denominator) if denominator else None


def metrics(step: Step, dec: Decimals, tally: dict[str, int], ids: dict[str, str], names: tuple[str, ...] = ("exactitude", "precision")) -> dict[str, Stat | None]:
    """The table metric, formula, computation, value for the metrics asked. A metric whose denominator is zero is None."""
    trace = step.trace
    out: dict[str, Stat | None] = {}
    rows = []
    for name in names:
        formula, top, bottom = METRICS[name]
        value = metric(tally, name)
        computation = rf"\frac{{{_written(top, tally, ids, trace)}}}{{{_written(bottom, tally, ids, trace)}}}"
        if value is None:
            out[name] = None
            rows.append([words(f"ma.metric.{name}"), cell(formula), cell(computation), words("ma.metric.undefined")])
            continue
        derivation = rf"\frac{{{_written(top, tally)}}}{{{_written(bottom, tally)}}} {dec.tail(value, True)}"
        value_id = dec.value(step, value, "metric", derivation, final=True, concepts=(CONCEPTS[name],))
        out[name] = Stat(value_id, value)
        rows.append([words(f"ma.metric.{name}"), cell(formula), cell(computation), cell(trace.ref(value_id))])
    head = [words("ma.head.metric"), words("ma.head.formula"), words("ma.head.computation"), words("ma.head.value")]
    step.add(table(head, rows))
    return out


CONCEPTS = {
    "exactitude": "exactitude", "erreur": "exactitude", "precision": "precision-classification", "rappel": "rappel", "specificite": "specificite",
    "f1": "score-f1", "tfp": "specificite", "tfn": "rappel", "omissions": "matrice-de-confusion",
}


def log_loss(step: Step, dec: Decimals, y: Series, probabilities: list[Stat]) -> Stat:
    """The individual losses `-ln p_i` or `-ln(1 - p_i)` in a table, and their mean `J`."""
    trace, n = step.trace, y.n
    rows, losses, ids = [], [], []
    for i, (real, p) in enumerate(zip(y.values, probabilities, strict=True)):
        inside = p.value if real == 1 else 1 - p.value
        loss = -log(inside)
        shown = dec.rounded(inside)[0]
        formula = rf"-\ln\left(p_{{{i + 1}}}\right)" if real == 1 else rf"-\ln\left(1 - p_{{{i + 1}}}\right)"
        loss_id = dec.value(step, loss, "loss", rf"\ell_{{{i + 1}}} = {formula} = -\ln\left({shown}\right) {dec.tail(loss)}", concepts=("log-loss",))
        rows.append([cell(str(i + 1)), cell(trace.ref(y.ids[i])), cell(trace.ref(p.id)), cell(formula), cell(trace.ref(loss_id))])
        losses.append(loss)
        ids.append(loss_id)
    j = sum(losses, Integer(0)) / n
    j_id = dec.value(step, j, "log_loss", rf"J = \frac{{{total([number(dec, Rational(dec.rounded(v)[0].replace('{,}', '.'))) for v in losses], 6)}}}{{{n}}} {dec.tail(j, True)}", final=True, concepts=("log-loss",))
    step.add(table([cell("i"), cell(indexed(y.name)), cell("p_i"), words("ma.head.loss_formula"), cell(r"\ell_i")], rows))
    step.add(math(rf"J = \frac{{1}}{{n}}\sum \ell_i = \frac{{1}}{{{n}}}\left({total([trace.ref(i) for i in ids], 4)}\right) {dec.shown(trace, j_id)}", [*ids[:4], j_id]))
    return Stat(j_id, j)
