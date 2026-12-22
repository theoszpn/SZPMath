"""The substitution method and the KKT conditions (outside the course) on the Lagrange page."""

import json
from pathlib import Path

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.optimisation import lagrange as page

OPTIONS = {"locale": "fr", "rounding": 2}
EXAMPLES = json.loads((Path(__file__).resolve().parents[2] / "app/content/fr/examples/lagrange.json").read_text(encoding="utf-8"))


def sub(f, constraint, positive=True):
    return {"f": f, "constraint": constraint, "positive": positive, "method": "substitution", "convention": "plus"}


def kkt(f, c1, c2="", goal="max"):
    return {"f": f, "constraint": c1, "constraint2": c2, "goal": goal, "method": "kkt"}


def run(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def pts(trace):
    return [([sympify(c) for c in p["point"]], sympify(p["value"])) for p in trace["summary"]["points"]]


def blocks(trace):
    for step in trace["steps"]:
        yield from step["blocks"]
    yield from trace["conclusion"]
    yield from trace["intro"]


def keys(trace):
    return [b["text"]["key"] for b in blocks(trace) if "text" in b]


def kinds(trace):
    return [s["kind"] for s in trace["steps"]]


# ---------- substitution ----------

SUB_CASES = [sub("x*y", "x + y = 10"), sub("x^2 + y^2", "3x + 4y = 25", False), sub("x + y", "x*y = 36"), sub("x*y", "2x + y = 40"), sub("x1*x2", "x1 + 2x2 = 8")]
DEAD = [sub("3x + 4y", "x^2 + y^2 = 25", False), sub("x*y*z", "x + y + z = 6"), sub("x*y^2", "x^2*y = 8"), sub("x + y", "x - y = 1", False)]


@pytest.mark.parametrize("input", [*SUB_CASES, *DEAD])
def test_every_substitution_case_gives_a_valid_trace(input):
    run(input)


def test_a_maximum_by_substitution():
    trace = run(sub("x*y", "x + y = 10"))
    assert trace["summary"]["status"] == "ok"
    assert pts(trace) == [([5, 5], 25)]
    assert trace["summary"]["points"][0]["nature"] == "max"
    assert kinds(trace)[:3] == ["lag.sub_constraint", "lag.sub_isolate", "lag.sub_substitute"]
    assert "lag.sub.conclusion.nature.max" in keys(trace)
    assert {q["kind"] for q in trace["questions"]} == {"lag.sub_reduced", "lag.sub_critical", "lag.point", "lag.value"}


def test_substitution_agrees_with_the_lagrangian_on_a_nonlinear_constraint():
    by_sub = run(sub("x + y", "x*y = 36"))
    by_lagrange = run({"f": "x + y", "constraint": "x*y = 36", "positive": True, "convention": "plus"})
    assert pts(by_sub)[0][0] == pts(by_lagrange)[0][0] == [6, 6]
    assert by_sub["summary"]["points"][0]["nature"] == "min"


def test_a_constraint_that_gives_two_branches_is_explained_not_refused():
    trace = run(sub("3x + 4y", "x^2 + y^2 = 25", False))
    assert trace["summary"]["status"] == "not_offered" and trace["summary"]["reason"] == "branches"
    assert "lag.sub.dead.branches" in keys(trace) and "lag.sub.dead.use_lagrange" in [b["text"]["key"] for b in blocks(trace) if b["type"] == "callout"]


def test_three_variables_are_explained():
    trace = run(sub("x*y*z", "x + y + z = 6"))
    assert trace["summary"]["reason"] == "three_variables"


def test_positive_variables_make_the_circle_a_single_branch():
    trace = run(sub("3x + 4y", "x^2 + y^2 = 25", True))
    assert trace["summary"]["status"] == "ok"
    assert pts(trace) == [([3, 4], 25)]


def test_dead_ends_of_the_reduced_function():
    assert run(sub("x*y^2", "x^2*y = 8"))["summary"]["status"] == "none"
    assert run(sub("x + y", "x - y = 1", False))["summary"]["status"] == "none"
    assert run(sub("x + y", "x + y = 3", False))["summary"]["status"] == "infinite"


@settings(max_examples=20, deadline=None)
@given(a=st.integers(1, 5), b=st.integers(1, 5), p=st.integers(1, 5), q=st.integers(1, 5), c=st.integers(1, 30))
def test_substitution_cross_check_with_sympy_and_the_lagrangian(a, b, p, q, c):
    f, constraint = f"{a}*x^2 + {b}*y^2", f"{p}*x + {q}*y = {c}"
    by_sub = run(sub(f, constraint, False))
    by_lagrange = run({"f": f, "constraint": constraint, "positive": False, "convention": "plus"})
    assert pts(by_sub)[0] == pts(by_lagrange)[0]
    total = p * p * b + q * q * a
    assert pts(by_sub)[0][0] == [Rational(p * b * c, total), Rational(q * a * c, total)]


def test_substitution_checks():
    problem = sub("x*y", "x + y = 10")
    assert page.check("lag.sub_reduced", {"value": "10x - x^2"}, problem)["verdict"] == "correct"
    assert page.check("lag.sub_reduced", {"value": "x*(10 - x)"}, problem)["verdict"] == "correct"
    assert page.check("lag.sub_reduced", {"value": "10x + x^2"}, problem)["verdict"] == "incorrect"
    assert page.check("lag.sub_critical", {"value": "5"}, problem)["verdict"] == "correct"
    assert page.check("lag.sub_critical", {"value": "4"}, problem)["verdict"] == "incorrect"
    assert page.check("lag.point", {"values": {"x": "5", "y": "5"}}, problem)["verdict"] == "correct"
    assert page.check("lag.value", {"value": "25"}, problem)["verdict"] == "correct"
    with pytest.raises(InvalidInput):
        page.check("lag.sub_critical", {"value": "x +"}, problem)


# ---------- KKT ----------

DISC = kkt("(x - 6)^2 + (y - 8)^2", "x^2 + y^2 <= 25", "", "min")
TWO = kkt("(x - 3)^2 + (y - 1)^2", "x + y <= 2", "x >= 0", "min")
CORNER = kkt("3x + 4y", "x^2 + y^2 <= 25", "x <= 0", "max")
INSIDE = kkt("(x - 1)^2 + (y - 2)^2", "x^2 + y^2 <= 25", "", "min")
KKT_CASES = [DISC, TWO, CORNER, INSIDE, kkt("x*y", "x + y <= 4", "", "max"), kkt("x + y", "x + y <= 4", "", "max"), kkt("x1^2 + x2^2", "x1 + x2 >= 2", "", "min")]


@pytest.mark.parametrize("input", KKT_CASES)
def test_every_kkt_case_gives_a_valid_trace(input):
    trace = run(input)
    assert any(b["type"] == "callout" and b["tone"] == "hors-programme" for b in blocks(trace))


def test_one_active_and_one_inactive_constraint():
    trace = run(TWO)
    assert pts(trace) == [([2, 0], 2)]
    assert trace["summary"]["points"][0]["active"] == [0]
    assert trace["summary"]["points"][0]["multipliers"] == {"0": "Integer(2)"}
    cases = [s for s in trace["steps"] if s["kind"] == "lag.kkt_case"]
    assert len(cases) == 4
    assert "lag.kkt.check.respected" in keys(trace)
    assert "lag.kkt.case.verdict.accepted" in keys(trace)


def test_a_negative_multiplier_and_a_violated_constraint_reject_candidates():
    trace = run(CORNER)
    assert pts(trace) == [([0, 5], 20)]
    found = keys(trace)
    assert "lag.kkt.case.verdict.multiplier" in found and "lag.kkt.case.verdict.feasibility" in found
    assert trace["summary"]["points"][0]["active"] == [0, 1]


def test_an_inactive_constraint_leaves_the_interior_point():
    trace = run(INSIDE)
    assert pts(trace) == [([1, 2], 0)]
    assert trace["summary"]["points"][0]["active"] == []
    assert "lag.kkt.conclusion.min.interior" in [b["text"]["key"] for b in trace["conclusion"] if "text" in b]


def test_the_disc_gives_the_projection_with_a_positive_multiplier():
    trace = run(DISC)
    assert pts(trace) == [([3, 4], 25)]
    assert trace["summary"]["points"][0]["multipliers"] == {"0": "Integer(1)"}
    assert trace["summary"]["global"] is True


def test_several_candidates_are_compared():
    trace = run(kkt("x*y", "x + y <= 4", "", "max"))
    assert pts(trace) == [([0, 0], 0), ([2, 2], 4)]
    assert trace["summary"]["best"] == 1 and trace["summary"]["global"] is False
    assert any(b["type"] == "table" for b in blocks(trace))


def test_kkt_invalid_input():
    for bad in (kkt("x*y", "x + y = 4"), kkt("x*y", "x + y < 4"), kkt("x*y*z", "x + y <= 4"), kkt("x^2", "x <= 4"), kkt("x*y", "", "")):
        with pytest.raises(InvalidInput):
            page.solve(bad, OPTIONS)
    with pytest.raises(InvalidInput):
        page.solve({**TWO, "goal": "maybe"}, OPTIONS)


@settings(max_examples=25, deadline=None)
@given(a=st.integers(-6, 6), b=st.integers(-6, 6), c=st.integers(-8, 8))
def test_kkt_cross_check_with_the_projection_on_a_half_plane(a, b, c):
    """The minimum of the squared distance to (a, b) on x + y <= c is the point itself or its projection."""
    trace = run(kkt(f"(x - {a})^2 + (y - {b})^2", f"x + y <= {c}", "", "min"))
    gap = Rational(a + b - c, 2)
    expected = [Rational(a), Rational(b)] if a + b <= c else [a - gap, b - gap]
    assert pts(trace)[trace["summary"]["best"]][0] == expected
    assert trace["summary"]["points"][trace["summary"]["best"]]["active"] == ([] if a + b <= c else [0])


def test_kkt_checks():
    assert page.check("lag.kkt_active", {"selected": ["1"]}, TWO)["verdict"] == "correct"
    assert page.check("lag.kkt_active", {"selected": ["1", "2"]}, TWO)["verdict"] == "incorrect"
    assert page.check("lag.kkt_active", {"selected": ["none"]}, INSIDE)["verdict"] == "correct"
    assert page.check("lag.kkt_point", {"values": {"x": "2", "y": "0"}}, TWO)["verdict"] == "correct"
    assert page.check("lag.kkt_point", {"values": {"x": "3", "y": "1"}}, TWO)["verdict"] == "incorrect"
    assert page.check("lag.kkt_multipliers", {"values": {"m1": "2", "m2": "0"}}, TWO)["verdict"] == "correct"
    wrong = page.check("lag.kkt_multipliers", {"values": {"m1": "2", "m2": "1"}}, TWO)
    assert wrong["verdict"] == "incorrect" and wrong["wrong"] == ["m2"]
    assert page.check("lag.kkt_value", {"value": "2"}, TWO)["verdict"] == "correct"
    assert page.check("lag.kkt_value", {"value": "20"}, CORNER)["verdict"] == "correct"
    assert page.check("lag.kkt_value", {"value": "25"}, CORNER)["verdict"] == "incorrect"


# ---------- examples and exercises ----------


@pytest.mark.parametrize("example", [e for e in EXAMPLES if "method" in e["input"]], ids=lambda e: e["id"])
def test_the_built_in_examples_of_the_methods(example):
    trace = run(example["input"])
    assert trace["summary"]["status"] in ("ok", "not_offered")


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_of_every_method_are_solvable(level):
    for seed in range(10):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        alternatives = exercise.pop("alternatives")
        assert run({**exercise, "method": "lagrange"})["summary"]["status"] == "ok"
        assert run({**exercise, **alternatives.get("substitution", {}), "method": "substitution"})["summary"]["status"] == "ok"
        kkt_trace = run({**exercise, **alternatives["kkt"], "method": "kkt"})
        assert kkt_trace["summary"]["status"] == "ok" and kkt_trace["summary"]["points"]


def test_the_engine_protocol_reaches_the_methods():
    assert api.solve("lagrange", kkt("x*y", "x + y <= 4"), OPTIONS)["summary"]["method"] == "kkt"
    assert api.check("lagrange", "lag.kkt_value", {"value": "2"}, TWO)["verdict"] == "correct"


def test_kkt_every_negative_multiplier_is_flagged_not_only_the_first():
    # With both constraints active the point has mu1 = -2 and mu2 = -8: both must be reported as forbidden.
    trace = run(TWO)
    flat = [b for step in trace["steps"] if step["kind"] == "lag.kkt_case" for child in [step] for b in child["blocks"]]
    bad = [b for b in flat if b.get("type") == "paragraph" and b["text"]["key"] == "lag.kkt.check.multiplier_bad"]
    ok = [b for b in flat if b.get("type") == "paragraph" and b["text"]["key"] == "lag.kkt.check.multiplier"]
    assert len(bad) == 3  # mu2 = -6 in one case, mu1 and mu2 in the case with both active
    assert len(ok) == 1  # mu1 = 2 in the accepted case
