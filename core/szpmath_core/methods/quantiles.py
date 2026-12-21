"""Quantiles of the Student and Fisher laws (SPEC §12.7), as exact symbolic objects.

They have no closed form: each one is a SymPy function of its probability and degrees of freedom,
evaluated by inverting the distribution function with mpmath (bundled with SymPy). No table of
rounded values is embedded.
"""

from __future__ import annotations

from functools import lru_cache

import mpmath
from sympy import Float, Function
from sympy.core.evalf import prec_to_dps


@lru_cache(maxsize=256)
def _lower_root(a: str, b: str, tail: str, digits: int) -> mpmath.mpf:
    """`x` in (0, 1) with `I_x(a, b) = tail`, the regularised incomplete beta function, by bisection."""
    with mpmath.workdps(digits + 10):
        left, right = mpmath.mpf(0), mpmath.mpf(1)
        first, second, target = mpmath.mpf(a), mpmath.mpf(b), mpmath.mpf(tail)
        for _ in range(int((digits + 5) * 3.33)):
            middle = (left + right) / 2
            if mpmath.betainc(first, second, 0, middle, regularized=True) < target:
                left = middle
            else:
                right = middle
        return +((left + right) / 2)


def _written(value) -> str:
    """A rational such as 1/20 written for mpmath without going through a float."""
    return str(value.evalf(60))


class StudentQuantile(Function):
    """`t` such that `P(T <= t) = probability` for `T` with `df` degrees of freedom (probability above 0,5)."""

    nargs = 2

    def _eval_evalf(self, prec: int):
        probability, df = self.args
        digits = prec_to_dps(prec) + 5
        x = _lower_root(str(float(df) / 2), "0.5", _written(2 * (1 - probability)), digits)
        with mpmath.workdps(digits):
            return Float(mpmath.nstr(mpmath.sqrt(int(df) * (1 - x) / x), digits), digits)

    def _eval_is_extended_real(self) -> bool:
        return True


class FisherQuantile(Function):
    """`f` such that `P(F <= f) = probability` for `F` with `d1` and `d2` degrees of freedom."""

    nargs = 3

    def _eval_evalf(self, prec: int):
        probability, d1, d2 = self.args
        digits = prec_to_dps(prec) + 5
        x = _lower_root(str(float(d2) / 2), str(float(d1) / 2), _written(1 - probability), digits)
        with mpmath.workdps(digits):
            return Float(mpmath.nstr(int(d2) * (1 - x) / (int(d1) * x), digits), digits)

    def _eval_is_extended_real(self) -> bool:
        return True


class NormalQuantile(Function):
    """`z` such that `P(Z <= z) = probability` for the standard normal law `Z` (probability in the open interval from 0 to 1).

    Evaluated by inverting the distribution function `(1 + erf(z / sqrt 2)) / 2` with mpmath's `erfinv`.
    """

    nargs = 1

    def _eval_evalf(self, prec: int):
        digits = prec_to_dps(prec) + 5
        with mpmath.workdps(digits):
            z = mpmath.sqrt(2) * mpmath.erfinv(2 * mpmath.mpf(_written(self.args[0])) - 1)
            return Float(mpmath.nstr(z, digits), digits)

    def _eval_is_extended_real(self) -> bool:
        return True
