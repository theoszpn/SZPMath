"""Matrice de confusion et métriques (SPEC §11.7, §12.7).

From the four counts, or from a list of real classes with predicted classes or probabilities
and a threshold, the trace labels every observation, builds the matrix in the course's layout,
computes the nine metrics, checks the complements, compares with the model that always answers
the majority class and reads the errors. The solver returns data only.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import Integer, Rational

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import classification
from ...methods.classification import LABELS
from ...methods.decimales import Decimals, grade
from ...methods.descriptive import columns
from ...parsing import parse_number, parse_table
from ...trace.figures import cell, table, words
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "matrice-confusion"
MODES = ("effectifs", "classes", "probabilites")
MAX_ROWS = 40
MAX_COUNT = 10_000_000
ALL_METRICS = tuple(classification.METRICS)
IMBALANCE = Rational(8, 10)  # share of the majority class from which exactitude is flagged as misleading


@dataclass
class Problem:
    mode: str
    tally: dict[str, int]
    rows: list[list[Rational]]  # [y, predicted class or probability]; empty with counts
    predicted: list[int]
    labels: list[str]
    threshold: Rational

    @property
    def n(self) -> int:
        return sum(self.tally.values())


def _parse(input: dict) -> Problem:
    mode = input.get("mode", "effectifs")
    if mode not in MODES:
        raise InvalidInput("mc.error.mode", field="mode")
    threshold = Rational(1, 2)
    if mode == "effectifs":
        given = input.get("counts") or {}
        tally = {}
        for name in LABELS:
            field = f"counts.{name.lower()}"
            value = parse_number(str(given.get(name.lower(), "") or ""), field=field)
            if not value.is_integer or not 0 <= value <= MAX_COUNT:
                raise InvalidInput("mc.error.count", field=field)
            tally[name] = int(value)
        if not sum(tally.values()):
            raise InvalidInput("mc.error.empty", field="counts.vn")
        return Problem(mode, tally, [], [], [], threshold)
    data = input.get("data")
    rows = parse_table(data, 2, "data", min_rows=1, max_rows=MAX_ROWS)
    places = [r for r, row in enumerate(data) if any(str(c if c is not None else "").strip() for c in row)]
    if mode == "probabilites":
        threshold = parse_number(str(input.get("threshold") or "0,5"), field="threshold")
        if not 0 < threshold < 1:
            raise InvalidInput("mc.error.threshold", field="threshold")
    for r, (real, second) in zip(places, rows, strict=True):
        if real not in (0, 1):
            raise InvalidInput("mc.error.class", field=f"data.{r}.0")
        if mode == "classes" and second not in (0, 1):
            raise InvalidInput("mc.error.class", field=f"data.{r}.1")
        if mode == "probabilites" and not 0 <= second <= 1:
            raise InvalidInput("mc.error.probability", field=f"data.{r}.1")
    predicted = [int(v) if mode == "classes" else 1 if v >= threshold else 0 for _, v in rows]
    labels = [classification.label(int(row[0]), c) for row, c in zip(rows, predicted, strict=True)]
    return Problem(mode, classification.counts(labels), rows, predicted, labels, threshold)


def _baseline(tally: dict[str, int]) -> dict:
    """The model that always answers the majority class (class 0 when the two are as frequent)."""
    ones, zeros = tally["VP"] + tally["FN"], tally["VN"] + tally["FP"]
    majority = 1 if ones > zeros else 0
    return {"class": majority, "ones": ones, "zeros": zeros, "tie": ones == zeros, "accuracy": Rational(max(ones, zeros), ones + zeros)}


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    dec = Decimals(options)
    mode, tally, n = problem.mode, problem.tally, problem.n
    echo = {"mode": mode, "counts": dict(input.get("counts") or {}), "data": list(input.get("data") or []), "threshold": str(input.get("threshold") or "0,5")}
    trace = Trace(PAGE, echo, options.get("locale", "fr"))
    derivations: dict[str, str] = {}
    trace.intro = [paragraph(f"mc.intro.{mode}", n=plain(n))]

    # ----- the class predicted for every observation -----
    if mode != "effectifs":
        real, second = columns(trace, dec, ["y", "p" if mode == "probabilites" else r"\hat y"], problem.rows)
        phase = trace.phase("classes", "mc.phase.classes")
        step = trace.step("mc.classify", phase)
        step.title = text("mc.step.classify")
        probabilities = mode == "probabilites"
        step.concept("classe-positive", "matrice-de-confusion")
        head = [cell("i"), cell("y_i"), *([cell("p_i")] if probabilities else []), cell(r"\hat y_i"), words("ma.head.case")]
        if probabilities:
            step.concept("seuil-de-decision")
            threshold = dec.value(trace, problem.threshold, "data", style="exact")
            step.add(paragraph("mc.classify.probabilities", threshold=val(threshold)))
        else:
            step.add(paragraph("mc.classify.classes"))
        rows = []
        for i, predicted in enumerate(problem.predicted):
            shown = [cell(str(i + 1)), cell(trace.ref(real.ids[i]))]
            if probabilities:
                shown += [cell(trace.ref(second.ids[i])), cell(str(predicted))]
            else:
                shown.append(cell(trace.ref(second.ids[i])))
            rows.append([*shown, cell(rf"\mathrm{{{problem.labels[i]}}}")])
        step.add(table(head, rows))
        if probabilities:
            limit = [i + 1 for i, row in enumerate(problem.rows) if row[1] == problem.threshold]
            if limit:
                step.add(callout("remark", "mc.classify.limit", rows=plain(", ".join(map(str, limit))), count=plain(len(limit))))
            step.add(callout("tip", "mc.classify.threshold"))
        for name in LABELS:
            found = [str(i + 1) for i, label in enumerate(problem.labels) if label == name]
            members = r",\ ".join(found) if found else ""
            derivations[name] = rf"\mathrm{{{name}}} : i \in \left\{{{members}\right\}} \Rightarrow {tally[name]}" if found else rf"\mathrm{{{name}}} : \varnothing \Rightarrow 0"

    # ----- the matrix -----
    phase = trace.phase("matrix", "mc.phase.matrix")
    matrix_step = trace.step("mc.matrix", phase)
    matrix_step.title = text("mc.step.matrix")
    matrix_step.concept("matrice-de-confusion", "classe-positive")
    matrix_step.add(paragraph("mc.matrix.intro"))
    ids = classification.confusion(matrix_step, dec, tally, derivations or None)
    matrix_step.add(paragraph("mc.matrix.total", total=plain(n)))

    # ----- the metrics -----
    phase = trace.phase("metrics", "mc.phase.metrics")
    metrics_step = trace.step("mc.metrics", phase)
    metrics_step.title = text("mc.step.metrics")
    metrics_step.concept("exactitude", "precision-classification", "rappel", "specificite", "score-f1")
    metrics_step.add(paragraph("mc.metrics.intro"))
    metrics = classification.metrics(metrics_step, dec, tally, ids, ALL_METRICS)
    if any(v is None for v in metrics.values()):
        metrics_step.add(callout("warning", "mc.metrics.undefined"))

    checks_step = trace.step("mc.checks", phase)
    checks_step.title = text("mc.step.checks")
    checks_step.concept("rappel", "specificite")
    checked = 0
    for first, other, key in (("rappel", "tfn", "mc.checks.recall"), ("specificite", "tfp", "mc.checks.specificity")):
        a, b = metrics[first], metrics[other]
        if a is None or b is None:
            continue
        checked += 1
        checks_step.add(
            paragraph(key),
            math(rf"{dec.exact(a.value)} + {dec.exact(b.value)} = {dec.exact(a.value + b.value)}", []),
        )
    if not checked:
        checks_step.add(paragraph("mc.checks.none"))

    # ----- reading -----
    phase = trace.phase("reading", "mc.phase.reading")
    baseline = _baseline(tally)
    baseline_step = trace.step("mc.baseline", phase)
    baseline_step.title = text("mc.step.baseline")
    baseline_step.concept("modele-naif", "exactitude")
    baseline_step.add(paragraph("mc.baseline.tie" if baseline["tie"] else f"mc.baseline.intro{baseline['class']}", ones=plain(baseline["ones"]), zeros=plain(baseline["zeros"])))
    top = max(baseline["ones"], baseline["zeros"])
    naive_id = dec.value(baseline_step, baseline["accuracy"], "metric", rf"\frac{{{top}}}{{{n}}} {dec.tail(baseline['accuracy'], True)}", final=True, concepts=("modele-naif",))
    baseline_step.add(paragraph("mc.baseline.accuracy", fraction=tex(rf"\frac{{{top}}}{{{n}}}"), naive=val(naive_id)))
    accuracy = metrics["exactitude"]
    verdict = "better" if accuracy.value > baseline["accuracy"] else "same" if accuracy.value == baseline["accuracy"] else "worse"
    baseline_step.add(paragraph(f"mc.baseline.{verdict}", model=val(accuracy.id), naive=val(naive_id)))
    if baseline["accuracy"] >= IMBALANCE:
        baseline_step.add(callout("warning", "mc.baseline.imbalanced"))

    reading_step = trace.step("mc.reading", phase)
    reading_step.title = text("mc.step.reading")
    reading_step.concept("classe-positive", "rappel", "precision-classification")
    fp, fn = tally["FP"], tally["FN"]
    errors = "none" if fp == fn == 0 else "equal" if fp == fn else "fp" if fp > fn else "fn"
    reading_step.add(paragraph(f"mc.reading.{errors}", fp=val(ids["FP"]), fn=val(ids["FN"])))
    recall, specificity = metrics["rappel"], metrics["specificite"]
    if recall is not None and specificity is not None:
        side = "equal" if recall.value == specificity.value else "ones" if recall.value > specificity.value else "zeros"
        reading_step.add(paragraph(f"mc.reading.recognises.{side}", recall=val(recall.id), specificity=val(specificity.id)))
    reading_step.add(paragraph("mc.reading.choice"))

    trace.conclusion = [result("mc.conclusion", accuracy=val(accuracy.id))]
    precision = metrics["precision"]
    if precision is not None and recall is not None:
        trace.conclusion.append(paragraph("mc.conclusion.positive", precision=val(precision.id), recall=val(recall.id)))

    trace.summary = {
        "n": n, "counts": tally, "classes": problem.predicted,
        "metrics": {name: None if v is None else str(v.value) for name, v in metrics.items()},
        "baseline": {"class": baseline["class"], "accuracy": str(baseline["accuracy"])}, "verdict": verdict,
    }

    # With the counts given, they are the data: there is nothing to ask about them.
    trace.questions = [] if mode == "effectifs" else [
        {"id": "counts", "kind": "mc.counts", "stepId": matrix_step.id, "answerType": "expressions", "prompt": text("mc.q.counts"),
         "decomposes": False, "options": [{"id": name.lower(), "latex": rf"\mathrm{{{name}}}"} for name in LABELS]},
    ]
    for name, key in (("exactitude", "accuracy"), ("precision", "precision"), ("rappel", "recall")):
        if metrics[name] is not None:
            trace.questions.append({"id": key, "kind": f"mc.{key}", "stepId": metrics_step.id, "answerType": "number", "prompt": text(f"mc.q.{key}"), "decomposes": False})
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


QUESTIONS = {"accuracy": "exactitude", "precision": "precision", "recall": "rappel"}


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    tally = problem.tally
    name = kind.removeprefix("mc.")

    if name == "counts":
        typed = answer.get("values", {}) or {}
        expected = {label.lower(): tally[label] for label in LABELS}
        given = {key: parse_number(str(typed.get(key, "")), field=f"values.{key}") for key in expected}
        wrong = [key for key in expected if given[key] != expected[key]]
        if not wrong:
            return _verdict("correct")
        if sum(given.values(), Integer(0)) != problem.n:
            return _verdict("incorrect", "mc.check.counts.total", wrong)
        if given["fp"] == expected["fn"] and given["fn"] == expected["fp"]:
            return _verdict("incorrect", "mc.check.counts.swapped", wrong)
        return _verdict("incorrect", "mc.check.counts", wrong)

    if name not in QUESTIONS or classification.metric(tally, QUESTIONS[name]) is None:
        raise InvalidInput("mc.check.unknown", field="kind")
    dec = Decimals()
    expected = classification.metric(tally, QUESTIONS[name])
    verdict, _ = grade(dec, {"value": answer.get("value", "")}, {"value": expected}, field="value")
    if verdict == "correct":
        return _verdict(verdict)
    if verdict == "valid-alternative":
        return _verdict(verdict, "ma.check.rounding")
    given = parse_number(str(answer.get("value", "")), field="value")
    # The usual slips: another metric, or the answer written as a percentage.
    if dec.compare(given, expected * 100) != "wrong":
        return _verdict("incorrect", "mc.check.percent", ["value"])
    for other, note in (("precision", "mc.check.gave.precision"), ("rappel", "mc.check.gave.recall"), ("specificite", "mc.check.gave.specificity")):
        value = classification.metric(tally, other)
        if other != QUESTIONS[name] and value is not None and dec.compare(given, value) == "correct":
            return _verdict("incorrect", note, ["value"])
    return _verdict("incorrect", f"mc.check.{name}", ["value"])


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: a list of predicted classes. Level 2: probabilities at 0,5. Level 3: more rows and another threshold."""
    rng = random.Random(seed)
    n = 8 if level <= 1 else 10 if level == 2 else 14
    mode = "classes" if level <= 1 else "probabilites"
    threshold = Rational(1, 2) if level <= 2 else Rational(rng.choice([3, 4, 6, 7]), 10)
    while True:
        real = [rng.randint(0, 1) for _ in range(n)]
        if level <= 1:
            second = [y if rng.random() < 0.7 else 1 - y for y in real]
            data = [[str(y), str(c)] for y, c in zip(real, second, strict=True)]
            predicted = second
        else:
            hundredths = [min(99, max(1, rng.randint(5, 60) + 35 * y)) for y in real]
            data = [[str(y), f"0,{v:02d}"] for y, v in zip(real, hundredths, strict=True)]
            predicted = [1 if Rational(v, 100) >= threshold else 0 for v in hundredths]
        tally = classification.counts([classification.label(y, c) for y, c in zip(real, predicted, strict=True)])
        if tally["VP"] and tally["VN"] and tally["FP"] + tally["FN"]:
            break
    return {"mode": mode, "counts": {}, "data": data, "threshold": f"0,{int(threshold * 10)}"}
