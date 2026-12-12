"""The gradient descent page: valid traces, exact iterates, special cases, practice checks, generator."""

import json
from pathlib import Path

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, diff, symbols, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.optimisation import descente_gradient_2d as page

OPTIONS = {"locale": "fr", "rounding": 2}


def problem(f, x0="0", y0="0", step="0,1", iterations=1):
    return {"f": f, "x0": x0, "y0": y0, "step": step, "iterations": iterations}


BOWL = problem("x^2 + 2y^2 - 2x - 4y", "3", "2")
LARGE = problem("x^2 + 4y^2", "2", "1", "0,3", 3)
SADDLE = problem("x^2 - y^2", "1", "1", iterations=2)
CRITICAL = problem("x^2 + y^2", iterations=5)
QUARTIC = problem("x^4 + y^4 - x*y", "2", "1", iterations=10)
LINEAR = problem("x + 2y", iterations=2)
LONG = problem("3x^2 + 2x*y + y^2 - x", "1", "1", "0,15", 10)
EXAMPLES = json.loads((Path(__file__).resolve().parents[2] / "app/content/fr/examples/descente-gradient-2d.json").read_text(encoding="utf-8"))


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def points(trace):
    return [tuple(sympify(c) for c in p) for p in trace["summary"]["points"]]


def blocks(trace):
    for step in trace["steps"]:
        yield from step["blocks"]
    yield from trace["conclusion"]


def keys(trace):
    return [block["text"]["key"] for block in blocks(trace) if "text" in block]


@pytest.mark.parametrize("input", [BOWL, LARGE, SADDLE, CRITICAL, QUARTIC, LINEAR, LONG, *[e["input"] for e in EXAMPLES]])
def test_every_case_gives_a_valid_trace(input):
    trace = solve(input)
    assert [q["id"] for q in trace["questions"]] == ["gradient", "point", "value", "decrease"]
    assert {q["stepId"] for q in trace["questions"]} <= {s["id"] for s in trace["steps"]}


def test_one_iteration_is_exact():
    trace = solve(BOWL)
    assert points(trace) == [(3, 2), (Rational(13, 5), Rational(8, 5))]
    assert [sympify(v) for v in trace["summary"]["values"]] == [3, Rational(7, 25)]
    assert [s["kind"] for s in trace["steps"]] == ["dg2.gradient", "dg2.iteration", "dg2.table"]
    assert "dg2.compare.down" in keys(trace) and "dg2.minimum" in keys(trace)
    assert sympify(trace["summary"]["minimum"][0]) == 1
    figure = next(b for b in blocks(trace) if b["type"] == "plot")
    assert len(figure["arrows"]) == 1 and [p.get("label") for p in figure["points"]] == ["M_0", "M_1", "M*"]


def test_later_iterations_are_folded():
    trace = solve(LONG)
    details = [s for s in trace["steps"] if s["kind"] == "dg2.detail"]
    assert len(details) == 8 and all(s["collapsed"] for s in details)


def test_special_cases():
    assert "dg2.warning.up" in keys(solve(LARGE))
    assert "dg2.not_minimum" in keys(solve(SADDLE))
    still = solve(CRITICAL)
    assert still["summary"]["iterations"] == 1 and "dg2.stopped.still" in keys(still) and "dg2.compare.same" in keys(still)
    long = solve(QUARTIC)
    assert long["summary"]["stopped"] == "long" and 1 <= long["summary"]["iterations"] < 10


@pytest.mark.parametrize(
    ("change", "key"),
    [
        ({"f": "x + z"}, "dg2.error.variables"),
        ({"f": "exp(x) + y"}, "dg2.error.not_polynomial"),
        ({"f": "3"}, "dg2.error.constant"),
        ({"f": "x^7"}, "dg2.error.degree"),
        ({"step": "-0,1"}, "dg2.error.step"),
        ({"iterations": 11}, "dg2.error.iterations"),
        ({"x0": "a"}, "input.error.not_a_number"),
    ],
)
def test_invalid_input(change, key):
    with pytest.raises(InvalidInput) as error:
        page.solve({**BOWL, **change}, OPTIONS)
    assert error.value.message_key == key


@settings(max_examples=25, deadline=None)
@given(
    st.tuples(*[st.integers(-4, 4)] * 5).filter(lambda c: any(c)),
    st.integers(-3, 3), st.integers(-3, 3), st.sampled_from(["0,1", "0,25", "1/3"]), st.integers(1, 4),
)
def test_iterates_match_sympy(c, x0, y0, step, iterations):
    x, y = symbols("x y", real=True)
    f = c[0] * x**2 + c[1] * y**2 + c[2] * x * y + c[3] * x + c[4] * y
    trace = solve(problem(str(f), str(x0), str(y0), step, iterations))
    eta = {"0,1": Rational(1, 10), "0,25": Rational(1, 4), "1/3": Rational(1, 3)}[step]
    current = (Rational(x0), Rational(y0))
    for found in points(trace)[1:]:
        at = {x: current[0], y: current[1]}
        current = tuple(v - eta * diff(f, s).subs(at) for v, s in zip(current, (x, y), strict=True))
        assert found == current


def mark(kind, answer, context=BOWL):
    return api.check("descente-gradient-2d", f"dg2.{kind}", answer, context)


def test_practice_answers():
    assert mark("gradient", {"values": {"x": "4", "y": "4"}})["verdict"] == "correct"
    assert mark("gradient", {"values": {"x": "4", "y": "8"}})["wrong"] == ["y"]
    assert mark("point", {"values": {"x": "2,6", "y": "8/5"}})["verdict"] == "correct"
    assert mark("point", {"values": {"x": "3,4", "y": "2,4"}})["noteKey"] == "dg2.check.point.sign"
    assert mark("point", {"values": {"x": "-1", "y": "-2"}})["noteKey"] == "dg2.check.point.no_step"
    assert mark("value", {"value": "0,28"})["verdict"] == "correct"
    assert mark("value", {"value": "3"})["noteKey"] == "dg2.check.value.start"
    assert mark("decrease", {"choice": "down"})["verdict"] == "correct"
    assert mark("decrease", {"choice": "up"})["verdict"] == "incorrect"
    with pytest.raises(InvalidInput):
        mark("decrease", {})


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises(level):
    for seed in range(15):
        exercise = api.generate("descente-gradient-2d", level, seed)
        assert exercise == api.generate("descente-gradient-2d", level, seed)
        assert solve(exercise)["summary"]["iterations"] == exercise["iterations"]
