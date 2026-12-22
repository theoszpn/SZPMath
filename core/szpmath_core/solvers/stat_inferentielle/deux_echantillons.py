"""Tests de comparaison de deux échantillons (SPEC §12.5): two means (independent or paired), two proportions, two variances.

The course's déroulement end to end: model, hypotheses, the statistic and its law under `H_0`, then the shared
decision of `methods/tests.py` and the conclusion in context. Samples are given as summaries or typed as series.
The solver returns data only; every sentence is a key of the locale.
"""

from __future__ import annotations

import random

from sympy import Expr, Integer, Rational, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import serie as series
from ...methods import tests as ts
from ...methods.decimales import Decimals
from ...methods.kept import plain as _plain
from ...parsing import parse_number
from ...trace.figures import cell, table
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text

PAGE = "deux-echantillons"
DESIGNS = ("independent", "paired", "proportions", "variances")
SOURCES = ("summary", "series")
LARGE_TOTAL = 50  # n1 + n2: normal law for two means from this size on
LARGE_PAIRED = 30
FIVE = 5
MAX_N = 10**7
MAX_SERIES = 60
SYMBOLS = {"independent": ("m_1", "m_2"), "paired": ("m_d", "0"), "proportions": ("p_1", "p_2"), "variances": (r"\sigma_1^2", r"\sigma_2^2")}


def _count(raw: object, field: str, low: int = 2) -> int:
    value = parse_number(str(raw or ""), field=field)
    if value != int(value) or value < low or value > MAX_N:
        raise InvalidInput("de.error.n", field=field)
    return int(value)


def _spread(raw: object, field: str) -> Expr:
    value = parse_number(str(raw or ""), field=field)
    if value <= 0:
        raise InvalidInput("de.error.spread", field=field)
    return value


