"""The moyenne-echantillon page: valid traces, exact values against SymPy, the n > 30 warning, practice checks, generator."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import N, Rational, erf, sqrt, sympify
from sympy.stats import Normal, cdf

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.probabilites import moyenne_echantillon as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}


def make(m="5", s="0,25", n="100", op="le", a="5,01", b="", kind="sigma"):
    return {"m": m, "kind": kind, "s": s, "n": n, "event": {"op": op, "a": a, "b": b}}


def solve(**kwargs):
    trace = page.solve(make(**kwargs), OPTIONS)
    assert_valid_trace(trace)
    return trace


def test_the_sample_mean_law_and_a_probability():
    trace = solve()
    kinds = [s["kind"] for s in trace["steps"]]
    assert kinds == ["me.condition", "me.law", "me.reduce", "me.phi", "me.event", "me.lgn"]
    assert sympify(trace["summary"]["se"]) == Rational(1, 40)
    assert abs(float(N(sympify(trace["summary"]["event"]))) - 0.6554) < 1e-4
    assert [q["id"] for q in trace["questions"]] == ["se", "z", "probability"]
    assert "me.condition.warning" not in str(trace["steps"])


def test_a_variance_is_read_as_a_variance():
    trace = solve(m="35", s="81", n="36", kind="var", op="between", a="32", b="38")
    assert next(s["kind"] for s in trace["steps"]) == "me.sigma"
    assert sympify(trace["summary"]["se"]) == Rational(3, 2)
    # P(32 <= X <= 38) with z = -2 and 2: 0.9545
    assert abs(float(N(sympify(trace["summary"]["event"]))) - 0.9545) < 1e-4


def test_a_small_sample_is_warned_not_refused():
    trace = solve(n="16", s="10", m="80", op="ge", a="83")
    assert "me.condition.warning" in str(trace["steps"]) and "me.conclusion.small" in str(trace["conclusion"])
    assert sympify(trace["summary"]["se"]) == Rational(5, 2)
    assert trace["summary"]["large"] is False


def test_a_negative_z_uses_the_symmetry_and_the_table_reading_is_noted():
    trace = solve(m="60", s="3", n="50", op="le", a="59")
    assert "me.phi.negative" in str(trace["steps"])
    assert "me.table.note" in str(trace["steps"])  # z = -2.357...: not a two-decimal number


def test_a_single_value_has_probability_zero():
    trace = solve(op="eq", a="5")
    assert sympify(trace["summary"]["event"]) == 0
    assert [q["id"] for q in trace["questions"]] == ["se", "probability"]


def test_without_an_event_the_page_shows_the_law_and_the_illustration():
    trace = page.solve({**make(), "event": {"op": "le", "a": "", "b": ""}}, OPTIONS)
    assert_valid_trace(trace)
    assert [s["kind"] for s in trace["steps"]] == ["me.condition", "me.law", "me.lgn"]
    lgn = trace["steps"][-1]
    assert any(block.get("type") == "table" for block in lgn["blocks"]) and any(block.get("type") == "plot" for block in lgn["blocks"])


@given(st.integers(31, 500), st.integers(1, 20), st.integers(-30, 30))
@settings(max_examples=25, deadline=None)
def test_agrees_with_sympy_stats(n, sigma, shift):
    m = 50
    c = m + Rational(shift, 10)
    trace = page.solve(make(m=str(m), s=str(sigma), n=str(n), op="le", a=str(float(c)).replace(".", ",")), OPTIONS)
    assert_valid_trace(trace)
    reference = cdf(Normal("X", m, sigma / sqrt(n)))(c)
    assert abs(float(N(sympify(trace["summary"]["event"]))) - float(N(reference))) < 1e-9


@pytest.mark.parametrize(
    ("raw", "field"),
    [({"m": "x"}, "m"), ({"s": "0"}, "s"), ({"s": "-2"}, "s"), ({"n": "1"}, "n"), ({"n": "10,5"}, "n"), ({"kind": "other"}, "kind"), ({"event": {"op": "between", "a": "6", "b": "5"}}, "event.b")],
)
def test_input_errors_name_the_field(raw, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**make(), **raw}, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_answer_and_names_the_traps():
    context = make(m="5", s="0,25", n="100", op="le", a="5,01")
    assert api.check("moyenne-echantillon", "me.se", {"value": "0,025"}, context)["verdict"] == "correct"
    assert api.check("moyenne-echantillon", "me.se", {"value": "0,25"}, context)["noteKey"] == "me.check.se.sigma"
    assert api.check("moyenne-echantillon", "me.z", {"value": "0,4"}, context)["verdict"] == "correct"
    assert api.check("moyenne-echantillon", "me.z", {"value": "0,04"}, context)["noteKey"] == "me.check.z.population"
    assert api.check("moyenne-echantillon", "me.probability", {"value": "0,6554"}, context)["verdict"] == "correct"
    assert api.check("moyenne-echantillon", "me.probability", {"value": "0,3446"}, context)["noteKey"] == "me.check.probability.complement"
    assert api.check("moyenne-echantillon", "me.probability", {"value": "0,2"}, context)["verdict"] == "incorrect"
    variance = make(s="0,0625", kind="var")
    assert api.check("moyenne-echantillon", "me.se", {"value": "0,0625"}, variance)["verdict"] == "incorrect"
    table = make(m="60", s="3", n="50", op="le", a="59")
    tabled = float(N((1 + erf(Rational(-236, 100) / sqrt(2))) / 2))
    result = api.check("moyenne-echantillon", "me.probability", {"value": f"{tabled:.4f}".replace(".", ",")}, table)
    assert result["verdict"] in ("correct", "valid-alternative")
    with pytest.raises(InvalidInput):
        api.check("moyenne-echantillon", "me.se", {"value": "abc"}, context)


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    first = api.generate("moyenne-echantillon", level, 5)
    assert first == api.generate("moyenne-echantillon", level, 5)
    assert any(first != api.generate("moyenne-echantillon", level, seed) for seed in range(6, 12))
    for seed in range(12):
        trace = page.solve(api.generate("moyenne-echantillon", level, seed), OPTIONS)
        assert_valid_trace(trace)
        assert trace["summary"]["large"] and trace["questions"]
