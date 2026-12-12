"""Descriptive statistics of the learning-models module (MA) (SPEC §11.7): data columns as
values of the trace, mean, variance, standard deviation, covariance and correlation.

The divisor is `n` (exercise collections and test) or `n - 1` (slide decks). Every function adds
values to a step, with the computation behind each one, and returns their ids next to the exact
numbers so that a page can go on computing exactly.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

from sympy import Expr, Integer, Rational, sqrt

from ..trace.figures import cell, table, words
from ..trace.model import Step, Trace
from .decimales import Decimals

DIVISORS = ("n", "n-1")
TIMES = r" \times "


@dataclass
class Series:
    """A column of data: its name in LaTeX (`x_1`, `y`), its exact numbers and the values behind them."""

    name: str
    values: list[Rational]
    ids: list[str]

    @property
    def n(self) -> int:
        return len(self.values)


@dataclass
class Stat:
    id: str
    value: Expr


def columns(trace: Trace, dec: Decimals, names: list[str], rows: list[list[Rational]]) -> list[Series]:
    """The columns of a parsed data table as series; every number becomes a given of the trace."""
    return [Series(name, [row[j] for row in rows], [dec.value(trace, row[j], "data", style="exact") for row in rows]) for j, name in enumerate(names)]


def indexed(name: str) -> str:
    """The general term of a series: `x_1` gives `x_{i1}`, `y` gives `y_i`."""
    base, _, sub = name.partition("_")
    return f"{base}_{{i{sub.strip('{}')}}}"


def mean_name(name: str) -> str:
    base, _, sub = name.partition("_")
    return rf"\bar{{{base}}}_{sub}" if sub else rf"\bar{{{base}}}"


def variance_name(name: str, divisor: str) -> str:
    return rf"V\left({name}\right)" if divisor == "n" else rf"s_{{{name}}}^2"


def std_name(name: str, divisor: str) -> str:
    return rf"\sigma_{{{name}}}" if divisor == "n" else rf"s_{{{name}}}"


def cov_name(a: str, b: str) -> str:
    return rf"\operatorname{{cov}}\left({a}, {b}\right)"


def r_name(a: str, b: str) -> str:
    return rf"r_{{{a}{b}}}"


def number(dec: Decimals, value: Expr) -> str:
    """A number inside a computation, in parentheses when negative."""
    shown = dec.exact(value)
    return rf"\left({shown}\right)" if shown.startswith("-") else shown


def total(terms: list[str], limit: int = 8) -> str:
    """A written sum; a long one keeps its first three terms and its last."""
    if len(terms) > limit:
        terms = [*terms[:3], r"\dots", terms[-1]]
    return " + ".join(terms)


def divisor_of(n: int, divisor: str) -> int:
    return n if divisor == "n" else n - 1


def mean(step: Step, dec: Decimals, s: Series) -> Stat:
    value = sum(s.values, Integer(0)) / s.n
    derivation = rf"{mean_name(s.name)} = \frac{{{total([number(dec, v) for v in s.values])}}}{{{s.n}}} {dec.tail(value, True)}"
    return Stat(dec.value(step, value, "mean", derivation, final=True, concepts=("moyenne",)), value)


def variance(step: Step, dec: Decimals, s: Series, m: Expr, divisor: str = "n") -> Stat:
    d = divisor_of(s.n, divisor)
    value = sum(((v - m) ** 2 for v in s.values), Integer(0)) / d
    squares = total([rf"\left({dec.exact(v)} - {number(dec, m)}\right)^2" for v in s.values], 6)
    derivation = rf"{variance_name(s.name, divisor)} = \frac{{{squares}}}{{{d}}} {dec.tail(value, True)}"
    return Stat(dec.value(step, value, "variance", derivation, final=True, concepts=("variance",)), value)


def std(step: Step, dec: Decimals, s: Series, var: Stat, divisor: str = "n") -> Stat:
    value = sqrt(var.value)
    derivation = rf"{std_name(s.name, divisor)} = \sqrt{{{variance_name(s.name, divisor)}}} = \sqrt{{{dec.exact(var.value)}}} {dec.tail(value, True)}"
    return Stat(dec.value(step, value, "std", derivation, final=True, concepts=("ecart-type",)), value)


def covariance(step: Step, dec: Decimals, a: Series, b: Series, ma: Expr, mb: Expr, divisor: str = "n") -> Stat:
    d = divisor_of(a.n, divisor)
    value = sum(((u - ma) * (v - mb) for u, v in zip(a.values, b.values, strict=True)), Integer(0)) / d
    products = total([rf"\left({dec.exact(u)} - {number(dec, ma)}\right)\left({dec.exact(v)} - {number(dec, mb)}\right)" for u, v in zip(a.values, b.values, strict=True)], 4)
    derivation = rf"{cov_name(a.name, b.name)} = \frac{{{products}}}{{{d}}} {dec.tail(value, True)}"
    return Stat(dec.value(step, value, "covariance", derivation, final=True, concepts=("covariance",)), value)


def correlation(step: Step, dec: Decimals, a: Series, b: Series, cov: Stat, va: Stat, vb: Stat, divisor: str = "n") -> Stat | None:
    """The correlation coefficient, or None when one of the series is constant."""
    if va.value == 0 or vb.value == 0:
        return None
    value = cov.value / sqrt(va.value * vb.value)
    derivation = (rf"{r_name(a.name, b.name)} = \frac{{{cov_name(a.name, b.name)}}}{{{std_name(a.name, divisor)}{TIMES}{std_name(b.name, divisor)}}}"
                  rf" = \frac{{{dec.exact(cov.value)}}}{{\sqrt{{{dec.exact(va.value)}}}{TIMES}\sqrt{{{dec.exact(vb.value)}}}}} {dec.tail(value, True)}")
    return Stat(dec.value(step, value, "correlation", derivation, final=True, concepts=("coefficient-de-correlation",)), value)


def describe(step: Step, dec: Decimals, series: list[Series], divisor: str = "n") -> dict[str, dict[str, Stat]]:
    """Mean, variance and standard deviation of each series, shown as one table. Returns them by series name."""
    trace, stats, rows = step.trace, {}, []
    for s in series:
        m = mean(step, dec, s)
        v = variance(step, dec, s, m.value, divisor)
        sd = std(step, dec, s, v, divisor)
        stats[s.name] = {"mean": m, "variance": v, "std": sd}
        rows.append([cell(s.name), cell(trace.ref(m.id)), cell(trace.ref(v.id)), cell(trace.ref(sd.id))])
    head = [words("ma.head.variable"), words("ma.head.mean"), words(f"ma.head.variance.{divisor}"), words("ma.head.std")]
    step.add(table(head, rows))
    return stats


def correlations(step: Step, dec: Decimals, series: list[Series], stats: dict[str, dict[str, Stat]], divisor: str = "n") -> dict[tuple[str, str], Stat | None]:
    """The correlation of every pair, shown as the correlation matrix. Keys are pairs of names, in the order of `series`."""
    trace = step.trace
    out: dict[tuple[str, str], Stat | None] = {}
    for a, b in combinations(series, 2):
        cov = covariance(step, dec, a, b, stats[a.name]["mean"].value, stats[b.name]["mean"].value, divisor)
        out[(a.name, b.name)] = correlation(step, dec, a, b, cov, stats[a.name]["variance"], stats[b.name]["variance"], divisor)
    rows = []
    for a in series:
        line = [cell(a.name)]
        for b in series:
            r = out.get((a.name, b.name)) or out.get((b.name, a.name))
            line.append(cell("1" if a is b else trace.ref(r.id) if r else r"\text{--}"))
        rows.append(line)
    step.add(table([cell(""), *[cell(s.name) for s in series]], rows))
    return out
