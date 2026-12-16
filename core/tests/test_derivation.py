"""Dérivation: rules, definition, tangent and practice."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Symbol, diff, simplify, sympify

from szpmath_core.api import check, generate, solve
from szpmath_core.errors import InvalidInput

PAGE = "derivation"
x = Symbol("x", real=True)


def run(f, a="", definition=False):
    trace = solve(PAGE, {"f": f, "a": a, "definition": definition})
    assert_valid_trace(trace)
    return trace


def derivative(trace):
    return sympify(trace["summary"]["derivative"])


@pytest.mark.parametrize("f", ["x^4 - 3x + 2", "(x^2 + 1)*(3x - 2)", "(4x - 1)/(x^2 + 2)", "(2x + 5)^4", "exp(x^2)", "ln(3x + 6)", "sqrt(2x + 7)", "3*sin(2x)", "1/(x - 4)", "cos(x)/x"])
def test_derivative_matches_sympy(f):
    trace = run(f)
    expected = diff(sympify(f.replace("^", "**").replace("ln", "log").replace("2x", "2*x").replace("3x", "3*x").replace("4x", "4*x"), locals={"x": x}), x)
    assert simplify(derivative(trace) - expected) == 0


@pytest.mark.parametrize(("f", "a", "status"), [("x^2 - 5x", "3", "ok"), ("sqrt(x - 1)", "1", "no_slope"), ("ln(x)", "-2", "no_value"), ("1/(x - 2)", "2", "no_value"), ("abs(x - 4)", "4", "no_slope"), ("x*exp(x)", "0", "ok")])
def test_tangent(f, a, status):
    assert run(f, a)["summary"]["status"] == status


@pytest.mark.parametrize("f", ["x^2 - 4x", "2x^3 + x", "3/(x + 2)", "exp(x)"])
@pytest.mark.parametrize("a", ["", "1"])
def test_definition(f, a):
    run(f, a, True)


@settings(max_examples=15, deadline=None)
@given(st.integers(-5, 5), st.integers(-5, 5), st.integers(1, 5), st.integers(-3, 3))
def test_definition_limit_is_the_derivative(b, c, k, a):
    trace = run(f"{k}*x^3 + ({b})*x^2 + ({c})*x", str(a), True)
    value = next(v for v in trace["values"].values() if v["role"] == "derived_number")
    assert sympify(value["exact"]) == 3 * k * a**2 + 2 * b * a + c


def test_practice():
    context = {"f": "(x^2 + 1)*(x - 3)", "a": "1", "definition": False}
    assert check(PAGE, "dr.structure", {"choice": "product"}, context)["verdict"] == "correct"
    assert check(PAGE, "dr.structure", {"choice": "sum"}, context)["verdict"] == "incorrect"
    assert check(PAGE, "dr.pieces", {"values": {"u": "2x", "v": "1"}}, context)["verdict"] == "correct"
    assert check(PAGE, "dr.pieces", {"values": {"u": "2x", "v": "x"}}, context)["wrong"] == ["v"]
    assert check(PAGE, "dr.derivative", {"value": "3x^2 - 6x + 1"}, context)["verdict"] == "correct"
    assert check(PAGE, "dr.tangent", {"value": "y = -2x - 2"}, context)["verdict"] == "correct"
    assert check(PAGE, "dr.tangent", {"value": "-2x"}, context)["verdict"] == "incorrect"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate(level):
    for seed in range(8):
        exercise = generate(PAGE, level, seed)
        assert exercise == generate(PAGE, level, seed)
        assert run(exercise["f"], exercise["a"])["summary"]["status"] == "ok"


@pytest.mark.parametrize("bad", [{"f": ""}, {"f": "5"}, {"f": "x*y"}, {"f": "x", "a": "b"}])
def test_invalid_input(bad):
    with pytest.raises(InvalidInput):
        solve(PAGE, bad)
