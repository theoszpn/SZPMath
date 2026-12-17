"""Correlation and linear regression."""

from __future__ import annotations

import json

import pytest
from conftest import ROOT, assert_valid_trace
from hypothesis import assume, given, settings
from hypothesis import strategies as st
from sympy import N, Rational, sqrt

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.stat_descriptive import correlation_regression as page

EXAMPLES = json.loads((ROOT / "app/content/fr/examples/correlation-regression.json").read_text(encoding="utf-8"))
LINE = {"data": [["1", "2"], ["2", "3"], ["3", "7"], ["4", "8"]], "predict": "5", "model": "lineaire"}


def solve(data):
    trace = page.solve(data, {})
    assert_valid_trace(trace)
    return trace


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: e["id"])
def test_examples(example):
    kinds = [s["kind"] for s in solve(example["input"])["steps"]]
    assert kinds[:6] == ["cr.cloud", "cr.means", "cr.covariance", "cr.correlation", "cr.test", "cr.line"]


def test_the_line_by_hand():
    summary = solve(LINE)["summary"]
    assert (summary["cov"], summary["a"], summary["b"], summary["prediction"]) == ("11/4", "11/5", "-1/2", "21/2")
    assert summary["rejected"] is True  # R² = 121/130


def test_the_best_model_of_a_power_cloud_is_the_power_model():
    data = {"data": [[str(x), str(3 * x**2)] for x in (1, 2, 3, 4, 5)], "predict": "6", "model": "meilleur"}
    trace = solve(data)
    assert trace["summary"]["model"] == "puissance"
    assert page.check("cr.prediction", {"value": "108"}, data)["verdict"] == "correct"


def test_models_without_a_logarithm_are_skipped():
    data = {"data": [["-1", "-2"], ["0", "1"], ["2", "3"], ["3", "9"]], "model": "meilleur"}
    assert solve(data)["summary"]["model"] == "lineaire"


def test_degenerate_clouds():
    assert solve({"data": [["2", "1"], ["2", "4"], ["2", "5"]]})["summary"]["a"] is None
    assert solve({"data": [["1", "4"], ["2", "4"], ["3", "4"]]})["summary"]["r"] is None
    assert solve({"data": [["1", "3"], ["2", "5"], ["3", "7"]]})["summary"]["rejected"] is True  # |R| = 1


@given(st.lists(st.tuples(st.integers(-20, 20), st.integers(-20, 20)), min_size=3, max_size=10))
@settings(max_examples=25, deadline=None)
def test_against_the_centred_formulas(rows):
    xs, ys = [r[0] for r in rows], [r[1] for r in rows]
    assume(len(set(xs)) > 1 and len(set(ys)) > 1)
    n = len(rows)
    mx, my = Rational(sum(xs), n), Rational(sum(ys), n)
    cov = sum((x - mx) * (y - my) for x, y in rows) / n
    vx, vy = sum((x - mx) ** 2 for x in xs) / n, sum((y - my) ** 2 for y in ys) / n
    summary = solve({"data": [[str(x), str(y)] for x, y in rows]})["summary"]
    assert summary["cov"] == str(cov) and summary["a"] == str(cov / vx)
    assert summary["r"] == str(cov / sqrt(vx * vy))


def test_p_value_agrees_with_the_critical_value():
    critical = Rational(str(N(page.StudentQuantile(Rational(39, 40), 5), 30)))
    assert abs(N(page.StudentPValue(critical**2, 5), 20) - Rational(1, 20)) < Rational(1, 10**15)


@pytest.mark.parametrize(("data", "field"), [
    ({"data": [["1", "2"], ["2", "a"], ["3", "1"]]}, "data.1.1"),
    ({"data": [["1", "2"], ["2", "3"]]}, "data"),
    ({"data": [["1", "2"], ["2", "5"], ["3", "10"]], "model": "meilleur", "predict": "-1"}, "predict"),
])
def test_a_bad_entry_is_named(data, field):
    with pytest.raises(InvalidInput) as error:
        page.solve(data, {})
    assert error.value.field == field


def test_practice():
    assert page.check("cr.cov", {"value": "2,75"}, LINE)["verdict"] == "correct"
    assert page.check("cr.cov", {"value": "3,67"}, LINE)["noteKey"] == "cr.check.cov.divisor"
    assert page.check("cr.r", {"value": "0,96"}, LINE)["verdict"] == "correct"
    assert page.check("cr.line", {"values": {"a": "2,2", "b": "-0,5"}}, LINE)["verdict"] == "correct"
    assert page.check("cr.line", {"values": {"a": "-0,5", "b": "2,2"}}, LINE)["noteKey"] == "cr.check.line.swapped"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_solve(level):
    exercise = page.generate(level, 11)
    assert exercise == page.generate(level, 11)
    solve(exercise)
