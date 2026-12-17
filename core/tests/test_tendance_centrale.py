"""Tendance centrale, and the series module every descriptive page reads its data with."""

from __future__ import annotations

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational

from szpmath_core.errors import InvalidInput
from szpmath_core.methods import serie as series
from szpmath_core.solvers.stat_descriptive import tendance_centrale as page

RAW = {"mode": "brute", "brute": [["4"], ["9"], ["9"], ["2"], ["7"], ["13"], ["9"], ["5"]]}
COUNTS = {"mode": "effectifs", "effectifs": [["2", "1"], ["4", "1"], ["5", "1"], ["7", "1"], ["9", "3"], ["13", "1"]]}
CLASSES = {"mode": "classes", "classes": [["0", "10", "6"], ["10", "20", "14"], ["20", "25", "11"], ["25", "30", "13"], ["30", "50", "8"]]}


def solve(data, **extra):
    trace = page.solve({**data, **extra}, {})
    assert_valid_trace(trace)
    return trace


@pytest.mark.parametrize("data", [RAW, COUNTS, CLASSES])
def test_every_form_of_data(data):
    trace = solve(data)
    assert [s["kind"] for s in trace["steps"]][:4] == ["tc.table", "tc.mode", "tc.median", "tc.mean"]


def test_a_raw_series_and_its_table_agree():
    assert solve(RAW)["summary"] == solve(COUNTS)["summary"]
    summary = solve(RAW)["summary"]
    assert (summary["median"], summary["mean"], summary["mode"]) == ("8", "29/4", ["9"])


def test_classes_use_density_interpolation_and_centres():
    serie = series.parse_serie(CLASSES)
    assert serie.modes() == [3]  # the densest class, not the fullest
    assert serie.median() == 20 + 5 * Rational(26 - 20, 11)
    assert serie.mean() == Rational(sum(c * n for c, n in zip([5, 15, Rational(45, 2), Rational(55, 2), 40], [6, 14, 11, 13, 8])), 52)
    trace = solve(CLASSES)
    assert trace["summary"]["trimmed"] is None


def test_quartiles_leave_the_median_of_an_odd_series_out():
    serie = series.parse_serie({"mode": "brute", "brute": [[str(v)] for v in [1, 2, 4, 7, 8, 9, 20]]})
    assert (serie.quartile(1), serie.median(), serie.quartile(3)) == (2, 7, 9)


def test_no_geometric_mean_with_a_negative_value():
    trace = solve({"mode": "brute", "brute": [["-1"], ["2"], ["3"]]})
    assert trace["summary"]["geometric"] is None and trace["summary"]["harmonic"] is None


@given(st.lists(st.integers(-30, 60), min_size=2, max_size=25))
@settings(max_examples=25, deadline=None)
def test_median_and_mean_match_the_direct_computation(values):
    serie = series.parse_serie({"mode": "brute", "brute": [[str(v)] for v in values]})
    ordered = sorted(values)
    half = len(ordered) // 2
    expected = ordered[half] if len(ordered) % 2 else Rational(ordered[half - 1] + ordered[half], 2)
    assert serie.median() == expected
    assert serie.mean() == Rational(sum(values), len(values))


@pytest.mark.parametrize(("data", "field"), [
    ({"mode": "effectifs", "effectifs": [["1", "2"], ["2", "0"]]}, "effectifs.1.1"),
    ({"mode": "classes", "classes": [["0", "10", "2"], ["12", "20", "3"]]}, "classes.1.0"),
    ({"mode": "brute", "brute": [["1"], ["a"]]}, "brute.1.0"),
    ({"mode": "qualitative", "qualitative": [["a", "2"], ["b", "3"]]}, "mode"),
])
def test_a_bad_entry_is_named(data, field):
    with pytest.raises(InvalidInput) as error:
        page.solve(data, {})
    assert error.value.field == field


def test_practice():
    assert page.check("tc.median", {"value": "8"}, RAW)["verdict"] == "correct"
    wrong = page.check("tc.median", {"value": "7,25"}, RAW)
    assert wrong["noteKey"] == "tc.check.median.mean"
    assert page.check("tc.mode", {"selected": ["4"]}, RAW)["verdict"] == "correct"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_solve(level):
    exercise = page.generate(level, 11)
    assert exercise == page.generate(level, 11)
    solve(exercise)