class Problem:
    def __init__(self, input: dict):
        self.design = str(input.get("design") or "independent")
        if self.design not in DESIGNS:
            raise InvalidInput("de.error.design", field="design")
        self.source = str(input.get("source") or "summary")
        if self.source not in SOURCES or (self.source == "series" and self.design == "proportions"):
            raise InvalidInput("de.error.source", field="source")
        self.alpha = ts.parse_alpha(input.get("alpha"))
        self.side = ts.parse_side(input.get("side"))
        self.n1 = self.n2 = 0
        self.m1: Expr = Integer(0)
        self.m2: Expr = Integer(0)
        self.s1: Expr = Integer(1)
        self.s2: Expr = Integer(1)
        self.k1 = self.k2 = 0
        self.samples: list[list[Rational]] = []  # series, when typed
        if self.source == "series":
            self._read_series(input.get("table"))
        else:
            self._read_summary(input)
        if self.design == "proportions":
            pooled = Rational(self.k1 + self.k2, self.n1 + self.n2)
            if pooled in (0, 1):
                raise InvalidInput("de.error.pooled", field="k1")

    # ----- reading -----
    def _read_summary(self, input: dict) -> None:
        d = self.design
        self.n1 = _count(input.get("n1"), "n1")
        if d == "proportions":
            self.n2 = _count(input.get("n2"), "n2")
            self.k1 = _count(input.get("k1"), "k1", 0)
            self.k2 = _count(input.get("k2"), "k2", 0)
            if self.k1 > self.n1:
                raise InvalidInput("de.error.k", field="k1")
            if self.k2 > self.n2:
                raise InvalidInput("de.error.k", field="k2")
            return
        if d == "paired":
            self.m1 = parse_number(str(input.get("m1") or ""), field="m1")
            self.s1 = _spread(input.get("s1"), "s1")
            return
        self.n2 = _count(input.get("n2"), "n2")
        if d == "independent":
            self.m1 = parse_number(str(input.get("m1") or ""), field="m1")
            self.m2 = parse_number(str(input.get("m2") or ""), field="m2")
        self.s1 = _spread(input.get("s1"), "s1")
        self.s2 = _spread(input.get("s2"), "s2")

    def _read_series(self, data: object) -> None:
        if not isinstance(data, list) or not all(isinstance(row, list) for row in data):
            raise InvalidInput("table.error.shape", field="table")
        grid = [[str(c if c is not None else "").strip() for c in row] + ["", ""] for row in data]
        if self.design == "paired":
            rows = []
            for r, row in enumerate(grid):
                if not any(row[:2]):
                    continue
                if not row[0] or not row[1]:
                    raise InvalidInput("de.error.paired_rows", field=f"table.{r}.{0 if not row[0] else 1}")
                rows.append([parse_number(row[0], field=f"table.{r}.0"), parse_number(row[1], field=f"table.{r}.1")])
            if len(rows) < 2:
                raise InvalidInput("de.error.series_size", field="table")
            self.samples = [[a for a, _ in rows], [b for _, b in rows]]
        else:
            columns: list[list[Rational]] = [[], []]
            for r, row in enumerate(grid):
                for c in (0, 1):
                    if row[c]:
                        columns[c].append(parse_number(row[c], field=f"table.{r}.{c}"))
            if min(len(columns[0]), len(columns[1])) < 2:
                raise InvalidInput("de.error.series_size", field="table")
            self.samples = columns
        if max(map(len, self.samples)) > MAX_SERIES:
            raise InvalidInput("de.error.series_big", field="table")
        a, b = self.samples
        if self.design == "paired":
            diffs = [x - y for x, y in zip(a, b, strict=True)]
            self.n1 = len(diffs)
            self.m1, self.s1 = _mean_sd(diffs)
        else:
            self.n1, self.n2 = len(a), len(b)
            self.m1, self.s1 = _mean_sd(a)
            self.m2, self.s2 = _mean_sd(b)
        if self.s1 == 0 or (self.design != "paired" and self.s2 == 0):
            raise InvalidInput("de.error.constant", field="table")

    # ----- the statistic -----
    @property
    def large(self) -> bool:
        if self.design == "independent":
            return self.n1 + self.n2 >= LARGE_TOTAL
        if self.design == "paired":
            return self.n1 > LARGE_PAIRED
        return True

    @property
    def pooled_variance(self) -> Expr:
        return ((self.n1 - 1) * self.s1**2 + (self.n2 - 1) * self.s2**2) / (self.n1 + self.n2 - 2)

    @property
    def pooled_proportion(self) -> Rational:
        return Rational(self.k1 + self.k2, self.n1 + self.n2)

    @property
    def law(self) -> ts.NullLaw:
        if self.design == "variances":
            return ts.NullLaw("fisher", (self.n1 - 1, self.n2 - 1))
        if self.design == "independent" and not self.large:
            return ts.NullLaw("student", (self.n1 + self.n2 - 2,))
        if self.design == "paired" and not self.large:
            return ts.NullLaw("student", (self.n1 - 1,))
        return ts.NullLaw("normal")

    @property
    def se(self) -> Expr | None:
        if self.design == "independent":
            if self.large:
                return sqrt(self.s1**2 / self.n1 + self.s2**2 / self.n2)
            return sqrt(self.pooled_variance * (Rational(1, self.n1) + Rational(1, self.n2)))
        if self.design == "paired":
            return self.s1 / sqrt(self.n1)
        if self.design == "proportions":
            r = self.pooled_proportion
            return sqrt(r * (1 - r) * (Rational(1, self.n1) + Rational(1, self.n2)))
        return None

    @property
    def statistic(self) -> Expr:
        if self.design == "independent":
            return (self.m1 - self.m2) / self.se
        if self.design == "paired":
            return self.m1 / self.se
        if self.design == "proportions":
            return (Rational(self.k1, self.n1) - Rational(self.k2, self.n2)) / self.se
        return self.s1**2 / self.s2**2

    @property
    def warning(self) -> str | None:
        if self.design == "independent":
            return "de.condition.small" if not self.large else None
        if self.design == "paired":
            return "de.condition.paired.small" if not self.large else None
        if self.design == "proportions":
            r = self.pooled_proportion
            low = min(self.n1 * r, self.n1 * (1 - r), self.n2 * r, self.n2 * (1 - r))
            return "de.condition.proportions" if low < FIVE else None
        return "de.condition.variances"


def _mean_sd(values: list[Rational]) -> tuple[Rational, Expr]:
    n = len(values)
    mean = sum(values, Integer(0)) / n
    return mean, sqrt(sum(((v - mean) ** 2 for v in values), Integer(0)) / (n - 1))


