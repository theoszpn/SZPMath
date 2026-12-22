"""Khi-deux d'adéquation and the shared helpers of the two khi-deux pages (methods/khi2.py)."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import N, Rational, exp, factorial

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.methods import khi2 as kh
from szpmath_core.methods import quantiles
from szpmath_core.solvers.stat_inferentielle import khi2_adequation as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
# Original data: a die, candy colours, weekly breakdowns (Poisson), defective parts (binomial).
DIE = {"law": "uniform", "alpha": "0,05", "uniform": [["1", "17"], ["2", "24"], ["3", "19"], ["4", "28"], ["5", "15"], ["6", "17"]]}
CANDY = {"law": "proportions", "alpha": "0,05", "proportions": [["Rouge", "46", "0,3"], ["Vert", "28", "0,25"], ["Jaune", "23", "0,25"], ["Bleu", "14", "0,2"]]}
BREAKS = {"law": "poisson", "alpha": "0,05", "lambda": "1,5", "poisson": [["0", "21"], ["1", "34"], ["2", "26"], ["3", "12"], ["4", "5"], ["5", "2"]]}
PARTS = {"law": "binomial", "alpha": "0,05", "n": "4", "p": "0,25", "binomial": [["0", "31"], ["1", "40"], ["2", "22"], ["3", "6"], ["4", "1"]]}


def solve(data):
    trace = page.solve(data, OPTIONS)
    assert_valid_trace(trace)
    return trace


def test_the_die_by_hand():
    trace = solve(DIE)
    assert trace["summary"]["statistic"] == str(Rational(31, 5))  # sum (O - 20)^2 / 20 = 124 / 20
    assert trace["summary"]["df"] == 5 and trace["summary"]["reject"] is False and trace["summary"]["merged"] is False
    p = float(N(quantiles.Khi2Cdf(Rational(31, 5), 5), 20))
    assert 1 - p == pytest.approx(0.2872, abs=1e-3)


def test_given_proportions_reject_a_poor_fit():
    trace = solve(CANDY)
    assert trace["summary"]["reject"] is True
    assert float(N(Rational(trace["summary"]["statistic"]), 20)) == pytest.approx(8.688, abs=1e-3)


def test_the_poisson_tail_and_the_merging_of_small_classes():
    problem = page.Problem(BREAKS)
    assert sum(problem.probs) == 1  # the last class is the tail
    assert float(N(problem.expected[0], 20)) == pytest.approx(100 * float(exp(-1.5)), rel=1e-12)
    groups, merges = problem.groups()
    assert merges and groups[-1][-1] == 5 and all(not kh.below(sum(problem.expected[i] for i in g)) for g in groups)
    trace = solve(BREAKS)
    kinds = [s["kind"] for s in trace["steps"] if s["parentId"] is None]
    assert kinds == ["ka.hypotheses", "ka.expected", "ka.condition", "ka.statistic", "ka.df", "ts.risk", "ts.critical", "ts.pvalue"]
    assert trace["summary"]["df"] == len(groups) - 1


def test_the_binomial_probabilities_and_the_merging():
    problem = page.Problem(PARTS)
    assert not problem.tail and sum(problem.probs) == 1
    assert problem.probs[2] == Rational(6) * Rational(1, 16) * Rational(9, 16)
    assert solve(PARTS)["summary"]["merged"] is True


def test_merge_runs_keeps_order_and_reaches_the_floor():
    groups, merges = kh.merge_runs([Rational(1), Rational(2), Rational(9), Rational(3), Rational(1)])
    assert groups == [[0, 1, 2], [3, 4]] and len(merges) == 3
    assert kh.merge_runs([Rational(6), Rational(7)])[1] == []
    assert len(kh.merge_runs([Rational(1), Rational(1), Rational(1)])[0]) == 2  # never below two classes


@settings(max_examples=40, deadline=None)
@given(st.lists(st.integers(0, 40), min_size=2, max_size=8).filter(lambda c: sum(c) >= 2))
def test_uniform_statistic_against_a_direct_sum(counts):
    data = {"law": "uniform", "alpha": "0,05", "uniform": [[f"M{i}", str(c)] for i, c in enumerate(counts)]}
    problem = page.Problem(data)
    observed, expected = problem.merged()
    assert sum(observed) == sum(counts)
    direct = sum(((o - e) ** 2 / e for o, e in zip(observed, expected, strict=True)), Rational(0))
    assert problem.statistic == direct
    assert problem.df == len(observed) - 1


@pytest.mark.parametrize("change,field", [
    ({"alpha": "0,7"}, "alpha"),
    ({"law": "gamma"}, "law"),
    ({"proportions": [["A", "5", "0,3"], ["B", "5", "0,3"]], "law": "proportions"}, "proportions"),
    ({"proportions": [["A", "5", "x"], ["B", "5", "0,3"]], "law": "proportions"}, "proportions.0.2"),
    ({"uniform": [["A", "5"], ["A", "6"]]}, "uniform.1.0"),
    ({"uniform": [["A", "5"], ["B", "-2"]]}, "uniform.1.1"),
    ({"uniform": [["A", "5"], ["B", ""]]}, "uniform.1.1"),
])
def test_bad_inputs_name_the_field(change, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**DIE, **change}, OPTIONS)
    assert error.value.field == field


def test_the_parameters_must_be_typed():
    with pytest.raises(InvalidInput) as error:
        page.solve({**PARTS, "p": ""}, OPTIONS)
    assert error.value.field == "p"
    with pytest.raises(InvalidInput) as error:
        page.solve({**BREAKS, "lambda": ""}, OPTIONS)
    assert error.value.field == "lambda"
    with pytest.raises(InvalidInput):
        page.solve({**PARTS, "binomial": [["0", "3"], ["2", "4"]]}, OPTIONS)  # values must be 0, 1, 2...


def verdict(kind, answer, data=DIE):
    return api.check("khi2-adequation", kind, answer, data)


def test_check_accepts_the_reference_and_names_the_traps():
    assert verdict("ka.expected", {"value": "20"})["verdict"] == "correct"
    assert verdict("ka.expected", {"value": "17"})["noteKey"] == "ka.check.expected.observed"
    assert verdict("ka.chi2", {"value": "6,2"})["verdict"] == "correct"
    assert verdict("ka.chi2", {"value": "124"})["noteKey"] == "kh.check.chi2.nodivide"
    assert verdict("ka.df", {"value": "5"})["verdict"] == "correct"
    wrong = verdict("ka.df", {"value": "6"})
    assert wrong["verdict"] == "incorrect" and wrong["noteKey"] == "ka.check.df.k"
    assert verdict("ts.decision", {"choice": "keep"})["verdict"] == "correct"
    assert verdict("ts.decision", {"choice": "reject"})["verdict"] == "incorrect"
    assert verdict("ts.pvalue", {"value": "0,2872"})["verdict"] in ("correct", "valid-alternative")
    with pytest.raises(InvalidInput):
        verdict("ka.chi2", {"value": "abc"})


def test_generate_is_reproducible_and_solvable_at_three_levels():
    for level in (1, 2, 3):
        a = page.generate(level, 9)
        assert a == page.generate(level, 9) and a != page.generate(level, 10)
        trace = solve(a)
        assert len(trace["questions"]) == 4


def test_poisson_probability_formula():
    problem = page.Problem(BREAKS)
    assert problem.probs[2] == exp(-Rational(3, 2)) * Rational(3, 2) ** 2 / factorial(2)


def test_observed_and_expected_share_one_chart_and_one_scale():
    trace = solve(DIE)
    charts = [b for s in trace["steps"] for b in s["blocks"] if b["type"] == "chart"]
    assert len(charts) == 1 and charts[0]["kind"] == "bars"
    assert charts[0]["compare"] == [20.0] * 6 and charts[0]["seriesKeys"] == ["ka.chart.observed", "ka.chart.expected"]


def test_an_untouched_table_is_asked_for_by_name():
    for law in ("uniform", "poisson"):
        with pytest.raises(InvalidInput) as error:
            page.solve({"law": law, "alpha": "0,05", "lambda": "2"}, OPTIONS)
        assert error.value.message_key == "ka.error.few"
