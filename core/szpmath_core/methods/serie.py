"""One statistical series of the Statistique descriptive module (SPEC §11.4, §12.3).

A series comes as raw values, as values with their counts, as classes with their counts, or
(tables and graphs only) as the modalities of a qualitative variable. It is read exactly into a
`Serie`; a raw series and the same series written as a table give the same results.

The helpers that take a `step` add values to the trace, each with the computation behind it,
and return them next to the exact numbers. The divisor of the variance is `n` (`V_x`), the
corrected one `n - 1` (`V'_x`).
"""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass
from itertools import pairwise

from sympy import Expr, Integer, Rational, sqrt

from ..errors import InvalidInput
from ..parsing import parse_number, parse_table
from ..trace.charts import bars, cumulative, histogram
from ..trace.figures import cell, table
from ..trace.model import Step, Trace, math, paragraph, plain, tex
from .decimales import Decimals, grade
from .descriptive import Stat, number, total

NUMERIC = ("brute", "effectifs", "classes")
MODES = (*NUMERIC, "qualitative")
MAX_VALUES = 200
MAX_ROWS = 30
MAX_MODALITIES = 12
MAX_TOTAL = 1_000_000


@dataclass
class Serie:
    mode: str
    values: list[Rational]  # distinct values in increasing order; class centres for classes; empty if qualitative
    counts: list[int]  # n_i, in the order of `values` (or of `labels`)
    bounds: list[tuple[Rational, Rational]] | None = None  # classes
    labels: list[str] | None = None  # qualitative

    @property
    def n(self) -> int:
        return sum(self.counts)

    @property
    def classes(self) -> bool:
        return self.bounds is not None

    def cumulated(self) -> list[int]:
        """The running totals N_i."""
        out, running = [], 0
        for count in self.counts:
            running += count
            out.append(running)
        return out

    def index_at(self, rank: int) -> int:
        """The row holding the observation of this rank (1 to n) in the sorted series."""
        return next(i for i, total_ in enumerate(self.cumulated()) if total_ >= rank)

    def value_at(self, rank: int) -> Rational:
        return self.values[self.index_at(rank)]

    def expanded(self) -> list[Rational]:
        """The sorted observations (for a series of moderate size)."""
        return [v for v, c in zip(self.values, self.counts, strict=True) for _ in range(c)]

    def weighted(self, function) -> Expr:
        """`Σ n_i f(x_i)`, exactly."""
        return sum((c * function(v) for v, c in zip(self.values, self.counts, strict=True)), Integer(0))

    def mean(self) -> Rational:
        return self.weighted(lambda v: v) / self.n

    def variance(self, divisor: str = "n") -> Rational:
        m = self.mean()
        return self.weighted(lambda v: (v - m) ** 2) / (self.n if divisor == "n" else self.n - 1)

    def central_moment(self, order: int) -> Rational:
        m = self.mean()
        return self.weighted(lambda v: (v - m) ** order) / self.n

    # ----- positions -----
    def median_of_ranks(self, first: int, last: int) -> tuple[Rational, list[int]]:
        """The median of the sorted observations of ranks `first` to `last`, and the one or two ranks used."""
        size = last - first + 1
        ranks = [first + (size - 1) // 2] if size % 2 else [first + size // 2 - 1, first + size // 2]
        return sum((self.value_at(r) for r in ranks), Integer(0)) / len(ranks), ranks

    def quantile_class(self, share: Rational) -> tuple[int, Rational]:
        """For classes: the class where the cumulated count reaches `share·n`, and the value by linear interpolation."""
        target = share * self.n
        before = 0
        for i, count in enumerate(self.counts):
            if count and before + count >= target:
                a, b = self.bounds[i]
                return i, a + (b - a) * (target - before) / count
            before += count
        raise AssertionError("share above 1")

    def median(self) -> Rational:
        if self.classes:
            return self.quantile_class(Rational(1, 2))[1]
        return self.median_of_ranks(1, self.n)[0]

    def quartile_ranks(self, which: int) -> tuple[int, int]:
        """The ranks of the half used for Q1 (which=1) or Q3 (which=3); for odd n the middle one is in neither."""
        half = self.n // 2
        return (1, half) if which == 1 else (self.n - half + 1, self.n)

    def quartile(self, which: int) -> Rational:
        if self.classes:
            return self.quantile_class(Rational(which, 4))[1]
        return self.median_of_ranks(*self.quartile_ranks(which))[0]

    # ----- frequencies -----
    def amplitudes(self) -> list[Rational]:
        return [b - a for a, b in self.bounds]

    def equal_widths(self) -> bool:
        return len(set(self.amplitudes())) <= 1

    def densities(self) -> list[Rational]:
        """`d_i = f_i / amplitude`, the frequency in percent as in the course: percent per unit."""
        return [Rational(100 * c, self.n) / (b - a) for c, (a, b) in zip(self.counts, self.bounds, strict=True)]

    def modes(self) -> list[int]:
        """The rows of the mode(s): largest count, or largest density for classes. Empty when every row ties."""
        heights = self.densities() if self.classes else self.counts
        top = max(heights)
        found = [i for i, h in enumerate(heights) if h == top]
        return [] if len(found) == len(heights) and len(heights) > 1 else found


def _filled(data: object) -> list[int]:
    """The typed row numbers of the rows that are not left empty, to name a bad cell."""
    return [r for r, row in enumerate(data or []) if any(str(c if c is not None else "").strip() for c in row)]


def _count(value: Rational, field: str) -> int:
    if value.q != 1 or value <= 0:
        raise InvalidInput("sd.error.count", field=field)
    return int(value)


def parse_serie(input: dict, modes: tuple[str, ...] = NUMERIC) -> Serie:
    """Reads `{mode, brute | effectifs | classes | qualitative}`. A bad cell is named `<mode>.<row>.<column>`."""
    mode = input.get("mode", "brute")
    if mode not in MODES:
        raise InvalidInput("sd.error.mode", field="mode")
    if mode not in modes:
        raise InvalidInput("sd.error.qualitative" if mode == "qualitative" else "sd.error.mode", field="mode")
    data = input.get(mode)
    if data is None:
        data = []
    if mode == "brute":
        rows = parse_table(data, 1, mode, min_rows=2, max_rows=MAX_VALUES)
        tally = Counter(row[0] for row in rows)
        values = sorted(tally)
        return Serie(mode, values, [tally[v] for v in values])
    if mode == "qualitative":
        return _qualitative(data)

    width = 2 if mode == "effectifs" else 3
    rows = parse_table(data, width, mode, min_rows=1 if mode == "effectifs" else 2, max_rows=MAX_ROWS)
    places = _filled(data)
    if mode == "effectifs":
        pairs = [(row[0], _count(row[1], f"{mode}.{r}.1"), r) for r, row in zip(places, rows, strict=True)]
        seen: set = set()
        for value, _, r in pairs:
            if value in seen:
                raise InvalidInput("sd.error.duplicate", field=f"{mode}.{r}.0")
            seen.add(value)
        pairs.sort()
        serie = Serie(mode, [p[0] for p in pairs], [p[1] for p in pairs])
    else:
        triples = []
        for r, row in zip(places, rows, strict=True):
            if row[1] <= row[0]:
                raise InvalidInput("sd.error.bounds", field=f"{mode}.{r}.1")
            triples.append((row[0], row[1], _count(row[2], f"{mode}.{r}.2"), r))
        triples.sort()
        for previous, current in pairwise(triples):
            if current[0] != previous[1]:
                raise InvalidInput("sd.error.gap", field=f"{mode}.{current[3]}.0")
        bounds = [(t[0], t[1]) for t in triples]
        serie = Serie(mode, [(a + b) / 2 for a, b in bounds], [t[2] for t in triples], bounds=bounds)
    if serie.n < 2:
        raise InvalidInput("table.error.too_few", field=mode, params={"min": "2"})
    if serie.n > MAX_TOTAL:
        raise InvalidInput("sd.error.total", field=mode)
    return serie


def _qualitative(data: object) -> Serie:
    if not isinstance(data, list) or not all(isinstance(row, list) for row in data):
        raise InvalidInput("table.error.shape", field="qualitative")
    labels, counts = [], []
    for r, row in enumerate(data):
        cells = [str(c if c is not None else "").strip() for c in row]
        if not any(cells):
            continue
        if len(cells) != 2:
            raise InvalidInput("table.error.shape", field="qualitative")
        if not cells[0] or len(cells[0]) > 24 or any(c in cells[0] for c in "\\{}$[]|<>"):
            raise InvalidInput("sd.error.label", field=f"qualitative.{r}.0")
        if cells[0] in labels:
            raise InvalidInput("sd.error.duplicate", field=f"qualitative.{r}.0")
        labels.append(cells[0])
        counts.append(_count(parse_number(cells[1], field=f"qualitative.{r}.1"), f"qualitative.{r}.1"))
    if len(labels) < 2:
        raise InvalidInput("table.error.too_few", field="qualitative", params={"min": "2"})
    if len(labels) > MAX_MODALITIES:
        raise InvalidInput("table.error.too_many", field="qualitative", params={"max": str(MAX_MODALITIES)})
    return Serie("qualitative", [], counts, labels=labels)


# ---------------------------------------------------------------------------
# In a trace
# ---------------------------------------------------------------------------

def class_latex(dec: Decimals, a: Rational, b: Rational) -> str:
    """A class, written `]a ; b]` as in the course."""
    return rf"\left]{dec.exact(a)} ; {dec.exact(b)}\right]"


def data_table(serie: Serie, dec: Decimals) -> dict:
    """The series as typed: a table of values or classes and counts."""
    if serie.classes:
        rows = [[cell(class_latex(dec, a, b)), cell(str(c))] for (a, b), c in zip(serie.bounds, serie.counts, strict=True)]
        return table([cell(r"\left]a_i ; b_i\right]"), cell("n_i")], rows)
    return table([cell("x_i"), cell("n_i")], [[cell(dec.exact(v)), cell(str(c))] for v, c in zip(serie.values, serie.counts, strict=True)])


def sorted_latex(serie: Serie, dec: Decimals, limit: int = 60) -> str:
    """The sorted raw series on one line; a long one keeps its first and last values."""
    shown = [dec.exact(v) for v in serie.expanded()]
    if len(shown) > limit:
        shown = [*shown[: limit - 10], r"\dots", *shown[-5:]]
    lines = [r" \;;\; ".join(shown[i : i + 12]) for i in range(0, len(shown), 12)]
    if len(lines) == 1:
        return lines[0]
    return r"\begin{aligned} & " + r" \;; \\ & ".join(lines) + r"\end{aligned}"


def statement(trace: Trace, serie: Serie, dec: Decimals) -> None:
    """The opening of every explanation: the series, sorted if raw, and its effectif total."""
    trace.intro.append(paragraph(f"sd.intro.{serie.mode}", n=plain(serie.n)))
    if serie.mode == "brute":
        trace.intro.append(math(sorted_latex(serie, dec)))
    elif serie.mode != "qualitative":
        trace.intro.append(data_table(serie, dec))


def _sum(serie: Serie, term) -> str:
    """A written weighted sum: `2 \\times 3 + 5 + …`, each `term(value)` multiplied by its count."""
    return total([term(v) if c == 1 else rf"{c} \times {term(v)}" for v, c in zip(serie.values, serie.counts, strict=True)])


def mean_value(step: Step, dec: Decimals, serie: Serie, *, concepts: tuple[str, ...] = ("moyenne",)) -> Stat:
    value = serie.mean()
    derivation = rf"\bar x = \frac{{{_sum(serie, lambda v: number(dec, v))}}}{{{serie.n}}} {dec.tail(value, True)}"
    return Stat(dec.value(step, value, "mean", derivation, final=True, concepts=concepts), value)


def _mean_body(dec: Decimals, serie: Serie) -> str:
    """`\\bar x = \\frac{sum}{n}`: the sum written term by term, then added up (a long series keeps only the general formula)."""
    if len(serie.values) > 12:
        return r"\bar x"
    weighted = sum((v * c for v, c in zip(serie.values, serie.counts, strict=True)), Integer(0))
    body = rf"\bar x = \frac{{{_sum(serie, lambda v: number(dec, v))}}}{{{serie.n}}}"
    return body + (rf" = \frac{{{dec.exact(weighted)}}}{{{serie.n}}}" if len(serie.values) > 1 else "")


def mean_line(trace: Trace, dec: Decimals, serie: Serie, mean: Stat) -> dict:
    """The mean as displayed: the substitution in the formula, then its value (clickable)."""
    return math(rf"{_mean_body(dec, serie)} {dec.shown(trace, mean.id)}", [mean.id])


def mean_formula(serie: Serie) -> str:
    """The general formula that goes with the series."""
    if serie.mode == "brute":
        return r"\bar x = \frac{1}{n}\sum x_i"
    return r"\bar x = \frac{1}{n}\sum n_i c_i" if serie.classes else r"\bar x = \frac{1}{n}\sum n_i x_i"


def variance_value(step: Step, dec: Decimals, serie: Serie, mean: Stat, divisor: str = "n") -> Stat:
    """`V_x` (divisor `n`) or `V'_x` (divisor `n - 1`), from the definition."""
    value = serie.variance(divisor)
    name = "V_x" if divisor == "n" else "V'_x"
    size = serie.n if divisor == "n" else serie.n - 1
    derivation = rf"{name} = \frac{{{_sum(serie, lambda v: rf'\left({dec.exact(v)} - {number(dec, mean.value)}\right)^2')}}}{{{size}}} {dec.tail(value, True)}"
    return Stat(dec.value(step, value, "variance", derivation, final=True, concepts=("variance",)), value)


def std_value(step: Step, dec: Decimals, variance: Stat, divisor: str = "n") -> Stat:
    value = sqrt(variance.value)
    name, under = (r"\sigma_x", "V_x") if divisor == "n" else (r"\sigma'_x", "V'_x")
    derivation = rf"{name} = \sqrt{{{under}}} = \sqrt{{{dec.exact(variance.value)}}} {dec.tail(value, True)}"
    return Stat(dec.value(step, value, "std", derivation, final=True, concepts=("ecart-type",)), value)


def _position(step: Step, dec: Decimals, serie: Serie, name: str, share: Rational, ranks: tuple[int, int], role: str, concept: str) -> Stat:
    """A median or a quartile: by interpolation for classes, else the median of the ranks `ranks`, explained in `step`."""
    if serie.classes:
        i, value = serie.quantile_class(share)
        a, b = serie.bounds[i]
        before = serie.cumulated()[i] - serie.counts[i]
        target = share * serie.n
        derivation = (rf"{name} = {dec.exact(a)} + \left({dec.exact(b)} - {number(dec, a)}\right) \times "
                      rf"\frac{{{dec.exact(target)} - {before}}}{{{serie.counts[i]}}} {dec.tail(value, True)}")
        vid = dec.value(step, value, role, derivation, final=True, concepts=(concept,))
        step.add(paragraph("sd.position.class", name=tex(name), klass=tex(class_latex(dec, a, b)), target=tex(dec.exact(target))),
                 math(rf"{name} = a_i + (b_i - a_i)\,\frac{{{dec.exact(share)}\,n - N_{{i-1}}}}{{n_i}}"),
                 math(derivation.replace(dec.tail(value, True), dec.shown(step.trace, vid)), [vid]))
        return Stat(vid, value)
    value, used = serie.median_of_ranks(*ranks)
    if len(used) == 1:
        derivation = rf"{name} = x_{{({used[0]})}} {dec.tail(value, True)}"
    else:
        low, high = (serie.value_at(r) for r in used)
        derivation = rf"{name} = \frac{{x_{{({used[0]})}} + x_{{({used[1]})}}}}{{2}} = \frac{{{dec.exact(low)} + {number(dec, high)}}}{{2}} {dec.tail(value, True)}"
    vid = dec.value(step, value, role, derivation, final=True, concepts=(concept,))
    step.add(paragraph(f"sd.position.{'one' if len(used) == 1 else 'two'}", name=tex(name), first=plain(ranks[0]), last=plain(ranks[1]),
                       size=plain(ranks[1] - ranks[0] + 1), rank=plain(used[0]), next=plain(used[-1])),
             math(derivation.replace(dec.tail(value, True), dec.shown(step.trace, vid)), [vid]))
    return Stat(vid, value)


def median_value(step: Step, dec: Decimals, serie: Serie) -> Stat:
    return _position(step, dec, serie, "M_e", Rational(1, 2), (1, serie.n), "median", "mediane")


def quartile_value(step: Step, dec: Decimals, serie: Serie, which: int) -> Stat:
    """Q1 or Q3 (`which` 1 or 3)."""
    return _position(step, dec, serie, f"Q_{which}", Rational(which, 4), serie.quartile_ranks(which), "quartile", "quartile")


def frequency_percent(count: int, n: int) -> Rational:
    return Rational(100 * count, n)


def diagram(serie: Serie) -> dict:
    """Bars for a discrete series, the histogram of densities (heights = counts when the classes are equal) for classes."""
    if serie.classes:
        equal = serie.equal_widths()
        heights = serie.counts if equal else serie.densities()
        return histogram("sd.chart.histogram", [(a, b, h) for (a, b), h in zip(serie.bounds, heights, strict=True)],
                         x_key="sd.axis.x", y_key="sd.axis.count" if equal else "sd.axis.density")
    return bars("sd.chart.bars", list(zip(serie.values, serie.counts, strict=True)), x_key="sd.axis.x", y_key="sd.axis.count")


def cumulative_chart(serie: Serie, *, median: Rational | None = None) -> dict:
    """The cumulated frequencies in percent: a polygon for classes, a staircase for a discrete series.

    With `median`, the 50 % line and the reading of the median are drawn.
    """
    running = serie.cumulated()
    if serie.classes:
        data = [(serie.bounds[0][0], 0)] + [(b, frequency_percent(c, serie.n)) for (_, b), c in zip(serie.bounds, running, strict=True)]
    else:
        data = [(v, frequency_percent(c, serie.n)) for v, c in zip(serie.values, running, strict=True)]
    return cumulative("sd.chart.cumulative", data, step=not serie.classes, level=None if median is None else 50, mark=median,
                      x_key="sd.axis.x", y_key="sd.axis.cumulative")


# ---------------------------------------------------------------------------
# New exercises
# ---------------------------------------------------------------------------

def generate_input(level: int, seed: int) -> dict:
    """A series of the test's size: level 1 a short raw series, level 2 a table of counts, level 3 unequal classes."""
    rng = random.Random(seed)
    if level <= 1:
        size = rng.choice([9, 11, 13])
        start = rng.randint(2, 12)
        return {"mode": "brute", "brute": [[str(rng.randint(start, start + 12))] for _ in range(size)]}
    if level == 2:
        first = rng.randint(0, 3)
        counts = [rng.randint(2, 6), rng.randint(5, 12), rng.randint(8, 15), rng.randint(5, 12), rng.randint(2, 6), rng.randint(1, 4)]
        return {"mode": "effectifs", "effectifs": [[str(first + i), str(c)] for i, c in enumerate(counts)]}
    bound = rng.choice([0, 10, 20])
    rows = []
    for width, low, high in zip([10, 10, 5, 5, 20], [4, 8, 8, 6, 4], [10, 16, 18, 14, 12], strict=True):
        rows.append([str(bound), str(bound + width), str(rng.randint(low, high))])
        bound += width
    return {"mode": "classes", "classes": rows}


def echo(input: dict, serie: Serie, **extra) -> dict:
    """What a trace repeats of its input: the active table and the page's own settings."""
    return {"mode": serie.mode, serie.mode: input.get(serie.mode) or [], **extra}


# ---------------------------------------------------------------------------
# Practice
# ---------------------------------------------------------------------------

def verdict(value: str, note: str | None = None, wrong: list[str] | None = None) -> dict:
    """The answer of a `check`."""
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    if wrong:
        out["wrong"] = wrong
    return out


def check_number(answer: dict, expected: Expr, *, note: str | None = None, traps: list[tuple[Expr, str]] | None = None) -> dict:
    """Grades `answer["value"]`. `traps` are the typical wrong results with the note that explains each."""
    dec = Decimals()
    outcome, _ = grade(dec, {"value": answer.get("value", "")}, {"value": expected}, field="value")
    if outcome != "incorrect":
        return verdict(outcome, "sd.check.rounding" if outcome == "valid-alternative" else None)
    given = parse_number(str(answer.get("value", "")), field="value")
    for trap, trap_note in traps or []:
        if dec.compare(given, trap) == "correct":
            return verdict(outcome, trap_note, ["value"])
    return verdict(outcome, note, ["value"])
