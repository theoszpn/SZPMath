"""Inférence sur la régression (SPEC §11.7, §12.7), a bonus chapter.

After the least squares estimate: the estimated variance of the errors, the standard errors and
`t` statistics of the coefficients against the Student quantile, the global Fisher test, the test
of `r` with one variable, and Jarque-Bera on the residuals. Level 5 %. Everything is exact; the
quantiles are symbolic (`methods/quantiles`). The solver returns data only.
"""

from __future__ import annotations

from dataclasses import dataclass

from sympy import Expr, Integer, Matrix, N, Rational, log, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import descriptive, moindres_carres, qualite
from ...methods.decimales import Decimals, grade
from ...methods.descriptive import TIMES, number, total
from ...methods.quantiles import FisherQuantile, StudentQuantile
from ...parsing import parse_number, parse_table
from ...trace.figures import cell, table, words
from ...trace.matrices import Grid, matrices
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val
from . import regression_multiple

PAGE = "inference-regression"
MAX_VARIABLES = 3
MAX_ROWS = 15
STUDENT = Rational(975, 1000)
FISHER = Rational(95, 100)
NORMAL_LIMIT = -2 * log(Rational(5, 100))  # the 0,95 quantile of a chi-square with 2 degrees of freedom: 5,99


@dataclass
class Problem:
    p: int
    rows: list[list[Rational]]

    @property
    def n(self) -> int:
        return len(self.rows)

    @property
    def names(self) -> list[str]:
        return ["x"] if self.p == 1 else [f"x_{j + 1}" for j in range(self.p)]


def _parse(input: dict) -> Problem:
    try:
        p = int(input.get("variables", 1))
    except (TypeError, ValueError) as exc:
        raise InvalidInput("ir.error.variables", field="variables") from exc
    if not 1 <= p <= MAX_VARIABLES:
        raise InvalidInput("ir.error.variables", field="variables")
    rows = parse_table(input.get("data"), p + 1, "data", min_rows=p + 2, max_rows=MAX_ROWS)
    return Problem(p, rows)


def _positive(expr: Expr) -> bool:
    return bool(N(expr, 30) > 0)


