"""Dispersion (SPEC §11.4, §12.3): range, quartiles, mean absolute deviations, variance and
standard deviation with both divisors, relative dispersion, box plot with its outliers, and the
winsorised mean.

The solver returns data only.
"""

from __future__ import annotations

from sympy import Abs, Expr, Integer, Rational, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import serie as series
from ...methods.decimales import Decimals, grade
from ...methods.descriptive import Stat, number, total
from ...methods.kept import plain as _plain
from ...methods.serie import Serie, class_latex
from ...parsing import parse_number
from ...trace.charts import box
from ...trace.figures import cell, table, words
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "dispersion"
DEFAULT_ALPHA = Rational(5)
FENCE = Rational(3, 2)


def _alpha(input: dict) -> Rational:
    typed = str(input.get("alpha") or "").strip()
    if not typed:
        return DEFAULT_ALPHA
    value = parse_number(typed, field="alpha")
    if not 0 <= value < 50:
        raise InvalidInput("dp.error.alpha", field="alpha")
    return value


def _mean_deviation(serie: Serie, centre: Rational) -> Rational:
    """The mean of the absolute deviations from `centre`."""
    return serie.weighted(lambda v: Abs(v - centre)) / serie.n


def _ends(serie: Serie) -> tuple[Rational, Rational]:
    if serie.classes:
        return serie.bounds[0][0], serie.bounds[-1][1]
    return serie.values[0], serie.values[-1]


def _fences(serie: Serie) -> tuple[Rational, Rational]:
    q1, q3 = serie.quartile(1), serie.quartile(3)
    return q1 - FENCE * (q3 - q1), q3 + FENCE * (q3 - q1)


def _outliers(serie: Serie) -> list[int]:
    """The rows strictly outside the fences; classes have none."""
    if serie.classes:
        return []
    low, high = _fences(serie)
    return [i for i, v in enumerate(serie.values) if v < low or v > high]


def _weighted_latex(counts: list[int], shown: list[str]) -> str:
    return total([s if c == 1 else rf"{c} \times {s}" for s, c in zip(shown, counts, strict=True)])


def _difference(dec: Decimals, a: Expr, b: Expr) -> str:
    return rf"{dec.exact(a)} - {number(dec, b)}"


def _new_step(trace: Trace, name: str, phase: str, *concepts: str) -> Step:
    step = trace.step(f"dp.{name}", phase)
    step.title = text(f"dp.step.{name}")
    step.concept(*concepts)
    return step


def _value(step: Step, dec: Decimals, value: Expr, derivation: str, concept: str, role: str = "statistic") -> Stat:
    """A final result, its computation closed by its own writing."""
    return Stat(dec.value(step, value, role, f"{derivation} {dec.tail(value, True)}", final=True, concepts=(concept,)), value)


def _equals(trace: Trace, dec: Decimals, name: str, stat: Stat, unit: str = "") -> dict:
    return math(rf"{name} {dec.shown(trace, stat.id)}{unit}", [stat.id])


