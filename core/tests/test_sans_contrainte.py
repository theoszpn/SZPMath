"""Extrema without constraint: valid traces, exact points and natures, dead ends, checks, generator."""

import json
from pathlib import Path

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, diff, hessian, solve, sqrt, symbols, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.optimisation import sans_contrainte as page

OPTIONS = {"locale": "fr", "rounding": 2}
EXAMPLES = json.loads((Path(__file__).resolve().parents[2] / "app/content/fr/examples/sans-contrainte.json").read_text(encoding="utf-8"))


def two(f):
    return {"task": "two", "f": f}


def one(f):
    return {"task": "one", "f": f}


def run(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def found(trace):
    return [([sympify(c) for c in p["point"]], p["nature"], sympify(p["value"])) for p in trace["summary"]["points"]]


def blocks(trace):
    for step in trace["steps"]:
        yield from step["blocks"]
    yield from trace["conclusion"]


def keys(trace):
    return [block["text"]["key"] for block in blocks(trace) if "text" in block]


CASES = [
    two("x^2 + y^2 - 2x"), two("x^2 - y^2"), two("-x^2 - x*y - y^2 + 3x"), two("x^4 + y^4"), two("x1^2 + 3x1*x2 + x2^2 + x1"),
    two("x + y"), two("(x + y - 1)^2"), two("x^2"), two("sin(x) + y^2"), two("x^2 + 2y^2 + x*y + 1/3*x"), two("x*y*exp(-x - y)"),
    two("x^4 + y^4 - 4x*y"), two("x^2*y + x*y^2 - 3x*y"), two("x^2 + y^2 - 2ln(x) - 8ln(y)"), two("x^3 - 6x + y^2"),
    one("x^3 - 3x"), one("x^4"), one("x^3"), one("exp(x) - 2x"), one("x^2 - 8ln(x)"), one("2x + 1"), one("x + 1/x"), one("cos(x)"),
    *[e["input"] for e in EXAMPLES],
]


@pytest.mark.parametrize("input", CASES)
def test_every_case_gives_a_valid_trace(input):
    trace = run(input)
    assert trace["questions"], "a page always has at least one checkpoint"
    assert {q["stepId"] for q in trace["questions"]} <= {s["id"] for s in trace["steps"]}


def test_points_natures_and_values_are_exact():
    assert found(run(EXAMPLES[0]["input"])) == [([1, 2], "min", 5)]
    assert found(run(two("x^3 - 3x*y + y^3"))) == [([0, 0], "saddle", 0), ([1, 1], "min", -1)]
    assert found(run(two("-x^2 - x*y - y^2 + 3x"))) == [([2, -1], "max", 3)]
    assert found(run(two("x^4 + y^4"))) == [([0, 0], "unknown", 0)]
    assert [p[1] for p in found(run(two("x^4 + y^4 - 4x*y")))] == ["min", "saddle", "min"]
    assert [p[:2] for p in found(run(EXAMPLES[2]["input"]))] == [([1, 1], "max")]
    symmetric = run(two("(x + y)*exp(-(x^2 + y^2)/4)"))
    assert [p[0] for p in found(symmetric)] == [[-1, -1], [1, 1]]
    assert "sc.system.combine" in keys(symmetric)
    assert "sc.system.cases" in keys(run(two("x^2*y + x*y^2 - 3x*y")))
    assert found(run(two("x^2 + y^2 - 2ln(x) - 8ln(y)")))[0][:2] == ([1, 2], "min")
    assert [p[0] for p in found(run(two("x^3 - 6x + y^2")))] == [[-sqrt(2), 0], [sqrt(2), 0]]


def test_one_variable_uses_the_sign_change_when_the_second_derivative_is_zero():
    assert found(run(one("x^4"))) == [([0], "min", 0)]
    assert found(run(one("x^3"))) == [([0], "none", 0)]
    assert found(run(EXAMPLES[3]["input"])) == [([0], "none", 10), ([3], "min", -17)]
    assert found(run(one("x^3 - 3x"))) == [([-1], "max", 2), ([1], "min", -2)]
    assert "sc.change.none" in keys(run(one("x^3")))


@pytest.mark.parametrize("input, status", [
    (two("x + y"), "none"), (two("(x + y - 1)^2"), "infinite"), (two("x^2"), "infinite"), (two("sin(x) + y^2"), "no_closed_form"),
    (one("2x + 1"), "none"), (one("cos(x)"), "no_closed_form"), (one("x^6 + x^2 + x"), "no_closed_form"),
])
def test_dead_ends_are_results(input, status):
    trace = run(input)
    assert trace["summary"]["status"] == status
    assert f"sc.conclusion.{status}" in keys(trace)


def test_the_steps_follow_the_method():
    trace = run(two("x^3 - 3x*y + y^3"))
    assert [s["kind"] for s in trace["steps"] if s["parentId"] is None] == ["sc.gradient", "sc.system", "sc.hessian", "sc.nature", "sc.drawing"]
    assert len([s for s in trace["steps"] if s["kind"] == "sc.point"]) == 2
    assert {"sc.system.express", "sc.system.substitute", "sc.system.back_each"} <= set(keys(trace))
    figure = next(b for b in blocks(trace) if b["type"] == "plot")
    assert [p["label"] for p in figure["points"]] == ["M_1", "M_2"]
    assert [q["id"] for q in trace["questions"]] == ["gradient", "point", "det", "nature", "value"]
    quadratic = keys(run(EXAMPLES[0]["input"]))
    assert "sc.system.linear" in quadratic and "sc.global.min" in quadratic


@settings(max_examples=30, deadline=None)
@given(st.integers(-4, 4).filter(bool), st.integers(-5, 5), st.integers(-4, 4).filter(bool), st.integers(-6, 6), st.integers(-6, 6))
def test_quadratics_agree_with_sympy(a, b, c, d, e):
    x, y = symbols("x y", real=True)
    f = a * x**2 + b * x * y + c * y**2 + d * x + e * y
    trace = run(two(str(f).replace("**", "^")))
    if 4 * a * c == b * b:
        assert trace["summary"]["status"] in ("none", "infinite")
        return
    solution = solve([diff(f, x), diff(f, y)], [x, y])
    point, nature, value = found(trace)[0]
    assert point == [solution[x], solution[y]] and value == f.subs(solution)
    h = hessian(f, (x, y))
    assert nature == ("saddle" if h.det() < 0 else "min" if h.trace() > 0 else "max")


def check(input, kind, **answer):
    return page.check(kind, answer, input)["verdict"]


def test_practice_two_variables():
    f = two("x^3 - 3x*y + y^3")
    assert check(f, "sc.gradient", values={"x": "3x^2 - 3y", "y": "-3x + 3y^2"}) == "correct"
    swapped = page.check("sc.gradient", {"values": {"x": "3y^2 - 3x", "y": "3x^2 - 3y"}}, f)
    assert swapped["noteKey"] == "sc.check.gradient.swapped"
    assert check(f, "sc.point", values={"x": "0", "y": "0"}) == "correct"
    assert check(f, "sc.point", values={"x": "1", "y": "1"}) == "correct"
    assert check(f, "sc.point", values={"x": "1", "y": "0"}) == "incorrect"
    assert check(f, "sc.det", values={"det": "27", "trace": "12"}) == "correct"
    assert page.check("sc.det", {"values": {"det": "27", "trace": "6"}}, f)["wrong"] == ["trace"]
    assert check(f, "sc.nature", choice="min") == "correct"
    assert check(f, "sc.nature", choice="saddle") == "incorrect"
    assert check(f, "sc.value", value="-1") == "correct"
    with pytest.raises(InvalidInput):
        check(f, "sc.value", value="")


def test_practice_one_variable():
    f = one("x^4 - 4x^3 + 10")
    assert check(f, "sc.derivative", value="4x^2(x - 3)") == "correct"
    assert check(f, "sc.point1", value="0") == "correct"
    assert check(f, "sc.point1", value="3") == "correct"
    assert check(f, "sc.second", value="36") == "correct"
    assert check(f, "sc.nature", choice="min") == "correct"
    assert check(f, "sc.value", value="-17") == "correct"


@pytest.mark.parametrize("input", [two(""), two("3"), two("x + z"), one("x + y"), two("x^7 + y^2"), two("x +"), {"task": "three", "f": "x"}])
def test_invalid_input(input):
    with pytest.raises(InvalidInput):
        page.solve(input, OPTIONS)


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_solvable(level):
    for seed in range(12):
        exercise = api.generate("sans-contrainte", level, seed)
        assert exercise == api.generate("sans-contrainte", level, seed)
        for input in (two(exercise["f"]), one(exercise["single"])):
            trace = run(input)
            assert trace["summary"]["status"] == "ok", input
            assert all(c.is_Integer for point, _, _ in found(trace) for c in point), input
        assert len(found(run(two(exercise["f"])))) == (2 if level == 3 else 1)


def test_values_are_exact_fractions():
    trace = run(two("x^2 + 2y^2 + x*y + x"))
    point, _, value = found(trace)[0]
    assert point == [Rational(-4, 7), Rational(1, 7)] and value == Rational(-2, 7)
    assert "sc.conclusion.decimal" in keys(trace)
