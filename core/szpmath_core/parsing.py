"""Parsing of what students type: exact numbers, matrix entries, expressions.

Input is plain text, written as on paper where possible (`2x^2`, `1,5`, `-2/3`, `ln(x)`).
Nothing is evaluated before the text has been checked against a whitelist of characters
and names, because the SymPy parser relies on `eval`.
"""

from __future__ import annotations

import re

from sympy import Abs, Add, E, Expr, Float, Function, Integer, Mul, Pow, Rational, Symbol, cos, exp, log, nan, oo, pi, sin, sqrt, tan, zoo
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    rationalize,
    standard_transformations,
)

from .errors import InvalidInput

_TRANSFORMATIONS = standard_transformations + (implicit_multiplication_application, convert_xor)
# Decimals are exact from the start: `sqrt(1,5)` must not go through a float. The preview keeps them as typed.
_EXACT_TRANSFORMATIONS = standard_transformations + (rationalize, implicit_multiplication_application, convert_xor)
_FUNCTIONS = {
    "sin": sin,
    "cos": cos,
    "tan": tan,
    "exp": exp,
    "ln": log,
    "log": log,
    "sqrt": sqrt,
    "racine": sqrt,
    "abs": Abs,
}
_CONSTANTS = {"pi": pi, "e": E, "oo": oo, "inf": oo}
# The only names the generated code may reach: the constructors the SymPy parser emits.
_GLOBALS = {"__builtins__": {}, "Integer": Integer, "Float": Float, "Rational": Rational, "Symbol": Symbol, "Function": Function,
            "Add": Add, "Mul": Mul, "Pow": Pow}
_REPLACEMENTS = {
    "×": "*", "·": "*", "÷": "/", "−": "-", "–": "-", "π": "pi", "∞": "oo",
    "²": "^2", "³": "^3", "≤": "<=", "≥": ">=",
}
_ALLOWED_CHARS = re.compile(r"^[0-9a-zA-Z_+\-*/^().,\s]*$")
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
_NUMBER = re.compile(r"^\s*([+-]?)\s*(\d+(?:[.,]\d+)?)\s*(?:/\s*(\d+(?:[.,]\d+)?))?\s*$")
_DECIMAL_COMMA = re.compile(r"(?<=\d),(?=\d)")
# `√2`, `√x`, `√x^2`: the sign covers the number or the letter written after it. `√(…)` is left to `sqrt(…)`.
_RADICAL = re.compile(r"√\s*((?:\d+(?:[.,]\d+)?|pi(?![A-Za-z])|[A-Za-z]\d*(?![A-Za-z(]))(?:\^\d+)?)")
# `x√2`, `πx`: a sign spelled out as a name must not glue to its neighbour, or the error would name a word never typed.
_GLUED_SIGNS = re.compile(r"(?<=[A-Za-z0-9])(?=[π∞√])|(?<=[π∞])(?=[A-Za-z0-9])")
_RADICAL_BARS = re.compile(r"√\s*\|([^|]+)\|")
_LOOSE_RADICAL = re.compile(r"√(?!\s*\()")
# Two numbers with only a space between them: `1 2` would silently be read as the product 2.
_SPACED_NUMBERS = re.compile(r"\d[.,]?\s+[.,]?\d")
_BARS = re.compile(r"\|([^|]+)\|")
_RELATION = re.compile(r"(<=|>=|=<|=>|<|>|=)")
# Names a student may give to decision variables in the optimisation pages: x, y, z or x1, x2, x3.
DECISION_NAMES = ("x", "y", "z", "x1", "x2", "x3")


def _refuse_spaced_numbers(source: str, field: str | None) -> None:
    if _SPACED_NUMBERS.search(source):
        raise InvalidInput("input.error.spaced_numbers", field=field)


def _spell_signs(source: str) -> str:
    """The signs written on paper (`×`, `²`, `π`…) spelled as the parser reads them; `√` is left to `_radicals`."""
    source = _GLUED_SIGNS.sub(" ", source)
    for old, new in _REPLACEMENTS.items():
        source = source.replace(old, new)
    return source


