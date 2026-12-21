"""The khi2-student-fisher page and the special functions: valid traces, values against independent references, practice checks, generator."""

import mpmath
import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Integer, N, Rational
from sympy.stats import ChiSquared, StudentT, cdf

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.methods.quantiles import FisherCdf, FisherQuantile, Khi2Cdf, Khi2Quantile, StudentCdf, StudentPValue, StudentQuantile
from szpmath_core.solvers.probabilites import khi2_student_fisher as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}


def make(law="khi2", query="cdf", k="", d1="", d2="", x="", alpha="", n=""):
    return {"law": law, "k": k, "d1": d1, "d2": d2, "query": query, "x": x, "alpha": alpha, "n": n}


def solve(**kwargs):
    trace = page.solve(make(**kwargs), OPTIONS)
    assert_valid_trace(trace)
    return trace


def number(trace, key):
    return float(trace["summary"][key])


def test_known_values_of_the_three_laws():
    assert number(solve(law="khi2", k="1", x="3,841"), "probability") == pytest.approx(0.95, abs=1e-4)
    assert number(solve(law="student", k="10", x="-2"), "probability") == pytest.approx(0.036694, abs=1e-6)
    assert number(solve(law="fisher", d1="4", d2="10", query="tail", x="3,478"), "probability") == pytest.approx(0.05, abs=1e-4)
    assert number(solve(law="khi2", k="5", query="quantile", alpha="0,05"), "quantile") == pytest.approx(11.0705, abs=1e-4)
    assert number(solve(law="student", k="12", query="quantile", alpha="0,025"), "quantile") == pytest.approx(2.1788, abs=1e-4)
    assert number(solve(law="fisher", d1="4", d2="10", query="quantile", alpha="0,05"), "quantile") == pytest.approx(3.4780, abs=1e-4)


def test_the_student_reading_rule_and_the_trace_shape():
    low = solve(law="student", k="8", query="quantile", alpha="0,9")  # P(T <= q) = 0,1: q < 0
    assert number(low, "quantile") < 0
    assert "ksf.quantile.negative" in str(low["steps"])
    median = solve(law="student", k="8", query="quantile", alpha="0,5")
    assert number(median, "quantile") == 0
    prob = solve(law="student", k="12", query="tail", x="2,1", n="13")
    assert [s["kind"] for s in prob["steps"]] == ["ksf.definition", "ksf.probability"]
    assert [q["id"] for q in prob["questions"]] == ["df", "probability"]
    assert "ksf.student.twosided" in str(prob["steps"])
    fisher = solve(law="fisher", d1="3", d2="7", x="2")
    assert "ksf.fisher.order" in str(fisher["steps"]) and [q["id"] for q in fisher["questions"]] == ["probability"]


@given(st.integers(1, 40), st.integers(1, 400))
@settings(max_examples=25, deadline=None)
def test_khi2_and_student_agree_with_sympy_stats(k, hundredths):
    x = Rational(hundredths, 10)
    assert float(N(Khi2Cdf(x, Integer(k)))) == pytest.approx(float(N(cdf(ChiSquared("x", k))(x))), abs=1e-9)
    t = x - 20
    assert float(N(StudentCdf(t, Integer(k)))) == pytest.approx(float(N(cdf(StudentT("t", k))(t))), abs=1e-9)


@given(st.integers(1, 30), st.integers(1, 30), st.integers(1, 300))
@settings(max_examples=25, deadline=None)
def test_fisher_agrees_with_the_beta_function_and_quantiles_invert_the_cdfs(d1, d2, tenth):
    x = Rational(tenth, 10)
    ratio = d1 * mpmath.mpf(tenth) / 10 / (d1 * mpmath.mpf(tenth) / 10 + d2)
    expected = mpmath.betainc(d1 / 2, d2 / 2, 0, ratio, regularized=True)
    assert float(N(FisherCdf(x, Integer(d1), Integer(d2)))) == pytest.approx(float(expected), abs=1e-9)
    p = Rational(9, 10)
    assert float(N(FisherCdf(FisherQuantile(p, Integer(d1), Integer(d2)), Integer(d1), Integer(d2)))) == pytest.approx(0.9, abs=1e-8)
    assert float(N(Khi2Cdf(Khi2Quantile(p, Integer(d1)), Integer(d1)))) == pytest.approx(0.9, abs=1e-8)
    assert float(N(StudentCdf(StudentQuantile(p, Integer(d2)), Integer(d2)))) == pytest.approx(0.9, abs=1e-8)


def test_the_two_sided_p_value_is_twice_the_tail():
    t = Rational(5, 2)
    assert float(N(StudentPValue(t**2, Integer(9)))) == pytest.approx(2 * (1 - float(N(StudentCdf(t, Integer(9))))), abs=1e-9)


@pytest.mark.parametrize(
    ("raw", "field"),
    [({"law": "autre"}, "law"), ({"k": "0"}, "k"), ({"k": "2,5"}, "k"), ({"k": "300"}, "k"), ({"query": "autre"}, "query"), ({"x": "-1"}, "x"), ({"query": "quantile", "alpha": "1"}, "alpha"),
     ({"x": "abc"}, "x")],
)
def test_input_errors_name_the_field(raw, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**make(k="5", x="2"), **raw}, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_answer_and_names_the_traps():
    context = make(law="student", k="12", query="tail", x="2,1", n="13")
    right = f"{number(solve(law='student', k='12', query='tail', x='2,1'), 'probability'):.4f}".replace(".", ",")
    assert api.check("khi2-student-fisher", "ksf.probability", {"value": right}, context)["verdict"] == "correct"
    wrong = api.check("khi2-student-fisher", "ksf.probability", {"value": f"{1 - float(right.replace(',', '.')):.4f}".replace(".", ",")}, context)
    assert wrong["noteKey"] == "ksf.check.probability.complement"
    assert api.check("khi2-student-fisher", "ksf.df", {"value": "12"}, context)["verdict"] == "correct"
    assert api.check("khi2-student-fisher", "ksf.df", {"value": "13"}, context)["noteKey"] == "ksf.check.df.n"
    quantile = make(law="khi2", k="5", query="quantile", alpha="0,05")
    assert api.check("khi2-student-fisher", "ksf.quantile", {"value": "11,07"}, quantile)["verdict"] in ("correct", "valid-alternative")
    assert api.check("khi2-student-fisher", "ksf.quantile", {"value": "1,15"}, quantile)["noteKey"] == "ksf.check.quantile.side"
    assert api.check("khi2-student-fisher", "ksf.quantile", {"value": "20"}, quantile)["verdict"] == "incorrect"
    two_sided = make(law="student", k="12", query="quantile", alpha="0,05")
    assert api.check("khi2-student-fisher", "ksf.quantile", {"value": "1,78"}, two_sided)["verdict"] in ("correct", "valid-alternative")
    assert api.check("khi2-student-fisher", "ksf.quantile", {"value": "2,18"}, two_sided)["noteKey"] == "ksf.check.quantile.twosided"
    with pytest.raises(InvalidInput):
        api.check("khi2-student-fisher", "ksf.quantile", {"value": "abc"}, quantile)


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    first = api.generate("khi2-student-fisher", level, 5)
    assert first == api.generate("khi2-student-fisher", level, 5)
    assert any(first != api.generate("khi2-student-fisher", level, seed) for seed in range(6, 12))
    for seed in range(15):
        trace = page.solve(api.generate("khi2-student-fisher", level, seed), OPTIONS)
        assert_valid_trace(trace)
        assert trace["questions"]
