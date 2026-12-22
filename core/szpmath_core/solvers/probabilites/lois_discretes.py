"""Lois discrètes (SPEC §12.4): Bernoulli, binomiale, Poisson and géométrique (hors programme).

The model is recognised, `P(X = k)` is written with its formula, an event is a sum (or one minus a sum),
E(X) and V(X) come from the law's formulas. The solver returns data only.
"""

from __future__ import annotations

import random

from sympy import Expr, Integer, Rational, sqrt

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

PAGE = "lois-discretes"
LAWS = ("bernoulli", "binomiale", "poisson", "geometrique")
MAX_N = 60  # trials of a binomial law, and the largest bound of an event
MAX_LAMBDA = 30
CHECK_N = 15  # a binomial table this short is added as a check of E and V
TABLE_TERMS = 12
CONCEPT = {"bernoulli": "loi-bernoulli", "binomiale": "loi-binomiale", "poisson": "loi-poisson", "geometrique": "loi-geometrique"}
NOTATION = {"bernoulli": r"\mathcal{{B}}({p})", "binomiale": r"\mathcal{{B}}({n}\,;\,{p})", "poisson": r"\mathcal{{P}}({lam})", "geometrique": r"\mathcal{{G}}({p})"}


def _whole(raw: object, field: str, low: int, high: int) -> int:
    value = parse_number(str(raw if raw is not None else "").strip(), field=field)
    if value.q != 1 or not low <= value <= high:
        raise InvalidInput("ld.error.n" if field == "n" else "ld.error.bound", field=field, params={"low": str(low), "high": str(high)})
    return int(value)


def _parse(input: dict) -> tuple[str, int, Rational, Rational, pb.Event | None]:
    law = str(input.get("law") or "binomiale")
    if law not in LAWS:
        raise InvalidInput("ld.error.law", field="law")
    n = _whole(input.get("n"), "n", 1, MAX_N) if law == "binomiale" else 1
    p = Rational(0)
    if law != "poisson":
        p = parse_number(str(input.get("p") or ""), field="p")
        if not 0 < p < 1:
            raise InvalidInput("ld.error.p", field="p")
    lam = Rational(0)
    if law == "poisson":
        lam = parse_number(str(input.get("lam") or ""), field="lam")
        if not 0 < lam <= MAX_LAMBDA:
            raise InvalidInput("ld.error.lambda", field="lam", params={"max": str(MAX_LAMBDA)})
    event = pb.parse_event(input.get("event"))
    if event is not None:
        for name, bound in (("a", event.a), ("b", event.b)):
            if bound is not None and (bound.q != 1 or not -1 <= bound <= MAX_N):
                raise InvalidInput("ld.error.bound", field=f"event.{name}", params={"low": "0", "high": str(MAX_N)})
    return law, n, p, lam, event


def _echo(input: dict) -> dict:
    return {"law": str(input.get("law") or "binomiale"), "n": str(input.get("n") or ""), "p": str(input.get("p") or ""), "lam": str(input.get("lam") or ""),
            "event": pb.echo_event(input.get("event")), "situation": str(input.get("situation") or "")}


def _support(law: str, n: int) -> tuple[int, int | None]:
    return {"bernoulli": (0, 1), "binomiale": (0, n), "poisson": (0, None), "geometrique": (1, None)}[law]


def _pmf(law: str, n: int, p: Expr, lam: Expr, k: int) -> Expr:
    if law == "bernoulli":
        return p if k == 1 else 1 - p
    if law == "binomiale":
        return pb.binomial_pmf(n, p, k)
    if law == "poisson":
        return pb.poisson_pmf(lam, k)
    return pb.geometric_pmf(p, k)


def _moments(law: str, n: int, p: Expr, lam: Expr) -> tuple[Expr, Expr]:
    return {"bernoulli": (p, p * (1 - p)), "binomiale": (n * p, n * p * (1 - p)), "poisson": (lam, lam), "geometrique": (1 / p, (1 - p) / p**2)}[law]


def _bracket(value: Expr, dec: Decimals) -> str:
    return rf"\left({dec.exact(value)}\right)"


