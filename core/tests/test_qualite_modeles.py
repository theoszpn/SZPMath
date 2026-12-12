"""Qualité et comparaison de modèles: valid traces, sums cross-checked against a direct
computation, the choice of the model, practice checks and generator. Data are original."""

import json

import pytest
from conftest import ROOT, assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.modeles_apprentissage import qualite_modeles as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
DATA = [["1", "3"], ["2", "5"], ["3", "7"], ["4", "10"]]
TWO = {"variables": 1, "data": DATA, "models": [{"coefficients": ["0,5", "2,3"]}, {"coefficients": ["1", "2"]}], "predict": ["5"]}
CONSTANT = {"variables": 1, "data": [["1", "4"], ["2", "4"]], "models": [{"coefficients": ["4", ""]}]}
NEGATIVE = {"variables": 1, "data": DATA, "models": [{"coefficients": ["20", "-3"]}, {"sse": "1", "count": "1"}], "predict": ["2"]}
EXAMPLES = json.loads((ROOT / "app/content/fr/examples/qualite-modeles.json").read_text(encoding="utf-8"))


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


@pytest.mark.parametrize("input", [TWO, CONSTANT, NEGATIVE, *[example["input"] for example in EXAMPLES]])
def test_every_case_gives_a_valid_trace(input):
    summary = solve(input)["summary"]
    for model, found in zip(input["models"], summary["models"], strict=True):
        if "coefficients" not in model:
            continue
        number = lambda t: Rational(t.replace(",", ".")) if t else 0
        betas = [number(c) for c in model["coefficients"]]
        residuals = [number(row[-1]) - betas[0] - sum(b * number(x) for b, x in zip(betas[1:], row[:-1], strict=True)) for row in input["data"]]
        assert [Rational(e) for e in found["residuals"]] == residuals
        assert Rational(found["sse"]) == sum(e**2 for e in residuals)


def test_the_steps_and_the_choice():
    trace = solve(TWO)
    kinds = [step["kind"] for step in trace["steps"] if step["parentId"] is None]
    per_model = ["qm.fitted", "qm.decomposition", "qm.r2", "qm.metrics", "qm.normal_equation"]
    assert kinds == [*per_model, *per_model, "qm.comparison", "qm.prediction"]
    assert trace["summary"]["kept"] == 1 and trace["summary"]["criterion"] == "sse"
    assert [q["id"] for q in trace["questions"]] == ["residuals", "sse", "r2", "kept"]
    examples = {e["id"]: solve(e["input"])["summary"] for e in EXAMPLES}
    assert examples["fewer"]["criterion"] == "adjusted"
    assert examples["single"]["criterion"] == "single"
    assert solve(NEGATIVE)["summary"]["kept"] == 2  # the kept model has no coefficients: no prediction
    assert solve(NEGATIVE)["summary"]["prediction"] is None
    assert [q["id"] for q in solve(CONSTANT)["questions"]] == ["residuals", "sse"]


@pytest.mark.parametrize("change, field", [
    ({"models": [{"coefficients": ["", "1"]}]}, "models.0.coefficients.0"),
    ({"models": [{"coefficients": ["1", "1"]}, {"sse": "-1"}]}, "models.1.sse"),
    ({"models": [{"coefficients": ["1", "1"]}, {"sse": "1", "count": "7"}]}, "models.1.count"),
])
def test_invalid_inputs_name_the_field(change, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**TWO, **change}, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_reference_and_explains_slips():
    residuals = {"values": {"1": "0,2", "2": "-0,1", "3": "-0,4", "4": "0,3"}}
    assert page.check("qm.residuals", residuals, TWO)["verdict"] == "correct"
    flipped = {"values": {"1": "-0,2", "2": "0,1", "3": "0,4", "4": "-0,3"}}
    assert page.check("qm.residuals", flipped, TWO)["noteKey"] == "qm.check.residuals.sign"
    assert page.check("qm.sse", {"value": "0,3"}, TWO)["verdict"] == "correct"
    assert page.check("qm.r2", {"value": "0,99"}, TWO)["verdict"] == "correct"
    assert page.check("qm.r2", {"value": "0,01"}, TWO)["noteKey"] == "qm.check.r2.ratio"
    assert page.check("qm.kept", {"choice": "1"}, TWO)["verdict"] == "correct"
    assert page.check("qm.kept", {"choice": "2"}, TWO)["noteKey"] == "qm.check.kept.sse"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    for seed in range(6):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        assert solve(exercise)["questions"][0]["id"] == "residuals"


@settings(max_examples=12, deadline=None)
@given(st.integers(-5, 5), st.integers(-5, 5), st.lists(st.tuples(st.integers(-9, 9), st.integers(-9, 9)), min_size=2, max_size=6))
def test_any_model_has_a_consistent_trace(a, b, rows):
    summary = solve({"variables": 1, "data": [[str(x), str(y)] for x, y in rows], "models": [{"coefficients": [str(a), str(b)]}]})["summary"]
    assert Rational(summary["models"][0]["sse"]) == sum((y - a - b * x) ** 2 for x, y in rows)
