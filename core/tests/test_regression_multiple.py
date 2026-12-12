"""The régression multiple page and the shared layer of its module: valid traces, exact values
cross-checked against SymPy's own least squares, practice checks, generator. Data are original."""

import json

import pytest
from conftest import ROOT, assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Integer, Matrix, Rational, sqrt, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.methods import classification, descriptive
from szpmath_core.methods.decimales import Decimals, grade
from szpmath_core.parsing import parse_table
from szpmath_core.solvers.modeles_apprentissage import regression_multiple as page
from szpmath_core.trace.model import Trace

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
WHOLE = {"variables": 2, "data": [["5", "2", "39"], ["3", "4", "37"], ["3", "1", "33"], ["5", "2", "41"], ["2", "2", "27"], ["4", "3", "41"]], "divisor": "n", "predict": ["4", "2"]}
FRACTIONS = {"variables": 2, "data": [["1", "3", "12"], ["2", "1", "9"], ["4", "2", "15"], ["5", "5", "24"], ["7", "4", "25"], ["3", "6", "20"], ["6", "1", "17"]], "divisor": "n-1", "predict": ["9", "2"]}
ONE = {"variables": 1, "data": [["7", "29"], ["7", "30"], ["9", "38"], ["6", "30"], ["7", "31"]], "divisor": "n", "predict": []}
THREE = {"variables": 3, "data": [["2", "1", "5", "20"], ["3", "2", "4", "26"], ["4", "2", "7", "29"], ["5", "3", "3", "37"], ["6", "3", "6", "39"], ["7", "4", "5", "46"], ["8", "4", "8", "49"], ["9", "5", "4", "57"]],
         "divisor": "n", "predict": ["", "", ""]}
DECIMALS = {"variables": 1, "data": [["1,5", "2,25"], ["2,5", "3"], ["4", "5,5"], ["", ""], ["6", "6,75"]], "divisor": "n", "predict": ["3,5"]}
COLLINEAR = {"variables": 2, "data": [["1", "2", "5"], ["2", "4", "7"], ["3", "6", "8"], ["4", "8", "12"]], "divisor": "n", "predict": []}
EXAMPLES = json.loads((ROOT / "app/content/fr/examples/regression-multiple.json").read_text(encoding="utf-8"))


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def exact(input):
    """Least squares straight from SymPy, on the numbers as the page reads them."""
    problem = page._parse(input)
    x = Matrix([[1, *row[:-1]] for row in problem.rows])
    y = Matrix([[row[-1]] for row in problem.rows])
    return list((x.T * x).LUsolve(x.T * y)), x, y


@pytest.mark.parametrize("input", [WHOLE, FRACTIONS, ONE, THREE, DECIMALS, *[example["input"] for example in EXAMPLES]])
def test_every_case_gives_a_valid_trace_with_the_exact_coefficients(input):
    trace = solve(input)
    beta, x, y = exact(input)
    summary = trace["summary"]
    assert [sympify(c) for c in summary["coefficients"]] == beta
    residuals = y - x * Matrix(beta)
    assert sympify(summary["sse"]) == sum(e**2 for e in residuals)
    assert summary["decomposition"] is True
    assert sympify(summary["sst"]) == sympify(summary["ssr"]) + sympify(summary["sse"])
    assert sum(sympify(e) for e in summary["residuals"]) == 0
    # The residuals of a least squares fit are orthogonal to every column of X.
    assert x.T * residuals == Matrix.zeros(x.cols, 1)


def test_the_steps_follow_the_exercise():
    trace = solve(WHOLE)
    top = [step["kind"] for step in trace["steps"] if step["parentId"] is None]
    assert top == ["rm.describe", "rm.correlation", "rm.matrix_form", "rm.normal", "rm.inverse", "rm.coefficients", "rm.interpretation",
                   "rm.residuals", "rm.decomposition", "rm.metrics", "rm.prediction"]
    inverse = next(step for step in trace["steps"] if step["kind"] == "rm.inverse")
    kinds = [next(s for s in trace["steps"] if s["id"] == child)["kind"] for child in inverse["children"]]
    assert kinds == ["inv.determinant", "inv.comatrix", "inv.divide"]
    assert [q["id"] for q in trace["questions"]] == ["xtx", "coefficients", "fit", "prediction"]
    assert [sympify(c) for c in trace["summary"]["coefficients"]] == [17, 4, 2]
    assert sympify(trace["summary"]["prediction"]) == 37
    assert [q["id"] for q in solve(ONE)["questions"]][-1] == "rmse"
    assert [phase["id"] for phase in solve(ONE)["phases"]] == ["description", "estimation", "quality"]


