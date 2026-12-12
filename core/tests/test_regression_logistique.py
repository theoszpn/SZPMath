"""Régression logistique: valid traces, values cross-checked against a direct computation,
practice checks and generator. Data are original."""

import json
import math

import pytest
from conftest import ROOT, assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import N, sympify

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.modeles_apprentissage import regression_logistique as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
ONE = {"variables": 1, "coefficients": ["-6", "2"], "data": [["1", "0"], ["2", "1"], ["3", "1"], ["4", "0"], ["5", "1"]], "threshold": "0,5", "predict": ["9"]}
TWO = {"variables": 2, "coefficients": ["-4", "1", "0,5"], "data": [["1", "2", "0"], ["3", "3", "1"], ["5", "1", "1"], ["2", "1", "0"]], "threshold": "0,7", "predict": ["3", "2"]}
FLAT = {"variables": 1, "coefficients": ["0", "0"], "data": [["1", "0"], ["", ""], ["2", "1"]], "threshold": "0,5", "predict": []}
VERTICAL = {"variables": 2, "coefficients": ["-3", "1", "0"], "data": [["1", "2", "0"], ["4", "3", "1"]], "threshold": "0,5", "predict": []}
ALL_ZERO_CLASS = {"variables": 1, "coefficients": ["-20", "1"], "data": [["1", "0"], ["2", "0"]], "threshold": "0,5", "predict": []}
EXAMPLES = json.loads((ROOT / "app/content/fr/examples/regression-logistique.json").read_text(encoding="utf-8"))


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def direct(input):
    """The same quantities in floating point, straight from the definitions."""
    number = lambda t: float(t.replace(",", "."))
    betas = [number(c) for c in input["coefficients"]]
    rows = [[number(c) for c in row] for row in input["data"] if any(row)]
    s = number(input["threshold"])
    p = [1 / (1 + math.exp(-(betas[0] + sum(b * x for b, x in zip(betas[1:], row[:-1], strict=True))))) for row in rows]
    loss = -sum(math.log(q if row[-1] == 1 else 1 - q) for q, row in zip(p, rows, strict=True)) / len(rows)
    return p, [1 if q >= s - 1e-12 else 0 for q in p], loss


@pytest.mark.parametrize("input", [ONE, TWO, FLAT, VERTICAL, ALL_ZERO_CLASS, *[example["input"] for example in EXAMPLES]])
def test_every_case_gives_a_valid_trace_that_agrees_with_the_definitions(input):
    summary = solve(input)["summary"]
    p, classes, loss = direct(input)
    assert summary["classes"] == classes
    assert [float(N(sympify(v))) for v in summary["probabilities"]] == pytest.approx(p)
    assert float(N(sympify(summary["loss"]))) == pytest.approx(loss)
    assert sum(summary["counts"].values()) == len(p)


def test_the_steps_boundary_and_questions():
    trace = solve(ONE)
    top = [step["kind"] for step in trace["steps"] if step["parentId"] is None]
    assert top == ["rl.model", "rl.scores", "rl.confusion", "rl.logloss", "rl.boundary", "rl.prediction"]
    assert sympify(trace["summary"]["boundary"]["x"]) == 3
    # x = 3 gives p = 0,5 exactly: class 1, and the remark says so.
    assert trace["summary"]["classes"] == [0, 0, 1, 1, 1]
    scores = next(step for step in trace["steps"] if step["kind"] == "rl.scores")
    assert any(block.get("tone") == "remark" for block in scores["blocks"])
    assert [q["id"] for q in trace["questions"]] == ["score", "classes", "counts", "logloss", "boundary"]
    line = solve(TWO)
    assert line["summary"]["boundary"]["kind"] == "line" and line["questions"][-1]["kind"] == "rl.boundary.line"
    assert solve(FLAT)["summary"]["boundary"]["kind"] == "none"
    assert solve(VERTICAL)["summary"]["boundary"]["variable"] == "x_1"
    assert solve(ALL_ZERO_CLASS)["summary"]["counts"]["VN"] == 2


@pytest.mark.parametrize("change, field", [
    ({"data": [["1", "0"], ["", ""], ["2", "2"]]}, "data.2.1"),
    ({"coefficients": ["1", ""]}, "coefficients.1"),
    ({"threshold": "1"}, "threshold"),
    ({"coefficients": ["0", "100"]}, "data.0.0"),
])
def test_invalid_inputs_name_the_field(change, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**ONE, **change}, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_reference_and_explains_slips():
    verdict = lambda kind, answer: page.check(kind, answer, ONE)
    assert verdict("rl.score", {"values": {"z": "-4", "p": "0,02"}})["verdict"] == "correct"
    assert verdict("rl.score", {"values": {"z": "-4", "p": "0,98"}})["noteKey"] == "rl.check.score.sigmoid"
    assert verdict("rl.classes", {"selected": ["2", "3", "4"]})["verdict"] == "correct"
    assert verdict("rl.classes", {"selected": ["3", "4"]})["noteKey"] == "rl.check.classes.missing"
    assert verdict("rl.counts", {"values": {"vn": "1", "fp": "1", "fn": "1", "vp": "2"}})["verdict"] == "correct"
    assert verdict("rl.counts", {"values": {"vn": "1", "fp": "0", "fn": "1", "vp": "2"}})["noteKey"] == "rl.check.counts.total"
    loss = direct(ONE)[2]
    assert verdict("rl.logloss", {"value": f"{loss:.2f}"})["verdict"] == "correct"
    other = round(loss, 2) + (0.01 if round(loss, 2) < loss else -0.01)
    assert verdict("rl.logloss", {"value": f"{other:.2f}"})["verdict"] == "valid-alternative"
    assert verdict("rl.logloss", {"value": f"{loss / math.log(10):.2f}"})["noteKey"] == "rl.check.logloss.log10"
    assert verdict("rl.boundary.point", {"value": "3"})["verdict"] == "correct"
    assert page.check("rl.boundary.line", {"values": {"a": "-2", "b": "9,69"}}, TWO)["verdict"] == "correct"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    for seed in range(8):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        trace = solve(exercise)
        assert trace["questions"][-1]["id"] == "boundary"


@settings(max_examples=15, deadline=None)
@given(st.lists(st.integers(-5, 5), min_size=2, max_size=2), st.lists(st.tuples(st.integers(-5, 5), st.integers(0, 1)), min_size=2, max_size=6))
def test_any_data_agree_with_the_definitions(betas, rows):
    input = {"variables": 1, "coefficients": [str(b) for b in betas], "data": [[str(x), str(y)] for x, y in rows], "threshold": "0,5", "predict": []}
    summary = solve(input)["summary"]
    assert summary["classes"] == direct(input)[1]
    assert float(N(sympify(summary["loss"]))) == pytest.approx(direct(input)[2])
