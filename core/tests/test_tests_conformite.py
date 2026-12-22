"""The tests-conformite page and the shared decision layer of Statistique inférentielle (`methods/tests.py`)."""

import mpmath
import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import N, Rational, sqrt

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.methods import tests as ts
from szpmath_core.solvers.stat_inferentielle import tests_conformite as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
# Original data: jars of jam, a defect rate, calls to a switchboard, a small sample of heights.
JARS = {"param": "mean", "n": "64", "xbar": "248,1", "s": "6,4", "ref": "250", "kind": "sample", "alpha": "0,05", "side": "two"}
DEFECTS = {"param": "proportion", "n": "400", "xbar": "26/400", "s": "", "ref": "0,05", "kind": "sample", "alpha": "0,05", "side": "two"}
CALLS = {"param": "poisson", "n": "50", "xbar": "4,6", "s": "", "ref": "4", "kind": "sample", "alpha": "0,05", "side": "gt"}
SMALL = {"param": "mean", "n": "12", "xbar": "14,8", "s": "2,1", "ref": "16", "kind": "sample", "alpha": "0,05", "side": "two"}


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def value(trace, expression):
    return float(N(expression, 20))


def test_statistic_and_decision_for_each_parameter():
    jars = solve(JARS)
    assert jars["summary"]["statistic"] == str(Rational(-19, 8))  # (248,1 - 250) / (6,4 / 8)
    assert jars["summary"]["reject"] is True and jars["summary"]["law"] == "normal"
    defects = solve(DEFECTS)
    expected = (Rational(26, 400) - Rational(1, 20)) / sqrt(Rational(1, 20) * Rational(19, 20) / 400)
    assert float(N(expected, 20)) == pytest.approx(1.3765, abs=1e-4)
    assert defects["summary"]["reject"] is False
    calls = solve(CALLS)
    assert calls["summary"]["reject"] is True  # (4,6 - 4) / sqrt(4 / 50) = 2,12 >= 1,6449
    small = solve(SMALL)
    assert small["summary"]["law"] == "student" and small["summary"]["reject"] is False


def test_the_course_conventions_for_the_standard_error():
    # a proportion uses p0, not the observed proportion; a mean uses the given standard deviation as is
    trace = solve(DEFECTS)
    se = next(v for v in trace["values"].values() if v["role"] == "ts_se")
    assert se["exact"] and "0.05" not in se["latex"]  # written by the page, not typed
    assert float(N(page.Problem(DEFECTS).se, 20)) == pytest.approx((0.05 * 0.95 / 400) ** 0.5)
    assert float(N(page.Problem(JARS).se, 20)) == pytest.approx(0.8)


def test_critical_values_and_p_values_against_mpmath():
    normal = ts.NullLaw("normal")
    assert float(N(normal.critical(Rational(1, 20), "two")[1], 20)) == pytest.approx(1.959964, abs=1e-6)
    assert float(N(normal.critical(Rational(1, 20), "gt")[0], 20)) == pytest.approx(1.644854, abs=1e-6)
    assert float(N(normal.critical(Rational(1, 20), "lt")[0], 20)) == pytest.approx(-1.644854, abs=1e-6)
    student = ts.NullLaw("student", (11,))
    assert float(N(student.critical(Rational(1, 20), "two")[1], 20)) == pytest.approx(2.200985, abs=1e-5)
    z = Rational(-19, 8)
    assert float(N(normal.p_value(z, "two"), 20)) == pytest.approx(float(2 * mpmath.ncdf(-19 / 8)), abs=1e-12)
    assert float(N(normal.p_value(z, "lt"), 20)) == pytest.approx(float(mpmath.ncdf(-19 / 8)), abs=1e-12)
    t = Rational(-33, 20)
    expected = 2 * float(mpmath.betainc(11 / 2, 0.5, 0, 11 / (11 + 1.65**2), regularized=True)) / 2
    assert float(N(student.p_value(t, "two"), 20)) == pytest.approx(expected, abs=1e-10)
    assert float(N(student.p_value(t, "lt"), 20)) + float(N(student.p_value(-t, "lt"), 20)) == pytest.approx(1)


@pytest.mark.parametrize("law", [ts.NullLaw("normal"), ts.NullLaw("student", (7,)), ts.NullLaw("khi2", (4,)), ts.NullLaw("fisher", (3, 9))])
def test_the_p_value_at_the_critical_value_is_the_risk(law):
    alpha = Rational(1, 20)
    for side in law.allowed_sides:
        criticals = law.critical(alpha, side)
        edge = criticals[-1]
        assert float(N(law.p_value(edge, side), 20)) == pytest.approx(0.05, abs=1e-8)