def _pmf_derivation(law: str, n: int, p: Expr, lam: Expr, k: int, dec: Decimals, value: Expr) -> str:
    head = f"P(X = {k})"
    if law == "bernoulli":
        return rf"{head} = {'p' if k == 1 else '1 - p'} = {dec.exact(value)}"
    if law == "binomiale":
        return (rf"{head} = \binom{{{n}}}{{{k}}} \, p^{{{k}}} (1 - p)^{{{n - k}}} = {pb._binomial(n, k)} \times {_bracket(p, dec)}^{{{k}}} \times {_bracket(1 - p, dec)}^{{{n - k}}} "
                rf"{dec.tail(value)}")
    if law == "poisson":
        return rf"{head} = e^{{-\lambda}} \frac{{\lambda^{{{k}}}}}{{{k}!}} = e^{{-{dec.exact(lam)}}} \times \frac{{{_bracket(lam, dec)}^{{{k}}}}}{{{k}!}} {dec.tail(value)}"
    return rf"{head} = (1 - p)^{{{k - 1}}} \, p = {_bracket(1 - p, dec)}^{{{k - 1}}} \times {_bracket(p, dec)} {dec.tail(value)}"


def _plan(op: str, a: int, b: int | None, low: int, high: int | None, bound: int) -> tuple[list[int], list[int], list[int]]:
    """The values of the event, of its complement (up to `bound` when the support is unbounded) and the values to compute."""
    top = high if high is not None else max(bound, a, b or 0) + 1
    event = pb.Event(op, Rational(a), None if b is None else Rational(b))
    inside = [k for k in range(low, top + 1) if event.holds(Integer(k))]
    outside = [k for k in range(low, top + 1) if not event.holds(Integer(k))]
    unbounded_above = op in ("ge", "gt")
    if high is None:
        return inside, outside, outside if unbounded_above else inside
    return inside, outside, inside if len(inside) <= len(outside) else outside


def _event_value(law: str, n: int, p: Expr, lam: Expr, event: pb.Event) -> Expr:
    """`P(event)` exactly: the sum of its values, or one minus the sum of the others when it is unbounded above."""
    low, high = _support(law, n)
    inside, outside, _ = _plan(event.op, int(event.a), None if event.b is None else int(event.b), low, high, MAX_N if high is None else high)
    if high is None and event.op in ("ge", "gt"):
        return 1 - sum((_pmf(law, n, p, lam, k) for k in outside), Integer(0))
    return sum((_pmf(law, n, p, lam, k) for k in inside), Integer(0))


