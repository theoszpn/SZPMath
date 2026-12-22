"""Test de normalité de Jarque-Bera (SPEC §11.4, §12.5): is a series compatible with a normal population?

From the centred moments with divisor `n` (skewness `S`, kurtosis `K`), the statistic
`JB = n/6 (S² + (K − 3)²/4)` follows a khi-deux law with two degrees of freedom under `H_0`; the rest
(critical value, p-value, decision) is the shared layer of `methods/tests.py`. The solver returns data only.
"""

from __future__ import annotations

from sympy import Expr, Rational, exp, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import serie as series
from ...methods import tests as ts
from ...methods.decimales import Decimals
from ...methods.kept import plain as _plain
from ...methods.serie import Serie
from ...trace.model import Trace, callout, math, paragraph, result, text

PAGE = "normalite"
SMALL = 30
LAW = ts.NullLaw("khi2", (2,))


def coefficients(serie: Serie) -> tuple[Expr, Expr]:
    """`S = m_3 / m_2^{3/2}` and `K = m_4 / m_2²` (the kurtosis, not the excess), divisor `n`."""
    m2 = serie.central_moment(2)
    return serie.central_moment(3) / sqrt(m2) ** 3, serie.central_moment(4) / m2**2


def statistic(serie: Serie) -> Expr:
    s, k = coefficients(serie)
    return Rational(serie.n, 6) * (s**2 + (k - 3) ** 2 / 4)


