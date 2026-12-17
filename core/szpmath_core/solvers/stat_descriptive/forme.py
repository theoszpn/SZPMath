"""Forme (SPEC §11.4, §12.3): skewness and excess kurtosis of one series, from the centred
moments with divisor `n`, their reading and the comparison with the normal curve.

The values obtained with the standard deviation of divisor `n - 1` are given in a folded detail.
A constant series is a result: it has no shape coefficient. The solver returns data only.
"""

from __future__ import annotations

from sympy import Expr, Integer, Rational, sqrt

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import serie as series
from ...methods.decimales import Decimals
from ...methods.descriptive import Stat, number, total
from ...methods.kept import plain as _plain
from ...methods.serie import Serie, class_latex
from ...trace.figures import cell, table
from ...trace.model import Step, Trace, callout, math, paragraph, result, text, val

PAGE = "forme"
SKEW_LIGHT = Rational(1, 2)
SKEW_STRONG = Integer(1)
KURT_LIMIT = Integer(2)

SKEW_READINGS = ("symmetric", "moderate_left", "moderate_right", "strong_left", "strong_right")
KURT_READINGS = ("meso", "lepto", "platy")


def skew_reading(serie: Serie) -> str:
    """The reading of the skewness, decided exactly on its square."""
    m2, m3 = serie.central_moment(2), serie.central_moment(3)
    square = m3**2 / m2**3
    if square < SKEW_LIGHT**2:
        return "symmetric"
    degree = "moderate" if square <= SKEW_STRONG**2 else "strong"
    return f"{degree}_{'right' if m3 > 0 else 'left'}"


def kurt_reading(excess: Rational) -> str:
    if excess > KURT_LIMIT:
        return "lepto"
    return "platy" if excess < -KURT_LIMIT else "meso"


def _coefficients(serie: Serie, divisor: str = "n") -> tuple[Expr, Rational]:
    """Skewness and excess kurtosis; `divisor` is the one of the standard deviation only."""
    variance = serie.variance(divisor)
    return serie.central_moment(3) / sqrt(variance) ** 3, serie.central_moment(4) / variance**2 - 3


def _powered(dec: Decimals, value: Expr, order: int) -> str:
    return rf"\left({dec.exact(value)}\right)^{{{order}}}"


def _working_table(trace: Trace, serie: Serie, dec: Decimals, mean: Stat) -> Step:
    step = trace.step("fo.table", "moments")
    step.title = text("fo.step.table")
    step.concept("effectif", "moment-centre")
    mark = "c_i" if serie.classes else "x_i"
    if serie.classes:
        step.concept("classe")
    step.add(paragraph("fo.table.classes" if serie.classes else "fo.table.values"))
    head = [cell(r"\left]a_i ; b_i\right]")] if serie.classes else []
    head += [cell(mark), cell("n_i"), cell(rf"{mark} - \bar x")]
    head += [cell(rf"n_i({mark} - \bar x)^{k}") for k in (2, 3, 4)]
    rows = []
    for i, (value, count) in enumerate(zip(serie.values, serie.counts, strict=True)):
        row = []
        if serie.classes:
            row.append(cell(class_latex(dec, *serie.bounds[i])))
        row += [cell(dec.exact(value)), cell(str(count))]
        gap = value - mean.value
        gap_id = dec.value(step, gap, "deviation", rf"{mark} - \bar x = {dec.exact(value)} - {number(dec, mean.value)} {dec.tail(gap)}")
        row.append(cell(trace.ref(gap_id)))
        for k in (2, 3, 4):
            term = count * gap**k
            vid = dec.value(step, term, "fo_term", rf"{count} \times {_powered(dec, gap, k)} {dec.tail(term)}")
            row.append(cell(trace.ref(vid)))
        rows.append(row)
    totals = [cell(r"\text{Total}")] + ([cell("")] if serie.classes else []) + [cell(str(serie.n)), cell("")]
    for k in (2, 3, 4):
        amount = serie.weighted(lambda v, k=k: (v - mean.value) ** k)
        terms = total([dec.rounded(c * (v - mean.value) ** k)[0] for v, c in zip(serie.values, serie.counts, strict=True)])
        vid = dec.value(step, amount, "sum", rf"\sum n_i({mark} - \bar x)^{k} = {terms} {dec.tail(amount)}")
        totals.append(cell(trace.ref(vid)))
    rows.append(totals)
    step.add(table(head, rows, [{"row": len(rows) - 1, "role": "result"}]))
    return step


