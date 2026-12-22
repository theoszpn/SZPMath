"""Tests de conformité (SPEC §12.5): a mean, a proportion or a Poisson intensity against a reference value.

The course's déroulement end to end: model and conditions, hypotheses, statistic and its law under `H_0`,
then the decision by the critical value and by the p-value (the shared steps of `methods/tests.py`) and the
conclusion in context. The solver returns data only; every sentence is a key of the locale.
"""

from __future__ import annotations

import math as _math
import random

from sympy import Expr, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import tests as ts
from ...methods.decimales import Decimals
from ...methods.kept import plain as _plain
from ...parsing import parse_number
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text

PAGE = "tests-conformite"
PARAMS = ("mean", "proportion", "poisson")
KINDS = ("sample", "known")
LARGE = 30
FIVE = 5
SYMBOLS = {"mean": "m", "proportion": "p", "poisson": r"\lambda"}


class Problem:
    def __init__(self, input: dict):
        self.param = str(input.get("param") or "mean")
        if self.param not in PARAMS:
            raise InvalidInput("tc.error.param", field="param")
        n = parse_number(str(input.get("n") or ""), field="n")
        if n != int(n) or n < 2 or n > 10**7:
            raise InvalidInput("tc.error.n", field="n")
        self.n = int(n)
        self.xbar = parse_number(str(input.get("xbar") or ""), field="xbar")
        self.ref = parse_number(str(input.get("ref") or ""), field="ref")
        self.kind = str(input.get("kind") or "sample")
        self.spread: Expr | None = None
        if self.param == "mean":
            if self.kind not in KINDS:
                raise InvalidInput("tc.error.kind", field="kind")
            self.spread = parse_number(str(input.get("s") or ""), field="s")
            if self.spread <= 0:
                raise InvalidInput("tc.error.spread", field="s")
        elif self.param == "proportion":
            if not 0 < self.ref < 1:
                raise InvalidInput("tc.error.p0", field="ref")
            if not 0 <= self.xbar <= 1:
                raise InvalidInput("tc.error.phat", field="xbar")
        else:
            if self.ref <= 0:
                raise InvalidInput("tc.error.lambda0", field="ref")
            if self.xbar < 0:
                raise InvalidInput("tc.error.mean_count", field="xbar")
        self.alpha = ts.parse_alpha(input.get("alpha"))
        self.side = ts.parse_side(input.get("side"))

    @property
    def student(self) -> bool:
        return self.param == "mean" and self.kind == "sample" and self.n <= LARGE

    @property
    def law(self) -> ts.NullLaw:
        return ts.NullLaw("student", (self.n - 1,)) if self.student else ts.NullLaw("normal")

    @property
    def se(self) -> Expr:
        if self.param == "mean":
            return self.spread / sqrt(self.n)
        if self.param == "proportion":
            return sqrt(self.ref * (1 - self.ref) / self.n)
        return sqrt(self.ref / self.n)

    @property
    def statistic(self) -> Expr:
        return (self.xbar - self.ref) / self.se

    @property
    def warning(self) -> str | None:
        """The condition of the model that is not met, as the key of a warning."""
        if self.param == "mean":
            return "tc.condition.small" if self.n <= LARGE else None
        if self.param == "proportion":
            return "tc.condition.proportion" if self.n * self.ref < FIVE or self.n * (1 - self.ref) < FIVE else None
        return "tc.condition.poisson" if self.n <= LARGE else None


def _echo(input: dict) -> dict:
    keys = ("param", "n", "xbar", "s", "ref", "kind", "alpha", "side")
    return {key: str(input.get(key) or "") for key in keys}


def _model_step(trace: Trace, problem: Problem, dec: Decimals):
    step = trace.step("tc.model", "model")
    step.title = text("tc.step.model")
    step.concept("test-de-conformite", "moyenne-empirique")
    step.add(paragraph(f"tc.model.{problem.param}", n=plain(problem.n), xbar=tex(dec.exact(problem.xbar)), ref=tex(dec.exact(problem.ref))))
    if problem.param == "mean":
        step.add(paragraph(f"tc.law.{problem.kind}.{'small' if problem.n <= LARGE else 'large'}"))
    if problem.warning:
        step.add(callout("warning", problem.warning))
    return step


