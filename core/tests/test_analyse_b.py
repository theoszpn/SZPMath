"""Analyse B: limites, continuité, descente de gradient, plusieurs variables, points critiques."""

import itertools
import json
from pathlib import Path

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, Symbol, limit, srepr, sympify

from szpmath_core.api import check, generate, solve
from szpmath_core.errors import InvalidInput

EXAMPLES = Path(__file__).resolve().parents[2] / "app/content/fr/examples"
PAGES = ("limites", "continuite", "descente-gradient", "plusieurs-variables", "points-critiques")


def run(page, **input):
    trace = solve(page, input)
    assert_valid_trace(trace)
    return trace


@pytest.mark.parametrize("page", PAGES)
def test_built_in_examples(page):
    for example in json.loads((EXAMPLES / f"{page}.json").read_text(encoding="utf-8")):
        assert_valid_trace(solve(page, example["input"]))


def exercises(page, exercise):
    if page == "continuite":
        return [exercise, {**exercise, "task": "tvi"}]
    if page == "descente-gradient":
        return [{**exercise, "task": "one"}, {**exercise["newton"], "task": "newton"}, {**exercise["two"], "task": "two"}]
    if page == "points-critiques":
        return [{"task": "two", "f": exercise["f"]}, {"task": "three", "f": exercise["three"]}, {"task": "rectangle", **exercise["rectangle"]}]
    return [exercise]


@pytest.mark.parametrize("page", PAGES)
@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_solvable(page, level):
    for seed in range(4):
        exercise = generate(page, level, seed)
        assert exercise == generate(page, level, seed)
        for variant in exercises(page, exercise):
            assert_valid_trace(solve(page, variant))


# ---------- limites ----------


@pytest.mark.parametrize(
    ("f", "a", "technique"),
    [
        ("x^2 + 3x", "2", "substitution"),
        ("(x^2 - 25)/(x - 5)", "5", "factorisation"),
        ("(sqrt(x + 4) - 2)/x", "0", "conjugue"),
        ("sin(7x)/x", "0", "variable"),
        ("(exp(3x) - 1)/x", "0", "hopital"),
        ("(4x^2 - x)/(2x^2 + 9)", "+inf", "degres"),
        ("1/(x + 3)", "-3", "signe"),
        ("ln(x)/x", "+inf", "hopital"),
    ],
)
def test_limit_technique_and_value(f, a, technique):
    trace = run("limites", f=f, a=a)
    assert trace["summary"]["techniques"] == [technique]


@settings(max_examples=20, deadline=None)
@given(st.integers(-5, 5), st.integers(-5, 5).filter(bool), st.integers(1, 4))
def test_factorised_limit_matches_sympy(a, b, k):
    x = Symbol("x", real=True)
    trace = run("limites", f=f"({k}*(x - ({a}))*(x + ({b})))/(x - ({a}))", a=str(a))
    assert sympify(trace["summary"]["values"]["-"]) == limit(k * (x + b), x, a)


def test_one_sided_and_missing_limits():
    assert run("limites", f="x + 2", g="x^2", a="1")["summary"]["status"] == "different"
    assert run("limites", f="x + 2", g="3x", a="1")["summary"]["status"] == "ok"
    assert run("limites", f="sin(x)", a="+inf")["summary"]["status"] == "none"
    with pytest.raises(InvalidInput):
        solve("limites", {"f": "ln(x)", "a": "-3"})


def test_limit_checks():
    context = {"f": "(x^2 - 25)/(x - 5)", "a": "5"}
    assert check("limites", "lm.form", {"choice": "zero_zero"}, context)["verdict"] == "correct"
    assert check("limites", "lm.technique", {"choice": "hopital"}, context)["verdict"] == "valid-alternative"
    assert check("limites", "lm.limit", {"value": "10"}, context)["verdict"] == "correct"
    assert check("limites", "lm.limit", {"value": "0"}, context)["verdict"] == "incorrect"


# ---------- continuité ----------


@pytest.mark.parametrize(
    ("f2", "at1", "v1", "nature"),
    [("2x - 1", "right", "", "continuous"), ("x + 4", "right", "", "jump"), ("2x - 1", "value", "7", "removable"), ("1/(x - 1)", "left", "", "infinite")],
)
def test_natures_at_a_junction(f2, at1, v1, nature):
    trace = run("continuite", task="pieces", count=2, f1="x^2", f2=f2, a1="1", at1=at1, v1=v1)
    assert trace["summary"]["natures"] == [nature]


def test_constants():
    trace = run("continuite", task="pieces", count=2, f1="k*x - 1", f2="x^2 + 2", a1="3")
    assert trace["summary"]["constants"] == {"k": srepr(Rational(4))}
    assert run("continuite", task="pieces", count=2, f1="k*x^2 + m", f2="5x", a1="2")["summary"]["status"] == "family"
    both = run("continuite", task="pieces", count=3, f1="x", f2="k*x + m", f3="10", a1="1", a2="4")
    assert both["summary"]["constants"] == {"k": srepr(Rational(3)), "m": srepr(Rational(-2))}


