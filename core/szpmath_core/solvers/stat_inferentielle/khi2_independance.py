"""Test d'indépendance du khi-deux (SPEC §12.5): are two variables independent, from a contingency table?

Margins, expected counts `n_i· n_·j / n`, the condition « at least 5 » with merging of rows and columns, the
distance `χ² = Σ (O − E)² / E`, `(k − 1)(l − 1)` degrees of freedom, the shared decision of `methods/tests.py` and the
V de Cramer. A switch changes only the wording to the test d'homogénéité. The solver returns data only.
"""

from __future__ import annotations

import random

from sympy import Expr, Integer, Rational, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import khi2 as kh
from ...methods import tests as ts
from ...methods.decimales import Decimals
from ...methods.kept import plain as _plain
from ...parsing import parse_number
from ...trace.figures import cell, table
from ...trace.model import Trace, callout, math, paragraph, plain, result, text

PAGE = "khi2-independance"
KINDS = ("independence", "homogeneity")
MAX_ROWS = 8
MAX_COLS = 6
MAX_TOTAL = 1_000_000


class Problem:
    def __init__(self, input: dict):
        self.kind = str(input.get("kind") or "independence")
        if self.kind not in KINDS:
            raise InvalidInput("ki.error.kind", field="kind")
        self.alpha = ts.parse_alpha(input.get("alpha"))
        self.row_labels: list[str] = []
        self.col_labels: list[str] = []
        self.observed: list[list[int]] = []
        self._read(input.get("table"))
        self.row_groups, self.col_groups, self.merges = kh.merge_grid(self.observed)

    @staticmethod
    def _label(raw: str, field: str) -> str:
        if len(raw) > 24 or any(ch in raw for ch in "\\{}$[]|<>"):
            raise InvalidInput("sd.error.label", field=field)
        return raw

    def _read(self, data: object) -> None:
        if data is None:  # nothing typed yet
            data = []
        if not isinstance(data, list) or not all(isinstance(row, list) for row in data):
            raise InvalidInput("table.error.shape", field="table")
        grid = [[str(c if c is not None else "").strip() for c in row] for row in data]
        width = max((len(row) for row in grid), default=0)
        grid = [row + [""] * (width - len(row)) for row in grid]
        rows = [r for r, row in enumerate(grid) if any(row)]
        cols = [c for c in range(width) if any(grid[r][c] for r in range(len(grid)))]
        if len(rows) < 3 or len(cols) < 3:
            raise InvalidInput("ki.error.size", field="table")
        if len(rows) - 1 > MAX_ROWS or len(cols) - 1 > MAX_COLS:
            raise InvalidInput("ki.error.big", field="table")
        head, body = rows[0], rows[1:]
        first = cols[0]
        for c in cols[1:]:
            self.col_labels.append(self._label(self._need(grid, head, c, "table"), f"table.{head}.{c}"))
        for r in body:
            self.row_labels.append(self._label(self._need(grid, r, first, "table"), f"table.{r}.{first}"))
            counts = []
            for c in cols[1:]:
                value = parse_number(self._need(grid, r, c, "table"), field=f"table.{r}.{c}")
                if value != int(value) or value < 0:
                    raise InvalidInput("kh.error.count", field=f"table.{r}.{c}")
                counts.append(int(value))
            self.observed.append(counts)
        for labels in (self.row_labels, self.col_labels):
            if len(set(labels)) != len(labels):
                raise InvalidInput("ki.error.duplicate", field="table")
        total = sum(map(sum, self.observed))
        if total < 2 or total > MAX_TOTAL:
            raise InvalidInput("ki.error.total", field="table")
        if any(sum(row) == 0 for row in self.observed) or any(sum(col) == 0 for col in zip(*self.observed, strict=True)):
            raise InvalidInput("ki.error.empty_margin", field="table")

    @staticmethod
    def _need(grid: list[list[str]], r: int, c: int, field: str) -> str:
        value = grid[r][c]
        if not value:
            raise InvalidInput("table.error.empty_cell", field=f"{field}.{r}.{c}")
        return value

    # ----- exact numbers -----
    @property
    def total(self) -> int:
        return sum(map(sum, self.observed))

    def merged(self) -> list[list[int]]:
        return [[sum(self.observed[i][j] for i in rg for j in cg) for cg in self.col_groups] for rg in self.row_groups]

    @staticmethod
    def margins(grid: list[list[int]]) -> tuple[list[int], list[int]]:
        return [sum(row) for row in grid], [sum(col) for col in zip(*grid, strict=True)]

    def expected(self, grid: list[list[int]] | None = None) -> list[list[Rational]]:
        grid = grid or self.merged()
        rows, cols = self.margins(grid)
        return [[Rational(r * c, self.total) for c in cols] for r in rows]

    @property
    def statistic(self) -> Expr:
        grid = self.merged()
        expected = self.expected(grid)
        return sum((kh.contribution(o, e) for orow, erow in zip(grid, expected, strict=True) for o, e in zip(orow, erow, strict=True)), Integer(0))

    @property
    def df(self) -> int:
        return (len(self.row_groups) - 1) * (len(self.col_groups) - 1)

    @property
    def law(self) -> ts.NullLaw:
        return ts.NullLaw("khi2", (self.df,))

    def cramer(self) -> Expr:
        smaller = min(len(self.row_groups), len(self.col_groups))
        return sqrt(self.statistic / (self.total * (smaller - 1)))

    def row_name(self, group: list[int]) -> str:
        return " + ".join(rf"\text{{{self.row_labels[i]}}}" for i in group)

    def row_plain(self, group: list[int]) -> str:
        return " + ".join(self.row_labels[i] for i in group)

    def col_plain(self, group: list[int]) -> str:
        return " + ".join(self.col_labels[j] for j in group)

    def col_name(self, group: list[int]) -> str:
        return " + ".join(rf"\text{{{self.col_labels[j]}}}" for j in group)


