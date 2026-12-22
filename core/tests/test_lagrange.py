"""The Lagrange multipliers page: valid traces, exact points, dead ends, practice checks, generator."""

import json
from pathlib import Path

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, sqrt, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.optimisation import lagrange as page

OPTIONS = {"locale": "fr", "rounding": 2}


def problem(f, constraint, convention="plus", positive=True):
    return {"f": f, "constraint": constraint, "convention": convention, "positive": positive}


SQUARES = problem("x^2 + y^2", "3x + 4y = 25", positive=False)
BUDGET = problem("x*y", "2x + 5y = 40")
BOX = problem("x*y + 2x*z + 2y*z", "x*y*z = 32")
CIRCLE = problem("3x + 4y", "x^2 + y^2 = 25", "minus", False)
CUBE = problem("x*y + y*z + x*z", "x*y*z = 27")
ROOT = problem("x^(1/2)*y^(1/2)", "2x + y = 10")
LOG = problem("ln(x) + 2ln(y)", "x + y = 9")
ELLIPSE = problem("x1^2 + 2x2^2", "x1^2 + x2^2 = 1", positive=False)
SPHERE = problem("x*y*z", "x^2 + y^2 + z^2 = 12", positive=False)
CONSTANT = problem("x^2 + y^2", "x^2 + y^2 = 1", positive=False)
NONE = problem("x + y", "x - y = 1", positive=False)
HARD = problem("x^4 + y^4 + x*y", "x^3 + y^3 + x = 1", positive=False)
EXAMPLES = json.loads((Path(__file__).resolve().parents[2] / "app/content/fr/examples/lagrange.json").read_text(encoding="utf-8"))
ALL = [SQUARES, BUDGET, BOX, CIRCLE, CUBE, ROOT, LOG, ELLIPSE, SPHERE, CONSTANT, NONE, HARD, *[e["input"] for e in EXAMPLES if "method" not in e["input"]]]


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def points(trace):
    return [([sympify(c) for c in p["point"]], sympify(p["multiplier"]), sympify(p["value"]), p["nature"]) for p in trace["summary"]["points"]]


def blocks(trace):
    for step in trace["steps"]:
        yield from step["blocks"]
    yield from trace["conclusion"]


def keys(trace):
    return [block["text"]["key"] for block in blocks(trace) if "text" in block]


@pytest.mark.parametrize("input", ALL)
def test_every_case_gives_a_valid_trace(input):
    trace = solve(input)
    assert trace["questions"]
    assert {q["stepId"] for q in trace["questions"]} <= {s["id"] for s in trace["steps"]}


def test_the_points_are_exact():
    assert points(solve(SQUARES)) == [([3, 4], -2, 25, "min")]
    assert points(solve(BUDGET)) == [([10, 4], -2, 40, "max")]
    assert points(solve(BOX)) == [([4, 4, 2], -1, 48, None)]
    assert points(solve(CUBE)) == [([3, 3, 3], Rational(-2, 3), 27, None)]
    assert points(solve(ROOT))[0][:3] == ([Rational(5, 2), 5], -sqrt(2) / 4, 5 * sqrt(2) / 2)
    assert points(solve(LOG))[0][:2] == ([3, 6], Rational(-1, 3))


def test_the_minus_convention_gives_the_opposite_multiplier():
    plus = points(solve({**CIRCLE, "convention": "plus"}))
    minus = points(solve(CIRCLE))
    assert [p[0] for p in plus] == [p[0] for p in minus]
    assert [p[1] for p in plus] == [-p[1] for p in minus]
    assert "lag.alternative.plus" in keys(solve(CIRCLE)) and "lag.alternative.minus" in keys(solve(SQUARES))


def test_several_points_are_compared_by_their_values():
    trace = solve(CIRCLE)
    assert [(p[2], p[3]) for p in points(trace)] == [(-25, "min"), (25, "max")]
    assert trace["summary"]["best"] == 1
    assert "lag.conclusion.several" in keys(trace)
    assert any(block["type"] == "table" for block in blocks(trace))


def test_the_steps_and_the_two_ways_of_solving():
    trace = solve(SQUARES)
    top = [s["kind"] for s in trace["steps"] if s["parentId"] is None]
    assert top == ["lag.constraint", "lag.lagrangian", "lag.partials", "lag.system", "lag.solve", "lag.value", "lag.multiplier"]
    assert "lag.solve.from_lambda" in keys(trace)
    assert [q["id"] for q in trace["questions"]] == ["equations", "point", "value", "multiplier", "effect"]
    nature = [s for s in trace["steps"] if s["kind"] == "lag.nature"]
    assert len(nature) == 1 and nature[0]["collapsed"]
    drawing = next(b for b in blocks(trace) if b["type"] == "plot")
    assert [c["role"] for c in drawing["contours"]] == ["level", "constraint"]
    assert [p["label"] for p in drawing["points"]] == ["M"]
    cube = solve(CUBE)
    assert "lag.solve.express" in keys(cube) and not [s for s in cube["steps"] if s["kind"] == "lag.nature"]
    assert not [b for b in blocks(cube) if b["type"] == "plot"]


