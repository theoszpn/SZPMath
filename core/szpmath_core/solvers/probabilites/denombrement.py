"""Dénombrement (SPEC §12.4): n!, C(n, k) as in the course; arrangements and the choice of the formula are « hors programme ».

The solver returns data only. A choice of k objects among fewer than k is a result with its explanation.
"""

from __future__ import annotations

import random

from sympy import Expr, Integer, binomial, factorial, floor, log

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods.decimales import Decimals
from ...methods.serie import verdict
from ...parsing import parse_number
from ...trace.figures import cell, table, words
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "denombrement"
MAX_N = 60
TASKS = ("factorielle", "combinaisons", "arrangements", "guide")
# situation id -> (the order matters, repetition allowed); the sentences are in the locale (`dn.situation.<id>`)
SITUATIONS = {"1": (True, False), "2": (True, True), "3": (False, False), "4": (False, True),
              "5": (True, False), "6": (True, True), "7": (False, False), "8": (False, True)}
FORMULAS = {(True, False): "arrangement", (True, True): "arrangement_rep", (False, False): "combination", (False, True): "combination_rep"}


def _integer(raw: object, field: str, minimum: int = 0) -> int:
    value = parse_number(str(raw if raw is not None else "").strip(), field=field)
    if value.q != 1 or value < minimum:
        raise InvalidInput("dn.error.integer", field=field)
    if value > MAX_N:
        raise InvalidInput("dn.error.too_big", field=field, params={"max": str(MAX_N)})
    return int(value)


def _flag(raw: object) -> bool:
    return str(raw).lower() in ("yes", "true", "1")


def _parse(input: dict) -> tuple[str, int, int, bool, bool]:
    task = str(input.get("task") or "combinaisons")
    if task not in TASKS:
        raise InvalidInput("dn.error.task", field="task")
    n = _integer(input.get("n"), "n")
    k = _integer(input.get("k"), "k") if task != "factorielle" else 0
    return task, n, k, _flag(input.get("repetition")), _flag(input.get("ordered"))


def _kind(task: str, repetition: bool, ordered: bool) -> str:
    if task == "factorielle":
        return "factorial"
    if task == "combinaisons":
        return "combination_rep" if repetition else "combination"
    if task == "arrangements":
        return "arrangement_rep" if repetition else "arrangement"
    return FORMULAS[(ordered, repetition)]


def _value(kind: str, n: int, k: int) -> Expr:
    return {"factorial": lambda: factorial(n), "combination": lambda: binomial(n, k), "arrangement": lambda: factorial(n) / factorial(n - k),
            "arrangement_rep": lambda: Integer(n) ** k, "combination_rep": lambda: binomial(n + k - 1, k)}[kind]()


def _defined(kind: str, n: int, k: int) -> bool:
    return kind not in ("combination", "arrangement") or k <= n


def _product(first: int, count: int) -> str:
    """`first × (first - 1) × … ` with `count` factors, abbreviated when long."""
    if count <= 0:
        return "1"
    terms = [str(first - i) for i in range(count)]
    return " \\times ".join(terms if count <= 5 else [*terms[:3], r"\dots", terms[-1]])


def _written(value: Expr) -> tuple[str, str | None]:
    """The writing of a count: the whole integer, or a power of ten beyond twelve digits (with `≈`)."""
    if abs(value) < 10**12:
        return str(value), None
    exponent = int(floor(log(abs(value), 10)))
    mantissa = Decimals({"rounding": 4}).rounded(value / Integer(10) ** exponent, True)[0]
    shown = rf"{mantissa} \times 10^{{{exponent}}}"
    return shown, shown


def _count(owner, expr: Expr, derivation: str, concepts: tuple[str, ...] = ()) -> str:
    latex, approx = _written(expr)
    whole = rf"{derivation} = {expr}" if approx else derivation
    return owner.value(expr, "result", derivation=whole, latex=latex, approx=approx, concepts=concepts)


def _shown(trace: Trace, value_id: str) -> str:
    return rf"{'\\approx' if 'approx' in trace.values[value_id] else '='} {trace.ref(value_id)}"


