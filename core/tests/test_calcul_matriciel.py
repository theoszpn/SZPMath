"""The matrix calculus page: valid traces, exact values, practice checks, generator."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Matrix, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.algebre import calcul_matriciel as page

OPTIONS = {"locale": "fr", "rounding": 4}
A23 = [["2", "-1", "3"], ["0", "4", "1"]]
B32 = [["1", "0"], ["-2", "3"], ["5", "-1"]]
A22 = [["1", "2"], ["-1", "3"]]
B22 = [["0", "-4"], ["5", "1"]]
PARAM = [["m", "1"], ["0", "2"]]


def case(operation, a, b=None, scalar="2", exponent=2):
    return {"operation": operation, "a": a, "b": b if b is not None else a, "scalar": scalar, "exponent": exponent}


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def result_of(trace):
    rows = trace["summary"]["result"]
    return Matrix([[sympify(c) for c in row] for row in rows])


def reference(input):
    problem = page._read(input)
    return page._exact(problem)


CASES = [
    case("sum", A23, [["1", "1", "1"], ["2", "-2", "0"]]),
    case("difference", A23, [["1", "1", "1"], ["2", "-2", "0"]]),
    case("scalar", A23, scalar="-2"),
    case("scalar", PARAM, scalar="1/2"),
    case("scalar", A23, scalar="m"),
    case("product", A23, B32),
    case("product-ba", A23, B32),
    case("product", PARAM, B22),
    case("transpose", A23),
    case("power", A22, exponent=2),
    case("power", A22, exponent=5),
    case("power", PARAM, exponent=3),
    case("sum", [["7"]], [["-7"]]),
]


@pytest.mark.parametrize("input", CASES)
def test_every_defined_operation_gives_a_valid_trace_with_sympys_value(input):
    trace = solve(input)
    assert trace["summary"]["possible"] is True
    assert (result_of(trace) - reference(input)).applyfunc(lambda x: x.expand()) == Matrix.zeros(*reference(input).shape)
    assert [trace["summary"]["rows"], trace["summary"]["cols"]] == list(reference(input).shape)
    assert [q["id"] for q in trace["questions"]] == ["possible", "size", "result"]


def test_the_values_match_known_results():
    assert result_of(solve(case("product", A23, B32))) == Matrix([[19, -6], [-3, 11]])
    assert result_of(solve(case("transpose", A23))) == Matrix([[2, 0], [-1, 4], [3, 1]])
    assert result_of(solve(case("scalar", A23, scalar="-2"))) == Matrix([[-4, 2, -6], [0, -8, -2]])
    assert result_of(solve(case("power", A22, exponent=3))) == Matrix(page._read(case("power", A22)).a) ** 3


IMPOSSIBLE = [
    case("sum", A23, B32),
    case("difference", A23, A22),
    case("product", A23, A22),
    case("product-ba", A22, A23),
    case("power", A23, exponent=2),
]


@pytest.mark.parametrize("input", IMPOSSIBLE)
def test_an_impossible_operation_is_a_result_with_an_explanation(input):
    trace = solve(input)
    assert trace["summary"] == {"possible": False, "rows": None, "cols": None, "result": None}
    assert trace["conclusion"][0]["tone"] == "rejected"
    assert trace["steps"][0]["blocks"][0]["text"]["key"].endswith(".fail")
    assert [phase["id"] for phase in trace["phases"]] == ["condition"]
    assert [q["id"] for q in trace["questions"]] == ["possible"]


def test_a_product_has_one_titled_child_per_coefficient_and_only_the_first_is_open():
    trace = solve(case("product", A23, B32))
    product = trace["steps"][1]
    assert product["kind"] == "calcul.product" and len(product["children"]) == 4
    children = [step for step in trace["steps"] if step["parentId"] == product["id"]]
    assert [bool(step.get("collapsed")) for step in children] == [False, True, True, True]
    first = children[0]
    assert all("title" in step for step in children)
    matrices_block = next(block for block in first["blocks"] if block["type"] == "matrices")
    left, right, out = (item for item in matrices_block["items"] if item["kind"] == "matrix")
    assert left["highlight"] == {"rows": [{"row": 0, "role": "target"}]}
    assert right["highlight"] == {"cols": [{"col": 0, "role": "target"}]}
    assert out["highlight"] == {"cells": [{"row": 0, "col": 0, "role": "result"}]}
    value = trace["values"][first["values"][0]]
    assert value["producedBy"] == first["id"]
    assert value["derivation"] == r"c_{1,1} = 2 \times 1 + \left(-1\right) \times \left(-2\right) + 3 \times 5 = 19"


def test_every_computed_coefficient_has_its_own_derivation_and_provenance():
    for input in (case("sum", A23), case("scalar", A23, scalar="3"), case("transpose", A23), case("power", A22, exponent=3), case("product", A23, B32)):
        trace = solve(input)
        produced = [v for v in trace["values"].values() if v["producedBy"] is not None]
        assert produced and all("derivation" in v for v in produced)
        steps = {step["id"] for step in trace["steps"]}
        assert all(v["producedBy"] in steps for v in produced)


def test_a_power_has_one_step_per_product_with_collapsed_coefficients():
    trace = solve(case("power", A22, exponent=4))
    powers = [step for step in trace["steps"] if step["kind"] == "calcul.power"]
    assert len(powers) == 3
    children = [step for step in trace["steps"] if step["kind"] == "calcul.coefficient"]
    assert len(children) == 12 and all(step["collapsed"] for step in children)


def test_the_remark_on_commutativity_and_on_the_other_order():
    keys = lambda input: [block["text"]["key"] for block in solve(input)["conclusion"]]
    assert keys(case("product", A22, B22)) == ["calcul.conclusion", "calcul.noncommutative"]
    assert keys(case("product", A23, B32)) == ["calcul.conclusion", "calcul.noncommutative"]
    assert keys(case("product", A23, [["1"], ["2"], ["3"]])) == ["calcul.conclusion", "calcul.one_order_only"]
    assert keys(case("product", A23, A22)) == ["calcul.conclusion.impossible", "calcul.other_order_defined"]
    assert keys(case("product", A22, [["1", "0"], ["0", "1"]])) == ["calcul.conclusion"]


def test_input_errors_name_the_field():
    with pytest.raises(InvalidInput) as error:
        page.solve(case("sum", [["1", "2"], ["3", "x+"]]), OPTIONS)
    assert error.value.field == "a.1.1"
    with pytest.raises(InvalidInput) as error:
        page.solve(case("power", A22, exponent=6), OPTIONS)
    assert error.value.message_key == "calcul.error.exponent" and error.value.field == "exponent"
    with pytest.raises(InvalidInput) as error:
        page.solve(case("scalar", A22, scalar=""), OPTIONS)
    assert error.value.field == "scalar"
    with pytest.raises(InvalidInput) as error:
        page.solve({**case("sum", A22), "operation": "divide"}, OPTIONS)
    assert error.value.field == "operation"
    with pytest.raises(InvalidInput):
        page.solve(case("sum", A22, [["1", "2"], ["3"]]), OPTIONS)


def test_the_echoed_input_only_keeps_what_the_operation_uses():
    assert set(solve(case("transpose", A23))["input"]) == {"operation", "a"}
    assert set(solve(case("product", A23, B32))["input"]) == {"operation", "a", "b"}
    assert set(solve(case("power", A22, exponent="3"))["input"]) == {"operation", "a", "exponent"}


def test_the_possibility_question_is_marked():
    context = solve(case("product", A23, B32))["input"]
    assert page.check("calcul.possible", {"choice": "yes"}, context)["verdict"] == "correct"
    assert page.check("calcul.possible", {"choice": "no"}, context)["noteKey"] == "calcul.check.possible.yes"
    impossible = solve(case("product", A23, A22))["input"]
    assert page.check("calcul.possible", {"choice": "no"}, impossible)["verdict"] == "correct"
    assert page.check("calcul.possible", {"choice": "yes"}, impossible)["noteKey"] == "calcul.check.possible.no"
    with pytest.raises(InvalidInput):
        page.check("calcul.possible", {}, context)
    with pytest.raises(InvalidInput):
        page.check("calcul.size", {"values": {"rows": "2", "cols": "2"}}, impossible)


def test_the_size_is_checked_and_a_swap_is_recognised():
    context = solve(case("product", A23, [["1"], ["2"], ["3"]]))["input"]  # 2 x 3 times 3 x 1: size 2 x 1
    assert page.check("calcul.size", {"values": {"rows": "2", "cols": "1"}}, context)["verdict"] == "correct"
    swapped = page.check("calcul.size", {"values": {"rows": "1", "cols": "2"}}, context)
    assert swapped["verdict"] == "incorrect" and swapped["noteKey"] == "calcul.check.size_swapped" and swapped["wrong"] == ["rows", "cols"]
    other = page.check("calcul.size", {"values": {"rows": "2", "cols": "3"}}, context)
    assert other["noteKey"] == "calcul.check.size" and other["wrong"] == ["cols"]
    with pytest.raises(InvalidInput):
        page.check("calcul.size", {"values": {"rows": "", "cols": "1"}}, context)


def test_the_result_matrix_is_checked_exactly_with_specific_notes():
    context = solve(case("product", A22, B22))["input"]
    right = [["10", "-2"], ["15", "7"]]
    assert page.check("calcul.result", {"matrix": right}, context)["verdict"] == "correct"
    assert right == [[str(c) for c in row] for row in (Matrix(page._read(context).a) * Matrix(page._read(context).b)).tolist()]
    entrywise = page.check("calcul.result", {"matrix": [["0", "-8"], ["-5", "3"]]}, context)
    assert entrywise["verdict"] == "incorrect" and entrywise["noteKey"] == "calcul.check.entrywise" and entrywise["wrong"] == []
    reverse = (Matrix(page._read(context).b) * Matrix(page._read(context).a)).tolist()
    assert page.check("calcul.result", {"matrix": [[str(c) for c in row] for row in reverse]}, context)["noteKey"] == "calcul.check.other_order"
    assert page.check("calcul.result", {"matrix": [["1", "2"], ["3", "4"]]}, context)["noteKey"] == "calcul.check.result"
    assert page.check("calcul.result", {"matrix": [["1", "2", "3"]]}, context)["noteKey"] == "calcul.check.shape"
    with pytest.raises(InvalidInput):
        page.check("calcul.result", {"matrix": [["1", "x+"], ["3", "4"]]}, context)


def test_results_with_parameters_and_fractions_are_accepted_in_any_equal_form():
    context = solve(case("power", PARAM, exponent=2))["input"]  # [[m^2, m + 2], [0, 4]]
    assert page.check("calcul.result", {"matrix": [["m^2", "m+2"], ["0", "4"]]}, context)["verdict"] == "correct"
    assert page.check("calcul.result", {"matrix": [["m*m", "2+m"], ["", "8/2"]]}, context)["verdict"] == "correct"
    context = solve(case("scalar", A22, scalar="1/2"))["input"]
    assert page.check("calcul.result", {"matrix": [["0,5", "1"], ["-1/2", "3/2"]]}, context)["verdict"] == "correct"


def test_the_difference_and_the_transpose_have_their_own_notes():
    context = solve(case("difference", A22, B22))["input"]
    wrong = (Matrix(page._read(context).b) - Matrix(page._read(context).a)).tolist()
    assert page.check("calcul.result", {"matrix": [[str(c) for c in row] for row in wrong]}, context)["noteKey"] == "calcul.check.reversed"
    context = solve(case("transpose", A22))["input"]
    assert page.check("calcul.result", {"matrix": A22}, context)["noteKey"] == "calcul.check.not_changed"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_complete_and_solvable(level):
    operations = set()
    for seed in range(15):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        assert set(exercise) == {"a", "b", "scalar", "exponent", "operation"}
        operations.add(exercise["operation"])
        trace = solve(exercise)
        assert trace["summary"]["possible"] is True
        answer = {"matrix": [[str(sympify(c)) for c in row] for row in trace["summary"]["result"]]}
        context = trace["input"]
        assert page.check("calcul.result", answer, context)["verdict"] == "correct"
        assert page.check("calcul.possible", {"choice": "yes"}, context)["verdict"] == "correct"
    assert operations <= {1: {"sum", "scalar", "transpose"}, 2: {"product"}, 3: {"product", "power"}}[level]


def test_level_two_products_are_small_enough_for_pencil_and_paper():
    for seed in range(15):
        exercise = page.generate(2, seed)
        assert len(exercise["a"]) <= 3 and len(exercise["b"][0]) <= 3
        assert all(-4 <= int(c) <= 5 for row in exercise["a"] + exercise["b"] for c in row)


@settings(max_examples=40, deadline=None)
@given(
    st.integers(1, 4).flatmap(
        lambda n: st.integers(1, 4).flatmap(
            lambda q: st.integers(1, 4).flatmap(
                lambda p: st.tuples(
                    st.lists(st.lists(st.integers(-5, 5), min_size=q, max_size=q), min_size=n, max_size=n),
                    st.lists(st.lists(st.integers(-5, 5), min_size=p, max_size=p), min_size=q, max_size=q),
                )
            )
        )
    )
)
def test_the_product_agrees_with_sympy_on_random_matrices(pair):
    a, b = pair
    trace = solve(case("product", [[str(c) for c in row] for row in a], [[str(c) for c in row] for row in b]))
    assert result_of(trace) == Matrix(a) * Matrix(b)


@settings(max_examples=25, deadline=None)
@given(st.integers(1, 3).flatmap(lambda n: st.tuples(st.integers(2, 4), st.lists(st.lists(st.integers(-3, 3), min_size=n, max_size=n), min_size=n, max_size=n))))
def test_a_power_agrees_with_sympy_on_random_matrices(pair):
    k, rows = pair
    trace = solve(case("power", [[str(c) for c in row] for row in rows], exponent=k))
    assert result_of(trace) == Matrix(rows) ** k


def test_the_page_is_registered_with_the_engine():
    trace = api.solve(page.PAGE, case("sum", A22, B22), OPTIONS)
    assert trace["page"] == "calcul-matriciel"
    assert api.generate(page.PAGE, 1, 3) == page.generate(1, 3)