def _echo(input: dict) -> dict:
    keys = ("design", "source", "side", "alpha", "n1", "m1", "s1", "n2", "m2", "s2", "k1", "k2")
    out = {key: str(input.get(key) or "") for key in keys}
    out["table"] = input.get("table") or []
    return out


def _latex_list(dec: Decimals, values: list[Rational]) -> str:
    return r",\; ".join(dec.exact(v) for v in values)


def _series_step(trace: Trace, problem: Problem, dec: Decimals):
    """The summary values computed from the typed series."""
    step = trace.step("de.series", "model")
    step.title = text("de.step.series")
    step.concept("moyenne-empirique", "variance-corrigee")
    step.add(paragraph("de.series.intro"), callout("remark", "de.series.corrected"))
    a, b = problem.samples
    if problem.design == "paired":
        diffs = [x - y for x, y in zip(a, b, strict=True)]
        step.add(paragraph("de.series.paired"), math(rf"d_i = x_i - y_i : \quad {_latex_list(dec, diffs)}"))
        groups = [("d", diffs, "m1", "s1")]
    else:
        step.add(math(rf"x : \quad {_latex_list(dec, a)}"), math(rf"y : \quad {_latex_list(dec, b)}"))
        groups = [("x", a, "m1", "s1"), ("y", b, "m2", "s2")]
    for index, (name, values, mkey, skey) in enumerate(groups, start=1):
        n = len(values)
        mean, sd = _mean_sd(values)
        label = name if problem.design == "paired" else f"{name}"
        m_id = dec.value(step, mean, "de_mean", rf"\overline{{{label}}} = \frac{{1}}{{{n}}} \sum {label}_i {dec.tail(mean)}", concepts=("moyenne-empirique",))
        s_id = dec.value(step, sd, "de_sd", rf"s_{{{label}}} = \sqrt{{\frac{{1}}{{{n - 1}}} \sum ({label}_i - \overline{{{label}}})^2}} {dec.tail(sd)}", concepts=("variance-corrigee",))
        step.add(paragraph("de.series.stats", n=plain(n)), math(rf"\overline{{{label}}} {dec.shown(trace, m_id)} \qquad s_{{{label}}} {dec.shown(trace, s_id)}", [m_id, s_id]))
    return step


def _model_step(trace: Trace, problem: Problem, dec: Decimals):
    step = trace.step("de.model", "model")
    step.title = text("de.step.model")
    step.concept("test-de-comparaison")
    d = problem.design
    if d == "independent":
        step.add(paragraph("de.model.independent", n1=plain(problem.n1), n2=plain(problem.n2), m1=tex(dec.exact(problem.m1)), m2=tex(dec.exact(problem.m2))))
        step.add(paragraph(f"de.law.independent.{'large' if problem.large else 'small'}"))
        step.add(callout("remark", "de.paired.never"))
    elif d == "paired":
        step.concept("echantillons-apparies")
        step.add(paragraph("de.model.paired", n=plain(problem.n1), m=tex(dec.exact(problem.m1))))
        step.add(callout("remark", "de.paired.why"))
        step.add(paragraph(f"de.law.paired.{'large' if problem.large else 'small'}"))
    elif d == "proportions":
        step.add(paragraph("de.model.proportions", n1=plain(problem.n1), k1=plain(problem.k1), n2=plain(problem.n2), k2=plain(problem.k2)))
    else:
        step.add(paragraph("de.model.variances", n1=plain(problem.n1), n2=plain(problem.n2)))
    if problem.warning:
        step.add(callout("warning", problem.warning))
    return step


def _hypotheses_step(trace: Trace, problem: Problem, dec: Decimals):
    step = trace.step("de.hypotheses", "model")
    step.title = text("de.step.hypotheses")
    step.concept("hypothese-nulle", "hypothese-alternative", "test-unilateral-bilateral")
    left, right = SYMBOLS[problem.design]
    h0, h1 = ts.hypotheses(left, right, problem.side)
    step.add(paragraph(f"de.hyp.intro.{problem.design}"), math(rf"\begin{{cases}} {h0} \\ {h1} \end{{cases}}"))
    step.add(paragraph("de.hyp.side.two" if problem.side == "two" else f"de.hyp.side.{problem.design}.{problem.side}"), callout("remark", "de.hyp.asymmetry"))
    return step


