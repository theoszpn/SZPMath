"""Classification bayésienne naïve: valid traces, products cross-checked in floating point,
practice checks and generator. Data are original."""

import json
import math

import pytest
from conftest import ROOT, assert_valid_trace
from sympy import N, Rational, sympify

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.modeles_apprentissage import bayes_naif as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
MIXED = {"columns": [{"name": "Colour", "kind": "qualitative"}, {"name": "", "kind": "quantitative"}],
         "data": [["red", "4", "A"], ["red", "6", "A"], ["blue", "5", "A"], ["", "", ""], ["blue", "12", "B"], ["red", "16", "B"]], "observation": ["red", "7"], "divisor": "n-1"}
CONSTANT = {"columns": [{"name": "", "kind": "quantitative"}], "data": [["4", "A"], ["4", "A"], ["5", "B"], ["7", "B"]], "observation": ["5"]}
ZERO = {"columns": [{"name": "", "kind": "qualitative"}], "data": [["u", "A"], ["u", "A"], ["v", "B"], ["v", "B"]], "observation": ["w"]}
EXAMPLES = json.loads((ROOT / "app/content/fr/examples/bayes-naif.json").read_text(encoding="utf-8"))


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


@pytest.mark.parametrize("input", [MIXED, CONSTANT, ZERO, *[example["input"] for example in EXAMPLES]])
def test_every_case_gives_a_valid_trace(input):
    solve(input)


def test_the_products_the_decision_and_the_questions():
    trace = solve(MIXED)
    density = lambda x, m, v: math.exp(-((x - m) ** 2) / (2 * v)) / math.sqrt(2 * math.pi * v)
    expected = [3 / 5 * 2 / 3 * density(7, 5, 1), 2 / 5 * 1 / 2 * density(7, 14, 8)]
    assert [float(N(sympify(p))) for p in trace["summary"]["products"]] == pytest.approx(expected)
    assert trace["summary"]["decision"] == 0
    assert [s["kind"] for s in trace["steps"] if s["parentId"] is None] == ["bn.priors", "bn.frequency", "bn.density", "bn.products", "bn.decision"]
    assert [q["id"] for q in trace["questions"]] == ["priors", "likelihood", "products", "class"]
    assert [q["id"] for q in solve(CONSTANT)["questions"]] == ["priors"]
    zero = solve(ZERO)
    assert zero["summary"]["decision"] is None and [Rational(p) for p in zero["summary"]["products"]] == [0, 0]


@pytest.mark.parametrize("change, field", [
    ({"data": [["red", "4", "A"], ["x_1", "6", "A"], ["blue", "5", "B"], ["red", "2", "B"]]}, "data.1.0"),
    ({"data": [["red", "four", "A"], ["red", "6", "A"], ["blue", "5", "B"], ["red", "2", "B"]]}, "data.0.1"),
    ({"data": [["red", "4", "A"], ["red", "6", "A"], ["blue", "5", "A"], ["red", "2", "A"]]}, "data"),
    ({"observation": ["red", ""]}, "observation.1"),
])
def test_invalid_inputs_name_the_field(change, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**MIXED, **change}, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_reference_and_explains_slips():
    assert page.check("bn.priors", {"values": {"0": "0,6", "1": "0,4"}}, MIXED)["verdict"] == "correct"
    assert page.check("bn.likelihood", {"value": "0,67"}, MIXED)["verdict"] == "correct"
    assert page.check("bn.likelihood", {"value": "0,4"}, MIXED)["noteKey"] == "bn.check.frequency"
    products = [float(N(sympify(p))) for p in solve(MIXED)["summary"]["products"]]
    typed = {str(k): f"{v:.8f}" for k, v in enumerate(products)}
    assert page.check("bn.products", {"values": typed}, MIXED)["verdict"] == "correct"
    assert page.check("bn.products", {"values": {**typed, "1": "0,1"}}, MIXED)["wrong"] == ["1"]
    assert page.check("bn.class", {"choice": "0"}, MIXED)["verdict"] == "correct"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    for seed in range(6):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        assert solve(exercise)["questions"][-1]["id"] == "class"