def _reference(problem: Problem) -> dict:
    """The exact results without a trace. `beta` is None when `X^TX` is not invertible; `sigma2` is then None too."""
    n, p = problem.n, problem.p
    x = Matrix([[Integer(1), *row[:-1]] for row in problem.rows])
    y = Matrix([[row[-1]] for row in problem.rows])
    xtx = x.T * x
    out: dict = {"beta": None, "sigma2": None, "errors": None, "t2": None, "f": None}
    if xtx.det(method="berkowitz") == 0:
        return out
    inverse = xtx.inv()
    beta = list(inverse * (x.T * y))
    residuals = list(y - x * Matrix(beta))
    sse = sum((e**2 for e in residuals), Integer(0))
    mean = sum(list(y), Integer(0)) / n
    sst = sum(((v - mean) ** 2 for v in y), Integer(0))
    out.update(beta=beta, sigma2=sse / (n - p - 1), sse=sse, sst=sst)
    if sse != 0:
        out["errors"] = [sqrt(out["sigma2"] * inverse[j, j]) for j in range(p + 1)]
        out["t2"] = [b**2 / (out["sigma2"] * inverse[j, j]) for j, b in enumerate(beta)]
        if sst != 0:
            out["f"] = ((sst - sse) / p) / (sse / (n - p - 1))
    return out


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    n, p = problem.n, problem.p
    freedom = n - p - 1
    dec = Decimals(options)
    trace = Trace(PAGE, {"variables": p, "data": input["data"]}, options.get("locale", "fr"))
    series = descriptive.columns(trace, dec, [*problem.names, "y"], problem.rows)
    xs, y = series[:-1], series[-1]
    data_rows = [[cell(str(i + 1)), *[cell(trace.ref(s.ids[i])) for s in series]] for i in range(n)]
    trace.intro = [
        paragraph("ir.intro", n=plain(n), count=plain(p)),
        table([cell("i"), *[cell(descriptive.indexed(s.name)) for s in series]], data_rows),
        callout("hors-programme", "ir.bonus"),
    ]

    # ----- the estimate, folded: it is the matter of the régression multiple page -----
    phase = trace.phase("estimation", "ir.phase.estimation")
    step = trace.step("ir.estimate", phase)
    step.title = text("ir.step.estimate")
    step.concept("moindres-carres", "equations-normales")
    details = step.child("ir.details")
    details.title = text("ir.step.details")
    details.collapsed = True
    details.concept("forme-matricielle")
    x_grid, y_grid = moindres_carres.design(trace, dec, xs, y)
    xtx, xty = moindres_carres.normal(details, dec, x_grid, y_grid, xs)
    details.add(matrices("X^TX =", xtx.item(), r"\qquad X^TY =", xty.item()))
    inverted = moindres_carres.invert(details, dec, xtx)
    inverse = inverted["inverse"]
    trace.summary = {"n": n, "p": p, "invertible": inverse is not None, "sigma2": None, "decisions": None, "global": None, "normal": None}
    if inverse is None:
        step.add(callout("warning", "ir.singular"))
        trace.conclusion = [result("ir.conclusion.singular", tone="rejected")]
        return trace.to_dict()
    betas = moindres_carres.coefficients(details, dec, inverse, xty)
    values = [b.value for b in betas]
    beta_grid = Grid(trace, [[b.value] for b in betas], [[b.id] for b in betas])
    equation = qualite.equation(dec, values, [s.name for s in xs])
    details.add(matrices(r"\hat\beta = \left(X^TX\right)^{-1} X^TY =", beta_grid.item()))
    step.add(paragraph("ir.estimate.intro"), math(equation))

    step = trace.step("ir.residuals", phase)
    step.title = text("ir.step.residuals")
    step.concept("residu", "somme-des-carres")
    step.add(paragraph("ir.residuals.intro"))
    fit = qualite.fitted(step, dec, values, xs, y)
    qualite.residual_check(step, fit)
    sse = fit.sse.value

    # ----- the variance of the errors -----
    phase = trace.phase("tests", "ir.phase.tests")
    step = trace.step("ir.sigma", phase)
    step.title = text("ir.step.sigma")
    step.concept("erreur-standard")
    sigma2 = sse / freedom
    sigma_id = dec.value(step, sigma2, "variance", rf"\hat\sigma^2 = \frac{{SSE}}{{n - p - 1}} = \frac{{{dec.exact(sse)}}}{{{n} - {p} - 1}} {dec.tail(sigma2)}", concepts=("erreur-standard",))
    step.add(paragraph("ir.sigma.intro", freedom=plain(freedom)), math(rf"\hat\sigma^2 = \frac{{SSE}}{{n - p - 1}} = \frac{{{trace.ref(fit.sse.id)}}}{{{freedom}}} {dec.shown(trace, sigma_id)}", [fit.sse.id, sigma_id]))
    trace.summary["sigma2"] = str(sigma2)
    questions = [{"id": "sigma", "kind": "ir.sigma", "stepId": step.id, "answerType": "number", "prompt": text("ir.q.sigma"), "decomposes": False}]
    if sse == 0:
        step.add(callout("warning", "ir.perfect"))
        trace.conclusion = [result("ir.conclusion.perfect", tone="rejected")]
        trace.questions = questions
        return trace.to_dict()

    # ----- standard errors and t -----
    step = trace.step("ir.errors", phase)
    step.title = text("ir.step.errors")
    step.concept("erreur-standard", "test-de-student")
    errors, statistics, rows = [], [], []
    for j in range(p + 1):
        c = inverse.rows[j][j]
        error = sqrt(sigma2 * c)
        t = values[j] / error
        error_id = dec.value(step, error, "std_error", rf"s\left(\hat\beta_{j}\right) = \sqrt{{\hat\sigma^2\,c_{{{j}{j}}}}} = \sqrt{{{dec.exact(sigma2)}{TIMES}{number(dec, c)}}} {dec.tail(error)}", concepts=("erreur-standard",))
        t_id = dec.value(step, t, "t_statistic", rf"t_{j} = \frac{{\hat\beta_{j}}}{{s\left(\hat\beta_{j}\right)}} = \frac{{{dec.exact(values[j])}}}{{{dec.rounded(error)[0]}}} {dec.tail(t)}", concepts=("test-de-student",))
        errors.append((error_id, error))
        statistics.append((t_id, t))
        rows.append([cell(rf"\beta_{j}"), cell(trace.ref(betas[j].id)), cell(trace.ref(inverse.ids[j][j])), cell(trace.ref(error_id)), cell(trace.ref(t_id))])
    step.add(paragraph("ir.errors.intro"),
             math(r"s\left(\hat\beta_j\right) = \sqrt{\hat\sigma^2 \left[\left(X^TX\right)^{-1}\right]_{jj}} \qquad t_j = \frac{\hat\beta_j}{s\left(\hat\beta_j\right)}"),
             table([words("ir.head.coefficient"), words("ir.head.estimate"), cell(r"c_{jj}"), words("ir.head.error"), cell("t_j")], rows))
    errors_step = step

    step = trace.step("ir.student", phase)
    step.title = text("ir.step.student")
    step.concept("test-de-student", "hypothese-nulle")
    quantile = StudentQuantile(STUDENT, Integer(freedom))
    three = Decimals({"rounding": 3})  # quantiles are read as in a table, at three decimals
    q_id = three.value(step, quantile, "quantile", final=True, concepts=("test-de-student",))
    step.add(paragraph("ir.student.intro"), math(rf"H_0 : \beta_j = 0 \qquad t_{{0{{,}}975}}({freedom}) {dec.shown(trace, q_id)}", [q_id]))
    decisions = []
    for j in range(p + 1):
        t_id, t = statistics[j]
        rejected = _positive(t**2 - quantile**2)
        decisions.append(rejected)
        side = r">" if rejected else r"\leq"
        step.add(math(rf"\left|t_{j}\right| = \left|{trace.ref(t_id)}\right| {side} {trace.ref(q_id)}", [t_id, q_id]),
                 paragraph(("ir.student.reject" if rejected else "ir.student.keep") + (".constant" if j == 0 else ""), j=tex(rf"\beta_{j}"), name=tex(problem.names[j - 1] if j else "x")))
    step.add(callout("remark", "ir.student.meaning"))
    student_step = step
    trace.summary["decisions"] = decisions

    # ----- the model as a whole -----
    mean = sum(y.values, Integer(0)) / n
    sst = sum(((v - mean) ** 2 for v in y.values), Integer(0))
    global_step = None
    significant = None
    if sst != 0:
        step = trace.step("ir.fisher", phase)
        step.title = text("ir.step.fisher")
        step.concept("test-de-fisher", "hypothese-nulle", "somme-des-carres")
        ssr = sst - sse
        f = (ssr / p) / (sse / freedom)
        sst_id = dec.value(step, sst, "sst", rf"SST = \sum \left(y_i - \bar y\right)^2 {dec.tail(sst)}", concepts=("somme-des-carres",))
        ssr_id = dec.value(step, ssr, "ssr", rf"SSR = SST - SSE = {dec.exact(sst)} - {dec.exact(sse)} {dec.tail(ssr)}", concepts=("somme-des-carres",))
        f_id = dec.value(step, f, "f_statistic", rf"F = \frac{{SSR / p}}{{SSE / (n - p - 1)}} = \frac{{{dec.exact(ssr)} / {p}}}{{{dec.exact(sse)} / {freedom}}} {dec.tail(f)}", concepts=("test-de-fisher",))
        limit = FisherQuantile(FISHER, Integer(p), Integer(freedom))
        limit_id = three.value(step, limit, "quantile", final=True, concepts=("test-de-fisher",))
        significant = _positive(f - limit)
        step.add(paragraph("ir.fisher.intro"),
                 math(rf"SSR = SST - SSE {dec.shown(trace, ssr_id)} \qquad F = \frac{{SSR / p}}{{SSE / (n - p - 1)}} {dec.shown(trace, f_id)}", [sst_id, ssr_id, f_id]),
                 math(rf"F_{{0{{,}}95}}({p}\,;\,{freedom}) {dec.shown(trace, limit_id)}", [limit_id]),
                 math(rf"{trace.ref(f_id)} {'>' if significant else r'\leq'} {trace.ref(limit_id)}", [f_id, limit_id]),
                 paragraph("ir.fisher.reject" if significant else "ir.fisher.keep"))
        if significant and p > 1 and not any(decisions[1:]):
            step.add(callout("warning", "ir.fisher.multicollinear"))
        global_step = step
    trace.summary["global"] = significant

    if p == 1 and sst != 0:
        step = trace.step("ir.correlation", phase)
        step.title = text("ir.step.correlation")
        step.concept("coefficient-de-correlation", "test-de-student")
        r2 = 1 - sse / sst
        r = sqrt(r2) if values[1] >= 0 else -sqrt(r2)
        t_r = statistics[1][1]
        r_id = dec.value(step, r, "correlation", rf"r = \pm\sqrt{{R^2}} = \pm\sqrt{{{dec.exact(r2)}}} {dec.tail(r)}", concepts=("coefficient-de-correlation",))
        t_id = dec.value(step, t_r, "t_statistic", rf"t_r = \frac{{r\sqrt{{n - 2}}}}{{\sqrt{{1 - r^2}}}} = \frac{{{dec.rounded(r)[0]}\sqrt{{{n - 2}}}}}{{\sqrt{{{dec.exact(1 - r2)}}}}} {dec.tail(t_r)}", concepts=("test-de-student",))
        step.add(paragraph("ir.correlation.intro"),
                 math(rf"r {dec.shown(trace, r_id)} \qquad t_r = \frac{{r\sqrt{{n - 2}}}}{{\sqrt{{1 - r^2}}}} {dec.shown(trace, t_id)}", [r_id, t_id]),
                 paragraph("ir.correlation.same", t=val(statistics[1][0])))

    # ----- normality of the residuals -----
    step = trace.step("ir.normality", phase)
    step.title = text("ir.step.normality")
    step.concept("jarque-bera", "residu")
    moments = [sum((e**k for e in fit.residuals), Integer(0)) / n for k in (2, 3, 4)]
    ids = []
    for k, m in zip((2, 3, 4), moments, strict=True):
        ids.append(dec.value(step, m, "moment", rf"m_{k} = \frac{{1}}{{{n}}}\sum e_i^{k} = \frac{{{total([number(dec, e) + f'^{k}' for e in fit.residuals], 4)}}}{{{n}}} {dec.tail(m)}", concepts=("jarque-bera",)))
    m2, m3, m4 = moments
    skew2, kurtosis = m3**2 / m2**3, m4 / m2**2
    skew = sqrt(skew2) if m3 >= 0 else -sqrt(skew2)
    s_id = dec.value(step, skew, "moment", rf"S = \frac{{m_3}}{{m_2^{{3/2}}}} {dec.tail(skew)}", concepts=("jarque-bera",))
    k_id = dec.value(step, kurtosis, "moment", rf"K = \frac{{m_4}}{{m_2^2}} {dec.tail(kurtosis)}", concepts=("jarque-bera",))
    jb = Rational(n, 6) * (skew2 + (kurtosis - 3) ** 2 / 4)
    jb_id = dec.value(step, jb, "jarque_bera", rf"JB = \frac{{{n}}}{{6}}\left({dec.rounded(skew)[0]}^2 + \frac{{\left({dec.rounded(kurtosis)[0]} - 3\right)^2}}{{4}}\right) {dec.tail(jb, True)}", final=True, concepts=("jarque-bera",))
    normal = not _positive(jb - NORMAL_LIMIT)
    limit_id = dec.value(step, NORMAL_LIMIT, "quantile", r"-2\ln 0{,}05 \approx 5{,}99", final=True)
    step.add(paragraph("ir.normality.intro"),
             math(rf"m_2 {dec.shown(trace, ids[0])} \qquad m_3 {dec.shown(trace, ids[1])} \qquad m_4 {dec.shown(trace, ids[2])}", ids),
             math(rf"S = \frac{{m_3}}{{m_2^{{3/2}}}} {dec.shown(trace, s_id)} \qquad K = \frac{{m_4}}{{m_2^2}} {dec.shown(trace, k_id)}", [s_id, k_id]),
             math(rf"JB = \frac{{n}}{{6}}\left(S^2 + \frac{{(K - 3)^2}}{{4}}\right) {dec.shown(trace, jb_id)}", [jb_id]),
             math(rf"{trace.ref(jb_id)} {r'\leq' if normal else '>'} {trace.ref(limit_id)}", [jb_id, limit_id]),
             paragraph("ir.normality.keep" if normal else "ir.normality.reject"))
    step.add(callout("remark", "ir.normality.small"))
    trace.summary["normal"] = normal

    trace.conclusion = [result("ir.conclusion", equation=tex(equation))]
    if significant is not None:
        trace.conclusion.append(paragraph("ir.conclusion.significant" if significant else "ir.conclusion.not_significant"))
    trace.conclusion.append(paragraph("ir.conclusion.normal" if normal else "ir.conclusion.not_normal"))

    choices = [{"id": "reject", "key": "ir.choice.reject"}, {"id": "keep", "key": "ir.choice.keep"}]
    questions.append({"id": "error", "kind": "ir.error", "stepId": errors_step.id, "answerType": "number", "prompt": text("ir.q.error"), "decomposes": False})
    questions.append({"id": "coefficient", "kind": "ir.coefficient", "stepId": student_step.id, "answerType": "choice", "prompt": text("ir.q.coefficient"), "decomposes": False, "options": choices})
    if global_step is not None:
        questions.append({"id": "model", "kind": "ir.model", "stepId": global_step.id, "answerType": "choice", "prompt": text("ir.q.model"), "decomposes": False, "options": choices})
    trace.questions = questions
    return trace.to_dict()


