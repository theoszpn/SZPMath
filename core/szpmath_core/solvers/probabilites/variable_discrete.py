"""Variable discrète (SPEC §12.4): a law given as a table. Is it a law, what is a missing probability,
E(X), E(X²), V(X), σ, the probability of an event and the bar chart.

The solver returns data only. A table that is not a law is a result, not an error.
"""

from __future__ import annotations

import random
from itertools import pairwise

from sympy import Expr, Integer

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import probabilites as pb
from ...methods import serie as series
from ...methods.decimales import Decimals
from ...methods.descriptive import total
from ...methods.kept import plain as _plain
from ...parsing import parse_number
from ...trace.figures import cell, table
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "variable-discrete"
MAX_VALUES = 20


def _parse(input: dict) -> tuple[list[Expr], list[Expr | None]]:
    """The values (increasing) and their probabilities; at most one probability may be left empty."""
    rows = input.get("data")
    if not isinstance(rows, list):
        raise InvalidInput("table.error.shape", field="data")
    pairs: list[tuple[Expr, Expr | None, int]] = []
    for r, row in enumerate(rows):
        cells = [str(c if c is not None else "").strip() for c in (row if isinstance(row, list) else [])]
        if not any(cells):
            continue
        if len(cells) != 2:
            raise InvalidInput("table.error.shape", field="data")
        if not cells[0]:
            raise InvalidInput("table.error.empty_cell", field=f"data.{r}.0")
        x = parse_number(cells[0], field=f"data.{r}.0")
        p = parse_number(cells[1], field=f"data.{r}.1") if cells[1] else None
        if p is not None and not 0 <= p <= 1:
            raise InvalidInput("pb.error.probability", field=f"data.{r}.1")
        pairs.append((x, p, r))
    if len(pairs) < 2:
        raise InvalidInput("table.error.too_few", field="data", params={"min": "2"})
    if len(pairs) > MAX_VALUES:
        raise InvalidInput("table.error.too_many", field="data", params={"max": str(MAX_VALUES)})
    pairs.sort(key=lambda item: item[0])
    for earlier, later in pairwise(pairs):
        if earlier[0] == later[0]:
            raise InvalidInput("pb.error.duplicate", field=f"data.{later[2]}.0")
    blanks = [item for item in pairs if item[1] is None]
    if len(blanks) > 1:
        raise InvalidInput("pb.error.blank", field=f"data.{blanks[1][2]}.1")
    return [x for x, _, _ in pairs], [p for _, p, _ in pairs]


def _echo(input: dict) -> dict:
    return {"data": [[str(c) for c in row] for row in input.get("data", [])], "event": pb.echo_event(input.get("event"))}


