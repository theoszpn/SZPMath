"""Test d'adéquation du khi-deux (SPEC §12.5): do observed counts follow a given law?

Expected counts `N p_i`, merging of the classes whose expected count is below 5, the distance
`χ² = Σ (O − E)² / E`, `k − 1` degrees of freedom (the parameters are typed, none is estimated) and the shared
decision of `methods/tests.py`. The solver returns data only.
"""

from __future__ import annotations

import random
from math import comb, factorial

from sympy import Expr, Integer, Rational, exp

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import khi2 as kh
from ...methods import tests as ts
from ...methods.decimales import Decimals
from ...methods.kept import plain as _plain
from ...parsing import parse_number
from ...trace.charts import bars
from ...trace.figures import cell, table
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text

PAGE = "khi2-adequation"
LAWS = ("uniform", "proportions", "binomial", "poisson")
MAX_ROWS = 20
LAW_CONCEPT = {"uniform": "loi-uniforme", "proportions": "effectif", "binomial": "loi-binomiale", "poisson": "loi-poisson"}
MAX_TOTAL = 1_000_000


class Problem:
    def __init__(self, input: dict):
        self.law = str(input.get("law") or "uniform")
        if self.law not in LAWS:
            raise InvalidInput("ka.error.law", field="law")
        self.alpha = ts.parse_alpha(input.get("alpha"))
        self.labels: list[str] = []
        self.observed: list[int] = []
        self.probs: list[Expr] = []
        self.n_param: int | None = None
        self.p_param: Rational | None = None
        self.lam: Rational | None = None
        self.tail = False
        self._read(input)

    # ----- reading -----
    def _read(self, input: dict) -> None:
        field = self.law
        qualitative = self.law in ("uniform", "proportions")
        width = 3 if self.law == "proportions" else 2
        data = input.get(field) or []
        rows = self._rows(data, width, field, qualitative)
        if self.law == "binomial":
            n = parse_number(str(input.get("n") or ""), field="n")
            p = parse_number(str(input.get("p") or ""), field="p")
            if n != int(n) or n < 1 or n > 1000:
                raise InvalidInput("ka.error.n", field="n")
            if not 0 < p < 1:
                raise InvalidInput("ka.error.p", field="p")
            self.n_param, self.p_param = int(n), p
        if self.law == "poisson":
            lam = parse_number(str(input.get("lambda") or ""), field="lambda")
            if lam <= 0:
                raise InvalidInput("ka.error.lambda", field="lambda")
            self.lam = lam
        total = sum(self.observed)
        if total < 2 or total > MAX_TOTAL:
            raise InvalidInput("ka.error.total", field=field)
        k = len(self.observed)
        if self.law == "uniform":
            self.probs = [Rational(1, k)] * k
        elif self.law == "proportions":
            self.probs = [row[2] for row in rows]
            for r, p in enumerate(self.probs):
                if not 0 < p < 1:
                    raise InvalidInput("ka.error.prob", field=f"{field}.{r}.2")
            if sum(self.probs) != 1:
                raise InvalidInput("ka.error.sum", field=field)
        else:
            self.probs = self._numeric_probs(k)

    def _rows(self, data: object, width: int, field: str, qualitative: bool) -> list[list]:
        if not isinstance(data, list) or not all(isinstance(row, list) for row in data):
            raise InvalidInput("table.error.shape", field=field)
        cells = []
        for r, row in enumerate(data):
            texts = [str(c if c is not None else "").strip() for c in row]
            if any(texts):
                cells.append((r, texts))
        if len(cells) < 2:
            raise InvalidInput("table.error.too_few", field=field, params={"min": "2"})
        if len(cells) > MAX_ROWS:
            raise InvalidInput("table.error.too_many", field=field, params={"max": str(MAX_ROWS)})
        out = []
        for r, texts in cells:
            if len(texts) != width:
                raise InvalidInput("table.error.shape", field=field)
            for c, t in enumerate(texts):
                if not t:
                    raise InvalidInput("table.error.empty_cell", field=f"{field}.{r}.{c}")
            if qualitative:
                label = texts[0]
                if len(label) > 24 or any(ch in label for ch in "\\{}$[]|<>"):
                    raise InvalidInput("sd.error.label", field=f"{field}.{r}.0")
                if label in self.labels:
                    raise InvalidInput("sd.error.duplicate", field=f"{field}.{r}.0")
                self.labels.append(label)
                numbers = [parse_number(t, field=f"{field}.{r}.{c}") for c, t in enumerate(texts) if c >= 1]
            else:
                numbers = [parse_number(t, field=f"{field}.{r}.{c}") for c, t in enumerate(texts)]
                value = numbers[0]
                if value != int(value) or value < 0 or int(value) != len(self.labels):
                    raise InvalidInput("ka.error.values", field=f"{field}.{r}.0")
                self.labels.append(str(int(value)))
                numbers = numbers[1:]
            count = numbers[0]
            if count != int(count) or count < 0:
                raise InvalidInput("sd.error.count", field=f"{field}.{r}.1")
            self.observed.append(int(count))
            out.append([None, count, *numbers[1:]])
        return out

    def _numeric_probs(self, k: int) -> list[Expr]:
        last = k - 1
        if self.law == "binomial":
            n, p = self.n_param, self.p_param
            if last > n:
                raise InvalidInput("ka.error.values", field=f"binomial.{last}.0")
            probs = [comb(n, x) * p**x * (1 - p) ** (n - x) for x in range(k)]
            self.tail = last < n
        else:
            probs = [exp(-self.lam) * self.lam**x / factorial(x) for x in range(k)]
            self.tail = True
        if self.tail:
            probs[-1] = 1 - sum(probs[:-1], Integer(0))
        return probs

    # ----- exact numbers -----
    @property
    def total(self) -> int:
        return sum(self.observed)

    @property
    def expected(self) -> list[Expr]:
        return [self.total * p for p in self.probs]

    def groups(self) -> tuple[list[list[int]], list[tuple[list[int], list[int]]]]:
        return kh.merge_runs(self.expected)

    def merged(self) -> tuple[list[int], list[Expr]]:
        groups, _ = self.groups()
        expected = self.expected
        return [sum(self.observed[i] for i in g) for g in groups], [sum((expected[i] for i in g), Integer(0)) for g in groups]

    @property
    def statistic(self) -> Expr:
        observed, expected = self.merged()
        return sum((kh.contribution(o, e) for o, e in zip(observed, expected, strict=True)), Integer(0))

    @property
    def df(self) -> int:
        return len(self.groups()[0]) - 1

    @property
    def law_null(self) -> ts.NullLaw:
        return ts.NullLaw("khi2", (self.df,))

    def label(self, i: int) -> str:
        """LaTeX of the name of class `i`: a typed label, a value, or the tail `≥ x`."""
        if self.law in ("uniform", "proportions"):
            return rf"\text{{{self.labels[i]}}}"
        return rf"\ge {i}" if self.tail and i == len(self.labels) - 1 else str(i)

    def group_label(self, group: list[int]) -> str:
        if len(group) == 1:
            return self.label(group[0])
        names = [self.label(i) for i in group]
        return " + ".join(names) if self.law in ("uniform", "proportions") else r"\{" + ", ".join(names) + r"\}"