def test_numbers_are_written_in_decimals_and_keep_their_exact_value():
    trace = solve(FRACTIONS)
    values = trace["values"].values()
    r2 = next(v for v in values if v["role"] == "r2")
    assert sympify(r2["exact"]).is_Rational and r2["approx"] == r2["latex"] and "{,}" in r2["latex"]
    assert len(r2["latex"].split("{,}")[1]) == 2
    fitted = next(v for v in values if v["role"] == "fitted" and "approx" in v)
    assert len(fitted["latex"].split("{,}")[1]) == 4
    # Data typed with a decimal comma are exact and shown as typed, in the matrices too.
    trace = solve(DECIMALS)
    assert trace["summary"]["n"] == 4
    data = [v["latex"] for v in trace["values"].values() if v["role"] == "data"]
    assert "1{,}5" in data and "2{,}25" in data
    form = next(step for step in trace["steps"] if step["kind"] == "rm.matrix_form")
    x = next(item for block in form["blocks"] if block["type"] == "matrices" for item in block["items"] if item["kind"] == "matrix" and len(item["rows"][0]) == 2)
    assert x["rows"][0] == ["1", "1{,}5"]


def test_the_divisor_changes_the_variance_and_nothing_else():
    by_n, by_n1 = solve({**FRACTIONS, "divisor": "n"}), solve(FRACTIONS)
    assert by_n["summary"]["coefficients"] == by_n1["summary"]["coefficients"] and by_n["summary"]["r2"] == by_n1["summary"]["r2"]
    variance = lambda trace: sympify(next(v for v in trace["values"].values() if v["role"] == "variance")["exact"])
    assert variance(by_n) * 7 == variance(by_n1) * 6
    correlation = lambda trace: [v["latex"] for v in trace["values"].values() if v["role"] == "correlation"]
    assert correlation(by_n) == correlation(by_n1)


def test_redundant_variables_and_extrapolation_are_pointed_out():
    keys = lambda trace: {block["text"]["key"] for step in trace["steps"] for block in step["blocks"] if "text" in block}
    assert "rm.correlation.redundant" in keys(solve(THREE))
    assert "rm.correlation.distinct" in keys(solve(WHOLE)) and "rm.prediction.inside" in keys(solve(WHOLE))
    assert "rm.prediction.outside" in keys(solve(FRACTIONS))
    assert "ma.inverse.given" in keys(solve(THREE)) and "rm.alternative.2" in keys(solve(WHOLE))


def test_a_matrix_that_cannot_be_inverted_is_a_result():
    trace = solve(COLLINEAR)
    assert trace["summary"]["invertible"] is False
    assert trace["conclusion"][0]["text"]["key"] == "rm.conclusion.singular"
    assert [q["id"] for q in trace["questions"]] == ["xtx"]


def test_invalid_inputs_name_their_field():
    for input, field in [
        ({**WHOLE, "variables": 4}, "variables"),
        ({**WHOLE, "divisor": "m"}, "divisor"),
        ({**WHOLE, "data": [["1", "2", "3"], ["1", "a", "3"], ["2", "2", "2"]]}, "data.1.1"),
        ({**WHOLE, "data": [["1", "2", "3"], ["1", "", "3"], ["2", "2", "2"]]}, "data.1.1"),
        ({**WHOLE, "data": [["1", "2", "3"], ["1", "5", "3"]]}, "data"),
        ({**WHOLE, "predict": ["3", "x"]}, "predict.1"),
    ]:
        with pytest.raises(InvalidInput) as error:
            page.solve(input, OPTIONS)
        assert error.value.field == field