def _radicals(source: str, field: str | None) -> str:
    """`√2` as `sqrt(2)`. The `π` sign is already spelled `pi` here."""
    source = _RADICAL.sub(r"sqrt(\1)", source)
    source = _RADICAL_BARS.sub(r"sqrt(abs(\1))", source)
    # What is left must open a parenthesis: `√ab` does not say how far the root goes.
    if _LOOSE_RADICAL.search(source):
        raise InvalidInput("input.error.radical", field=field)
    return source.replace("√", "sqrt")


def parse_number(text: str, field: str | None = None) -> Rational:
    """An exact rational: `3`, `-2/3`, `1,5`, `0.25`. Decimals are read exactly, never as floats."""
    match = _NUMBER.match(text or "")
    if not match:
        _refuse_spaced_numbers(text or "", field)
        raise InvalidInput("input.error.not_a_number", field=field)
    sign, numerator, denominator = match.groups()
    value = Rational(numerator.replace(",", "."))
    if denominator is not None:
        bottom = Rational(denominator.replace(",", "."))
        if bottom == 0:
            raise InvalidInput("input.error.division_by_zero", field=field)
        value /= bottom
    return -value if sign == "-" else value


def parse_expression(text: str, variables: tuple[str, ...] = ("x",), field: str | None = None, evaluate: bool = True, names: dict[str, Symbol] | None = None) -> Expr:
    """An exact expression in the given variables, with the functions and constants of the courses.

    With `evaluate=False` the expression keeps the shape the student typed (for previews only).
    """
    source = (text or "").strip()
    if not source:
        raise InvalidInput("input.error.empty", field=field)
    source = _spell_signs(source)
    _refuse_spaced_numbers(source, field)
    source = _radicals(source, field)
    source = _BARS.sub(r" abs(\1)", source).strip()
    source = _DECIMAL_COMMA.sub(".", source)
    if not _ALLOWED_CHARS.match(source):
        raise InvalidInput("input.error.unknown_symbol", field=field)

    # `names` gives the symbols explicitly (several spellings may map to one symbol).
    names = dict(names) if names is not None else {name: Symbol(name, real=True) for name in variables}
    allowed = {**_FUNCTIONS, **_CONSTANTS, **names}
    for name in _NAME.findall(source):
        if name not in allowed and not all(ch in names for ch in name):
            raise InvalidInput("input.error.unknown_name", field=field, params={"name": name})
    try:
        expr = parse_expr(source, local_dict=allowed, global_dict=dict(_GLOBALS), transformations=_EXACT_TRANSFORMATIONS if evaluate else _TRANSFORMATIONS, evaluate=evaluate)
    except Exception as exc:  # the SymPy parser raises many kinds of errors
        raise InvalidInput("input.error.syntax", field=field) from exc
    if not isinstance(expr, Expr):
        raise InvalidInput("input.error.syntax", field=field)
    if not evaluate:
        return expr
    if expr.has(zoo, nan):
        raise InvalidInput("input.error.division_by_zero" if "/" in source or "^" in source else "input.error.syntax", field=field)
    return expr


def parse_equation(text: str, variables: tuple[str, ...] = ("x",), field: str | None = None, evaluate: bool = True) -> tuple[Expr, Expr]:
    """An equation `left = right` in the given variables, as its two sides.

    Without an `=` sign the text is read as `expression = 0`, the usual shorthand.
    """
    source = (text or "").strip()
    if not source:
        raise InvalidInput("input.error.empty", field=field)
    sides = source.split("=")
    if len(sides) > 2 or any(not side.strip() for side in sides):
        raise InvalidInput("input.error.equation", field=field)
    left = parse_expression(sides[0], variables, field, evaluate)
    right = parse_expression(sides[1], variables, field, evaluate) if len(sides) == 2 else Rational(0)
    return left, right


