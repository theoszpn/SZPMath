"""The deux-echantillons page: two means, paired data, two proportions, two variances; Fisher's two tails in methods/tests.py."""

import mpmath
import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import N, Rational, sqrt

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.methods import tests as ts
from szpmath_core.solvers.stat_inferentielle import deux_echantillons as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
BASE = {"design": "independent", "source": "summary", "alpha": "0,05", "side": "two", "n1": "", "m1": "", "s1": "", "n2": "", "m2": "", "s2": "", "k1": "", "k2": "", "table": []}
# Original data: two production lines, small groups, a training course, two response rates, two machines.
LINES = {**BASE, "n1": "60", "m1": "82,4", "s1": "6", "n2": "75", "m2": "80,9", "s2": "7"}
SMALL = {**BASE, "n1": "10", "m1": "14,2", "s1": "2,1", "n2": "12", "m2": "12,6", "s2": "2,4", "side": "gt"}
PAIRED = {**BASE, "design": "paired", "n1": "25", "m1": "1,8", "s1": "4,5", "side": "gt"}
RATES = {**BASE, "design": "proportions", "n1": "250", "k1": "85", "n2": "300", "k2": "84"}
VARS = {**BASE, "design": "variances", "n1": "16", "s1": "3,2", "n2": "21", "s2": "2,1", "side": "gt"}


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def test_the_statistic_of_each_design():
    lines = solve(LINES)
    se = sqrt(Rational(36, 60) + Rational(49, 75))
    assert float(N(page.Problem(LINES).statistic, 20)) == pytest.approx(float(N(Rational(15, 10) / se, 20)))
    assert lines["summary"]["law"] == "normal"
    small = page.Problem(SMALL)
    pooled = (9 * Rational(441, 100) + 11 * Rational(576, 100)) / 20
    assert small.law.kind == "student" and small.law.df == (20,)
    assert float(N(small.se, 20)) == pytest.approx(float(N(sqrt(pooled * (Rational(1, 10) + Rational(1, 12))), 20)))
    assert float(N(page.Problem(PAIRED).statistic, 20)) == pytest.approx(1.8 / (4.5 / 5))
    r = Rational(169, 550)
    expected = (Rational(85, 250) - Rational(84, 300)) / sqrt(r * (1 - r) * (Rational(1, 250) + Rational(1, 300)))
    assert float(N(page.Problem(RATES).statistic, 20)) == pytest.approx(float(N(expected, 20)))
    assert page.Problem(VARS).law == ts.NullLaw("fisher", (15, 20))
    assert float(N(page.Problem(VARS).statistic, 20)) == pytest.approx(3.2**2 / 2.1**2)


def test_the_series_give_the_same_test_as_their_summary():
    table = [["10", "8"], ["12", "9"], ["11", "7"], ["14", "10"], ["13", "8"]]
    trace = solve({**BASE, "source": "series", "table": table})
    a = [10, 12, 11, 14, 13]
    b = [8, 9, 7, 10, 8]
    problem = page.Problem({**BASE, "source": "series", "table": table})
    assert problem.n1 == 5 and problem.m1 == Rational(12) and problem.m2 == Rational(42, 5)
    assert float(N(problem.s1, 20)) == pytest.approx(float(N(sqrt(Rational(sum((x - 12) ** 2 for x in a), 4)), 20)))
    assert trace["steps"][0]["kind"] == "de.series"
    paired = page.Problem({**BASE, "design": "paired", "source": "series", "table": table})
    diffs = [x - y for x, y in zip(a, b, strict=True)]
    assert paired.m1 == Rational(sum(diffs), 5) and paired.n1 == 5
    uneven = page.Problem({**BASE, "source": "series", "table": [["1", "5"], ["2", "6"], ["4", ""], ["7", ""]]})
    assert (uneven.n1, uneven.n2) == (4, 2)


def test_fisher_has_two_tails_and_the_edges_have_the_risk():
    law = ts.NullLaw("fisher", (15, 20))
    low, high = law.critical(Rational(1, 20), "two")
    assert float(N(high, 20)) == pytest.approx(float(mpmath.findroot(lambda x: mpmath.betainc(7.5, 10, 0, 15 * x / (15 * x + 20), regularized=True) - 0.975, 2.2)), abs=1e-6)
    assert float(N(low, 20)) < 1 < float(N(high, 20))
    assert float(N(law.p_value(high, "two"), 20)) == pytest.approx(0.05, abs=1e-8)
    assert float(N(law.p_value(low, "two"), 20)) == pytest.approx(0.05, abs=1e-8)
    assert law.rejects(Rational(1, 100), [low, high], "two") and law.rejects(10, [low, high], "two") and not law.rejects(1, [low, high], "two")