def _echo(input: dict, serie: Serie) -> dict:
    return series.echo(input, serie, alpha=str(input.get("alpha") or ""))


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    serie = series.parse_serie(input)
    alpha = ts.parse_alpha(input.get("alpha"))
    dec = Decimals(options)
    trace = Trace(PAGE, _echo(input, serie), options.get("locale", "fr"))
    series.statement(trace, serie, dec)

    trace.phase("model", "no.phase.model")
    step = trace.step("no.hypotheses", "model")
    step.title = text("no.step.hypotheses")
    step.concept("test-de-normalite", "hypothese-nulle", "hypothese-alternative")
    step.add(paragraph("no.hyp.intro"), math(r"\begin{cases} H_0 : \text{la population est normale} \\ H_1 : \text{la population n'est pas normale} \end{cases}"),
             paragraph("no.hyp.idea"))
    step.add(series.diagram(serie))
    if serie.n < SMALL:
        step.add(callout("warning", "no.condition.small"))
    if serie.classes:
        step.add(callout("remark", "no.condition.classes"))

    trace.phase("moments", "no.phase.moments")
    mean_step = trace.step("no.mean", "moments")
    mean_step.title = text("no.step.mean")
    mean_step.concept("moyenne")
    mean_step.add(math(series.mean_formula(serie)))
    mean = series.mean_value(mean_step, dec, serie)
    mean_step.add(math(rf"\bar x {dec.shown(trace, mean.id)}", [mean.id]))

    m2v = serie.central_moment(2)
    if m2v == 0:
        step = trace.step("no.constant", "moments")
        step.title = text("no.step.constant")
        step.add(callout("warning", "no.constant"))
        trace.conclusion = [result("no.conclusion.constant")]
        trace.summary = {"n": serie.n, "constant": True}
        return trace.to_dict()

    mark = "c_i" if serie.classes else "x_i"
    mom = trace.step("no.moments", "moments")
    mom.title = text("no.step.moments")
    mom.concept("moment-centre", "variance")
    mom.add(paragraph("no.moments.intro"), math(rf"m_k = \frac{{1}}{{n}}\sum n_i({mark} - \bar x)^k"))
    ids = {}
    for k in (2, 3, 4):
        value = serie.central_moment(k)
        derivation = rf"m_{k} = \frac{{{dec.exact(value * serie.n)}}}{{{serie.n}}} {dec.tail(value)}"
        ids[k] = dec.value(mom, value, "variance" if k == 2 else "fo_moment", derivation, concepts=("moment-centre",))
        mom.add(math(rf"m_{k} {dec.shown(trace, ids[k])}", [ids[k]]))

    skew, kurt = coefficients(serie)
    shape = trace.step("no.shape", "moments")
    shape.title = text("no.step.shape")
    shape.concept("asymetrie", "aplatissement")
    s_id = dec.value(shape, skew, "fo_coefficient", rf"S = \frac{{m_3}}{{m_2^{{3/2}}}} = \frac{{{trace.ref(ids[3])}}}{{\left({trace.ref(ids[2])}\right)^{{3/2}}}} {dec.tail(skew)}", concepts=("asymetrie",))
    k_id = dec.value(shape, kurt, "fo_coefficient", rf"K = \frac{{m_4}}{{m_2^{{2}}}} = \frac{{{trace.ref(ids[4])}}}{{\left({trace.ref(ids[2])}\right)^2}} {dec.tail(kurt)}", concepts=("aplatissement",))
    shape.add(paragraph("no.shape.skew"), math(rf"S = \frac{{m_3}}{{m_2^{{3/2}}}} {dec.shown(trace, s_id)}", [s_id]),
              paragraph("no.shape.kurt"), math(rf"K = \frac{{m_4}}{{m_2^{{2}}}} {dec.shown(trace, k_id)}", [k_id]),
              paragraph("no.shape.normal"), callout("remark", "no.shape.thresholds"))

    trace.phase("statistic", "no.phase.statistic")
    stat_step = trace.step("no.statistic", "statistic")
    stat_step.title = text("no.step.statistic")
    stat_step.concept("statistique-de-test", "loi-khi2")
    jb = statistic(serie)
    stat_step.add(paragraph("no.stat.intro"),
                  math(r"\mathrm{JB} = \frac{n}{6}\left(S^2 + \frac{(K - 3)^2}{4}\right)"), callout("remark", "no.stat.k"))
    jb_id = dec.value(stat_step, jb, "ts_statistic",
                      rf"\mathrm{{JB}} = \frac{{{serie.n}}}{{6}}\left(\left({trace.ref(s_id)}\right)^2 + \frac{{\left({trace.ref(k_id)} - 3\right)^2}}{{4}}\right) {dec.tail(jb)}",
                      concepts=("statistique-de-test",))
    stat_step.add(paragraph("no.stat.value"), math(rf"\mathrm{{JB}} {dec.shown(trace, jb_id)}", [jb_id]), paragraph("no.stat.law"),
                  math(r"P(\chi^2(2) \ge x) = e^{-x/2}"))

    decision = ts.explain_decision(trace, dec, LAW, jb, jb_id, alpha, "gt", statistic_name=r"\mathrm{JB}")
    closed = exp(-jb / 2)
    decision.steps["pvalue"].add(paragraph("no.pvalue.closed"), math(rf"p = e^{{-\mathrm{{JB}}/2}} \approx e^{{-{dec.rounded(jb / 2)[0]}}} {dec.tail(closed)}"))
    trace.conclusion = [ts.conclusion_lead(decision), result("no.claim.reject" if decision.reject else "no.claim.keep", "rejected" if decision.reject else "result")]
    if serie.n < SMALL:
        trace.conclusion.append(callout("warning", "no.condition.small.conclusion"))
    trace.summary = {
        "n": serie.n, "constant": False, "skewness": _plain(skew), "kurtosis": _plain(kurt), "statistic": _plain(jb),
        "critical": [_plain(c) for c in decision.criticals], "pvalue": _plain(decision.p_value), "reject": decision.reject,
    }
    trace.questions = [
        {"id": "skewness", "kind": "no.skewness", "stepId": shape.id, "answerType": "number", "prompt": text("no.q.skewness"), "decomposes": False},
        {"id": "kurtosis", "kind": "no.kurtosis", "stepId": shape.id, "answerType": "number", "prompt": text("no.q.kurtosis"), "decomposes": False},
        {"id": "jb", "kind": "no.jb", "stepId": stat_step.id, "answerType": "number", "prompt": text("no.q.jb"), "decomposes": False},
        *[q for q in ts.decision_questions(decision) if q["id"] == "decision"],
    ]
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    serie = series.parse_serie(context)
    alpha = ts.parse_alpha(context.get("alpha"))
    if serie.central_moment(2) == 0:
        raise InvalidInput("no.check.unknown", field="kind")
    skew, kurt = coefficients(serie)
    jb = statistic(serie)
    name = kind.split(".", 1)[1]
    if name == "skewness":
        traps = [(-skew, "ts.check.sign")] if skew != 0 else []
        return series.check_number(answer, skew, note="no.check.skewness", traps=[*traps, (serie.central_moment(3) / serie.central_moment(2) ** 2, "no.check.skewness.power")])
    if name == "kurtosis":
        return series.check_number(answer, kurt, note="no.check.kurtosis", traps=[(kurt - 3, "no.check.kurtosis.excess")])
    if name == "jb":
        s2, k3 = skew**2, (kurt - 3) ** 2
        traps = [(Rational(serie.n, 6) * (s2 + k3), "no.check.jb.quarter"), (Rational(serie.n, 24) * (s2 + k3 / 4), "no.check.jb.divisor")]
        return series.check_number(answer, jb, note="no.check.jb", traps=traps)
    if name == "critical":
        return ts.check_critical(answer, LAW, alpha, "gt")
    if name == "pvalue":
        return ts.check_pvalue(answer, LAW, jb, "gt")
    if name == "decision":
        return ts.check_decision(answer, LAW.rejects(jb, LAW.critical(alpha, "gt"), "gt"))
    raise InvalidInput("no.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    return {**series.generate_input(level, seed), "alpha": "0,05"}
