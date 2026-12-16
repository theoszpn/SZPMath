"""Intégrales: primitives, the definite integral and practice."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Symbol, integrate, simplify, sympify

from szpmath_core.api import check, generate, solve
from szpmath_core.errors import InvalidInput

PAGE = "integrales"
x = Symbol("x", real=True)


def run(f, lo="", hi="", variable="x"):
    trace = solve(PAGE, {"f": f, "variable": variable, "from": lo, "to": hi})
    assert_valid_trace(trace)
    return trace


@pytest.mark.parametrize(
    ("f", "lo", "hi"),
    [
        ("5", "0", "2"),
        ("x^3 - 4x + 1", "-1", "2"),
        ("(3x + 2)^4", "0", "1"),
        ("2x/(x^2 + 5)", "0", "2"),
        ("1/(x - 3)", "0", "2"),
        ("x*exp(x^2)", "0", "1"),
        ("exp(2x - 1)", "0", "1"),
        ("ln(x)/x", "1", "3"),
        ("x*sqrt(x^2 + 1)", "0", "2"),
        ("(x^2 + 1)/x", "1", "2"),
        ("(x - 2)*(x + 5)", "0", "1"),
        ("(x^2 + 1)*exp(-x)", "0", "1"),
        ("x^2*ln(x)", "1", "2"),
        ("ln(x)", "1", "4"),
        ("sqrt(x)", "0", "4"),
    ],
)
def test_primitive_and_value(f, lo, hi):
    trace = run(f, lo, hi)
    assert trace["summary"]["status"] == "ok"
    expr = sympify(f.replace("^", "**").replace("ln", "log").replace("3x", "3*x").replace("4x", "4*x").replace("2x", "2*x"), locals={"x": x})
    expected = integrate(expr, (x, sympify(lo), sympify(hi)))
    assert abs(float(sympify(trace["summary"]["integral"]).evalf()) - float(expected.evalf())) < 1e-9


def test_variable_t():
    assert run("t*exp(t)", "0", "1", "t")["summary"]["status"] == "ok"


def test_no_bounds():
    trace = run("3x^2")
    assert "integral" not in trace["summary"]


@pytest.mark.parametrize("f", ["exp(x^2)", "1/(x^2 + 1)", "sin(x)", "exp(x)/x"])
def test_dead_end(f):
    assert run(f)["summary"]["status"] == "unknown"


@pytest.mark.parametrize(("f", "lo", "hi"), [("1/x", "-1", "1"), ("ln(x)", "0", "1"), ("1/(x - 2)^2", "0", "3")])
def test_refused(f, lo, hi):
    assert run(f, lo, hi)["summary"]["status"] == "refused"


@settings(max_examples=15, deadline=None)
@given(st.integers(-6, 6), st.integers(-6, 6), st.integers(-6, 6))
def test_polynomials_against_sympy(a, b, c):
    trace = run(f"({a})*x^2 + ({b})*x + ({c})", "0", "3")
    assert simplify(sympify(trace["summary"]["integral"]) - integrate(a * x**2 + b * x + c, (x, 0, 3))) == 0


def test_practice():
    context = {"f": "2x/(x^2 + 3)", "variable": "x", "from": "0", "to": "3"}
    assert check(PAGE, "ig.form", {"choice": "log"}, context)["verdict"] == "correct"
    assert check(PAGE, "ig.form", {"choice": "parts"}, context)["verdict"] == "incorrect"
    assert check(PAGE, "ig.primitive", {"value": "ln(x^2 + 3) + C"}, context)["verdict"] == "correct"
    assert check(PAGE, "ig.primitive", {"value": "ln(x^2 + 3) + 7"}, context)["verdict"] == "correct"
    assert check(PAGE, "ig.primitive", {"value": "ln(x)"}, context)["verdict"] == "incorrect"
    assert check(PAGE, "ig.value", {"value": "ln(4)"}, context)["verdict"] == "correct"
    assert check(PAGE, "ig.value", {"value": "1,386"}, context)["verdict"] == "valid-alternative"
    assert check(PAGE, "ig.value", {"value": "2"}, context)["verdict"] == "incorrect"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate(level):
    for seed in range(8):
        exercise = generate(PAGE, level, seed)
        assert exercise == generate(PAGE, level, seed)
        assert run(exercise["f"], exercise["from"], exercise["to"])["summary"]["status"] == "ok"


@pytest.mark.parametrize("bad", [{"f": ""}, {"f": "x", "from": "1"}, {"f": "x", "from": "2", "to": "1"}, {"f": "x + y"}])
def test_invalid_input(bad):
    with pytest.raises(InvalidInput):
        solve(PAGE, bad)
