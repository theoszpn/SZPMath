"""What students type is read exactly, and nothing unexpected is ever evaluated."""

import pytest
from sympy import E, Rational, Symbol, exp, log, pi, sqrt

from szpmath_core.errors import InvalidInput
from szpmath_core.parsing import parse_entry, parse_expression, parse_number, preview

x = Symbol("x", real=True)


@pytest.mark.parametrize(
    "text, expected",
    [("3", 3), ("-2/3", Rational(-2, 3)), ("1,5", Rational(3, 2)), ("0.25", Rational(1, 4)), (" 7 / 2 ", Rational(7, 2)), ("1,5/3", Rational(1, 2))],
)
def test_numbers_are_exact(text, expected):
    assert parse_number(text) == expected


@pytest.mark.parametrize("text", ["", "abc", "1/0", "2//3", "1e5", "--2"])
def test_bad_numbers_are_refused(text):
    with pytest.raises(InvalidInput):
        parse_number(text)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("x^2/exp(x)", x**2 / exp(x)),
        ("2x + 1", 2 * x + 1),
        ("ln(x) + √(x)", log(x) + sqrt(x)),
        ("3x² − 1,5", 3 * x**2 - Rational(3, 2)),
        ("e^x + pi", E**x + pi),
        ("|x| + 1", abs(x) + 1),
    ],
)
def test_expressions_as_written_on_paper(text, expected):
    assert parse_expression(text) == expected


@pytest.mark.parametrize("text", ["__import__('os')", "x.real", "open(1)", "y + 1", "x +", "lambda: 1", "x; x"])
def test_unsafe_or_unknown_input_is_refused(text):
    with pytest.raises(InvalidInput):
        parse_expression(text)


def test_entries_accept_parameters_and_blank_means_zero():
    assert parse_entry("") == 0
    assert parse_entry("-3/4") == Rational(-3, 4)
    assert parse_entry("2a+1") == 2 * Symbol("a", real=True) + 1


def test_preview_renders_or_explains():
    assert preview("number", "1,5") == {"ok": True, "latex": r"\frac{3}{2}"}
    assert preview("expression", "ln(x)")["latex"] == r"\ln{\left(x \right)}"
    # The preview keeps the shape that was typed.
    assert preview("expression", "x^2/exp(x)")["latex"] == r"\frac{x^{2}}{e^{x}}"
    assert preview("expression", "foo(x)") == {"ok": False, "messageKey": "input.error.unknown_name", "params": {"name": "foo"}}


def test_equations_have_two_sides_and_a_missing_one_is_zero():
    from szpmath_core.parsing import parse_equation, preview

    left, right = parse_equation("x + 2y = 3z", ("x", "y", "z"))
    assert str(left - right) == "x + 2*y - 3*z"
    assert parse_equation("x^2 + y", ("x", "y"))[1] == 0
    for bad in ["x = y = z", "x =", "= 2"]:
        with pytest.raises(InvalidInput) as error:
            parse_equation(bad, ("x", "y", "z"), field="equations.0")
        assert error.value.message_key == "input.error.equation" and error.value.field == "equations.0"
    assert preview("equation", "x+2y=0", ["x", "y"]) == {"ok": True, "latex": "x + 2 y = 0"}
    assert preview("equation", "x = = 1", ["x"])["ok"] is False