def _completed(xs: list[Expr], given: list[Expr | None]) -> tuple[list[Expr], int | None]:
    """The probabilities, the empty one being what is left to reach 1; and its index."""
    missing = next((i for i, p in enumerate(given) if p is None), None)
    if missing is None:
        return [p for p in given if p is not None], None
    rest = 1 - sum((p for p in given if p is not None), Integer(0))
    return [rest if p is None else p for p in given], missing


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    xs, given = _parse(input)
    event = pb.parse_event(input.get("event"))
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input), options.get("locale", "fr"))
    if event is not None:
        trace.intro = [math(event.probability_latex(dec))]
    trace.phase("law", "vd.phase.law")

    ps, missing = _completed(xs, given)
    step = trace.step("vd.law", "law")
    step.title = text("vd.step.law")
    step.concept("loi-de-probabilite", "variable-aleatoire-discrete")
    step.add(paragraph("vd.law.intro", count=plain(len(xs))))
    p_ids: list[str] = []
    for i, (x, p) in enumerate(zip(xs, ps, strict=True)):
        if i == missing:
            continue
        p_ids.append(dec.value(trace, p, "pb_probability", style="exact"))
    if missing is not None and not 0 <= ps[missing] <= 1:
        # The known probabilities already exceed 1: the table cannot be completed.
        known = total([dec.exact(p) for p in given if p is not None])
        step.add(table([cell("x_i"), cell("P(X = x_i)")], [[cell(dec.exact(x)), cell(dec.exact(p) if p is not None else "?")] for x, p in zip(xs, given, strict=True)]))
        sum_id = dec.value(step, 1 - ps[missing], "sum", rf"{known} = {dec.exact(1 - ps[missing])}", final=True, style="exact")
        step.add(callout("warning", "vd.missing.impossible", sum=val(sum_id)))
        trace.conclusion = [result("vd.conclusion.notlaw", "rejected")]
        trace.summary = {"isLaw": False}
        return trace.to_dict()

    ids = iter(p_ids)
    all_ids: list[str] = []
    for i, (x, p) in enumerate(zip(xs, ps, strict=True)):
        all_ids.append(next(ids) if i != missing else "")
    if missing is not None:
        known = [dec.exact(p) for i, p in enumerate(ps) if i != missing]
        derivation = rf"p = 1 - \left({total(known)}\right) = {dec.exact(ps[missing])}"
        all_ids[missing] = dec.value(step, ps[missing], "pb_probability", derivation, style="exact", concepts=("loi-de-probabilite",))
        step.add(paragraph("vd.law.missing", x=tex(dec.exact(xs[missing]))), math(derivation))
    step.add(pb.law_table(trace, dec, xs, all_ids))

    # ----- is it a law? -----
    check = trace.step("vd.check", "law")
    check.title = text("vd.step.check")
    check.concept("loi-de-probabilite")
    check.add(paragraph("vd.check.intro"), math(r"0 \le P(X = x_i) \le 1 \qquad \sum_i P(X = x_i) = 1"))
    terms = total([dec.exact(p) for p in ps])
    sum_value = sum(ps, Integer(0))
    sum_id = dec.value(check, sum_value, "sum", rf"\sum_i P(X = x_i) = {terms} {dec.tail(sum_value, True)}", final=True, style="exact" if sum_value == 1 else "rounded")
    check.add(math(rf"\sum_i P(X = x_i) {dec.shown(trace, sum_id)}", [sum_id]))
    is_law = sum_value == 1
    if not is_law:
        check.add(callout("warning", "vd.check.fail", sum=val(sum_id)))
        trace.conclusion = [result("vd.conclusion.notlaw", "rejected")]
        trace.summary = {"isLaw": False, "sum": _plain(sum_value)}
        return trace.to_dict()
    check.add(callout("remark" if missing is None else "tip", "vd.check.ok" if missing is None else "vd.check.completed"))
    check.add(pb.law_bars(xs, ps))

    # ----- moments -----
    trace.phase("moments", "vd.phase.moments")
    moments = pb.explain_moments(trace, dec, "moments", xs, ps, all_ids)
    mean_id, mean = moments.mean
    var_id, variance = moments.variance
    std_id, std = moments.std

    # ----- the event -----
    probability: tuple[str, Expr] | None = None
    event_step = None
    if event is not None:
        trace.phase("event", "vd.phase.event")
        event_step = trace.step("vd.event", "event")
        event_step.title = text("vd.step.event")
        event_step.concept("evenement")
        value, chosen = pb.event_probability(xs, ps, event)
        name = event.probability_latex(dec)
        event_step.add(paragraph("vd.event.intro", event=tex(event.latex(dec))))
        if chosen:
            terms = total([rf"P(X = {dec.exact(xs[i])})" for i in chosen])
            numbers = total([dec.exact(ps[i]) for i in chosen])
            event_step.add(paragraph("vd.event.values", count=plain(len(chosen))))
            derivation = rf"{name} = {terms} = {numbers} {dec.tail(value)}"
        else:
            event_step.add(callout("remark", "vd.event.empty"))
            derivation = rf"{name} = 0"
        pid = dec.value(event_step, value, "pb_event", derivation, concepts=("evenement",))
        event_step.add(math(rf"{name} {dec.shown(trace, pid)}", [pid]), pb.law_bars(xs, ps, marked=[xs[i] for i in chosen]))
        if len(chosen) > len(xs) / 2 and len(chosen) < len(xs):
            event_step.add(callout("tip", "vd.event.complement", contrary=tex(r"P(\bar A) = 1 - P(A)")))
        probability = (pid, value)

    headline = [result("vd.conclusion.event", event=tex(event.probability_latex(dec)), p=val(probability[0]))] if event is not None and probability is not None else []
    trace.conclusion = [*headline, result("vd.conclusion", mean=val(mean_id), variance=val(var_id), std=val(std_id))]
    trace.summary = {"isLaw": True, "mean": _plain(mean), "second": _plain(moments.second[1]), "variance": _plain(variance), "std": _plain(std),
                     "event": None if probability is None else _plain(probability[1])}
    questions = [
        {"id": "mean", "kind": "vd.mean", "stepId": moments.steps["expectation"].id, "answerType": "number", "prompt": text("vd.q.mean"), "decomposes": False},
        {"id": "variance", "kind": "vd.variance", "stepId": moments.steps["variance"].id, "answerType": "number", "prompt": text("vd.q.variance"), "decomposes": False},
    ]
    if probability is not None and event_step is not None:
        questions.append({"id": "event", "kind": "vd.event", "stepId": event_step.id, "answerType": "number", "prompt": text("vd.q.event"), "decomposes": False})
    if missing is not None:
        questions.insert(0, {"id": "missing", "kind": "vd.missing", "stepId": "s1", "answerType": "number", "prompt": text("vd.q.missing"), "decomposes": False})
    trace.questions = questions
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    xs, given = _parse(context)
    ps, missing = _completed(xs, given)
    mean, second, variance, _ = pb.moments_of(xs, ps)
    name = kind.removeprefix("vd.")
    if name == "missing" and missing is not None:
        return series.check_number(answer, ps[missing], note="vd.check.missing")
    if name == "mean":
        plain_mean = sum(xs, Integer(0)) / len(xs)
        return series.check_number(answer, mean, note="vd.check.mean", traps=[(plain_mean, "vd.check.mean.unweighted")])
    if name == "variance":
        return series.check_number(answer, variance, note="vd.check.variance", traps=[(second, "vd.check.variance.second"), (mean**2, "vd.check.variance.square")])
    if name == "event":
        event = pb.parse_event(context.get("event"))
        if event is not None:
            value, _ = pb.event_probability(xs, ps, event)
            traps = [(1 - value, "vd.check.event.complement")]
            boundary = {"le": "lt", "lt": "le", "ge": "gt", "gt": "ge"}.get(event.op)
            if boundary:
                other, _ = pb.event_probability(xs, ps, pb.Event(boundary, event.a))
                traps.append((other, "vd.check.event.boundary"))
            return pb.check_probability(answer, value, note="vd.check.event", traps=traps)
    raise InvalidInput("vd.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 7919 + level)
    size = {1: 4, 2: 5}.get(level, 6)
    denominator = 20
    cuts = sorted(rng.sample(range(1, denominator), size - 1))
    counts = [b - a for a, b in zip([0, *cuts], [*cuts, denominator], strict=True)]
    start = rng.randint(-2, 2) if level == 3 else rng.randint(0, 3)
    rows = [[str(start + i), f"{c}/{denominator}"] for i, c in enumerate(counts)]
    if level == 3:
        rows[rng.randrange(size)][1] = ""
    event: dict = {"op": "eq", "a": "", "b": ""}
    if level >= 2:
        event = {"op": rng.choice(["le", "ge", "lt", "gt"]), "a": str(start + rng.randint(1, size - 2)), "b": ""}
    return {"data": rows, "event": event}
