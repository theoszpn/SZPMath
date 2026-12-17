"""Dispersion: range, quartiles, deviations, variance, relative dispersion, outliers, winsorisation."""

from __future__ import annotations

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, sqrt

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.stat_descriptive import dispersion as page


def raw(values, **extra):
    return {"mode": "brute", "brute": [[str(v)] for v in values], **extra}


RAW = raw([3, 6, 7, 7, 8, 9, 10, 11, 12, 40])
COUNTS = {"mode": "effectifs", "effectifs": [["0", "4"], ["1", "9"], ["2", "12"], ["3", "7"], ["4", "3"]]}
CLASSES = {"mode": "classes", "classes": [["0", "10", "6"], ["10", "20", "14"], ["20", "40", "8"]]}
STEPS = [f"dp.{name}" for name in ("table", "range", "quartiles", "iqr", "absolute", "variance", "std", "relative", "box", "winsor")]


def solve(data):
    trace = page.solve(data, {})
    assert_valid_trace(trace)
    return trace


@pytest.mark.parametrize("data", [RAW, COUNTS, CLASSES, raw([-2, -1, 0, 1, 2]), raw([5, 5, 5])])
def test_every_form_of_data(data):
    assert [s["kind"] for s in solve(data)["steps"]] == STEPS


def test_the_results_of_a_small_series():
    summary = solve(RAW)["summary"]
    assert (summary["q1"], summary["median"], summary["q3"], summary["iqr"], summary["range"]) == ("7", "17/2", "11", "4", "37")
    assert summary["outliers"] == ["40"]
    assert summary["winsorised"] == 0


def test_winsorisation_replaces_the_ends():
    summary = solve({**RAW, "alpha": "10"})["summary"]
    assert summary["winsorised"] == 1
    assert Rational(summary["winsor"]) == Rational(6 + 6 + 7 + 7 + 8 + 9 + 10 + 11 + 12 + 12, 10)


def test_classes_have_no_outlier_and_no_winsorisation():
    trace = solve(CLASSES)
    assert trace["summary"]["outliers"] == [] and trace["summary"]["winsor"] is None
    assert [q["id"] for q in trace["questions"]] == ["quartiles", "variance", "std", "cv"]


def test_a_zero_mean_is_a_result():
    summary = solve(raw([-2, -1, 0, 1, 2]))["summary"]
    assert summary["cv"] is None and summary["emr"] is None and summary["cir"] is None


@given(st.lists(st.integers(-20, 60), min_size=2, max_size=20))
@settings(max_examples=20, deadline=None)
def test_variances_match_the_direct_computation(values):
    summary = page.solve(raw(values), {})["summary"]
    n, mean = len(values), Rational(sum(values), len(values))
    squares = sum((v - mean) ** 2 for v in values)
    assert Rational(summary["variance"]) == squares / n
    assert Rational(summary["variance_corrected"]) == squares / (n - 1)


@pytest.mark.parametrize(("data", "field"), [({**RAW, "alpha": "50"}, "alpha"), (raw([1, "a"]), "brute.1.0")])
def test_a_bad_entry_is_named(data, field):
    with pytest.raises(InvalidInput) as error:
        page.solve(data, {})
    assert error.value.field == field


def test_practice():
    data = raw([2, 4, 9])
    assert page.check("dp.variance", {"value": "8,67"}, data)["verdict"] == "correct"
    corrected = page.check("dp.variance", {"value": "13"}, data)
    assert (corrected["verdict"], corrected["noteKey"]) == ("valid-alternative", "dp.check.variance.corrected")
    assert page.check("dp.std", {"value": str(sqrt(13).evalf(3))}, data)["verdict"] == "valid-alternative"
    assert page.check("dp.std", {"value": "8,67"}, data)["noteKey"] == "dp.check.std.variance"
    assert page.check("dp.quartiles", {"values": {"q1": "2", "q3": "9"}}, data)["verdict"] == "correct"
    assert page.check("dp.quartiles", {"values": {"q1": "2", "q3": "8"}}, data)["wrong"] == ["q3"]
    assert page.check("dp.outliers", {"choice": "yes"}, RAW)["verdict"] == "correct"
    assert page.check("dp.cv", {"value": "58,88"}, data)["verdict"] == "correct"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_solve(level):
    exercise = page.generate(level, 7)
    assert exercise == page.generate(level, 7)
    solve(exercise)
