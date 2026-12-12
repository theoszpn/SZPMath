"""Decimal writing for the pages that compute as on a calculator (SPEC §11.7).

The engine never computes with rounded numbers: a value keeps its exact SymPy object and only
its writing is a decimal. `Decimals` holds the two numbers of decimals of a `solve`
(`rounding` for final results, `precision` for intermediate values) and writes values with them.

Two writings exist:
- `exact`    never rounded: an integer, a short decimal (`1,5`), otherwise the fraction;
- `rounded`  a decimal at the asked number of places, with whether it is exact.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any

from sympy import Expr, N, Rational

from ..printing import to_latex

APPROX = r"\approx"


def to_fraction(expr: Any) -> Fraction:
    """The number as a fraction: exactly for a rational, to 40 digits otherwise."""
    if isinstance(expr, Rational):
        return Fraction(int(expr.p), int(expr.q))
    return Fraction(str(N(expr, 40)))


def round_half_up(value: Fraction, places: int) -> Fraction:
    """Rounding as taught: 0,125 gives 0,13 and -0,125 gives -0,13."""
    scaled = abs(value) * 10**places
    rounded = Fraction(int(scaled + Fraction(1, 2)), 10**places)
    return -rounded if value < 0 else rounded


def _digits(value: Fraction, places: int, locale: str, strip: bool) -> str:
    units = abs(value) * 10**places
    assert units.denominator == 1
    text = str(units.numerator).rjust(places + 1, "0")
    whole, decimals = (text[:-places], text[-places:]) if places else (text, "")
    if strip:
        decimals = decimals.rstrip("0")
    sign = "-" if value < 0 else ""
    separator = "{,}" if locale == "fr" else "."
    return f"{sign}{whole}{separator}{decimals}" if decimals else f"{sign}{whole}"


class Decimals:
    def __init__(self, options: dict | None = None):
        options = options or {}
        self.final = min(max(int(options.get("rounding", 2)), 0), 8)
        self.work = min(max(int(options.get("precision", 4)), self.final), 10)
        self.locale = options.get("locale", "fr")

    def places(self, final: bool) -> int:
        return self.final if final else self.work

    def rounded(self, expr: Any, final: bool = False) -> tuple[str, bool]:
        """The decimal writing and whether it is exact. An exact writing drops its last zeros (`72`, `5,6`)."""
        places = self.places(final)
        value = to_fraction(expr)
        shown = round_half_up(value, places)
        exact = isinstance(expr, Rational) and shown == value
        return _digits(shown, places, self.locale, strip=exact), exact

    def exact(self, expr: Any) -> str:
        """The exact writing: a short decimal when there is one, the fraction (or the symbolic form) otherwise."""
        if isinstance(expr, Rational):
            value = to_fraction(expr)
            if round_half_up(value, self.work) == value:
                return _digits(value, self.work, self.locale, strip=True)
        return to_latex(expr, self.locale)

    def tail(self, expr: Any, final: bool = False) -> str:
        """What follows a computation: `= 8`, `= \\frac{5}{3} \\approx 1,67`, `\\approx 0,0474`."""
        shown, exact = self.rounded(expr, final)
        if exact:
            return f"= {shown}"
        if isinstance(expr, Rational):
            return rf"= {to_latex(expr, self.locale)} {APPROX} {shown}"
        return f"{APPROX} {shown}"

    def value(self, owner: Any, expr: Any, role: str, derivation: str | None = None, *, final: bool = False, style: str = "rounded",
              concepts: tuple[str, ...] = ()) -> str:
        """A value of the trace written in decimals. `owner` is a step (the value is produced by it) or the trace (a given)."""
        if style == "exact":
            return owner.value(expr, role, derivation=derivation, concepts=concepts, latex=self.exact(expr))
        shown, exact = self.rounded(expr, final)
        return owner.value(expr, role, derivation=derivation, concepts=concepts, latex=shown, approx=None if exact else shown)

    @staticmethod
    def relation(trace: Any, value_id: str) -> str:
        """`=` before a value written exactly, `≈` before a rounded one."""
        return APPROX if "approx" in trace.values[value_id] else "="

    def shown(self, trace: Any, value_id: str) -> str:
        """`= 5,6` or `≈ 5,57`, the value being clickable."""
        return f"{self.relation(trace, value_id)} {trace.ref(value_id)}"

    def compare(self, given: Expr, expected: Any, final: bool = True) -> str:
        """How a typed number compares with the exact one: `correct`, `close` (one unit of the last decimal) or `wrong`."""
        places = self.places(final)
        unit = Fraction(1, 10**places)
        answer, reference = to_fraction(given), to_fraction(expected)
        if answer == reference or round_half_up(answer, places) == round_half_up(reference, places) and abs(answer - reference) < unit:
            return "correct"
        return "close" if abs(answer - reference) <= unit else "wrong"



def grade(dec: Decimals, typed: dict, expected: dict[str, Any], *, final: bool = True, field: str = "values") -> tuple[str, list[str]]:
    """Grades several typed numbers against the exact ones.

    Returns the verdict (`correct`, `valid-alternative` when an answer is one unit of the last decimal away,
    as after rounding intermediate values, or `incorrect`) and the ids of the wrong answers.
    An answer that cannot be read raises `InvalidInput` on `<field>.<id>`.
    """
    from ..parsing import parse_number

    wrong, close = [], False
    for key, reference in expected.items():
        outcome = dec.compare(parse_number(str(typed.get(key, "")), field=f"{field}.{key}"), reference, final)
        if outcome == "wrong":
            wrong.append(key)
        close = close or outcome == "close"
    return ("incorrect" if wrong else "valid-alternative" if close else "correct"), wrong
