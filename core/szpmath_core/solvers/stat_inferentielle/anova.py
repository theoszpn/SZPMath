"""Analyse de la variance à un facteur (SPEC §12.5): do `k` groups share the same mean?

The course's déroulement: means, `SCE inter`, `SCE intra`, `SCE totale`, the ANOVA table, `F = CM inter / CM intra`
under the Fisher law `F(k − 1 ; n − k)`, then the shared decision of `methods/tests.py` (right tail). Groups are typed
as series or given as a summary `n_j`, `x̄_j`, `V_j` (variance of divisor `n_j`). The solver returns data only.
"""

from __future__ import annotations

import random

from sympy import Expr, Integer, Rational

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import serie as series
from ...methods import tests as ts
from ...methods.decimales import Decimals
from ...methods.kept import plain as _plain
from ...parsing import parse_number
from ...trace.figures import cell, table, words
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text

PAGE = "anova"
MODES = ("series", "summary")
MAX_GROUPS = 6
MAX_VALUES = 40
MAX_N = 10**7


class Group:
    def __init__(self, n: int, mean: Rational, variance: Rational, values: list[Rational] | None = None):
        self.n, self.mean, self.variance, self.values = n, mean, variance, values

    @property
    def sce(self) -> Rational:
        """Sum of squared deviations inside the group: `n_j V_j`."""
        return self.n * self.variance


class Problem:
    def __init__(self, input: dict):
        self.mode = str(input.get("mode") or "series")
        if self.mode not in MODES:
            raise InvalidInput("an.error.mode", field="mode")
        self.alpha = ts.parse_alpha(input.get("alpha"))
        self.groups: list[Group] = []
        self.names: list[int] = []  # the column or row index of each group, for the headings
        if self.mode == "series":
            self._read_series(input.get("table"))
        else:
            self._read_summary(input.get("summary"))
        if len(self.groups) < 2:
            raise InvalidInput("an.error.groups", field="table" if self.mode == "series" else "summary")
        if self.n - self.k < 1:
            raise InvalidInput("an.error.size", field="table" if self.mode == "series" else "summary")
        if self.sce_intra == 0:
            raise InvalidInput("an.error.zero_within", field="table" if self.mode == "series" else "summary")

    def _read_series(self, data: object) -> None:
        if not isinstance(data, list) or not all(isinstance(row, list) for row in data):
            raise InvalidInput("table.error.shape", field="table")
        grid = [[str(c if c is not None else "").strip() for c in row] for row in data]
        width = max((len(row) for row in grid), default=0)
        if width > MAX_GROUPS:
            raise InvalidInput("an.error.big", field="table")
        columns: list[list[Rational]] = [[] for _ in range(width)]
        for r, row in enumerate(grid):
            for c, raw in enumerate(row):
                if raw:
                    columns[c].append(parse_number(raw, field=f"table.{r}.{c}"))
        for c, values in enumerate(columns):
            if not values:
                continue
            if len(values) < 2:
                raise InvalidInput("an.error.group_size", field=f"table.0.{c}")
            if len(values) > MAX_VALUES:
                raise InvalidInput("an.error.big", field="table")
            n = len(values)
            mean = sum(values, Integer(0)) / n
            variance = sum(((v - mean) ** 2 for v in values), Integer(0)) / n
            self.groups.append(Group(n, mean, variance, values))
            self.names.append(c)

    def _read_summary(self, data: object) -> None:
        if not isinstance(data, list) or not all(isinstance(row, list) for row in data):
            raise InvalidInput("table.error.shape", field="summary")
        for r, row in enumerate(data):
            cells = [str(c if c is not None else "").strip() for c in row]
            if not any(cells):
                continue
            if len(cells) != 3:
                raise InvalidInput("table.error.shape", field="summary")
            for c, raw in enumerate(cells):
                if not raw:
                    raise InvalidInput("table.error.empty_cell", field=f"summary.{r}.{c}")
            n = parse_number(cells[0], field=f"summary.{r}.0")
            if n != int(n) or n < 2 or n > MAX_N:
                raise InvalidInput("an.error.group_size", field=f"summary.{r}.0")
            mean = parse_number(cells[1], field=f"summary.{r}.1")
            variance = parse_number(cells[2], field=f"summary.{r}.2")
            if variance < 0:
                raise InvalidInput("an.error.variance", field=f"summary.{r}.2")
            if len(self.groups) >= MAX_GROUPS:
                raise InvalidInput("an.error.big", field="summary")
            self.groups.append(Group(int(n), mean, variance))
            self.names.append(len(self.groups) - 1)

    # ----- exact numbers -----
    @property
    def k(self) -> int:
        return len(self.groups)

    @property
    def n(self) -> int:
        return sum(g.n for g in self.groups)

    @property
    def grand_mean(self) -> Rational:
        return sum((g.n * g.mean for g in self.groups), Integer(0)) / self.n

    @property
    def sce_inter(self) -> Rational:
        m = self.grand_mean
        return sum((g.n * (g.mean - m) ** 2 for g in self.groups), Integer(0))

    @property
    def sce_intra(self) -> Rational:
        return sum((g.sce for g in self.groups), Integer(0))

    @property
    def sce_total(self) -> Rational:
        if self.mode == "series":
            m = self.grand_mean
            return sum((sum(((v - m) ** 2 for v in g.values or []), Integer(0)) for g in self.groups), Integer(0))
        return self.sce_inter + self.sce_intra

    @property
    def cm_inter(self) -> Rational:
        return self.sce_inter / (self.k - 1)

    @property
    def cm_intra(self) -> Rational:
        return self.sce_intra / (self.n - self.k)

    @property
    def statistic(self) -> Expr:
        return self.cm_inter / self.cm_intra

    @property
    def r2(self) -> Rational:
        return self.sce_inter / self.sce_total

    @property
    def law(self) -> ts.NullLaw:
        return ts.NullLaw("fisher", (self.k - 1, self.n - self.k))