def test_check_accepts_the_reference_a_rounded_answer_and_explains_mistakes():
    xtx = [["6", "22", "14"], ["22", "88", "51"], ["14", "51", "38"]]
    assert page.check("rm.xtx", {"matrix": xtx}, WHOLE)["verdict"] == "correct"
    wrong = [row[:] for row in xtx]
    wrong[0][0] = "5"
    assert page.check("rm.xtx", {"matrix": wrong}, WHOLE) == {"verdict": "incorrect", "noteKey": "rm.check.xtx.corner", "params": {}, "wrong": ["0,0"]}
    wrong = [row[:] for row in xtx]
    wrong[1][2] = "52"
    assert page.check("rm.xtx", {"matrix": wrong}, WHOLE)["noteKey"] == "rm.check.xtx.symmetric"
    assert page.check("rm.coefficients", {"values": {"0": "17", "1": "4", "2": "2"}}, WHOLE)["verdict"] == "correct"
    assert page.check("rm.coefficients", {"values": {"0": "2", "1": "4", "2": "17"}}, WHOLE)["noteKey"] == "rm.check.coefficients.order"
    assert page.check("rm.coefficients", {"values": {"0": "17", "1": "3", "2": "2"}}, WHOLE)["wrong"] == ["1"]
    beta = exact(FRACTIONS)[0]
    rounded = {str(j): str(round(float(b), 2)).replace(".", ",") for j, b in enumerate(beta)}
    assert page.check("rm.coefficients", {"values": rounded}, FRACTIONS)["verdict"] == "correct"
    as_fractions = {str(j): str(b) for j, b in enumerate(beta)}
    assert page.check("rm.coefficients", {"values": as_fractions}, FRACTIONS)["verdict"] == "correct"
    near = {**rounded, "0": str(round(float(beta[0]) + 0.01, 2))}
    assert page.check("rm.coefficients", {"values": near}, FRACTIONS) == {"verdict": "valid-alternative", "noteKey": "ma.check.rounding", "params": {}}
    summary = solve(WHOLE)["summary"]
    sse, ssr, r2 = (sympify(summary[name]) for name in ("sse", "ssr", "r2"))
    assert page.check("rm.fit", {"values": {"sse": str(sse), "r2": str(round(float(r2), 2))}}, WHOLE)["verdict"] == "correct"
    assert page.check("rm.fit", {"values": {"sse": str(ssr), "r2": str(round(float(r2), 2))}}, WHOLE)["noteKey"] == "rm.check.fit.ssr"
    assert page.check("rm.prediction", {"value": "37"}, WHOLE)["verdict"] == "correct"
    assert page.check("rm.prediction", {"value": "44"}, WHOLE) == {"verdict": "incorrect", "noteKey": "rm.check.prediction", "params": {}, "wrong": ["value"]}
    rmse = sympify(solve(ONE)["summary"]["rmse"])
    assert page.check("rm.rmse", {"value": f"{float(rmse):.2f}"}, ONE)["verdict"] == "correct"
    with pytest.raises(InvalidInput):
        page.check("rm.prediction", {"value": "abc"}, WHOLE)
    with pytest.raises(InvalidInput):
        page.check("rm.coefficients", {"values": {}}, COLLINEAR)
    assert api.check(page.PAGE, "rm.prediction", {"value": "37"}, WHOLE)["verdict"] == "correct"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    for seed in range(8):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        trace = solve(exercise)
        coefficients = [sympify(c) for c in trace["summary"]["coefficients"]]
        if level < 3:
            assert all(c.is_integer for c in coefficients) and all(sympify(e).is_integer for e in trace["summary"]["residuals"])
        assert trace["questions"][-1]["id"] == "prediction"


@settings(max_examples=25, deadline=None)
@given(st.lists(st.tuples(st.integers(-9, 9), st.integers(-9, 9), st.integers(-20, 20)), min_size=4, max_size=7))
def test_any_data_agree_with_sympy(rows):
    input = {"variables": 2, "data": [[str(c) for c in row] for row in rows], "divisor": "n", "predict": ["1", "1"]}
    trace = solve(input)
    beta = exact(input)[0] if trace["summary"]["invertible"] else None
    assert trace["summary"]["invertible"] == ((Matrix([[1, a, b] for a, b, _ in rows]).rank()) == 3)
    if beta is not None:
        assert [sympify(c) for c in trace["summary"]["coefficients"]] == beta


# ----- the shared layer of the module -----