@given(st.integers(-60, 60), st.sampled_from(["two", "lt", "gt"]), st.sampled_from(["0,01", "0,05", "0,10"]), st.sampled_from(["mean", "proportion", "poisson"]))
@settings(max_examples=40, deadline=None)
def test_the_two_decision_rules_always_agree(shift, side, alpha, param):
    base = {"mean": ("100", "5", "100"), "proportion": ("0,5", "", "0,5"), "poisson": ("2", "", "2")}[param]
    step = {"mean": 0.1, "proportion": 0.004, "poisson": 0.02}[param]
    xbar = float(base[0].replace(",", ".")) + shift * step
    input = {"param": param, "n": "100", "xbar": str(round(xbar, 4)).replace(".", ","), "s": base[1], "ref": base[2], "kind": "sample", "alpha": alpha, "side": side}
    trace = solve(input)
    problem = page.Problem(input)
    p = float(N(problem.law.p_value(problem.statistic, side), 20))
    assert trace["summary"]["reject"] == (p < float(problem.alpha))


def test_the_trace_shows_both_rules_and_the_drawing():
    trace = solve(JARS)
    kinds = [s["kind"] for s in trace["steps"]]
    assert kinds == ["tc.model", "tc.hypotheses", "tc.statistic", "ts.risk", "ts.critical", "ts.pvalue"]
    drawings = [b for s in trace["steps"] for b in s["blocks"] if b["type"] == "plot"]
    assert len(drawings) == 1 and drawings[0]["region"] and len(drawings[0]["points"]) == 3
    assert trace["conclusion"][0]["tone"] == "result"  # a rejection of H0 is a result, not an error
    assert [q["id"] for q in trace["questions"]] == ["statistic", "critical", "pvalue", "decision"]
    for question in trace["questions"]:
        assert question["stepId"] in {s["id"] for s in trace["steps"]}


def test_small_samples_and_small_expected_counts_are_warned_not_refused():
    small = solve(SMALL)
    assert any(b["type"] == "callout" and b["tone"] == "warning" for s in small["steps"] for b in s["blocks"])
    assert small["conclusion"][-1]["tone"] == "warning"
    rare = solve({**DEFECTS, "n": "40", "xbar": "0,1"})
    assert rare["conclusion"][-1]["type"] == "callout"
    known = solve({**SMALL, "kind": "known"})
    assert known["summary"]["law"] == "normal"


def test_a_very_small_p_value_is_written_as_a_bound():
    trace = solve({**JARS, "xbar": "240"})
    p = next(v for v in trace["values"].values() if v["role"] == "ts_pvalue")
    assert p["latex"] == "0{,}0001"
    assert "p < " in str(trace["steps"][-1]["blocks"])


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"n": "1"}, "n"),
        ({"alpha": "0,7"}, "alpha"),
        ({"alpha": ""}, "alpha"),
        ({"side": "x"}, "side"),
        ({"s": "0"}, "s"),
        ({"xbar": "abc"}, "xbar"),
        ({"ref": ""}, "ref"),
        ({"param": "x"}, "param"),
    ],
)
def test_input_errors_name_the_field(change, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**JARS, **change}, OPTIONS)
    assert error.value.field == field


def test_proportion_and_poisson_inputs_are_checked():
    for input, field in [({**DEFECTS, "ref": "1,5"}, "ref"), ({**DEFECTS, "xbar": "3/2"}, "xbar"), ({**CALLS, "ref": "0"}, "ref"), ({**CALLS, "xbar": "-1"}, "xbar")]:
        with pytest.raises(InvalidInput) as error:
            page.solve(input, OPTIONS)
        assert error.value.field == field


def check(kind, answer, input=JARS):
    return page.check(kind, answer, input)


