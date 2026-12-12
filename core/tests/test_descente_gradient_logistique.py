"""Descente de gradient logistique: valid traces, iterations cross-checked against a floating
point descent, practice checks and generator. Data are original."""

import json
import math

import pytest
from conftest import ROOT, assert_valid_trace
from sympy import N, sympify

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.modeles_apprentissage import descente_gradient_logistique as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
DATA = [["1", "0"], ["2", "0"], ["3", "1"], ["4", "0"], ["5", "1"]]
ONE = {"variables": 1, "data": DATA, "start": [], "alpha": "0,5", "iterations": 3, "final": []}
GIVEN = {"variables": 1, "data": DATA, "start": ["-1", "0,5"], "alpha": "0,2", "iterations": 1, "final": ["-4", "1,2"]}
EXAMPLES = json.loads((ROOT / "app/content/fr/examples/descente-gradient-logistique.json").read_text(encoding="utf-8"))


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def floating(input):
    """The same descent in floating point: the coefficients and the cost after each iteration."""
    number = lambda t: float(t.replace(",", ".")) if t else 0.0
    rows = [[number(c) for c in row] for row in input["data"] if any(row)]
    size = input["variables"] + 1
    betas = [number(c) for c in input.get("start") or []] or [0.0] * size
    alpha = number(input["alpha"])
    probabilities = lambda b: [1 / (1 + math.exp(-(b[0] + sum(c * x for c, x in zip(b[1:], row[:-1], strict=True))))) for row in rows]
    cost = lambda b: -sum(math.log(q if row[-1] == 1 else 1 - q) for q, row in zip(probabilities(b), rows, strict=True)) / len(rows)
    history, costs = [betas], [cost(betas)]
    for _ in range(input["iterations"]):
        p = probabilities(betas)
        gradient = [sum((q - row[-1]) * (1 if j == 0 else row[j - 1]) for q, row in zip(p, rows, strict=True)) / len(rows) for j in range(size)]
        betas = [b - alpha * g for b, g in zip(betas, gradient, strict=True)]
        history.append(betas)
        costs.append(cost(betas))
    return history, costs


@pytest.mark.parametrize("input", [ONE, GIVEN, *[example["input"] for example in EXAMPLES]])
def test_every_case_follows_the_descent(input):
    summary = solve(input)["summary"]
    history, costs = floating(input)
    assert [float(N(sympify(c), 30)) for c in summary["costs"]] == pytest.approx(costs)
    for found, expected in zip(summary["betas"], history, strict=True):
        assert [float(N(sympify(b), 30)) for b in found] == pytest.approx(expected)


def test_the_steps_the_warnings_and_the_questions():
    trace = solve(ONE)
    assert [s["kind"] for s in trace["steps"] if s["parentId"] is None] == ["dg.cost", "dg.iteration", "dg.iteration", "dg.iteration", "dg.summary"]
    assert [q["id"] for q in trace["questions"]] == ["probability", "gradient", "coefficients", "cost"]
    examples = {e["id"]: solve(e["input"]) for e in EXAMPLES}
    assert examples["large"]["summary"]["increased"] == [True]
    assert examples["two"]["summary"]["separable"] and not examples["one"]["summary"]["separable"]
    kinds = [s["kind"] for s in examples["final"]["steps"]]
    assert "dg.final" in kinds and "dg.least_squares" in kinds


@pytest.mark.parametrize("change, field", [
    ({"alpha": "0"}, "alpha"),
    ({"alpha": "1000"}, "alpha"),
    ({"data": [["1", "0"], ["2", "3"]]}, "data.1.1"),
    ({"iterations": 4}, "iterations"),
])
def test_invalid_inputs_name_the_field(change, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**ONE, **change}, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_reference_and_explains_slips():
    verdict = lambda kind, answer: page.check(kind, answer, ONE)
    # From zero: p = 0,5, gradient (0,1; -0,1), coefficients (-0,05; 0,05).
    assert verdict("dg.probability", {"value": "0,5"})["verdict"] == "correct"
    assert verdict("dg.gradient", {"values": {"0": "0,1", "1": "-0,1"}})["verdict"] == "correct"
    assert verdict("dg.gradient", {"values": {"0": "-0,1", "1": "0,1"}})["noteKey"] == "dg.check.gradient.sign"
    assert verdict("dg.gradient", {"values": {"0": "0,5", "1": "-0,5"}})["noteKey"] == "dg.check.gradient.sum"
    assert verdict("dg.coefficients", {"values": {"0": "-0,05", "1": "0,05"}})["verdict"] == "correct"
    assert verdict("dg.coefficients", {"values": {"0": "0,05", "1": "-0,05"}})["noteKey"] == "dg.check.coefficients.sign"
    cost = floating({**ONE, "iterations": 1})[1][1]
    assert verdict("dg.cost", {"value": f"{cost:.2f}"})["verdict"] == "correct"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    for seed in range(5):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        assert solve(exercise)["questions"][0]["id"] == "probability"
