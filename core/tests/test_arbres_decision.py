"""Arbres de décision: valid traces, impurities cross-checked in floating point, the tree,
practice checks and generator. Data are original."""

import json
import math
from itertools import pairwise

import pytest
from conftest import ROOT, assert_valid_trace
from sympy import N, Rational, sympify

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.modeles_apprentissage import arbres_decision as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
SPLIT = {"task": "separation", "criterion": "gini", "parent": ["5", "5"], "children": [["4", "1"], ["1", "4"]]}
PURE = {"task": "separation", "criterion": "entropie", "parent": ["3", "3", "2"], "children": [["3", "0", "0"], ["0", "3", "2"]]}
SAME = {"task": "separation", "criterion": "entropie", "parent": ["4", "4"], "children": [["3", "1"], ["1", "3"]], "second": [["1", "3"], ["3", "1"]]}
XOR = {"task": "arbre", "criterion": "gini", "variables": 2, "data": [["1", "1", "a"], ["2", "2", "a"], ["1", "2", "b"], ["2", "1", "b"]], "observation": ["1", "1"]}
FLAT = {"task": "arbre", "criterion": "entropie", "variables": 1, "data": [["1", "a"], ["1", "b"], ["1", "a"], ["1", "b"]]}
EXAMPLES = json.loads((ROOT / "app/content/fr/examples/arbres-decision.json").read_text(encoding="utf-8"))


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


@pytest.mark.parametrize("input", [SPLIT, PURE, SAME, XOR, FLAT, *[example["input"] for example in EXAMPLES]])
def test_every_case_gives_a_valid_trace(input):
    solve(input)


def test_impurities_and_gains():
    gini = solve(SPLIT)["summary"]
    assert Rational(gini["impurity"]) == Rational(1, 2) and Rational(gini["weighted"][0]) == Rational(8, 25)
    entropy = solve(PURE)["summary"]
    shares = [3 / 8, 3 / 8, 2 / 8]
    assert float(N(sympify(entropy["impurity"]))) == pytest.approx(-sum(q * math.log2(q) for q in shares))
    child = -(3 / 5 * math.log2(3 / 5) + 2 / 5 * math.log2(2 / 5))
    assert float(N(sympify(entropy["weighted"][0]))) == pytest.approx(5 / 8 * child)
    tie = solve(SAME)
    assert tie["summary"]["best"] is None and [q["id"] for q in tie["questions"]] == ["root", "weighted"]


def test_the_tree_and_the_stops():
    trace = solve(EXAMPLES[2]["input"])
    nodes = trace["summary"]["nodes"]
    assert nodes[0]["test"] == [0, "5"]  # x <= 5 leaves a pure left child
    assert trace["summary"]["prediction"] == "Non"
    assert [q["id"] for q in trace["questions"]] == ["root", "weighted", "best", "class"]
    assert len(solve(XOR)["summary"]["nodes"]) == 1  # no threshold lowers the impurity
    assert len(solve(FLAT)["summary"]["nodes"]) == 1


@pytest.mark.parametrize("change, field", [
    ({"children": [["4", "1"], ["2", "4"]]}, "children.1.0"),
    ({"parent": ["5", "-1"]}, "parent.1"),
    ({"children": [["0", "0"], ["5", "5"]]}, "children.0.0"),
])
def test_invalid_inputs_name_the_field(change, field):
    with pytest.raises(InvalidInput) as error:
        page.solve({**SPLIT, **change}, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_reference_and_explains_slips():
    assert page.check("ad.root", {"value": "0,5"}, SPLIT)["verdict"] == "correct"
    assert page.check("ad.root", {"value": "1"}, SPLIT)["noteKey"] == "ad.check.root.other.gini"
    assert page.check("ad.weighted", {"value": "0,32"}, SPLIT)["verdict"] == "correct"
    tree = EXAMPLES[2]["input"]
    best = next(q for q in solve(tree)["questions"] if q["id"] == "best")
    chosen = next(o["id"] for o in best["options"] if o["latex"] == r"x \leq 5")
    assert page.check("ad.best", {"choice": chosen}, tree)["verdict"] == "correct"
    assert page.check("ad.class", {"choice": "0"}, tree)["verdict"] == "correct"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    for seed in range(6):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        assert solve(exercise)["questions"][0]["id"] == "root"


def _trees(trace):
    return [block for step in trace["steps"] for block in step["blocks"] if block["type"] == "tree"]


def test_the_tree_is_drawn_and_the_prediction_path_is_marked():
    trace = solve(XOR)
    plain, followed = _trees(trace)
    summary = {node["name"]: node for node in trace["summary"]["nodes"]}
    # Same nodes as the table of nodes, a parent before its children, one root.
    assert [node["id"] for node in plain["nodes"]] == list(summary)
    assert [node["parent"] for node in plain["nodes"]].count(None) == 1
    seen = set()
    for node in plain["nodes"]:
        assert node["parent"] is None or node["parent"] in seen
        assert node["leaf"] == (summary[node["id"]]["test"] is None)
        assert ("branch" in node) == (node["parent"] is not None)
        seen.add(node["id"])
    # Each box gives its impurity as a value that can be inspected.
    assert all(any("htmlData{v=" in line.get("latex", "") for line in node["lines"]) for node in plain["nodes"])
    assert not any(node.get("marked") for node in plain["nodes"])
    # The marked nodes of the second drawing are a path from the root to a leaf.
    marked = [node for node in followed["nodes"] if node.get("marked")]
    assert marked[0]["parent"] is None and marked[-1]["leaf"]
    assert all(child["parent"] == parent["id"] for parent, child in pairwise(marked))
    assert [step["kind"] for step in trace["steps"] if any(block["type"] == "tree" for block in step["blocks"])] == ["ad.tree", "ad.prediction"]


def test_no_observation_no_marked_path_and_a_separation_has_no_tree():
    assert len(_trees(solve(FLAT))) == 1
    assert _trees(solve(SPLIT)) == []
