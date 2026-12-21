"""What the Probabilités pages share (SPEC §11.5, §12.4).

Probabilities stay exact (rationals, or SymPy expressions for the laws that need `exp` and `erf`);
only their writing is decimal, through `methods/decimales.py`. The helpers here:

- exact functions of the usual laws (`binomial_pmf`, `poisson_pmf`, `geometric_pmf`, `normal_cdf`);
- `Event` and its probability on a discrete law;
- `explain_moments`: the table x_i p_i, x_i² p_i and E(X), E(X²), V(X), σ with Koenig's formula,
  the same steps for every discrete law (shared strings `pb.*`);
- `law_table` and `law_bars`: the table and the bar chart of a discrete law.
"""

from __future__ import annotations

from dataclasses import dataclass

from sympy import Expr, Integer, Rational, erf, exp, factorial, sqrt
from sympy import binomial as _binomial

from ..errors import InvalidInput
from ..parsing import parse_number
from ..trace.charts import bars
from ..trace.figures import cell, table
from ..trace.model import Step, Trace, math, paragraph, text
from .decimales import Decimals, grade, round_half_up, to_fraction
from .descriptive import number, total

# ---------- exact functions of the usual laws ----------


def binomial_pmf(n: int, p: Expr, k: int) -> Expr:
    return _binomial(n, k) * p**k * (1 - p) ** (n - k)


def poisson_pmf(lam: Expr, k: int) -> Expr:
    return exp(-lam) * lam**k / factorial(k)


def geometric_pmf(p: Expr, k: int) -> Expr:
    """`P(X = k) = (1 - p)^(k-1) p`, the rank of the first success, for `k >= 1`."""
    return (1 - p) ** (k - 1) * p


def normal_cdf(z: Expr) -> Expr:
    """`P(Z <= z)` for the standard normal law, exact: `(1 + erf(z / sqrt 2)) / 2`."""
    return (1 + erf(z / sqrt(2))) / 2


# ---------- events on a discrete law ----------

OPERATORS = ("eq", "le", "lt", "ge", "gt", "between")
EVENT_LATEX = {"eq": "X = {a}", "le": r"X \le {a}", "lt": "X < {a}", "ge": r"X \ge {a}", "gt": "X > {a}", "between": r"{a} \le X \le {b}"}


@dataclass
class Event:
    op: str
    a: Rational
    b: Rational | None = None

    def holds(self, x: Expr) -> bool:
        return {"eq": x == self.a, "le": x <= self.a, "lt": x < self.a, "ge": x >= self.a, "gt": x > self.a,
                "between": self.b is not None and self.a <= x <= self.b}[self.op]

    def latex(self, dec: Decimals) -> str:
        return EVENT_LATEX[self.op].format(a=dec.exact(self.a), b="" if self.b is None else dec.exact(self.b))

    def probability_latex(self, dec: Decimals) -> str:
        return f"P({self.latex(dec)})"


def parse_event(raw: object, field: str = "event") -> Event | None:
    """The event typed on the page; `None` when the value is left empty."""
    if not isinstance(raw, dict) or not str(raw.get("a") or "").strip():
        return None
    op = str(raw.get("op") or "eq")
    if op not in OPERATORS:
        raise InvalidInput("pb.error.event", field=f"{field}.op")
    a = parse_number(str(raw["a"]), field=f"{field}.a")
    if op != "between":
        return Event(op, a)
    if not str(raw.get("b") or "").strip():
        raise InvalidInput("pb.error.event.bound", field=f"{field}.b")
    b = parse_number(str(raw["b"]), field=f"{field}.b")
    if b < a:
        raise InvalidInput("pb.error.event.order", field=f"{field}.b")
    return Event(op, a, b)


def echo_event(event: dict | None) -> dict:
    event = event or {}
    return {"op": str(event.get("op") or "eq"), "a": str(event.get("a") or ""), "b": str(event.get("b") or "")}


def event_probability(xs: list[Expr], ps: list[Expr], event: Event) -> tuple[Expr, list[int]]:
    chosen = [i for i, x in enumerate(xs) if event.holds(x)]
    return sum((ps[i] for i in chosen), Integer(0)), chosen