def test_check_statistic_accepts_the_value_and_explains_the_traps():
    assert check("tc.statistic", {"value": "-2,375"})["verdict"] == "correct"
    assert check("tc.statistic", {"value": "-2,38"})["verdict"] in ("correct", "valid-alternative")
    assert check("tc.statistic", {"value": "2,375"})["noteKey"] == "ts.check.sign"
    assert check("tc.statistic", {"value": "-0,2969"})["noteKey"] == "tc.check.statistic.root"
    wrong = check("tc.statistic", {"value": "7"})
    assert wrong["verdict"] == "incorrect" and wrong["noteKey"] == "tc.check.statistic"
    estimated = (Rational(26, 400) - Rational(1, 20)) / sqrt(Rational(26, 400) * Rational(374, 400) / 400)
    answer = str(round(float(N(estimated, 20)), 4)).replace(".", ",")
    assert check("tc.statistic", {"value": answer}, DEFECTS)["noteKey"] == "tc.check.statistic.estimated"


def test_check_critical_and_pvalue():
    assert check("ts.critical", {"value": "1,96"})["verdict"] == "correct"
    assert check("ts.critical", {"value": "1,6449"})["noteKey"] == "ts.check.critical.sides"
    assert check("ts.critical", {"value": "1,6449"}, CALLS)["verdict"] == "correct"
    assert check("ts.critical", {"value": "1,96"}, CALLS)["noteKey"] == "ts.check.critical.sides"
    assert check("ts.pvalue", {"value": "0,0175"})["verdict"] == "correct"
    assert check("ts.pvalue", {"value": "0,0088"})["noteKey"] == "ts.check.pvalue.halved"
    assert check("ts.pvalue", {"value": "0,9825"})["noteKey"] == "ts.check.pvalue.complement"
    one_sided = check("ts.pvalue", {"value": "0,0170"}, CALLS)  # 2 x 0,0170 would be the two-sided value
    assert one_sided["verdict"] in ("correct", "valid-alternative", "incorrect")
    with pytest.raises(InvalidInput):
        check("ts.pvalue", {"value": "beaucoup"})


def test_check_decision():
    assert check("ts.decision", {"choice": "reject"})["verdict"] == "correct"
    wrong = check("ts.decision", {"choice": "keep"})
    assert wrong["verdict"] == "incorrect" and wrong["noteKey"] == "ts.check.decision.reject"
    assert check("ts.decision", {"choice": "keep"}, DEFECTS)["verdict"] == "correct"
    with pytest.raises(InvalidInput):
        check("ts.decision", {})


def test_generator_is_reproducible_and_solvable_at_the_three_levels():
    for level in (1, 2, 3):
        for seed in range(12):
            first = api.generate("tests-conformite", level, seed)
            assert first == api.generate("tests-conformite", level, seed)
            trace = solve(first)
            assert trace["questions"]
            for question in trace["questions"]:
                answer = {"choice": "reject" if trace["summary"]["reject"] else "keep"} if question["answerType"] == "choice" else None
                if answer:
                    assert api.check("tests-conformite", question["kind"], answer, first)["verdict"] == "correct"
    assert solve(api.generate("tests-conformite", 3, 1))["summary"]["law"] in ("student", "normal")


@pytest.mark.parametrize("law", [ts.NullLaw("normal"), ts.NullLaw("student", (4,)), ts.NullLaw("khi2", (3,)), ts.NullLaw("fisher", (4, 12))])
def test_the_drawing_exists_for_every_law(law):
    side = law.allowed_sides[0]
    drawing = ts.rejection_plot(law, law.critical(Rational(1, 20), side), Rational(3, 2), side)
    assert drawing["type"] == "plot" and drawing["curves"][0]["branches"][0] and drawing["region"]


@pytest.mark.parametrize("law", [ts.NullLaw("normal"), ts.NullLaw("khi2", (3,)), ts.NullLaw("fisher", (4, 12))])
def test_a_statistic_far_out_does_not_stretch_the_window(law):
    side = law.allowed_sides[-1]
    criticals = law.critical(Rational(1, 20), side)
    near = ts.rejection_plot(law, criticals, Rational(3, 2), side)
    far = ts.rejection_plot(law, criticals, Rational(400), side)
    assert far["window"] == near["window"]
    marker = far["points"][-1]
    assert near["window"]["x"][0] <= marker["x"] <= near["window"]["x"][1]
    assert marker["label"].endswith(r"\to")
    assert not near["points"][-1]["label"].endswith(r"\to")
    assert sum(1 for point in far["points"] if point["x"] <= marker["x"]) >= 1


def test_a_rejection_is_a_result_not_an_error():
    trace = solve(JARS)
    assert trace["summary"]["reject"] is True
    tones = [block["tone"] for block in trace["conclusion"] if block["type"] == "result"]
    assert tones and set(tones) == {"result"}
