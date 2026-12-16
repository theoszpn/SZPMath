"""Small helpers shared by the Analyse B pages: verdicts, typed answers (infinities included),
comparison of exact values and the writing of functions for generated exercises."""

from __future__ import annotations

from sympy import Expr, N, Rational, Symbol, expand, oo, together

from ..errors import InvalidInput
from ..parsing import parse_expression

_PLUS = ("+inf", "inf", "+oo", "oo", "+∞", "∞", "+infini", "infini")
_MINUS = ("-inf", "-oo", "-∞", "-infini")


def verdict(value: str, note: str | None = None, wrong: list[str] | None = None) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    if wrong:
        out["wrong"] = wrong
    return out


def right_or(note: str, ok: bool) -> dict:
    return verdict("correct") if ok else verdict("incorrect", note)


def typed(raw: object, field: str, symbols: tuple[Symbol, ...] = ()) -> Expr:
    """A typed number or expression; `+inf` and `-inf` are read as infinities."""
    source = str(raw or "").strip().replace("−", "-")
    compact = source.replace(" ", "").lower()
    if compact in _PLUS:
        return oo
    if compact in _MINUS:
        return -oo
    return parse_expression(source, field=field, names={s.name: s for s in symbols})


def real_number(raw: object, field: str) -> Expr:
    """A finite real number typed in a field (`2`, `-1/2`, `1,5`, `sqrt(2)`, `pi`)."""
    value = parse_expression(str(raw or ""), field=field, names={})
    if not value.is_finite or value.is_extended_real is False or value.free_symbols:
        raise InvalidInput("an.error.number", field=field)
    return value


def same(a: Expr, b: Expr) -> bool:
    if a == b:
        return True
    if a in (oo, -oo) or b in (oo, -oo):
        return False
    difference = expand(a - b)
    if difference == 0 or together(difference) == 0:
        return True
    if difference.free_symbols:
        return together(difference).equals(0) is True
    return abs(N(difference, 40)) < Rational(1, 10**25)


def written(expr: Expr) -> str:
    """An expression as a student would type it."""
    return str(expr).replace("**", "^").replace("log", "ln")
