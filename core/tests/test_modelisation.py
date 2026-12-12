"""The modelling page: valid traces, the programme it assembles, input errors, practice checks, generator."""

import json
from pathlib import Path

import pytest
from conftest import LOCALE, assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Rational, symbols, sympify

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.optimisation import modelisation as page
from szpmath_core.solvers.optimisation import programmation_lineaire

OPTIONS = {"locale": "fr", "rounding": 2}
EXAMPLES = {
    e["id"]: e["input"]
    for e in json.loads((Path(__file__).resolve().parents[2] / "app/content/fr/examples/modelisation.json").read_text(encoding="utf-8"))
}
POTTERY, CANDLES, FERTILISER = EXAMPLES["pottery"], EXAMPLES["candles"], EXAMPLES["fertiliser"]


def data(gain=("4", "6"), resources=(("Argile", ("1", "2"), "<=", "12"),), sense="max", **more):
    return {
        "sense": sense, "margin": False, "period": "", "products": [{"name": "Bol", "unit": "bols"}, {"name": "Vase", "unit": "vases"}],
        "gain": list(gain), "resources": [{"name": n, "use": list(u), "sign": s, "amount": a} for n, u, s, a in resources], **more,
    }


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def lp(trace, sense):
    """The programme the page gives to type, solved by the linear programming page."""
    typed = trace["summary"]["typed"]
    return programmation_lineaire.solve({"sense": sense, "objective": typed["objective"], "constraints": typed["constraints"], "nonneg": True}, OPTIONS)


@pytest.mark.parametrize("input", [POTTERY, CANDLES, FERTILISER, data(period="par jour"), data(gain=("1/2", "1,5"), resources=(("Temps", ("1/3", "0"), "<=", "4"),))])
def test_every_case_gives_a_valid_trace(input):
    trace = solve(input)
    assert {q["stepId"] for q in trace["questions"]} <= {s["id"] for s in trace["steps"]}
    assert len(trace["questions"]) == len(input["resources"]) + 2


def test_the_steps_follow_the_three_stages():
    trace = solve(POTTERY)
    assert [s["kind"] for s in trace["steps"] if s["parentId"] is None] == ["mod.variables", "mod.objective", "mod.constraints", "mod.signs", "mod.programme"]
    assert len([s for s in trace["steps"] if s["kind"] == "mod.constraint"]) == 2
    assert [q["id"] for q in trace["questions"]] == ["objective", "constraint-0", "constraint-1", "signs"]
    assert trace["summary"]["typed"] == {"objective": "7x1 + 12x2", "constraints": ["x1 + 3x2 <= 45", "2x1 + 2x2 <= 38"]}
    programme = next(s for s in trace["steps"] if s["kind"] == "mod.programme")
    assert r"\max\ z = 7 x_{1} + 12 x_{2}" in programme["blocks"][1]["latex"]
    # The data table opens the explanation and serves as the practice statement.
    assert trace["intro"][1]["type"] == "table" and len(trace["intro"][1]["rows"]) == 3


def test_the_margin_is_computed_from_price_and_costs():
    trace = solve(CANDLES)
    x, y = symbols("x1 x2", real=True)
    assert sympify(trace["summary"]["objective"], locals={"x1": x, "x2": y}) == 7 * x + 4 * y
    margins = [v for v in trace["values"].values() if v["role"] == "mod_margin"]
    assert [v["derivation"] for v in margins] == ["14 - 5 - 2 = 7", "9 - 4 - 1 = 4"]
    assert "marge-unitaire" in trace["concepts"]
    # A blank "other cost" counts for nothing; a margin only goes with a maximum.
    bare = {**CANDLES, "other": ["", ""]}
    assert solve(bare)["summary"]["typed"]["objective"] == "9x1 + 5x2"
    assert solve({**CANDLES, "sense": "min", "gain": ["1", "2"]})["summary"]["typed"]["objective"] == "x1 + 2x2"


def test_the_assembled_programme_can_be_solved():
    assert lp(solve(POTTERY), "max")["summary"]["status"] == "optimal"
    assert lp(solve(FERTILISER), "min")["summary"]["status"] == "optimal"
    fractions = solve(data(gain=("1/2", "1,5"), resources=(("Temps", ("1/3", "1"), "<=", "4"),)))
    assert fractions["summary"]["typed"] == {"objective": "1/2*x1 + 3/2*x2", "constraints": ["1/3*x1 + x2 <= 4"]}
    assert lp(fractions, "max")["summary"]["optimum"]["value"] == "Integer(6)"


coefficient = st.integers(1, 9)


@settings(max_examples=25, deadline=None)
@given(st.lists(coefficient, min_size=2, max_size=2), st.lists(st.tuples(coefficient, coefficient, st.integers(1, 40)), min_size=1, max_size=4))
def test_the_typed_programme_keeps_the_data(gain, rows):
    trace = solve(data(gain=[str(g) for g in gain], resources=[(f"R{n}", (str(a), str(b)), "<=", str(c)) for n, (a, b, c) in enumerate(rows)]))
    solved = lp(trace, "max")
    point = [sympify(c) for c in solved["summary"]["optimum"]["point"]]
    assert all(a * point[0] + b * point[1] <= c for a, b, c in rows)
    assert sympify(solved["summary"]["optimum"]["value"]) == gain[0] * point[0] + gain[1] * point[1]


