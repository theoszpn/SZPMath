"""The linear programming page: valid traces, exact optimum, dead ends, practice checks, generator."""

import json
from pathlib import Path

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, symbols, sympify
from sympy.solvers.simplex import InfeasibleLPError, UnboundedLPError, lpmax, lpmin

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.optimisation import programmation_lineaire as page

OPTIONS = {"locale": "fr", "rounding": 2}


def problem(objective, constraints, sense="max", nonneg=True):
    return {"sense": sense, "objective": objective, "constraints": constraints, "nonneg": nonneg}


CROSSING = problem("5x1 + 4x2", ["2x1 + x2 <= 14", "x1 + 2x2 <= 16"])
THREE = problem("3x + 2y", ["x + y <= 8", "x <= 5", "y <= 6"])
MINIMUM = problem("4x + 3y", ["2x + y >= 10", "x + 3y >= 15"], "min")
DECIMAL = problem("2x1 + 3x2", ["4x1 + 2x2 <= 17", "x1 + 3x2 <= 12"])
THIRDS = problem("x + y", ["3x + y <= 7", "x + 3y <= 7"])
SEGMENT = problem("2x + 2y", ["x + y <= 6", "x <= 4"])
UNBOUNDED = problem("x + y", ["x - y <= 2", "y - 2x <= 3"])
INFEASIBLE = problem("x + y", ["x + y <= 2", "x + y >= 5"])
NO_VERTEX = problem("x + y", ["x + y <= 2"], nonneg=False)
EXAMPLES = json.loads((Path(__file__).resolve().parents[2] / "app/content/fr/examples/programmation-lineaire.json").read_text(encoding="utf-8"))


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def optimum(trace):
    found = trace["summary"]["optimum"]
    return [sympify(c) for c in found["point"]], sympify(found["value"])


def blocks(trace):
    for step in trace["steps"]:
        yield from step["blocks"]
    yield from trace["conclusion"]


def keys(trace):
    return [block["text"]["key"] for block in blocks(trace) if "text" in block]


@pytest.mark.parametrize("input", [CROSSING, THREE, MINIMUM, DECIMAL, THIRDS, SEGMENT, UNBOUNDED, INFEASIBLE, NO_VERTEX, *[e["input"] for e in EXAMPLES]])
def test_every_case_gives_a_valid_trace(input):
    trace = solve(input)
    assert trace["questions"], "a page always has at least one checkpoint"
    assert {q["stepId"] for q in trace["questions"]} <= {s["id"] for s in trace["steps"]}


def test_the_optimum_is_exact():
    assert optimum(solve(CROSSING)) == ([4, 6], 44)
    assert optimum(solve(THREE)) == ([5, 3], 21)
    assert optimum(solve(MINIMUM)) == ([3, 4], 24)
    assert optimum(solve(DECIMAL)) == ([Rational(27, 10), Rational(31, 10)], Rational(147, 10))


def test_the_steps_follow_the_vertex_method():
    trace = solve(CROSSING)
    assert [s["kind"] for s in trace["steps"] if s["parentId"] is None] == ["pl.lines", "pl.vertices", "pl.evaluate", "pl.optimum", "pl.saturation"]
    assert [v["name"] for v in trace["summary"]["vertices"]] == ["O", "A", "B", "C"]
    assert [sympify(v["value"]) for v in trace["summary"]["vertices"]] == [0, 35, 44, 32]
    assert len([s for s in trace["steps"] if s["kind"] == "pl.vertex"]) == 4
    assert len(next(s for s in trace["steps"] if s["kind"] == "pl.rejected")["blocks"]) == 2
    assert trace["summary"]["saturated"] == [0, 1]
    assert [q["id"] for q in trace["questions"]] == ["vertices", "vertex", "optimum", "saturated"]
    figures = [b for b in blocks(trace) if b["type"] == "plot"]
    assert len(figures) == 2 and len(figures[0]["region"]) == 4
    assert [p["role"] for p in figures[1]["points"]] == ["vertex", "vertex", "optimum", "vertex"]
    assert [line["role"] for line in figures[1]["lines"]] == ["constraint", "constraint", "level"]
    table = next(b for b in blocks(trace) if b["type"] == "table")
    assert table["highlight"] == [{"row": 2, "role": "result"}]


def test_names_follow_the_variables():
    assert r"\max\ z = 5 x_{1} + 4 x_{2}" in solve(CROSSING)["intro"][1]["latex"]
    assert r"\min\ f(x, y) = 4 x + 3 y" in solve(MINIMUM)["intro"][1]["latex"]


