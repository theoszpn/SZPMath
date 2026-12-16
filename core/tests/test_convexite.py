"""Convexity: second derivative, intervals, inflection points and practice."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Symbol, diff, simplify, sympify

from szpmath_core.api import check, generate, solve
from szpmath_core.errors import InvalidInput

PAGE = "convexite"
x = Symbol("x", real=True)


def run(f):
    trace = solve(PAGE, {"f": f})
    assert_valid_trace(trace)
    return trace


@pytest.mark.parametrize(
    ("f", "convex", "concave", "points"),
    [
        ("x^2 - 3x", 1, 0, 0),
        ("x^4 + 2x", 1, 0, 0),
        ("x^3 - 6x^2", 1, 1, 1),
        ("x^4 - 24x^2", 2, 1, 2),
        ("x + 4/x", 1, 1, 0),
        ("ln(x)", 0, 1, 0),
        ("(x - 1)*exp(2x)", 1, 1, 1),
        ("ln(x^2 + 4)", 1, 2, 2),
        ("sqrt(x)", 0, 1, 0),
    ],
)
def test_shapes(f, convex, concave, points):
    summary = run(f)["summary"]
    assert (len(summary["convex"]), len(summary["concave"]), len(summary["inflections"])) == (convex, concave, points)


@pytest.mark.parametrize(("f", "status"), [("3x + 1", "affine"), ("cos(x)", "trigonometric")])
def test_explained_dead_ends(f, status):
    assert run(f)["summary"]["status"] == status


@settings(max_examples=15, deadline=None)
@given(st.integers(-4, 4), st.integers(-4, 4), st.integers(1, 3))
def test_second_derivative_matches_sympy(a, b, k):
    trace = run(f"{k}*x^4 + ({a})*x^3 + ({b})*x^2")
    assert simplify(sympify(trace["summary"]["second"]) - diff(k * x**4 + a * x**3 + b * x**2, x, 2)) == 0


def test_practice():
    context = {"f": "x^3 - 6x^2"}
    assert check(PAGE, "cv.second", {"value": "6x - 12"}, context)["verdict"] == "correct"
    assert check(PAGE, "cv.second", {"value": "6x"}, context)["verdict"] == "incorrect"
    assert check(PAGE, "cv.zeros", {"values": {"x1": "2"}}, context)["verdict"] == "correct"
    assert check(PAGE, "cv.convex", {"selected": ["i1"]}, context)["verdict"] == "correct"
    assert check(PAGE, "cv.convex", {"selected": ["i0"]}, context)["verdict"] == "incorrect"
    assert check(PAGE, "cv.inflection", {"selected": ["x1"]}, context)["verdict"] == "correct"
    assert check(PAGE, "cv.inflection", {"selected": ["none"]}, {"f": "x^4"})["verdict"] == "correct"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate(level):
    for seed in range(8):
        exercise = generate(PAGE, level, seed)
        assert exercise == generate(PAGE, level, seed)
        assert run(exercise["f"])["summary"]["status"] == "ok"


@pytest.mark.parametrize("bad", [{"f": ""}, {"f": "2"}, {"f": "x + t"}])
def test_invalid_input(bad):
    with pytest.raises(InvalidInput):
        solve(PAGE, bad)