# ---------------------------------------------------------------------------
# Practice: checking and generation
# ---------------------------------------------------------------------------

def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    if wrong:
        out["wrong"] = wrong
    return out


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    reference = _reference(problem)
    dec = Decimals()

    if kind in ("ir.sigma", "ir.error"):
        expected = reference["sigma2"] if kind == "ir.sigma" else (reference["errors"] or [None] * 2)[1]
        if expected is None:
            raise InvalidInput("ir.check.unknown", field="kind")
        verdict, _ = grade(dec, {"value": answer.get("value", "")}, {"value": expected}, field="value")
        if verdict != "incorrect":
            return _verdict(verdict, "ma.check.rounding" if verdict == "valid-alternative" else None)
        given = parse_number(str(answer.get("value", "")), field="value")
        if kind == "ir.sigma" and dec.compare(given, reference["sse"] / problem.n) == "correct":
            return _verdict(verdict, "ir.check.sigma.n", ["value"])
        if kind == "ir.error" and dec.compare(given, expected**2) == "correct":
            return _verdict(verdict, "ir.check.error.square", ["value"])
        return _verdict(verdict, f"ir.check.{kind[3:]}", ["value"])

    if kind in ("ir.coefficient", "ir.model") and reference["t2"] is not None:
        freedom = Integer(problem.n - problem.p - 1)
        if kind == "ir.coefficient":
            rejected = _positive(reference["t2"][1] - StudentQuantile(STUDENT, freedom) ** 2)
        else:
            if reference["f"] is None:
                raise InvalidInput("ir.check.unknown", field="kind")
            rejected = _positive(reference["f"] - FisherQuantile(FISHER, Integer(problem.p), freedom))
        if str(answer.get("choice", "")) == ("reject" if rejected else "keep"):
            return _verdict("correct")
        return _verdict("incorrect", f"ir.check.{kind[3:]}")

    raise InvalidInput("ir.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """The data of a multiple regression exercise: whole coefficients and residuals at the first two levels."""
    source = regression_multiple.generate(level, seed)
    return {"variables": source["variables"], "data": source["data"]}