def _statistic_step(trace: Trace, problem: Problem, dec: Decimals):
    trace.phase("statistic", "de.phase.statistic")
    step = trace.step("de.statistic", "statistic")
    step.title = text("de.step.statistic")
    step.concept("statistique-de-test", "ecart-type-moyenne")
    law = problem.law
    d = problem.design
    ex = dec.exact
    letter = {"normal": "Z", "student": "T", "fisher": "F"}[law.kind]
    name = letter.lower()
    step.add(paragraph(f"de.stat.intro.{law.kind}", law=tex(law.law_latex)))
    se_id = None
    if d == "independent":
        if problem.large:
            step.add(math(rf"{letter} = \frac{{\overline{{X}} - \overline{{Y}}}}{{\sqrt{{\frac{{S_1^2}}{{n_1}} + \frac{{S_2^2}}{{n_2}}}}}}"), paragraph("de.stat.note.large"))
            inside = rf"\sqrt{{\frac{{{ex(problem.s1)}^2}}{{{problem.n1}}} + \frac{{{ex(problem.s2)}^2}}{{{problem.n2}}}}}"
        else:
            step.concept("variance-poolee")
            step.add(math(rf"{letter} = \frac{{\overline{{X}} - \overline{{Y}}}}{{S_p \sqrt{{\frac{{1}}{{n_1}} + \frac{{1}}{{n_2}}}}}}"), paragraph("de.stat.pooled.intro"),
                     math(r"S_p^2 = \frac{(n_1 - 1) S_1^2 + (n_2 - 1) S_2^2}{n_1 + n_2 - 2}"))
            pooled = problem.pooled_variance
            sp_id = dec.value(step, pooled, "de_pooled", rf"S_p^2 = \frac{{{problem.n1 - 1} \times {ex(problem.s1)}^2 + {problem.n2 - 1} \times {ex(problem.s2)}^2}}{{{problem.n1 + problem.n2 - 2}}} {dec.tail(pooled)}",
                              concepts=("variance-poolee",))
            step.add(math(rf"S_p^2 {dec.shown(trace, sp_id)}", [sp_id]), callout("remark", "de.stat.welch"))
            inside = rf"\sqrt{{{trace.ref(sp_id)} \left( \frac{{1}}{{{problem.n1}}} + \frac{{1}}{{{problem.n2}}} \right)}}"
        step.add(callout("remark", "de.stat.note.independent"))
        numerator = rf"{ex(problem.m1)} - {ex(problem.m2)}"
    elif d == "paired":
        step.add(math(rf"{letter} = \frac{{\overline{{D}}}}{{S_D / \sqrt{{n}}}}"), callout("remark", "de.stat.note.paired"))
        inside = rf"\frac{{{ex(problem.s1)}}}{{\sqrt{{{problem.n1}}}}}"
        numerator = ex(problem.m1)
    elif d == "proportions":
        step.concept("proportion-commune")
        r = problem.pooled_proportion
        step.add(paragraph("de.stat.pooled.proportion"), math(r"\hat r = \frac{k_1 + k_2}{n_1 + n_2}"))
        r_id = dec.value(step, r, "de_phat", rf"\hat r = \frac{{{problem.k1} + {problem.k2}}}{{{problem.n1} + {problem.n2}}} {dec.tail(r)}", concepts=("proportion-commune",))
        step.add(math(rf"\hat r {dec.shown(trace, r_id)}", [r_id]), callout("remark", "de.stat.note.proportions"))
        step.add(math(rf"{letter} = \frac{{\hat p_1 - \hat p_2}}{{\sqrt{{\hat r (1 - \hat r) \left( \frac{{1}}{{n_1}} + \frac{{1}}{{n_2}} \right)}}}}"))
        inside = rf"\sqrt{{{trace.ref(r_id)} \times {ex(1 - r)} \left( \frac{{1}}{{{problem.n1}}} + \frac{{1}}{{{problem.n2}}} \right)}}"
        numerator = rf"\frac{{{problem.k1}}}{{{problem.n1}}} - \frac{{{problem.k2}}}{{{problem.n2}}}"
    else:
        step.concept("loi-fisher")
        step.add(math(r"F = \frac{S_1^2}{S_2^2} \sim \mathcal{F}(n_1 - 1\,;\, n_2 - 1)"), paragraph("de.stat.variances.order"), callout("warning", "de.stat.variances.normality"))
        stat = problem.statistic
        stat_id = dec.value(step, stat, "ts_statistic", rf"f_{{\mathrm{{obs}}}} = \frac{{{ex(problem.s1)}^2}}{{{ex(problem.s2)}^2}} {dec.tail(stat)}", concepts=("statistique-de-test",))
        step.add(paragraph("de.stat.value"), math(rf"f_{{\mathrm{{obs}}}} {dec.shown(trace, stat_id)}", [stat_id]))
        return step, None, stat_id, "f"
    se = problem.se
    se_id = dec.value(step, se, "ts_se", rf"{inside} {dec.tail(se)}", concepts=("ecart-type-moyenne",))
    step.add(paragraph("de.stat.se"), math(rf"\sigma_0 {dec.shown(trace, se_id)}", [se_id]))
    stat = problem.statistic
    stat_id = dec.value(step, stat, "ts_statistic", rf"{name}_{{\mathrm{{obs}}}} = \frac{{{numerator}}}{{{trace.ref(se_id)}}} {dec.tail(stat)}", concepts=("statistique-de-test",))
    step.add(paragraph("de.stat.value"), math(rf"{name}_{{\mathrm{{obs}}}} {dec.shown(trace, stat_id)}", [stat_id]))
    return step, se_id, stat_id, name


