"""Distribution functions and quantiles of the khi-deux, Student and Fisher laws (SPEC §12.4, §12.7), as exact symbolic objects.

They have no closed form: each one is a SymPy function of its arguments and degrees of freedom,
evaluated with mpmath (bundled with SymPy): the distribution functions through the regularised incomplete
gamma and beta functions, the quantiles by inverting them. No table of rounded values is embedded.
`StudentPValue` is the two-sided p-value of a Student statistic, shared by the pages that test with it.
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


def _two_sided(square, df, digits: int):
    x = mpmath.mpf(int(df)) / (int(df) + mpmath.mpf(str(square.evalf(digits))))
    return mpmath.betainc(mpmath.mpf(int(df)) / 2, mpmath.mpf("0.5"), 0, x, regularized=True)


class StudentPValue(Function):
    """`P(|T| >= t)` for `T` with `df` degrees of freedom, given `t²`."""

    nargs = 2

    def _eval_evalf(self, prec: int):
        square, df = self.args
        digits = prec_to_dps(prec) + 5
        with mpmath.workdps(digits):
            return Float(mpmath.nstr(_two_sided(square, df, digits), digits), digits)

    def _eval_is_extended_real(self) -> bool:
        return True


class Khi2Cdf(Function):
    """`P(X <= x)` for `X` following the khi-deux law with `k` degrees of freedom (`x >= 0`)."""

    nargs = 2

    def _eval_evalf(self, prec: int):
        x, k = self.args
        digits = prec_to_dps(prec) + 5
        with mpmath.workdps(digits):
            found = mpmath.gammainc(mpmath.mpf(int(k)) / 2, 0, mpmath.mpf(_written(x)) / 2, regularized=True)
            return Float(mpmath.nstr(found, digits), digits)

    def _eval_is_extended_real(self) -> bool:
        return True


class StudentCdf(Function):
    """`P(T <= t)` for `T` following the Student law with `k` degrees of freedom (any real `t`)."""

    nargs = 2

    def _eval_evalf(self, prec: int):
        t, k = self.args
        digits = prec_to_dps(prec) + 5
        with mpmath.workdps(digits):
            value = mpmath.mpf(_written(t))
            half_tail = _two_sided(Float(str(value**2), digits), k, digits) / 2
            found = 1 - half_tail if value >= 0 else half_tail
            return Float(mpmath.nstr(found, digits), digits)

    def _eval_is_extended_real(self) -> bool:
        return True


class FisherCdf(Function):
    """`P(F <= x)` for `F` following the Fisher law with `d1` and `d2` degrees of freedom (`x >= 0`)."""

    nargs = 3

    def _eval_evalf(self, prec: int):
        x, d1, d2 = self.args
        digits = prec_to_dps(prec) + 5
        with mpmath.workdps(digits):
            value = mpmath.mpf(_written(x))
            ratio = int(d1) * value / (int(d1) * value + int(d2))
            found = mpmath.betainc(mpmath.mpf(int(d1)) / 2, mpmath.mpf(int(d2)) / 2, 0, ratio, regularized=True)
            return Float(mpmath.nstr(found, digits), digits)

    def _eval_is_extended_real(self) -> bool:
        return True


@lru_cache(maxsize=256)
def _khi2_root(k: int, probability: str, digits: int) -> mpmath.mpf:
    """`x` with `P(X <= x) = probability` for the khi-deux law, by bisection."""
    with mpmath.workdps(digits + 10):
        target = mpmath.mpf(probability)
        right = mpmath.mpf(1)
        while mpmath.gammainc(mpmath.mpf(k) / 2, 0, right / 2, regularized=True) < target:
            right *= 2
        left = mpmath.mpf(0)
        for _ in range(int((digits + 5) * 3.33) + 10):
            middle = (left + right) / 2
            if mpmath.gammainc(mpmath.mpf(k) / 2, 0, middle / 2, regularized=True) < target:
                left = middle
            else:
                right = middle
        return +((left + right) / 2)


class Khi2Quantile(Function):
    """`x` such that `P(X <= x) = probability` for the khi-deux law with `k` degrees of freedom."""

    nargs = 2

    def _eval_evalf(self, prec: int):
        probability, k = self.args
        digits = prec_to_dps(prec) + 5
        return Float(mpmath.nstr(_khi2_root(int(k), _written(probability), digits), digits), digits)

    def _eval_is_extended_real(self) -> bool:
        return True