def _echo(input: dict) -> dict:
    keys = ("law", "n", "p", "lambda", "alpha")
    return {**{k: str(input.get(k) or "") for k in keys}, **{law: input.get(law) or [] for law in LAWS}}


def _law_latex(problem: Problem, dec: Decimals) -> str:
    if problem.law == "binomial":
        return rf"\mathcal{{B}}({problem.n_param}\,;\,{dec.exact(problem.p_param)})"
    if problem.law == "poisson":
        return rf"\mathcal{{P}}({dec.exact(problem.lam)})"
    return ""


def _prob_derivation(problem: Problem, dec: Decimals, i: int) -> str:
    p = problem.probs[i]
    if problem.law == "uniform":
        return rf"p_{{{i + 1}}} = \frac{{1}}{{{len(problem.probs)}}} {dec.tail(p)}"
    if problem.tail and i == len(problem.probs) - 1:
        return rf"p = 1 - \left(p_0 + \dots + p_{{{i - 1}}}\right) {dec.tail(p)}"
    if problem.law == "binomial":
        n, q = problem.n_param, problem.p_param
        return rf"P(X = {i}) = \binom{{{n}}}{{{i}}} {dec.exact(q)}^{{{i}}} {dec.exact(1 - q)}^{{{n - i}}} {dec.tail(p)}"
    return rf"P(X = {i}) = e^{{-{dec.exact(problem.lam)}}} \frac{{{dec.exact(problem.lam)}^{{{i}}}}}{{{i}!}} {dec.tail(p)}"


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = Problem(input)
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input), options.get("locale", "fr"))
    k = len(problem.observed)
    trace.intro.append(paragraph("ka.intro", n=plain(problem.total), k=plain(k)))

    trace.phase("model", "ka.phase.model")
    step = trace.step("ka.hypotheses", "model")
    step.title = text("ka.step.hypotheses")
    step.concept("test-d-adequation", "hypothese-nulle", "hypothese-alternative")
    law = _law_latex(problem, dec)
    step.add(paragraph(f"ka.hyp.{problem.law}", law=tex(law)) if law else paragraph(f"ka.hyp.{problem.law}"))
    step.add(math(r"\begin{cases} H_0 : P(X = x_i) = p_i \ \forall i \\ H_1 : \exists i,\ P(X = x_i) \ne p_i \end{cases}"))
    step.add(callout("remark", "ka.hyp.never"))
    if problem.law == "poisson" or problem.law == "binomial" and problem.tail:
        step.add(callout("remark", "ka.hyp.tail"))

    trace.phase("counts", "ka.phase.counts")
    step = trace.step("ka.expected", "counts")
    expected_step = step
    step.title = text("ka.step.expected")
    step.concept("effectif-theorique", LAW_CONCEPT[problem.law])
    step.add(paragraph("ka.expected.intro", total=plain(problem.total)), math(r"E_i = n\, p_i"))
    rows, p_ids, e_ids = [], [], []
    for i, (o, p, e) in enumerate(zip(problem.observed, problem.probs, problem.expected, strict=True)):
        if problem.law == "proportions":
            p_id = dec.value(trace, p, "ka_prob", style="exact")
        else:
            p_id = dec.value(step, p, "ka_prob", _prob_derivation(problem, dec, i))
        e_id = dec.value(step, e, "ka_expected", rf"E_{{{i + 1}}} = {problem.total} \times {trace.ref(p_id)} {dec.tail(e)}", concepts=("effectif-theorique",))
        p_ids.append(p_id)
        e_ids.append(e_id)
        rows.append([cell(problem.label(i)), cell(str(o)), cell(trace.ref(p_id)), cell(trace.ref(e_id))])
    rows.append([cell(r"\text{Total}"), cell(str(problem.total)), cell("1"), cell(trace.ref(dec.value(step, problem.total, "ka_expected", rf"\sum E_i = {problem.total}", style="exact")))])
    step.add(table([cell("x_i"), cell("n_i"), cell("p_i"), cell("E_i = n p_i")], rows, [{"row": len(rows) - 1, "role": "result"}]))
    step.add(bars("ka.chart.observed", list(enumerate(problem.observed)), labels=[_plain_label(problem, i) for i in range(k)], x_key="ka.axis.class", y_key="ka.axis.count"))
    step.add(bars("ka.chart.expected", [(i, float(e.evalf(15))) for i, e in enumerate(problem.expected)], labels=[_plain_label(problem, i) for i in range(k)],
                  x_key="ka.axis.class", y_key="ka.axis.count"))

    groups, merges = problem.groups()
    observed, expected = problem.merged()
    step = trace.step("ka.condition", "counts")
    step.title = text("ka.step.condition")
    step.concept("effectif-theorique")
    step.add(paragraph("ka.condition.intro"))
    if not merges:
        step.add(paragraph("ka.condition.ok"))
    else:
        low = [i for i, e in enumerate(problem.expected) if kh.below(e)]
        step.add(paragraph("ka.condition.low", count=plain(len(low))))
        for first, second in merges:
            step.add(math(rf"{problem.group_label(first)} \quad + \quad {problem.group_label(second)}"))
        merged_rows, merged_e_ids = [], []
        for g, (group, o, e) in enumerate(zip(groups, observed, expected, strict=True)):
            if len(group) == 1:
                e_id = e_ids[group[0]]
            else:
                parts = " + ".join(trace.ref(e_ids[i]) for i in group)
                e_id = dec.value(step, e, "ka_expected", rf"{parts} {dec.tail(e)}", concepts=("effectif-theorique",))
            merged_e_ids.append(e_id)
            merged_rows.append([cell(problem.group_label(group)), cell(str(o)), cell(trace.ref(e_id))])
        step.add(paragraph("ka.condition.merged", k=plain(len(groups))), table([cell("x_i"), cell("n_i"), cell("E_i")], merged_rows))
        if len(groups) == 2 and any(kh.below(e) for e in expected):
            step.add(callout("warning", "ka.condition.stuck"))
        e_ids = merged_e_ids
    small_left = any(kh.below(e) for e in expected)

    trace.phase("statistic", "ka.phase.statistic")
    step = trace.step("ka.statistic", "statistic")
    step.title = text("ka.step.statistic")
    step.concept("statistique-du-khi2", "statistique-de-test")
    step.add(paragraph("ka.statistic.intro"), math(r"\chi^2 = \sum_{i=1}^{k} \frac{(n_i - E_i)^2}{E_i}"))
    rows, term_ids = [], []
    for group, o, e, e_id in zip(groups, observed, expected, e_ids, strict=True):
        term = kh.contribution(o, e)
        t_id = dec.value(step, term, "ka_term", rf"\frac{{({o} - {trace.ref(e_id)})^2}}{{{trace.ref(e_id)}}} {dec.tail(term)}")
        term_ids.append(t_id)
        rows.append([cell(problem.group_label(group)), cell(str(o)), cell(trace.ref(e_id)), cell(trace.ref(t_id))])
    chi2 = problem.statistic
    sum_text = " + ".join(trace.ref(t) for t in term_ids)
    chi_id = dec.value(step, chi2, "ts_statistic", rf"\chi^2_{{obs}} = {sum_text} {dec.tail(chi2)}", concepts=("statistique-du-khi2",))
    rows.append([cell(r"\text{Total}"), cell(str(problem.total)), cell(""), cell(trace.ref(chi_id))])
    step.add(table([cell("x_i"), cell("n_i"), cell("E_i"), cell(r"\frac{(n_i - E_i)^2}{E_i}")], rows, [{"row": len(rows) - 1, "role": "result"}]))
    step.add(paragraph("ka.statistic.value"), math(rf"\chi^2_{{obs}} {dec.shown(trace, chi_id)}", [chi_id]))
    stat_step = step

    step = trace.step("ka.df", "statistic")
    step.title = text("ka.step.df")
    step.concept("degres-de-liberte", "loi-khi2")
    df = problem.df
    df_id = dec.value(step, Integer(df), "ka_df", rf"k - 1 = {len(groups)} - 1 = {df}", style="exact", concepts=("degres-de-liberte",))
    step.add(paragraph("ka.df.intro", k=plain(len(groups))), math(rf"\nu = k - 1 = {len(groups)} - 1 {dec.shown(trace, df_id)}", [df_id]),
             paragraph("ka.df.law", law=tex(problem.law_null.law_latex)), callout("remark", "ka.df.estimated"))
    df_step = step

    decision = ts.explain_decision(trace, dec, problem.law_null, chi2, chi_id, problem.alpha, "gt", statistic_name=r"\chi^2")
    claim = f"ka.claim.{problem.law}.{'reject' if decision.reject else 'keep'}"
    trace.conclusion = [ts.conclusion_lead(decision), result(claim, "rejected" if decision.reject else "result")]
    if small_left:
        trace.conclusion.append(callout("warning", "ka.condition.stuck.conclusion"))
    trace.summary = {
        "n": problem.total, "classes": len(groups), "merged": bool(merges), "df": df, "statistic": _plain(chi2),
        "critical": [_plain(c) for c in decision.criticals], "pvalue": _plain(decision.p_value), "reject": decision.reject,
    }
    trace.questions = [
        {"id": "expected", "kind": "ka.expected", "stepId": expected_step.id, "answerType": "number", "prompt": text("ka.q.expected"), "decomposes": False},
        {"id": "chi2", "kind": "ka.chi2", "stepId": stat_step.id, "answerType": "number", "prompt": text("ka.q.chi2"), "decomposes": False},
        {"id": "df", "kind": "ka.df", "stepId": df_step.id, "answerType": "number", "prompt": text("ka.q.df"), "decomposes": False},
        *[q for q in ts.decision_questions(decision) if q["id"] == "decision"],
    ]
    return trace.to_dict()


