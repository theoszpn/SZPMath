"""The denombrement page: valid traces, exact counts, impossible choices, practice checks, generator."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import binomial, factorial, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.probabilites import denombrement as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}


def make(task, n, k="", repetition="no", ordered="yes", situation=""):
    return {"task": task, "n": str(n), "k": str(k), "repetition": repetition, "ordered": ordered, "situation": situation}


def solve(**kwargs):
    trace = page.solve(make(**kwargs), OPTIONS)
    assert_valid_trace(trace)
    return trace


def test_the_values_are_exact():
    assert sympify(solve(task="factorielle", n=6)["summary"]["value"]) == 720
    assert sympify(solve(task="factorielle", n=0)["summary"]["value"]) == 1
    assert sympify(solve(task="combinaisons", n=8, k=3)["summary"]["value"]) == 56
    assert sympify(solve(task="arrangements", n=9, k=3)["summary"]["value"]) == 504
    assert sympify(solve(task="arrangements", n=4, k=3, repetition="yes")["summary"]["value"]) == 64
    assert sympify(solve(task="combinaisons", n=4, k=3, repetition="yes")["summary"]["value"]) == 20


@given(st.integers(0, 40), st.integers(0, 40))
@settings(max_examples=30, deadline=None)
def test_agrees_with_sympy(n, k):
    trace = solve(task="combinaisons", n=n, k=k)
    if k > n:
        assert trace["summary"]["defined"] is False and trace["questions"] == []
        assert trace["conclusion"][0]["tone"] == "rejected"
    else:
        assert sympify(trace["summary"]["value"]) == binomial(n, k)
        assert sympify(trace["summary"]["value"]) == factorial(n) / (factorial(k) * factorial(n - k))


def test_the_explanation_shows_the_cancellation_and_the_symmetry():
    trace = solve(task="combinaisons", n=12, k=10)
    kinds = [s["kind"] for s in trace["steps"]]
    assert kinds[:2] == ["dn.combination", "dn.symmetry"] or "dn.symmetry" in kinds
    assert "dn.binomial" in kinds
    assert r"\cancel" in str([v["derivation"] for v in trace["values"].values() if "derivation" in v])
    edge = solve(task="combinaisons", n=5, k=5)
    assert "dn.binomial" not in [s["kind"] for s in edge["steps"]]


def test_a_huge_factorial_is_abbreviated_and_keeps_its_exact_value():
    trace = solve(task="factorielle", n=60)
    value = next(v for v in trace["values"].values() if v["role"] == "result")
    assert "10^" in value["latex"] and value["approx"] and sympify(trace["summary"]["value"]) == factorial(60)


def test_hors_programme_labels():
    for task in ("arrangements", "guide"):
        trace = solve(task=task, n=6, k=2)
        text = str(trace["steps"])
        assert "hors-programme" in text
    assert "hors-programme" not in str(solve(task="combinaisons", n=6, k=2)["steps"])


def test_the_guide_chooses_among_four_formulas():
    for ordered, repetition, kind in [("yes", "no", "arrangement"), ("yes", "yes", "arrangement_rep"), ("no", "no", "combination"), ("no", "yes", "combination_rep")]:
        assert solve(task="guide", n=6, k=3, ordered=ordered, repetition=repetition)["summary"]["kind"] == kind


@pytest.mark.parametrize(("raw", "field"), [({"n": "2,5"}, "n"), ({"n": "-1"}, "n"), ({"n": "61"}, "n"), ({"n": ""}, "n"), ({"n": "5", "k": "x"}, "k")])
def test_input_errors_name_the_field(raw, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**make("combinaisons", 5, 2), **raw}, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_answer_and_names_the_traps():
    context = make("combinaisons", 6, 2)
    assert api.check("denombrement", "dn.value", {"value": "15"}, context)["verdict"] == "correct"
    assert api.check("denombrement", "dn.value", {"value": "30"}, context)["noteKey"] == "dn.check.value.order"
    assert api.check("denombrement", "dn.value", {"value": "720"}, context)["noteKey"] == "dn.check.value.factorial"
    assert api.check("denombrement", "dn.value", {"value": "7"}, context)["noteKey"] == "dn.check.value"
    guide = make("guide", 6, 2, ordered="yes", repetition="no", situation="1")
    assert api.check("denombrement", "dn.formula", {"choice": "arrangement"}, guide)["verdict"] == "correct"
    assert api.check("denombrement", "dn.formula", {"choice": "combination"}, guide)["noteKey"] == "dn.check.formula.order"
    with pytest.raises(InvalidInput):
        api.check("denombrement", "dn.value", {"value": "abc"}, context)


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    first = api.generate("denombrement", level, 5)
    assert first == api.generate("denombrement", level, 5)
    assert any(first != api.generate("denombrement", level, seed) for seed in range(6, 12))
    for seed in range(8):
        trace = page.solve(api.generate("denombrement", level, seed), OPTIONS)
        assert_valid_trace(trace)
        assert trace["summary"]["defined"] is True
        assert (trace["questions"][0]["id"] == "formula") == (level == 3)


def test_the_conclusion_says_what_was_counted_and_a_situation_is_part_of_the_statement():
    assert solve(task="combinaisons", n=8, k=3)["conclusion"][0]["text"]["key"] == "dn.conclusion.combination"
    assert solve(task="factorielle", n=5)["conclusion"][0]["text"]["key"] == "dn.conclusion.factorial"
    trace = solve(task="guide", n=9, k=3, situation="1")
    # a sentence would be dropped from the statement of a practice exercise: the situation is a callout
    assert [block["type"] for block in trace["intro"]] == ["callout"]