# ---------- the table, the chart ----------


def law_table(trace: Trace, dec: Decimals, xs: list[Expr], p_ids: list[str], *, name: str = "X") -> dict:
    """The two rows of a law, as a table whose first column names the rows."""
    head = [cell(r"x_i"), *[cell(dec.exact(x)) for x in xs]]
    row = [cell(rf"P({name} = x_i)"), *[cell(trace.ref(i)) for i in p_ids]]
    return table(head, [row])


def law_bars(xs: list[Expr], ps: list[Expr], *, marked: list[Expr] | None = None) -> dict:
    return bars("pb.chart.law", list(zip(xs, ps, strict=True)), x_key="pb.chart.x", y_key="pb.chart.p", marked=marked)


# ---------- E(X), E(X²), V(X), σ ----------


@dataclass
class Moments:
    mean: tuple[str, Expr]
    second: tuple[str, Expr]
    variance: tuple[str, Expr]
    std: tuple[str, Expr]
    steps: dict[str, Step]


def moments_of(xs: list[Expr], ps: list[Expr]) -> tuple[Expr, Expr, Expr, Expr]:
    mean = sum((x * p for x, p in zip(xs, ps, strict=True)), Integer(0))
    second = sum((x**2 * p for x, p in zip(xs, ps, strict=True)), Integer(0))
    variance = second - mean**2
    return mean, second, variance, sqrt(variance)


def explain_moments(trace: Trace, dec: Decimals, phase: str, xs: list[Expr], ps: list[Expr], p_ids: list[str], *, name: str = "X", parent: Step | None = None) -> Moments:
    """The steps `pb.products`, `pb.expectation`, `pb.second`, `pb.variance`, `pb.std` of a discrete law (children of `parent` when given)."""
    mean, second, variance, std = moments_of(xs, ps)
    steps: dict[str, Step] = {}

    step = steps["products"] = trace.step("pb.products", phase, parent)
    step.title = text("pb.step.products")
    step.concept("esperance", "variance-loi")
    step.add(paragraph("pb.products.intro"))
    rows, first, second_terms = [], [], []
    for x, p, p_id in zip(xs, ps, p_ids, strict=True):
        xp = dec.value(step, x * p, "pb_product", rf"x_i P({name} = x_i) = {number(dec, x)} \times {dec.exact(p)} = {dec.exact(x * p)}", style="exact")
        x2p = dec.value(step, x**2 * p, "pb_product", rf"x_i^2 P({name} = x_i) = {number(dec, x)}^2 \times {dec.exact(p)} = {dec.exact(x**2 * p)}", style="exact")
        rows.append([cell(dec.exact(x)), cell(trace.ref(p_id)), cell(trace.ref(xp)), cell(trace.ref(x2p))])
        first.append(dec.exact(x * p))
        second_terms.append(dec.exact(x**2 * p))
    step.add(table([cell("x_i"), cell(rf"P({name} = x_i)"), cell(rf"x_i P({name} = x_i)"), cell(rf"x_i^2 P({name} = x_i)")], rows))

    step = steps["expectation"] = trace.step("pb.expectation", phase, parent)
    step.title = text("pb.step.expectation")
    step.concept("esperance")
    step.add(paragraph("pb.expectation.intro"), math(rf"E({name}) = \sum_i x_i P({name} = x_i)"))
    mean_id = dec.value(step, mean, "mean", rf"E({name}) = {total(first)} {dec.tail(mean, True)}", final=True, concepts=("esperance",))
    step.add(math(rf"E({name}) {dec.shown(trace, mean_id)}", [mean_id]))

    step = steps["second"] = trace.step("pb.second", phase, parent)
    step.title = text("pb.step.second")
    step.concept("esperance")
    step.add(paragraph("pb.second.intro"), math(rf"E({name}^2) = \sum_i x_i^2 P({name} = x_i)"))
    second_id = dec.value(step, second, "pb_second_moment", rf"E({name}^2) = {total(second_terms)} {dec.tail(second, True)}", final=True, concepts=("esperance",))
    step.add(math(rf"E({name}^2) {dec.shown(trace, second_id)}", [second_id]))

    step = steps["variance"] = trace.step("pb.variance", phase, parent)
    step.title = text("pb.step.variance")
    step.concept("variance-loi", "koenig")
    step.add(paragraph("pb.variance.intro"), math(rf"V({name}) = E({name}^2) - E({name})^2"))
    variance_id = dec.value(step, variance, "variance", rf"V({name}) = {dec.exact(second)} - {number(dec, mean)}^2 {dec.tail(variance, True)}", final=True, concepts=("variance-loi",))
    step.add(math(rf"V({name}) {dec.shown(trace, variance_id)}", [variance_id]))

    step = steps["std"] = trace.step("pb.std", phase, parent)
    step.title = text("pb.step.std")
    step.concept("ecart-type-loi")
    std_id = dec.value(step, std, "std", rf"\sigma({name}) = \sqrt{{V({name})}} = \sqrt{{{dec.exact(variance)}}} {dec.tail(std, True)}", final=True, concepts=("ecart-type-loi",))
    step.add(paragraph("pb.std.intro"), math(rf"\sigma({name}) {dec.shown(trace, std_id)}", [std_id]))
    return Moments((mean_id, mean), (second_id, second), (variance_id, variance), (std_id, std), steps)