def test_a_slack_constraint_is_not_saturated():
    trace = solve(THREE)
    assert trace["summary"]["saturated"] == [0, 1]
    assert "pl.saturation.slack" in keys(trace)


def test_decimals_follow_the_exact_values():
    conclusion = solve(DECIMAL)["conclusion"]
    assert [b["text"]["key"] for b in conclusion] == ["pl.conclusion.max", "pl.conclusion.decimal"]
    assert conclusion[1]["text"]["params"]["value"]["latex"] == r"z = \frac{147}{10} = 14{,}7"
    assert "pl.optimum.fractional" in keys(solve(DECIMAL))
    approximate = solve(THIRDS)["conclusion"][1]["text"]["params"]
    assert approximate["x"]["latex"] == r"x = \frac{7}{4} = 1{,}75" and approximate["value"]["latex"] == r"f(x, y) = \frac{7}{2} = 3{,}5"
    assert [b["text"]["key"] for b in solve(CROSSING)["conclusion"]] == ["pl.conclusion.max"]


def test_a_minimum_on_an_unbounded_region():
    trace = solve(MINIMUM)
    assert "pl.region.unbounded" in keys(trace) and trace["summary"]["status"] == "optimal"


def test_dead_ends_are_results_with_an_explanation():
    unbounded = solve(UNBOUNDED)
    assert unbounded["summary"]["status"] == "unbounded" and unbounded["conclusion"][0]["tone"] == "rejected"
    assert [q["id"] for q in unbounded["questions"]] == ["vertices", "status"]
    infeasible = solve(INFEASIBLE)
    assert infeasible["summary"]["status"] == "infeasible" and [q["id"] for q in infeasible["questions"]] == ["status"]
    assert "region" not in next(b for b in blocks(infeasible) if b["type"] == "plot")
    assert solve(NO_VERTEX)["summary"]["status"] == "no_vertex"
    segment = solve(SEGMENT)
    assert segment["summary"]["optimum"]["unique"] is False and "pl.optimum.segment" in keys(segment)
    assert "saturated" not in [q["id"] for q in segment["questions"]]


def test_input_errors_name_the_field():
    cases = [
        (problem("", ["x <= 1"]), "input.error.empty", "objective"),
        (problem("x + y", ["", " "]), "pl.error.no_constraint", "constraints.0"),
        (problem("x + y", ["x + y < 4"]), "input.error.strict", "constraints.0"),
        (problem("x + y", ["x <= 4", "x + y = 4"]), "pl.error.equality", "constraints.1"),
        (problem("x*y", ["x <= 4"]), "pl.error.not_linear", "objective"),
        (problem("x + y", ["x^2 <= 4"]), "pl.error.not_linear", "constraints.0"),
        (problem("x + x1", ["x <= 4"]), "pl.error.variables", "objective"),
        (problem("3", ["x <= 4"]), "pl.error.constant_objective", "objective"),
        (problem("x", ["2 <= 4"]), "pl.error.constant_constraint", "constraints.0"),
        (problem("x + y", ["x + y 4"]), "input.error.relation", "constraints.0"),
    ]
    for input, key, field in cases:
        with pytest.raises(InvalidInput) as error:
            page.solve(input, OPTIONS)
        assert (error.value.message_key, error.value.field) == (key, field)


def test_a_constraint_may_have_variables_on_both_sides():
    assert optimum(solve(problem("5x1 + 4x2", ["2x1 <= 14 - x2", "16 >= x1 + 2x2"]))) == ([4, 6], 44)


def test_vertices_are_told_from_the_other_intersections():
    options = solve(CROSSING)["questions"][0]["options"]
    points = [o["latex"] for o in options]
    assert len(points) == 6
    right = [o["id"] for o in options if o["latex"] in (r"\left(0 \,;\, 0\right)", r"\left(7 \,;\, 0\right)", r"\left(4 \,;\, 6\right)", r"\left(0 \,;\, 8\right)")]
    assert page.check("pl.vertices", {"selected": right}, CROSSING)["verdict"] == "correct"
    assert page.check("pl.vertices", {"selected": right[:-1]}, CROSSING)["noteKey"] == "pl.check.vertices.missing"
    assert page.check("pl.vertices", {"selected": [o["id"] for o in options]}, CROSSING)["noteKey"] == "pl.check.vertices.outside"
    with pytest.raises(InvalidInput):
        page.check("pl.vertices", {"selected": []}, CROSSING)


