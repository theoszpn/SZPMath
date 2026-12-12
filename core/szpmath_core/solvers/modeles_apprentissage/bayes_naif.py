"""Classification bayésienne naïve (SPEC §11.7, §12.7), a bonus chapter.

A training table of one to three variables (qualitative or quantitative) with the class last,
and an observation to classify: the class proportions, the conditional frequency or the normal
density of each variable inside each class, the products and the decision. Modalities and classes
are words typed by the student: they are validated and echoed as they are. The solver returns
data only.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass

from sympy import Expr, Integer, N, Rational, exp, pi, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import descriptive
from ...methods.decimales import Decimals, grade, to_fraction
from ...methods.descriptive import TIMES, Series, number
from ...parsing import parse_number
from ...trace.figures import cell, table, words
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "bayes-naif"
MAX_VARIABLES = 3
MIN_ROWS = 4
MAX_ROWS = 30
MAX_CLASSES = 3
KINDS = ("qualitative", "quantitative")
WORD = re.compile(r"^(?:[^\W_]|[ '\-]){1,20}$")
SMALL = Rational(1, 1000)  # below this a number is written with a power of ten


class Written(Decimals):
    """Densities and their products are often tiny: four decimals would show them as zero."""

    def rounded(self, expr, final: bool = False) -> tuple[str, bool]:
        value = to_fraction(expr)
        if value == 0 or abs(value) >= to_fraction(SMALL):
            return super().rounded(expr, final)
        exponent, mantissa = 0, abs(value)
        while mantissa < 1:
            mantissa *= 10
            exponent -= 1
        sign = -1 if value < 0 else 1
        shown = super().rounded(Rational(mantissa.numerator, mantissa.denominator) * sign, final)[0]
        return rf"{shown}{TIMES}10^{{{exponent}}}", False


@dataclass
class Variable:
    name: str
    kind: str


@dataclass
class Problem:
    variables: list[Variable]
    rows: list[list]  # words, numbers for a quantitative column, and the class last
    observation: list
    classes: list[str]
    divisor: str

    @property
    def n(self) -> int:
        return len(self.rows)

    def members(self, k: int) -> list[int]:
        return [i for i, row in enumerate(self.rows) if row[-1] == self.classes[k]]


def _typed(value: object) -> str:
    return str(value if value is not None else "").strip()


def _word(value: str, field: str) -> str:
    if not WORD.match(value):
        raise InvalidInput("bn.error.word", field=field)
    return value


def _parse(input: dict) -> Problem:
    given = input.get("columns") or []
    if not 1 <= len(given) <= MAX_VARIABLES:
        raise InvalidInput("bn.error.variables", field="columns")
    variables = []
    for j, column in enumerate(given):
        kind = column.get("kind", "qualitative")
        if kind not in KINDS:
            raise InvalidInput("bn.error.kind", field=f"columns.{j}.kind")
        name = _typed(column.get("name"))
        variables.append(Variable(_word(name, f"columns.{j}.name") if name else f"X{j + 1}", kind))
    p = len(variables)
    divisor = input.get("divisor", "n-1")
    if divisor not in descriptive.DIVISORS:
        raise InvalidInput("bn.error.divisor", field="divisor")
    data = input.get("data")
    if not isinstance(data, list) or not all(isinstance(row, list) for row in data):
        raise InvalidInput("table.error.shape", field="data")
    rows = []
    for r, row in enumerate(data):
        cells = [_typed(c) for c in row]
        if not any(cells):
            continue
        if len(cells) != p + 1:
            raise InvalidInput("table.error.shape", field="data")
        out = []
        for c, value in enumerate(cells):
            field = f"data.{r}.{c}"
            if not value:
                raise InvalidInput("table.error.empty_cell", field=field)
            out.append(parse_number(value, field=field) if c < p and variables[c].kind == "quantitative" else _word(value, field))
        rows.append(out)
    if len(rows) < MIN_ROWS:
        raise InvalidInput("table.error.too_few", field="data", params={"min": str(MIN_ROWS)})
    if len(rows) > MAX_ROWS:
        raise InvalidInput("table.error.too_many", field="data", params={"max": str(MAX_ROWS)})
    classes = list(dict.fromkeys(row[-1] for row in rows))
    if not 2 <= len(classes) <= MAX_CLASSES:
        raise InvalidInput("bn.error.classes", field="data")
    typed = [_typed(c) for c in (input.get("observation") or [])][:p]
    typed += [""] * (p - len(typed))
    observation = []
    for j, value in enumerate(typed):
        field = f"observation.{j}"
        if not value:
            raise InvalidInput("bn.error.observation", field=field)
        observation.append(parse_number(value, field=field) if variables[j].kind == "quantitative" else _word(value, field))
    return Problem(variables, rows, observation, classes, divisor)


def _density(x: Expr, mean: Expr, variance: Expr) -> Expr:
    return exp(-((x - mean) ** 2) / (2 * variance)) / sqrt(2 * pi * variance)


def _likelihood(problem: Problem, j: int, k: int, divisor: str | None = None) -> Expr | None:
    """`P(X_j = value | Y = k)`, or the density; None when the density is not defined."""
    members = problem.members(k)
    if problem.variables[j].kind == "qualitative":
        return Rational(sum(problem.rows[i][j] == problem.observation[j] for i in members), len(members))
    values = [problem.rows[i][j] for i in members]
    if len(set(values)) < 2:
        return None
    mean = sum(values, Integer(0)) / len(values)
    d = len(values) - ((divisor or problem.divisor) == "n-1")
    return _density(problem.observation[j], mean, sum(((v - mean) ** 2 for v in values), Integer(0)) / d)


def _decision(products: list[Expr]) -> int | None:
    """The class with the largest product; None for a tie (or when every product is zero)."""
    values = [N(v, 40) for v in products]
    best = max(values)
    if best == 0:
        return None
    winners = [k for k, v in enumerate(values) if abs(v - best) <= best * N(Rational(1, 10**30))]
    return winners[0] if len(winners) == 1 else None


def _reference(problem: Problem) -> dict:
    priors = [Rational(len(problem.members(k)), problem.n) for k in range(len(problem.classes))]
    likelihoods = [[_likelihood(problem, j, k) for k in range(len(problem.classes))] for j in range(len(problem.variables))]
    products = None
    if all(v is not None for row in likelihoods for v in row):
        products = []
        for k, prior in enumerate(priors):
            product = prior
            for row in likelihoods:
                product *= row[k]
            products.append(product)
    return {"priors": priors, "likelihoods": likelihoods, "products": products, "decision": None if products is None else _decision(products)}


def _name(word: str) -> str:
    return rf"\text{{{word}}}"


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    n, variables, classes = problem.n, problem.variables, problem.classes
    dec = Written(options)
    echo = {"columns": input.get("columns"), "data": input["data"], "observation": list(input.get("observation") or []), "divisor": problem.divisor}
    trace = Trace(PAGE, echo, options.get("locale", "fr"))

    ids: list[dict[int, str]] = [{} for _ in variables]
    data_rows = []
    for i, row in enumerate(problem.rows):
        cells = [cell(str(i + 1))]
        for j, variable in enumerate(variables):
            if variable.kind == "quantitative":
                ids[j][i] = dec.value(trace, row[j], "data", style="exact")
                cells.append(cell(trace.ref(ids[j][i])))
            else:
                cells.append(cell(_name(row[j])))
        data_rows.append([*cells, cell(_name(row[-1]))])
    head = [cell("i"), *[cell(_name(v.name)) for v in variables], cell("Y")]
    seen = r",\ ".join(rf"X_{{{j + 1}}} = {dec.exact(o) if v.kind == 'quantitative' else _name(o)}"
                       for j, (v, o) in enumerate(zip(variables, problem.observation, strict=True)))
    trace.intro = [paragraph("bn.intro", n=plain(n)), table(head, data_rows), paragraph("bn.intro.observation", observation=tex(seen)),
                   callout("hors-programme", "bn.bonus")]

    # ----- class proportions -----
    phase = trace.phase("priors", "bn.phase.priors")
    step = trace.step("bn.priors", phase)
    step.title = text("bn.step.priors")
    step.concept("classification-bayesienne", "probabilite-a-priori")
    counts = [len(problem.members(k)) for k in range(len(classes))]
    prior_ids, rows = [], []
    for k, label in enumerate(classes):
        prior = Rational(counts[k], n)
        prior_ids.append(dec.value(step, prior, "proportion", rf"P\left(Y = {_name(label)}\right) = \frac{{n_k}}{{n}} = \frac{{{counts[k]}}}{{{n}}} {dec.tail(prior)}"))
        rows.append([cell(_name(label)), cell(str(counts[k])), cell(trace.ref(prior_ids[k]))])
    step.add(paragraph("bn.priors.intro"), table([cell("Y = k"), cell("n_k"), cell("P(Y = k)")], rows))
    priors_step = step

    # ----- one step per variable -----
    phase = trace.phase("likelihoods", "bn.phase.likelihoods")
    likelihoods: list[list[Expr]] = []
    likelihood_ids: list[list[str]] = []
    first_step = None
    dead = None
    for j, variable in enumerate(variables):
        observed = problem.observation[j]
        x_name = rf"X_{{{j + 1}}}"
        found: list[Expr] = []
        found_ids: list[str] = []
        if variable.kind == "qualitative":
            step = trace.step("bn.frequency", phase)
            step.title = text("bn.step.frequency", name=plain(variable.name))
            step.concept("probabilite-conditionnelle")
            rows = []
            for k, label in enumerate(classes):
                matching = sum(problem.rows[i][j] == observed for i in problem.members(k))
                value = Rational(matching, counts[k])
                found.append(value)
                derivation = rf"P\left({x_name} = {_name(observed)} \mid Y = {_name(label)}\right) = \frac{{{matching}}}{{{counts[k]}}} {dec.tail(value)}"
                found_ids.append(dec.value(step, value, "proportion", derivation))
                rows.append([cell(_name(label)), cell(str(counts[k])), cell(str(matching)), cell(trace.ref(found_ids[k]))])
            step.add(paragraph("bn.frequency.intro", value=plain(observed), name=plain(variable.name)),
                     table([cell("Y = k"), cell("n_k"), words("bn.head.matching"), cell(rf"P\left({x_name} = {_name(observed)} \mid Y = k\right)")], rows))
            if any(v == 0 for v in found):
                step.add(callout("warning", "bn.frequency.zero", value=plain(observed)))
        else:
            step = trace.step("bn.density", phase)
            step.title = text("bn.step.density", name=plain(variable.name))
            step.concept("densite-normale", "moyenne", "variance")
            step.add(paragraph("bn.density.intro", name=plain(variable.name)),
                     math(r"f(x) = \frac{1}{\sqrt{2\pi v}}\, e^{-\frac{(x - m)^2}{2v}}"))
            rows = []
            for k, label in enumerate(classes):
                members = problem.members(k)
                values = [problem.rows[i][j] for i in members]
                if len(set(values)) < 2:
                    dead = (variable.name, label)
                    break
                series = Series(x_name, values, [ids[j][i] for i in members])
                mean = descriptive.mean(step, dec, series)
                variance = descriptive.variance(step, dec, series, mean.value, problem.divisor)
                value = _density(observed, mean.value, variance.value)
                found.append(value)
                derivation = (rf"f\left({dec.exact(observed)}\right) = \frac{{1}}{{\sqrt{{2\pi{TIMES}{dec.exact(variance.value)}}}}}\, "
                              rf"e^{{-\frac{{\left({dec.exact(observed)} - {number(dec, mean.value)}\right)^2}}{{2{TIMES}{dec.exact(variance.value)}}}}} {dec.tail(value)}")
                found_ids.append(dec.value(step, value, "density", derivation, concepts=("densite-normale",)))
                rows.append([cell(_name(label)), cell(trace.ref(mean.id)), cell(trace.ref(variance.id)), cell(trace.ref(found_ids[k]))])
            if dead:
                step.add(callout("warning", "bn.density.constant", name=plain(dead[0]), label=plain(dead[1])))
                break
            symbol = "v" if problem.divisor == "n" else "s^2"
            step.add(table([cell("Y = k"), words("ma.head.mean"), cell(symbol), cell(rf"f\left({dec.exact(observed)}\right)")], rows),
                     callout("remark", f"bn.density.divisor.{problem.divisor}"))
        likelihoods.append(found)
        likelihood_ids.append(found_ids)
        first_step = first_step or step

    trace.summary = {"n": n, "classes": classes, "priors": [str(Rational(c, n)) for c in counts], "likelihoods": None, "products": None, "decision": None}
    questions = [{"id": "priors", "kind": "bn.priors", "stepId": priors_step.id, "answerType": "expressions", "prompt": text("bn.q.priors"), "decomposes": False,
                  "options": [{"id": str(k), "latex": rf"P\left(Y = {_name(label)}\right)"} for k, label in enumerate(classes)]}]
    if dead:
        trace.conclusion = [result("bn.conclusion.constant", tone="rejected")]
        trace.questions = questions
        return trace.to_dict()

    # ----- products and decision -----
    phase = trace.phase("decision", "bn.phase.decision")
    step = trace.step("bn.products", phase)
    step.title = text("bn.step.products")
    step.concept("classification-bayesienne", "independance-naive")
    products, product_ids, rows = [], [], []
    for k, label in enumerate(classes):
        product = Rational(counts[k], n)
        for found in likelihoods:
            product *= found[k]
        written = rf"{TIMES}".join([dec.rounded(Rational(counts[k], n))[0], *[dec.rounded(found[k])[0] for found in likelihoods]])
        product_ids.append(dec.value(step, product, "score_bayes", rf"{written} {dec.tail(product)}"))
        products.append(product)
        shown = rf"{TIMES}".join([trace.ref(prior_ids[k]), *[trace.ref(column[k]) for column in likelihood_ids]])
        rows.append([cell(_name(label)), cell(shown), cell(trace.ref(product_ids[k]))])
    step.add(paragraph("bn.products.intro"), math(r"P(Y = k) \prod_i P(X_i = \alpha_i \mid Y = k)"),
             table([cell("Y = k"), words("ma.head.computation"), words("ma.head.value")], rows))
    products_step = step

    decision = _decision(products)
    step = trace.step("bn.decision", phase)
    step.title = text("bn.step.decision")
    step.concept("classification-bayesienne")
    if decision is None:
        step.add(callout("warning", "bn.decision.zero" if all(v == 0 for v in products) else "bn.decision.tie"))
    else:
        step.add(paragraph("bn.decision.best", label=plain(classes[decision]), value=val(product_ids[decision])))
    step.add(callout("remark", "bn.decision.scores"))
    total = sum(products, Integer(0))
    if total != 0:
        child = step.child("bn.normalised")
        child.title = text("bn.step.normalised")
        child.collapsed = True
        rows = []
        for k, label in enumerate(classes):
            share = products[k] / total
            share_id = dec.value(child, share, "probability", rf"\frac{{{dec.rounded(products[k])[0]}}}{{{dec.rounded(total)[0]}}} {dec.tail(share)}")
            rows.append([cell(_name(label)), cell(trace.ref(share_id))])
        child.add(paragraph("bn.normalised.intro"), table([cell("Y = k"), cell(r"P\left(Y = k \mid X\right)")], rows))

    if decision is None:
        trace.conclusion = [result("bn.conclusion.none", tone="rejected")]
    else:
        trace.conclusion = [result("bn.conclusion", label=plain(classes[decision]))]
    trace.summary.update(likelihoods=[[str(v) for v in row] for row in likelihoods], products=[str(v) for v in products], decision=decision)

    key = "frequency" if variables[0].kind == "qualitative" else "density"
    shown = dec.exact(problem.observation[0]) if key == "density" else _name(problem.observation[0])
    questions.append({"id": "likelihood", "kind": "bn.likelihood", "stepId": first_step.id, "answerType": "number", "decomposes": False,
                      "prompt": text(f"bn.q.{key}", name=plain(variables[0].name), label=plain(classes[0]), value=tex(shown))})
    questions.append({"id": "products", "kind": "bn.products", "stepId": products_step.id, "answerType": "expressions", "prompt": text("bn.q.products"), "decomposes": False,
                      "options": [{"id": str(k), "latex": _name(label)} for k, label in enumerate(classes)]})
    if decision is not None:
        questions.append({"id": "class", "kind": "bn.class", "stepId": step.id, "answerType": "choice", "prompt": text("bn.q.class"), "decomposes": False,
                          "options": [{"id": str(k), "latex": _name(label)} for k, label in enumerate(classes)]})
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


def _close(given: Rational, expected: Expr) -> bool:
    """Within 2 %: these numbers can be tiny, where two decimals would accept anything."""
    a, b = to_fraction(given), to_fraction(expected)
    if b == 0:
        return a == 0
    if abs(a - b) <= abs(b) / 50:
        return True
    return b >= to_fraction(Rational(1, 10)) and Decimals().compare(given, expected) != "wrong"


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    reference = _reference(problem)
    typed = answer.get("values", {}) or {}
    name = kind.removeprefix("bn.")

    if name == "priors":
        expected = {str(k): v for k, v in enumerate(reference["priors"])}
        verdict, wrong = grade(Decimals(), typed, expected)
        if verdict == "incorrect":
            return _verdict(verdict, "bn.check.priors", wrong)
        return _verdict(verdict, "ma.check.rounding" if verdict == "valid-alternative" else None)

    if name == "likelihood" and reference["likelihoods"][0][0] is not None:
        given = parse_number(_typed(answer.get("value")), field="value")
        if _close(given, reference["likelihoods"][0][0]):
            return _verdict("correct")
        if problem.variables[0].kind == "quantitative":
            other = _likelihood(problem, 0, 0, "n" if problem.divisor == "n-1" else "n-1")
            note = "bn.check.density.divisor" if other is not None and _close(given, other) else "bn.check.density"
        else:
            note = "bn.check.frequency"
        return _verdict("incorrect", note, ["value"])

    if name == "products" and reference["products"] is not None:
        wrong = [str(k) for k, v in enumerate(reference["products"]) if not _close(parse_number(_typed(typed.get(str(k))), field=f"values.{k}"), v)]
        return _verdict("incorrect", "bn.check.products", wrong) if wrong else _verdict("correct")

    if name == "class" and reference["decision"] is not None:
        if _typed(answer.get("choice")) == str(reference["decision"]):
            return _verdict("correct")
        return _verdict("incorrect", "bn.check.class")

    raise InvalidInput("bn.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: one qualitative variable; level 2: two; level 3: a qualitative and a quantitative one.
    Classes and modalities are letters, so that the exercise has no language."""
    rng = random.Random(seed)
    kinds = ["qualitative"] if level <= 1 else ["qualitative", "qualitative"] if level == 2 else ["qualitative", "quantitative"]
    n = 8 if level <= 1 else 10
    while True:
        rows = []
        for i in range(n):
            label = "A" if i < n // 2 + 1 else "B"
            row = []
            for j, kind in enumerate(kinds):
                if kind == "quantitative":
                    row.append(str(rng.randint(10, 20) + (6 if label == "B" else 0)))
                else:
                    weights = (3, 1) if (label == "A") == (j == 0) else (1, 3)
                    row.append(rng.choices(["u", "v"], weights)[0])
            rows.append([*row, label])
        observation = [str(rng.randint(14, 22)) if kind == "quantitative" else rng.choice(["u", "v"]) for kind in kinds]
        exercise = {"columns": [{"name": "", "kind": kind} for kind in kinds], "data": rows, "observation": observation, "divisor": "n-1"}
        if _reference(_parse(exercise))["decision"] is not None:
            return exercise