def check_probability(answer: dict, expected: Expr, *, note: str | None = None, traps: list[tuple[Expr, str]] | None = None) -> dict:
    """Grades a typed probability at the intermediate precision (4 decimals): the course gives probabilities at 4 decimals.

    One unit of the last decimal is a valid alternative; `traps` are typical wrong results with the note that explains each.
    """
    dec = Decimals()
    outcome, _ = grade(dec, {"value": answer.get("value", "")}, {"value": expected}, final=False, field="value")
    out: dict = {"verdict": outcome}
    if outcome == "valid-alternative":
        out["noteKey"], out["params"] = "sd.check.rounding", {}
    elif outcome == "incorrect":
        given = parse_number(str(answer.get("value", "")), field="value")
        out["wrong"] = ["value"]
        match = next((trap_note for trap, trap_note in traps or [] if dec.compare(given, trap, False) == "correct"), note)
        if match:
            out["noteKey"], out["params"] = match, {}
    return out


# ---------- the standard normal law, shared by the pages that read Phi ----------


def table_z(z: Expr) -> Rational:
    """`z` read as in the table: rounded to two decimals, half away from zero."""
    shown = round_half_up(to_fraction(z), 2)
    return Rational(shown.numerator, shown.denominator)


def reduce_value(trace: Trace, dec: Decimals, step: Step, x: Expr, mean: Expr, sigma: Expr, *, source: str = "x", concepts: tuple[str, ...] = ("centrer-reduire",)) -> tuple[str, Expr]:
    """`z = (x - m) / sigma`, exact, written at two decimals (the table's reading)."""
    z = (x - mean) / sigma
    derivation = (rf"z = \frac{{{source} - m}}{{\sigma}} = \frac{{{dec.exact(x)} - {number(dec, mean)}}}{{{dec.exact(sigma)}}} {dec.tail(z, True)}")
    return dec.value(step, z, "pb_z", derivation, final=True, concepts=concepts), z


def phi_value(trace: Trace, dec: Decimals, step: Step, z: Expr, *, concepts: tuple[str, ...] = ("loi-normale-centree-reduite",)) -> tuple[str, Expr]:
    """`Phi(z)`: exact (`erf`), written at four decimals; for a negative `z` through `1 - Phi(-z)`."""
    shown = dec.rounded(z, True)[0]
    if z >= 0:
        value = normal_cdf(z)
        return dec.value(step, value, "pb_probability", rf"\Phi({shown}) = P(Z \le {shown}) {dec.tail(value)}", concepts=concepts), value
    positive_id, _ = phi_value(trace, dec, step, -z, concepts=concepts)
    value = normal_cdf(z)
    own = rf"\Phi({shown}) = 1 - \Phi({dec.rounded(-z, True)[0]}) = 1 - {trace.ref(positive_id)} {dec.tail(value)}"
    return dec.value(step, value, "pb_probability", own, concepts=concepts), value