def _moments(trace: Trace, serie: Serie, dec: Decimals) -> tuple[Stat, Stat, Stat, Stat]:
    """m2 (the variance), the standard deviation, m3 and m4, all with divisor n."""
    step = trace.step("fo.moments", "moments")
    step.title = text("fo.step.moments")
    step.concept("moment-centre", "variance", "ecart-type")
    mark = "c_i" if serie.classes else "x_i"
    step.add(paragraph("fo.moments.intro"), math(rf"m_k = \frac{{1}}{{n}}\sum n_i({mark} - \bar x)^k"))
    moments = {}
    for k in (2, 3, 4):
        value = serie.central_moment(k)
        amount = value * serie.n
        derivation = rf"m_{k} = \frac{{{dec.exact(amount)}}}{{{serie.n}}} {dec.tail(value)}"
        vid = dec.value(step, value, "variance" if k == 2 else "fo_moment", derivation, concepts=("moment-centre",))
        moments[k] = Stat(vid, value)
        step.add(math(rf"m_{k} {dec.shown(trace, vid)}", [vid]))
    value = sqrt(moments[2].value)
    vid = dec.value(step, value, "std", rf"\sigma = \sqrt{{m_2}} = \sqrt{{{dec.exact(moments[2].value)}}} {dec.tail(value)}", concepts=("ecart-type",))
    step.add(paragraph("fo.moments.std"), math(rf"\sigma = \sqrt{{m_2}} {dec.shown(trace, vid)}", [vid]))
    return moments[2], Stat(vid, value), moments[3], moments[4]


def _skewness(trace: Trace, serie: Serie, dec: Decimals, m2: Stat, m3: Stat) -> tuple[Step, Stat]:
    step = trace.step("fo.skewness", "shape")
    step.title = text("fo.step.skewness")
    step.concept("asymetrie")
    value = _coefficients(serie)[0]
    derivation = rf"\gamma_1 = \frac{{m_3}}{{\sigma^3}} = \frac{{{dec.exact(m3.value)}}}{{\left(\sqrt{{{dec.exact(m2.value)}}}\right)^3}} {dec.tail(value, True)}"
    vid = dec.value(step, value, "fo_coefficient", derivation, final=True, concepts=("asymetrie",))
    reading = skew_reading(serie)
    step.add(paragraph("fo.skewness.intro"), math(rf"\gamma_1 = \frac{{m_3}}{{\sigma^3}} {dec.shown(trace, vid)}", [vid]),
             paragraph("fo.skewness.scale"), paragraph(f"fo.skewness.{reading}", value=val(vid)))
    return step, Stat(vid, value)


def _kurtosis(trace: Trace, serie: Serie, dec: Decimals, m2: Stat, m4: Stat) -> tuple[Step, Stat]:
    step = trace.step("fo.kurtosis", "shape")
    step.title = text("fo.step.kurtosis")
    step.concept("aplatissement")
    value = _coefficients(serie)[1]
    derivation = rf"\gamma_2 = \frac{{m_4}}{{\sigma^4}} - 3 = \frac{{{dec.exact(m4.value)}}}{{\left({dec.exact(m2.value)}\right)^2}} - 3 {dec.tail(value, True)}"
    vid = dec.value(step, value, "fo_coefficient", derivation, final=True, concepts=("aplatissement",))
    step.add(paragraph("fo.kurtosis.intro"), math(rf"\gamma_2 = \frac{{m_4}}{{\sigma^4}} - 3 {dec.shown(trace, vid)}", [vid]),
             paragraph("fo.kurtosis.scale"), paragraph(f"fo.kurtosis.{kurt_reading(value)}", value=val(vid)),
             callout("remark", "fo.kurtosis.bound"))
    return step, Stat(vid, value)


