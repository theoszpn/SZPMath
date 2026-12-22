"""The anova page: one-factor analysis of variance, from series or from a summary of the groups."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import N, Rational

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.stat_inferentielle import anova as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
# Original data: rising times of three recipes, then a summary of three workshops.
BREAD = [["62", "68", "63"], ["65", "70", "64"], ["61", "67", "66"], ["66", "72", "62"], ["64", "69", "65"]]
GROUPS = [[62, 65, 61, 66, 64], [68, 70, 67, 72, 69], [63, 64, 66, 62, 65]]
SERIES = {"mode": "series", "alpha": "0,05", "table": BREAD, "summary": []}
SUMMARY = {"mode": "summary", "alpha": "0,05", "table": [], "summary": [["30", "52,4", "9"], ["28", "55,1", "11"], ["32", "50,9", "8"]]}


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def reference(groups):
    """The sums of squares straight from the definitions, with no helper of the page."""
    values = [Rational(v) for g in groups for v in g]
    grand = sum(values) / len(values)
    means = [Rational(sum(g), len(g)) for g in groups]
    inter = sum(len(g) * (m - grand) ** 2 for g, m in zip(groups, means, strict=True))
    intra = sum((v - m) ** 2 for g, m in zip(groups, means, strict=True) for v in g)
    total = sum((v - grand) ** 2 for v in values)
    return inter, intra, total, len(values), len(groups)


def test_sums_of_squares_and_statistic_from_series():
    inter, intra, total, n, k = reference(GROUPS)
    assert inter + intra == total
    problem = page.Problem(SERIES)
    assert (problem.sce_inter, problem.sce_intra, problem.sce_total) == (inter, intra, total)
    assert problem.statistic == (inter / (k - 1)) / (intra / (n - k))
    trace = solve(SERIES)
    assert trace["summary"]["df"] == [2, 12] and trace["summary"]["reject"] is True
    assert float(N(problem.r2, 20)) == pytest.approx(float(N(inter / total, 20)))


def test_summary_mode_uses_the_variance_of_divisor_n():
    problem = page.Problem(SUMMARY)
    assert problem.sce_intra == 30 * 9 + 28 * 11 + 32 * 8
    assert problem.n == 90 and problem.k == 3
    trace = solve(SUMMARY)
    assert [s["kind"] for s in trace["steps"]][:5] == ["an.model", "an.means", "an.inter", "an.intra", "an.total"]


def test_the_trace_has_the_table_and_both_rules():
    trace = solve(SERIES)
    kinds = [s["kind"] for s in trace["steps"]]
    assert kinds == ["an.model", "an.means", "an.inter", "an.intra", "an.total", "an.table", "an.f", "ts.risk", "ts.critical", "ts.pvalue"]
    tables = [b for s in trace["steps"] for b in s["blocks"] if b["type"] == "table"]
    assert len(tables) == 2 and len(tables[1]["rows"]) == 3
    assert [q["id"] for q in trace["questions"]] == ["inter", "intra", "fstat", "decision"]
    assert trace["conclusion"][-1]["type"] == "callout"
    assert trace["steps"][-3]["blocks"]


def test_the_decision_agrees_with_the_p_value_and_a_flat_example_keeps():
    flat = {**SERIES, "table": [["10", "11", "10"], ["12", "10", "12"], ["11", "12", "11"], ["10", "11", "12"]]}
    trace = solve(flat)
    problem = page.Problem(flat)
    p = float(N(problem.law.p_value(problem.statistic, "gt"), 20))
    assert trace["summary"]["reject"] == (p < 0.05) and trace["summary"]["reject"] is False


@given(st.lists(st.lists(st.integers(0, 30), min_size=2, max_size=5), min_size=2, max_size=4))
@settings(max_examples=40, deadline=None)
def test_any_groups_agree_with_the_definitions(groups):
    rows = max(map(len, groups))
    table = [[str(g[i]) if i < len(g) else "" for g in groups] for i in range(rows)]
    if all(len(set(g)) == 1 for g in groups):
        return
    try:
        problem = page.Problem({**SERIES, "table": table})
    except InvalidInput:
        return  # a group all equal everywhere (no within variability) is refused
    inter, intra, total, _, _ = reference(groups)
    assert (problem.sce_inter, problem.sce_intra, problem.sce_total) == (inter, intra, total)


@pytest.mark.parametrize(
    ("input", "field"),
    [
        ({**SERIES, "table": [["1", ""], ["2", ""]]}, "table"),
        ({**SERIES, "table": [["1", "2"], ["", "3"]]}, "table.0.0"),
        ({**SERIES, "table": [["1", "x"], ["2", "3"]]}, "table.0.1"),
        ({**SERIES, "table": [["1", "1"], ["1", "1"]]}, "table"),
        ({**SERIES, "alpha": "0,7"}, "alpha"),
        ({**SERIES, "mode": "x"}, "mode"),
        ({**SUMMARY, "summary": [["30", "5", "-1"], ["20", "4", "1"]]}, "summary.0.2"),
        ({**SUMMARY, "summary": [["1", "5", "1"], ["20", "4", "1"]]}, "summary.0.0"),
        ({**SUMMARY, "summary": [["3", "5", "1"]]}, "summary"),
    ],
)
def test_input_errors_name_the_field(input, field):
    with pytest.raises(InvalidInput) as error:
        page.solve(input, OPTIONS)
    assert error.value.field == field


def check(kind, answer, input=SERIES):
    return page.check(kind, answer, input)


def test_checks():
    inter, intra, _, _, _ = reference(GROUPS)
    assert check("an.inter", {"value": str(float(inter)).replace(".", ",")})["verdict"] == "correct"
    assert check("an.inter", {"value": str(float(intra)).replace(".", ",")})["noteKey"] == "an.check.swapped"
    assert check("an.intra", {"value": "1"})["noteKey"] == "an.check.intra"
    stat = float(N(page.Problem(SERIES).statistic, 20))
    assert check("an.fstat", {"value": str(round(stat, 2)).replace(".", ",")})["verdict"] in ("correct", "valid-alternative")
    assert check("an.fstat", {"value": str(round(1 / stat, 3)).replace(".", ",")})["noteKey"] == "an.check.inverse"
    assert check("ts.decision", {"choice": "reject"})["verdict"] == "correct"
    assert check("ts.decision", {"choice": "keep"})["verdict"] == "incorrect"
    with pytest.raises(InvalidInput):
        check("an.fstat", {"value": "x"})


def test_generator_is_reproducible_and_solvable_at_the_three_levels():
    for level in (1, 2, 3):
        for seed in range(12):
            first = api.generate("anova", level, seed)
            assert first == api.generate("anova", level, seed)
            trace = solve(first)
            for question in trace["questions"]:
                if question["answerType"] == "choice":
                    answer = {"choice": "reject" if trace["summary"]["reject"] else "keep"}
                    assert api.check("anova", question["kind"], answer, first)["verdict"] == "correct"