def test_holes_and_intermediate_values():
    trace = run("continuite", task="expression", f="(x^2 - 36)/(x - 6)")
    assert [h["nature"] for h in trace["summary"]["holes"]] == ["removable"]
    assert run("continuite", task="tvi", f="x^3 + x - 5", lo="1", hi="2")["summary"]["status"] == "exists"
    assert run("continuite", task="tvi", f="x^2 + 1", lo="0", hi="1")["summary"]["status"] == "nothing"
    assert run("continuite", task="tvi", f="1/(x - 1)", lo="0", hi="2")["summary"]["status"] == "not_continuous"
    context = {"task": "tvi", "f": "x^3 + x - 5", "lo": "1", "hi": "2"}
    assert check("continuite", "ct.images", {"values": {"lo": "-3", "hi": "5"}}, context)["verdict"] == "correct"


# ---------- descente de gradient ----------


@settings(max_examples=20, deadline=None)
@given(st.integers(-4, 4), st.integers(-4, 4), st.integers(1, 9))
def test_descent_follows_the_recurrence(p, start, tenths):
    step = Rational(tenths, 20)
    trace = run("descente-gradient", task="one", f=f"(x - ({p}))^2", x0=str(start), step=f"{tenths}/20", iterations=3)
    points = [sympify(v) for v in trace["summary"]["points"]]
    for before, after in itertools.pairwise(points):
        assert after == before - step * 2 * (before - p)


def test_newton_and_checks():
    trace = run("descente-gradient", task="newton", f="x^2 - 5", x0="2", iterations=2)
    assert [sympify(v) for v in trace["summary"]["points"]] == [2, Rational(9, 4), Rational(161, 72)]
    # Each iteration shows f and f' at the current point before substituting them.
    keys = [b["text"]["key"] for step in trace["steps"] for b in step["blocks"] if b.get("type") == "paragraph"]
    assert keys.count("dsg.iteration.values") == 2
    context = {"task": "newton", "f": "x^2 - 5", "x0": "2", "iterations": 2}
    assert check("descente-gradient", "dsg.x1", {"value": "9/4"}, context)["verdict"] == "correct"
    assert check("descente-gradient", "dsg.x2", {"value": "2,2361"}, context)["verdict"] != "incorrect"
    assert check("descente-gradient", "dsg.x1", {"value": "3"}, context)["verdict"] == "incorrect"
    with pytest.raises(InvalidInput):
        solve("descente-gradient", {"task": "one", "f": "exp(x)", "x0": "0", "step": "0,1"})


# ---------- plusieurs variables ----------


def test_gradient_and_plane():
    trace = run("plusieurs-variables", count=2, f="x^2*y + y^2", a="2", b="1")
    assert [sympify(v) for v in trace["summary"]["gradient"]] == [4, 6]
    context = {"count": 2, "f": "x^2*y + y^2", "a": "2", "b": "1"}
    assert check("plusieurs-variables", "pv.partials", {"values": {"x": "2x*y", "y": "x^2 + 2y"}}, context)["verdict"] == "correct"
    assert check("plusieurs-variables", "pv.plane", {"value": "5 + 4(x-2) + 6(y-1)"}, context)["verdict"] == "correct"
    run("plusieurs-variables", count=3, f="x*y*z", a="1", b="2", c="3")
    run("plusieurs-variables", count=2, f="ln(x + y) - sqrt(y - x)")
    with pytest.raises(InvalidInput):
        solve("plusieurs-variables", {"count": 2, "f": "ln(x + y)", "a": "-1", "b": "0"})


# ---------- points critiques ----------


def natures(**input):
    return [p["nature"] for p in run("points-critiques", **input)["summary"]["points"]]


def test_natures():
    assert natures(task="two", f="x^3 + y^3 - 6x*y") == ["saddle", "min"]
    assert natures(task="two", f="12x + 8y - 2x^2 - y^2") == ["max"]
    assert natures(task="two", f="x^4 + y^4") == ["unknown"]
    assert natures(task="three", f="x^2 + y^2 + z^2 - 4z") == ["min"]
    assert natures(task="three", f="x^2 + y^2 - z^2") == ["saddle"]
    assert run("points-critiques", task="three", f="(x + y)*(x + z)")["summary"]["status"] == "infinite"


def test_rectangle():
    trace = run("points-critiques", task="rectangle", f="x^2 + y^2 - 4x - 4y", x0="0", x1="3", y0="0", y1="5")
    assert sympify(trace["summary"]["max"]) == 5 and sympify(trace["summary"]["min"]) == -8
    context = {"task": "rectangle", "f": "x^2 + y^2 - 4x - 4y", "x0": "0", "x1": "3", "y0": "0", "y1": "5"}
    assert check("points-critiques", "pc.extrema", {"values": {"max": "5", "min": "-8"}}, context)["verdict"] == "correct"


def test_point_checks():
    context = {"task": "two", "f": "x^3 + y^3 - 6x*y"}
    assert check("points-critiques", "pc.point", {"values": {"x": "0", "y": "0"}}, context)["verdict"] == "correct"
    assert check("points-critiques", "pc.hessian", {"matrix": [["12", "-6"], ["-6", "12"]]}, context)["verdict"] == "correct"
    assert check("points-critiques", "pc.nature", {"choice": "min"}, context)["verdict"] == "correct"