def _factorial(trace: Trace, phase: str, n: int) -> tuple[str, Expr]:
    step = trace.step("dn.factorial", phase)
    step.title = text("dn.step.factorial")
    step.concept("factorielle")
    step.add(paragraph("dn.factorial.intro", n=tex(str(n))), math(r"n! = n \times (n-1) \times \dots \times 2 \times 1"))
    value = factorial(n)
    expanded = _product(n, n)
    value_id = _count(step, value, rf"{n}! = {expanded}", ("factorielle",))
    step.add(math(rf"{n}! = {expanded} {_shown(trace, value_id)}", [value_id]))
    if n <= 1:
        step.add(callout("remark", "dn.factorial.zero" if n == 0 else "dn.factorial.one"))
    step.add(callout("tip", "dn.factorial.orders", n=tex(str(n))))
    return value_id, value


def _combination(trace: Trace, phase: str, n: int, k: int, *, name: str = "C") -> tuple[str, Expr]:
    step = trace.step("dn.combination", phase)
    step.title = text("dn.step.combination")
    step.concept("combinaison", "factorielle")
    step.add(paragraph("dn.combination.intro", n=tex(str(n)), k=tex(str(k))), math(rf"{name}(n, k) = \binom{{n}}{{k}} = \frac{{n!}}{{k!\,(n-k)!}}"))
    value = binomial(n, k)
    big, small = max(k, n - k), min(k, n - k)
    head = rf"{name}({n}, {k}) = \frac{{{n}!}}{{{k}!\,{n - k}!}}"
    if small == 0:
        derivation = rf"{head} = \frac{{{n}!}}{{{n}!\,0!}} = 1"
        step.add(callout("remark", "dn.combination.edge", n=tex(str(n))))
    else:
        top = _product(n, small)
        bottom = _product(small, small)
        cancelled = rf"\frac{{{_product(n, small)} \times \cancel{{{big}!}}}}{{{small}! \times \cancel{{{big}!}}}}" if small < n else "1"
        derivation = rf"{head} = {cancelled} = \frac{{{top}}}{{{bottom}}}"
        step.add(paragraph("dn.combination.cancel", big=tex(f"{big}!"), count=plain(small)))
    value_id = _count(step, value, derivation, ("combinaison",))
    step.add(math(f"{derivation} {_shown(trace, value_id)}", [value_id]))
    if 0 < k < n and k != n - k:
        sym = trace.step("dn.symmetry", phase, parent=step)
        sym.title = text("dn.step.symmetry")
        sym.collapsed = True
        sym.add(paragraph("dn.symmetry.text", k=tex(str(k)), other=tex(str(n - k))), math(rf"\binom{{{n}}}{{{k}}} = \binom{{{n}}}{{{n - k}}}"))
    if 0 < k < n:
        link = trace.step("dn.binomial", phase, parent=step)
        link.title = text("dn.step.binomial")
        link.collapsed = True
        link.concept("loi-binomiale-coefficient")
        link.add(paragraph("dn.binomial.text", coefficient=tex(rf"\binom{{{n}}}{{{k}}}"), n=tex(str(n)), k=tex(str(k))), math(rf"P(X = {k}) = \binom{{{n}}}{{{k}}} p^{{{k}}} (1-p)^{{{n - k}}} \qquad X \sim \mathcal{{B}}({n}\,;\,p)"))
    return value_id, value


def _arrangement(trace: Trace, phase: str, n: int, k: int) -> tuple[str, Expr]:
    step = trace.step("dn.arrangement", phase)
    step.title = text("dn.step.arrangement")
    step.concept("arrangement", "factorielle")
    step.add(callout("hors-programme", "dn.hp.arrangement"))
    step.add(paragraph("dn.arrangement.intro", n=tex(str(n)), k=tex(str(k))), math(r"A(n, k) = \frac{n!}{(n-k)!} = n \times (n-1) \times \dots \times (n-k+1)"))
    value = factorial(n) / factorial(n - k)
    derivation = rf"A({n}, {k}) = \frac{{{n}!}}{{{n - k}!}} = {_product(n, k)}"
    value_id = _count(step, value, derivation, ("arrangement",))
    step.add(math(f"{derivation} {_shown(trace, value_id)}", [value_id]))
    if k == n:
        step.add(callout("remark", "dn.arrangement.full", n=tex(str(n))))
    return value_id, value


