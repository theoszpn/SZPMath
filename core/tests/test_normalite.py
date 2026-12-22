"""Normalité (Jarque-Bera): the statistic from the moments, the closed-form p-value and the decision."""

import math

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import N, Rational

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.methods import serie as series
from szpmath_core.solvers.stat_inferentielle import normalite as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
# Original data: bell-shaped measures, a very skewed series of delays, a constant series.
BELL = {"mode": "effectifs", "alpha": "0,05", "effectifs": [["10", "4"], ["11", "9"], ["12", "16"], ["13", "22"], ["14", "17"], ["15", "8"], ["16", "4"]]}
SKEWED = {"mode": "brute", "alpha": "0,05", "brute": [[v] for v in ["1", "1", "2", "2", "2", "3", "3", "3", "4", "4", "5", "5", "6", "8", "11", "15", "22", "31", "1", "2", "3", "2", "4", "3", "5", "2", "1", "3", "7", "40"]]}
CLASSES = {"mode": "classes", "alpha": "0,01", "classes": [["40", "50", "6"], ["50", "60", "14"], ["60", "70", "26"], ["70", "80", "13"], ["80", "90", "5"]]}
CONSTANT = {"mode": "effectifs", "alpha": "0,05", "effectifs": [["7", "4"]]}


def solve(data):
    trace = page.solve(data, OPTIONS)
    assert_valid_trace(trace)
    return trace


def floats(values):
    n = len(values)
    mean = sum(values) / n
    m2, m3, m4 = (sum((v - mean) ** k for v in values) / n for k in (2, 3, 4))
    s, k = m3 / m2**1.5, m4 / m2**2
    return n / 6 * (s * s + (k - 3) ** 2 / 4), s, k


def test_the_statistic_matches_a_float_computation():
    serie = series.parse_serie(SKEWED)
    jb, s, k = floats([float(v) for v in serie.expanded()])
    assert float(N(page.statistic(serie), 20)) == pytest.approx(jb, rel=1e-12)
    assert [float(N(c, 20)) for c in page.coefficients(serie)] == pytest.approx([s, k], rel=1e-12)


def test_decisions_and_the_closed_form_p_value():
    assert solve(BELL)["summary"]["reject"] is False
    skewed = solve(SKEWED)
    assert skewed["summary"]["reject"] is True
    serie = series.parse_serie(SKEWED)
    jb = page.statistic(serie)
    p = page.LAW.p_value(jb, "gt")
    assert float(N(p, 20)) == pytest.approx(math.exp(-float(N(jb, 20)) / 2), abs=1e-9)
    assert solve(CLASSES)["summary"]["reject"] is False


def test_the_steps_and_checkpoints():
    trace = solve(BELL)
    kinds = [s["kind"] for s in trace["steps"] if s["parentId"] is None]
    assert kinds == ["no.hypotheses", "no.mean", "no.moments", "no.shape", "no.statistic", "ts.risk", "ts.critical", "ts.pvalue"]
    assert [q["id"] for q in trace["questions"]] == ["skewness", "kurtosis", "jb", "decision"]


def test_a_small_sample_is_warned_about():
    trace = solve({"mode": "brute", "alpha": "0,05", "brute": [["1"], ["2"], ["4"], ["8"], ["9"]]})
    assert "no.condition.small.conclusion" in str(trace["conclusion"])


def test_a_constant_series_is_explained():
    trace = solve(CONSTANT)
    assert trace["summary"]["constant"] is True and trace["questions"] == []


@pytest.mark.parametrize("alpha", ["0", "0,7", "abc", ""])
def test_a_bad_risk_is_refused(alpha):
    with pytest.raises(InvalidInput):
        page.solve({**BELL, "alpha": alpha}, OPTIONS)


def test_a_bad_cell_is_named():
    with pytest.raises(InvalidInput) as error:
        page.solve({"mode": "brute", "alpha": "0,05", "brute": [["1"], ["x"], ["3"]]}, OPTIONS)
    assert error.value.field == "brute.1.0"


def check(kind, answer, data=SKEWED):
    return api.check("normalite", kind, answer, data)["verdict"]


def test_check_accepts_the_reference_and_names_the_traps():
    serie = series.parse_serie(SKEWED)
    s, k = page.coefficients(serie)
    jb = page.statistic(serie)
    fr = lambda x: str(round(float(N(x, 20)), 2)).replace(".", ",")
    assert check("no.skewness", {"value": fr(s)}) == "correct"
    assert check("no.skewness", {"value": fr(-s)}) == "incorrect"
    assert check("no.kurtosis", {"value": fr(k)}) == "correct"
    wrong = api.check("normalite", "no.kurtosis", {"value": fr(k - 3)}, SKEWED)
    assert wrong["verdict"] == "incorrect" and wrong["noteKey"] == "no.check.kurtosis.excess"
    assert check("no.jb", {"value": fr(jb)}) == "correct"
    assert check("ts.decision", {"choice": "reject"}) == "correct"
    assert check("ts.decision", {"choice": "keep"}) == "incorrect"
    assert check("ts.pvalue", {"value": fr(page.LAW.p_value(jb, "gt"))[:6]}) in ("correct", "valid-alternative", "incorrect")
    with pytest.raises(InvalidInput):
        check("no.jb", {"value": "abc"})


def test_generate_is_reproducible_and_solvable():
    for level in (1, 2, 3):
        a, b = page.generate(level, 5), page.generate(level, 5)
        assert a == b
        assert page.generate(level, 6) != a
        trace = solve(a)
        assert trace["questions"] or trace["summary"]["constant"]


@settings(max_examples=30, deadline=None)
@given(st.lists(st.integers(-50, 50), min_size=3, max_size=25, unique=True))
def test_hypothesis_matches_floats(values):
    data = {"mode": "brute", "alpha": "0,05", "brute": [[str(v)] for v in values]}
    jb, _, _ = floats([float(v) for v in values])
    trace = solve(data)
    assert float(N(Rational(trace["summary"]["statistic"]), 20)) == pytest.approx(jb, rel=1e-9)