def test_the_effect_of_one_more_unit():
    trace = solve(SQUARES)
    assert sympify(trace["summary"]["effect"]) == 2
    assert "lag.multiplier.up" in keys(trace) and "lag.multiplier.close" in keys(trace)
    assert "lag.multiplier.exact" not in keys(trace)


def test_dead_ends_are_results_with_an_explanation():
    for input, status in ((CONSTANT, "infinite"), (NONE, "none"), (HARD, "no_closed_form")):
        trace = solve(input)
        assert trace["summary"]["status"] == status
        assert trace["conclusion"][0]["tone"] == "rejected"
        assert [q["id"] for q in trace["questions"]] == ["equations"]


def test_a_singular_point_of_the_constraint_is_reported():
    trace = solve(problem("x + y", "x^2 = y^3", positive=False))
    assert "lag.constraint.singular" in keys(trace)


@pytest.mark.parametrize(
    ("input", "key", "field"),
    [
        (problem("", "x + y = 1"), "input.error.empty", "f"),
        (problem("x + y", "x + y <= 1"), "lag.error.not_equality", "constraint"),
        (problem("x + y", "x + y"), "input.error.relation", "constraint"),
        (problem("x^2", "x = 1"), "lag.error.one_variable", "f"),
        (problem("x + x1", "x + y = 1"), "lag.error.variables", "f"),
        (problem("3", "x + y = 1"), "lag.error.constant_objective", "f"),
        (problem("sin(x) + y", "x + y = 1"), "lag.error.function", "f"),
        (problem("x + y", "x^5 + y = 1"), "lag.error.function", "constraint"),
    ],
)
def test_input_errors_name_the_field(input, key, field):
    with pytest.raises(InvalidInput) as error:
        page.solve(input, OPTIONS)
    assert (error.value.message_key, error.value.field) == (key, field)


def test_equations_are_compared_up_to_a_factor_and_in_either_convention():
    right = {"values": {"x": "2x + 3lambda", "y": "y + 2λ = 0"}}
    assert page.check("lag.equations", right, SQUARES)["verdict"] == "correct"
    other = {"values": {"x": "2x - 3lambda", "y": "2y - 4lambda"}}
    assert page.check("lag.equations", other, SQUARES)["noteKey"] == "lag.check.equations.minus"
    wrong = page.check("lag.equations", {"values": {"x": "2x + 3lambda", "y": "2y + 3lambda"}}, SQUARES)
    assert wrong["verdict"] == "incorrect" and wrong["wrong"] == ["y"]


def test_point_value_multiplier_and_effect():
    assert page.check("lag.point", {"values": {"x": "3", "y": "4"}}, SQUARES)["verdict"] == "correct"
    assert page.check("lag.point", {"values": {"x": "7", "y": "1"}}, SQUARES)["noteKey"] == "lag.check.point.not_critical"
    assert page.check("lag.point", {"values": {"x": "1", "y": "1"}}, SQUARES)["noteKey"] == "lag.check.point.off_constraint"
    assert page.check("lag.point", {"values": {"x": "-3", "y": "-4"}}, CIRCLE)["verdict"] == "correct"
    assert page.check("lag.value", {"value": "25"}, SQUARES)["verdict"] == "correct"
    assert page.check("lag.value", {"value": "-25"}, CIRCLE)["noteKey"] == "lag.check.value.smaller"
    assert page.check("lag.multiplier", {"value": "-2"}, SQUARES)["verdict"] == "correct"
    assert page.check("lag.multiplier", {"value": "2"}, SQUARES)["verdict"] == "valid-alternative"
    assert page.check("lag.multiplier", {"value": "3"}, SQUARES)["verdict"] == "incorrect"
    assert page.check("lag.effect", {"value": "2"}, SQUARES)["verdict"] == "correct"
    assert page.check("lag.effect", {"value": "4"}, SQUARES)["verdict"] == "incorrect"


@settings(max_examples=25, deadline=None)
@given(a=st.integers(1, 5), b=st.integers(1, 5), p=st.integers(1, 5), q=st.integers(1, 5), c=st.integers(1, 30))
def test_cross_check_of_a_quadratic_under_a_line(a, b, p, q, c):
    trace = solve(problem(f"{a}*x^2 + {b}*y^2", f"{p}*x + {q}*y = {c}", positive=False))
    # The minimum of a x^2 + b y^2 on p x + q y = c, by substitution.
    total = p * p * b + q * q * a
    assert points(trace)[0][0] == [Rational(p * b * c, total), Rational(q * a * c, total)]


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_solvable(level):
    for seed in range(8):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        trace = solve(exercise)
        assert trace["summary"]["status"] == "ok"
        assert len(trace["summary"]["points"]) == 1


def test_the_engine_protocol_reaches_the_page():
    assert api.solve("lagrange", SQUARES, OPTIONS)["page"] == "lagrange"
    assert api.generate("lagrange", 2, 1) == page.generate(2, 1)