def test_the_trace_shows_the_steps_and_questions():
    kinds = [s["kind"] for s in solve(LINES)["steps"]]
    assert kinds == ["de.model", "de.hypotheses", "de.statistic", "ts.risk", "ts.critical", "ts.pvalue"]
    assert [q["id"] for q in solve(LINES)["questions"]] == ["se", "statistic", "critical", "pvalue", "decision"]
    assert [q["id"] for q in solve(VARS)["questions"]] == ["statistic", "critical", "pvalue", "decision"]
    assert solve(SMALL)["conclusion"][-1]["tone"] == "warning"
    assert solve({**RATES, "n1": "20", "k1": "2", "n2": "25", "k2": "6"})["conclusion"][-1]["type"] == "callout"
    assert solve(VARS)["conclusion"][-1]["type"] == "callout"
    assert solve({**VARS, "side": "two", "s1": "1"})["summary"]["reject"] is True  # F < 1: the left tail rejects
    assert solve({**VARS, "side": "lt"})["summary"]["reject"] is False


def test_the_pooled_step_exists_for_small_samples_only():
    assert any(b["type"] == "math" for s in solve(SMALL)["steps"] for b in s["blocks"])
    assert "de_pooled" in {v["role"] for v in solve(SMALL)["values"].values()}
    assert "de_pooled" not in {v["role"] for v in solve(LINES)["values"].values()}
    assert "de_phat" in {v["role"] for v in solve(RATES)["values"].values()}


@given(st.integers(-40, 40), st.sampled_from(["two", "lt", "gt"]), st.sampled_from(["0,01", "0,05", "0,10"]), st.sampled_from(["independent", "paired", "proportions", "variances"]))
@settings(max_examples=40, deadline=None)
def test_the_two_decision_rules_agree(shift, side, alpha, design):
    inputs = {
        "independent": {**LINES, "m1": str(80 + shift / 10).replace(".", ",")},
        "paired": {**PAIRED, "m1": str(shift / 10).replace(".", ",")},
        "proportions": {**RATES, "k1": str(85 + shift)},
        "variances": {**VARS, "s1": str(2 + shift / 20).replace(".", ",") if shift > -35 else "1"},
    }
    problem_input = {**inputs[design], "side": side, "alpha": alpha}
    trace = solve(problem_input)
    problem = page.Problem(problem_input)
    p = float(N(problem.law.p_value(problem.statistic, side), 20))
    assert trace["summary"]["reject"] == (p < float(problem.alpha))


@pytest.mark.parametrize(
    ("change", "field"),
    [({"n1": "1"}, "n1"), ({"s2": "0"}, "s2"), ({"alpha": "0,7"}, "alpha"), ({"design": "x"}, "design"), ({"m1": "abc"}, "m1"), ({"side": "z"}, "side"), ({"source": "series", "table": [["1", "2"]]}, "table")],
)
def test_input_errors_name_the_field(change, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**LINES, **change}, OPTIONS)
    assert error.value.field == field


def test_proportion_and_paired_input_errors():
    for input, field in [({**RATES, "k1": "300"}, "k1"), ({**RATES, "k1": "0", "k2": "0"}, "k1"), ({**RATES, "source": "series"}, "source"),
                         ({**BASE, "design": "paired", "source": "series", "table": [["1", "2"], ["3", ""]]}, "table.1.1")]:
        with pytest.raises(InvalidInput) as error:
            page.solve(input, OPTIONS)
        assert error.value.field == field


def check(kind, answer, input=LINES):
    return page.check(kind, answer, input)


def test_checks_accept_the_value_and_explain_the_traps():
    se = float(N(page.Problem(LINES).se, 20))
    assert check("de.se", {"value": str(round(se, 3)).replace(".", ",")})["verdict"] == "correct"
    assert check("de.se", {"value": str(round(se**2, 3)).replace(".", ",")})["noteKey"] == "de.check.se.square"
    stat = float(N(page.Problem(LINES).statistic, 20))
    assert check("de.statistic", {"value": str(round(stat, 2)).replace(".", ",")})["verdict"] in ("correct", "valid-alternative")
    assert check("de.statistic", {"value": str(round(-stat, 2)).replace(".", ",")})["noteKey"] == "ts.check.sign"
    inverse = float(N(1 / page.Problem(VARS).statistic, 20))
    assert check("de.statistic", {"value": str(round(inverse, 3)).replace(".", ",")}, VARS)["noteKey"] == "de.check.statistic.inverse"
    assert check("ts.critical", {"value": "1,96"})["verdict"] == "correct"
    assert check("ts.pvalue", {"value": "0,5"}, LINES)["verdict"] == "incorrect"
    reject = solve(LINES)["summary"]["reject"]
    assert check("ts.decision", {"choice": "reject" if reject else "keep"})["verdict"] == "correct"
    with pytest.raises(InvalidInput):
        check("de.statistic", {"value": "beaucoup"})
    with pytest.raises(InvalidInput):
        check("de.se", {"value": "1"}, VARS)


def test_generator_is_reproducible_and_solvable_at_the_three_levels():
    designs = set()
    for level in (1, 2, 3):
        for seed in range(15):
            first = api.generate("deux-echantillons", level, seed)
            assert first == api.generate("deux-echantillons", level, seed)
            trace = solve(first)
            designs.add(first["design"])
            for question in trace["questions"]:
                if question["answerType"] == "choice":
                    answer = {"choice": "reject" if trace["summary"]["reject"] else "keep"}
                    assert api.check("deux-echantillons", question["kind"], answer, first)["verdict"] == "correct"
    assert designs == {"independent", "paired", "proportions", "variances"}