def _shown_range(law: str, n: int, p: Expr, lam: Expr, event: pb.Event | None) -> list[int]:
    """The values drawn in the chart: the whole support, or the first values that carry the mass (all but 10^-4)."""
    low, high = _support(law, n)
    if high is not None:
        return list(range(low, high + 1))
    reach = 0 if event is None else int(max(event.a, event.b or 0, 0))
    mass, k = 0.0, low
    shown: list[int] = []
    while k <= MAX_N and (1 - mass > 1e-4 or k <= reach + 1):
        shown.append(k)
        mass += float(_pmf(law, n, p, lam, k).evalf())
        k += 1
    return shown


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    law, n, p, lam, event = _parse(input)
    situation = str(input.get("situation") or "")
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input), options.get("locale", "fr"))
    low, high = _support(law, n)
    notation = NOTATION[law].format(n=n, p=dec.exact(p), lam=dec.exact(lam))
    names = {"n": plain(str(n)), "p": plain(dec.exact(p).replace("{,}", ",")), "lam": plain(dec.exact(lam).replace("{,}", ","))}
    wanted = event.probability_latex(dec) if event is not None else ""
    if situation in SITUATIONS_BY_ID:
        # A callout, not a paragraph: the practice statement keeps every block but the sentences.
        trace.intro = [callout("remark", f"ld.situation.{situation}", **names)] + ([math(wanted)] if wanted else [])
    else:
        trace.intro = [math(rf"X \sim {notation} \qquad {wanted}" if wanted else rf"X \sim {notation}")]

    # ----- the model -----
    trace.phase("model", "ld.phase.model")
    model = trace.step("ld.model", "model")
    model.title = text("ld.step.model")
    model.concept(CONCEPT[law])
    model.add(paragraph(f"ld.model.{law}"))
    if law == "geometrique":
        model.add(callout("hors-programme", "ld.hp.geometrique"))
    if law in ("binomiale", "bernoulli"):
        model.add(callout("warning", "ld.model.replacement"))
    if law == "poisson":
        model.add(callout("remark", "ld.model.poisson.note"))
    model.add(paragraph("ld.model.parameters", law=tex(rf"X \sim {notation}")))
    if law == "bernoulli":
        model.add(callout("remark", "ld.model.bernoulli.binomial"))
    chart_range = _shown_range(law, n, p, lam, event)

    # ----- P(X = k) and the event -----
    probability: tuple[str, Expr] | None = None
    point_step = event_step = None
    if event is not None:
        a = int(event.a)
        b = None if event.b is None else int(event.b)
        inside, outside, computed = _plan(event.op, a, b, low, high, MAX_N if high is None else high)
        if high is None and event.op not in ("ge", "gt"):
            inside = [k for k in inside if k >= low]
        trace.phase("event", "ld.phase.event")
        point_step = trace.step("ld.pmf", "event")
        point_step.title = text("ld.step.pmf")
        point_step.concept("evenement", CONCEPT[law])
        name = event.probability_latex(dec)
        point_step.add(paragraph(f"ld.pmf.{law}"), math({"bernoulli": r"P(X = k) = p^k (1 - p)^{1-k}", "binomiale": r"P(X = k) = \binom{n}{k} p^k (1 - p)^{n-k}",
                                                         "poisson": r"P(X = k) = e^{-\lambda} \frac{\lambda^k}{k!}", "geometrique": r"P(X = k) = (1 - p)^{k-1} p"}[law]))
        ids: dict[int, str] = {}
        for k in computed:
            value = _pmf(law, n, p, lam, k)
            ids[k] = dec.value(point_step, value, "pb_probability", _pmf_derivation(law, n, p, lam, k, dec, value), concepts=("evenement",))
        shown = computed[:4]
        for k in shown:
            point_step.add(math(f"P(X = {k}) {dec.shown(trace, ids[k])}", [ids[k]]))
        if len(computed) > len(shown):
            point_step.add(paragraph("ld.pmf.more", count=plain(len(computed) - len(shown))))
        if len(computed) <= TABLE_TERMS and len(computed) > 1:
            point_step.add(table([cell("k"), *[cell(str(k)) for k in computed]], [[cell("P(X = k)"), *[cell(trace.ref(ids[k])) for k in computed]]]))
        marked = [Integer(k) for k in chart_range if event.holds(Integer(k))]
        point_step.add(pb.law_bars([Integer(k) for k in chart_range], [_pmf(law, n, p, lam, k) for k in chart_range], marked=marked))

        if event.op == "eq" and len(inside) == 1:
            pid, value = ids[a], _pmf(law, n, p, lam, a)
            event_step = point_step
        else:
            event_step = trace.step("ld.event", "event")
            event_step.title = text("ld.step.event")
            event_step.concept("evenement")
            event_step.add(paragraph("ld.event.intro", event=tex(event.latex(dec))))
            if not inside:
                event_step.add(callout("remark", "ld.event.empty"))
                value, derivation = Integer(0), rf"{name} = 0"
            elif not outside:
                event_step.add(callout("remark", "ld.event.all"))
                value, derivation = Integer(1), rf"{name} = 1"
            elif computed == inside:
                terms = total([rf"P(X = {k})" for k in inside])
                value = _event_value(law, n, p, lam, event)
                numbers = total([trace.ref(ids[k]) for k in inside])
                event_step.add(paragraph("ld.event.sum", count=plain(len(inside))))
                derivation = rf"{name} = {terms} = {numbers} {dec.tail(value)}"
            else:
                value = _event_value(law, n, p, lam, event)
                contrary = pb.Event({"ge": "lt", "gt": "le", "le": "gt", "lt": "ge"}.get(event.op, "lt"), event.a)
                if event.op == "between" or event.op == "eq":
                    contrary = event
                rest = total([rf"P(X = {k})" for k in outside])
                numbers = total([trace.ref(ids[k]) for k in outside])
                event_step.add(paragraph("ld.event.complement", contrary=tex(rf"P({contrary.latex(dec)})" if event.op in ("ge", "gt", "le", "lt") else rest)))
                derivation = rf"{name} = 1 - \left({rest}\right) = 1 - \left({numbers}\right) {dec.tail(value)}"
            pid = dec.value(event_step, value, "pb_event", derivation, concepts=("evenement",))
            event_step.add(math(f"{name} {dec.shown(trace, pid)}", [pid]))
        probability = (pid, value)

    # ----- E(X), V(X) -----
    trace.phase("moments", "ld.phase.moments")
    mean, variance = _moments(law, n, p, lam)
    std = sqrt(variance)
    formulas = {"bernoulli": (r"E(X) = p", r"V(X) = p(1 - p)"), "binomiale": (r"E(X) = np", r"V(X) = np(1 - p)"), "poisson": (r"E(X) = \lambda", r"V(X) = \lambda"),
                "geometrique": (r"E(X) = \frac{1}{p}", r"V(X) = \frac{1 - p}{p^2}")}[law]
    substitutions = {"bernoulli": (f"{dec.exact(p)}", rf"{dec.exact(p)} \times {_bracket(1 - p, dec)}"),
                     "binomiale": (rf"{n} \times {dec.exact(p)}", rf"{n} \times {dec.exact(p)} \times {_bracket(1 - p, dec)}"),
                     "poisson": (f"{dec.exact(lam)}", f"{dec.exact(lam)}"),
                     "geometrique": (rf"\frac{{1}}{{{dec.exact(p)}}}", rf"\frac{{1 - {dec.exact(p)}}}{{{dec.exact(p)}^2}}")}[law]
    expectation = trace.step("ld.expectation", "moments")
    expectation.title = text("ld.step.expectation")
    expectation.concept("esperance", CONCEPT[law])
    expectation.add(paragraph(f"ld.moments.{law}"), math(formulas[0]))
    mean_id = dec.value(expectation, mean, "mean", rf"{formulas[0]} = {substitutions[0]} {dec.tail(mean, True)}", final=True, concepts=("esperance",))
    expectation.add(math(f"E(X) {dec.shown(trace, mean_id)}", [mean_id]))
    variance_step = trace.step("ld.variance", "moments")
    variance_step.title = text("ld.step.variance")
    variance_step.concept("variance-loi")
    variance_step.add(math(formulas[1]))
    var_id = dec.value(variance_step, variance, "variance", rf"{formulas[1]} = {substitutions[1]} {dec.tail(variance, True)}", final=True, concepts=("variance-loi",))
    variance_step.add(math(f"V(X) {dec.shown(trace, var_id)}", [var_id]))
    std_step = trace.step("ld.std", "moments")
    std_step.title = text("ld.step.std")
    std_step.concept("ecart-type-loi")
    std_id = dec.value(std_step, std, "std", rf"\sigma(X) = \sqrt{{V(X)}} = \sqrt{{{dec.exact(variance)}}} {dec.tail(std, True)}", final=True, concepts=("ecart-type-loi",))
    std_step.add(math(f"\\sigma(X) {dec.shown(trace, std_id)}", [std_id]))
    if high is not None and high <= CHECK_N:
        check = trace.step("ld.check", "moments", parent=variance_step)
        check.title = text("ld.step.check")
        check.collapsed = True
        check.add(paragraph("ld.check.intro"))
        xs = [Integer(k) for k in range(low, high + 1)]
        ps = [_pmf(law, n, p, lam, k) for k in range(low, high + 1)]
        ids = [dec.value(check, q, "pb_probability", style="exact") for q in ps]
        check.add(pb.law_table(trace, dec, xs, ids))
        inner = pb.explain_moments(trace, dec, "moments", xs, ps, ids, parent=check)
        for step in inner.steps.values():
            step.collapsed = True
        agree = inner.mean[1] == mean and inner.variance[1] == variance
        check.add(callout("remark" if agree else "warning", "ld.check.agree" if agree else "ld.check.differ"))

    headline = [result("ld.conclusion.event", event=tex(event.probability_latex(dec)), p=val(probability[0]))] if event is not None and probability is not None else []
    trace.conclusion = [*headline, result("ld.conclusion", mean=val(mean_id), variance=val(var_id), std=val(std_id))]
    trace.summary = {"law": law, "mean": _plain(mean), "variance": _plain(variance), "std": _plain(std), "event": None if probability is None else _plain(probability[1])}
    questions: list[dict] = []
    if situation in SITUATIONS_BY_ID:
        questions.append({"id": "model", "kind": "ld.model", "stepId": model.id, "answerType": "choice", "prompt": text("ld.q.model"),
                          "options": [{"id": name, "key": f"ld.q.opt.{name}"} for name in LAWS if name != "geometrique"], "decomposes": False})
    if probability is not None and event_step is not None:
        questions.append({"id": "event", "kind": "ld.event", "stepId": event_step.id, "answerType": "number", "prompt": text("ld.q.event"), "decomposes": False})
    questions += [
        {"id": "mean", "kind": "ld.mean", "stepId": expectation.id, "answerType": "number", "prompt": text("ld.q.mean"), "decomposes": False},
        {"id": "variance", "kind": "ld.variance", "stepId": variance_step.id, "answerType": "number", "prompt": text("ld.q.variance"), "decomposes": False},
    ]
    trace.questions = questions
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    law, n, p, lam, event = _parse(context)
    name = kind.removeprefix("ld.")
    mean, variance = _moments(law, n, p, lam)
    if name == "model":
        picked = str(answer.get("choice", ""))
        if picked == law:
            return series.verdict("correct")
        note = "ld.check.model.binomial" if law == "binomiale" and picked == "bernoulli" else "ld.check.model"
        return series.verdict("incorrect", note)
    if name == "mean":
        return series.check_number(answer, mean, note="ld.check.mean")
    if name == "variance":
        return series.check_number(answer, variance, note="ld.check.variance", traps=[(mean, "ld.check.variance.mean"), (sqrt(variance), "ld.check.variance.std")])
    if name == "event" and event is not None:
        value = _event_value(law, n, p, lam, event)
        traps = [(1 - value, "ld.check.event.complement")]
        boundary = {"le": "lt", "lt": "le", "ge": "gt", "gt": "ge"}.get(event.op)
        if boundary:
            traps.append((_event_value(law, n, p, lam, pb.Event(boundary, event.a)), "ld.check.event.boundary"))
        if event.op in ("le", "lt", "ge", "gt"):
            traps.append((_event_value(law, n, p, lam, pb.Event("eq", event.a)), "ld.check.event.point"))
        return pb.check_probability(answer, value, note="ld.check.event", traps=traps)
    raise InvalidInput("ld.check.unknown", field="kind")


