"""What the Statistique inférentielle pages share for a hypothesis test (SPEC §11.5, §12.5).

The course's déroulement is one sequence: hypotheses, risque, statistique and its law under `H_0`,
critical value (zone de rejet), p-value, decision, conclusion in context. This module holds everything after
the statistic, so that every test page (conformité, deux échantillons, normalité, khi-deux, ANOVA) ends the same way:

- `NullLaw`: the law of the statistic under `H_0` (normal, Student, khi-deux, Fisher) with its exact
  distribution function, quantile, critical values and p-value, and a numerical density for the drawing;
- `parse_alpha`, `parse_side`, `hypotheses`: reading the risk and the side, writing `H_0` and `H_1`;
- `explain_decision`: the steps `ts.risk` (risk and critical values), `ts.critical` (the rule by the
  critical value, with the drawing of the zone de rejet), `ts.pvalue` (the rule by the p-value) and the
  conclusion's first line. Strings are `ts.*` in `stat-inferentielle.shared.json`;
- `check_decision`, `check_statistic`, `check_critical`, `check_pvalue`: the practice checks every page reuses.

Everything stays exact (SymPy objects, the quantile and distribution functions of `methods/quantiles.py`);
only the writing is decimal (`Decimals`). Statistic, critical value and p-value are written at the working
precision (4 decimals) as the course does.
"""

from __future__ import annotations

import math as _math
from dataclasses import dataclass
from dataclasses import field as dc_field

from sympy import Abs, Expr, Integer, N, Rational

from ..errors import InvalidInput
from ..parsing import parse_number
from ..trace.figures import cell, plot, table
from ..trace.model import Step, Trace, callout, math, paragraph, result, text, val
from . import probabilites as pb
from . import serie as series
from .decimales import Decimals
from .quantiles import FisherCdf, FisherQuantile, Khi2Cdf, Khi2Quantile, NormalQuantile, StudentCdf, StudentPValue, StudentQuantile

SIDES = ("two", "lt", "gt")
CURVE_POINTS = 160
HALF = Rational(1, 2)


# ---------- reading the risk and the side ----------


def parse_alpha(raw: object, field: str = "alpha") -> Rational:
    """The risk of the first kind: a number strictly between 0 and 0,5 (`0,05`, `5%` is not read)."""
    alpha = parse_number(str(raw or ""), field=field)
    if not 0 < alpha <= HALF:
        raise InvalidInput("ts.error.alpha", field=field)
    return alpha


def parse_side(raw: object, allowed: tuple[str, ...] = SIDES, field: str = "side") -> str:
    side = str(raw or "two")
    if side not in allowed:
        raise InvalidInput("ts.error.side", field=field)
    return side


def hypotheses(parameter: str, reference: str, side: str) -> tuple[str, str]:
    """`H_0` and `H_1` in LaTeX: `m = m_0` against `m \\ne m_0`, `<` or `>`."""
    relation = {"two": r"\ne", "lt": "<", "gt": ">"}[side]
    return rf"H_0 : {parameter} = {reference}", rf"H_1 : {parameter} {relation} {reference}"


def givens(items: list[tuple[str, str]]) -> dict:
    """The data of the problem as a one-row table (LaTeX heading, written value): the statement of a practice exercise."""
    return table([cell(head) for head, _ in items], [[cell(value) for _, value in items]])


# ---------- the law of the statistic under H_0 ----------


