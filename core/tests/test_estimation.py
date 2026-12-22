"""Estimation: point estimates and confidence intervals of the five parameters."""

import mpmath
import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import N, Rational

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.stat_inferentielle import estimation as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
# Original data: parcel weights, satisfied customers, a small sample of durations, a process spread, calls per hour.
MEAN = {"param": "mean", "source": "summary", "beta": "0,95", "n": "81", "xbar": "12,4", "vx": "9"}
PROP = {"param": "proportion", "source": "summary", "beta": "0,95", "n": "250", "xbar": "165/250"}
SMALL = {"param": "mean", "source": "series", "beta": "0,90", "mode": "brute", "brute": [["12,1"], ["11,4"], ["13,0"], ["12,6"], ["11,9"], ["12,8"], ["13,3"], ["11,7"]]}
VAR = {"param": "variance", "source": "summary", "beta": "0,95", "n": "50", "vx": "6,4"}
POIS = {"param": "poisson", "source": "summary", "beta": "0,99", "n": "120", "xbar": "3,2"}
EXPO = {"param": "exponential", "source": "summary", "beta": "0,95", "n": "100", "xbar": "4"}


def solve(data):
    trace = page.solve(data, OPTIONS)
    assert_valid_trace(trace)
    return trace


def interval(data):
    low, high = page.Problem(data).bounds
    return float(N(low, 20)), float(N(high, 20))


def test_the_mean_interval_by_hand():
    low, high = interval(MEAN)
    half = float(mpmath.sqrt(2) * mpmath.erfinv(0.95)) * 3 / 9  # t_0,95 = 1,95996..., se = 3 / 9
    assert (low, high) == pytest.approx((12.4 - half, 12.4 + half), abs=1e-6)
    trace = solve(MEAN)
    assert trace["summary"]["law"] == "normal" and trace["summary"]["estimate"] == str(Rational(62, 5))


def test_each_parameter_follows_its_formula():
    p = Rational(33, 50)
    assert page.Problem(PROP).spread == p * (1 - p)
    assert page.Problem(POIS).spread == Rational(16, 5)
    assert page.Problem(EXPO).estimate == Rational(1, 4) and page.Problem(EXPO).spread == Rational(1, 16)
    assert page.Problem(VAR).spread == 2 * Rational(32, 5) ** 2
    for data in (PROP, POIS, EXPO, VAR):
        solve(data)


def test_a_small_mean_uses_student_and_the_corrected_variance():
    problem = page.Problem(SMALL)
    assert problem.student and problem.law.kind == "student"
    assert problem.spread == problem.vx * 8 / 7
    assert solve(SMALL)["summary"]["law"] == "student"
    wide = float(N(problem.bounds[1] - problem.bounds[0], 20))
    normal = 2 * float(mpmath.sqrt(2) * mpmath.erfinv(0.90)) * float(N(problem.se, 20))
    assert wide > normal  # Student's quantile is larger


def test_the_variance_has_an_exact_alternative():
    trace = solve(VAR)
    children = [s for s in trace["steps"] if s["kind"] == "es.exact"]
    assert children and children[0]["parentId"] is not None
    low, high = page.Problem(VAR).exact_variance_interval()
    assert 0 < float(N(low, 20)) < 6.4 < float(N(high, 20))


@settings(max_examples=25, deadline=None)
@given(st.integers(2, 300), st.integers(1, 60), st.integers(1, 999))
def test_the_interval_is_centred_and_wider_for_a_higher_level(n, xbar, level):
    beta = Rational(level, 1000)
    data = {"param": "poisson", "source": "summary", "beta": str(float(beta)).replace(".", ","), "n": str(n), "xbar": str(xbar)}
    problem = page.Problem(data)
    low, high = problem.bounds
    assert float(N(low + high - 2 * problem.estimate, 20)) == pytest.approx(0, abs=1e-9)
    wider = page.Problem({**data, "beta": "0,9995"})
    assert float(N(wider.bounds[1] - wider.bounds[0], 20)) >= float(N(high - low, 20)) - 1e-9


def test_a_series_of_zeros_and_ones_gives_a_proportion():
    data = {"param": "proportion", "source": "series", "beta": "0,95", "mode": "effectifs", "effectifs": [["0", "30"], ["1", "70"]]}
    assert page.Problem(data).estimate == Rational(7, 10)
    with pytest.raises(InvalidInput):
        page.solve({**data, "effectifs": [["0", "30"], ["2", "70"]]}, OPTIONS)


@pytest.mark.parametrize("change,field", [
    ({"beta": "1"}, "beta"), ({"beta": "0"}, "beta"), ({"n": "1"}, "n"), ({"vx": "0"}, "vx"), ({"xbar": "x"}, "xbar"), ({"param": "median"}, "param"),
])
def test_bad_inputs_name_the_field(change, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**MEAN, **change}, OPTIONS)
    assert error.value.field == field


def test_phat_and_positive_conditions():
    with pytest.raises(InvalidInput):
        page.solve({**PROP, "xbar": "1,2"}, OPTIONS)
    with pytest.raises(InvalidInput):
        page.solve({**POIS, "xbar": "0"}, OPTIONS)


def verdict(kind, answer, data=MEAN):
    return api.check("estimation", kind, answer, data)


def test_check_accepts_the_reference_and_names_the_traps():
    low, high = interval(MEAN)
    fr = lambda x: f"{x:.4f}".replace(".", ",")
    assert verdict("es.estimate", {"value": "12,4"})["verdict"] == "correct"
    assert verdict("es.quantile", {"value": "1,96"})["verdict"] == "correct"
    assert verdict("es.quantile", {"value": "1,6449"})["noteKey"] == "es.check.quantile.beta"
    assert verdict("es.se", {"value": "0,3333"})["verdict"] in ("correct", "valid-alternative")
    assert verdict("es.interval", {"values": {"low": fr(low), "high": fr(high)}})["verdict"] in ("correct", "valid-alternative")
    wrong = verdict("es.interval", {"values": {"low": "0,6533", "high": "0,6533"}})
    assert wrong["verdict"] == "incorrect" and wrong["noteKey"] == "es.check.interval.half"
    assert verdict("es.estimate", {"value": "4"}, EXPO)["noteKey"] == "es.check.estimate.inverse"
    with pytest.raises(InvalidInput):
        verdict("es.se", {"value": "abc"})


def test_generate_is_reproducible_and_solvable():
    for level in (1, 2, 3):
        for seed in range(1, 6):
            a = page.generate(level, seed)
            assert a == page.generate(level, seed)
            assert len(solve(a)["questions"]) == 4
