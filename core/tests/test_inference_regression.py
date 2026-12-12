"""Inférence sur la régression: valid traces, quantiles and statistics cross-checked, practice
checks and generator. Data are original."""

import json
import math

import pytest
from conftest import ROOT, assert_valid_trace
from sympy import Integer, N, Rational

from szpmath_core.errors import InvalidInput
from szpmath_core.methods.quantiles import FisherQuantile, StudentQuantile
from szpmath_core.solvers.modeles_apprentissage import inference_regression as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
LINE = {"variables": 1, "data": [["1", "3"], ["2", "5"], ["3", "7"], ["4", "10"]]}
PERFECT = {"variables": 1, "data": [["1", "3"], ["2", "5"], ["3", "7"]]}
FLAT = {"variables": 1, "data": [["1", "4"], ["2", "4"], ["3", "4"]]}
COLLINEAR = {"variables": 2, "data": [["1", "2", "5"], ["2", "4", "7"], ["3", "6", "8"], ["4", "8", "12"]]}
EXAMPLES = json.loads((ROOT / "app/content/fr/examples/inference-regression.json").read_text(encoding="utf-8"))


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def test_quantiles_agree_with_the_usual_tables():
    for df, t in [(3, 3.182), (5, 2.571), (10, 2.228), (13, 2.160)]:
        assert float(N(StudentQuantile(Rational(975, 1000), Integer(df)), 20)) == pytest.approx(t, abs=5e-4)
    for d1, d2, f in [(1, 4, 7.709), (2, 7, 4.737), (3, 10, 3.708)]:
        assert float(N(FisherQuantile(Rational(95, 100), Integer(d1), Integer(d2)), 20)) == pytest.approx(f, abs=5e-4)


@pytest.mark.parametrize("input", [LINE, PERFECT, FLAT, COLLINEAR, *[example["input"] for example in EXAMPLES]])
def test_every_case_gives_a_valid_trace(input):
    solve(input)


def test_the_statistics_the_decisions_and_the_questions():
    trace = solve(LINE)
    assert [s["kind"] for s in trace["steps"] if s["parentId"] is None] == [
        "ir.estimate", "ir.residuals", "ir.sigma", "ir.errors", "ir.student", "ir.fisher", "ir.correlation", "ir.normality"]
    # y = 0,5 + 2,3 x: SSE = 0,3 and two degrees of freedom.
    assert Rational(trace["summary"]["sigma2"]) == Rational(3, 20)
    assert trace["summary"]["global"] is True and trace["summary"]["decisions"] == [False, True]
    assert [q["id"] for q in trace["questions"]] == ["sigma", "error", "coefficient", "model"]
    assert solve(COLLINEAR)["summary"]["invertible"] is False
    assert [q["id"] for q in solve(PERFECT)["questions"]] == ["sigma"]
    examples = {e["id"]: solve(e["input"]) for e in EXAMPLES}
    assert examples["noise"]["summary"]["global"] is False


def test_too_few_observations_are_refused():
    with pytest.raises(InvalidInput) as error:
        page.solve({"variables": 2, "data": [["1", "2", "3"], ["2", "3", "5"], ["4", "4", "9"]]}, OPTIONS)
    assert error.value.field == "data"


def test_check_accepts_the_reference_and_explains_slips():
    verdict = lambda kind, answer: page.check(kind, answer, LINE)
    assert verdict("ir.sigma", {"value": "0,15"})["verdict"] == "correct"
    assert verdict("ir.sigma", {"value": "0,075"})["noteKey"] == "ir.check.sigma.n"
    error = math.sqrt(0.15 / 5)
    assert verdict("ir.error", {"value": f"{error:.2f}"})["verdict"] == "correct"
    assert verdict("ir.error", {"value": "0,03"})["noteKey"] == "ir.check.error.square"
    assert verdict("ir.coefficient", {"choice": "reject"})["verdict"] == "correct"
    assert verdict("ir.model", {"choice": "keep"})["noteKey"] == "ir.check.model"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    for seed in range(5):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        assert solve(exercise)["questions"][0]["id"] == "sigma"