def _working_table(trace: Trace, serie: Serie, dec: Decimals) -> tuple[Stat, Rational]:
    """The mean and the table of the deviations. Returns the mean and the sum of n_i x_i^2."""
    step = _new_step(trace, "table", "spread", "moyenne", "effectif")
    step.add(paragraph(f"dp.table.mean.{serie.mode}"), math(series.mean_formula(serie)))
    mean = series.mean_value(step, dec, serie)
    step.add(series.mean_line(trace, dec, serie, mean))
    mark = "c_i" if serie.classes else "x_i"
    m = mean.value
    head = [cell(r"\left]a_i ; b_i\right]")] if serie.classes else []
    head += [cell(mark), cell("n_i"), cell(rf"\left|{mark} - \bar x\right|"), cell(rf"\left({mark} - \bar x\right)^2"), cell(rf"n_i {mark}^2")]
    rows = []
    for i, (v, count) in enumerate(zip(serie.values, serie.counts, strict=True)):
        label = [cell(dec.exact(v))]
        if serie.classes:
            a, b = serie.bounds[i]
            centre = dec.value(step, v, "class_centre", rf"c_i = \frac{{{dec.exact(a)} + {number(dec, b)}}}{{2}} = {dec.exact(v)}", style="exact", concepts=("classe",))
            label = [cell(class_latex(dec, a, b)), cell(trace.ref(centre))]
        gap = dec.value(step, Abs(v - m), "statistic", rf"\left|{_difference(dec, v, m)}\right| {dec.tail(Abs(v - m))}")
        square = dec.value(step, (v - m) ** 2, "statistic", rf"\left({_difference(dec, v, m)}\right)^2 {dec.tail((v - m) ** 2)}")
        product = dec.value(step, count * v**2, "product", rf"{count} \times {number(dec, v)}^2 = {dec.exact(count * v**2)}", style="exact")
        rows.append([*label, cell(str(count)), cell(trace.ref(gap)), cell(trace.ref(square)), cell(trace.ref(product))])
    totals = []
    for name, term, shown in (
        (rf"\sum n_i \left|{mark} - \bar x\right|", lambda v: Abs(v - m), lambda v: rf"\left|{_difference(dec, v, m)}\right|"),
        (rf"\sum n_i \left({mark} - \bar x\right)^2", lambda v: (v - m) ** 2, lambda v: rf"\left({_difference(dec, v, m)}\right)^2"),
        (rf"\sum n_i {mark}^2", lambda v: v**2, lambda v: rf"{number(dec, v)}^2"),
    ):
        value = serie.weighted(term)
        written = _weighted_latex(serie.counts, [shown(v) for v in serie.values])
        totals.append((value, dec.value(step, value, "sum", rf"{name} = {written} {dec.tail(value)}")))
    empty = [cell("")] if serie.classes else []
    rows.append([words("sd.total"), *empty, cell(str(serie.n)), *[cell(trace.ref(vid)) for _, vid in totals]])
    step.add(table(head, rows, [{"row": len(rows) - 1, "role": "result"}]), paragraph("dp.table.totals"))
    return mean, totals[2][0]


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    serie = series.parse_serie(input)
    alpha = _alpha(input)
    dec = Decimals(options)
    trace = Trace(PAGE, series.echo(input, serie, alpha=str(input.get("alpha") or "")), options.get("locale", "fr"))
    series.statement(trace, serie, dec)
    mark = "c_i" if serie.classes else "x_i"
    n = serie.n

    # ----- position and spread -----
    trace.phase("spread", "dp.phase.spread")
    mean, squares = _working_table(trace, serie, dec)

    step = _new_step(trace, "range", "spread", "etendue")
    low, high = _ends(serie)
    spread = _value(step, dec, high - low, rf"E = x_{{\max}} - x_{{\min}} = {_difference(dec, high, low)}", "etendue")
    step.add(paragraph("dp.range.classes" if serie.classes else "dp.range.values"), _equals(trace, dec, r"E = x_{\max} - x_{\min}", spread),
             callout("remark", "dp.range.sensitive"))

    step = _new_step(trace, "quartiles", "spread", "quartile", "mediane")
    step.add(paragraph("dp.quartiles.classes" if serie.classes else "dp.quartiles.halves"))
    q1 = series.quartile_value(step, dec, serie, 1)
    median = series.median_value(step, dec, serie)
    q3 = series.quartile_value(step, dec, serie, 3)
    step.add(callout("alternative", "dp.quartiles.other"))
    quartile_step = step

    step = _new_step(trace, "iqr", "spread", "ecart-interquartile")
    iqr = _value(step, dec, q3.value - q1.value, rf"IQR = Q_3 - Q_1 = {_difference(dec, q3.value, q1.value)}", "ecart-interquartile")
    step.add(_equals(trace, dec, r"IQR = Q_3 - Q_1", iqr), paragraph("dp.iqr.reading", q1=val(q1.id), q3=val(q3.id), iqr=val(iqr.id)))

    # ----- deviations -----
    trace.phase("deviations", "dp.phase.deviations")
    step = _new_step(trace, "absolute", "deviations", "ecart-absolu-moyen", "ecart-absolu-median")
    deviations = []
    for key, name, centre, symbol, concept in (
        ("mean", "e", mean.value, r"\bar x", "ecart-absolu-moyen"),
        ("median", "e'", median.value, "M_e", "ecart-absolu-median"),
    ):
        written = _weighted_latex(serie.counts, [rf"\left|{_difference(dec, v, centre)}\right|" for v in serie.values])
        stat = _value(step, dec, _mean_deviation(serie, centre), rf"{name} = \frac{{{written}}}{{{n}}}", concept)
        deviations.append(stat)
        step.add(paragraph(f"dp.absolute.{key}"), _equals(trace, dec, rf"{name} = \frac{{1}}{{n}}\sum n_i \left|{mark} - {symbol}\right|", stat))
    e, e_median = deviations
    step.add(callout("alternative", "dp.absolute.other"))

    step = _new_step(trace, "variance", "deviations", "variance", "formule-de-koenig", "variance-corrigee")
    step.add(paragraph("dp.variance.definition"), math(rf"V_x = \frac{{1}}{{n}}\sum n_i \left({mark} - \bar x\right)^2"))
    variance = series.variance_value(step, dec, serie, mean)
    step.add(_equals(trace, dec, "V_x", variance))
    koenig = _value(step, dec, squares / n - mean.value**2,
                    rf"V_x = \frac{{{dec.exact(squares)}}}{{{n}}} - {number(dec, mean.value)}^2", "formule-de-koenig", "variance")
    step.add(paragraph("dp.variance.koenig"), _equals(trace, dec, rf"V_x = \frac{{1}}{{n}}\sum n_i {mark}^2 - \bar x^{{\,2}}", koenig))
    corrected = series.variance_value(step, dec, serie, mean, "n-1")
    step.add(paragraph("dp.variance.corrected"), _equals(trace, dec, rf"V'_x = \frac{{1}}{{n-1}}\sum n_i \left({mark} - \bar x\right)^2", corrected))
    if serie.classes:
        step.add(callout("remark", "dp.classes.approx"))
    variance_step = step

    step = _new_step(trace, "std", "deviations", "ecart-type")
    std = series.std_value(step, dec, variance)
    std_corrected = series.std_value(step, dec, corrected, "n-1")
    step.add(_equals(trace, dec, r"\sigma_x = \sqrt{V_x}", std), _equals(trace, dec, r"\sigma'_x = \sqrt{V'_x}", std_corrected),
             paragraph("dp.std.reading", std=val(std.id), mean=val(mean.id)))
    std_step = step

    # ----- relative dispersion -----
    trace.phase("relative", "dp.phase.relative")
    step = _new_step(trace, "relative", "relative", "dispersion-relative", "coefficient-de-variation")
    step.add(paragraph("dp.relative.intro"))
    ratios: dict[str, Stat | None] = {"cv": None, "cir": None, "emr": None}
    for name, formula, top, top_latex, bottom, concept in (
        ("cv", r"CV_x = \frac{\sigma_x}{\bar x}", std.value, rf"\sqrt{{{dec.exact(variance.value)}}}", mean.value, "coefficient-de-variation"),
        ("cir", r"CIR = \frac{Q_3 - Q_1}{M_e}", iqr.value, dec.exact(iqr.value), median.value, "coefficient-interquartile-relatif"),
        ("emr", r"EMR = \frac{e}{\bar x}", e.value, dec.exact(e.value), mean.value, "ecart-moyen-relatif"),
    ):
        if bottom == 0:
            step.add(callout("warning", f"dp.relative.zero.{name}"))
            continue
        derivation = rf"{formula} \times 100 = \frac{{{top_latex}}}{{{dec.exact(bottom)}}} \times 100"
        stat = _value(step, dec, 100 * top / bottom, derivation, concept)
        ratios[name] = stat
        step.add(paragraph(f"dp.relative.{name}", value=val(stat.id)), _equals(trace, dec, formula, stat, r"\,\%"))
    if mean.value < 0 or median.value < 0:
        step.add(callout("warning", "dp.relative.negative"))
    step.add(callout("tip", "dp.relative.compare"))
    relative_step = step

    # ----- box plot and extreme values -----
    trace.phase("extremes", "dp.phase.extremes")
    step = _new_step(trace, "box", "extremes", "boite-a-moustaches", "valeur-aberrante")
    found = _outliers(serie)
    whiskers = (low, high)
    if serie.classes:
        step.add(paragraph("dp.box.classes"))
    else:
        lower, upper = _fences(serie)
        fences = []
        for name, value, formula, written in (
            ("L", lower, r"L = Q_1 - 1{,}5 \times IQR", rf"{dec.exact(q1.value)} - 1{{,}}5 \times {dec.exact(iqr.value)}"),
            ("U", upper, r"U = Q_3 + 1{,}5 \times IQR", rf"{dec.exact(q3.value)} + 1{{,}}5 \times {dec.exact(iqr.value)}"),
        ):
            fences.append(_equals(trace, dec, formula, _value(step, dec, value, f"{name} = {written}", "valeur-aberrante")))
        inside = [v for i, v in enumerate(serie.values) if i not in found]
        whiskers = (inside[0], inside[-1])
        step.add(paragraph("dp.box.fences"), *fences,
                 paragraph("dp.box.whiskers", low=tex(dec.exact(whiskers[0])), high=tex(dec.exact(whiskers[1]))))
    step.add(box("dp.chart.box", whiskers[0], q1.value, median.value, q3.value, whiskers[1],
                 outliers=[serie.values[i] for i in found], x_key="sd.axis.x"))
    if not serie.classes and not found:
        step.add(callout("remark", "dp.box.none"))
    if found:
        listed = r" \;;\; ".join(
            dec.exact(serie.values[i]) + (rf"\ (\times {serie.counts[i]})" if serie.counts[i] > 1 else "") for i in found)
        step.add(paragraph("dp.box.outliers", values=tex(listed)))
        kept = [(v, c) for i, (v, c) in enumerate(zip(serie.values, serie.counts, strict=True)) if i not in found]
        rest = Serie(serie.mode, [v for v, _ in kept], [c for _, c in kept])
        written = _weighted_latex(rest.counts, [number(dec, v) for v in rest.values])
        rest_mean = _value(step, dec, rest.mean(), rf"\bar x^* = \frac{{{written}}}{{{rest.n}}}", "moyenne", "mean")
        rest_std = _value(step, dec, sqrt(rest.variance()), rf"\sigma^* = \sqrt{{{dec.exact(rest.variance())}}}", "ecart-type", "std")
        step.add(paragraph("dp.box.effect", mean=val(mean.id), std=val(std.id), rest_mean=val(rest_mean.id), rest_std=val(rest_std.id)),
                 callout("tip", "dp.box.check"))
    box_step = step

    step = _new_step(trace, "winsor", "extremes", "winsorisation")
    winsor: Stat | None = None
    dropped = 0
    if serie.classes:
        step.add(callout("remark", "dp.winsor.classes"))
    else:
        dropped = int(alpha * n / 100)
        floor, ceiling = serie.value_at(dropped + 1), serie.value_at(n - dropped)
        clipped = [min(max(v, floor), ceiling) for v in serie.values]
        value = sum((c * v for v, c in zip(clipped, serie.counts, strict=True)), Integer(0)) / n
        derivation = rf"\bar x_w = \frac{{{_weighted_latex(serie.counts, [number(dec, v) for v in clipped])}}}{{{n}}}"
        winsor = _value(step, dec, value, derivation, "winsorisation", "mean")
        step.add(paragraph("dp.winsor.intro", alpha=tex(dec.exact(alpha)), count=plain(dropped)))
        if dropped:
            step.add(paragraph("dp.winsor.replace", count=plain(dropped), low=tex(dec.exact(floor)), high=tex(dec.exact(ceiling))))
        step.add(_equals(trace, dec, r"\bar x_w", winsor))
        if dropped:
            step.add(paragraph("dp.winsor.compare", winsor=val(winsor.id), mean=val(mean.id)))
        else:
            step.add(callout("remark", "dp.winsor.nothing"))

    cv = ratios["cv"]
    params = {"mean": val(mean.id), "std": val(std.id), "q1": val(q1.id), "q3": val(q3.id)}
    trace.conclusion = [result("dp.conclusion.nocv", **params) if cv is None else result("dp.conclusion", cv=val(cv.id), **params)]

    trace.summary = {
        "n": n, "range": _plain(spread.value), "q1": _plain(q1.value), "median": _plain(median.value), "q3": _plain(q3.value),
        "iqr": _plain(iqr.value), "e": _plain(e.value), "e_median": _plain(e_median.value), "variance": _plain(variance.value),
        "variance_corrected": _plain(corrected.value), "std": _plain(std.value),
        **{name: None if stat is None else _plain(stat.value) for name, stat in ratios.items()},
        "outliers": [_plain(serie.values[i]) for i in found], "winsor": None if winsor is None else _plain(winsor.value), "winsorised": dropped,
    }

    def question(name: str, step_: Step, answer_type: str, **extra) -> dict:
        return {"id": name, "kind": f"dp.{name}", "stepId": step_.id, "answerType": answer_type, "prompt": text(f"dp.q.{name}"), "decomposes": False, **extra}

    trace.questions = [
        question("quartiles", quartile_step, "expressions", options=[{"id": "q1", "latex": "Q_1"}, {"id": "q3", "latex": "Q_3"}]),
        question("variance", variance_step, "number"),
        question("std", std_step, "number"),
    ]
    if not serie.classes:
        trace.questions.append(question("outliers", box_step, "choice", options=[{"id": "yes", "key": "dp.q.outliers.yes"}, {"id": "no", "key": "dp.q.outliers.no"}]))
    elif cv is not None:
        trace.questions.append(question("cv", relative_step, "number"))
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    serie = series.parse_serie(context)
    name = kind.removeprefix("dp.")
    dec = Decimals()
    mean, variance, corrected = serie.mean(), serie.variance(), serie.variance("n-1")
    if name == "quartiles":
        outcome, wrong = grade(dec, answer.get("values") or {}, {"q1": serie.quartile(1), "q3": serie.quartile(3)})
        note = {"correct": None, "valid-alternative": "sd.check.rounding", "incorrect": "dp.check.quartiles"}[outcome]
        return series.verdict(outcome, note, wrong)
    if name == "outliers":
        if answer.get("choice") == ("yes" if _outliers(serie) else "no"):
            return series.verdict("correct")
        return series.verdict("incorrect", "dp.check.outliers")
    if name in ("variance", "std"):
        if name == "variance":
            value, other = variance, corrected
            traps = [(sqrt(variance), "dp.check.variance.std"), (_mean_deviation(serie, mean), "dp.check.variance.absolute"),
                     (serie.weighted(lambda v: v**2) / serie.n, "dp.check.variance.koenig")]
        else:
            value, other = sqrt(variance), sqrt(corrected)
            traps = [(variance, "dp.check.std.variance"), (_mean_deviation(serie, mean), "dp.check.std.absolute")]
        graded = series.check_number(answer, value, note=f"dp.check.{name}", traps=traps)
        if graded["verdict"] != "correct" and dec.compare(parse_number(str(answer.get("value", "")), field="value"), other) == "correct":
            return series.verdict("valid-alternative", f"dp.check.{name}.corrected")
        return graded
    if name == "cv" and mean != 0:
        ratio = sqrt(variance) / mean
        traps = [(ratio, "dp.check.cv.percent"), (100 * variance / mean, "dp.check.cv.variance")]
        return series.check_number(answer, 100 * ratio, note="dp.check.cv", traps=traps)
    raise InvalidInput("dp.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    return {**series.generate_input(level, seed), "alpha": ""}
