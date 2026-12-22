"""The lois-continues page and the normal helpers: valid traces, exact values against SymPy, quantiles, practice checks, generator."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import N, Rational, exp, integrate, log, simplify, symbols, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.methods import probabilites as pb
from szpmath_core.methods.quantiles import NormalQuantile
from szpmath_core.solvers.probabilites import lois_continues as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}


def make(law, mode="event", op="le", a="", b="", p="", **params):
    base = {"law": law, "a": "", "b": "", "lam": "", "m": "", "var": "", "p": p, "mode": mode, "situation": "", "event": {"op": op, "a": str(a), "b": str(b)}}
    return {**base, **params}


def solve(**kwargs):
    trace = page.solve(make(**kwargs), OPTIONS)
    assert_valid_trace(trace)
    return trace


def event(trace):
    return sympify(trace["summary"]["event"])


def test_uniform_probabilities_and_moments():
    trace = page.solve({**make("uniforme", op="between", a=3, b=8), "a": "0", "b": "12"}, OPTIONS)
    assert_valid_trace(trace)
    assert sympify(trace["summary"]["event"]) == Rational(5, 12)
    assert sympify(trace["summary"]["mean"]) == 6 and sympify(trace["summary"]["variance"]) == 12


def test_exponential_matches_the_integral():
    t = symbols("t", positive=True)
    trace = page.solve({**make("exponentielle", op="ge", a=6), "lam": "1/4"}, OPTIONS)
    assert_valid_trace(trace)
    assert simplify(sympify(trace["summary"]["event"]) - integrate(Rational(1, 4) * exp(-t / 4), (t, 6, float("inf")))) == 0
    assert sympify(trace["summary"]["mean"]) == 4 and sympify(trace["summary"]["variance"]) == 16
    assert "lc.exp.memoryless" in str(trace["steps"])


def test_the_normal_law_reads_sigma_from_the_variance():
    trace = page.solve({**make("normale", op="between", a=160, b=190), "m": "175", "var": "225"}, OPTIONS)
    assert_valid_trace(trace)
    kinds = [s["kind"] for s in trace["steps"]]
    assert kinds[:2] == ["lc.law", "lc.sigma"] and "lc.reduce" in kinds and "lc.phi" in kinds
    assert next(v for v in trace["values"].values() if v["role"] == "std")["latex"] == "15"
    expected = pb.normal_cdf(Rational(1)) - pb.normal_cdf(Rational(-1))
    assert simplify(event(trace) - expected) == 0
    assert abs(float(N(event(trace))) - 0.6827) < 1e-4
    assert "lc.rule.1" in str(trace["steps"])


def test_a_negative_z_goes_through_the_symmetry_and_the_table_reading_is_noted():
    trace = page.solve({**make("normale", op="le", a=52), "m": "60", "var": "64"}, OPTIONS)
    assert_valid_trace(trace)
    assert abs(float(N(event(trace))) - 0.1587) < 1e-4
    assert "lc.phi.negative" in str(trace["steps"])
    third = page.solve({**make("normale", op="ge", a=62), "m": "60", "var": "9"}, OPTIONS)  # z = 2/3: not a two-decimal number
    assert_valid_trace(third)
    assert "lc.table.note" in str(third["steps"])


def test_the_normal_quantile():
    assert abs(float(NormalQuantile(Rational(975, 1000)).evalf()) - 1.959964) < 1e-5
    assert abs(float(NormalQuantile(Rational(1, 2)).evalf())) < 1e-12
    assert simplify(N(pb.normal_cdf(NormalQuantile(Rational(9, 10)))) - 0.9) < 1e-9
    assert float(NormalQuantile(Rational(1, 10)).evalf()) < 0


@given(st.integers(1, 99))
@settings(max_examples=20, deadline=None)
def test_the_inverse_reading_inverts_the_distribution_function(percent):
    p = Rational(percent, 100)
    trace = page.solve({**make("normale", mode="inverse", op="le", p=str(float(p)).replace(".", ",")), "m": "100", "var": "100"}, OPTIONS)
    assert_valid_trace(trace)
    x = float(trace["summary"]["quantile"])
    assert abs(float(N(pb.normal_cdf((Rational(str(x)) - 100) / 10))) - float(p)) < 1e-9
    assert trace["questions"][-1]["id"] == "quantile"


def test_inverse_for_the_other_laws():
    uniform = page.solve({**make("uniforme", mode="inverse", op="le", p="0,25"), "a": "2", "b": "10"}, OPTIONS)
    assert_valid_trace(uniform)
    assert sympify(uniform["summary"]["quantile"]) == 4
    expo = page.solve({**make("exponentielle", mode="inverse", op="ge", p="0,25"), "lam": "1/2"}, OPTIONS)
    assert_valid_trace(expo)
    assert abs(float(expo["summary"]["quantile"]) - float(-log(Rational(1, 4)) / Rational(1, 2))) < 1e-9


def test_a_single_point_has_probability_zero():
    trace = page.solve({**make("normale", op="eq", a=3), "m": "0", "var": "1"}, OPTIONS)
    assert_valid_trace(trace)
    assert sympify(trace["summary"]["event"]) == 0


@pytest.mark.parametrize(
    ("raw", "field"),
    [({"law": "uniforme", "a": "5", "b": "5"}, "b"), ({"law": "exponentielle", "lam": "-1"}, "lam"), ({"law": "normale", "m": "0", "var": "0"}, "var"),
     ({"law": "normale", "m": "0", "var": "x"}, "var"), ({"law": "normale", "m": "0", "var": "1", "mode": "inverse", "p": "1"}, "p")],
)
def test_input_errors_name_the_field(raw, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**make("normale", a=1), **raw}, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_answer_the_table_reading_and_names_the_traps():
    context = {**make("normale", op="ge", a=62), "m": "60", "var": "9"}
    exact = float(N(1 - pb.normal_cdf(Rational(2, 3))))
    right = f"{exact:.4f}".replace(".", ",")
    assert api.check("lois-continues", "lc.probability", {"value": right}, context)["verdict"] == "correct"
    table = float(N(1 - pb.normal_cdf(Rational(67, 100))))
    result = api.check("lois-continues", "lc.probability", {"value": f"{table:.4f}".replace(".", ",") }, context)
    assert result["verdict"] in ("valid-alternative", "correct")
    assert api.check("lois-continues", "lc.probability", {"value": f"{1 - exact:.4f}".replace(".", ",")}, context)["noteKey"] == "lc.check.probability.complement"
    assert api.check("lois-continues", "lc.sigma", {"value": "3"}, context)["verdict"] == "correct"
    assert api.check("lois-continues", "lc.sigma", {"value": "9"}, context)["noteKey"] == "lc.check.sigma.variance"
    assert api.check("lois-continues", "lc.z", {"value": "0,67"}, context)["verdict"] in ("correct", "valid-alternative")
    assert api.check("lois-continues", "lc.z", {"value": "2"}, context)["verdict"] == "incorrect"
    inverse = {**make("normale", mode="inverse", op="le", p="0,9"), "m": "100", "var": "100"}
    assert api.check("lois-continues", "lc.quantile", {"value": "112,82"}, inverse)["verdict"] in ("correct", "valid-alternative")
    assert api.check("lois-continues", "lc.quantile", {"value": "112,8"}, inverse)["verdict"] in ("correct", "valid-alternative")
    assert api.check("lois-continues", "lc.quantile", {"value": "20"}, inverse)["verdict"] == "incorrect"
    uniform = {**make("uniforme", op="le", a=3), "a": "0", "b": "12"}
    assert api.check("lois-continues", "lc.mean", {"value": "6"}, uniform)["verdict"] == "correct"
    with pytest.raises(InvalidInput):
        api.check("lois-continues", "lc.mean", {"value": "abc"}, uniform)


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    first = api.generate("lois-continues", level, 5)
    assert first == api.generate("lois-continues", level, 5)
    assert any(first != api.generate("lois-continues", level, seed) for seed in range(6, 12))
    for seed in range(12):
        trace = page.solve(api.generate("lois-continues", level, seed), OPTIONS)
        assert_valid_trace(trace)
        assert trace["questions"]


def test_statement_and_conclusion_answer_the_question():
    trace = solve(law="normale", m="175", var="225", op="between", a=160, b=190)
    assert [block["type"] for block in trace["intro"]] == ["math"]
    assert [block["text"]["key"] for block in trace["conclusion"]] == ["lc.conclusion.event", "lc.conclusion"]
    inverse = solve(law="normale", mode="inverse", m="100", var="100", op="le", p="0,9")
    assert inverse["conclusion"][0]["text"]["key"] == "lc.conclusion.quantile"
