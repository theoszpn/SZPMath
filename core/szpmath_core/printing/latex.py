"""The LaTeX printer, with the French conventions of the courses."""

from __future__ import annotations

from sympy import latex


def to_latex(expr, locale: str = "fr") -> str:
    """LaTeX of an exact expression: decimal comma in French, ln for the natural logarithm."""
    return latex(
        expr,
        decimal_separator="comma" if locale == "fr" else "period",
        ln_notation=True,
        mul_symbol=None,
        fold_short_frac=False,
    )
