"""Régression logistique with given coefficients (SPEC §11.7, §12.7).

From the coefficients of a model and a data table with the real classes (0 or 1), the trace
follows the second exercise of the test: the model, the score and probability of every
observation, the classes at a threshold, the confusion matrix and its metrics, the log-loss
against `ln 2`, the decision boundary, the odds ratios and a new observation. Probabilities are
exact expressions; only their writing is decimal. The solver returns data only.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import Integer, N, Rational, Symbol, exp, log

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import classification
from ...methods.classification import HALF, is_positive_class, sigmoid
from ...methods.decimales import Decimals, grade
from ...methods.descriptive import columns, indexed, number
from ...methods.qualite import predict, substituted
from ...parsing import parse_number, parse_table
from ...trace.figures import cell, plot, sample, table
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "regression-logistique"
MAX_VARIABLES = 3
MAX_ROWS = 20
MAX_SCORE = 40  # beyond this a probability is 0 or 1 to more digits than the engine keeps
FIRST_METRICS = ("exactitude", "precision")
OTHER_METRICS = ("erreur", "rappel", "specificite", "f1", "tfp", "tfn", "omissions")


@dataclass
class Problem:
    p: int
    betas: list[Rational]
    rows: list[list[Rational]]
    threshold: Rational
    point: list[Rational] | None

    @property
    def n(self) -> int:
        return len(self.rows)

    @property
    def names(self) -> list[str]:
        return ["x"] if self.p == 1 else [f"x_{j + 1}" for j in range(self.p)]

    def score(self, point: list[Rational]):
        return predict(self.betas, point)


def _parse(input: dict) -> Problem:
    try:
        p = int(input.get("variables", 1))
    except (TypeError, ValueError) as exc:
        raise InvalidInput("rl.error.variables", field="variables") from exc
    if not 1 <= p <= MAX_VARIABLES:
        raise InvalidInput("rl.error.variables", field="variables")
    typed = list(input.get("coefficients") or [])[: p + 1]
    typed += [""] * (p + 1 - len(typed))
    betas = [parse_number(str(c or ""), field=f"coefficients.{j}") for j, c in enumerate(typed)]
    data = input.get("data")
    rows = parse_table(data, p + 1, "data", min_rows=2, max_rows=MAX_ROWS)
    # `parse_table` skips the empty rows: the field of an error names the row as typed.
    places = [r for r, row in enumerate(data) if any(str(c if c is not None else "").strip() for c in row)]
    for r, row in zip(places, rows, strict=True):
        if row[-1] not in (0, 1):
            raise InvalidInput("rl.error.class", field=f"data.{r}.{p}")
        if abs(predict(betas, row[:-1])) > MAX_SCORE:
            raise InvalidInput("rl.error.score", field=f"data.{r}.0", params={"max": str(MAX_SCORE)})
    threshold = parse_number(str(input.get("threshold") or "0,5"), field="threshold")
    if not 0 < threshold < 1:
        raise InvalidInput("rl.error.threshold", field="threshold")
    typed_point = [str(c or "").strip() for c in (input.get("predict") or [])][:p]
    point = None
    if any(typed_point):
        typed_point += [""] * (p - len(typed_point))
        point = [parse_number(c, field=f"predict.{j}") for j, c in enumerate(typed_point)]
        if abs(predict(betas, point)) > MAX_SCORE:
            raise InvalidInput("rl.error.score", field="predict.0", params={"max": str(MAX_SCORE)})
    return Problem(p, betas, rows, threshold, point)


def _logit(threshold: Rational):
    """The score at which `p = s`: 0 for `s = 0,5`."""
    return Integer(0) if threshold == HALF else log(threshold / (1 - threshold))


def _boundary(problem: Problem) -> dict:
    """The set where `p = s`: a threshold on `x`, a line `x_2 = a x_1 + b`, a plane, or nothing."""
    c, betas = _logit(problem.threshold), problem.betas
    slopes = betas[1:]
    if not any(slopes):
        return {"kind": "none"}
    if problem.p == 1:
        return {"kind": "point", "x": (c - betas[0]) / betas[1], "above": betas[1] > 0, "variable": "x"}
    if problem.p == 2:
        if betas[2] != 0:
            return {"kind": "line", "a": -betas[1] / betas[2], "b": (c - betas[0]) / betas[2], "above": betas[2] > 0}
        return {"kind": "point", "x": (c - betas[0]) / betas[1], "above": betas[1] > 0, "variable": "x_1"}
    return {"kind": "plane"}


def _reference(problem: Problem) -> dict:
    """The exact results, without a trace (used by `check` and compared with the trace in the tests)."""
    z = [problem.score(row[:-1]) for row in problem.rows]
    p = [sigmoid(v) for v in z]
    predicted = [1 if is_positive_class(a, b, problem.threshold) else 0 for a, b in zip(z, p, strict=True)]
    real = [int(row[-1]) for row in problem.rows]
    tally = classification.counts([classification.label(y, c) for y, c in zip(real, predicted, strict=True)])
    loss = sum((-log(q if y == 1 else 1 - q) for y, q in zip(real, p, strict=True)), Integer(0)) / problem.n
    return {"z": z, "p": p, "classes": predicted, "real": real, "counts": tally, "loss": loss, "boundary": _boundary(problem)}


def _model_latex(problem: Problem, dec: Decimals, row: str = "i") -> str:
    """`z_i = β0 + β1 x_i` with the numbers of the model."""
    out = dec.exact(problem.betas[0])
    for j, beta in enumerate(problem.betas[1:], start=1):
        name = indexed(problem.names[j - 1]) if row == "i" else problem.names[j - 1]
        magnitude = dec.exact(abs(beta))
        out += rf" {'-' if beta < 0 else '+'} {magnitude}\,{name}"
    return out


def _window(values: list[Rational], extra: Rational | None = None) -> tuple[Rational, Rational]:
    low, high = min(values), max(values)
    span = high - low if high > low else Integer(2)
    if extra is not None and low - span <= extra <= high + span:
        low, high = min(low, extra), max(high, extra)
        span = max(high - low, span)
    margin = span * Rational(3, 20)
    return (low - margin, high + margin)


def _figure(problem: Problem, boundary: dict) -> dict:
    """The observations, one role per real class, with the boundary (and the sigmoid with one variable)."""
    real = [int(row[-1]) for row in problem.rows]
    role = ["optimum" if y == 1 else "point" for y in real]
    xs = [row[0] for row in problem.rows]
    if problem.p == 1:
        at = Rational(str(N(boundary["x"], 12))) if boundary["kind"] == "point" else None
        window = {"x": _window(xs, at), "y": (Rational(-1, 5), Rational(6, 5))}
        x, y = Symbol("x"), Symbol("y")
        curve = y - sigmoid(problem.betas[0] + problem.betas[1] * x)
        lines = []
        if at is not None:
            lines.append({"a": 1, "b": 0, "c": at, "role": "constraint", "latex": r"x = x^*"})
        return plot(
            "rl.figure.curve", window, "x", "y", lines=lines,
            contours=[{"grid": sample(curve, x, y, window, 61), "levels": [0], "role": "level"}],
            points=[{"x": row[0], "y": row[1], "role": role[i]} for i, row in enumerate(problem.rows)],
        )
    window = {"x": _window(xs), "y": _window([row[1] for row in problem.rows])}
    lines = []
    if boundary["kind"] != "none":
        lines.append({"a": problem.betas[1], "b": problem.betas[2], "c": _logit(problem.threshold) - problem.betas[0], "role": "constraint", "latex": r"p = s"})
    return plot(
        "rl.figure.plane", window, "x_1", "x_2", lines=lines,
        points=[{"x": row[0], "y": row[1], "role": role[i]} for i, row in enumerate(problem.rows)],
    )


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    n, p, s = problem.n, problem.p, problem.threshold
    dec = Decimals(options)
    echo = {"variables": p, "coefficients": list(input.get("coefficients") or []), "data": input["data"],
            "threshold": str(input.get("threshold") or "0,5"), "predict": list(input.get("predict") or [])}
    trace = Trace(PAGE, echo, options.get("locale", "fr"))
    series = columns(trace, dec, [*problem.names, "y"], problem.rows)
    xs, y = series[:-1], series[-1]
    betas = [dec.value(trace, b, "data", style="exact") for b in problem.betas]
    threshold = dec.value(trace, s, "data", style="exact")

    data_rows = [[cell(str(i + 1)), *[cell(trace.ref(column.ids[i])) for column in series]] for i in range(n)]
    trace.intro = [
        paragraph("rl.intro", n=plain(n), count=plain(p), threshold=val(threshold)),
        table([cell("i"), *[cell(indexed(column.name)) for column in series]], data_rows),
    ]

    # ----- the model -----
    phase = trace.phase("model", "rl.phase.model")
    model_step = trace.step("rl.model", phase)
    model_step.title = text("rl.step.model")
    model_step.concept("regression-logistique", "score-lineaire", "sigmoide")
    general = r"z_i = \beta_0 + " + " + ".join(rf"\beta_{j + 1}\,{indexed(x.name)}" for j, x in enumerate(xs))
    written = " \\qquad ".join(rf"\beta_{j} = {trace.ref(b)}" for j, b in enumerate(betas))
    model_step.add(
        paragraph("rl.model.intro"),
        math(rf"{general} \qquad p_i = \sigma(z_i) = \frac{{1}}{{1 + e^{{-z_i}}}}"),
        math(written, betas),
        paragraph("rl.model.numbers"),
        math(rf"z_i = {_model_latex(problem, dec)}"),
        paragraph("rl.model.rule", threshold=val(threshold)),
        callout("alternative", "rl.model.names"),
    )

    odds_step = model_step.child("rl.odds")
    odds_step.title = text("rl.step.odds")
    odds_step.collapsed = True
    odds_step.concept("cote", "rapport-de-cotes")
    odds_step.add(paragraph("rl.odds.intro"), math(r"\frac{p}{1 - p} = e^{z}"))
    odds = []
    for j, x in enumerate(xs, start=1):
        beta = problem.betas[j]
        ratio = exp(beta)
        change = (ratio - 1) * 100
        ratio_id = dec.value(odds_step, ratio, "odds_ratio", rf"e^{{\beta_{j}}} = e^{{{dec.exact(beta)}}} {dec.tail(ratio)}", final=True, concepts=("rapport-de-cotes",))
        change_id = dec.value(odds_step, change, "odds_change", rf"\left(e^{{\beta_{j}}} - 1\right) \times 100 {dec.tail(change, True)}", final=True)
        magnitude = dec.value(odds_step, abs(change), "odds_change", final=True)
        direction = "zero" if beta == 0 else "up" if beta > 0 else "down"
        odds_step.add(
            math(rf"e^{{\beta_{j}}} = e^{{{dec.exact(beta)}}} {dec.shown(trace, ratio_id)} \qquad \left(e^{{\beta_{j}}} - 1\right) \times 100 {dec.shown(trace, change_id)}", [ratio_id, change_id]),
            paragraph(f"rl.odds.{direction}{'' if p > 1 else '.single'}", name=tex(x.name), ratio=val(ratio_id), change=val(magnitude)),
        )
        odds.append(ratio)
    odds_step.add(callout("warning", "rl.odds.warning"))

    # ----- scores and classes -----
    phase = trace.phase("classes", "rl.phase.classes")
    scores_step = trace.step("rl.scores", phase)
    scores_step.title = text("rl.step.scores")
    scores_step.concept("score-lineaire", "sigmoide", "seuil-de-decision")
    scores_step.add(paragraph("rl.scores.intro", threshold=val(threshold)))
    found = classification.scores(scores_step, dec, problem.betas, xs, y, s)
    at_threshold = [i + 1 for i, (z, q) in enumerate(zip(found.z, found.p, strict=True)) if s == HALF and z.value == 0 or q.value == s]
    if at_threshold:
        scores_step.add(callout("remark", "rl.scores.limit", rows=plain(", ".join(map(str, at_threshold))), count=plain(len(at_threshold))))

    # ----- evaluation -----
    phase = trace.phase("evaluation", "rl.phase.evaluation")
    confusion_step = trace.step("rl.confusion", phase)
    confusion_step.title = text("rl.step.confusion")
    confusion_step.concept("matrice-de-confusion", "exactitude", "precision-classification")
    tally = classification.counts(found.labels)
    confusion_step.add(paragraph("rl.confusion.intro"))
    count_ids = classification.confusion(confusion_step, dec, tally)
    confusion_step.add(paragraph("rl.confusion.total", total=plain(n)))
    metrics = classification.metrics(confusion_step, dec, tally, count_ids, FIRST_METRICS)
    others = confusion_step.child("rl.metrics_more")
    others.title = text("rl.step.metrics_more")
    others.collapsed = True
    others.concept("rappel", "specificite", "score-f1")
    metrics.update(classification.metrics(others, dec, tally, count_ids, OTHER_METRICS))

    loss_step = trace.step("rl.logloss", phase)
    loss_step.title = text("rl.step.logloss")
    loss_step.concept("log-loss")
    loss_step.add(paragraph("rl.logloss.intro"), math(r"J = -\frac{1}{n}\sum \left[ y_i \ln p_i + (1 - y_i) \ln(1 - p_i) \right]"))
    loss = classification.log_loss(loss_step, dec, y, found.p)
    reference_id = dec.value(loss_step, log(2), "log_loss", rf"\ln 2 {dec.tail(log(2), True)}", final=True)
    better = bool(N(log(2) - loss.value, 30) > 0)
    loss_step.add(paragraph("rl.logloss.better" if better else "rl.logloss.worse", loss=val(loss.id), reference=val(reference_id)))

    # ----- decision boundary -----
    phase = trace.phase("boundary", "rl.phase.boundary")
    boundary_step = trace.step("rl.boundary", phase)
    boundary_step.title = text("rl.step.boundary")
    boundary_step.concept("frontiere-de-decision", "seuil-de-decision")
    c = _logit(s)
    boundary = _boundary(problem)
    if s == HALF:
        boundary_step.add(paragraph("rl.boundary.half"))
    else:
        logit_id = dec.value(boundary_step, c, "score", rf"z = \ln\left(\frac{{s}}{{1 - s}}\right) = \ln\left(\frac{{{dec.exact(s)}}}{{{dec.exact(1 - s)}}}\right) {dec.tail(c)}")
        boundary_step.add(paragraph("rl.boundary.threshold", threshold=val(threshold)), math(rf"z = \ln\left(\frac{{s}}{{1 - s}}\right) {dec.shown(trace, logit_id)}", [logit_id]))
    level = r"0" if s == HALF else dec.rounded(c)[0]
    equation = rf"{_model_latex(problem, dec, 'x')} = {level}"
    boundary_step.add(math(equation))
    boundary_ids: dict[str, str] = {}
    side = r"\ge" if boundary.get("above") else r"\le"
    if boundary["kind"] == "none":
        boundary_step.add(callout("warning", "rl.boundary.none"))
    elif boundary["kind"] == "point":
        x_star, name = boundary["x"], boundary["variable"]
        slope = problem.betas[1]
        derivation = rf"{name}^* = \frac{{{level} - {number(dec, problem.betas[0])}}}{{{dec.exact(slope)}}} {dec.tail(x_star, True)}"
        boundary_ids["x"] = dec.value(boundary_step, x_star, "boundary", derivation, final=True, concepts=("frontiere-de-decision",))
        boundary_step.add(
            math(rf"{name}^* {dec.shown(trace, boundary_ids['x'])}", [boundary_ids["x"]]),
            paragraph("rl.boundary.point", side=tex(rf"{name} {side} {name}^*"), value=val(boundary_ids["x"])),
        )
    elif boundary["kind"] == "line":
        a, b = boundary["a"], boundary["b"]
        boundary_ids["a"] = dec.value(boundary_step, a, "boundary", rf"a = -\frac{{\beta_1}}{{\beta_2}} = -\frac{{{dec.exact(problem.betas[1])}}}{{{dec.exact(problem.betas[2])}}} {dec.tail(a, True)}", final=True)
        boundary_ids["b"] = dec.value(boundary_step, b, "boundary", rf"b = \frac{{{level} - {number(dec, problem.betas[0])}}}{{{dec.exact(problem.betas[2])}}} {dec.tail(b, True)}", final=True)
        boundary_step.add(
            paragraph("rl.boundary.solve"),
            math(rf"x_2 = a\,x_1 + b \qquad a {dec.shown(trace, boundary_ids['a'])} \qquad b {dec.shown(trace, boundary_ids['b'])}", [boundary_ids["a"], boundary_ids["b"]]),
            paragraph("rl.boundary.line", side=tex(rf"x_2 {side} a\,x_1 + b")),
        )
    else:
        boundary_step.add(paragraph("rl.boundary.plane"))
    if p <= 2:
        boundary_step.add(_figure(problem, boundary), paragraph("rl.figure.reading.curve" if p == 1 else "rl.figure.reading.plane"))

    # ----- a new observation -----
    prediction = None
    if problem.point is not None:
        phase = trace.phase("prediction", "rl.phase.prediction")
        step = trace.step("rl.prediction", phase)
        step.title = text("rl.step.prediction")
        step.concept("prediction", "extrapolation")
        z0 = problem.score(problem.point)
        p0 = sigmoid(z0)
        given = ",\\ ".join(f"{x.name} = {dec.exact(v)}" for x, v in zip(xs, problem.point, strict=True))
        z_id = dec.value(step, z0, "score", rf"z_0 = {substituted(dec, problem.betas, problem.point)} {dec.tail(z0)}", concepts=("score-lineaire",))
        p_id = dec.value(step, p0, "probability", rf"p_0 = \frac{{1}}{{1 + e^{{{dec.rounded(-z0)[0]}}}}} {dec.tail(p0, True)}", final=True, concepts=("sigmoide",))
        predicted = 1 if is_positive_class(z0, p0, s) else 0
        step.add(
            paragraph("rl.prediction.intro", point=tex(given)),
            math(rf"z_0 = {substituted(dec, problem.betas, problem.point)} {dec.shown(trace, z_id)}", [z_id]),
            math(rf"p_0 = \sigma(z_0) {dec.shown(trace, p_id)}", [p_id]),
            paragraph(f"rl.prediction.class{predicted}", p=val(p_id), threshold=val(threshold)),
        )
        outside = [x.name for x, v in zip(xs, problem.point, strict=True) if not min(x.values) <= v <= max(x.values)]
        if outside:
            step.add(callout("warning", "rl.prediction.outside", names=tex(",\\ ".join(outside)), count=plain(len(outside))))
        prediction = (p_id, predicted, p0, step)

    trace.conclusion = [result("rl.conclusion", model=tex(rf"p = \sigma\left({_model_latex(problem, dec, 'x')}\right)"))]
    trace.conclusion.append(paragraph("rl.conclusion.quality", accuracy=val(metrics["exactitude"].id), loss=val(loss.id)))
    if "x" in boundary_ids:
        trace.conclusion.append(paragraph("rl.conclusion.point", star=tex(boundary["variable"] + "^*"), value=val(boundary_ids["x"])))
    elif boundary_ids:
        trace.conclusion.append(paragraph("rl.conclusion.line", a=val(boundary_ids["a"]), b=val(boundary_ids["b"])))
    if prediction is not None:
        trace.conclusion.append(paragraph(f"rl.conclusion.prediction{prediction[1]}", p=val(prediction[0])))

    trace.summary = {
        "n": n, "p": p, "z": [str(v.value) for v in found.z], "probabilities": [str(v.value) for v in found.p],
        "classes": found.classes, "counts": tally, "loss": str(loss.value), "better": better,
        "boundary": {k: (v if isinstance(v, (str, bool)) else str(v)) for k, v in boundary.items()},
        "odds": [str(v) for v in odds],
        "prediction": {"probability": str(prediction[2]), "class": prediction[1]} if prediction else None,
    }

    trace.questions = [
        {"id": "score", "kind": "rl.score", "stepId": scores_step.id, "answerType": "expressions", "prompt": text("rl.q.score"), "decomposes": False,
         "options": [{"id": "z", "latex": "z_1"}, {"id": "p", "latex": "p_1"}]},
        {"id": "classes", "kind": "rl.classes", "stepId": scores_step.id, "answerType": "choices", "prompt": text("rl.q.classes", threshold=tex(dec.exact(s))), "decomposes": False,
         "options": [{"id": str(i), "latex": rf"i = {i + 1}"} for i in range(n)]},
        {"id": "counts", "kind": "rl.counts", "stepId": confusion_step.id, "answerType": "expressions", "prompt": text("rl.q.counts"), "decomposes": False,
         "options": [{"id": name.lower(), "latex": rf"\mathrm{{{name}}}"} for name in classification.LABELS]},
        {"id": "logloss", "kind": "rl.logloss", "stepId": loss_step.id, "answerType": "number", "prompt": text("rl.q.logloss"), "decomposes": False},
    ]
    if boundary["kind"] == "point":
        trace.questions.append({"id": "boundary", "kind": "rl.boundary.point", "stepId": boundary_step.id, "answerType": "number",
                                "prompt": text("rl.q.boundary.point", star=tex(boundary["variable"] + "^*")), "decomposes": False})
    elif boundary["kind"] == "line":
        trace.questions.append({"id": "boundary", "kind": "rl.boundary.line", "stepId": boundary_step.id, "answerType": "expressions", "prompt": text("rl.q.boundary.line"),
                                "decomposes": False, "options": [{"id": "a", "latex": "a"}, {"id": "b", "latex": "b"}]})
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


def _graded(typed: dict, expected: dict, note: str, field: str = "values") -> dict:
    verdict, wrong = grade(Decimals(), typed, expected, field=field)
    if verdict == "incorrect":
        return _verdict(verdict, note, wrong)
    return _verdict(verdict, "ma.check.rounding" if verdict == "valid-alternative" else None)


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    reference = _reference(problem)
    typed = answer.get("values", {}) or {}

    if kind == "rl.score":
        out = _graded(typed, {"z": reference["z"][0], "p": reference["p"][0]}, "rl.check.score")
        if out["verdict"] == "incorrect" and out["wrong"] == ["p"]:
            out["noteKey"] = "rl.check.score.sigmoid"
        return out

    if kind == "rl.classes":
        selected = {str(i) for i in answer.get("selected", []) or []}
        expected = {str(i) for i, c in enumerate(reference["classes"]) if c == 1}
        if selected == expected:
            return _verdict("correct")
        return _verdict("incorrect", "rl.check.classes.extra" if selected - expected else "rl.check.classes.missing", sorted(selected ^ expected, key=int))

    if kind == "rl.counts":
        tally = {name.lower(): reference["counts"][name] for name in classification.LABELS}
        given = {key: parse_number(str(typed.get(key, "")), field=f"values.{key}") for key in tally}
        wrong = [key for key in tally if given[key] != tally[key]]
        if not wrong:
            return _verdict("correct")
        if sum(given.values()) != problem.n:
            return _verdict("incorrect", "rl.check.counts.total", wrong)
        if given["fp"] == tally["fn"] and given["fn"] == tally["fp"]:
            return _verdict("incorrect", "rl.check.counts.swapped", wrong)
        return _verdict("incorrect", "rl.check.counts", wrong)

    boundary = reference["boundary"]
    if kind == "rl.boundary.line" and boundary["kind"] == "line":
        return _graded(typed, {"a": boundary["a"], "b": boundary["b"]}, "rl.check.boundary")

    if kind == "rl.logloss":
        out = _graded({"value": answer.get("value", "")}, {"value": reference["loss"]}, "rl.check.logloss", field="value")
        if out["verdict"] == "incorrect" and Decimals().compare(parse_number(str(answer.get("value", "")), field="value"), reference["loss"] / log(10)) != "wrong":
            out["noteKey"] = "rl.check.logloss.log10"
    elif kind == "rl.boundary.point" and boundary["kind"] == "point":
        out = _graded({"value": answer.get("value", "")}, {"value": boundary["x"]}, "rl.check.boundary", field="value")
    else:
        raise InvalidInput("rl.check.unknown", field="kind")
    if "wrong" in out:
        out["wrong"] = ["value"]
    return out


def _decimal(value: Rational) -> str:
    """A generator number with at most one decimal, written as typed in French."""
    if value.is_integer:
        return str(int(value))
    tenths = int(value * 10)
    return f"{'-' if tenths < 0 else ''}{abs(tenths) // 10},{abs(tenths) % 10}"


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """A model whose boundary crosses the data, with a few observations of the other class."""
    rng = random.Random(seed)
    p = 1 if level <= 1 else 2
    n = 5 if level <= 1 else 6 if level == 2 else 7
    while True:
        slopes = [Rational(rng.choice([5, 8, 10, 15] if level <= 1 else [-10, -8, -5, 5, 8, 10, 15]), 10) for _ in range(p)]
        columns_ = [[Integer(rng.randint(1, 9)) for _ in range(n)] for _ in range(p)]
        middle = [Integer(rng.randint(3, 7)) for _ in range(p)]
        shift = Rational(rng.choice([-5, -3, 3, 5]), 10)
        constant = -sum((b * m for b, m in zip(slopes, middle, strict=True)), Integer(0)) + shift
        betas = [constant, *slopes]
        z = [predict(betas, [column[i] for column in columns_]) for i in range(n)]
        if max(abs(v) for v in z) > 6 or any(max(column) - min(column) < 3 for column in columns_):
            continue
        y = [1 if v >= 0 else 0 for v in z]
        if not 2 <= sum(y) <= n - 2:
            continue
        for i in rng.sample(range(n), 1 if level <= 2 else 2):
            y[i] = 1 - y[i]
        if len(set(y)) < 2:
            continue
        point = [rng.randint(int(min(column)), int(max(column))) for column in columns_]
        return {
            "variables": p,
            "coefficients": [_decimal(b) for b in betas],
            "data": [[*[str(column[i]) for column in columns_], str(y[i])] for i in range(n)],
            "threshold": "0,5",
            "predict": [str(v) for v in point],
        }
