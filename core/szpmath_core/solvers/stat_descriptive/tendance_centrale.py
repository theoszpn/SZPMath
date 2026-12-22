"""Tendance centrale (SPEC §11.4, §12.3): mode or classe modale, median (with the graphical
reading for classes), mean, trimmed, geometric and harmonic means.

The first step is the working table of the series. The solver returns data only.
"""

from __future__ import annotations

from sympy import Expr, Integer, Rational, exp, log

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import serie as series
from ...methods.decimales import Decimals
from ...methods.descriptive import Stat, number, total
from ...methods.kept import Kept
from ...methods.kept import plain as _plain
from ...methods.serie import Serie, class_latex
from ...parsing import parse_number
from ...trace.figures import cell, table, words
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "tendance-centrale"
DEFAULT_TRIM = Rational(10)
MAX_EXPANDED = 1000  # beyond this the trimmed mean is not written out


def _trim(input: dict) -> Rational:
    typed = str(input.get("trim") or "").strip()
    if not typed:
        return DEFAULT_TRIM
    value = parse_number(typed, field="trim")
    if not 0 <= value < 50:
        raise InvalidInput("tc.error.trim", field="trim")
    return value


def _trimmed(serie: Serie, percent: Rational) -> tuple[Expr, int] | None:
    """The mean without the ⌊p %·n⌋ smallest and largest observations, and that number."""
    if serie.classes or serie.n > MAX_EXPANDED:
        return None
    dropped = int(percent * serie.n / 100)
    kept = serie.expanded()[dropped : serie.n - dropped]
    return sum(kept, Integer(0)) / len(kept), dropped


def _geometric(serie: Serie) -> Expr | None:
    if min(serie.values) <= 0:
        return None
    return exp(Kept(sum((c * log(v) for v, c in zip(serie.values, serie.counts, strict=True)), Integer(0)) / serie.n))


def _harmonic(serie: Serie) -> Expr | None:
    if min(serie.values) <= 0:
        return None
    return serie.n / serie.weighted(lambda v: 1 / v)


def _working_table(trace: Trace, serie: Serie, dec: Decimals) -> Step:
    """The table of the series: counts, cumulated counts and frequencies, and the products n_i x_i."""
    step = trace.step("tc.table", "position")
    step.title = text("tc.step.table")
    step.concept("effectif", "frequence-cumulee")
    mark = "c_i" if serie.classes else "x_i"
    if serie.classes:
        step.concept("classe")
        step.add(paragraph("tc.table.classes"), math(r"c_i = \frac{a_i + b_i}{2}"))
    else:
        step.add(paragraph("tc.table.values"))
    head = [cell(r"\left]a_i ; b_i\right]")] if serie.classes else []
    head += [cell(mark), cell("n_i"), cell("N_i"), cell(r"F_i\ (\%)"), cell(f"n_i {mark}")]
    rows, running = [], serie.cumulated()
    for i, (value, count) in enumerate(zip(serie.values, serie.counts, strict=True)):
        label = []
        if serie.classes:
            a, b = serie.bounds[i]
            centre = dec.value(step, value, "class_centre", rf"c_i = \frac{{{dec.exact(a)} + {number(dec, b)}}}{{2}} = {dec.exact(value)}", style="exact", concepts=("classe",))
            label = [cell(class_latex(dec, a, b)), cell(trace.ref(centre))]
        else:
            label = [cell(dec.exact(value))]
        frequency = series.frequency_percent(running[i], serie.n)
        cumulated = dec.value(step, frequency, "frequency", rf"F_i = \frac{{{running[i]}}}{{{serie.n}}} \times 100 {dec.tail(frequency, True)}", final=True)
        product = dec.value(step, value * count, "product", rf"{count} \times {number(dec, value)} = {dec.exact(value * count)}", style="exact")
        rows.append([*label, cell(str(count)), cell(str(running[i])), cell(trace.ref(cumulated)), cell(trace.ref(product))])
    weighted = serie.weighted(lambda v: v)
    total_id = dec.value(step, weighted, "sum", rf"\sum n_i {mark} = {total([dec.exact(v * c) for v, c in zip(serie.values, serie.counts, strict=True)])} = {dec.exact(weighted)}", style="exact")
    empty = [cell("")] if serie.classes else []
    rows.append([words("sd.total"), *empty, cell(str(serie.n)), cell(""), cell(""), cell(trace.ref(total_id))])
    step.add(table(head, rows, [{"row": len(rows) - 1, "role": "result"}]))
    return step


