"""The prix fictifs page: valid traces, the second resolution, the ratios, practice checks, generator."""

import json
from pathlib import Path

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, symbols, sympify
from sympy.solvers.simplex import lpmax

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.optimisation import prix_fictifs as page

OPTIONS = {"locale": "fr", "rounding": 2}
EXAMPLES = json.loads((Path(__file__).resolve().parents[2] / "app/content/fr/examples/prix-fictifs.json").read_text(encoding="utf-8"))


def problem(objective, constraints, constraint=1, change="1", sense="max", task="resolve"):
    return {"task": task, "sense": sense, "objective": objective, "constraints": constraints, "nonneg": True, "constraint": constraint, "change": change}


BASE = ["3x + y <= 18", "x + 2y <= 16"]
ONE = problem("5x + 4y", BASE, 2)
FAR = problem("5x + 4y", BASE, 2, "30")
UNUSED = problem("3x + 2y", ["x + y <= 8", "x <= 5", "y <= 6"], 3, "2")
RATIOS = problem("9x1 + 8x2 + 5x3", ["3x1 + 2x2 + x3 <= 30"], task="ratios")
TIE = problem("4x + 2y", ["2x + y <= 10"], task="ratios")


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def keys(trace):
    every = [block for step in trace["steps"] for block in step["blocks"]] + trace["conclusion"]
    return [block["text"]["key"] for block in every if "text" in block]


def summary(trace, name):
    return sympify(trace["summary"][name])


def test_one_more_unit():
    trace = solve(ONE)
    assert [sympify(c) for c in trace["summary"]["optimum"]["point"]] == [4, 6]
    assert [sympify(c) for c in trace["summary"]["new"]["point"]] == [Rational(19, 5), Rational(33, 5)]
    assert summary(trace, "difference") == Rational(7, 5)
    assert summary(trace, "price") == Rational(7, 5)
    assert [sympify(p) for p in trace["summary"]["prices"]] == [Rational(6, 5), Rational(7, 5)]
    assert not trace["summary"]["moved"]
    assert "pf.gradients.check" in keys(trace)
    assert [q["kind"] for q in trace["questions"]] == ["pf.vertex", "pf.value", "pf.price"]


def test_a_large_change_moves_the_optimum():
    trace = solve(FAR)
    assert trace["summary"]["moved"]
    assert [sympify(c) for c in trace["summary"]["new"]["point"]] == [0, 18]
    assert summary(trace, "price") == Rational(7, 5)
    assert summary(trace, "per_unit") == Rational(14, 15)
    assert "pf.difference.moved" in keys(trace)
    assert "pf.vertex.outside" in keys(trace)


def test_a_constraint_that_is_not_binding_has_no_price():
    trace = solve(UNUSED)
    assert summary(trace, "price") == 0
    assert summary(trace, "difference") == 0
    assert "pf.prices.zero" in keys(trace)


def test_right_hand_side_written_on_the_left():
    flipped = solve(problem("5x + 4y", ["3x + y <= 18", "16 >= x + 2y"], 2))
    assert summary(flipped, "price") == Rational(7, 5)


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: e["id"])
def test_examples(example):
    trace = solve(example["input"])
    assert trace["summary"]["status"] == "optimal"
    assert trace["questions"]


@pytest.mark.parametrize("input, status", [
    (problem("x + y", ["x + y <= 2", "x + y >= 5"]), "infeasible"),
    (problem("x + y", ["x - y <= 2", "y - 2x <= 3"]), "unbounded"),
    (problem("x + y", ["x + y <= 4", "x >= 1"], 1, "-5"), "infeasible"),
])
def test_dead_ends(input, status):
    trace = solve(input)
    assert trace["summary"]["status"] == status
    assert page.check("pf.status", {"choice": status}, trace["input"])["verdict"] == "correct"


def test_degenerate_vertex():
    trace = solve(problem("x + y", ["x + y <= 4", "x <= 2", "y <= 2"], 1))
    assert "pf.prices.degenerate" in keys(trace)