def _hypotheses_step(trace: Trace, problem: Problem, dec: Decimals):
    step = trace.step("tc.hypotheses", "model")
    step.title = text("tc.step.hypotheses")
    step.concept("hypothese-nulle", "hypothese-alternative", "test-unilateral-bilateral")
    symbol = SYMBOLS[problem.param]
    h0, h1 = ts.hypotheses(symbol, dec.exact(problem.ref), problem.side)
    step.add(paragraph("tc.hyp.intro"), math(rf"\begin{{cases}} {h0} \\ {h1} \end{{cases}}"))
    step.add(paragraph(f"tc.hyp.side.{problem.side}"))
    step.add(callout("remark", "tc.hyp.asymmetry"))
    return step


def _statistic_step(trace: Trace, problem: Problem, dec: Decimals):
    trace.phase("statistic", "tc.phase.statistic")
    step = trace.step("tc.statistic", "statistic")
    step.title = text("tc.step.statistic")
    step.concept("statistique-de-test", "ecart-type-moyenne")
    law = problem.law
    step.add(paragraph(f"tc.stat.intro.{'student' if problem.student else 'normal'}", law=tex(law.law_latex)))
    letter = "T" if problem.student else "Z"
    formulas = {
        "mean": rf"{letter} = \frac{{\overline{{X}} - m_0}}{{S / \sqrt{{n}}}}",
        "proportion": rf"{letter} = \frac{{\overline{{X}} - p_0}}{{\sqrt{{p_0 (1 - p_0) / n}}}}",
        "poisson": rf"{letter} = \frac{{\overline{{X}} - \lambda_0}}{{\sqrt{{\lambda_0 / n}}}}",
    }
    step.add(math(formulas[problem.param]))
    step.add(callout("remark", f"tc.stat.note.{problem.param}"))
    se = problem.se
    inside = {
        "mean": rf"\frac{{{dec.exact(problem.spread)}}}{{\sqrt{{{problem.n}}}}}",
        "proportion": rf"\sqrt{{\frac{{{dec.exact(problem.ref)} \times {dec.exact(1 - problem.ref)}}}{{{problem.n}}}}}",
        "poisson": rf"\sqrt{{\frac{{{dec.exact(problem.ref)}}}{{{problem.n}}}}}",
    }[problem.param]
    se_id = dec.value(step, se, "ts_se", rf"{inside} {dec.tail(se)}", concepts=("ecart-type-moyenne",))
    step.add(paragraph("tc.stat.se"), math(rf"\sigma_0 {dec.shown(trace, se_id)}", [se_id]))
    stat = problem.statistic
    name = letter.lower()
    stat_id = dec.value(step, stat, "ts_statistic", rf"{name}_{{\mathrm{{obs}}}} = \frac{{{dec.exact(problem.xbar)} - {dec.exact(problem.ref)}}}{{{trace.ref(se_id)}}} {dec.tail(stat)}", concepts=("statistique-de-test",))
    step.add(paragraph("tc.stat.value"), math(rf"{name}_{{\mathrm{{obs}}}} {dec.shown(trace, stat_id)}", [stat_id]))
    return step, stat_id, name


