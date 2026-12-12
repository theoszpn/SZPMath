"""Exact quantities that many others are built on (SPEC §11.7).

A fit on logarithms, or a gradient descent through sigmoids, nests each quantity inside the
next ones. SymPy would evaluate and serialise the same subtree thousands of times. `Kept` is the
identity around such a quantity: the expression stays exact, and each one is evaluated and
serialised once.
"""

from __future__ import annotations

from functools import lru_cache

from sympy import Expr, Function, N, srepr
from sympy.core.evalf import prec_to_dps


@lru_cache(maxsize=4096)
def _number(expr: Expr, digits: int) -> Expr:
    return N(expr, digits)


@lru_cache(maxsize=4096)
def _serialised(expr: Expr) -> str:
    return srepr(expr)


class Kept(Function):
    """The identity. A rational number, or a quantity already kept, is returned as it is."""

    nargs = 1

    @classmethod
    def eval(cls, x: Expr) -> Expr | None:
        return x if x.is_Rational or isinstance(x, Kept) else None

    def _eval_evalf(self, prec: int) -> Expr:
        # evalf asks for many nearby precisions: computing at the next multiple of 50 digits lets them share one result.
        return _number(self.args[0], (prec_to_dps(prec) // 50 + 1) * 50)

    def _eval_is_extended_real(self) -> bool:
        return True

    def _sympyrepr(self, printer) -> str:
        return f"Kept({_serialised(self.args[0])})"


def plain(expr: Expr) -> str:
    """The expression written without the wrappers, for a summary or a test."""
    while expr.has(Kept):  # one pass leaves a wrapper that was around another one
        expr = expr.replace(Kept, lambda inner: inner)
    return str(expr)
