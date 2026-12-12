"""Qualité et comparaison de modèles (SPEC §11.7, §12.7).

One or two linear models are supplied for a data table (the second possibly by its SSE only,
as software output). For each one the trace gives the fitted values and residuals, the
decomposition of the variance and whether it holds, `R²`, the error metrics and the first
normal equation; then it compares the models and predicts with the one kept. The solver
returns data only.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import Integer, Rational, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import descriptive, qualite
from ...methods.decimales import Decimals, grade
from ...methods.descriptive import Stat
from ...parsing import parse_number, parse_table
from ...trace.figures import cell, table, words
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val
from . import regression_multiple

PAGE = "qualite-modeles"
MAX_VARIABLES = 3
MAX_ROWS = 20
ASKED_RESIDUALS = 6


@dataclass
class Model:
    betas: list[Rational] | None  # None for a model given by its SSE alone
    used: list[int]  # indices (from 0) of the explanatory variables of the model
    sse: Rational | None = None

    @property
    def count(self) -> int:
        return len(self.used)


@dataclass
class Problem:
    p: int
    rows: list[list[Rational]]
    models: list[Model]
    point: list[Rational] | None

    @property
    def n(self) -> int:
        return len(self.rows)

    @property
    def names(self) -> list[str]:
        return ["x"] if self.p == 1 else [f"x_{j + 1}" for j in range(self.p)]


def _typed(value: object) -> str:
    return str(value if value is not None else "").strip()


def _model(given: dict, index: int, p: int) -> Model:
    base = f"models.{index}"
    if index == 1 and "sse" in given:
        sse = parse_number(_typed(given.get("sse")), field=f"{base}.sse")
        if sse < 0:
            raise InvalidInput("qm.error.sse", field=f"{base}.sse")
        count = parse_number(_typed(given.get("count")) or str(p), field=f"{base}.count")
        if not count.is_integer or not 0 <= count <= MAX_VARIABLES:
            raise InvalidInput("qm.error.count", field=f"{base}.count")
        return Model(None, list(range(int(count))), sse)
    typed = [_typed(c) for c in (given.get("coefficients") or [])][: p + 1]
    typed += [""] * (p + 1 - len(typed))
    betas = [parse_number(typed[0], field=f"{base}.coefficients.0")]
    used = []
    for j in range(1, p + 1):
        if typed[j]:  # an empty coefficient means the variable is not in the model
            used.append(j - 1)
        betas.append(parse_number(typed[j], field=f"{base}.coefficients.{j}") if typed[j] else Integer(0))
    return Model(betas, used)


def _parse(input: dict) -> Problem:
    try:
        p = int(input.get("variables", 1))
    except (TypeError, ValueError) as exc:
        raise InvalidInput("qm.error.variables", field="variables") from exc
    if not 1 <= p <= MAX_VARIABLES:
        raise InvalidInput("qm.error.variables", field="variables")
    rows = parse_table(input.get("data"), p + 1, "data", min_rows=2, max_rows=MAX_ROWS)
    given = list(input.get("models") or [{}])[:2]
    models = [_model(model or {}, index, p) for index, model in enumerate(given)]
    typed = [_typed(c) for c in (input.get("predict") or [])][:p]
    point = None
    if any(typed):
        typed += [""] * (p - len(typed))
        point = [parse_number(c, field=f"predict.{j}") for j, c in enumerate(typed)]
    return Problem(p, rows, models, point)


def _measures(problem: Problem, model: Model) -> dict:
    """The exact quality of one model, without a trace."""
    n = problem.n
    ys = [row[-1] for row in problem.rows]
    mean = sum(ys, Integer(0)) / n
    sst = sum(((v - mean) ** 2 for v in ys), Integer(0))
    out: dict = {"sst": sst, "residuals": None}
    if model.betas is None:
        out["sse"] = model.sse
    else:
        out["residuals"] = [row[-1] - qualite.predict(model.betas, row[:-1]) for row in problem.rows]
        out["sse"] = sum((e**2 for e in out["residuals"]), Integer(0))
    out["r2"] = 1 - out["sse"] / sst if sst != 0 else None
    freedom = n - model.count - 1
    out["adjusted"] = 1 - (1 - out["r2"]) * (n - 1) / freedom if out["r2"] is not None and freedom > 0 else None
    out["rmse"] = sqrt(out["sse"] / n)
    return out


def _kept(problem: Problem, measures: list[dict]) -> tuple[int | None, str]:
    """Which model is kept (None for a tie) and the criterion that decided."""
    if len(measures) == 1:
        return 0, "single"
    first, second = measures
    if problem.models[0].count != problem.models[1].count and first["adjusted"] is not None and second["adjusted"] is not None:
        a, b = first["adjusted"], second["adjusted"]
        return (None if a == b else 0 if a > b else 1), "adjusted"
    a, b = first["sse"], second["sse"]
    return (None if a == b else 0 if a < b else 1), "sse"


def _equation(dec: Decimals, problem: Problem, model: Model, name: str = r"\hat y") -> str:
    betas = [model.betas[0], *[model.betas[j + 1] for j in model.used]]
    return qualite.equation(dec, betas, [problem.names[j] for j in model.used], name)


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    n, p = problem.n, problem.p
    dec = Decimals(options)
    echo = {"variables": p, "data": input["data"], "models": input.get("models"), "predict": list(input.get("predict") or [])}
    trace = Trace(PAGE, echo, options.get("locale", "fr"))
    series = descriptive.columns(trace, dec, [*problem.names, "y"], problem.rows)
    xs, y = series[:-1], series[-1]
    two = len(problem.models) == 2

    data_rows = [[cell(str(i + 1)), *[cell(trace.ref(s.ids[i])) for s in series]] for i in range(n)]
    trace.intro = [
        paragraph("qm.intro.two" if two else "qm.intro.one", n=plain(n)),
        table([cell("i"), *[cell(descriptive.indexed(s.name)) for s in series]], data_rows),
        math(_equation(dec, problem, problem.models[0], r"M_1 :\ \hat y")),
    ]
    if two and problem.models[1].betas is not None:
        trace.intro.append(math(_equation(dec, problem, problem.models[1], r"M_2 :\ \hat y")))

    mean: Stat | None = None
    sst: Stat | None = None
    sse_ids: list[str] = []
    r2_ids: list[str | None] = []
    adjusted_ids: list[str | None] = []
    fits: list = []
    steps: dict[str, str] = {}
    for index, model in enumerate(problem.models):
        label = f"M_{index + 1}"
        phase = trace.phase(f"model{index + 1}", f"qm.phase.model{index + 1}" if two else "qm.phase.model")
        if model.betas is None:
            step = trace.step("qm.r2", phase)
            step.title = text("qm.step.r2")
            step.concept("coefficient-de-determination", "somme-des-carres")
            sse = Stat(dec.value(step, model.sse, "sse", style="exact"), model.sse)
            step.add(paragraph("qm.given.sse", sse=val(sse.id), count=plain(model.count)))
            fitness = qualite.determination(step, dec, {"sst": sst, "sse": sse, "holds": False}, n, model.count)
            sse_ids.append(sse.id)
            fits.append(None)
        else:
            step = trace.step("qm.fitted", phase)
            step.title = text("qm.step.fitted")
            step.concept("valeur-predite", "residu")
            step.add(paragraph("qm.fitted.intro"), math(_equation(dec, problem, model) + r", \qquad e_i = y_i - \hat y_i"))
            fit = qualite.fitted(step, dec, model.betas, xs, y)
            zero = qualite.residual_check(step, fit)
            if not zero:
                step.add(callout("remark", "qm.fitted.rounded"))
            fits.append(fit)
            steps.setdefault("fitted", step.id)

            step = trace.step("qm.decomposition", phase)
            step.title = text("qm.step.decomposition")
            step.concept("somme-des-carres", "moindres-carres")
            if mean is None:
                mean = descriptive.mean(step, dec, y)
            parts = qualite.decomposition(step, dec, y, mean, fit)
            sst = sst or parts["sst"]
            steps.setdefault("sse", step.id)

            step = trace.step("qm.r2", phase)
            step.title = text("qm.step.r2")
            step.concept("coefficient-de-determination", "r2-ajuste")
            fitness = qualite.determination(step, dec, parts, n, model.count)
            sse_ids.append(fit.sse.id)
        steps.setdefault("r2", step.id)
        r2_ids.append(fitness["r2"].id if fitness["r2"] else None)
        adjusted_ids.append(fitness["adjusted"].id if fitness["adjusted"] else None)
        if fitness["r2"] is not None and fitness["r2"].value < 0:
            step.add(callout("warning", "qm.r2.negative"))
        if model.betas is None:
            continue

        step = trace.step("qm.metrics", phase)
        step.title = text("qm.step.metrics")
        step.concept("mae", "mse", "rmse")
        step.add(paragraph("qm.metrics.intro"))
        errors = qualite.metrics(step, dec, fits[-1], y)
        step.add(paragraph("qm.metrics.reading", rmse=val(errors["rmse"].id), mae=val(errors["mae"].id), model=tex(label)))

        step = trace.step("qm.normal_equation", phase)
        step.title = text("qm.step.normal_equation")
        step.concept("equations-normales")
        sums = []
        for s in series:
            total = sum(s.values, Integer(0))
            sums.append(Stat(dec.value(step, total, "sum", rf"\sum {descriptive.indexed(s.name)} = {descriptive.total([descriptive.number(dec, v) for v in s.values])} {dec.tail(total)}"), total))
        right = n * model.betas[0] + sum((model.betas[j + 1] * sums[j].value for j in model.used), Integer(0))
        written = rf"{n}{descriptive.TIMES}{descriptive.number(dec, model.betas[0])}"
        for j in model.used:
            written += rf" + {descriptive.number(dec, model.betas[j + 1])}{descriptive.TIMES}{trace.ref(sums[j].id)}"
        right_id = dec.value(step, right, "sum", rf"n\beta_0 + \sum_j \beta_j \sum_i x_{{ij}} {dec.tail(right)}")
        general = r"\sum y_i = n\,\beta_0" + "".join(rf" + \beta_{j + 1}\sum {descriptive.indexed(problem.names[j])}" for j in model.used)
        holds = right == sums[-1].value
        step.add(
            paragraph("qm.normal.intro"),
            math(general),
            math(rf"{written} {dec.shown(trace, right_id)} \qquad \sum y_i {dec.shown(trace, sums[-1].id)}", [right_id, sums[-1].id]),
            paragraph("qm.normal.holds" if holds else "qm.normal.fails"),
        )

    # ----- comparison -----
    measures = [_measures(problem, model) for model in problem.models]
    kept, criterion = _kept(problem, measures)
    kept_step = None
    if two:
        phase = trace.phase("comparison", "qm.phase.comparison")
        step = trace.step("qm.comparison", phase)
        step.title = text("qm.step.comparison")
        step.concept("somme-des-carres", "r2-ajuste", "rmse")
        kept_step = step.id
        rows = []
        for index, (model, m) in enumerate(zip(problem.models, measures, strict=True)):
            rmse_id = dec.value(step, m["rmse"], "metric", rf"RMSE = \sqrt{{\frac{{{dec.exact(m['sse'])}}}{{{n}}}}} {dec.tail(m['rmse'], True)}", final=True, concepts=("rmse",))
            missing = words("qm.table.undefined")
            rows.append([
                cell(f"M_{index + 1}"), cell(str(model.count)), cell(trace.ref(sse_ids[index])),
                cell(trace.ref(r2_ids[index])) if r2_ids[index] else missing,
                cell(trace.ref(adjusted_ids[index])) if adjusted_ids[index] else missing,
                cell(trace.ref(rmse_id)),
            ])
        head = [words("qm.table.model"), words("qm.table.variables"), cell("SSE"), cell("R^2"), cell(r"R^2_{\text{aj}}"), cell("RMSE")]
        step.add(table(head, rows, [{"row": kept, "role": "result"}] if kept is not None else None))
        step.add(paragraph(f"qm.rule.{criterion}"))
        step.add(paragraph("qm.comparison.tie") if kept is None else paragraph("qm.comparison.kept", model=tex(f"M_{kept + 1}")))

    # ----- prediction -----
    prediction: Stat | None = None
    if problem.point is not None:
        phase = trace.phase("prediction", "qm.phase.prediction")
        step = trace.step("qm.prediction", phase)
        step.title = text("qm.step.prediction")
        step.concept("prediction", "extrapolation")
        chosen = kept if kept is not None else 0
        model = problem.models[chosen]
        if model.betas is None:
            step.add(callout("warning", "qm.prediction.impossible", model=tex(f"M_{chosen + 1}")))
        else:
            value = qualite.predict(model.betas, problem.point)
            used = [problem.point[j] for j in model.used]
            betas = [model.betas[0], *[model.betas[j + 1] for j in model.used]]
            computation = rf"\hat y_0 = {qualite.substituted(dec, betas, used)}"
            prediction = Stat(dec.value(step, value, "prediction", rf"{computation} {dec.tail(value, True)}", final=True, concepts=("prediction",)), value)
            point = ",\\ ".join(f"{problem.names[j]} = {dec.exact(problem.point[j])}" for j in model.used) or r"\text{--}"
            step.add(paragraph("qm.prediction.intro", model=tex(f"M_{chosen + 1}"), point=tex(point)), math(rf"{computation} {dec.shown(trace, prediction.id)}", [prediction.id]))
            outside = [problem.names[j] for j in model.used if not min(xs[j].values) <= problem.point[j] <= max(xs[j].values)]
            if outside:
                step.add(callout("warning", "qm.prediction.outside", names=tex(",\\ ".join(outside)), count=plain(len(outside))))

    # ----- conclusion -----
    if not two:
        if r2_ids[0]:
            trace.conclusion = [result("qm.conclusion.single", sse=val(sse_ids[0]), r2=val(r2_ids[0]))]
        else:
            trace.conclusion = [result("qm.conclusion.constant", sse=val(sse_ids[0]))]
    elif kept is None:
        trace.conclusion = [result("qm.conclusion.tie")]
    else:
        trace.conclusion = [result("qm.conclusion.kept", model=tex(f"M_{kept + 1}"))]
    if prediction is not None:
        trace.conclusion.append(paragraph("qm.conclusion.prediction", value=val(prediction.id)))

    trace.summary = {
        "n": n, "p": p, "kept": None if kept is None else kept + 1, "criterion": criterion,
        "models": [{"variables": model.count, "sse": str(m["sse"]), "r2": None if m["r2"] is None else str(m["r2"]),
                    "adjusted": None if m["adjusted"] is None else str(m["adjusted"]),
                    "residuals": None if m["residuals"] is None else [str(e) for e in m["residuals"]]} for model, m in zip(problem.models, measures, strict=True)],
        "prediction": str(prediction.value) if prediction else None,
    }

    asked = min(n, ASKED_RESIDUALS)
    trace.questions = [
        {"id": "residuals", "kind": "qm.residuals", "stepId": steps["fitted"], "answerType": "expressions", "prompt": text("qm.q.residuals"), "decomposes": False,
         "options": [{"id": str(i + 1), "latex": f"e_{{{i + 1}}}"} for i in range(asked)]},
        {"id": "sse", "kind": "qm.sse", "stepId": steps["sse"], "answerType": "number", "prompt": text("qm.q.sse"), "decomposes": False},
    ]
    if r2_ids[0]:
        trace.questions.append({"id": "r2", "kind": "qm.r2", "stepId": steps["r2"], "answerType": "number", "prompt": text("qm.q.r2"), "decomposes": False})
    if two and kept is not None:
        trace.questions.append({"id": "kept", "kind": "qm.kept", "stepId": kept_step, "answerType": "choice", "prompt": text("qm.q.kept"), "decomposes": False,
                                "options": [{"id": "1", "latex": "M_1"}, {"id": "2", "latex": "M_2"}]})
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
    measures = [_measures(problem, model) for model in problem.models]
    first = measures[0]
    dec = Decimals()

    if kind == "qm.residuals":
        typed = answer.get("values", {}) or {}
        expected = {str(i + 1): e for i, e in enumerate(first["residuals"][:ASKED_RESIDUALS])}
        out = _graded(typed, expected, "qm.check.residuals")
        if out["verdict"] == "incorrect" and all(dec.compare(parse_number(str(typed.get(k, "")), field=f"values.{k}"), -e) != "wrong" for k, e in expected.items()):
            out["noteKey"] = "qm.check.residuals.sign"
        return out

    if kind in ("qm.sse", "qm.r2"):
        name = kind[3:]
        if first[name] is None:
            raise InvalidInput("qm.check.unknown", field="kind")
        out = _graded({"value": answer.get("value", "")}, {"value": first[name]}, f"qm.check.{name}", field="value")
        if out["verdict"] == "incorrect":
            out["wrong"] = ["value"]
            given = parse_number(str(answer.get("value", "")), field="value")
            if name == "sse" and dec.compare(given, sum((e for e in first["residuals"]), Integer(0)) ** 2) == "correct":
                out["noteKey"] = "qm.check.sse.square"
            if name == "r2" and dec.compare(given, 1 - first["r2"]) == "correct":
                out["noteKey"] = "qm.check.r2.ratio"
        return out

    if kind == "qm.kept" and len(measures) == 2:
        kept, criterion = _kept(problem, measures)
        if kept is not None:
            if str(answer.get("choice", "")) == str(kept + 1):
                return _verdict("correct")
            return _verdict("incorrect", f"qm.check.kept.{criterion}")

    raise InvalidInput("qm.check.unknown", field="kind")


def _tenths(value: Rational) -> str:
    units = round(value * 10)
    sign, units = ("-" if units < 0 else ""), abs(units)
    return f"{sign}{units // 10},{units % 10}" if units % 10 else f"{sign}{units // 10}"


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """The data of a régression multiple exercise, with its least squares model and a second one to compare:
    a shifted constant (level 1), one variable fewer (level 2) or software output (level 3)."""
    rng = random.Random(seed)
    source = regression_multiple.generate(min(level, 2), seed if level < 3 else seed + 1000)
    problem = regression_multiple._parse(source)
    best = regression_multiple._reference(problem)
    betas = best["beta"]
    if level <= 1:
        second: dict = {"coefficients": [_tenths(betas[0] + rng.choice([-2, -1, 1, 2])), _tenths(betas[1])]}
    elif level == 2:
        xs = [row[0] for row in problem.rows]
        ys = [row[-1] for row in problem.rows]
        mean_x, mean_y = sum(xs, Integer(0)) / problem.n, sum(ys, Integer(0)) / problem.n
        slope = sum(((a - mean_x) * (b - mean_y) for a, b in zip(xs, ys, strict=True)), Integer(0)) / sum(((a - mean_x) ** 2 for a in xs), Integer(0))
        second = {"coefficients": [_tenths(mean_y - slope * mean_x), _tenths(slope), ""]}
    else:
        second = {"sse": str(int(best["sse"]) + rng.randint(3, 12)), "count": "1"}
    return {
        "variables": source["variables"],
        "data": source["data"],
        "models": [{"coefficients": [_tenths(b) for b in betas]}, second],
        "predict": source["predict"],
    }
