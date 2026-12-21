"""The variable-discrete page and the shared probability helpers: valid traces, exact values, practice checks, generator."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, binomial, exp, factorial, simplify, sqrt, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.methods import probabilites as pb
from szpmath_core.solvers.probabilites import variable_discrete as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
NO_EVENT = {"op": "eq", "a": "", "b": ""}
# Original data: a prize wheel.
WHEEL = [["-1", "3/10"], ["0", "1/5"], ["2", "1/4"], ["5", "1/4"]]
HOLE = [["0", "0,2"], ["1", ""], ["2", "0,5"]]


def solve(data, event=None):
    trace = page.solve({"data": data, "event": event or NO_EVENT}, OPTIONS)
    assert_valid_trace(trace)
    return trace


def test_moments_are_exact():
    summary = solve(WHEEL)["summary"]
    xs = [Rational(-1), Rational(0), Rational(2), Rational(5)]
    ps = [Rational(3, 10), Rational(1, 5), Rational(1, 4), Rational(1, 4)]
    mean = sum(x * p for x, p in zip(xs, ps))
    second = sum(x**2 * p for x, p in zip(xs, ps))
    assert sympify(summary["mean"]) == mean == Rational(29, 20)
    assert sympify(summary["variance"]) == second - mean**2
    assert simplify(sympify(summary["std"]) - sqrt(second - mean**2)) == 0


def test_a_missing_probability_is_deduced():
    trace = solve(HOLE)
    assert trace["summary"]["isLaw"] is True
    assert sympify(trace["summary"]["mean"]) == Rational(13, 10)
    assert trace["questions"][0]["id"] == "missing"
    assert trace["steps"][0]["values"]  # the deduced probability is produced by the law step


def test_events_use_the_right_values_and_mark_the_chart():
    for op, a, expected in [("le", "2", Rational(3, 4)), ("lt", "2", Rational(1, 2)), ("ge", "2", Rational(1, 2)), ("gt", "2", Rational(1, 4)), ("eq", "0", Rational(1, 5))]:
        trace = solve(WHEEL, {"op": op, "a": a, "b": ""})
        assert sympify(trace["summary"]["event"]) == expected
    trace = solve(WHEEL, {"op": "between", "a": "0", "b": "2"})
    assert sympify(trace["summary"]["event"]) == Rational(9, 20)
    charts = [b for step in trace["steps"] for b in step["blocks"] if b["type"] == "chart"]
    assert charts[-1]["marked"] == [0.0, 2.0]
    assert solve(WHEEL, {"op": "eq", "a": "3", "b": ""})["summary"]["event"] == "0"


def test_a_table_that_is_not_a_law_is_a_result_not_an_error():
    trace = solve([["1", "0,4"], ["2", "0,4"], ["3", "0,4"]])
    assert trace["summary"]["isLaw"] is False and trace["questions"] == []
    assert trace["conclusion"][0]["tone"] == "rejected"
    too_much = solve([["1", "0,7"], ["2", ""], ["3", "0,6"]])
    assert too_much["summary"]["isLaw"] is False


@pytest.mark.parametrize(
    ("data", "field"),
    [
        ([["1", "1,5"], ["2", "0"]], "data.0.1"),
        ([["1", "0,5"], ["1", "0,5"]], "data.1.0"),
        ([["1", ""], ["2", ""]], "data.1.1"),
        ([["1", "0,5"], ["", "0,5"]], "data.1.0"),
        ([["1", "0,5"]], "data"),
    ],
)
def test_input_errors_name_the_field(data, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({"data": data, "event": NO_EVENT}, OPTIONS)
    assert error.value.field == field


def test_event_errors():
    with pytest.raises(InvalidInput) as error:
        page.solve({"data": WHEEL, "event": {"op": "between", "a": "3", "b": "1"}}, OPTIONS)
    assert error.value.field == "event.b"


def test_check_accepts_the_answer_and_names_the_traps():
    context = {"data": WHEEL, "event": {"op": "le", "a": "2", "b": ""}}
    assert api.check("variable-discrete", "vd.mean", {"value": "1,45"}, context)["verdict"] == "correct"
    assert api.check("variable-discrete", "vd.mean", {"value": "29/20"}, context)["verdict"] == "correct"
    assert api.check("variable-discrete", "vd.mean", {"value": "1,5"}, context)["noteKey"] == "vd.check.mean.unweighted"
    second = api.check("variable-discrete", "vd.variance", {"value": "7,55"}, context)
    assert second["noteKey"] == "vd.check.variance.second"
    assert api.check("variable-discrete", "vd.event", {"value": "0,75"}, context)["verdict"] == "correct"
    assert api.check("variable-discrete", "vd.event", {"value": "0,25"}, context)["noteKey"] == "vd.check.event.complement"
    assert api.check("variable-discrete", "vd.event", {"value": "0,5"}, context)["noteKey"] == "vd.check.event.boundary"
    assert api.check("variable-discrete", "vd.mean", {"value": "1,46"}, context)["verdict"] == "valid-alternative"
    with pytest.raises(InvalidInput):
        api.check("variable-discrete", "vd.mean", {"value": "abc"}, context)


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    first = api.generate("variable-discrete", level, 5)
    assert first == api.generate("variable-discrete", level, 5)
    assert first != api.generate("variable-discrete", level, 6)
    trace = solve(first["data"], first["event"])
    assert trace["summary"]["isLaw"] is True
    assert (trace["questions"][0]["id"] == "missing") == (level == 3)


# ----- the shared helpers -----


@given(st.integers(1, 12), st.integers(1, 9))
@settings(max_examples=25, deadline=None)
def test_binomial_helpers_sum_to_one_and_have_mean_np(n, tenths):
    p = Rational(tenths, 10)
    ps = [pb.binomial_pmf(n, p, k) for k in range(n + 1)]
    assert sum(ps) == 1
    mean, _, variance, _ = pb.moments_of([sympify(k) for k in range(n + 1)], ps)
    assert (mean, variance) == (n * p, n * p * (1 - p))


def test_other_exact_laws():
    assert pb.poisson_pmf(Rational(3), 2) == exp(-3) * 9 / 2
    assert pb.geometric_pmf(Rational(1, 4), 3) == Rational(9, 64)
    assert pb.normal_cdf(sympify(0)) == Rational(1, 2)
    assert abs(float(pb.normal_cdf(sympify(1)).evalf()) - 0.8413447) < 1e-6
    assert binomial(5, 2) == factorial(5) / (factorial(2) * factorial(3))