def _slides(parent: Step, serie: Serie, dec: Decimals, m3: Stat, m4: Stat) -> None:
    """The same coefficients with the corrected standard deviation, as on the slides of the course."""
    step = parent.child("fo.slides")
    step.title = text("fo.step.slides")
    step.collapsed = True
    step.concept("ecart-type")
    trace = step.trace
    variance = serie.variance("n-1")
    s = sqrt(variance)
    s_id = dec.value(step, s, "std", rf"s = \sqrt{{\frac{{\sum n_i(x_i - \bar x)^2}}{{n - 1}}}} = \sqrt{{{dec.exact(variance)}}} {dec.tail(s)}", concepts=("ecart-type",))
    skew, kurt = _coefficients(serie, "n-1")
    skew_id = dec.value(step, skew, "fo_coefficient", rf"\frac{{m_3}}{{s^3}} = \frac{{{dec.exact(m3.value)}}}{{\left(\sqrt{{{dec.exact(variance)}}}\right)^3}} {dec.tail(skew, True)}", final=True)
    kurt_id = dec.value(step, kurt, "fo_coefficient", rf"\frac{{m_4}}{{s^4}} - 3 = \frac{{{dec.exact(m4.value)}}}{{\left({dec.exact(variance)}\right)^2}} - 3 {dec.tail(kurt, True)}", final=True)
    step.add(paragraph("fo.slides.intro"), math(rf"s {dec.shown(trace, s_id)}", [s_id]),
             math(rf"\frac{{m_3}}{{s^3}} {dec.shown(trace, skew_id)}", [skew_id]),
             math(rf"\frac{{m_4}}{{s^4}} - 3 {dec.shown(trace, kurt_id)}", [kurt_id]),
             paragraph("fo.slides.gap"))


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    serie = series.parse_serie(input)
    dec = Decimals(options)
    trace = Trace(PAGE, series.echo(input, serie), options.get("locale", "fr"))
    series.statement(trace, serie, dec)

    trace.phase("centre", "fo.phase.centre")
    step = trace.step("fo.mean", "centre")
    step.title = text("fo.step.mean")
    step.concept("moyenne")
    if serie.classes:
        step.concept("classe")
        step.add(paragraph("fo.mean.classes"))
    else:
        step.add(paragraph("fo.mean.values"))
    step.add(math(series.mean_formula(serie)))
    mean = series.mean_value(step, dec, serie)
    step.add(math(rf"\bar x {dec.shown(trace, mean.id)}", [mean.id]))

    step = trace.step("fo.median", "centre")
    step.title = text("fo.step.median")
    step.concept("mediane")
    median = series.median_value(step, dec, serie)

    if serie.central_moment(2) == 0:
        step = trace.step("fo.constant", "centre")
        step.title = text("fo.step.constant")
        step.concept("ecart-type", "asymetrie", "aplatissement")
        step.add(callout("warning", "fo.constant"), series.diagram(serie))
        trace.conclusion = [result("fo.conclusion.constant")]
        trace.summary = {"n": serie.n, "mean": _plain(mean.value), "median": _plain(median.value), "constant": True, "skewness": None, "kurtosis": None}
        return trace.to_dict()

    trace.phase("moments", "fo.phase.moments")
    _working_table(trace, serie, dec, mean)
    m2, _, m3, m4 = _moments(trace, serie, dec)

    trace.phase("shape", "fo.phase.shape")
    skew_step, skew = _skewness(trace, serie, dec, m2, m3)
    kurt_step, kurt = _kurtosis(trace, serie, dec, m2, m4)
    _slides(kurt_step, serie, dec, m3, m4)

    step = trace.step("fo.normal", "shape")
    step.title = text("fo.step.normal")
    step.concept("asymetrie", "aplatissement", "moyenne", "mediane", "mode")
    step.add(series.diagram(serie))
    gap = "above" if mean.value > median.value else "below" if mean.value < median.value else "equal"
    step.add(paragraph("fo.normal.intro"), paragraph(f"fo.normal.{gap}", mean=val(mean.id), median=val(median.id)))
    reading = skew_reading(serie)
    side = 1 if mean.value > median.value else -1 if mean.value < median.value else 0
    if reading != "symmetric" and side != (1 if m3.value > 0 else -1):
        step.add(callout("remark", "fo.normal.disagree"))
    modes = serie.modes()
    if len(modes) > 1:
        step.add(callout("warning", "fo.normal.several_modes"))
    elif not modes:
        step.add(callout("warning", "fo.normal.no_mode"))
    else:
        step.add(callout("remark", "fo.normal.unimodal"))
    if serie.classes:
        step.add(callout("remark", "fo.normal.classes"))
    normal_step = step

    kurtosis = kurt_reading(kurt.value)
    trace.conclusion = [result("fo.conclusion", skew=val(skew.id), kurt=val(kurt.id)),
                        paragraph(f"fo.skewness.short.{reading}"), paragraph(f"fo.kurtosis.short.{kurtosis}")]
    trace.summary = {
        "n": serie.n, "mean": _plain(mean.value), "median": _plain(median.value), "constant": False,
        "skewness": _plain(skew.value), "kurtosis": _plain(kurt.value), "skewReading": reading, "kurtReading": kurtosis,
    }
    trace.questions = [
        {"id": "skewness", "kind": "fo.skewness", "stepId": skew_step.id, "answerType": "number", "prompt": text("fo.q.skewness"), "decomposes": False},
        {"id": "kurtosis", "kind": "fo.kurtosis", "stepId": kurt_step.id, "answerType": "number", "prompt": text("fo.q.kurtosis"), "decomposes": False},
        {"id": "reading_skew", "kind": "fo.reading_skew", "stepId": skew_step.id, "answerType": "choice", "prompt": text("fo.q.reading_skew"),
         "options": [{"id": i, "key": f"fo.option.{i}"} for i in SKEW_READINGS], "decomposes": False},
        {"id": "reading_kurtosis", "kind": "fo.reading_kurtosis", "stepId": kurt_step.id, "answerType": "choice", "prompt": text("fo.q.reading_kurtosis"),
         "options": [{"id": i, "key": f"fo.option.{i}"} for i in KURT_READINGS], "decomposes": False},
    ]
    assert normal_step.id
    return trace.to_dict()


