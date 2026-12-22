"""Khi-deux d'indépendance: margins, expected counts, merging, statistic, V de Cramer, wording switch."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import N, Rational, sqrt

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.methods import khi2 as kh
from szpmath_core.solvers.stat_inferentielle import khi2_independance as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
# Original data: payment by age, a treatment, two workshops (homogeneity), a small table to merge.
PAY = {"kind": "independence", "alpha": "0,05", "table": [["", "Moins de 30 ans", "30 à 50 ans", "Plus de 50 ans"], ["Carte", "62", "55", "28"], ["Espèces", "18", "35", "47"], ["Chèque", "5", "12", "38"]]}
TREAT = {"kind": "independence", "alpha": "0,05", "table": [["", "Guéri", "Non guéri"], ["Traitement", "46", "24"], ["Placebo", "38", "32"]]}
WORK = {"kind": "homogeneity", "alpha": "0,05", "table": [["", "Débutant", "Moyen", "Avancé"], ["Atelier A", "22", "35", "13"], ["Atelier B", "9", "20", "6"]]}
SMALL = {"kind": "independence", "alpha": "0,05", "table": [["", "Oui", "Non", "Peut-être"], ["Matin", "14", "9", "2"], ["Midi", "11", "10", "3"], ["Soir", "6", "4", "1"]]}


def solve(data):
    trace = page.solve(data, OPTIONS)
    assert_valid_trace(trace)
    return trace


def test_two_by_two_by_hand():
    trace = solve(TREAT)
    # n = 140, margins 70/70 and 84/56: E = 42, 28, 42, 28; chi2 = 16/42 + 16/28 + 16/42 + 16/28 = 40/21
    assert trace["summary"]["statistic"] == str(Rational(40, 21))
    assert trace["summary"]["df"] == 1 and trace["summary"]["reject"] is False
    assert float(N(page.Problem(TREAT).cramer(), 20)) == pytest.approx((40 / 21 / 140) ** 0.5)
    assert page.Problem(TREAT).cramer() == sqrt(Rational(40, 21) / 140)


def test_a_clear_dependence_is_rejected():
    trace = solve(PAY)
    assert trace["summary"]["reject"] is True and trace["summary"]["df"] == 4 and trace["summary"]["merged"] is False
    kinds = [s["kind"] for s in trace["steps"] if s["parentId"] is None]
    assert kinds == ["ki.hypotheses", "ki.margins", "ki.expected", "ki.condition", "ki.statistic", "ki.df", "ts.risk", "ts.critical", "ts.pvalue", "ki.cramer"]


def test_homogeneity_changes_only_the_wording():
    a, b = solve(WORK), solve({**WORK, "kind": "independence"})
    assert a["summary"] == b["summary"]
    assert str(a["conclusion"]) != str(b["conclusion"]) and "ki.claim.homogeneity" in str(a["conclusion"])


def test_small_counts_are_merged_and_the_table_shrinks():
    problem = page.Problem(SMALL)
    assert problem.merges
    grid = problem.merged()
    assert sum(map(sum, grid)) == problem.total
    assert all(not kh.below(e) for row in problem.expected(grid) for e in row)
    trace = solve(SMALL)
    assert trace["summary"]["merged"] is True and trace["summary"]["df"] == problem.df


def test_merge_grid_never_goes_below_two_by_two():
    rows, cols, _ = kh.merge_grid([[1, 0], [0, 1]])
    assert len(rows) == 2 and len(cols) == 2


@settings(max_examples=40, deadline=None)
@given(st.lists(st.lists(st.integers(1, 30), min_size=3, max_size=3), min_size=2, max_size=4))
def test_statistic_against_a_direct_computation(counts):
    table = [["", "A", "B", "C"], *[[f"R{i}", *map(str, row)] for i, row in enumerate(counts)]]
    problem = page.Problem({"kind": "independence", "alpha": "0,05", "table": table})
    grid = problem.merged()
    n = sum(map(sum, grid))
    rows, cols = [sum(r) for r in grid], [sum(c) for c in zip(*grid, strict=True)]
    direct = sum(Rational((o * n - r * c) ** 2, n * r * c) for orow, r in zip(grid, rows, strict=True) for o, c in zip(orow, cols, strict=True))
    assert problem.statistic == direct
    assert problem.df == (len(grid) - 1) * (len(grid[0]) - 1)


@pytest.mark.parametrize("table,field", [
    ([["", "A", "B"], ["R1", "5", "6"]], "table"),
    ([["", "A", "B"], ["R1", "5", "x"], ["R2", "4", "4"]], "table.1.2"),
    ([["", "A", "B"], ["R1", "5", ""], ["R2", "4", "4"]], "table.1.2"),
    ([["", "A", "B"], ["R1", "5", "-3"], ["R2", "4", "4"]], "table.1.2"),
    ([["", "A", "B"], ["R1", "5", "6"], ["R1", "4", "4"]], "table"),
    ([["", "A", "B"], ["R1", "0", "0"], ["R2", "4", "4"]], "table"),
])
def test_bad_tables_name_the_field(table, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({"kind": "independence", "alpha": "0,05", "table": table}, OPTIONS)
    assert error.value.field == field


def test_bad_risk_and_kind():
    for change in ({"alpha": "2"}, {"kind": "other"}):
        with pytest.raises(InvalidInput):
            page.solve({**TREAT, **change}, OPTIONS)


def verdict(kind, answer, data=TREAT):
    return api.check("khi2-independance", kind, answer, data)


def test_check_accepts_the_reference_and_names_the_traps():
    assert verdict("ki.expected", {"value": "42"})["verdict"] == "correct"
    assert verdict("ki.expected", {"value": "46"})["noteKey"] == "ki.check.expected.observed"
    assert verdict("ki.chi2", {"value": "1,9"})["verdict"] == "correct"
    assert verdict("ki.chi2", {"value": "64"})["noteKey"] == "kh.check.chi2.nodivide"
    assert verdict("ki.df", {"value": "1"})["verdict"] == "correct"
    assert verdict("ki.df", {"value": "3"})["verdict"] == "incorrect"
    assert verdict("ts.decision", {"choice": "keep"})["verdict"] == "correct"
    assert verdict("ts.pvalue", {"value": "0,1675"})["verdict"] in ("correct", "valid-alternative")
    with pytest.raises(InvalidInput):
        verdict("ki.chi2", {"value": "abc"})


def test_df_trap_is_named_for_a_larger_table():
    wrong = verdict("ki.df", {"value": "8"}, PAY)  # 3 x 3 cells - 1
    assert wrong["verdict"] == "incorrect" and wrong["noteKey"] == "ki.check.df.cells"


def test_generate_is_reproducible_and_solvable_at_three_levels():
    for level in (1, 2, 3):
        a = page.generate(level, 4)
        assert a == page.generate(level, 4) and a != page.generate(level, 5)
        assert len(solve(a)["questions"]) == 4


def test_an_untouched_table_is_a_size_error_not_a_shape_error():
    with pytest.raises(InvalidInput) as error:
        page.solve({"kind": "independence", "alpha": "0,05"}, {"locale": "fr", "rounding": 2, "precision": 4})
    assert error.value.message_key == "ki.error.size"
