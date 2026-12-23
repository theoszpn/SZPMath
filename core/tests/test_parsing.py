"""What students type is read exactly, and nothing unexpected is ever evaluated."""

import json

import pytest
from sympy import Abs, E, Rational, Symbol, exp, log, pi, sqrt

from szpmath_core import api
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


@pytest.mark.parametrize("text", ["1 2", "2 3 4", "1,5 2", "2 3/4", "1 000", "x + 1 2"])
def test_two_numbers_separated_by_a_space_are_refused(text):
    for parse in (parse_entry, parse_expression):
        with pytest.raises(InvalidInput) as error:
            parse(text, field="matrix.0.1")
        assert error.value.message_key == "input.error.spaced_numbers" and error.value.field == "matrix.0.1"


def test_spaces_around_signs_and_implicit_products_still_work():
    assert parse_entry("2 x") == parse_entry("2x") == 2 * x
    assert parse_entry("3 sqrt(2)") == 3 * sqrt(2)
    assert parse_entry("- 1 / 2") == Rational(-1, 2)
    assert parse_expression("1 + 2 x") == 2 * x + 1


@pytest.mark.parametrize("text", ["1/0", "-3 / 0", "x/0", "1/(2-2)", "0/(x-x)", "0^-1"])
def test_division_by_zero_is_an_input_error(text):
    for parse in (parse_entry, parse_expression):
        with pytest.raises(InvalidInput) as error:
            parse(text, field="matrix.1.1")
        assert error.value.message_key == "input.error.division_by_zero" and error.value.field == "matrix.1.1"
    assert preview("entry", text)["messageKey"] == "input.error.division_by_zero"


@pytest.mark.parametrize(
    "text, expected",
    [("√2", sqrt(2)), ("√(2)", sqrt(2)), ("√x", sqrt(x)), ("3√2", 3 * sqrt(2)), ("-√ 2", -sqrt(2)), ("√2x", sqrt(2) * x), ("√1,5", sqrt(Rational(3, 2))), ("√π", sqrt(pi)), ("√(x+1)/2", sqrt(x + 1) / 2)],
)
def test_the_radical_sign_is_a_square_root(text, expected):
    assert parse_entry(text) == expected
    assert parse_expression(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [("x√2", x * sqrt(2)), ("πx", pi * x), ("xπ", pi * x), ("π2", 2 * pi), ("x|x|", x * Abs(x)), ("√|x|", sqrt(Abs(x))), ("x²√3", sqrt(3) * x**2)],
)
def test_signs_next_to_a_letter_are_not_glued_into_one_name(text, expected):
    real = Symbol("x", real=True)
    expected = expected.subs(x, real)
    assert parse_expression(text) == expected
    assert parse_entry(text) == expected


@pytest.mark.parametrize("text", ["√ab", "√x(x+1)", "√-2", "2√", "x√xy"])
def test_an_unclear_radical_asks_for_parentheses(text):
    for parse in (parse_entry, parse_expression):
        with pytest.raises(InvalidInput) as error:
            parse(text, field="matrix.0.0")
        assert error.value.message_key == "input.error.radical" and error.value.field == "matrix.0.0"


@pytest.mark.parametrize("text", ["x√y", "πt", "∞z", "x|t|", "√π t", "2x²y"])
def test_an_unknown_name_is_a_word_that_was_typed(text):
    for parse in (parse_entry, parse_expression):
        try:
            parse(text, field="f")
        except InvalidInput as error:
            assert error.params.get("name", "") in text


@pytest.mark.parametrize(
    "solver, values, field",
    [
        ("derivation", {"f": "2 3 x"}, "f"),
        ("derivation", {"f": "x^2", "a": "1 2"}, "a"),
        ("limites", {"f": "1/x", "a": "1 000"}, "a"),
        ("integrales", {"f": "x^2", "from": "0", "to": "1 2"}, "to"),
        ("etude-fonction", {"f": "x^2 3"}, "f"),
        ("convexite", {"f": "x^2 + 1 5 x"}, "f"),
    ],
)
def test_the_analyse_fields_refuse_spaced_numbers(solver, values, field):
    reply = json.loads(api.handle(json.dumps({"type": "solve", "id": 1, "page": solver, "input": values})))
    assert reply["type"] == "error"
    assert reply["messageKey"] == "input.error.spaced_numbers" and reply["field"] == field
