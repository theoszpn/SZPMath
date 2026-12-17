"""Tableaux et graphiques: the frequency table, densities, pie angles and the charts of each type."""

from __future__ import annotations

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.stat_descriptive import tableaux_graphiques as page

RAW = {"mode": "brute", "brute": [["3"], ["1"], ["1"], ["2"], ["3"], ["3"], ["5"], ["1"], ["3"]]}
COUNTS = {"mode": "effectifs", "effectifs": [["1", "3"], ["2", "1"], ["3", "4"], ["5", "1"]]}
CLASSES = {"mode": "classes", "classes": [["0", "5", "4"], ["5", "10", "9"], ["10", "30", "7"]]}
EQUAL = {"mode": "classes", "classes": [["0", "5", "4"], ["5", "10", "9"], ["10", "15", "7"]]}
WORDS = {"mode": "qualitative", "qualitative": [["chat", "9"], ["chien", "6"], ["poisson", "3"]]}


def solve(data):
    trace = page.solve(data, {})
    assert_valid_trace(trace)
    return trace


def charts(trace):
    return [block["kind"] for step in trace["steps"] for block in step["blocks"] if block["type"] == "chart"]


@pytest.mark.parametrize(("data", "kind", "drawn"), [
    (RAW, "discrete", ["bars", "cumulative"]),
    (COUNTS, "discrete", ["bars", "cumulative"]),
    (CLASSES, "continuous", ["histogram", "cumulative"]),
    (EQUAL, "continuous", ["histogram", "cumulative"]),
    (WORDS, "qualitative", ["bars", "pie"]),
])
def test_each_type_has_its_charts(data, kind, drawn):
    trace = solve(data)
    assert trace["summary"]["type"] == kind
    assert charts(trace) == drawn
    assert [s["kind"] for s in trace["steps"]][:3] == ["tg.type", "tg.table", "tg.choice"]


def test_a_raw_series_and_its_table_agree():
    assert solve(RAW)["summary"] == solve(COUNTS)["summary"]


def test_densities_only_for_unequal_classes_and_angles_only_for_words():
    assert solve(CLASSES)["summary"]["densities"] == ["4", "9", "7/4"]
    assert solve(EQUAL)["summary"]["densities"] is None
    summary = solve(WORDS)["summary"]
    assert summary["angles"] == ["180", "120", "60"]
    assert summary["cumulated"] is None and summary["densities"] is None


@given(st.lists(st.integers(1, 40), min_size=2, max_size=10))
@settings(max_examples=20, deadline=None)
def test_frequencies_add_up(counts):
    data = {"mode": "effectifs", "effectifs": [[str(i), str(c)] for i, c in enumerate(counts)]}
    summary = page.solve(data, {})["summary"]
    assert sum(Rational(f) for f in summary["frequencies"]) == 100
    assert Rational(summary["cumulated"][-1]) == 100


@pytest.mark.parametrize("data", [RAW, CLASSES, EQUAL, WORDS])
def test_questions(data):
    questions = solve(data)["questions"]
    assert 3 <= len(questions) <= 4
    assert questions[-1]["id"] == "chart"


def test_practice():
    assert page.check("tg.frequency", {"value": "45"}, CLASSES)["verdict"] == "correct"
    assert page.check("tg.frequency", {"value": "0,45"}, CLASSES)["noteKey"] == "tg.check.frequency.proportion"
    assert page.check("tg.cumulated", {"value": "65"}, CLASSES)["verdict"] == "correct"
    assert page.check("tg.density", {"value": "1,75"}, CLASSES)["verdict"] == "correct"
    assert page.check("tg.density", {"value": "0,0175"}, CLASSES)["verdict"] == "valid-alternative"
    assert page.check("tg.density", {"value": "35"}, CLASSES)["noteKey"] == "tg.check.density.frequency"
    assert page.check("tg.angle", {"value": "120"}, WORDS)["verdict"] == "correct"
    assert page.check("tg.chart", {"choice": "pie"}, WORDS)["verdict"] == "correct"
    assert page.check("tg.chart", {"choice": "histogram"}, RAW)["verdict"] == "incorrect"
    with pytest.raises(InvalidInput):
        page.check("tg.chart", {}, RAW)


def test_a_bad_entry_is_named():
    with pytest.raises(InvalidInput) as error:
        page.solve({"mode": "qualitative", "qualitative": [["a", "2"], ["a", "3"]]}, {})
    assert error.value.field == "qualitative.1.0"


@pytest.mark.parametrize("level", [1, 2, 3])
@pytest.mark.parametrize("seed", [10, 11])
def test_generated_exercises_solve(level, seed):
    exercise = page.generate(level, seed)
    assert exercise == page.generate(level, seed)
    solve(exercise)
