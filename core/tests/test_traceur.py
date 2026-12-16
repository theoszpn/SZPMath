"""Curve plotter: roots, extrema, intersections and the window."""

import pytest
from conftest import assert_valid_trace

from szpmath_core.api import solve
from szpmath_core.errors import InvalidInput

PAGE = "traceur"


def run(*functions, **window):
    trace = solve(PAGE, {"functions": list(functions), **window})
    assert_valid_trace(trace)
    return trace


def labelled(trace, kind):
    return [(p["x"], p["y"]) for p in trace["summary"]["points"] if p["label"].startswith(kind)]


def test_roots_extrema_and_crossings():
    trace = run("x^2 - 3", "2x")
    assert [x for x, _ in labelled(trace, "R")] == pytest.approx([-3**0.5, 3**0.5, 0])
    assert labelled(trace, "M") == [(0.0, -3.0)]
    assert labelled(trace, "I") == [(-1.0, -2.0), (3.0, 6.0)]


def test_flat_inflection_is_not_an_extremum():
    assert not labelled(run("x^3"), "M")


def test_numeric_search_for_trigonometry():
    trace = run("sin(x)", xmin="-4", xmax="4")
    assert [x for x, _ in labelled(trace, "R")] == pytest.approx([-3.141593, 0.0, 3.141593], abs=1e-5)
    assert len(labelled(trace, "M")) == 2


def test_a_pole_is_not_a_root():
    assert not labelled(run("1/(x - 1)"), "R")


def test_four_curves_and_window():
    plot = run("exp(x)", "ln(x)", "x", "1/x", xmin="-5", xmax="5", ymin="-5", ymax="5")["summary"]["plot"]
    assert [c["role"] for c in plot["curves"]] == ["main", "secondary", "third", "fourth"]
    assert plot["window"] == {"x": [-5.0, 5.0], "y": [-5.0, 5.0]}


def test_same_curve_twice():
    run("x^2", "x*x")


@pytest.mark.parametrize("bad", [{"functions": []}, {"functions": ["", " "]}, {"functions": ["x + y"]}, {"functions": ["x"], "xmin": "2", "xmax": "1"}, {"functions": ["x"], "xmin": "-900", "xmax": "900"}])
def test_invalid_input(bad):
    with pytest.raises(InvalidInput):
        solve(PAGE, bad)