def _claim(problem: Problem, reject: bool) -> dict:
    return result(f"de.claim.{problem.design}.{problem.side}.{'reject' if reject else 'keep'}", "rejected" if reject else "result")


def _statement(problem: Problem, dec: Decimals) -> list[dict]:
    """The data of the exercise: the typed series, or the summary values with the risk."""
    if problem.source == "series":
        a, b = problem.samples
        rows = [[cell(dec.exact(a[i]) if i < len(a) else ""), cell(dec.exact(b[i]) if i < len(b) else "")] for i in range(max(len(a), len(b)))]
        return [paragraph("de.givens.series"), table([cell("x_i"), cell("y_i")], rows)]
    ex = dec.exact
    given = {
        "independent": [("n_1", str(problem.n1)), (r"\bar x_1", ex(problem.m1)), ("s_1", ex(problem.s1)), ("n_2", str(problem.n2)), (r"\bar x_2", ex(problem.m2)), ("s_2", ex(problem.s2))],
        "paired": [("n", str(problem.n1)), (r"\bar d", ex(problem.m1)), ("s_d", ex(problem.s1))],
        "proportions": [("n_1", str(problem.n1)), ("k_1", str(problem.k1)), ("n_2", str(problem.n2)), ("k_2", str(problem.k2))],
        "variances": [("n_1", str(problem.n1)), ("s_1", ex(problem.s1)), ("n_2", str(problem.n2)), ("s_2", ex(problem.s2))],
    }[problem.design]
    return [paragraph("de.givens"), ts.givens([*given, (r"\alpha", ex(problem.alpha))])]


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = Problem(input)
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input), options.get("locale", "fr"))
    trace.intro.extend(_statement(problem, dec))
    trace.phase("model", "de.phase.model")
    if problem.source == "series":
        _series_step(trace, problem, dec)
    _model_step(trace, problem, dec)
    _hypotheses_step(trace, problem, dec)
    stat_step, se_id, stat_id, name = _statistic_step(trace, problem, dec)
    decision = ts.explain_decision(trace, dec, problem.law, problem.statistic, stat_id, problem.alpha, problem.side, statistic_name=name)
    trace.conclusion = [ts.conclusion_lead(decision), _claim(problem, decision.reject)]
    if problem.warning:
        trace.conclusion.append(callout("warning", f"{problem.warning}.conclusion"))
    trace.summary = {
        "design": problem.design,
        "law": problem.law.kind,
        "df": list(problem.law.df),
        "statistic": _plain(problem.statistic),
        "critical": [_plain(c) for c in decision.criticals],
        "pvalue": _plain(decision.p_value),
        "reject": decision.reject,
    }
    questions = []
    if se_id is not None:
        questions.append({"id": "se", "kind": "de.se", "stepId": stat_step.id, "answerType": "number", "prompt": text("de.q.se"), "decomposes": False})
    questions.append({"id": "statistic", "kind": "de.statistic", "stepId": stat_step.id, "answerType": "number", "prompt": text("de.q.statistic"), "decomposes": False})
    questions.extend(ts.decision_questions(decision))
    trace.questions = questions
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = Problem(context)
    name = kind.split(".", 1)[1]
    if name == "se":
        se = problem.se
        if se is None:
            raise InvalidInput("de.check.unknown", field="kind")
        return series.check_number(answer, se, note="de.check.se", traps=[(se**2, "de.check.se.square")])
    if name == "statistic":
        traps = []
        if problem.design == "proportions":
            p1, p2 = Rational(problem.k1, problem.n1), Rational(problem.k2, problem.n2)
            unpooled = sqrt(p1 * (1 - p1) / problem.n1 + p2 * (1 - p2) / problem.n2)
            if unpooled != 0:
                traps.append(((p1 - p2) / unpooled, "de.check.statistic.unpooled"))
        if problem.design == "variances":
            traps.append((1 / problem.statistic, "de.check.statistic.inverse"))
        return ts.check_statistic(answer, problem.statistic, note="de.check.statistic", traps=traps)
    if name == "critical":
        return ts.check_critical(answer, problem.law, problem.alpha, problem.side)
    if name == "pvalue":
        return ts.check_pvalue(answer, problem.law, problem.statistic, problem.side)
    if name == "decision":
        criticals = problem.law.critical(problem.alpha, problem.side)
        return ts.check_decision(answer, problem.law.rejects(problem.statistic, criticals, problem.side))
    raise InvalidInput("de.check.unknown", field="kind")


