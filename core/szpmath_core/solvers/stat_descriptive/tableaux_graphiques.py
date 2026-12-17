"""Tableaux et graphiques (SPEC §12.3): the type of the variable, the frequency table (with
densities for unequal classes and pie angles for a qualitative variable), and the charts that suit it.

Densities are frequencies in percent per unit, as in the course. The solver returns data only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import accumulate

from sympy import Integer, Rational

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import serie as series
from ...methods.decimales import Decimals
from ...methods.kept import plain as _plain
from ...methods.serie import Serie, class_latex
from ...parsing import parse_number
from ...trace.charts import bars, histogram, pie
from ...trace.figures import cell, table, words
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "tableaux-graphiques"
FULL_TURN = 360
VARIABLE_CONCEPT = {"qualitative": "variable-qualitative", "discrete": "variable-quantitative-discrete", "continuous": "variable-quantitative-continue"}
CHART_CONCEPTS = {
    "qualitative": ("diagramme-a-bandes", "diagramme-circulaire"),
    "discrete": ("diagramme-en-batons", "courbe-cumulative"),
    "continuous": ("histogramme", "courbe-cumulative"),
}


def _kind(serie: Serie) -> str:
    """The type of the variable; a raw series and a table of values count as discrete."""
    if serie.labels is not None:
        return "qualitative"
    return "continuous" if serie.classes else "discrete"


def _frequencies(serie: Serie) -> list[Rational]:
    """In percent."""
    return [series.frequency_percent(c, serie.n) for c in serie.counts]


def _densities(serie: Serie) -> list[Rational]:
    """In percent per unit."""
    return serie.densities()


def _angles(serie: Serie) -> list[Rational]:
    return [Rational(FULL_TURN * c, serie.n) for c in serie.counts]


def _unequal(serie: Serie) -> bool:
    return serie.classes and not serie.equal_widths()


# The row each question is about, so that `solve` and `check` agree without passing it along.
def _frequency_row(serie: Serie) -> int:
    return max(range(len(serie.counts)), key=lambda i: serie.counts[i])


def _cumulated_row(serie: Serie) -> int:
    return (len(serie.counts) - 1) // 2


def _density_row(serie: Serie) -> int:
    widths = serie.amplitudes()
    return max(range(len(widths)), key=lambda i: widths[i])


def _angle_row(serie: Serie) -> int:
    return 1 if _frequency_row(serie) == 0 else 0


@dataclass
class Ids:
    frequency: list[str] = field(default_factory=list)
    cumulated: list[str] = field(default_factory=list)
    density: list[str] = field(default_factory=list)


def _type_step(trace: Trace, kind: str) -> None:
    step = trace.step("tg.type", "table")
    step.title = text("tg.step.type")
    step.concept("serie-statistique", VARIABLE_CONCEPT[kind])
    step.add(paragraph(f"tg.type.{kind}"))
    if kind == "discrete":
        step.add(callout("remark", "tg.type.discrete.measure"))


def _label_cell(serie: Serie, dec: Decimals, i: int) -> dict:
    if serie.labels is not None:
        return words("tg.cell.label", name=plain(serie.labels[i]))
    if serie.classes:
        return cell(class_latex(dec, *serie.bounds[i]))
    return cell(dec.exact(serie.values[i]))


def _table_step(trace: Trace, serie: Serie, dec: Decimals) -> tuple[str, Ids]:
    kind = _kind(serie)
    ordered = kind != "qualitative"
    unequal = _unequal(serie)
    step = trace.step("tg.table", "table")
    step.title = text("tg.step.table")
    step.concept("effectif", "frequence")
    step.add(paragraph("tg.table.frequency"), math(r"f_i = \frac{n_i}{n} \times 100"))
    if ordered:
        step.concept("frequence-cumulee")
        step.add(paragraph("tg.table.cumulated"), math(r"F_i = f_1 + \dots + f_i"))
    else:
        step.add(paragraph("tg.table.nominal"), callout("remark", "tg.table.ordinal"))
    if unequal:
        step.concept("classe", "densite-de-frequence")
        step.add(paragraph("tg.table.density"), math(r"d_i = \frac{f_i}{b_i - a_i}"))
    elif serie.classes:
        step.concept("classe")
        step.add(callout("remark", "tg.table.equal", width=tex(dec.exact(serie.amplitudes()[0]))))

    head = [words("tg.col.modality") if kind == "qualitative" else cell(r"\left]a_i ; b_i\right]" if serie.classes else "x_i")]
    head += [cell("n_i"), cell(r"f_i\ (\%)")]
    if ordered:
        head.append(cell(r"F_i\ (\%)"))
    if unequal:
        head += [cell("b_i - a_i"), cell("d_i")]

    ids = Ids()
    n = serie.n
    running = list(accumulate(serie.counts))
    rows = []
    for i, (count, share) in enumerate(zip(serie.counts, _frequencies(serie), strict=True)):
        fid = dec.value(step, share, "frequency", rf"f_i = \frac{{{count}}}{{{n}}} \times 100 {dec.tail(share, True)}", final=True, concepts=("frequence",))
        ids.frequency.append(fid)
        row = [_label_cell(serie, dec, i), cell(str(count)), cell(trace.ref(fid))]
        if ordered:
            total_share = series.frequency_percent(running[i], n)
            cid = dec.value(step, total_share, "frequency", rf"F_i = \frac{{{running[i]}}}{{{n}}} \times 100 {dec.tail(total_share, True)}", final=True, concepts=("frequence-cumulee",))
            ids.cumulated.append(cid)
            row.append(cell(trace.ref(cid)))
        if unequal:
            width = serie.amplitudes()[i]
            density = _densities(serie)[i]
            did = dec.value(step, density, "sd_density", rf"d_i = \frac{{\frac{{{count}}}{{{n}}} \times 100}}{{{dec.exact(width)}}} {dec.tail(density)}", concepts=("densite-de-frequence",))
            ids.density.append(did)
            row += [cell(dec.exact(width)), cell(trace.ref(did))]
        rows.append(row)
    whole = dec.value(step, Integer(100), "frequency", r"\sum f_i = 100", style="exact")
    last = [words("tg.col.total"), cell(str(n)), cell(trace.ref(whole))]
    last += [cell("")] * (len(head) - len(last))
    rows.append(last)
    step.add(table(head, rows, [{"row": len(rows) - 1, "role": "result"}]), paragraph("tg.table.check"))
    return step.id, ids


def _choice_step(trace: Trace, serie: Serie) -> str:
    kind = _kind(serie)
    step = trace.step("tg.choice", "charts")
    step.title = text("tg.step.choice")
    step.concept(*CHART_CONCEPTS[kind])
    step.add(paragraph(f"tg.choice.{kind}"), paragraph(f"tg.choice.{kind}.why"))
    return step.id


def _charts(trace: Trace, serie: Serie, dec: Decimals) -> list[str]:
    """The drawing steps; returns the ids of the pie angles."""
    kind = _kind(serie)
    angle_ids: list[str] = []
    if kind == "qualitative":
        step = trace.step("tg.bars", "charts")
        step.title = text("tg.step.bands")
        step.concept("diagramme-a-bandes", "effectif")
        step.add(paragraph("tg.bands.draw"),
                 bars("tg.chart.bands", [(i, c) for i, c in enumerate(serie.counts)], labels=list(serie.labels), x_key="tg.axis.modality", y_key="sd.axis.count"))
        step = trace.step("tg.pie", "charts")
        step.title = text("tg.step.pie")
        step.concept("diagramme-circulaire", "frequence")
        step.add(paragraph("tg.pie.angle"), math(r"\theta_i = f_i \times 360^\circ = \frac{n_i}{n} \times 360^\circ"))
        rows = []
        for i, (count, angle) in enumerate(zip(serie.counts, _angles(serie), strict=True)):
            aid = dec.value(step, angle, "tg_angle", rf"\theta_i = \frac{{{count}}}{{{serie.n}}} \times 360 {dec.tail(angle, True)}", final=True, concepts=("diagramme-circulaire",))
            angle_ids.append(aid)
            rows.append([_label_cell(serie, dec, i), cell(str(count)), cell(trace.ref(aid))])
        step.add(table([words("tg.col.modality"), cell("n_i"), cell(r"\theta_i\ (^\circ)")], rows), pie("tg.chart.pie", list(serie.labels), serie.counts))
        return angle_ids

    if kind == "discrete":
        step = trace.step("tg.bars", "charts")
        step.title = text("tg.step.sticks")
        step.concept("diagramme-en-batons", "effectif")
        step.add(paragraph("tg.sticks.draw"), series.diagram(serie))
    else:
        step = trace.step("tg.histogram", "charts")
        step.title = text("tg.step.histogram")
        step.concept("histogramme", "classe")
        if _unequal(serie):
            step.concept("densite-de-frequence")
            step.add(paragraph("tg.histogram.density"),
                     histogram("sd.chart.histogram", [(a, b, d) for (a, b), d in zip(serie.bounds, _densities(serie), strict=True)],
                               x_key="sd.axis.x", y_key="tg.axis.density"))
        else:
            step.add(paragraph("tg.histogram.counts"), series.diagram(serie))
    step = trace.step("tg.cumulative", "charts")
    step.title = text("tg.step.cumulative")
    step.concept("courbe-cumulative", "frequence-cumulee")
    step.add(paragraph(f"tg.cumulative.{kind}"), series.cumulative_chart(serie))
    return angle_ids


def _reading(trace: Trace, serie: Serie, dec: Decimals, ids: Ids) -> None:
    kind = _kind(serie)
    step = trace.step("tg.reading", "charts")
    step.title = text("tg.step.reading")
    step.concept("frequence")
    if kind == "discrete":
        k = _cumulated_row(serie)
        step.concept("frequence-cumulee")
        step.add(paragraph("tg.reading.discrete", share=val(ids.cumulated[k]), x=tex(dec.exact(serie.values[k]))))
    found = serie.modes()
    if len(found) != 1:
        step.add(paragraph("tg.reading.several" if found else "tg.reading.flat"))
        return
    i = found[0]
    share = val(ids.frequency[i])
    if kind == "qualitative":
        step.add(paragraph("tg.reading.qualitative", name=plain(serie.labels[i]), share=share, count=plain(serie.counts[i]), n=plain(serie.n)))
    elif kind == "discrete":
        step.add(paragraph("tg.reading.value", x=tex(dec.exact(serie.values[i])), share=share))
    else:
        step.add(paragraph("tg.reading.class", klass=tex(class_latex(dec, *serie.bounds[i])), share=share))


def _row_param(serie: Serie, dec: Decimals, i: int) -> tuple[str, dict]:
    """The key suffix and parameter naming a row in a question."""
    if serie.labels is not None:
        return "modality", {"name": plain(serie.labels[i])}
    if serie.classes:
        return "class", {"klass": tex(class_latex(dec, *serie.bounds[i]))}
    return "value", {"x": tex(dec.exact(serie.values[i]))}


def _questions(serie: Serie, dec: Decimals, table_id: str, choice_id: str, pie_id: str | None) -> list[dict]:
    def number(qid: str, step_id: str, prompt: dict) -> dict:
        return {"id": qid, "kind": f"tg.{qid}", "stepId": step_id, "answerType": "number", "prompt": prompt, "decomposes": False}

    suffix, params = _row_param(serie, dec, _frequency_row(serie))
    out = [number("frequency", table_id, text(f"tg.q.frequency.{suffix}", **params))]
    if serie.labels is not None:
        _, params = _row_param(serie, dec, _angle_row(serie))
        out.append(number("angle", pie_id, text("tg.q.angle", **params)))
    else:
        suffix, params = _row_param(serie, dec, _cumulated_row(serie))
        out.append(number("cumulated", table_id, text(f"tg.q.cumulated.{suffix}", **params)))
    if _unequal(serie):
        _, params = _row_param(serie, dec, _density_row(serie))
        out.append(number("density", table_id, text("tg.q.density", **params)))
    out.append({"id": "chart", "kind": "tg.chart", "stepId": choice_id, "answerType": "choice", "prompt": text("tg.q.chart"), "decomposes": False,
                "options": [{"id": i, "key": f"tg.q.chart.{i}"} for i in ("bands", "sticks", "histogram", "pie")]})
    return out


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    serie = series.parse_serie(input, series.MODES)
    dec = Decimals(options)
    trace = Trace(PAGE, series.echo(input, serie), options.get("locale", "fr"))
    series.statement(trace, serie, dec)
    kind = _kind(serie)

    trace.phase("table", "tg.phase.table")
    _type_step(trace, kind)
    table_id, ids = _table_step(trace, serie, dec)

    trace.phase("charts", "tg.phase.charts")
    choice_id = _choice_step(trace, serie)
    angle_ids = _charts(trace, serie, dec)
    _reading(trace, serie, dec, ids)
    pie_id = next((s.id for s in trace.steps if s.kind == "tg.pie"), None)

    trace.conclusion = [result(f"tg.conclusion.{kind}")]
    trace.summary = {
        "n": serie.n, "type": kind,
        "frequencies": [_plain(f) for f in _frequencies(serie)],
        "cumulated": [_plain(series.frequency_percent(c, serie.n)) for c in accumulate(serie.counts)] if ids.cumulated else None,
        "densities": [_plain(d) for d in _densities(serie)] if ids.density else None,
        "angles": [_plain(a) for a in _angles(serie)] if angle_ids else None,
    }
    trace.questions = _questions(serie, dec, table_id, choice_id, pie_id)
    return trace.to_dict()


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    serie = series.parse_serie(context, series.MODES)
    name = kind.removeprefix("tg.")
    if name == "chart":
        choice = str(answer.get("choice", ""))
        if choice not in ("bands", "sticks", "histogram", "pie"):
            raise InvalidInput("tg.check.no_choice", field="choice")
        expected = {"qualitative": ("bands", "pie"), "discrete": ("sticks",), "continuous": ("histogram",)}[_kind(serie)]
        if choice in expected:
            return series.verdict("correct", "tg.check.chart.either" if len(expected) > 1 else None)
        return series.verdict("incorrect", f"tg.check.chart.{_kind(serie)}", [choice])
    if name == "frequency":
        i = _frequency_row(serie)
        share = _frequencies(serie)[i]
        traps = [(share / 100, "tg.check.frequency.proportion"), (Integer(serie.counts[i]), "tg.check.frequency.count")]
        return series.check_number(answer, share, note="tg.check.frequency", traps=traps)
    if name == "cumulated" and serie.labels is None:
        k = _cumulated_row(serie)
        running = sum(serie.counts[: k + 1])
        traps = [(_frequencies(serie)[k], "tg.check.cumulated.simple"), (Integer(running), "tg.check.cumulated.count")]
        return series.check_number(answer, series.frequency_percent(running, serie.n), note="tg.check.cumulated", traps=traps)
    if name == "density" and serie.classes:
        i = _density_row(serie)
        density = _densities(serie)[i]
        width = serie.amplitudes()[i]
        given = str(answer.get("value", ""))
        # The density of a proportion (not in percent) is a consistent writing too.
        # Compared with four decimals, as a proportion is small.
        fine = Decimals({"rounding": 4})
        if parse_number(given, field="value") != 0 and fine.compare(parse_number(given, field="value"), density / 100) == "correct":
            return series.verdict("valid-alternative", "tg.check.density.proportion")
        traps = [(Integer(serie.counts[i]) / width, "tg.check.density.counts"), (_frequencies(serie)[i], "tg.check.density.frequency")]
        return series.check_number(answer, density, note="tg.check.density", traps=traps)
    if name == "angle" and serie.labels is not None:
        i = _angle_row(serie)
        traps = [(_frequencies(serie)[i], "tg.check.angle.percent")]
        return series.check_number(answer, _angles(serie)[i], note="tg.check.angle", traps=traps)
    raise InvalidInput("tg.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    # Every other short exercise is about a qualitative variable.
    if level <= 1 and seed % 2 == 0:
        counts = [4 + (seed // 2 + step) % 9 for step in (0, 4, 2, 7)]
        return {"mode": "qualitative", "qualitative": [[name, str(count)] for name, count in zip("ABCD", counts, strict=True)]}
    return series.generate_input(level, seed)
