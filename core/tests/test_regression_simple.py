"""Régression simple: valid traces, the line cross-checked against a floating-point computation,
the three curves, practice checks and generator. Data are original."""

import json
import math

import pytest
from conftest import ROOT, assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import N, Rational, sympify

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.modeles_apprentissage import regression_simple as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
LINE = {"task": "droite", "data": [["1", "3"], ["2", "5"], ["3", "7"], ["4", "10"]], "divisor": "n", "predict": "6"}
CONSTANT_X = {"task": "droite", "data": [["2", "1"], ["2", "3"], ["2", "5"]], "divisor": "n", "predict": "3"}
CONSTANT_Y = {"task": "droite", "data": [["1", "4"], ["2", "4"], ["3", "4"]], "divisor": "n", "predict": ""}
EXAMPLES = json.loads((ROOT / "app/content/fr/examples/regression-simple.json").read_text(encoding="utf-8"))


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def floating(input):
    """Slope, constant and R² in floating point, straight from the definitions."""
    number = lambda t: float(t.replace(",", "."))
    pairs = [(number(a), number(b)) for a, b in input["data"]]
    model = input.get("model") if input["task"] == "linearisable" else None
    X = [math.log(x) if model in ("puissance", "logarithmique") else x for x, _ in pairs]
    Y = [math.log(y) if model in ("exponentiel", "puissance") else y for _, y in pairs]
    mx, my = sum(X) / len(X), sum(Y) / len(Y)
    a = sum((u - mx) * (v - my) for u, v in zip(X, Y, strict=True)) / sum((u - mx) ** 2 for u in X)
    b = my - a * mx
    fitted = [math.exp(a * u + b) if model in ("exponentiel", "puissance") else a * u + b for u in X]
    mean = sum(y for _, y in pairs) / len(pairs)
    r2 = 1 - sum((y - f) ** 2 for (_, y), f in zip(pairs, fitted, strict=True)) / sum((y - mean) ** 2 for _, y in pairs)
    return a, b, r2


@pytest.mark.parametrize("input", [LINE, *[example["input"] for example in EXAMPLES]])
def test_every_case_agrees_with_the_floating_computation(input):
    summary = solve(input)["summary"]
    found = [float(N(sympify(summary[k]))) for k in ("a", "b", "r2")]
    assert found == pytest.approx(floating(input))


def test_the_steps_and_the_special_cases():
    trace = solve(LINE)
    assert [s["kind"] for s in trace["steps"] if s["parentId"] is None] == ["rs.table", "rs.statistics", "rs.line", "rs.residuals", "rs.quality", "rs.prediction"]
    assert [q["id"] for q in trace["questions"]] == ["cov", "r", "line", "r2", "prediction"]
    assert Rational(trace["summary"]["a"]) == Rational(23, 10) and Rational(trace["summary"]["r2"]) == sympify(trace["summary"]["r"]) ** 2
    curve = solve(EXAMPLES[2]["input"])
    assert [s["kind"] for s in curve["steps"] if s["parentId"] is None][:1] == ["rs.change"]
    assert any(s["kind"] == "rs.back" for s in curve["steps"])
    none = solve(CONSTANT_X)
    assert none["summary"]["a"] is None and [q["id"] for q in none["questions"]] == ["cov"]
    flat = solve(CONSTANT_Y)
    assert flat["summary"]["r"] is None and flat["summary"]["r2"] is None and Rational(flat["summary"]["a"]) == 0


@pytest.mark.parametrize("change, field", [
    ({"task": "linearisable", "model": "exponentiel", "data": [["1", "2"], ["2", "0"], ["3", "4"]]}, "data.1.1"),
    ({"task": "linearisable", "model": "puissance", "data": [["0", "2"], ["2", "3"], ["3", "4"]]}, "data.0.0"),
    ({"task": "linearisable", "model": "logarithmique", "predict": "-1"}, "predict"),
    ({"task": "linearisable", "model": "exponentiel", "predict": "10000"}, "predict"),
    ({"data": [["1", "2"], ["2", "3"]]}, "data"),
])
def test_invalid_inputs_name_the_field(change, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**LINE, **change}, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_reference_and_explains_slips():
    verdict = lambda kind, answer: page.check(kind, answer, LINE)
    assert verdict("rs.cov", {"value": "2,875"})["verdict"] == "correct"
    assert verdict("rs.cov", {"value": "3,83"})["noteKey"] == "rs.check.cov.n"
    assert verdict("rs.r", {"value": "0,99"})["verdict"] == "correct"
    assert verdict("rs.line", {"values": {"a": "2,3", "b": "0,5"}})["verdict"] == "correct"
    assert verdict("rs.line", {"values": {"a": "0,5", "b": "2,3"}})["noteKey"] == "rs.check.line.swapped"
    assert verdict("rs.r2", {"value": "0,99"})["verdict"] == "correct"
    assert verdict("rs.prediction", {"value": "14,3"})["verdict"] == "correct"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    for seed in range(5):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        assert solve(exercise)["questions"][0]["id"] == "cov"


@settings(max_examples=12, deadline=None)
@given(st.lists(st.tuples(st.integers(-9, 9), st.integers(-20, 20)), min_size=3, max_size=6))
def test_any_data_give_the_least_squares_line(rows):
    input = {"task": "droite", "data": [[str(x), str(y)] for x, y in rows], "divisor": "n", "predict": ""}
    summary = solve(input)["summary"]
    if len({x for x, _ in rows}) == 1:
        assert summary["a"] is None
    else:
        a, b = Rational(summary["a"]), Rational(summary["b"])
        assert sum(y - a * x - b for x, y in rows) == 0 and sum(x * (y - a * x - b) for x, y in rows) == 0