def _echo(input: dict) -> dict:
    return {"mode": str(input.get("mode") or "series"), "alpha": str(input.get("alpha") or ""), "table": input.get("table") or [], "summary": input.get("summary") or []}


def _deviations(values: list[Rational], center: Rational, dec: Decimals, limit: int = 8) -> str:
    shown = [rf"({dec.exact(v)} - {dec.exact(center)})^2" for v in values[:limit]]
    return " + ".join(shown) + (r" + \cdots" if len(values) > limit else "")


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = Problem(input)
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input), options.get("locale", "fr"))
    k, n = problem.k, problem.n
    groups = problem.groups
    if problem.mode == "series":  # the statement of a practice exercise: the observations, one column per group
        height = max(g.n for g in groups)
        rows = [[cell(dec.exact(g.values[i]) if i < g.n else "") for g in groups] for i in range(height)]
        trace.intro.extend([paragraph("an.givens.series"), table([cell(rf"G_{{{problem.names[j] + 1}}}") for j in range(k)], rows)])
    else:
        rows = [[cell(f"G_{{{problem.names[j] + 1}}}"), cell(str(g.n)), cell(dec.exact(g.mean)), cell(dec.exact(g.variance))] for j, g in enumerate(groups)]
        trace.intro.extend([paragraph("an.givens.summary"), table([cell(""), cell("n_j"), cell(r"\bar x_j"), cell("V_j")], rows)])

    trace.phase("model", "an.phase.model")
    step = trace.step("an.model", "model")
    step.title = text("an.step.model")
    step.concept("analyse-de-la-variance", "hypothese-nulle", "hypothese-alternative")
    step.add(paragraph("an.model.intro", k=plain(k), n=plain(n)))
    means = ", ".join(f"m_{{{i + 1}}}" for i in range(k)) if k <= 4 else r"m_1, \ldots, m_k"
    equal = " = ".join(f"m_{{{i + 1}}}" for i in range(k)) if k <= 4 else r"m_1 = \cdots = m_k"
    step.add(math(rf"\begin{{cases}} H_0 : {equal} \\ H_1 : \exists\, i \ne j,\ m_i \ne m_j \end{{cases}}"))
    step.add(paragraph("an.model.means", means=tex(means)), callout("remark", "an.model.never"))
    step.add(callout("remark", "an.conditions"))
    if problem.mode == "summary":
        step.add(callout("remark", "an.summary.note"))

    trace.phase("sums", "an.phase.sums")
    step = trace.step("an.means", "sums")
    step.title = text("an.step.means")
    step.concept("moyenne-empirique")
    mean_ids, n_cells = [], []
    for j, g in enumerate(groups):
        derivation = rf"\bar x_{{{j + 1}}} = \frac{{1}}{{{g.n}}} \left( {' + '.join(dec.exact(v) for v in (g.values or [])[:8])}{r' + \cdots' if len(g.values or []) > 8 else ''} \right) {dec.tail(g.mean)}" if g.values else None
        mean_ids.append(dec.value(step, g.mean, "an_mean", derivation, concepts=("moyenne-empirique",)))
        n_cells.append(g.n)
    grand = problem.grand_mean
    grand_id = dec.value(step, grand, "an_mean", rf"\bar x = \frac{{{' + '.join(rf'{g.n} \times {trace.ref(mean_ids[j])}' for j, g in enumerate(groups))}}}{{{n}}} {dec.tail(grand)}", concepts=("moyenne-empirique",))
    head = [words("an.tab.group"), cell(r"n_j"), cell(r"\bar x_j")]
    rows = [[cell(f"G_{{{j + 1}}}"), cell(str(g.n)), cell(trace.ref(mean_ids[j]))] for j, g in enumerate(groups)]
    rows.append([words("an.tab.all"), cell(str(n)), cell(trace.ref(grand_id))])
    step.add(paragraph("an.means.intro"), table(head, rows, [{"row": len(rows) - 1, "role": "result"}]), math(rf"\bar x {dec.shown(trace, grand_id)}", [grand_id]))

    step = trace.step("an.inter", "sums")
    inter_step = step
    step.title = text("an.step.inter")
    step.concept("somme-des-carres-inter", "variabilite-expliquee")
    step.add(paragraph("an.inter.intro"), math(r"\mathrm{SCE}_{\mathrm{inter}} = \sum_{j=1}^{k} n_j \, (\bar x_j - \bar x)^2"))
    terms = " + ".join(rf"{g.n} \, ({trace.ref(mean_ids[j])} - {trace.ref(grand_id)})^2" for j, g in enumerate(groups))
    inter = problem.sce_inter
    inter_id = dec.value(step, inter, "an_sce", rf"\mathrm{{SCE}}_{{\mathrm{{inter}}}} = {terms} {dec.tail(inter)}", concepts=("somme-des-carres-inter",))
    step.add(math(rf"\mathrm{{SCE}}_{{\mathrm{{inter}}}} {dec.shown(trace, inter_id)}", [inter_id]))

    step = trace.step("an.intra", "sums")
    intra_step = step
    step.title = text("an.step.intra")
    step.concept("somme-des-carres-intra", "variabilite-residuelle")
    step.add(paragraph("an.intra.intro"), math(r"\mathrm{SCE}_{\mathrm{intra}} = \sum_{j=1}^{k} \sum_{i=1}^{n_j} (x_{ij} - \bar x_j)^2 = \sum_{j=1}^{k} n_j V_j"))
    group_ids = []
    for j, g in enumerate(groups):
        if g.values:
            derivation = rf"{_deviations(g.values, g.mean, dec)} {dec.tail(g.sce)}"
        else:
            derivation = rf"{g.n} \times {dec.exact(g.variance)} {dec.tail(g.sce)}"
        group_ids.append(dec.value(step, g.sce, "an_sce", rf"\mathrm{{SCE}}_{{{j + 1}}} = {derivation}", concepts=("somme-des-carres-intra",)))
    intra = problem.sce_intra
    intra_id = dec.value(step, intra, "an_sce", rf"\mathrm{{SCE}}_{{\mathrm{{intra}}}} = {' + '.join(trace.ref(i) for i in group_ids)} {dec.tail(intra)}", concepts=("somme-des-carres-intra",))
    step.add(paragraph("an.intra.groups"), *[math(rf"\mathrm{{SCE}}_{{{j + 1}}} {dec.shown(trace, gid)}", [gid]) for j, gid in enumerate(group_ids)])
    step.add(math(rf"\mathrm{{SCE}}_{{\mathrm{{intra}}}} {dec.shown(trace, intra_id)}", [intra_id]))

    step = trace.step("an.total", "sums")
    step.title = text("an.step.total")
    step.concept("somme-des-carres-totale")
    total = problem.sce_total
    if problem.mode == "series":
        step.add(paragraph("an.total.intro"), math(r"\mathrm{SCE}_{\mathrm{tot}} = \sum_{j,i} (x_{ij} - \bar x)^2"))
        total_id = dec.value(step, total, "an_sce", rf"\mathrm{{SCE}}_{{\mathrm{{tot}}}} = \sum_{{j,i}} (x_{{ij}} - {trace.ref(grand_id)})^2 {dec.tail(total)}", concepts=("somme-des-carres-totale",))
        step.add(math(rf"\mathrm{{SCE}}_{{\mathrm{{tot}}}} {dec.shown(trace, total_id)}", [total_id]), paragraph("an.total.check"),
                 math(rf"\mathrm{{SCE}}_{{\mathrm{{inter}}}} + \mathrm{{SCE}}_{{\mathrm{{intra}}}} = {trace.ref(inter_id)} + {trace.ref(intra_id)} {dec.tail(inter + intra)}", [inter_id, intra_id]))
    else:
        step.add(paragraph("an.total.summary"), math(r"\mathrm{SCE}_{\mathrm{tot}} = \mathrm{SCE}_{\mathrm{inter}} + \mathrm{SCE}_{\mathrm{intra}}"))
        total_id = dec.value(step, total, "an_sce", rf"\mathrm{{SCE}}_{{\mathrm{{tot}}}} = {trace.ref(inter_id)} + {trace.ref(intra_id)} {dec.tail(total)}", concepts=("somme-des-carres-totale",))
        step.add(math(rf"\mathrm{{SCE}}_{{\mathrm{{tot}}}} {dec.shown(trace, total_id)}", [total_id]))

    trace.phase("statistic", "an.phase.statistic")
    step = trace.step("an.table", "statistic")
    table_step = step
    step.title = text("an.step.table")
    step.concept("table-anova", "degres-de-liberte", "carre-moyen")
    df_inter, df_intra = k - 1, n - k
    step.add(paragraph("an.table.intro", k=plain(k), n=plain(n)))
    d1_id = dec.value(step, Integer(df_inter), "an_df", rf"k - 1 = {k} - 1 = {df_inter}", style="exact", concepts=("degres-de-liberte",))
    d2_id = dec.value(step, Integer(df_intra), "an_df", rf"n - k = {n} - {k} = {df_intra}", style="exact", concepts=("degres-de-liberte",))
    cm1, cm2 = problem.cm_inter, problem.cm_intra
    cm1_id = dec.value(step, cm1, "an_cm", rf"\mathrm{{CM}}_{{\mathrm{{inter}}}} = \frac{{{trace.ref(inter_id)}}}{{{trace.ref(d1_id)}}} {dec.tail(cm1)}", concepts=("carre-moyen",))
    cm2_id = dec.value(step, cm2, "an_cm", rf"\mathrm{{CM}}_{{\mathrm{{intra}}}} = \frac{{{trace.ref(intra_id)}}}{{{trace.ref(d2_id)}}} {dec.tail(cm2)}", concepts=("carre-moyen",))
    head = [words("an.tab.source"), cell(r"\mathrm{SCE}"), cell(r"\mathrm{ddl}"), words("an.tab.cm"), cell("F")]
    stat = problem.statistic
    stat_id = dec.value(step, stat, "ts_statistic", rf"f_{{\mathrm{{obs}}}} = \frac{{{trace.ref(cm1_id)}}}{{{trace.ref(cm2_id)}}} {dec.tail(stat)}", concepts=("statistique-de-test",))
    rows = [
        [words("an.tab.inter"), cell(trace.ref(inter_id)), cell(trace.ref(d1_id)), cell(trace.ref(cm1_id)), cell(trace.ref(stat_id))],
        [words("an.tab.intra"), cell(trace.ref(intra_id)), cell(trace.ref(d2_id)), cell(trace.ref(cm2_id)), cell(r"\;")],
        [words("an.tab.total"), cell(trace.ref(total_id)), cell(str(n - 1)), cell(r"\;"), cell(r"\;")],
    ]
    step.add(table(head, rows, [{"row": 0, "role": "result"}]))

    step = trace.step("an.f", "statistic")
    step.title = text("an.step.f")
    step.concept("statistique-de-test", "loi-fisher")
    step.add(paragraph("an.f.intro", law=tex(problem.law.law_latex)), math(r"F = \frac{\mathrm{CM}_{\mathrm{inter}}}{\mathrm{CM}_{\mathrm{intra}}} \sim \mathcal{F}(k - 1\,;\, n - k)"),
             math(rf"f_{{\mathrm{{obs}}}} {dec.shown(trace, stat_id)}", [stat_id]))
    r2 = problem.r2
    r2_id = dec.value(step, r2, "an_r2", rf"R^2 = \frac{{{trace.ref(inter_id)}}}{{{trace.ref(total_id)}}} {dec.tail(r2)}", concepts=("coefficient-de-determination",))
    step.add(paragraph("an.f.r2"), math(rf"R^2 {dec.shown(trace, r2_id)}", [r2_id]), callout("remark", "an.f.r2.note"))

    decision = ts.explain_decision(trace, dec, problem.law, stat, stat_id, problem.alpha, "gt", statistic_name="f")
    trace.conclusion = [ts.conclusion_lead(decision), result(f"an.claim.{'reject' if decision.reject else 'keep'}", "rejected" if decision.reject else "result")]
    trace.conclusion.append(callout("remark", "an.posthoc" if decision.reject else "an.keep.note"))
    trace.summary = {
        "k": k, "n": n, "sce_inter": _plain(inter), "sce_intra": _plain(intra), "sce_total": _plain(total), "df": [df_inter, df_intra],
        "statistic": _plain(stat), "r2": _plain(r2), "critical": [_plain(c) for c in decision.criticals], "pvalue": _plain(decision.p_value), "reject": decision.reject,
    }
    trace.questions = [
        {"id": "inter", "kind": "an.inter", "stepId": inter_step.id, "answerType": "number", "prompt": text("an.q.inter"), "decomposes": False},
        {"id": "intra", "kind": "an.intra", "stepId": intra_step.id, "answerType": "number", "prompt": text("an.q.intra"), "decomposes": False},
        {"id": "fstat", "kind": "an.fstat", "stepId": table_step.id, "answerType": "number", "prompt": text("an.q.fstat"), "decomposes": False},
        *[q for q in ts.decision_questions(decision) if q["id"] == "decision"],
    ]
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = Problem(context)
    name = kind.split(".", 1)[1]
    if name == "inter":
        return series.check_number(answer, problem.sce_inter, note="an.check.inter", traps=[(problem.sce_intra, "an.check.swapped"), (problem.cm_inter, "an.check.mean_square")])
    if name == "intra":
        return series.check_number(answer, problem.sce_intra, note="an.check.intra", traps=[(problem.sce_inter, "an.check.swapped"), (problem.cm_intra, "an.check.mean_square")])
    if name == "fstat":
        traps = [(1 / problem.statistic, "an.check.inverse"), (problem.sce_inter / problem.sce_intra, "an.check.no_dof")]
        return series.check_number(answer, problem.statistic, note="an.check.fstat", traps=traps)
    if name == "pvalue":
        return ts.check_pvalue(answer, problem.law, problem.statistic, "gt")
    if name == "critical":
        return ts.check_critical(answer, problem.law, problem.alpha, "gt")
    if name == "decision":
        law = problem.law
        return ts.check_decision(answer, law.rejects(problem.statistic, law.critical(problem.alpha, "gt"), "gt"))
    raise InvalidInput("an.check.unknown", field="kind")


def _french(value: float) -> str:
    return str(round(value, 1)).replace(".", ",")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 32452843 + level)
    k = {1: 3, 2: 3, 3: 4}.get(level, 3)
    sizes = [rng.randint(4, 5) if level == 1 else rng.randint(4, 7) for _ in range(k)]
    base = rng.choice([10, 20, 50])
    shifts = [rng.choice([-3, -2, 0, 1, 2, 4]) if level > 1 else [0, 2, 5][j] for j in range(k)]
    columns = [[_french(base + shifts[j] + rng.choice([-2, -1.5, -1, -0.5, 0, 0.5, 1, 1.5, 2])) for _ in range(sizes[j])] for j in range(k)]
    rows = max(sizes)
    table = [[columns[j][i] if i < sizes[j] else "" for j in range(k)] for i in range(rows)]
    return {"mode": "series", "alpha": "0,05", "table": table, "summary": []}