def _plain_label(problem: Problem, i: int) -> str:
    if problem.law in ("uniform", "proportions"):
        return problem.labels[i]
    return f"≥ {i}" if problem.tail and i == len(problem.labels) - 1 else str(i)


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = Problem(context)
    name = kind.split(".", 1)[1]
    observed, expected = problem.merged()
    chi2 = problem.statistic
    if name == "expected":
        first = expected[0]
        traps = [(Rational(problem.total, len(problem.observed)), "ka.check.expected.uniform")] if problem.law != "uniform" and observed else []
        return kh.check_expected(answer, first, note="ka.check.expected", traps=[*traps, (Rational(observed[0]), "ka.check.expected.observed")])
    if name == "chi2":
        return kh.check_chi2(answer, chi2, [Rational(o) for o in observed], expected, note="ka.check.chi2")
    if name == "df":
        return kh.check_df(answer, problem.df, lambda: len(observed), note="ka.check.df", trap_note="ka.check.df.k")
    if name == "pvalue":
        return ts.check_pvalue(answer, problem.law_null, chi2, "gt")
    if name == "critical":
        return ts.check_critical(answer, problem.law_null, problem.alpha, "gt")
    if name == "decision":
        law = problem.law_null
        return ts.check_decision(answer, law.rejects(chi2, law.critical(problem.alpha, "gt"), "gt"))
    raise InvalidInput("ka.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 104729 + level)
    alpha = "0,05"
    if level == 1:
        k = rng.choice([4, 5, 6])
        total = rng.choice([60, 90, 120])
        weights = [rng.randint(3, 9) for _ in range(k)]
        counts = [max(1, round(total * w / sum(weights))) for w in weights]
        return {"law": "uniform", "alpha": alpha, "uniform": [[f"C{i + 1}", str(c)] for i, c in enumerate(counts)]}
    if level == 2:
        shares = rng.choice([[0.5, 0.3, 0.2], [0.4, 0.3, 0.2, 0.1], [0.25, 0.25, 0.5]])
        total = rng.choice([80, 120, 200])
        counts = [max(1, round(total * s + rng.randint(-6, 6))) for s in shares]
        return {"law": "proportions", "alpha": alpha,
                "proportions": [[f"M{i + 1}", str(c), str(s).replace(".", ",")] for i, (c, s) in enumerate(zip(counts, shares, strict=True))]}
    lam = rng.choice([1, 2, 3])
    total = rng.choice([100, 150, 200])
    from math import exp as _exp
    counts = []
    for x in range(6):
        e = total * _exp(-lam) * lam**x / factorial(x)
        counts.append(max(0, round(e + rng.randint(-3, 3))))
    return {"law": "poisson", "alpha": alpha, "lambda": str(lam), "poisson": [[str(x), str(c)] for x, c in enumerate(counts)]}