def test_decimals_round_as_taught_and_keep_exact_writings():
    dec = Decimals(OPTIONS)
    assert dec.rounded(Rational(1, 8), final=True) == ("0{,}13", False)
    assert dec.rounded(Rational(-1, 8), final=True) == ("-0{,}13", False)
    assert dec.rounded(Rational(28, 5), final=True) == ("5{,}6", True)
    assert dec.rounded(Integer(72)) == ("72", True)
    assert dec.rounded(sqrt(2)) == ("1{,}4142", False)
    assert dec.exact(Rational(3, 2)) == "1{,}5" and dec.exact(Rational(1, 3)) == r"\frac{1}{3}"
    assert dec.tail(Rational(5, 3), True) == r"= \frac{5}{3} \approx 1{,}67" and dec.tail(Integer(8)) == "= 8"
    assert dec.compare(Rational("0.47"), Rational(469, 1000)) == "correct"
    assert dec.compare(Rational("0.472"), Rational(469, 1000)) == "correct"
    assert dec.compare(Rational("0.46"), Rational(469, 1000)) == "close"
    assert dec.compare(Rational("0.5"), Rational(469, 1000)) == "wrong"
    assert grade(dec, {"a": "0,47", "b": "1/3"}, {"a": Rational(469, 1000), "b": Rational(1, 3)}) == ("correct", [])
    assert grade(dec, {"a": "0,46", "b": "2"}, {"a": Rational(469, 1000), "b": Rational(1, 3)}) == ("incorrect", ["b"])


def test_parse_table_skips_empty_rows_and_names_bad_cells():
    assert parse_table([["1", "2,5"], ["", ""], ["3/4", "-2"]], 2) == [[1, Rational(5, 2)], [Rational(3, 4), -2]]
    with pytest.raises(InvalidInput) as error:
        parse_table([["1", "2"], ["", ""], ["x", "2"]], 2)
    assert error.value.field == "data.2.0"
    with pytest.raises(InvalidInput):
        parse_table([["1", "2"]], 2)


def test_descriptive_statistics_with_both_divisors():
    dec = Decimals(OPTIONS)
    trace = Trace("test", {})
    a, b = descriptive.columns(trace, dec, ["x", "y"], [[Integer(2), Integer(1)], [Integer(4), Integer(3)], [Integer(9), Integer(7)]])
    step = trace.step("test")
    stats = descriptive.describe(step, dec, [a, b], "n")
    assert stats["x"]["mean"].value == 5 and stats["x"]["variance"].value == Rational(26, 3)
    assert descriptive.variance(step, dec, a, Integer(5), "n-1").value == 13
    r = descriptive.correlations(step, dec, [a, b], stats)[("x", "y")]
    assert abs(float(r.value) - 0.99862) < 1e-4
    assert trace.values[r.id]["derivation"].startswith("r_{xy}")


def test_classification_methods_on_a_small_model():
    dec = Decimals(OPTIONS)
    trace = Trace("test", {})
    x, y = descriptive.columns(trace, dec, ["x", "y"], [[Integer(1), Integer(0)], [Integer(2), Integer(1)], [Integer(3), Integer(0)], [Integer(5), Integer(1)]])
    step = trace.step("test")
    out = classification.scores(step, dec, [Integer(-4), Integer(2)], [x], y)
    # A score of exactly 0 gives p = 0,5 and class 1.
    assert [s.value for s in out.z] == [-2, 0, 2, 6] and out.p[1].value == Rational(1, 2)
    assert out.classes == [0, 1, 1, 1] and out.labels == ["VN", "VP", "FP", "VP"]
    tally = classification.counts(out.labels)
    assert tally == {"VN": 1, "FP": 1, "FN": 0, "VP": 2}
    ids = classification.confusion(step, dec, tally)
    metrics = classification.metrics(step, dec, tally, ids, ("exactitude", "precision", "rappel", "specificite", "f1"))
    assert [metrics[name].value for name in ("exactitude", "precision", "rappel", "specificite", "f1")] == [Rational(3, 4), Rational(2, 3), 1, Rational(1, 2), Rational(4, 5)]
    assert classification.metric({"VN": 3, "FP": 0, "FN": 2, "VP": 0}, "precision") is None
    loss = classification.log_loss(step, dec, y, out.p)
    assert abs(float(loss.value) - 0.73743) < 1e-4
    assert trace.values[loss.id]["latex"] == "0{,}74"
    blocks = [block["type"] for block in step.blocks]
    assert blocks.count("table") == 4
