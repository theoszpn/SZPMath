"""The LaTeX printer, with the French conventions of the courses."""

from __future__ import annotations

from fractions import Fraction

from sympy import Rational, latex


def to_latex(expr, locale: str = "fr") -> str:
    """LaTeX of an exact expression: decimal comma in French, ln for the natural logarithm."""
    return latex(
        expr,
        decimal_separator="comma" if locale == "fr" else "period",
        ln_notation=True,
        mul_symbol=None,
        fold_short_frac=False,
    )


def decimal_latex(value, decimals: int = 2, locale: str = "fr") -> tuple[str, bool] | None:
    """The decimal writing of a rational that is not an integer, and whether it is exact.

    `28/5` gives `("5,6", True)`; `20/3` gives `("6,67", False)` at two decimals. An integer, or anything
    that is not a rational number, gives None: there is nothing to add to its exact writing.
    """
    if not isinstance(value, Rational) or value.q == 1:
        return None
    denominator, places = value.q, 0
    for prime in (2, 5):
        while denominator % prime == 0:
            denominator //= prime
    exact = denominator == 1
    if exact:
        while (value * 10**places).q != 1:
            places += 1
    else:
        places = decimals
    rounded = round(Fraction(value.p, value.q) * 10**places)
    digits = str(abs(rounded)).rjust(places + 1, "0")
    separator = "{,}" if locale == "fr" else "."
    sign = "-" if rounded < 0 else ""
    return f"{sign}{digits[:-places]}{separator}{digits[-places:]}" if places else f"{sign}{digits}", exact


def point_latex(coordinates, locale: str = "fr") -> str:
    """A point or a vector as the courses write it: coordinates between parentheses, separated by semicolons."""
    return r"\left(" + r" \,;\, ".join(c if isinstance(c, str) else to_latex(c, locale) for c in coordinates) + r"\right)"