def _french(value: float, digits: int) -> str:
    return str(round(value, digits)).replace(".", ",")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 104729 + level)
    alpha = rng.choice(["0,05", "0,05", "0,01", "0,10"])
    side = "two" if level == 1 else rng.choice(["two", "lt", "gt"])
    design = "independent" if level == 1 else rng.choice(["independent", "paired", "proportions"] if level == 2 else DESIGNS)
    base = {"design": design, "source": "summary", "alpha": alpha, "side": side, "n1": "", "m1": "", "s1": "", "n2": "", "m2": "", "s2": "", "k1": "", "k2": "", "table": []}
    if design == "independent":
        small = level == 3
        n1, n2 = (rng.choice([8, 10, 12]), rng.choice([9, 11, 14])) if small else (rng.choice([40, 50, 60]), rng.choice([45, 55, 70]))
        s = rng.choice([3, 4, 5, 6])
        m1 = rng.choice([20, 30, 50])
        return {**base, "n1": str(n1), "m1": str(m1), "s1": str(s), "n2": str(n2), "m2": _french(m1 + rng.choice([-2.5, -1.5, 0.5, 1.5, 3]), 1), "s2": str(s + rng.choice([-1, 0, 1]))}
    if design == "paired":
        n = rng.choice([12, 16, 20, 40])
        return {**base, "n1": str(n), "m1": _french(rng.choice([-1.2, -0.4, 0.3, 0.9, 1.6]), 1), "s1": str(rng.choice([1, 2, 3]))}
    if design == "proportions":
        n1, n2 = rng.choice([150, 200, 300]), rng.choice([180, 250, 400])
        p = rng.choice([0.2, 0.35, 0.5])
        return {**base, "n1": str(n1), "k1": str(round(n1 * p)), "n2": str(n2), "k2": str(round(n2 * (p + rng.choice([-0.08, -0.03, 0.04, 0.09]))))}
    return {**base, "n1": str(rng.choice([10, 15, 21])), "s1": str(rng.choice([2, 3, 5])), "n2": str(rng.choice([9, 13, 18])), "s2": str(rng.choice([2, 3, 4]))}