def _claim(problem: Problem, dec: Decimals, reject: bool) -> dict:
    key = f"tc.claim.{problem.param}.{problem.side}.{'reject' if reject else 'keep'}"
    return result(key, "rejected" if reject else "result", ref=tex(dec.exact(problem.ref)))


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = Problem(input)
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input), options.get("locale", "fr"))
    spread = [("s" if problem.kind == "sample" else r"\sigma", dec.exact(problem.spread))] if problem.param == "mean" else []
    center = {"mean": r"\bar x", "proportion": r"\hat p", "poisson": r"\bar x"}[problem.param]
    given = [("n", str(problem.n)), (center, dec.exact(problem.xbar)), *spread, (f"{SYMBOLS[problem.param]}_0", dec.exact(problem.ref)), (r"\alpha", dec.exact(problem.alpha))]
    trace.intro.extend([paragraph("tc.givens"), ts.givens(given)])
    trace.phase("model", "tc.phase.model")
    _model_step(trace, problem, dec)
    _hypotheses_step(trace, problem, dec)
    stat_step, stat_id, name = _statistic_step(trace, problem, dec)
    decision = ts.explain_decision(trace, dec, problem.law, problem.statistic, stat_id, problem.alpha, problem.side, statistic_name=name)
    trace.conclusion = [ts.conclusion_lead(decision), _claim(problem, dec, decision.reject)]
    if problem.warning:
        trace.conclusion.append(callout("warning", f"{problem.warning}.conclusion"))
    trace.summary = {
        "law": problem.law.kind,
        "statistic": _plain(problem.statistic),
        "critical": [_plain(c) for c in decision.criticals],
        "pvalue": _plain(decision.p_value),
        "reject": decision.reject,
    }
    trace.questions = [
        {"id": "statistic", "kind": "tc.statistic", "stepId": stat_step.id, "answerType": "number", "prompt": text("tc.q.statistic"), "decomposes": False},
        *ts.decision_questions(decision),
    ]
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = Problem(context)
    name = kind.split(".", 1)[1]
    if name == "statistic":
        traps = []
        if problem.param == "mean":
            traps.append(((problem.xbar - problem.ref) / problem.spread, "tc.check.statistic.root"))
        if problem.param == "proportion":
            phat = problem.xbar
            if 0 < phat < 1:
                traps.append(((phat - problem.ref) / sqrt(phat * (1 - phat) / problem.n), "tc.check.statistic.estimated"))
        return ts.check_statistic(answer, problem.statistic, note="tc.check.statistic", traps=traps)
    if name == "critical":
        return ts.check_critical(answer, problem.law, problem.alpha, problem.side)
    if name == "pvalue":
        return ts.check_pvalue(answer, problem.law, problem.statistic, problem.side)
    if name == "decision":
        criticals = problem.law.critical(problem.alpha, problem.side)
        return ts.check_decision(answer, problem.law.rejects(problem.statistic, criticals, problem.side))
    raise InvalidInput("tc.check.unknown", field="kind")


def _french(value: float, digits: int) -> str:
    return str(round(value, digits)).replace(".", ",")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    rng = random.Random(seed * 7919 + level)
    alpha = rng.choice(["0,05", "0,05", "0,01", "0,10"])
    side = "two" if level == 1 else rng.choice(["two", "lt", "gt"])
    shift = rng.choice([-3.1, -2.4, -1.2, -0.6, 0.5, 1.1, 1.8, 2.6, 3.3])
    param = "mean" if level == 1 else rng.choice(PARAMS)
    if param == "mean":
        ref = rng.choice([10, 20, 50, 100, 250])
        s = rng.choice([2, 4, 5, 8, 10])
        small = level == 3
        n = rng.choice([9, 12, 16, 20, 25]) if small else rng.choice([36, 49, 64, 100, 144])
        xbar = ref + shift * s / _math.sqrt(n)
        return {"param": "mean", "n": str(n), "xbar": _french(xbar, 2), "s": str(s), "ref": str(ref), "kind": "sample", "alpha": alpha, "side": side}
    if param == "proportion":
        p0 = rng.choice([0.1, 0.2, 0.3, 0.5])
        n = rng.choice([100, 200, 400])
        xbar = min(max(p0 + shift * _math.sqrt(p0 * (1 - p0) / n), 0.001), 0.999)
        return {"param": "proportion", "n": str(n), "xbar": _french(xbar, 3), "s": "", "ref": _french(p0, 2), "kind": "sample", "alpha": alpha, "side": side}
    lam = rng.choice([1, 2, 3, 4, 1.5])
    n = rng.choice([50, 100, 200])
    xbar = max(lam + shift * _math.sqrt(lam / n), 0.01)
    return {"param": "poisson", "n": str(n), "xbar": _french(xbar, 3), "s": "", "ref": _french(lam, 2), "kind": "sample", "alpha": alpha, "side": side}