def _arrangement_rep(trace: Trace, phase: str, n: int, k: int) -> tuple[str, Expr]:
    step = trace.step("dn.arrangement_rep", phase)
    step.title = text("dn.step.arrangement_rep")
    step.concept("arrangement")
    step.add(callout("hors-programme", "dn.hp.repetition"))
    step.add(paragraph("dn.arrangement_rep.intro", n=tex(str(n)), k=tex(str(k))), math(r"n \times n \times \dots \times n = n^k"))
    value = Integer(n) ** k
    factors = " \\times ".join([str(n)] * k) if k <= 5 else rf"{n} \times {n} \times \dots \times {n}"
    derivation = rf"{n}^{{{k}}} = {factors}" if k > 0 else rf"{n}^0 = 1"
    value_id = _count(step, value, derivation)
    step.add(math(f"{derivation} {_shown(trace, value_id)}", [value_id]))
    return value_id, value


def _combination_rep(trace: Trace, phase: str, n: int, k: int) -> tuple[str, Expr]:
    step = trace.step("dn.combination_rep", phase)
    step.title = text("dn.step.combination_rep")
    step.concept("combinaison")
    step.add(callout("hors-programme", "dn.hp.repetition"))
    big = n + k - 1
    step.add(paragraph("dn.combination_rep.intro", n=tex(str(n)), k=tex(str(k))), math(r"\binom{n + k - 1}{k}"))
    value = binomial(big, k)
    derivation = rf"\binom{{{n} + {k} - 1}}{{{k}}} = \binom{{{big}}}{{{k}}} = \frac{{{_product(big, k)}}}{{{_product(k, k)}}}" if k > 0 else rf"\binom{{{big}}}{{0}} = 1"
    value_id = _count(step, value, derivation, ("combinaison",))
    step.add(math(f"{derivation} {_shown(trace, value_id)}", [value_id]))
    return value_id, value


