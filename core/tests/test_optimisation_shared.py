"""What the optimisation pages share: constraints as relations, decimal writing, tables, plots, derivatives."""

import pytest
from conftest import SCHEMA, assert_valid_trace
from sympy import Matrix, Rational, Symbol, diff, hessian, sympify

from szpmath_core.errors import InvalidInput
from szpmath_core.methods import derivees
from szpmath_core.parsing import DECISION_NAMES, parse_relation, preview
from szpmath_core.printing import decimal_latex, point_latex
from szpmath_core.trace.figures import cell, clip, plot, sample, table, window_polygon, words
from szpmath_core.trace.model import Trace

x, y = Symbol("x", real=True), Symbol("y", real=True)


def test_a_relation_is_read_with_its_sign():
    left, sign, right = parse_relation("3x1 + 2x2 ≤ 18", DECISION_NAMES)
    assert (str(left), sign, right) == ("3*x1 + 2*x2", "<=", 18)
    assert parse_relation("x => 1,5", ("x",))[1:] == (">=", Rational(3, 2))
    assert parse_relation("x + y = 4", ("x", "y"))[1] == "="
    for text, key in [("x < 4", "input.error.strict"), ("x + 4", "input.error.relation"), ("1 <= x <= 4", "input.error.relation"), ("<= 4", "input.error.relation"), ("", "input.error.empty")]:
        with pytest.raises(InvalidInput) as error:
            parse_relation(text, ("x",))
        assert error.value.message_key == key
    assert preview("relation", "3x1 + 2x2 >= 18", list(DECISION_NAMES)) == {"ok": True, "latex": r"3 x_{1} + 2 x_{2} \ge 18"}
    assert preview("relation", "x > 2", ["x"])["ok"] is False


def test_decimal_writing_of_a_rational():
    assert decimal_latex(Rational(28, 5)) == ("5{,}6", True)
    assert decimal_latex(Rational(-1, 8)) == ("-0{,}125", True)
    assert decimal_latex(Rational(20, 3)) == ("6{,}67", False)
    assert decimal_latex(Rational(-1, 3), 3, "en") == ("-0.333", False)
    assert decimal_latex(Rational(4)) is None and decimal_latex(x) is None
    assert point_latex((Rational(1, 2), 3)) == r"\left(\frac{1}{2} \,;\, 3\right)"


def test_clipping_keeps_the_part_of_a_polygon_on_one_side():
    square = window_polygon((Rational(0), Rational(4)), (Rational(0), Rational(4)))
    triangle = clip(square, Rational(1), Rational(1), Rational(4))
    assert set(triangle) == {(0, 0), (4, 0), (0, 4)}
    assert clip(square, Rational(1), Rational(0), Rational(-1)) == []


def test_tables_and_plots_are_valid_blocks():
    trace = Trace("programmation-lineaire", {})
    step = trace.step("pl.lines", trace.phase("region", "pl.phase.region"))
    value = step.value(Rational(7, 2), "coordinate")
    window = {"x": (Rational(-1), Rational(3)), "y": (Rational(-1), Rational(3))}
    step.add(table([words("pl.table.vertex"), cell("z")], [[cell("A"), cell(trace.ref(value))]], [{"row": 0, "role": "result"}]))
    step.add(plot(
        "pl.figure", window, "x", "y", region=[(Rational(0), Rational(0)), (Rational(1), Rational(0)), (Rational(0), Rational(1))],
        lines=[{"a": Rational(1), "b": Rational(1), "c": Rational(1), "role": "constraint", "label": "D_1", "latex": "x + y = 1"}],
        contours=[{"grid": sample(x**2 + y**2, x, y, {"x": (-1, 3), "y": (-1, 3)}, n=5), "levels": [1, Rational(9, 4)], "role": "level"}],
        arrows=[{"from": (0, 0), "to": (Rational(1, 2), 1), "role": "gradient"}],
        points=[{"x": Rational(7, 2), "y": 0, "role": "optimum", "label": "A", "value": value}],
    ))
    assert_valid_trace(trace.to_dict())
    figure = step.blocks[1]
    assert figure["contours"][0]["grid"]["values"][0] == 2.0 and len(figure["contours"][0]["grid"]["values"]) == 25
    assert figure["points"][0]["x"] == 3.5 and figure["window"]["x"] == [-1.0, 3.0]
    assert sample(1 / x, x, y, {"x": (0, 1), "y": (0, 1)}, n=2)["values"][0] is None
    assert "plot" in str(SCHEMA["$defs"]["block"])


def test_gradient_and_hessian_are_values_of_the_trace():
    f = x**2 + x * y + y**2 - 3 * x
    trace = Trace("sans-contrainte", {})
    step = trace.step("deriv.gradient", trace.phase("p", "pl.phase.region"))
    grad = derivees.gradient(step, f, (x, y))
    assert grad.exprs == [diff(f, x), diff(f, y)]
    at = derivees.gradient_at(step, grad, (Rational(1), Rational(2)))
    assert [sympify(trace.values[i]["exact"]) for i in at] == [1, 5]
    grid = derivees.hessian(step, f, (x, y))
    assert grid.matrix() == hessian(f, (x, y)) and grid.matrix() == Matrix([[2, 1], [1, 2]])
    assert derivees.hessian_at(step, grid, (x, y), (Rational(0), Rational(0))).rows == [[2, 1], [1, 2]]
    assert step.concepts == ["derivee-partielle", "gradient", "matrice-hessienne"]
    assert_valid_trace(trace.to_dict())
    assert all(trace.values[i]["producedBy"] == step.id for i in grad.ids)
