"""Étude de fonction: domain, derivative, variations, extrema and practice."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Symbol, diff, simplify, sympify

from szpmath_core.api import check, generate, solve
from szpmath_core.errors import InvalidInput

PAGE = "etude-fonction"
x = Symbol("x", real=True)


def study(f, **bounds):
    trace = solve(PAGE, {"f": f, **bounds})
    assert_valid_trace(trace)
    return trace


def extrema(trace):
    return [(c["nature"], c["scope"]) for c in trace["summary"]["critical"]]


def table_of(trace):
    return next(b for s in trace["steps"] for b in s["blocks"] if b["type"] == "variation-table")


@pytest.mark.parametrize(
    ("f", "expected"),
    [
        ("x^2 + 6x + 1", [("min", "global")]),
        ("x^3 - 12x + 2", [("max", "local"), ("min", "local")]),
        ("-x^4 + 4x^3 - 2", [("none", "local"), ("max", "global")]),
        ("x + 9/x", [("max", "local"), ("min", "local")]),
        ("(x + 2)*exp(-x)", [("max", "global")]),
        ("x^2*ln(x)", [("min", "global")]),
        ("(x^2 - 9)^2/(x^2 + 2)", [("min", "global"), ("max", "local"), ("min", "global")]),
        ("(5x + 1)/(x - 2)", []),
        ("sqrt(x)*exp(-2x)", [("max", "global")]),
        ("x^3 - x - 4", [("max", "local"), ("min", "local")]),
    ],
)
def test_extrema(f, expected):
    assert sorted(extrema(study(f))) == sorted(expected)


@pytest.mark.parametrize(
    ("f", "marks", "shapes"),
    [
        ("x + 9/x", ["bound", "zero", "forbidden", "zero", "bound"], ["up", "down", "down", "up"]),
        ("ln(x^2 - 4)", ["bound", "bound", "bound", "bound"], ["down", "none", "up"]),
        ("sqrt(3x + 6)", ["bound", "bound"], ["up"]),
        ("1/(x - 1)^2", ["bound", "forbidden", "bound"], ["up", "down"]),
    ],
)
def test_variation_table(f, marks, shapes):
    table = table_of(study(f))
    assert [p["mark"] for p in table["points"]] == marks
    assert [i["shape"] for i in table["intervals"]] == shapes


def test_restricted_interval():
    trace = study("x*(50 - 2x)", **{"from": "0", "to": "25"})
    assert extrema(trace) == [("max", "global")]
    assert trace["summary"]["domain"] == r"\left[ 0 \,;\, 25 \right]"


@pytest.mark.parametrize("f", ["sin(x)", "abs(x - 1)", "x^(1/3)", "exp(x) - 3x^2"])
def test_a_function_that_cannot_be_studied_is_explained(f):
    trace = study(f)
    assert trace["summary"]["status"] != "ok"
    assert not trace["questions"]


@pytest.mark.parametrize("bad", [{"f": ""}, {"f": "3"}, {"f": "x + y"}, {"f": "x", "from": "4", "to": "1"}])
def test_invalid_input(bad):
    with pytest.raises(InvalidInput):
        solve(PAGE, bad)


@settings(max_examples=15, deadline=None)
@given(st.lists(st.integers(-5, 5), min_size=3, max_size=4).filter(lambda c: c[0] != 0))
def test_derivative_and_critical_points_agree_with_sympy(coefficients):
    f = sum(c * x**k for k, c in enumerate(reversed(coefficients)))
    trace = study(str(f).replace("**", "^"))
    assert simplify(sympify(trace["summary"]["derivative"], locals={"Symbol": Symbol}) - diff(f, x)) == 0
    for c in trace["summary"]["critical"]:
        assert simplify(diff(f, x).subs(x, sympify(c["x"]))) == 0


def test_check():
    context = {"f": "x^3 - 3x^2 - 9x + 5"}
    ask = lambda kind, answer: check(PAGE, kind, answer, context)["verdict"]
    assert ask("ef.derivative", {"value": "3(x-3)(x+1)"}) == "correct"
    assert ask("ef.derivative", {"value": "3x^2 - 6x"}) == "incorrect"
    assert ask("ef.zeros", {"values": {"x1": "3", "x2": "-1"}}) == "correct"
    assert ask("ef.zeros", {"values": {"x1": "3", "x2": "3"}}) == "incorrect"
    assert ask("ef.variations", {"selected": ["i0", "i2"]}) == "correct"
    assert ask("ef.variations", {"selected": ["i1"]}) == "incorrect"
    assert ask("ef.nature", {"choice": "max"}) == "correct"
    irrational = {"f": "x^3 - x - 4"}
    assert check(PAGE, "ef.zeros", {"values": {"x1": "-0,577", "x2": "0,577"}}, irrational)["verdict"] == "valid-alternative"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate(level):
    for seed in range(8):
        exercise = generate(PAGE, level, seed)
        assert exercise == generate(PAGE, level, seed)
        assert study(exercise["f"])["summary"]["status"] == "ok"