def _echo(input: dict) -> dict:
    return {"kind": str(input.get("kind") or "independence"), "alpha": str(input.get("alpha") or ""), "table": input.get("table") or []}


def _contingency(trace: Trace, problem: Problem, dec: Decimals, step, grid: list[list[int]], rows: list[str], cols: list[str]) -> tuple[list[str], list[str], str]:
    """The table of counts with its margins; margins are values of the trace. Returns the ids of the row and column margins and the total."""
    r_margin, c_margin = problem.margins(grid)
    r_ids = [dec.value(step, m, "ki_margin", rf"n_{{{i + 1}\cdot}} = {' + '.join(map(str, row))} = {m}", style="exact") for i, (row, m) in enumerate(zip(grid, r_margin, strict=True))]
    c_ids = [dec.value(step, m, "ki_margin", rf"n_{{\cdot {j + 1}}} = {' + '.join(str(row[j]) for row in grid)} = {m}", style="exact") for j, m in enumerate(c_margin)]
    t_id = dec.value(step, problem.total, "ki_margin", rf"n = {' + '.join(map(str, r_margin))} = {problem.total}", style="exact")
    head = [cell(r"\;"), *[cell(name) for name in cols], cell(r"n_{i\cdot}")]
    body = [[cell(name), *[cell(str(v)) for v in row], cell(trace.ref(r_ids[i]))] for i, (name, row) in enumerate(zip(rows, grid, strict=True))]
    body.append([cell(r"n_{\cdot j}"), *[cell(trace.ref(c)) for c in c_ids], cell(trace.ref(t_id))])
    step.add(table(head, body, [{"row": len(body) - 1, "role": "result"}]))
    return r_ids, c_ids, t_id


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = Problem(input)
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input), options.get("locale", "fr"))
    kind = problem.kind
    r, c = len(problem.observed), len(problem.observed[0])
    trace.intro.append(paragraph("ki.intro", n=plain(problem.total), k=plain(r), l=plain(c)))

    trace.phase("model", "ki.phase.model")
    step = trace.step("ki.hypotheses", "model")
    step.title = text("ki.step.hypotheses")
    step.concept("test-d-independance", "independance", "hypothese-nulle", "hypothese-alternative")
    step.add(paragraph(f"ki.hyp.{kind}"), paragraph(f"ki.hyp.{kind}.h0"), paragraph(f"ki.hyp.{kind}.h1"), callout("remark", "ki.hyp.never"))
    if kind == "homogeneity":
        step.add(callout("remark", "ki.hyp.same_test"))

    trace.phase("counts", "ki.phase.counts")
    step = trace.step("ki.margins", "counts")
    step.title = text("ki.step.margins")
    step.concept("table-de-contingence", "marges-table")
    rows = [rf"\text{{{name}}}" for name in problem.row_labels]
    cols = [rf"\text{{{name}}}" for name in problem.col_labels]
    step.add(paragraph("ki.margins.intro"))
    _contingency(trace, problem, dec, step, problem.observed, rows, cols)

    step = trace.step("ki.expected", "counts")
    expected_step = step
    step.title = text("ki.step.expected")
    step.concept("effectif-theorique", "independance")
    step.add(paragraph("ki.expected.intro"), math(r"E_{ij} = \frac{n_{i\cdot}\, n_{\cdot j}}{n}"))
    orig_r, orig_c = problem.margins(problem.observed)
    e_rows, original_expected = [], problem.expected(problem.observed)
    e_ids: list[list[str]] = []
    for i, row in enumerate(original_expected):
        ids = []
        for j, e in enumerate(row):
            ids.append(dec.value(step, e, "ka_expected", rf"E_{{{i + 1}{j + 1}}} = \frac{{{orig_r[i]} \times {orig_c[j]}}}{{{problem.total}}} {dec.tail(e)}", concepts=("effectif-theorique",)))
        e_ids.append(ids)
        e_rows.append([cell(rows[i]), *[cell(trace.ref(v)) for v in ids]])
    step.add(table([cell(r"\;"), *[cell(name) for name in cols]], e_rows))

    step = trace.step("ki.condition", "counts")
    step.title = text("ki.step.condition")
    step.concept("effectif-theorique")
    step.add(paragraph("ki.condition.intro"))
    grid = problem.merged()
    expected = problem.expected(grid)
    if not problem.merges:
        step.add(paragraph("ki.condition.ok"))
    else:
        low = sum(kh.below(e) for row in original_expected for e in row)
        step.add(paragraph("ki.condition.low", count=plain(low)))
        for axis, first, second in problem.merges:
            name = problem.row_name if axis == "row" else problem.col_name
            step.add(paragraph(f"ki.condition.merge.{axis}"), math(rf"{name(first)} \quad + \quad {name(second)}"))
        step.add(paragraph("ki.condition.merged", k=plain(len(problem.row_groups)), l=plain(len(problem.col_groups))))
        rows = [problem.row_name(g) for g in problem.row_groups]
        cols = [problem.col_name(g) for g in problem.col_groups]
        _contingency(trace, problem, dec, step, grid, rows, cols)
        e_ids = []
        e_rows = []
        mr, mc = problem.margins(grid)
        for i, row in enumerate(expected):
            ids = [dec.value(step, e, "ka_expected", rf"E_{{{i + 1}{j + 1}}} = \frac{{{mr[i]} \times {mc[j]}}}{{{problem.total}}} {dec.tail(e)}", concepts=("effectif-theorique",)) for j, e in enumerate(row)]
            e_ids.append(ids)
            e_rows.append([cell(rows[i]), *[cell(trace.ref(v)) for v in ids]])
        step.add(table([cell(r"\;"), *[cell(name) for name in cols]], e_rows))
        if any(kh.below(e) for row in expected for e in row):
            step.add(callout("warning", "ki.condition.stuck"))
    small_left = any(kh.below(e) for row in expected for e in row)
    kk, ll = len(grid), len(grid[0])

    trace.phase("statistic", "ki.phase.statistic")
    step = trace.step("ki.statistic", "statistic")
    step.title = text("ki.step.statistic")
    step.concept("statistique-du-khi2", "statistique-de-test")
    step.add(paragraph("ki.statistic.intro"), math(r"\chi^2 = \sum_{i,j} \frac{(n_{ij} - E_{ij})^2}{E_{ij}}"))
    term_ids, body = [], []
    terms = [[kh.contribution(o, e) for o, e in zip(orow, erow, strict=True)] for orow, erow in zip(grid, expected, strict=True)]
    biggest = max(((terms[i][j], i, j) for i in range(kk) for j in range(ll)), key=lambda x: float(x[0]))
    for i in range(kk):
        ids = [dec.value(step, terms[i][j], "ka_term", rf"\frac{{({grid[i][j]} - {trace.ref(e_ids[i][j])})^2}}{{{trace.ref(e_ids[i][j])}}} {dec.tail(terms[i][j])}") for j in range(ll)]
        term_ids.extend(ids)
        body.append([cell(rows[i]), *[cell(trace.ref(v)) for v in ids]])
    chi2 = problem.statistic
    chi_id = dec.value(step, chi2, "ts_statistic", rf"\chi^2_{{obs}} = {' + '.join(trace.ref(t) for t in term_ids)} {dec.tail(chi2)}", concepts=("statistique-du-khi2",))
    step.add(table([cell(r"\;"), *[cell(name) for name in cols]], body, [{"row": biggest[1], "role": "target"}]))
    step.add(paragraph("ki.statistic.value"), math(rf"\chi^2_{{obs}} {dec.shown(trace, chi_id)}", [chi_id]))
    step.add(paragraph("ki.statistic.largest", row=plain(problem.row_plain(problem.row_groups[biggest[1]])), col=plain(problem.col_plain(problem.col_groups[biggest[2]]))))
    stat_step = step

    step = trace.step("ki.df", "statistic")
    step.title = text("ki.step.df")
    step.concept("degres-de-liberte", "loi-khi2")
    df = problem.df
    df_id = dec.value(step, Integer(df), "ka_df", style="exact", derivation=rf"(k - 1)(l - 1) = ({kk} - 1)({ll} - 1) = {df}", concepts=("degres-de-liberte",))
    step.add(paragraph("ki.df.intro", k=plain(kk), l=plain(ll)), math(rf"\nu = (k - 1)(l - 1) = ({kk} - 1)({ll} - 1) {dec.shown(trace, df_id)}", [df_id]),
             paragraph("ki.df.law"))
    df_step = step

    decision = ts.explain_decision(trace, dec, problem.law, chi2, chi_id, problem.alpha, "gt", statistic_name=r"\chi^2")

    step = trace.step("ki.cramer", "decision")
    step.title = text("ki.step.cramer")
    step.concept("v-de-cramer")
    v = problem.cramer()
    smaller = min(kk, ll)
    v_id = dec.value(step, v, "ki_cramer", rf"V = \sqrt{{\frac{{{trace.ref(chi_id)}}}{{{problem.total}\,({smaller} - 1)}}}} {dec.tail(v)}", concepts=("v-de-cramer",))
    step.add(paragraph("ki.cramer.intro"), math(r"V = \sqrt{\frac{\chi^2}{n\,(\min(k, l) - 1)}}"), math(rf"V {dec.shown(trace, v_id)}", [v_id]),
             callout("remark", "ki.cramer.scale"))
    if not decision.reject:
        step.add(callout("remark", "ki.cramer.keep"))

    claim = f"ki.claim.{kind}.{'reject' if decision.reject else 'keep'}"
    trace.conclusion = [ts.conclusion_lead(decision), result(claim, "rejected" if decision.reject else "result")]
    if small_left:
        trace.conclusion.append(callout("warning", "ki.condition.stuck.conclusion"))
    trace.summary = {
        "n": problem.total, "rows": kk, "cols": ll, "merged": bool(problem.merges), "df": df, "statistic": _plain(chi2), "cramer": _plain(v),
        "critical": [_plain(x) for x in decision.criticals], "pvalue": _plain(decision.p_value), "reject": decision.reject,
    }
    trace.questions = [
        {"id": "expected", "kind": "ki.expected", "stepId": expected_step.id, "answerType": "number", "prompt": text("ki.q.expected"), "decomposes": False},
        {"id": "chi2", "kind": "ki.chi2", "stepId": stat_step.id, "answerType": "number", "prompt": text("ki.q.chi2"), "decomposes": False},
        {"id": "df", "kind": "ki.df", "stepId": df_step.id, "answerType": "number", "prompt": text("ki.q.df"), "decomposes": False},
        *[q for q in ts.decision_questions(decision) if q["id"] == "decision"],
    ]
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = Problem(context)
    name = kind.split(".", 1)[1]
    grid = problem.merged()
    expected = problem.expected(grid)
    chi2 = problem.statistic
    if name == "expected":
        rows, cols = problem.margins(grid)
        traps = [(Rational(grid[0][0]), "ki.check.expected.observed")]
        if len(grid) > 1 and len(grid[0]) > 1:
            traps.append((Rational(rows[0], len(cols)), "ki.check.expected.margin"))
        return kh.check_expected(answer, expected[0][0], note="ki.check.expected", traps=traps)
    if name == "chi2":
        return kh.check_chi2(answer, chi2, [Rational(o) for row in grid for o in row], [e for row in expected for e in row], note="ki.check.chi2")
    if name == "df":
        return kh.check_df(answer, problem.df, lambda: len(grid) * len(grid[0]) - 1, note="ki.check.df", trap_note="ki.check.df.cells")
    if name == "pvalue":
        return ts.check_pvalue(answer, problem.law, chi2, "gt")
    if name == "critical":
        return ts.check_critical(answer, problem.law, problem.alpha, "gt")
    if name == "decision":
        law = problem.law
        return ts.check_decision(answer, law.rejects(chi2, law.critical(problem.alpha, "gt"), "gt"))
    raise InvalidInput("ki.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 15485863 + level)
    k, ell = {1: (2, 2), 2: (2, 3), 3: (3, 3)}.get(level, (2, 2))
    rows = [f"L{i + 1}" for i in range(k)]
    cols = [f"C{j + 1}" for j in range(ell)]
    base = [rng.randint(18, 40) for _ in range(ell)]
    grid = [[str(max(1, b + rng.randint(-8, 8) + (i * rng.randint(-6, 6)))) for b in base] for i in range(k)]
    return {"kind": "independence", "alpha": "0,05",
            "table": [["", *cols], *[[rows[i], *grid[i]] for i in range(k)]]}