@dataclass(frozen=True)
class NullLaw:
    """The law of the statistic when `H_0` is true: `kind` is `normal`, `student`, `khi2` or `fisher`, `df` its degrees of freedom."""

    kind: str
    df: tuple[int, ...] = dc_field(default=())

    @property
    def symmetric(self) -> bool:
        return self.kind in ("normal", "student")

    @property
    def allowed_sides(self) -> tuple[str, ...]:
        return SIDES if self.symmetric or self.kind == "fisher" else ("gt",)

    @property
    def variable(self) -> str:
        return {"normal": "Z", "student": "T", "khi2": r"\chi^2", "fisher": "F"}[self.kind]

    @property
    def law_latex(self) -> str:
        k = self.df
        return {
            "normal": r"\mathcal{N}(0\,;\,1)",
            "student": rf"\mathcal{{T}}({k[0] if k else ''})",
            "khi2": rf"\chi^2({k[0] if k else ''})",
            "fisher": rf"\mathcal{{F}}({k[0] if k else ''}\,;\,{k[1] if len(k) > 1 else ''})",
        }[self.kind]

    @property
    def inverse_latex(self) -> str:
        return {"normal": r"\Phi^{-1}", "student": r"F_T^{-1}", "khi2": r"F_{\chi^2}^{-1}", "fisher": r"F_F^{-1}"}[self.kind]

    def symbol(self, side: str) -> str:
        """The name of the critical value in the course's notation: `t_\\alpha` (two-sided normal), `t_{2\\alpha}` (one-sided)."""
        two = side == "two"
        if self.kind == "normal":
            return r"t_{\alpha}" if two else r"t_{2\alpha}"
        if self.kind == "student":
            return rf"t_{{{self.df[0]};\,\alpha}}" if two else rf"t_{{{self.df[0]};\,2\alpha}}"
        if self.kind == "khi2":
            return rf"t_{{\alpha,{self.df[0]}}}"
        return rf"f_{{\alpha;{self.df[0]},{self.df[1]}}}"

    # exact functions
    def cdf(self, x: Expr) -> Expr:
        if self.kind == "normal":
            return pb.normal_cdf(x)
        if self.kind == "student":
            return StudentCdf(x, Integer(self.df[0]))
        if self.kind == "khi2":
            return Khi2Cdf(x, Integer(self.df[0]))
        return FisherCdf(x, Integer(self.df[0]), Integer(self.df[1]))

    def upper_quantile(self, tail: Expr) -> Expr:
        """The value exceeded with probability `tail` (a rational below 1/2 for the symmetric laws)."""
        level = 1 - tail
        if self.kind == "normal":
            return NormalQuantile(level)
        if self.kind == "student":
            return StudentQuantile(level, Integer(self.df[0]))
        if self.kind == "khi2":
            return Khi2Quantile(level, Integer(self.df[0]))
        return FisherQuantile(level, Integer(self.df[0]), Integer(self.df[1]))

    def lower_quantile(self, tail: Expr) -> Expr:
        """The value below which the statistic falls with probability `tail` (Fisher's law, for the left tail)."""
        return FisherQuantile(tail, Integer(self.df[0]), Integer(self.df[1]))

    def critical(self, alpha: Rational, side: str) -> list[Expr]:
        """The critical values of the zone de rejet at risk `alpha`: two for a two-sided test, one otherwise.

        The symmetric laws give `-c` and `c`; Fisher's law gives its own two quantiles `f_1 < f_2`, and for a left-sided test its lower quantile.
        """
        if side not in self.allowed_sides:
            raise ValueError(side)
        if side == "two":
            if self.kind == "fisher":
                return [self.lower_quantile(alpha / 2), self.upper_quantile(alpha / 2)]
            bound = self.upper_quantile(alpha / 2)
            return [-bound, bound]
        if side == "lt" and self.kind == "fisher":
            return [self.lower_quantile(alpha)]
        bound = self.upper_quantile(alpha)
        return [-bound] if side == "lt" else [bound]

    def p_value(self, statistic: Expr, side: str) -> Expr:
        if side not in self.allowed_sides:
            raise ValueError(side)
        if side == "gt":
            return 1 - self.cdf(statistic)
        if side == "lt":
            return self.cdf(statistic)
        if self.kind == "student":
            return StudentPValue(statistic**2, Integer(self.df[0]))
        if self.kind == "fisher":  # twice the smaller tail
            left = self.cdf(statistic)
            return 2 * left if float(N(left, 30)) <= 0.5 else 2 * (1 - left)
        return 2 * (1 - self.cdf(Abs(statistic)))

    def rejects(self, statistic: Expr, criticals: list[Expr], side: str) -> bool:
        """The rule by the critical value: `|stat| >= c` (two-sided), `stat >= c` or `stat <= c`."""
        value = float(N(statistic, 30))
        if side == "two" and not self.symmetric:
            return value <= float(N(criticals[0], 30)) or value >= float(N(criticals[1], 30))
        if side == "two":
            return abs(value) >= float(N(criticals[1], 30))
        if side == "gt":
            return value >= float(N(criticals[0], 30))
        return value <= float(N(criticals[0], 30))

    # numerical density, for the drawing only
    def density(self, x: float) -> float:
        k = self.df
        if self.kind == "normal":
            return _math.exp(-x * x / 2) / _math.sqrt(2 * _math.pi)
        if self.kind == "student":
            n = k[0]
            log = _math.lgamma((n + 1) / 2) - _math.lgamma(n / 2) - 0.5 * _math.log(n * _math.pi)
            return _math.exp(log - (n + 1) / 2 * _math.log1p(x * x / n))
        if x < 0:
            return 0.0
        if x == 0:  # the value at the origin: infinite below two degrees of freedom (the drawing clips it)
            first = k[0]
            return _math.inf if first < 2 else {2: 0.5 if self.kind == "khi2" else 1.0}.get(first, 0.0)
        if self.kind == "khi2":
            half = k[0] / 2
            return _math.exp((half - 1) * _math.log(x) - x / 2 - half * _math.log(2) - _math.lgamma(half))
        d1, d2 = k
        log_beta = _math.lgamma(d1 / 2) + _math.lgamma(d2 / 2) - _math.lgamma((d1 + d2) / 2)
        return _math.exp(d1 / 2 * _math.log(d1 / d2) + (d1 / 2 - 1) * _math.log(x) - (d1 + d2) / 2 * _math.log1p(d1 * x / d2) - log_beta)


