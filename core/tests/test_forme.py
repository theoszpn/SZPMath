"""Forme: skewness and excess kurtosis of a series."""

from __future__ import annotations

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, sqrt

from szpmath_core.errors import InvalidInput
from szpmath_core.methods import serie as series
from szpmath_core.solvers.stat_descriptive import forme as page

RAW = {"mode": "brute", "brute": [["1"], ["2"], ["2"], ["3"], ["12"]]}
COUNTS = {"mode": "effectifs", "effectifs": [["1", "1"], ["2", "2"], ["3", "1"], ["12", "1"]]}
CLASSES = {"mode": "classes", "classes": [["0", "10", "4"], ["10", "20", "9"], ["20", "40", "3"]]}
CONSTANT = {"mode": "effectifs", "effectifs": [["7", "4"]]}


def solve(data):
    trace = page.solve(data, {})
    assert_valid_trace(trace)
    return trace


@pytest.mark.parametrize("data", [RAW, COUNTS, CLASSES])
def test_every_form_of_data(data):
    trace = solve(data)
    kinds = [s["kind"] for s in trace["steps"]]
    assert kinds == ["fo.mean", "fo.median", "fo.table", "fo.moments", "fo.skewness", "fo.kurtosis", "fo.slides", "fo.normal"]
    assert len(trace["questions"]) == 4


def test_a_raw_series_and_its_table_agree():
    assert solve(RAW)["summary"] == solve(COUNTS)["summary"]
    assert solve(RAW)["summary"]["skewReading"] == "strong_right"


def test_a_constant_series_is_explained():
    trace = solve(CONSTANT)
    assert trace["summary"]["skewness"] is None and trace["questions"] == []
    assert trace["steps"][-1]["kind"] == "fo.constant"


def test_the_thresholds():
    assert [page.kurt_reading(Rational(k)) for k in (-3, -2, 2, 3)] == ["platy", "meso", "meso", "lepto"]
    symmetric = series.parse_serie({"mode": "brute", "brute": [["1"], ["2"], ["3"]]})
    assert page.skew_reading(symmetric) == "symmetric"


@given(st.lists(st.integers(-20, 40), min_size=3, max_size=15).filter(lambda v: len(set(v)) > 1))
@settings(max_examples=20, deadline=None)
def test_coefficients_match_the_direct_computation(values):
    serie = series.parse_serie({"mode": "brute", "brute": [[str(v)] for v in values]})
    n = len(values)
    mean = Rational(sum(values), n)
    m2, m3, m4 = (sum((v - mean) ** k for v in values) / n for k in (2, 3, 4))
    skew, kurt = page._coefficients(serie)
    assert abs((skew - m3 / m2 ** Rational(3, 2)).evalf(30)) < 1e-20
    assert kurt == m4 / m2**2 - 3 and kurt >= -2
    assert skew.evalf() * m3 >= 0 and sqrt(m2) != 0


def test_practice():
    skew, kurt = page._coefficients(series.parse_serie(RAW))
    assert page.check("fo.skewness", {"value": f"{float(skew):.2f}"}, RAW)["verdict"] == "correct"
    assert page.check("fo.kurtosis", {"value": f"{float(kurt):.2f}"}, RAW)["verdict"] == "correct"
    assert page.check("fo.kurtosis", {"value": f"{float(kurt + 3):.2f}"}, RAW)["noteKey"] == "fo.check.kurtosis.three"
    slides = page._coefficients(series.parse_serie(RAW), "n-1")[0]
    assert page.check("fo.skewness", {"value": f"{float(slides):.2f}"}, RAW)["verdict"] == "valid-alternative"
    assert page.check("fo.reading_skew", {"choice": "strong_right"}, RAW)["verdict"] == "correct"
    assert page.check("fo.reading_skew", {"choice": "strong_left"}, RAW)["noteKey"] == "fo.check.reading_skew.side"
    assert page.check("fo.reading_kurtosis", {"choice": "meso"}, RAW)["verdict"] == "correct"
    with pytest.raises(InvalidInput):
        page.check("fo.skewness", {"value": "a"}, RAW)


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_solve(level):
    exercise = page.generate(level, 5)
    assert exercise == page.generate(level, 5)
    solve(exercise)