def _guide(trace: Trace, phase: str, ordered: bool, repetition: bool) -> None:
    step = trace.step("dn.guide", phase)
    step.title = text("dn.step.guide")
    step.concept("denombrement-choix")
    step.add(callout("hors-programme", "dn.hp.guide"), paragraph("dn.guide.questions"))
    layout = [(True, False), (True, True), (False, False), (False, True)]
    formulas = [r"A(n,k) = \frac{n!}{(n-k)!}", r"n^k", r"C(n,k) = \binom{n}{k}", r"\binom{n+k-1}{k}"]
    answer = lambda flag: words("dn.table.yes" if flag else "dn.table.no")
    rows = [[answer(o), answer(r), cell(f)] for (o, r), f in zip(layout, formulas, strict=True)]
    step.add(table([words("dn.table.order"), words("dn.table.repetition"), words("dn.table.formula")], rows, [{"row": layout.index((ordered, repetition)), "role": "result"}]))
    step.add(paragraph(f"dn.guide.chosen.{FORMULAS[(ordered, repetition)]}"))


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    task, n, k, repetition, ordered = _parse(input)
    situation = str(input.get("situation") or "")
    kind = _kind(task, repetition, ordered)
    echo = {"task": task, "n": str(n), "k": "" if task == "factorielle" else str(k), "repetition": "yes" if repetition else "no", "ordered": "yes" if ordered else "no", "situation": situation}
    trace = Trace(PAGE, echo, options.get("locale", "fr"))
    trace.phase("count", "dn.phase.count")
    if task == "guide":
        if situation in SITUATIONS:
            trace.intro = [callout("remark", f"dn.situation.{situation}", n=plain(str(n)), k=plain(str(k)))]
        _guide(trace, "count", ordered, repetition)
    if not _defined(kind, n, k):
        step = trace.step("dn.impossible", "count")
        step.title = text("dn.step.impossible")
        step.concept("combinaison")
        step.add(paragraph("dn.impossible.text", n=tex(str(n)), k=tex(str(k))), callout("warning", "dn.impossible.callout"))
        trace.conclusion = [result("dn.conclusion.impossible", "rejected", n=tex(str(n)), k=tex(str(k)))]
        trace.summary = {"defined": False, "task": task}
        trace.questions = []
        return trace.to_dict()

    if kind == "factorial":
        value_id, value = _factorial(trace, "count", n)
    elif kind == "combination":
        value_id, value = _combination(trace, "count", n, k)
    elif kind == "arrangement":
        value_id, value = _arrangement(trace, "count", n, k)
    elif kind == "arrangement_rep":
        value_id, value = _arrangement_rep(trace, "count", n, k)
    else:
        value_id, value = _combination_rep(trace, "count", n, k)
    value_step = trace.values[value_id]["producedBy"]
    trace.conclusion = [result(f"dn.conclusion.{kind}", value=val(value_id), n=tex(str(n)), k=tex(str(k)))]
    trace.summary = {"defined": True, "task": task, "kind": kind, "value": str(value)}
    question = {"id": "value", "kind": "dn.value", "stepId": value_step, "answerType": "number", "prompt": text("dn.q.value"), "decomposes": False}
    trace.questions = [question]
    if task == "guide" and situation in SITUATIONS:
        trace.questions.insert(0, {"id": "formula", "kind": "dn.formula", "stepId": "s1", "answerType": "choice", "prompt": text("dn.q.formula"),
                                   "options": [{"id": name, "key": f"dn.q.opt.{name}"} for name in FORMULAS.values()], "decomposes": False})
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    task, n, k, repetition, ordered = _parse(context)
    chosen = _kind(task, repetition, ordered)
    name = kind.removeprefix("dn.")
    if name == "formula":
        if str(answer.get("choice", "")) == FORMULAS[(ordered, repetition)]:
            return verdict("correct")
        picked = str(answer.get("choice", ""))
        note = "dn.check.formula.order" if picked in ("combination", "combination_rep") and ordered else "dn.check.formula.repetition" if picked.endswith("_rep") != repetition else "dn.check.formula"
        return verdict("incorrect", note)
    if name == "value":
        given = parse_number(str(answer.get("value", "")), field="value")
        expected = _value(chosen, n, k)
        if given == expected:
            return verdict("correct")
        traps = []
        if chosen == "combination":
            traps = [(_value("arrangement", n, k), "dn.check.value.order"), (factorial(n), "dn.check.value.factorial")]
        elif chosen == "arrangement":
            traps = [(_value("combination", n, k), "dn.check.value.unordered"), (Integer(n) ** k, "dn.check.value.repetition")]
        elif chosen == "factorial" and n > 0:
            traps = [(factorial(n - 1), "dn.check.value.previous")]
        note = next((trap_note for trap, trap_note in traps if given == trap), "dn.check.value")
        return verdict("incorrect", note, ["value"])
    raise InvalidInput("dn.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 6007 + level)
    if level == 1:
        if rng.random() < 0.5:
            return {"task": "factorielle", "n": str(rng.randint(4, 9)), "k": "", "repetition": "no", "ordered": "yes", "situation": ""}
        n = rng.randint(5, 8)
        return {"task": "combinaisons", "n": str(n), "k": str(rng.randint(2, n - 2)), "repetition": "no", "ordered": "yes", "situation": ""}
    if level == 2:
        n = rng.randint(7, 14)
        return {"task": "combinaisons", "n": str(n), "k": str(rng.randint(2, n - 2)), "repetition": "no", "ordered": "yes", "situation": ""}
    situation = rng.choice(list(SITUATIONS))
    ordered, repetition = SITUATIONS[situation]
    n = rng.randint(5, 10)
    k = rng.randint(2, 4) if repetition else rng.randint(2, min(4, n))
    return {"task": "guide", "n": str(n), "k": str(k), "repetition": "yes" if repetition else "no", "ordered": "yes" if ordered else "no", "situation": situation}