def _check_coefficient(answer: dict, expected: Expr, corrected: Expr, note: str, traps: list[tuple[Expr, str]]) -> dict:
    """The divisor-n value is expected; the value of the slides is accepted with a note."""
    graded = series.check_number(answer, expected, note=note, traps=traps)
    if graded["verdict"] == "incorrect" and series.check_number(answer, corrected)["verdict"] == "correct":
        return series.verdict("valid-alternative", "fo.check.slides")
    return graded


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    serie = series.parse_serie(context)
    if serie.central_moment(2) == 0:
        raise InvalidInput("fo.check.unknown", field="kind")
    name = kind.removeprefix("fo.")
    skew, kurt = _coefficients(serie)
    corrected_skew, corrected_kurt = _coefficients(serie, "n-1")
    if name == "skewness":
        traps = [(serie.central_moment(3) / serie.variance(), "fo.check.skewness.power")]
        if skew != 0:
            traps.insert(0, (-skew, "fo.check.skewness.sign"))
        return _check_coefficient(answer, skew, corrected_skew, "fo.check.skewness", traps)
    if name == "kurtosis":
        return _check_coefficient(answer, kurt, corrected_kurt, "fo.check.kurtosis", [(kurt + 3, "fo.check.kurtosis.three")])
    chosen = str(answer.get("choice", ""))
    if name == "reading_skew":
        expected = skew_reading(serie)
        if chosen == expected:
            return series.verdict("correct")
        same_degree = chosen.split("_")[0] == expected.split("_")[0]
        return series.verdict("incorrect", "fo.check.reading_skew.side" if same_degree else "fo.check.reading_skew")
    if name == "reading_kurtosis":
        return series.verdict("correct") if chosen == kurt_reading(kurt) else series.verdict("incorrect", "fo.check.reading_kurtosis")
    raise InvalidInput("fo.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    return series.generate_input(level, seed)
