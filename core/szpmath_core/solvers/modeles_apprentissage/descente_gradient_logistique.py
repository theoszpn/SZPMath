"""Descente de gradient logistique (SPEC §11.7, §12.7): up to three iterations by hand.

For each iteration the course's table `x_i, y_i, z_i, p_i, p_i - y_i, (p_i - y_i) x_i` with its
row of means, the partial derivatives, the update of every coefficient from the old values and
the log-loss before and after. Optionally a final model is evaluated, with the least squares cost
for comparison. Probabilities after the first iteration are nested exponentials: they stay exact
(`methods/kept`), only their writing is decimal. The solver returns data only.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import Expr, Integer, N, Rational, log

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import classification
from ...methods.classification import sigmoid
from ...methods.decimales import Decimals, grade
from ...methods.descriptive import TIMES, Series, columns, indexed, number, total
from ...methods.kept import Kept, plain
from ...methods.qualite import predict
from ...parsing import parse_number, parse_table
from ...trace.figures import cell, table, words
from ...trace.model import Trace, callout, math, paragraph, result, text, val
from ...trace.model import plain as word

PAGE = "descente-gradient-logistique"
MAX_VARIABLES = 2
MAX_ROWS = 10
MAX_ITERATIONS = 3
MAX_SCORE = 40


class Written(Decimals):
    """As on the calculator: a number that is not a fraction is written in decimals."""

    def exact(self, expr) -> str:
        return super().exact(expr) if isinstance(expr, Rational) else self.rounded(expr)[0]


@dataclass
class Problem:
    p: int
    rows: list[list[Rational]]
    start: list[Rational]
    alpha: Rational
    iterations: int
    final: list[Rational] | None

    @property
    def n(self) -> int:
        return len(self.rows)

    @property
    def names(self) -> list[str]:
        return ["x"] if self.p == 1 else ["x_1", "x_2"]


@dataclass
class State:
    """The coefficients at one moment, with what they give on the data."""

    betas: list[Expr]
    z: list[Expr]
    p: list[Expr]
    loss: list[Expr]
    cost: Expr
    gradient: list[Expr]


def _typed(value: object) -> str:
    return str(value if value is not None else "").strip()


def _parse(input: dict) -> Problem:
    try:
        p = int(input.get("variables", 1))
        iterations = int(input.get("iterations", 1))
    except (TypeError, ValueError) as exc:
        raise InvalidInput("dg.error.variables", field="variables") from exc
    if not 1 <= p <= MAX_VARIABLES:
        raise InvalidInput("dg.error.variables", field="variables")
    if not 1 <= iterations <= MAX_ITERATIONS:
        raise InvalidInput("dg.error.iterations", field="iterations")
    data = input.get("data")
    rows = parse_table(data, p + 1, "data", min_rows=2, max_rows=MAX_ROWS)
    places = [r for r, row in enumerate(data) if any(_typed(c) for c in row)]
    for r, row in zip(places, rows, strict=True):
        if row[-1] not in (0, 1):
            raise InvalidInput("dg.error.class", field=f"data.{r}.{p}")
    typed = [_typed(c) for c in (input.get("start") or [])][: p + 1]
    typed += [""] * (p + 1 - len(typed))
    start = [parse_number(c, field=f"start.{j}") if c else Integer(0) for j, c in enumerate(typed)]
    alpha = parse_number(_typed(input.get("alpha")), field="alpha")
    if alpha <= 0:
        raise InvalidInput("dg.error.alpha", field="alpha")
    typed = [_typed(c) for c in (input.get("final") or [])][: p + 1]
    final = None
    if any(typed):
        typed += [""] * (p + 1 - len(typed))
        final = [parse_number(c, field=f"final.{j}") for j, c in enumerate(typed)]
    return Problem(p, rows, start, alpha, iterations, final)


def _state(problem: Problem, betas: list[Expr], field: str) -> State:
    ys = [row[-1] for row in problem.rows]
    z = [Kept(predict(betas, row[:-1])) for row in problem.rows]
    if any(abs(N(v, 15)) > MAX_SCORE for v in z):
        raise InvalidInput("dg.error.diverge", field=field, params={"max": str(MAX_SCORE)})
    p = [Kept(sigmoid(v)) for v in z]
    loss = [Kept(-log(q if y == 1 else 1 - q)) for y, q in zip(ys, p, strict=True)]
    gradient = []
    for j in range(problem.p + 1):
        terms = [(q - y) * (1 if j == 0 else row[j - 1]) for q, y, row in zip(p, ys, problem.rows, strict=True)]
        gradient.append(Kept(sum(terms, Integer(0)) / problem.n))
    return State(betas, z, p, loss, Kept(sum(loss, Integer(0)) / problem.n), gradient)


def _run(problem: Problem) -> list[State]:
    """The start, then the state after each iteration."""
    states = [_state(problem, list(problem.start), "start.0")]
    for _ in range(problem.iterations):
        old = states[-1]
        betas = [Kept(b - problem.alpha * g) for b, g in zip(old.betas, old.gradient, strict=True)]
        states.append(_state(problem, betas, "alpha"))
    return states


def _separable(problem: Problem) -> bool:
    """Whether a line (a threshold with one variable) leaves all the 1s on one side and all the 0s on the other."""
    points = [(row[0], row[1] if problem.p == 2 else Integer(0), int(row[-1])) for row in problem.rows]
    if len({y for _, _, y in points}) < 2:
        return False
    directions = [(Integer(1), Integer(0))]
    for a in points:
        for b in points:
            dx, dy = b[0] - a[0], b[1] - a[1]
            directions += [(dx, dy), (-dy, dx)]
    for u, v in directions:
        if u == v == 0:
            continue
        ones = [u * x + v * y for x, y, c in points if c == 1]
        zeros = [u * x + v * y for x, y, c in points if c == 0]
        if min(ones) > max(zeros) or max(ones) < min(zeros):
            return True
    return False


def _negative(expr: Expr) -> bool:
    return bool(N(expr, 30) < 0)


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    states = _run(problem)
    n, p, alpha = problem.n, problem.p, problem.alpha
    dec = Written(options)
    echo = {"variables": p, "data": input["data"], "start": list(input.get("start") or []), "alpha": _typed(input.get("alpha")),
            "iterations": problem.iterations, "final": list(input.get("final") or [])}
    trace = Trace(PAGE, echo, options.get("locale", "fr"))
    series = columns(trace, dec, [*problem.names, "y"], problem.rows)
    xs, y = series[:-1], series[-1]
    alpha_id = dec.value(trace, alpha, "data", style="exact")
    start_ids = [dec.value(trace, b, "data", style="exact") for b in problem.start]

    data_rows = [[cell(str(i + 1)), *[cell(trace.ref(s.ids[i])) for s in series]] for i in range(n)]
    trace.intro = [
        paragraph("dg.intro", n=word(n), alpha=val(alpha_id), count=word(problem.iterations)),
        table([cell("i"), *[cell(indexed(s.name)) for s in series]], data_rows),
    ]

    # ----- the cost and the start -----
    phase = trace.phase("start", "dg.phase.start")
    step = trace.step("dg.cost", phase)
    step.title = text("dg.step.cost")
    step.concept("log-loss", "sigmoide", "descente-gradient", "taux-apprentissage")
    model = r"z_i = \beta_0" + "".join(rf" + \beta_{j + 1}\,{indexed(s.name)}" for j, s in enumerate(xs))
    zero = all(b == 0 for b in problem.start)
    first = states[0]
    probability_ids = [dec.value(step, q, "probability", rf"p_{{{i + 1}}} = \sigma\left({dec.exact(first.z[i])}\right) {dec.tail(q)}", concepts=("sigmoide",)) for i, q in enumerate(first.p)] if zero else []
    cost_ids = [dec.value(step, first.cost, "log_loss", _cost_derivation(dec, problem, first), final=True, concepts=("log-loss",))]
    step.add(
        paragraph("dg.cost.intro"),
        math(rf"{model} \qquad p_i = \sigma(z_i) \qquad J = -\frac{{1}}{{n}}\sum \left[ y_i \ln p_i + (1 - y_i)\ln(1 - p_i) \right]"),
        paragraph("dg.cost.start"),
        math(r" \qquad ".join(rf"\beta_{j} = {trace.ref(b)}" for j, b in enumerate(start_ids)), start_ids),
    )
    if zero:
        step.add(paragraph("dg.cost.zero", p=val(probability_ids[0]), cost=val(cost_ids[0])), math(rf"J = \ln 2 {dec.shown(trace, cost_ids[0])}", [cost_ids[0]]))
    else:
        step.add(paragraph("dg.cost.given", cost=val(cost_ids[0])), math(rf"J {dec.shown(trace, cost_ids[0])}", [cost_ids[0]]))
    if _separable(problem):
        step.add(callout("warning", "dg.cost.separable"))
    cost_step = step

    # ----- the iterations -----
    beta_ids = [start_ids]
    increased = []
    phase = trace.phase("iterations", "dg.phase.iterations")
    first_step = None
    for k in range(1, problem.iterations + 1):
        old, new = states[k - 1], states[k]
        step = trace.step("dg.iteration", phase)
        step.title = text("dg.step.iteration", k=word(k))
        step.concept("descente-gradient", "derivee-partielle", "gradient", "taux-apprentissage")
        first_step = first_step or step
        rows = []
        for i in range(n):
            q = old.p[i]
            z_id = dec.value(step, old.z[i], "score", concepts=("score-lineaire",))
            p_id = dec.value(step, q, "probability", rf"p_{{{i + 1}}} = \sigma\left({dec.exact(old.z[i])}\right) = \frac{{1}}{{1 + e^{{-z_{{{i + 1}}}}}}} {dec.tail(q)}", concepts=("sigmoide",))
            gap = q - y.values[i]
            gap_id = dec.value(step, gap, "deviation", rf"p_{{{i + 1}}} - y_{{{i + 1}}} = {dec.exact(q)} - {dec.exact(y.values[i])} {dec.tail(gap)}")
            products = []
            for s in xs:
                product = gap * s.values[i]
                products.append(dec.value(step, product, "product", rf"\left(p_{{{i + 1}}} - y_{{{i + 1}}}\right){indexed(s.name)} = {number(dec, gap)}{TIMES}{number(dec, s.values[i])} {dec.tail(product)}"))
            rows.append([cell(str(i + 1)), *[cell(trace.ref(s.ids[i])) for s in series], cell(trace.ref(z_id)), cell(trace.ref(p_id)), cell(trace.ref(gap_id)), *[cell(trace.ref(v)) for v in products]])
        gradient_ids = []
        for j, g in enumerate(old.gradient):
            terms = [(q - v) * (1 if j == 0 else xs[j - 1].values[i]) for i, (q, v) in enumerate(zip(old.p, y.values, strict=True))]
            gradient_ids.append(dec.value(step, g, "gradient", rf"\frac{{\partial J}}{{\partial \beta_{j}}} = \frac{{1}}{{{n}}}\left({total([dec.exact(t) for t in terms], 6)}\right) {dec.tail(g)}", concepts=("derivee-partielle",)))
        rows.append([words("ma.head.mean"), *[cell("") for _ in series], cell(""), cell(""), *[cell(trace.ref(v)) for v in gradient_ids]])
        head = [cell("i"), *[cell(indexed(s.name)) for s in series], cell("z_i"), cell("p_i"), cell("p_i - y_i"),
                *[cell(rf"\left(p_i - y_i\right){indexed(s.name)}") for s in xs]]
        step.add(paragraph("dg.iteration.table"), table(head, rows, [{"row": n, "role": "result"}]))
        step.add(paragraph("dg.iteration.derivatives"),
                 math(r" \qquad ".join(rf"\frac{{\partial J}}{{\partial \beta_{j}}} {dec.shown(trace, v)}" for j, v in enumerate(gradient_ids)), gradient_ids))

        new_ids = []
        step.add(paragraph("dg.iteration.update"), math(r"\beta_j \leftarrow \beta_j - \alpha\,\frac{\partial J}{\partial \beta_j}"))
        for j, b in enumerate(new.betas):
            derivation = rf"\beta_{j} = {number(dec, old.betas[j])} - {dec.exact(alpha)}{TIMES}{number(dec, old.gradient[j])} {dec.tail(b)}"
            new_ids.append(dec.value(step, b, "model_coefficient", derivation))
            slope = trace.ref(gradient_ids[j])
            if _negative(old.gradient[j]):
                slope = rf"\left({slope}\right)"
            step.add(math(rf"\beta_{j} = {trace.ref(beta_ids[-1][j])} - {trace.ref(alpha_id)} \times {slope} {dec.shown(trace, new_ids[-1])}", [new_ids[-1]]))
        beta_ids.append(new_ids)

        cost_ids.append(dec.value(step, new.cost, "log_loss", _cost_derivation(dec, problem, new), final=True, concepts=("log-loss",)))
        step.add(paragraph("dg.iteration.cost"), math(rf"J {dec.shown(trace, cost_ids[-1])}", [cost_ids[-1]]))
        went_up = not _negative(new.cost - old.cost)
        increased.append(went_up)
        if went_up:
            step.add(callout("warning", "dg.iteration.increased", before=val(cost_ids[-2]), after=val(cost_ids[-1])))
        else:
            step.add(paragraph("dg.iteration.decreased", before=val(cost_ids[-2]), after=val(cost_ids[-1])))

    step = trace.step("dg.summary", phase)
    step.title = text("dg.step.summary")
    step.concept("descente-gradient")
    head = [words("dg.head.iteration"), *[cell(rf"\beta_{j}") for j in range(p + 1)], cell("J")]
    rows = [[cell(str(k)), *[cell(trace.ref(v)) for v in ids], cell(trace.ref(cost_ids[k]))] for k, ids in enumerate(beta_ids)]
    step.add(table(head, rows, [{"row": problem.iterations, "role": "result"}]))
    step.add(paragraph("dg.summary.stop"))

    # ----- a final model -----
    accuracy_id = final_cost_id = None
    final_summary = None
    if problem.final is not None:
        phase = trace.phase("final", "dg.phase.final")
        step = trace.step("dg.final", phase)
        step.title = text("dg.step.final")
        step.concept("matrice-de-confusion", "exactitude", "precision-classification", "log-loss")
        if any(abs(predict(problem.final, row[:-1])) > MAX_SCORE for row in problem.rows):
            raise InvalidInput("dg.error.diverge", field="final.0", params={"max": str(MAX_SCORE)})
        given = [dec.value(trace, b, "data", style="exact") for b in problem.final]
        step.add(paragraph("dg.final.intro"), math(r" \qquad ".join(rf"\beta_{j} = {trace.ref(v)}" for j, v in enumerate(given)), given))
        found = classification.scores(step, dec, problem.final, xs, Series("y", y.values, y.ids), detail=False)
        tally = classification.counts(found.labels)
        ids = classification.confusion(step, dec, tally)
        metrics = classification.metrics(step, dec, tally, ids, ("exactitude", "precision", "rappel"))
        loss = classification.log_loss(step, dec, y, found.p)
        accuracy_id, final_cost_id = metrics["exactitude"].id, loss.id

        squares = step.child("dg.least_squares")
        squares.title = text("dg.step.least_squares")
        squares.collapsed = True
        squares.concept("cout-moindres-carres")
        terms = [(q.value - v) ** 2 for q, v in zip(found.p, y.values, strict=True)]
        value = sum(terms, Integer(0)) / (2 * n)
        value_id = dec.value(squares, value, "log_loss", rf"J_{{MC}} = \frac{{1}}{{2 \times {n}}}\left({total([dec.exact(t) for t in terms], 6)}\right) {dec.tail(value)}", concepts=("cout-moindres-carres",))
        squares.add(paragraph("dg.squares.intro"), math(rf"J_{{MC}} = \frac{{1}}{{2n}}\sum (p_i - y_i)^2 {dec.shown(trace, value_id)}", [value_id]), paragraph("dg.squares.why"))
        final_summary = {"counts": tally, "cost": plain(loss.value), "squares": plain(value)}

    last = beta_ids[-1]
    trace.conclusion = [result("dg.conclusion", count=word(problem.iterations), before=val(cost_ids[0]), after=val(cost_ids[-1])),
                        math(r" \qquad ".join(rf"\beta_{j} {dec.shown(trace, v)}" for j, v in enumerate(last)), last)]
    if any(increased):
        trace.conclusion.append(paragraph("dg.conclusion.increased"))
    if accuracy_id is not None:
        trace.conclusion.append(paragraph("dg.conclusion.final", accuracy=val(accuracy_id), cost=val(final_cost_id)))

    trace.summary = {
        "n": n, "p": p, "separable": _separable(problem), "increased": increased, "costs": [plain(s.cost) for s in states],
        "betas": [[plain(b) for b in s.betas] for s in states], "gradient": [plain(g) for g in states[0].gradient], "final": final_summary,
    }

    trace.questions = [
        {"id": "probability", "kind": "dg.probability", "stepId": cost_step.id, "answerType": "number", "prompt": text("dg.q.probability"), "decomposes": False},
        {"id": "gradient", "kind": "dg.gradient", "stepId": first_step.id, "answerType": "expressions", "prompt": text("dg.q.gradient"), "decomposes": False,
         "options": [{"id": str(j), "latex": rf"\partial J / \partial \beta_{j}"} for j in range(p + 1)]},
        {"id": "coefficients", "kind": "dg.coefficients", "stepId": first_step.id, "answerType": "expressions", "prompt": text("dg.q.coefficients"), "decomposes": False,
         "options": [{"id": str(j), "latex": rf"\beta_{j}"} for j in range(p + 1)]},
        {"id": "cost", "kind": "dg.cost", "stepId": first_step.id, "answerType": "number", "prompt": text("dg.q.cost"), "decomposes": False},
    ]
    return trace.to_dict()


def _cost_derivation(dec: Decimals, problem: Problem, state: State) -> str:
    """`J` as the mean of the individual losses."""
    return rf"J = \frac{{1}}{{{problem.n}}}\left({total([dec.exact(v) for v in state.loss], 6)}\right) {dec.tail(state.cost, True)}"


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


def _matches(dec: Decimals, typed: dict, expected: dict) -> bool:
    return grade(dec, typed, expected)[0] != "incorrect"


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse({**context, "iterations": 1, "final": []})
    start, after = _run(problem)
    dec = Decimals()
    keys = [str(j) for j in range(problem.p + 1)]

    if kind in ("dg.probability", "dg.cost"):
        expected = start.p[0] if kind == "dg.probability" else after.cost
        verdict, _ = grade(dec, {"value": answer.get("value", "")}, {"value": expected}, field="value")
        if verdict != "incorrect":
            return _verdict(verdict, "ma.check.rounding" if verdict == "valid-alternative" else None)
        given = parse_number(_typed(answer.get("value")), field="value")
        if kind == "dg.cost" and dec.compare(given, after.cost / log(10)) != "wrong":
            return _verdict(verdict, "dg.check.cost.log10", ["value"])
        if kind == "dg.cost" and dec.compare(given, start.cost) != "wrong":
            return _verdict(verdict, "dg.check.cost.old", ["value"])
        return _verdict(verdict, f"dg.check.{kind[3:]}", ["value"])

    if kind in ("dg.gradient", "dg.coefficients"):
        typed = answer.get("values", {}) or {}
        source = start.gradient if kind == "dg.gradient" else after.betas
        expected = dict(zip(keys, source, strict=True))
        verdict, wrong = grade(dec, typed, expected)
        if verdict != "incorrect":
            return _verdict(verdict, "ma.check.rounding" if verdict == "valid-alternative" else None)
        if kind == "dg.gradient":
            if _matches(dec, typed, {k: -g for k, g in expected.items()}):
                return _verdict(verdict, "dg.check.gradient.sign", wrong)
            if _matches(dec, typed, {k: problem.n * g for k, g in expected.items()}):
                return _verdict(verdict, "dg.check.gradient.sum", wrong)
        elif _matches(dec, typed, {k: b + problem.alpha * g for k, b, g in zip(keys, start.betas, start.gradient, strict=True)}):
            return _verdict(verdict, "dg.check.coefficients.sign", wrong)
        return _verdict(verdict, f"dg.check.{kind[3:]}", wrong)

    raise InvalidInput("dg.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Small whole data with one observation on the wrong side; level 2 asks for two iterations, level 3 for two variables."""
    rng = random.Random(seed)
    p = 2 if level >= 3 else 1
    n = 4 if level <= 1 else 5 if level == 2 else 6
    while True:
        xs = [rng.sample(range(1, 8), n) for _ in range(p)]
        cut = sum(sorted(sum(column[i] for column in xs) for i in range(n))[n // 2 - 1 : n // 2 + 1]) / 2
        y = [1 if sum(column[i] for column in xs) > cut else 0 for i in range(n)]
        y[rng.randrange(n)] ^= 1
        if 1 <= sum(y) <= n - 1:
            break
    return {"variables": p, "data": [[*[str(column[i]) for column in xs], str(y[i])] for i in range(n)], "start": [], "alpha": rng.choice(["0,1", "0,2", "0,5"]),
            "iterations": 1 if level <= 1 else 2, "final": []}