def test_blank_rows_are_ignored():
    input = data()
    input["resources"].append({"name": " ", "use": ["", ""], "sign": "<=", "amount": ""})
    assert len(solve(input)["summary"]["typed"]["constraints"]) == 1


def test_input_errors_name_the_field():
    no_name = data()
    no_name["products"][1]["name"] = ""
    no_unit = data()
    no_unit["products"][0]["unit"] = ""
    resource = lambda **patch: {**data(), "resources": [{"name": "Argile", "use": ["1", "2"], "sign": "<=", "amount": "12", **patch}]}
    cases = [
        (no_name, "mod.error.name", "products.1.name"),
        (no_unit, "mod.error.unit", "products.0.unit"),
        (data(gain=("", "6")), "mod.error.missing", "gain.0"),
        (data(gain=("4", "six")), "input.error.not_a_number", "gain.1"),
        (data(gain=("0", "0")), "mod.error.constant_objective", "gain.0"),
        (data(resources=()), "mod.error.no_resource", "resources.0.name"),
        (data(resources=[("R", ("1", "1"), "<=", "1")] * 5), "mod.error.too_many", "resources.4.name"),
        (resource(name=""), "mod.error.resource_name", "resources.0.name"),
        (resource(use=["0", "0"]), "mod.error.no_use", "resources.0.use.0"),
        (resource(amount=""), "mod.error.missing", "resources.0.amount"),
    ]
    for input, key, field in cases:
        with pytest.raises(InvalidInput) as error:
            page.solve(input, OPTIONS)
        assert (error.value.message_key, error.value.field) == (key, field)


def test_the_objective_is_compared_exactly():
    mark = lambda value, input=POTTERY: page.check("mod.objective", {"value": value}, input)
    assert mark("7x1 + 12x2")["verdict"] == "correct"
    assert mark("z = 12x2 + 7x1")["verdict"] == "correct"
    assert mark("7x + 12y")["verdict"] == "valid-alternative"
    assert mark("12x1 + 7x2")["noteKey"] == "mod.check.objective.swapped"
    assert mark("7x1 + 12y")["noteKey"] == "mod.check.variables"
    assert mark("7x1 + 12x2 + 3")["noteKey"] == "mod.check.objective.constant"
    assert mark("14x1 + 9x2", CANDLES)["noteKey"] == "mod.check.objective.price"
    with pytest.raises(InvalidInput):
        mark("")


def test_a_constraint_is_accepted_up_to_a_positive_factor():
    def mark(left, amount, index=1):
        return page.check(f"mod.constraint.{index}", {"values": {"left": left, "amount": amount}}, POTTERY)

    assert mark("2x1 + 2x2", "38")["verdict"] == "correct"
    assert mark("x1 + x2", "19")["noteKey"] == "mod.check.constraint.multiple"
    assert mark("2x + 2y", "38")["noteKey"] == "mod.check.names"
    assert mark("-2x1 - 2x2", "-38")["verdict"] == "incorrect"
    assert mark("2x1 + 2x2", "40") == {"verdict": "incorrect", "noteKey": "mod.check.constraint.amount", "params": {}, "wrong": ["amount"]}
    assert mark("3x1 + x2", "45", 0)["noteKey"] == "mod.check.constraint.swapped"
    assert mark("x1 + x2", "45", 0)["wrong"] == ["left"]
    assert page.check("mod.constraint.2", {"values": {"left": "x1", "amount": "25"}}, CANDLES)["verdict"] == "correct"
    with pytest.raises(InvalidInput):
        mark("2x1 + 2x2", "")


def test_the_sign_constraints():
    assert page.check("mod.signs", {"choice": "positive"}, POTTERY)["verdict"] == "correct"
    assert page.check("mod.signs", {"choice": "none"}, POTTERY)["noteKey"] == "mod.check.signs"
    with pytest.raises(InvalidInput):
        page.check("mod.signs", {}, POTTERY)


def named(exercise):
    """What the page does with a generated exercise: the words of the theme come from the locale."""
    theme = f"mod.theme.{exercise['theme']}"
    keys = [f"{theme}.{name}" for name in ("intro", "p1", "p2", "unit1", "unit2", "period", "margin" if exercise["margin"] else "gain")]
    keys += [f"{theme}.{part}.{r['key']}" for r in exercise["resources"] for part in ("r", "s")]
    assert not [key for key in keys if key not in LOCALE]
    return {
        **exercise,
        "period": LOCALE[f"{theme}.period"],
        "products": [{"name": LOCALE[f"{theme}.p{n}"], "unit": LOCALE[f"{theme}.unit{n}"]} for n in (1, 2)],
        "resources": [{**r, "name": LOCALE[f"{theme}.r.{r['key']}"]} for r in exercise["resources"]],
    }


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_solvable(level):
    themes = set()
    for seed in range(20):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        themes.add(exercise["theme"])
        input = named(exercise)
        trace = solve(input)
        assert len(trace["summary"]["typed"]["constraints"]) == (2 if level == 1 else 3)
        solved = lp(trace, exercise["sense"])
        assert solved["summary"]["status"] == "optimal"
        assert page.check("mod.objective", {"value": trace["summary"]["typed"]["objective"]}, trace["input"])["verdict"] == "correct"
        if exercise["margin"]:
            assert all(Rational(p) > Rational(m) + Rational(o) for p, m, o in zip(input["price"], input["material"], input["other"], strict=True))
    assert themes == ({"savonnerie", "elevage"} if level == 3 else {"menuiserie", "jus"})