def parse_relation(text: str, variables: tuple[str, ...] = ("x",), field: str | None = None, evaluate: bool = True) -> tuple[Expr, str, Expr]:
    """A constraint `left <= right`, `left >= right` or `left = right`, as its two sides and its sign.

    Strict inequalities are refused: the courses only use constraints that include their boundary.
    """
    source = (text or "").strip()
    if not source:
        raise InvalidInput("input.error.empty", field=field)
    source = _spell_signs(source)
    parts = _RELATION.split(source)
    if len(parts) != 3 or not parts[0].strip() or not parts[2].strip():
        raise InvalidInput("input.error.relation", field=field)
    sign = {"=<": "<=", "=>": ">="}.get(parts[1], parts[1])
    if sign in ("<", ">"):
        raise InvalidInput("input.error.strict", field=field)
    return parse_expression(parts[0], variables, field, evaluate), sign, parse_expression(parts[2], variables, field, evaluate)


def parse_entry(text: str, field: str | None = None) -> Expr:
    """A matrix entry: a number, or an expression in single-letter parameters. Empty means 0."""
    if not (text or "").strip():
        return Rational(0)
    try:
        return parse_number(text, field)
    except InvalidInput as error:
        # Only what is not a plain number may still be an expression.
        if error.message_key != "input.error.not_a_number":
            raise
        letters = tuple(sorted({ch for ch in text if ch.isalpha()}))
        return parse_expression(text, variables=letters, field=field)


def parse_table(value: object, width: int, field: str = "data", *, min_rows: int = 2, max_rows: int = 200) -> list[list[Rational]]:
    """A data table typed in the interface: one row per observation, `width` exact numbers per row.

    Rows left entirely empty are ignored. A bad cell names its position (`data.2.1`, counted as typed).
    """
    if not isinstance(value, list) or not all(isinstance(row, list) for row in value):
        raise InvalidInput("table.error.shape", field=field)
    rows: list[list[Rational]] = []
    for r, row in enumerate(value):
        cells = [str(cell if cell is not None else "").strip() for cell in row]
        if not any(cells):
            continue
        if len(cells) != width:
            raise InvalidInput("table.error.shape", field=field)
        for c, cell in enumerate(cells):
            if not cell:
                raise InvalidInput("table.error.empty_cell", field=f"{field}.{r}.{c}")
        rows.append([parse_number(cell, field=f"{field}.{r}.{c}") for c, cell in enumerate(cells)])
    if len(rows) < min_rows:
        raise InvalidInput("table.error.too_few", field=field, params={"min": str(min_rows)})
    if len(rows) > max_rows:
        raise InvalidInput("table.error.too_many", field=field, params={"max": str(max_rows)})
    return rows


RELATION_LATEX = {"<=": r"\le", ">=": r"\ge", "=": "="}


def preview(kind: str, text: str, variables: list[str] | None = None, locale: str = "fr") -> dict:
    """What the interface shows while the student types: the rendered form, or why it is not valid."""
    from .printing import to_latex

    try:
        if kind == "number":
            value = parse_number(text)
        elif kind == "entry":
            value = parse_entry(text)
        elif kind == "equation":
            names = tuple(variables or ("x",))
            parse_equation(text, names)  # validates with the real parser
            left, right = parse_equation(text, names, evaluate=False)
            return {"ok": True, "latex": f"{to_latex(left, locale)} = {to_latex(right, locale)}"}
        elif kind == "relation":
            names = tuple(variables or ("x",))
            parse_relation(text, names)  # validates with the real parser
            left, sign, right = parse_relation(text, names, evaluate=False)
            return {"ok": True, "latex": f"{to_latex(left, locale)} {RELATION_LATEX[sign]} {to_latex(right, locale)}"}
        else:
            names = tuple(variables or ("x",))
            parse_expression(text, names)  # validates with the real parser
            value = parse_expression(text, names, evaluate=False)
    except InvalidInput as exc:
        return {"ok": False, "messageKey": exc.message_key, "params": exc.params}
    return {"ok": True, "latex": to_latex(value, locale)}