def _mode(trace: Trace, serie: Serie, dec: Decimals) -> tuple[Step, list[int]]:
    step = trace.step("tc.mode", "position")
    step.title = text("tc.step.mode.classes" if serie.classes else "tc.step.mode")
    step.concept("mode")
    found = serie.modes()
    if serie.classes:
        step.concept("densite-de-frequence", "histogramme")
        step.add(paragraph("tc.mode.density"), math(r"d_i = \frac{f_i}{b_i - a_i}"))
        rows = []
        for i, ((a, b), count, density) in enumerate(zip(serie.bounds, serie.counts, serie.densities(), strict=True)):
            vid = dec.value(step, density, "sd_density", rf"d_i = \frac{{\frac{{{count}}}{{{serie.n}}} \times 100}}{{{dec.exact(b - a)}}} {dec.tail(density)}", concepts=("densite-de-frequence",))
            rows.append([cell(class_latex(dec, a, b)), cell(str(count)), cell(dec.exact(b - a)), cell(trace.ref(vid))])
        step.add(table([cell(r"\left]a_i ; b_i\right]"), cell("n_i"), cell("b_i - a_i"), cell("d_i")], rows, [{"row": i, "role": "result"} for i in found]))
    else:
        step.add(paragraph("tc.mode.count"))
    if not found:
        step.add(callout("warning", "tc.mode.none"))
    else:
        shown = [class_latex(dec, *serie.bounds[i]) if serie.classes else dec.exact(serie.values[i]) for i in found]
        kind = "classes" if serie.classes else "values"
        step.add(paragraph(f"tc.mode.{kind}", count=plain(len(found)), mode=tex(r" \text{ ; } ".join(shown))))
        if len(found) > 1:
            step.add(callout("remark", "tc.mode.several"))
    step.add(series.diagram(serie))
    return step, found


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    serie = series.parse_serie(input)
    percent = _trim(input)
    dec = Decimals(options)
    trace = Trace(PAGE, series.echo(input, serie, trim=str(input.get("trim") or "")), options.get("locale", "fr"))
    series.statement(trace, serie, dec)

    trace.phase("position", "tc.phase.position")
    table_step = _working_table(trace, serie, dec)
    mode_step, found = _mode(trace, serie, dec)

    step = trace.step("tc.median", "position")
    step.title = text("tc.step.median")
    step.concept("mediane", "frequence-cumulee")
    median = series.median_value(step, dec, serie)
    step.add(series.cumulative_chart(serie, median=median.value))
    step.add(paragraph("tc.median.graph" if serie.classes else "tc.median.staircase"), paragraph("tc.median.reading", median=val(median.id)))
    if serie.classes:
        step.add(callout("remark", "tc.median.approx"))
    median_step = step

    step = trace.step("tc.mean", "position")
    step.title = text("tc.step.mean")
    step.concept("moyenne")
    step.add(paragraph(f"tc.mean.{serie.mode}"), math(series.mean_formula(serie)))
    mean = series.mean_value(step, dec, serie)
    step.add(series.mean_line(trace, dec, serie, mean))
    if serie.classes:
        step.add(callout("remark", "tc.mean.approx"))
    mean_step = step

    # ----- other means -----
    trace.phase("others", "tc.phase.others")
    mark = "c_i" if serie.classes else "x_i"
    step = trace.step("tc.trimmed", "others")
    step.title = text("tc.step.trimmed")
    step.concept("moyenne-tronquee")
    trimmed: Stat | None = None
    cut = _trimmed(serie, percent)
    if cut is None:
        step.add(callout("remark", "tc.trimmed.none.classes" if serie.classes else "tc.trimmed.none.large"))
    else:
        value, dropped = cut
        kept = serie.expanded()[dropped : serie.n - dropped]
        body = rf"\bar x_t = \frac{{{total([number(dec, v) for v in kept])}}}{{{len(kept)}}}"
        derivation = f"{body} {dec.tail(value, True)}"
        trimmed = Stat(dec.value(step, value, "mean", derivation, final=True, concepts=("moyenne-tronquee",)), value)
        step.add(paragraph("tc.trimmed.intro", percent=tex(dec.exact(percent)), dropped=plain(dropped), count=plain(dropped), kept=plain(len(kept))),
                 math(rf"{body} {dec.shown(trace, trimmed.id)}", [trimmed.id]))
        if dropped == 0:
            step.add(callout("remark", "tc.trimmed.nothing"))

    step = trace.step("tc.geometric", "others")
    step.title = text("tc.step.geometric")
    step.concept("moyenne-geometrique")
    geometric: Stat | None = None
    value = _geometric(serie)
    if value is None:
        step.add(callout("remark", "tc.positive"))
    else:
        factors = total([rf"{dec.exact(v)}^{{{c}}}" if c > 1 else dec.exact(v) for v, c in zip(serie.values, serie.counts, strict=True)]).replace(" + ", r" \times ")
        body = rf"\bar x_g = \sqrt[{serie.n}]{{{factors}}}"
        derivation = f"{body} {dec.tail(value, True)}"
        geometric = Stat(dec.value(step, value, "mean", derivation, final=True, concepts=("moyenne-geometrique",)), value)
        step.add(paragraph("tc.geometric.intro"), math(rf"\bar x_g = \sqrt[n]{{\prod {mark}^{{n_i}}}}"), math(rf"{body} {dec.shown(trace, geometric.id)}", [geometric.id]),
                 callout("tip", "tc.geometric.rates"))

    step = trace.step("tc.harmonic", "others")
    step.title = text("tc.step.harmonic")
    step.concept("moyenne-harmonique")
    harmonic: Stat | None = None
    value = _harmonic(serie)
    if value is None:
        step.add(callout("remark", "tc.positive"))
    else:
        parts = total([rf"\frac{{{c}}}{{{dec.exact(v)}}}" for v, c in zip(serie.values, serie.counts, strict=True)])
        body = rf"\bar x_h = \frac{{{serie.n}}}{{{parts}}}"
        derivation = f"{body} {dec.tail(value, True)}"
        harmonic = Stat(dec.value(step, value, "mean", derivation, final=True, concepts=("moyenne-harmonique",)), value)
        step.add(paragraph("tc.harmonic.intro"), math(rf"\bar x_h = \frac{{n}}{{\sum \frac{{n_i}}{{{mark}}}}}"), math(rf"{body} {dec.shown(trace, harmonic.id)}", [harmonic.id]))

    # ----- reading -----
    step = trace.step("tc.reading", "others")
    step.title = text("tc.step.reading")
    step.concept("moyenne", "mediane")
    gap = "above" if mean.value > median.value else "below" if mean.value < median.value else "equal"
    step.add(paragraph(f"tc.reading.{gap}", mean=val(mean.id), median=val(median.id)))

    trace.conclusion = [result("tc.conclusion", median=val(median.id), mean=val(mean.id))]
    trace.summary = {
        "n": serie.n, "mode": [_plain(serie.values[i]) for i in found], "median": _plain(median.value), "mean": _plain(mean.value),
        "trimmed": None if trimmed is None else _plain(trimmed.value), "geometric": None if geometric is None else _plain(geometric.value),
        "harmonic": None if harmonic is None else _plain(harmonic.value),
    }
    questions = []
    if found and len(serie.values) <= 12:
        questions.append({"id": "mode", "kind": "tc.mode", "stepId": mode_step.id, "answerType": "choices", "decomposes": False,
                          "prompt": text("tc.q.mode.classes" if serie.classes else "tc.q.mode"),
                          "options": [{"id": str(i), "latex": class_latex(dec, *serie.bounds[i]) if serie.classes else dec.exact(v)} for i, v in enumerate(serie.values)]})
    questions.append({"id": "median", "kind": "tc.median", "stepId": median_step.id, "answerType": "number", "prompt": text("tc.q.median"), "decomposes": False})
    questions.append({"id": "mean", "kind": "tc.mean", "stepId": mean_step.id, "answerType": "number", "prompt": text("tc.q.mean"), "decomposes": False})
    if geometric is not None:
        questions.append({"id": "geometric", "kind": "tc.geometric", "stepId": next(s.id for s in trace.steps if s.kind == "tc.geometric"),
                          "answerType": "number", "prompt": text("tc.q.geometric"), "decomposes": False})
    trace.questions = questions
    assert table_step.id
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    serie = series.parse_serie(context)
    name = kind.removeprefix("tc.")
    if name == "mode":
        chosen = set(answer.get("selected") or [])
        expected = {str(i) for i in serie.modes()}
        if chosen == expected:
            return series.verdict("correct")
        if serie.classes and chosen == {str(i) for i, c in enumerate(serie.counts) if c == max(serie.counts)}:
            return series.verdict("incorrect", "tc.check.mode.count")
        return series.verdict("incorrect", "tc.check.mode.classes" if serie.classes else "tc.check.mode")
    mean, median = serie.mean(), serie.median()
    if name == "median":
        return series.check_number(answer, median, note="tc.check.median", traps=[(mean, "tc.check.median.mean")])
    if name == "mean":
        unweighted = sum(serie.values, Integer(0)) / len(serie.values)
        return series.check_number(answer, mean, note="tc.check.mean", traps=[(median, "tc.check.mean.median"), (unweighted, "tc.check.mean.unweighted")])
    if name == "geometric":
        value = _geometric(serie)
        if value is not None:
            return series.check_number(answer, value, note="tc.check.geometric", traps=[(mean, "tc.check.geometric.arithmetic")])
    raise InvalidInput("tc.check.nokind", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    return {**series.generate_input(level, seed), "trim": ""}
