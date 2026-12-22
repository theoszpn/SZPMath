"""The lois-discretes page: valid traces, exact probabilities against SymPy, practice checks, generator."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, binomial, exp, factorial, simplify, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.probabilites import lois_discretes as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}


def make(law, n="", p="", lam="", op="eq", a="", b="", situation=""):
    return {"law": law, "n": str(n), "p": p, "lam": lam, "event": {"op": op, "a": str(a), "b": str(b)}, "situation": situation}


def solve(**kwargs):
    trace = page.solve(make(**kwargs), OPTIONS)
    assert_valid_trace(trace)
    return trace


def value(trace):
    return sympify(trace["summary"]["event"])


def test_binomial_probabilities_are_exact():
    p = Rational(3, 10)
    assert value(solve(law="binomiale", n=8, p="0,3", op="eq", a=2)) == binomial(8, 2) * p**2 * (1 - p) ** 6
    at_most = sum(binomial(8, k) * p**k * (1 - p) ** (8 - k) for k in range(3))
    assert value(solve(law="binomiale", n=8, p="0,3", op="le", a=2)) == at_most
    assert value(solve(law="binomiale", n=8, p="0,3", op="ge", a=3)) == 1 - at_most
    assert value(solve(law="binomiale", n=8, p="0,3", op="between", a=2, b=4)) == sum(binomial(8, k) * p**k * (1 - p) ** (8 - k) for k in range(2, 5))
    trace = solve(law="binomiale", n=8, p="0,3", op="ge", a=3)
    assert "ld.event" in [s["kind"] for s in trace["steps"]]
    assert trace["summary"]["mean"] == "12/5" and sympify(trace["summary"]["variance"]) == Rational(84, 50)


def test_poisson_uses_the_complement_for_upper_tails():
    lam = Rational(5, 2)
    below = sum(exp(-lam) * lam**k / factorial(k) for k in range(3))
    assert simplify(value(solve(law="poisson", lam="2,5", op="ge", a=3)) - (1 - below)) == 0
    assert simplify(value(solve(law="poisson", lam="2,5", op="le", a=2)) - below) == 0
    trace = solve(law="poisson", lam="2,5", op="ge", a=3)
    steps = {s["kind"]: s for s in trace["steps"]}
    assert len([v for v in steps["ld.pmf"]["values"]]) == 3  # k = 0, 1, 2 are computed
    assert trace["summary"]["mean"] == trace["summary"]["variance"] == "5/2"
    assert value(solve(law="poisson", lam="2", op="ge", a=0)) == 1


def test_bernoulli_and_geometric():
    assert value(solve(law="bernoulli", p="0,4", op="eq", a=1)) == Rational(2, 5)
    assert value(solve(law="bernoulli", p="0,4", op="le", a=0)) == Rational(3, 5)
    assert value(solve(law="geometrique", p="1/4", op="between", a=2, b=3)) == Rational(3, 16) + Rational(9, 64)
    assert value(solve(law="geometrique", p="1/4", op="ge", a=3)) == Rational(9, 16)
    assert value(solve(law="geometrique", p="1/4", op="eq", a=0)) == 0
    geometric = solve(law="geometrique", p="1/4", op="eq", a=2)
    assert "hors-programme" in str(geometric["steps"]) and geometric["summary"]["mean"] == "4"


def test_a_check_with_the_table_is_folded_and_agrees():
    trace = solve(law="binomiale", n=6, p="0,3", op="le", a=2)
    kinds = [s["kind"] for s in trace["steps"]]
    assert "ld.check" in kinds and "pb.variance" in kinds
    check = next(s for s in trace["steps"] if s["kind"] == "ld.check")
    assert check["collapsed"] is True and check["children"]
    assert "ld.check.agree" in str(check)
    assert "ld.check" not in [s["kind"] for s in solve(law="binomiale", n=20, p="0,3", op="le", a=2)["steps"]]
    assert "ld.check" not in [s["kind"] for s in solve(law="poisson", lam="2", op="le", a=2)["steps"]]


@given(st.integers(1, 12), st.integers(1, 9), st.integers(0, 12), st.sampled_from(["eq", "le", "lt", "ge", "gt"]))
@settings(max_examples=30, deadline=None)
def test_binomial_agrees_with_the_definition(n, tenths, a, op):
    p = Rational(tenths, 10)
    trace = solve(law="binomiale", n=n, p=str(tenths / 10).replace(".", ","), op=op, a=a)
    ks = [k for k in range(n + 1) if {"eq": k == a, "le": k <= a, "lt": k < a, "ge": k >= a, "gt": k > a}[op]]
    assert value(trace) == sum(binomial(n, k) * p**k * (1 - p) ** (n - k) for k in ks)


@pytest.mark.parametrize(
    ("raw", "field"),
    [(make("binomiale", n="0", p="0,3"), "n"), (make("binomiale", n="61", p="0,3"), "n"), (make("binomiale", n="5", p="1,5"), "p"), (make("poisson", lam="0"), "lam"),
     (make("poisson", lam="31"), "lam"), (make("binomiale", n="5", p="0,3", op="eq", a="2,5"), "event.a"), (make("binomiale", n="5", p="0,3", op="between", a="3", b="1"), "event.b")],
)
def test_input_errors_name_the_field(raw, field):
    with pytest.raises(InvalidInput) as error:
        page.solve(raw, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_answer_and_names_the_traps():
    context = make("binomiale", n=8, p="0,3", op="ge", a=3)
    expected = 1 - sum(binomial(8, k) * Rational(3, 10) ** k * Rational(7, 10) ** (8 - k) for k in range(3))
    right = f"{float(expected):.4f}".replace(".", ",")
    assert api.check("lois-discretes", "ld.event", {"value": right}, context)["verdict"] == "correct"
    complement = f"{float(1 - expected):.4f}".replace(".", ",")
    assert api.check("lois-discretes", "ld.event", {"value": complement}, context)["noteKey"] == "ld.check.event.complement"
    assert api.check("lois-discretes", "ld.mean", {"value": "2,4"}, context)["verdict"] == "correct"
    assert api.check("lois-discretes", "ld.variance", {"value": "1,68"}, context)["verdict"] == "correct"
    assert api.check("lois-discretes", "ld.variance", {"value": "2,4"}, context)["noteKey"] == "ld.check.variance.mean"
    assert api.check("lois-discretes", "ld.model", {"choice": "binomiale"}, context)["verdict"] == "correct"
    assert api.check("lois-discretes", "ld.model", {"choice": "poisson"}, context)["verdict"] == "incorrect"
    with pytest.raises(InvalidInput):
        api.check("lois-discretes", "ld.mean", {"value": "abc"}, context)


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    first = api.generate("lois-discretes", level, 5)
    assert first == api.generate("lois-discretes", level, 5)
    assert any(first != api.generate("lois-discretes", level, seed) for seed in range(6, 12))
    for seed in range(12):
        data = api.generate("lois-discretes", level, seed)
        trace = page.solve(data, OPTIONS)
        assert_valid_trace(trace)
        assert trace["questions"][0]["id"] == "model"
        assert data["situation"] and page.SITUATIONS_BY_ID[data["situation"]] == data["law"]


def test_statement_conclusion_and_notation():
    trace = solve(law="binomiale", n=8, p="0,3", op="ge", a=3)
    assert [block["type"] for block in trace["intro"]] == ["math"]
    assert r"\,;\," in trace["intro"][0]["latex"] and "P(X" in trace["intro"][0]["latex"]
    assert [block["text"]["key"] for block in trace["conclusion"]] == ["ld.conclusion.event", "ld.conclusion"]
    # a worded situation hides the law but keeps the event, and is not a sentence (practice drops sentences)
    worded = solve(law="binomiale", n=8, p="0,3", op="ge", a=3, situation="3")
    assert [block["type"] for block in worded["intro"]] == ["callout", "math"]
    assert "sim" not in worded["intro"][1]["latex"]