def test_ratios():
    trace = solve(RATIOS)
    assert [sympify(r) for r in trace["summary"]["ratios"]] == [3, 4, 5]
    assert sympify(trace["summary"]["optimum"]["value"]) == 150
    assert summary(trace, "price") == 5


def test_equal_ratios_accept_every_optimum():
    trace = solve(TIE)
    assert not trace["summary"]["unique"]
    assert "pf.optimum.tie" in keys(trace)
    assert page.check("pf.optimum", {"values": {"x": "5", "y": "0", "value": "20"}}, trace["input"])["verdict"] == "correct"
    assert page.check("pf.optimum", {"values": {"x": "0", "y": "10", "value": "20"}}, trace["input"])["verdict"] == "valid-alternative"


@pytest.mark.parametrize("input, key", [
    (problem("5x + 4y", BASE, 3), "pf.error.constraint"),
    (problem("5x + 4y", BASE, 1, "0"), "pf.error.change_zero"),
    (problem("5x + 4y", BASE, task="ratios"), "pf.error.ratio_one"),
    (problem("x + y", ["x + y >= 3"], task="ratios"), "pf.error.ratio_shape.max"),
    (problem("x*y", BASE), "pl.error.not_linear"),
])
def test_invalid(input, key):
    with pytest.raises(InvalidInput) as error:
        page.solve(input, OPTIONS)
    assert error.value.message_key == key


@settings(max_examples=25, deadline=None)
@given(a=st.integers(1, 5), b=st.integers(1, 5), c=st.integers(1, 5), d=st.integers(1, 5), p=st.integers(1, 7), q=st.integers(1, 7), change=st.integers(1, 6))
def test_values_agree_with_the_simplex(a, b, c, d, p, q, change):
    trace = solve(problem(f"{p}x + {q}y", [f"{a}x + {b}y <= 20", f"{c}x + {d}y <= 24"], 1, str(change)))
    x, y = symbols("x y")
    for bound, key in ((20, "optimum"), (20 + change, "new")):
        best, _ = lpmax(p * x + q * y, [a * x + b * y <= bound, c * x + d * y <= 24, x >= 0, y >= 0])
        assert sympify(trace["summary"][key]["value"]) == best


def test_checks():
    context = solve(ONE)["input"]
    check = lambda kind, answer: page.check(kind, answer, context)
    assert check("pf.vertex", {"values": {"x": "3,8", "y": "33/5"}})["verdict"] == "correct"
    assert check("pf.vertex", {"values": {"x": "4", "y": "6"}})["noteKey"] == "pf.check.vertex.old"
    assert check("pf.value", {"value": "45,4"})["verdict"] == "correct"
    assert check("pf.value", {"value": "44"})["noteKey"] == "pf.check.value.old"
    assert check("pf.price", {"value": "1,4"})["verdict"] == "correct"
    assert check("pf.price", {"value": "-1,4"})["noteKey"] == "pf.check.price.sign"
    far = solve(FAR)["input"]
    assert page.check("pf.price", {"value": "28"}, far)["noteKey"] == "pf.check.price.total"
    assert page.check("pf.price", {"value": "14/15"}, far)["noteKey"] == "pf.check.price.average"
    ratios = solve(RATIOS)["input"]
    assert page.check("pf.ratios", {"values": {"x1": "3", "x2": "4", "x3": "5"}}, ratios)["verdict"] == "correct"
    assert page.check("pf.ratios", {"values": {"x1": "1/3", "x2": "1/4", "x3": "1/5"}}, ratios)["noteKey"] == "pf.check.ratios.inverted"
    assert page.check("pf.price", {"value": "5"}, ratios)["verdict"] == "correct"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate(level):
    for seed in range(8):
        exercise = api.generate("prix-fictifs", level, seed)
        assert exercise == api.generate("prix-fictifs", level, seed)
        assert solve(exercise)["summary"]["status"] == "optimal"
