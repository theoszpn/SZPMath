"""Matrice de confusion: valid traces, metrics cross-checked against their definitions,
practice checks and generator. Data are original."""

import json

import pytest
from conftest import ROOT, assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.modeles_apprentissage import matrice_confusion as page

OPTIONS = {"locale": "fr", "rounding": 2, "precision": 4}
COUNTS = {"mode": "effectifs", "counts": {"vn": "50", "fp": "10", "fn": "5", "vp": "35"}}
PROBABILITIES = {"mode": "probabilites", "data": [["1", "0,9"], ["0", "0,5"], ["", ""], ["1", "0,2"], ["0", "0,1"]], "threshold": "0,5"}
ONE_CLASS = {"mode": "classes", "data": [["0", "0"], ["0", "0"]]}
EXAMPLES = json.loads((ROOT / "app/content/fr/examples/matrice-confusion.json").read_text(encoding="utf-8"))


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


@pytest.mark.parametrize("input", [COUNTS, PROBABILITIES, ONE_CLASS, *[example["input"] for example in EXAMPLES]])
def test_every_case_gives_a_valid_trace_with_consistent_metrics(input):
    summary = solve(input)["summary"]
    m = {k: None if v is None else Rational(v) for k, v in summary["metrics"].items()}
    assert m["exactitude"] + m["erreur"] == 1
    for first, other in (("rappel", "tfn"), ("specificite", "tfp")):
        assert m[first] is None or m[first] + m[other] == 1
    if m["precision"] and m["rappel"]:
        assert m["f1"] == 2 / (1 / m["precision"] + 1 / m["rappel"])


def test_the_counts_the_steps_and_the_questions():
    trace = solve(PROBABILITIES)
    assert trace["summary"]["counts"] == {"VN": 1, "FP": 1, "FN": 1, "VP": 1}
    assert [step["kind"] for step in trace["steps"]] == ["mc.classify", "mc.matrix", "mc.metrics", "mc.checks", "mc.baseline", "mc.reading"]
    assert [q["id"] for q in trace["questions"]] == ["counts", "accuracy", "precision", "recall"]
    assert [q["id"] for q in solve(COUNTS)["questions"]] == ["accuracy", "precision", "recall"]
    never = solve(ONE_CLASS)
    assert never["summary"]["metrics"]["precision"] is None and [q["id"] for q in never["questions"]] == ["counts", "accuracy"]


@pytest.mark.parametrize("input, field", [
    ({"mode": "effectifs", "counts": {"vn": "1", "fp": "1,5", "fn": "1", "vp": "1"}}, "counts.fp"),
    ({"mode": "effectifs", "counts": {"vn": "0", "fp": "0", "fn": "0", "vp": "0"}}, "counts.vn"),
    ({"mode": "classes", "data": [["", ""], ["1", "2"]]}, "data.1.1"),
    ({"mode": "probabilites", "data": [["1", "1,2"]], "threshold": "0,5"}, "data.0.1"),
    ({**PROBABILITIES, "threshold": "0"}, "threshold"),
])
def test_invalid_inputs_name_the_field(input, field):
    with pytest.raises(InvalidInput) as error:
        page.solve(input, OPTIONS)
    assert error.value.field == field


def test_check_accepts_the_reference_and_explains_slips():
    verdict = lambda kind, value: page.check(kind, {"value": value}, COUNTS)
    assert verdict("mc.accuracy", "0,85")["verdict"] == "correct"
    assert verdict("mc.accuracy", "0,86")["verdict"] == "valid-alternative"
    assert verdict("mc.accuracy", "85")["noteKey"] == "mc.check.percent"
    assert verdict("mc.precision", "0,875")["noteKey"] == "mc.check.gave.recall"
    assert verdict("mc.recall", "0,88")["verdict"] == "correct"
    counts = lambda values: page.check("mc.counts", {"values": values}, PROBABILITIES)
    assert counts({"vn": "1", "fp": "1", "fn": "1", "vp": "1"})["verdict"] == "correct"
    assert counts({"vn": "2", "fp": "1", "fn": "1", "vp": "1"})["noteKey"] == "mc.check.counts.total"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generate_is_reproducible_and_solvable(level):
    for seed in range(8):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        assert solve(exercise)["questions"][0]["id"] == "counts"


@settings(max_examples=25, deadline=None)
@given(st.lists(st.integers(0, 30), min_size=4, max_size=4).filter(any))
def test_any_counts_agree_with_the_definitions(values):
    counts = dict(zip(["vn", "fp", "fn", "vp"], map(str, values), strict=True))
    vn, fp, fn, vp = values
    m = solve({"mode": "effectifs", "counts": counts})["summary"]["metrics"]
    assert Rational(m["exactitude"]) == Rational(vp + vn, sum(values))
    assert (m["precision"] is None) == (vp + fp == 0)
    if vp + fn:
        assert Rational(m["rappel"]) == Rational(vp, vp + fn)
