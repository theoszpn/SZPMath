"""Régression multiple by the matrix method (SPEC §11.7, §12.7): the model page of the module.

From a data table (one to three explanatory variables and `y`) the trace follows a complete
exercise: description of the variables, `Y = Xβ + ε` with its dimensions, `X^TX` and `X^TY`,
the inverse, the coefficients and their reading, fitted values and residuals, SST / SSR / SSE
and `R²`, the error metrics, and a prediction. Everything is computed exactly; the methods of
`szpmath_core/methods` write the shared parts. The solver returns data only.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import Expr, Integer, Matrix, Rational, ilcm, sqrt, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import descriptive, moindres_carres, qualite
from ...methods.decimales import Decimals, grade
from ...methods.descriptive import Stat
from ...parsing import parse_number, parse_table
from ...trace.figures import cell, table
from ...trace.matrices import Grid, matrices, parse_matrix
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "regression-multiple"
MAX_VARIABLES = 3
MAX_ROWS = 12
STRONG = Rational(8, 10)  # |r| from which two explanatory variables are said to be redundant


@dataclass
class Problem:
    p: int
    rows: list[list[Rational]]
    divisor: str
    point: list[Rational] | None

    @property
    def n(self) -> int:
        return len(self.rows)

    @property
    def names(self) -> list[str]:
        return ["x"] if self.p == 1 else [f"x_{j + 1}" for j in range(self.p)]


def _parse(input: dict) -> Problem:
    try:
        p = int(input.get("variables", 2))
    except (TypeError, ValueError) as exc:
        raise InvalidInput("rm.error.variables", field="variables") from exc
    if not 1 <= p <= MAX_VARIABLES:
        raise InvalidInput("rm.error.variables", field="variables")
    divisor = input.get("divisor", "n")
    if divisor not in descriptive.DIVISORS:
        raise InvalidInput("rm.error.divisor", field="divisor")
    rows = parse_table(input.get("data"), p + 1, "data", min_rows=3, max_rows=MAX_ROWS)
    typed = [str(cell or "").strip() for cell in (input.get("predict") or [])][:p]
    point = None
    if any(typed):
        typed += [""] * (p - len(typed))
        point = [parse_number(cell, field=f"predict.{j}") for j, cell in enumerate(typed)]
    return Problem(p, rows, divisor, point)


def _reference(problem: Problem) -> dict:
    """The exact results, straight from the matrices (used by `check` and by the summary)."""
    x = Matrix([[Integer(1), *row[:-1]] for row in problem.rows])
    y = Matrix([[row[-1]] for row in problem.rows])
    xtx, xty = x.T * x, x.T * y
    out: dict = {"xtx": xtx, "xty": xty, "determinant": xtx.det(method="berkowitz"), "beta": None}
    if out["determinant"] == 0:
        return out
    beta = list(xtx.inv() * xty)
    fitted = list(x * Matrix(beta))
    residuals = [a - b for a, b in zip(list(y), fitted, strict=True)]
    mean = sum(list(y), Integer(0)) / problem.n
    sse = sum((e**2 for e in residuals), Integer(0))
    sst = sum(((v - mean) ** 2 for v in y), Integer(0))
    out.update(beta=beta, sse=sse, sst=sst, ssr=sst - sse, r2=1 - sse / sst if sst != 0 else None, rmse=sqrt(sse / problem.n),
               prediction=qualite.predict(beta, problem.point) if problem.point else None)
    return out


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    n, p = problem.n, problem.p
    dec = Decimals(options)
    echo = {"variables": p, "data": input["data"], "divisor": problem.divisor, "predict": list(input.get("predict") or [])}
    trace = Trace(PAGE, echo, options.get("locale", "fr"))
    series = descriptive.columns(trace, dec, [*problem.names, "y"], problem.rows)
    xs, y = series[:-1], series[-1]
    model = r"y_i = \beta_0 + " + " + ".join(rf"\beta_{j + 1}\,{descriptive.indexed(s.name)}" for j, s in enumerate(xs)) + r" + \varepsilon_i"

    data_rows = [[cell(str(i + 1)), *[cell(trace.ref(s.ids[i])) for s in series]] for i in range(n)]
    trace.intro = [
        paragraph("rm.intro", n=plain(n), count=plain(p)),
        table([cell("i"), *[cell(descriptive.indexed(s.name)) for s in series]], data_rows),
        math(model),
    ]

    # ----- description of the variables -----
    phase = trace.phase("description", "rm.phase.description")
    step = trace.step("rm.describe", phase)
    step.title = text("rm.step.describe")
    step.concept("moyenne", "variance", "ecart-type")
    step.add(paragraph(f"rm.describe.intro.{problem.divisor}"))
    stats = descriptive.describe(step, dec, series, problem.divisor)
    step.add(callout("remark", f"rm.describe.divisor.{problem.divisor}"))

    step = trace.step("rm.correlation", phase)
    step.title = text("rm.step.correlation")
    step.concept("covariance", "coefficient-de-correlation", "multicolinearite")
    step.add(paragraph("rm.correlation.intro"))
    correlations = descriptive.correlations(step, dec, series, stats, problem.divisor)
    with_y = [(s, correlations[(s.name, "y")]) for s in xs if correlations[(s.name, "y")] is not None]
    if with_y:
        best, r = max(with_y, key=lambda pair: abs(pair[1].value))
        step.add(paragraph("rm.correlation.strongest" if p > 1 else "rm.correlation.single", name=tex(best.name), r=val(r.id)))
    for (a, b), r in correlations.items():
        if b != "y" and r is not None:
            key = "rm.correlation.redundant" if abs(r.value) >= STRONG else "rm.correlation.distinct"
            block = callout("warning", key, a=tex(a), b=tex(b), r=val(r.id)) if abs(r.value) >= STRONG else paragraph(key, a=tex(a), b=tex(b), r=val(r.id))
            step.add(block)

    # ----- estimation -----
    phase = trace.phase("estimation", "rm.phase.estimation")
    step = trace.step("rm.matrix_form", phase)
    step.title = text("rm.step.matrix_form")
    step.concept("forme-matricielle")
    x_grid, y_grid = moindres_carres.design(trace, dec, xs, y)
    step.add(
        paragraph("rm.matrix_form.intro"),
        math(r"Y = X\beta + \varepsilon"),
        matrices("Y =", y_grid.item(), r"\qquad X =", x_grid.item(), r"\qquad \beta =", r"\begin{pmatrix} " + r" \\ ".join(rf"\beta_{j}" for j in range(p + 1)) + r" \end{pmatrix}"),
        paragraph("rm.matrix_form.dimensions", n=plain(n), width=plain(p + 1), count=plain(p)),
        math(rf"Y : ({n}, 1) \qquad X : ({n}, {p + 1}) \qquad \beta : ({p + 1}, 1) \qquad \varepsilon : ({n}, 1)"),
    )
    form_step = step

    step = trace.step("rm.normal", phase)
    step.title = text("rm.step.normal")
    step.concept("equations-normales", "transposee", "produit-matriciel")
    xtx, xty = moindres_carres.normal(step, dec, x_grid, y_grid, xs)
    step.add(
        paragraph("rm.normal.intro"),
        math(r"\hat\beta = \left(X^TX\right)^{-1} X^TY"),
        paragraph("rm.normal.entries", n=val(xtx.ids[0][0])),
        matrices("X^TX =", xtx.item(), r"\qquad X^TY =", xty.item()),
        paragraph("rm.normal.inspect"),
    )
    normal_step = step

    step = trace.step("rm.inverse", phase)
    step.title = text("rm.step.inverse")
    step.concept("matrice-inversible")
    step.add(paragraph("rm.inverse.intro" if p < MAX_VARIABLES else "rm.inverse.intro.large"))
    inverted = moindres_carres.invert(step, dec, xtx)
    inverse = inverted["inverse"]
    reference = _reference(problem)
    trace.summary = {
        "n": n, "p": p, "xtx": [[srepr(c) for c in row] for row in xtx.rows], "xty": [srepr(row[0]) for row in xty.rows],
        "determinant": srepr(inverted["determinant"]), "invertible": inverse is not None,
    }
    xtx_question = {"id": "xtx", "kind": "rm.xtx", "stepId": normal_step.id, "answerType": "matrix", "prompt": text("rm.q.xtx"), "shape": {"rows": p + 1, "cols": p + 1}, "decomposes": False}
    if inverse is None:
        step.add(callout("warning", "rm.singular", det=val(inverted["det"])))
        trace.conclusion = [result("rm.conclusion.singular", tone="rejected")]
        trace.questions = [xtx_question]
        return trace.to_dict()

    step = trace.step("rm.coefficients", phase)
    step.title = text("rm.step.coefficients")
    step.concept("moindres-carres", "coefficient-de-regression")
    betas = moindres_carres.coefficients(step, dec, inverse, xty)
    beta_values = [b.value for b in betas]
    beta_grid = Grid(trace, [[b.value] for b in betas], [[b.id] for b in betas])
    equation = qualite.equation(dec, beta_values, [s.name for s in xs])
    step.add(
        paragraph("rm.coefficients.intro"),
        matrices(r"\hat\beta = \left(X^TX\right)^{-1} X^TY =", inverse.item(), r"\times", xty.item(), "=", beta_grid.item()),
        paragraph("rm.coefficients.equation"),
        math(equation),
    )
    if any(not b.is_integer for b in beta_values):
        rounded = [Rational(dec.rounded(b, True)[0].replace("{,}", ".")) for b in beta_values]
        step.add(paragraph("rm.coefficients.decimal"), math(qualite.equation(dec, rounded, [s.name for s in xs]).replace("=", r"\approx", 1)))
    if p <= 2:
        step.add(callout("alternative", f"rm.alternative.{p}"))
    coefficients_step = step

    step = trace.step("rm.interpretation", phase)
    step.title = text("rm.step.interpretation")
    step.concept("toutes-choses-egales", "coefficient-de-regression")
    for j, s in enumerate(xs, start=1):
        direction = "zero" if beta_values[j] == 0 else "up" if beta_values[j] > 0 else "down"
        amount = dec.value(step, abs(beta_values[j]), "coefficient", final=True) if beta_values[j] < 0 else betas[j].id
        step.add(paragraph(f"rm.interpret.{direction}{'' if p > 1 else '.single'}", name=tex(s.name), beta=tex(rf"\hat\beta_{j}"), value=val(amount)))
    step.add(paragraph("rm.interpret.constant", value=val(betas[0].id)))

    # ----- quality -----
    phase = trace.phase("quality", "rm.phase.quality")
    step = trace.step("rm.residuals", phase)
    step.title = text("rm.step.residuals")
    step.concept("valeur-predite", "residu")
    step.add(paragraph("rm.residuals.intro"), math(equation + r", \qquad e_i = y_i - \hat y_i"))
    fit = qualite.fitted(step, dec, beta_values, xs, y)
    qualite.residual_check(step, fit)
    residual_step = step

    step = trace.step("rm.decomposition", phase)
    step.title = text("rm.step.decomposition")
    step.concept("somme-des-carres", "coefficient-de-determination")
    parts = qualite.decomposition(step, dec, y, stats["y"]["mean"], fit)
    fitness = qualite.determination(step, dec, parts, n, p)
    decomposition_step = step

    step = trace.step("rm.metrics", phase)
    step.title = text("rm.step.metrics")
    step.concept("mae", "mse", "rmse")
    step.add(paragraph("rm.metrics.intro"))
    errors = qualite.metrics(step, dec, fit, y)
    step.add(paragraph("rm.metrics.reading", rmse=val(errors["rmse"].id), mae=val(errors["mae"].id)))
    metrics_step = step

    # ----- prediction -----
    prediction: Stat | None = None
    if problem.point is not None:
        phase = trace.phase("prediction", "rm.phase.prediction")
        step = trace.step("rm.prediction", phase)
        step.title = text("rm.step.prediction")
        step.concept("prediction", "extrapolation")
        value = qualite.predict(beta_values, problem.point)
        given = ",\\ ".join(f"{s.name} = {dec.exact(v)}" for s, v in zip(xs, problem.point, strict=True))
        computation = rf"\hat y_0 = {qualite.substituted(dec, beta_values, problem.point)}"
        prediction = Stat(dec.value(step, value, "prediction", rf"{computation} {dec.tail(value, True)}", final=True, concepts=("prediction",)), value)
        step.add(paragraph("rm.prediction.intro", point=tex(given)), math(rf"{computation} {dec.shown(trace, prediction.id)}", [prediction.id]))
        outside = [s.name for s, v in zip(xs, problem.point, strict=True) if not min(s.values) <= v <= max(s.values)]
        if outside:
            step.add(callout("warning", "rm.prediction.outside", names=tex(",\\ ".join(outside)), count=plain(len(outside))))
        else:
            step.add(paragraph("rm.prediction.inside"))

    trace.conclusion = [result("rm.conclusion", equation=tex(equation))]
    if fitness["r2"] is not None:
        trace.conclusion.append(paragraph("rm.conclusion.quality", r2=val(fitness["r2"].id), rmse=val(errors["rmse"].id)))
    if prediction is not None:
        trace.conclusion.append(paragraph("rm.conclusion.prediction", value=val(prediction.id)))

    trace.summary.update(
        coefficients=[srepr(b) for b in beta_values], fitted=[srepr(v) for v in fit.fitted], residuals=[srepr(e) for e in fit.residuals],
        sst=srepr(parts["sst"].value), ssr=srepr(parts["ssr"].value), sse=srepr(parts["sse"].value), decomposition=parts["holds"],
        r2=srepr(fitness["r2"].value) if fitness["r2"] else None, adjusted=srepr(fitness["adjusted"].value) if fitness["adjusted"] else None,
        mae=srepr(errors["mae"].value), mse=srepr(errors["mse"].value), rmse=srepr(errors["rmse"].value),
        prediction=srepr(prediction.value) if prediction else None,
    )
    assert beta_values == reference["beta"]

    trace.questions = [
        xtx_question,
        {"id": "coefficients", "kind": "rm.coefficients", "stepId": coefficients_step.id, "answerType": "expressions", "prompt": text("rm.q.coefficients"), "decomposes": False,
         "options": [{"id": str(j), "latex": rf"\hat\beta_{j}"} for j in range(p + 1)]},
    ]
    if fitness["r2"] is not None:
        trace.questions.append({"id": "fit", "kind": "rm.fit", "stepId": decomposition_step.id, "answerType": "expressions", "prompt": text("rm.q.fit"), "decomposes": False,
                                "options": [{"id": "sse", "latex": "SSE"}, {"id": "r2", "latex": "R^2"}]})
    if prediction is not None:
        trace.questions.append({"id": "prediction", "kind": "rm.prediction", "stepId": step.id, "answerType": "number", "prompt": text("rm.q.prediction", point=tex(given)), "decomposes": False})
    else:
        trace.questions.append({"id": "rmse", "kind": "rm.rmse", "stepId": metrics_step.id, "answerType": "number", "prompt": text("rm.q.rmse"), "decomposes": False})
    del form_step, residual_step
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


def _graded(typed: dict, expected: dict[str, Expr], note: str, field: str = "values") -> dict:
    verdict, wrong = grade(Decimals(), typed, expected, field=field)
    if verdict == "incorrect":
        return _verdict(verdict, note, wrong)
    return _verdict(verdict, "ma.check.rounding" if verdict == "valid-alternative" else None)


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    reference = _reference(problem)
    size = problem.p + 1

    if kind == "rm.xtx":
        student = parse_matrix(answer.get("matrix"), "matrix", max_rows=size, max_cols=size)
        if len(student) != size or len(student[0]) != size:
            return _verdict("incorrect", "rm.check.xtx.shape")
        expected = reference["xtx"].tolist()
        wrong = [f"{i},{j}" for i in range(size) for j in range(size) if student[i][j] != expected[i][j]]
        if not wrong:
            return _verdict("correct")
        if student[0][0] != problem.n:
            return _verdict("incorrect", "rm.check.xtx.corner", wrong)
        if any(student[i][j] != student[j][i] for i in range(size) for j in range(i)):
            return _verdict("incorrect", "rm.check.xtx.symmetric", wrong)
        return _verdict("incorrect", "rm.check.xtx", wrong)

    if reference["beta"] is None:
        raise InvalidInput("rm.check.unknown", field="kind")
    typed = answer.get("values", {}) or {}

    if kind == "rm.coefficients":
        expected = {str(j): b for j, b in enumerate(reference["beta"])}
        out = _graded(typed, expected, "rm.check.coefficients")
        if out["verdict"] == "incorrect" and problem.p > 1:
            # The usual slip: the coefficients are right but not in the order constant first.
            given = sorted(str(parse_number(str(typed.get(key, "")), field=f"values.{key}")) for key in expected)
            if given == sorted(str(b) for b in reference["beta"]):
                out["noteKey"] = "rm.check.coefficients.order"
        return out

    if kind == "rm.fit" and reference["r2"] is not None:
        out = _graded(typed, {"sse": reference["sse"], "r2": reference["r2"]}, "rm.check.fit")
        if out["verdict"] == "incorrect" and out["wrong"] == ["sse"] and Decimals().compare(parse_number(str(typed.get("sse", "")), field="values.sse"), reference["ssr"]) != "wrong":
            out["noteKey"] = "rm.check.fit.ssr"
        return out

    if kind in ("rm.prediction", "rm.rmse"):
        expected = reference["prediction"] if kind == "rm.prediction" else reference["rmse"]
        if expected is None:
            raise InvalidInput("rm.check.unknown", field="kind")
        out = _graded({"value": answer.get("value", "")}, {"value": expected}, f"rm.check.{kind[3:]}", field="value")
        if "wrong" in out:
            out["wrong"] = ["value"]
        return out

    raise InvalidInput("rm.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Data a student can treat by hand: small whole numbers, and at the first two levels whole coefficients
    and whole residuals (the residuals are chosen orthogonal to the columns of `X`, as least squares requires)."""
    rng = random.Random(seed)
    p = 1 if level <= 1 else 2
    n = 5 if level <= 1 else 6 if level == 2 else 7
    while True:
        columns = [[rng.randint(1, 9) for _ in range(n)] for _ in range(p)]
        x = Matrix([[1, *[column[i] for column in columns]] for i in range(n)])
        xtx = x.T * x
        determinant = xtx.det()
        if determinant == 0 or determinant > 4000 or any(max(column) - min(column) < 3 for column in columns):
            continue
        if p == 2 and level < 3:  # two explanatory variables that do not repeat each other
            (a, b), m = columns, [Rational(sum(column), n) for column in columns]
            cov = sum((u - m[0]) * (v - m[1]) for u, v in zip(a, b, strict=True))
            if 2 * cov**2 >= sum((u - m[0]) ** 2 for u in a) * sum((v - m[1]) ** 2 for v in b):
                continue
        beta = [rng.randint(5, 30), *[rng.choice([-4, -3, -2, 2, 3, 4, 5, 6]) for _ in range(p)]]
        if level >= 3:
            residual = [rng.randint(-3, 3) for _ in range(n)]
        else:
            basis = [vector * ilcm(*[term.q for term in vector]) for vector in x.T.nullspace()]
            residual = [0] * n
            for vector in rng.sample(basis, min(2, len(basis))):
                factor = rng.choice([-1, 1])
                residual = [r + factor * int(v) for r, v in zip(residual, vector, strict=True)]
        if not any(residual) or max(abs(r) for r in residual) > 4:
            continue
        ys = [beta[0] + sum(b * column[i] for b, column in zip(beta[1:], columns, strict=True)) + residual[i] for i in range(n)]
        if min(ys) <= 0 or len(set(ys)) < 3:
            continue
        point = [rng.randint(min(column), max(column)) for column in columns]
        return {
            "variables": p,
            "data": [[*[str(column[i]) for column in columns], str(ys[i])] for i in range(n)],
            "divisor": "n",
            "predict": [str(v) for v in point],
        }