# ---------- the drawing of the zone de rejet ----------


def rejection_plot(law: NullLaw, criticals: list[Expr], statistic: Expr, side: str, *, statistic_id: str | None = None, critical_ids: list[str] | None = None,
                   label: str = "") -> dict:
    """The density of the statistic under `H_0`, the zone de rejet shaded, the critical values and the observed statistic marked."""
    c = [float(N(value, 20)) for value in criticals]
    s = float(N(statistic, 20))
    # The window follows the critical values, not the statistic: a statistic far out would squeeze the curve against
    # the vertical axis. It is then drawn at the edge of the window with an arrow after its name.
    if law.symmetric:
        reach = max(4.2, 1.4 * max(abs(v) for v in c))
        lo, hi = -reach, reach
        start = lo
    else:
        mean = law.df[0] if law.kind == "khi2" else 1.0
        spread = _math.sqrt(2 * law.df[0]) if law.kind == "khi2" else 1.5
        start, hi = 0.0, max(mean + 5 * spread, c[-1] * 1.5)
        lo = -0.08 * hi  # room on the left of the vertical axis for its numbers
    margin = 0.04 * (hi - lo)
    far = ""
    if s > hi - margin:
        far = r" \to"
    elif s < lo + margin and law.symmetric:
        far = r" \leftarrow"
    shown = min(max(s, lo + margin), hi - margin) if law.symmetric else min(max(s, 0.0), hi - margin)
    xs = [start + (hi - start) * i / (CURVE_POINTS - 1) for i in range(CURVE_POINTS)]
    ys = [law.density(x) for x in xs]
    diverges = not law.symmetric and law.df[0] < 2
    if diverges:  # the density grows without bound at the origin: clip it above the rest of the curve
        floor = max(ys[len(ys) // 20 :], default=1.0)
        top = min(max(ys[len(ys) // 20 :]), 3 * floor) * 1.15
    else:
        top = max(ys) * 1.15
    clipped = [(x, min(y, top)) for x, y in zip(xs, ys)]
    window = {"x": (lo, hi), "y": (-0.1 * top, top * 1.1)}

    def tail(a: float, b: float) -> list[tuple[float, float]]:
        n = 60
        grid = [a + (b - a) * i / (n - 1) for i in range(n)]
        return [(x, min(law.density(x), top)) for x in grid]

    if side == "gt":
        region = [(c[0], 0.0), *tail(c[0], hi), (hi, 0.0)]
    elif side == "lt":
        region = [(lo, 0.0), *tail(lo, c[0]), (c[0], 0.0)]
    else:
        # one polygon: the left tail, the baseline, the right tail (the closing edge runs along the baseline: no area)
        region = [(lo, 0.0), *tail(lo, c[0]), (c[0], 0.0), (c[1], 0.0), *tail(c[1], hi), (hi, 0.0)]
    points = [{"x": value, "y": 0.0, "role": "vertex", "label": label, **({"value": critical_ids[i]} if critical_ids else {})}
              for i, (value, label) in enumerate(zip(c, _plot_labels(law, side)))]
    points.append({"x": shown, "y": 0.0, "role": "point", "label": f"{label}_obs{far}", **({"value": statistic_id} if statistic_id else {})})
    return plot("ts.chart.zone", window, "x", "f(x)", curves=[{"branches": [clipped], "role": "main"}], region=region, points=points, pin=False, region_key="ts.chart.rejection")


def _critical_labels(side: str) -> list[str]:
    return ["-c", "c"] if side == "two" else ["-c"] if side == "lt" else ["c"]


def _plot_labels(law: NullLaw, side: str) -> list[str]:
    return ["c_1", "c_2"] if side == "two" and not law.symmetric else _critical_labels(side)


# ---------- the decision ----------


@dataclass
class Decision:
    reject: bool
    by_critical: bool
    by_p: bool
    criticals: list[Expr]
    critical_ids: list[str]
    p_value: Expr
    p_id: str
    alpha_id: str
    steps: dict[str, Step]


def _small(p: Expr, dec: Decimals) -> bool:
    return float(N(p, 30)) < 10 ** -dec.work


def explain_decision(trace: Trace, dec: Decimals, law: NullLaw, statistic: Expr, statistic_id: str, alpha: Rational, side: str, *, phase: str = "decision",
                     statistic_name: str = "z") -> Decision:
    """Adds the steps `ts.risk`, `ts.critical` and `ts.pvalue` and returns what the conclusion and the checkpoints need."""
    trace.phase(phase, "ts.phase.decision")
    variable = law.variable
    asym = side == "two" and not law.symmetric  # Fisher: two unequal bounds, a tail of alpha / 2 on each side
    zone = {"two": rf"P(\lvert {variable} \rvert \ge c) = \alpha", "gt": rf"P({variable} \ge c) = \alpha", "lt": rf"P({variable} \le c) = \alpha"}[side]
    symbol = law.symbol(side)

    # the risk and the critical values
    risk = trace.step("ts.risk", phase)
    risk.title = text("ts.step.risk")
    risk.concept("risque-premiere-espece", "zone-de-rejet", "valeur-critique")
    alpha_id = dec.value(trace, alpha, "ts_risk", style="exact", concepts=("risque-premiere-espece",))
    if asym:
        zone = rf"P({variable} \le c_1) = P({variable} \ge c_2) = \frac{{\alpha}}{{2}}"
    risk.add(paragraph("ts.risk.intro", alpha=val(alpha_id)), paragraph("ts.risk.zone.two.asym" if asym else f"ts.risk.zone.{side}"), math(zone))
    criticals = law.critical(alpha, side)
    critical_ids = []
    for index, bound in enumerate(criticals):
        sign = "" if bound > 0 else "-"
        name = f"{sign}{symbol}"
        level = dec.exact(1 - alpha / 2) if side == "two" else dec.exact(1 - alpha)
        if law.kind == "fisher" and (side == "lt" or (side == "two" and index == 0)):
            share = alpha / 2 if side == "two" else alpha
            d1, d2 = law.df
            name = rf"f_{{1 - \alpha{'/2' if side == 'two' else ''};{d1},{d2}}}" if side == "two" else rf"f_{{1 - \alpha;{d1},{d2}}}"
            level, sign = dec.exact(share), ""
        elif asym:
            name = rf"f_{{\alpha/2;{law.df[0]},{law.df[1]}}}"
        derivation = rf"{name} = {sign}{law.inverse_latex}\left({level}\right) {dec.tail(bound)}"
        critical_id = dec.value(risk, bound, "ts_critical", derivation, concepts=("valeur-critique",))
        critical_ids.append(critical_id)
        risk.add(math(rf"{name} {dec.shown(trace, critical_id)}", [critical_id]))
        if index == 0 and side != "two" and law.symmetric:
            risk.add(callout("remark", "ts.risk.onesided"))
    risk.add(callout("remark", "ts.risk.table"))

    # the rule by the critical value
    critical = trace.step("ts.critical", phase)
    critical.title = text("ts.step.critical")
    critical.concept("zone-de-rejet", "statistique-de-test")
    critical.add(paragraph("ts.critical.rule.two.asym" if asym else f"ts.critical.rule.{side}"))
    by_critical = law.rejects(statistic, criticals, side)
    if asym:
        low, high = trace.ref(critical_ids[0]), trace.ref(critical_ids[1])
        sref = trace.ref(statistic_id)
        test = rf"{statistic_name} = {sref} \le {low}" if float(N(statistic, 30)) <= float(N(criticals[0], 30)) else (
            rf"{statistic_name} = {sref} \ge {high}" if by_critical else rf"{low} < {statistic_name} = {sref} < {high}")
    elif side == "two":
        relation = r"\ge" if by_critical else "<"
        test = rf"\lvert {statistic_name} \rvert = {dec.rounded(Abs(statistic))[0]} \quad {relation} \quad {trace.ref(critical_ids[1])}"
    else:
        relation = (r"\ge" if side == "gt" else r"\le") if by_critical else ("<" if side == "gt" else ">")
        test = rf"{statistic_name} = {trace.ref(statistic_id)} \quad {relation} \quad {trace.ref(critical_ids[0])}"
    critical.add(math(test, [statistic_id, *critical_ids]))
    critical.add(paragraph("ts.critical.reject" if by_critical else "ts.critical.keep"))
    plain = {r"\chi^2": "χ²", r"\mathrm{JB}": "JB"}.get(statistic_name, statistic_name)
    critical.add(paragraph("ts.chart.legend"))
    critical.add(rejection_plot(law, criticals, statistic, side, statistic_id=statistic_id, critical_ids=critical_ids, label=plain))

    # the rule by the p-value
    pstep = trace.step("ts.pvalue", phase)
    pstep.title = text("ts.step.pvalue")
    pstep.concept("p-valeur")
    pstep.add(paragraph("ts.pvalue.intro"))
    p = law.p_value(statistic, side)
    observed = rf"\lvert {statistic_name}_{{\mathrm{{obs}}}} \rvert" if side == "two" else rf"{statistic_name}_{{\mathrm{{obs}}}}"
    definition = {"two": rf"p = 2 \min\left(P({variable} \le {statistic_name}_{{\mathrm{{obs}}}}),\, P({variable} \ge {statistic_name}_{{\mathrm{{obs}}}})\right)" if asym else rf"p = P(\lvert {variable} \rvert \ge {observed})", "gt": rf"p = P({variable} \ge {observed})", "lt": rf"p = P({variable} \le {observed})"}[side]
    pstep.add(math(definition))
    if asym:
        pstep.add(callout("remark", "ts.pvalue.twotails"))
    tiny = _small(p, dec)
    threshold = Rational(1, 10**dec.work)
    if tiny:
        p_id = pstep.value(p, "ts_pvalue", derivation=rf"{definition} \approx {N(p, 3)}", latex=dec.rounded(threshold)[0], concepts=("p-valeur",))
        pstep.add(math(rf"p < {trace.ref(p_id)}", [p_id]))
    else:
        p_id = dec.value(pstep, p, "ts_pvalue", rf"{definition} {dec.tail(p)}", concepts=("p-valeur",))
        pstep.add(math(rf"p {dec.shown(trace, p_id)}", [p_id]))
    by_p = float(N(p, 30)) < float(alpha)
    pstep.add(math(rf"p \; {'<' if by_p else r'\ge'} \; \alpha = {trace.ref(alpha_id)}", [p_id, alpha_id]))
    pstep.add(paragraph("ts.pvalue.reject" if by_p else "ts.pvalue.keep"))
    if by_p != by_critical:  # only possible at the very edge of the rounding: said, never hidden
        pstep.add(callout("warning", "ts.pvalue.edge"))
    reject = by_critical
    return Decision(reject, by_critical, by_p, criticals, critical_ids, p, p_id, alpha_id, {"risk": risk, "critical": critical, "pvalue": pstep})


def conclusion_lead(decision: Decision) -> dict:
    """The decision as a sentence, before the page's conclusion in context."""
    if decision.reject:
        return result("ts.conclusion.reject", "result", alpha=val(decision.alpha_id))
    return result("ts.conclusion.keep", alpha=val(decision.alpha_id))


def decision_questions(decision: Decision) -> list[dict]:
    """The three checkpoints every test page shares after the statistic: critical value, p-value, decision."""
    steps = decision.steps
    return [
        {"id": "critical", "kind": "ts.critical", "stepId": steps["risk"].id, "answerType": "number", "prompt": text("ts.q.critical"), "decomposes": False},
        {"id": "pvalue", "kind": "ts.pvalue", "stepId": steps["pvalue"].id, "answerType": "number", "prompt": text("ts.q.pvalue"), "decomposes": False},
        {"id": "decision", "kind": "ts.decision", "stepId": steps["critical"].id, "answerType": "choice", "prompt": text("ts.q.decision"),
         "options": [{"id": "reject", "key": "ts.q.opt.reject"}, {"id": "keep", "key": "ts.q.opt.keep"}], "decomposes": False},
    ]


# ---------- practice ----------


def check_statistic(answer: dict, expected: Expr, *, note: str, traps: list[tuple[Expr, str]] | None = None) -> dict:
    """The statistic, graded at two decimals (the course writes three or four): the sign is part of the answer."""
    return series.check_number(answer, expected, note=note, traps=[(-expected, "ts.check.sign"), *(traps or [])])


def check_critical(answer: dict, law: NullLaw, alpha: Rational, side: str) -> dict:
    """The critical value: a two-sided test is answered with the positive bound; the usual confusions have their note."""
    bound = law.critical(alpha, side)[-1]
    traps = []
    if law.symmetric:
        if side == "two":
            traps.append((law.upper_quantile(alpha), "ts.check.critical.sides"))
        else:
            wrong = law.upper_quantile(alpha / 2)
            traps.append((wrong if side == "gt" else -wrong, "ts.check.critical.sides"))
    return series.check_number(answer, bound, note="ts.check.critical", traps=traps)


def check_pvalue(answer: dict, law: NullLaw, statistic: Expr, side: str) -> dict:
    expected = law.p_value(statistic, side)
    traps = [(1 - expected, "ts.check.pvalue.complement")]
    if law.symmetric:
        if side == "two":
            traps.append((expected / 2, "ts.check.pvalue.halved"))
        else:
            traps.append((2 * expected, "ts.check.pvalue.doubled"))
    return pb.check_probability(answer, expected, note="ts.check.pvalue", traps=traps)


def check_decision(answer: dict, reject: bool) -> dict:
    picked = str(answer.get("choice", ""))
    if picked not in ("reject", "keep"):
        raise InvalidInput("ts.check.choice", field="choice")
    if (picked == "reject") == reject:
        return series.verdict("correct")
    return series.verdict("incorrect", "ts.check.decision.reject" if reject else "ts.check.decision.keep")