def test_the_crossing_and_the_optimum_are_compared_exactly():
    assert page.check("pl.vertex", {"values": {"x": "4", "y": "6"}}, CROSSING)["verdict"] == "correct"
    near = page.check("pl.vertex", {"values": {"x": "5", "y": "4"}}, CROSSING)
    assert near["noteKey"] == "pl.check.vertex.one_line" and near["wrong"] == ["x", "y"]
    assert page.check("pl.vertex", {"values": {"x": "2,7", "y": "31/10"}}, DECIMAL)["verdict"] == "correct"
    assert page.check("pl.optimum", {"values": {"x": "4", "y": "6", "value": "44"}}, CROSSING)["verdict"] == "correct"
    assert page.check("pl.optimum", {"values": {"x": "4", "y": "6", "value": "40"}}, CROSSING)["wrong"] == ["value"]
    assert page.check("pl.optimum", {"values": {"x": "7", "y": "0", "value": "35"}}, CROSSING)["noteKey"] == "pl.check.optimum.not_best"
    assert page.check("pl.optimum", {"values": {"x": "8", "y": "8", "value": "72"}}, CROSSING)["noteKey"] == "pl.check.optimum.outside"
    assert page.check("pl.optimum", {"values": {"x": "1", "y": "1", "value": "9"}}, CROSSING)["noteKey"] == "pl.check.optimum.inside"
    assert page.check("pl.optimum", {"values": {"x": "3", "y": "3", "value": "12"}}, SEGMENT)["verdict"] == "valid-alternative"
    with pytest.raises(InvalidInput):
        page.check("pl.optimum", {"values": {"x": "4", "y": "", "value": "44"}}, CROSSING)


def test_saturated_constraints_and_the_nature_of_the_problem():
    assert page.check("pl.saturated", {"selected": ["0", "1"]}, CROSSING)["verdict"] == "correct"
    assert page.check("pl.saturated", {"selected": ["0"]}, CROSSING)["noteKey"] == "pl.check.saturated.missing"
    assert page.check("pl.saturated", {"selected": ["0", "1", "2"]}, THREE)["noteKey"] == "pl.check.saturated.extra"
    assert page.check("pl.status", {"choice": "unbounded"}, UNBOUNDED)["verdict"] == "correct"
    assert page.check("pl.status", {"choice": "optimal"}, INFEASIBLE)["noteKey"] == "pl.check.status.infeasible"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_solvable(level):
    for seed in range(15):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        trace = solve(exercise)
        assert trace["summary"]["status"] == "optimal" and trace["summary"]["optimum"]["unique"]
        point, value = optimum(trace)
        answer = {"values": {"x": str(point[0]), "y": str(point[1]), "value": str(value)}}
        assert page.check("pl.optimum", answer, exercise)["verdict"] == "correct"
        if level == 1:
            assert all(c.is_Integer for c in point) and exercise["sense"] == "max"


coefficient = st.integers(1, 6)


@settings(max_examples=60, deadline=None)
@given(st.sampled_from(["max", "min"]), st.tuples(st.integers(-4, 6), st.integers(-4, 6)), st.lists(st.tuples(st.integers(-3, 6), st.integers(-3, 6), st.sampled_from(["<=", ">="]), st.integers(0, 24)), min_size=1, max_size=4))
def test_agrees_with_sympy_on_random_programmes(sense, objective, constraints):
    x, y = symbols("x y", real=True)
    if objective == (0, 0) or any((a, b) == (0, 0) for a, b, _, _ in constraints):
        return
    typed = [f"{a}*x + {b}*y {sign} {c}" for a, b, sign, c in constraints]
    trace = solve(problem(f"{objective[0]}*x + {objective[1]}*y", typed, sense))
    relations = [(a * x + b * y <= c) if sign == "<=" else (a * x + b * y >= c) for a, b, sign, c in constraints] + [x >= 0, y >= 0]
    try:
        reference = (lpmax if sense == "max" else lpmin)(objective[0] * x + objective[1] * y, relations)[0]
    except UnboundedLPError:
        assert trace["summary"]["status"] == "unbounded"
        return
    except InfeasibleLPError:
        assert trace["summary"]["status"] == "infeasible"
        return
    assert trace["summary"]["status"] == "optimal" and optimum(trace)[1] == reference


def test_the_page_is_registered_with_the_engine():
    assert api.solve(page.PAGE, CROSSING, OPTIONS)["page"] == "programmation-lineaire"
    assert api.check(page.PAGE, "pl.saturated", {"selected": ["0", "1"]}, CROSSING)["verdict"] == "correct"