# situation id -> the law it describes; the sentences are `ld.situation.<id>` in the locale
SITUATIONS_BY_ID = {"1": "bernoulli", "2": "bernoulli", "3": "binomiale", "4": "binomiale", "5": "binomiale", "6": "poisson", "7": "poisson", "8": "poisson"}


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 4231 + level)
    situation = rng.choice(list(SITUATIONS_BY_ID)) if level == 1 else rng.choice([s for s, law in SITUATIONS_BY_ID.items() if law != "bernoulli"])
    law = SITUATIONS_BY_ID[situation]
    n, p, lam = "", "", ""
    if law == "bernoulli":
        p = rng.choice(["0,2", "0,3", "0,4", "0,6", "0,7"])
    elif law == "binomiale":
        n, p = str(rng.randint(4, 10 if level < 3 else 14)), rng.choice(["0,2", "0,3", "0,4", "0,5", "0,6", "0,1"])
    else:
        lam = rng.choice(["1", "1,5", "2", "2,5", "3", "4"])
    event = {"op": "eq", "a": "", "b": ""}
    top = 1 if law == "bernoulli" else int(n) if n else 6
    if level == 1:
        event = {"op": "eq", "a": str(rng.randint(0, min(top, 4))), "b": ""}
    elif level == 2:
        event = {"op": rng.choice(["le", "ge"]), "a": str(rng.randint(1, min(top - 1, 4) if top > 1 else 1)), "b": ""}
    else:
        low = rng.randint(1, 2)
        event = {"op": rng.choice(["between", "gt", "lt"]), "a": str(low), "b": str(low + rng.randint(1, 2))}
        if event["op"] != "between":
            event["b"] = ""
    return {"law": law, "n": n, "p": p, "lam": lam, "event": event, "situation": situation}
