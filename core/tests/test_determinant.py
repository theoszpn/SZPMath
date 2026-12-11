"""The determinant page: valid traces, exact values, practice checks, generator."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Matrix, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.algebre import determinant as page

OPTIONS = {"locale": "fr", "rounding": 4}
ORDER2 = [["3", "-2"], ["4", "5"]]
PLAIN = [["2", "-1", "3"], ["1", "4", "-2"], ["3", "2", "5"]]
ZEROS = [["1", "0", "2"], ["3", "0", "-1"], ["2", "4", "5"]]
OPERATION = [["1", "2", "3"], ["2", "5", "1"], ["0", "3", "4"]]
ORDER4 = [["2", "1", "0", "3"], ["1", "2", "0", "2"], ["0", "3", "1", "1"], ["4", "1", "0", "1"]]
TRIANGULAR = [["2", "7", "-1"], ["0", "3", "4"], ["0", "0", "5"]]
PARAMETER = [["m", "1", "1"], ["1", "m", "1"], ["1", "1", "m"]]
SINGULAR = [["1", "2", "3"], ["2", "4", "6"], ["1", "1", "1"]]


def solve(matrix):
    trace = page.solve({"matrix": matrix}, OPTIONS)
    assert_valid_trace(trace)
    return trace


def exact(matrix):
    """SymPy's own determinant, on the entries as the page reads them (parameters are real symbols)."""
    return Matrix(page._parse(matrix)).det()


@pytest.mark.parametrize("matrix", [ORDER2, PLAIN, ZEROS, OPERATION, ORDER4, TRIANGULAR, PARAMETER, SINGULAR, [["7"]]])
def test_every_case_gives_a_valid_trace_with_the_exact_value(matrix):
    trace = solve(matrix)
    assert (sympify(trace["summary"]["determinant"]) - exact(matrix)).expand() == 0


def test_the_title_and_the_questions_follow_the_method():
    assert solve(ORDER2)["steps"][0]["title"]["key"] == "determinant.step.order2"
    assert [q["id"] for q in solve(ORDER2)["questions"]] == ["value"]
    assert solve(TRIANGULAR)["summary"]["method"] == "triangular"
    trace = solve(ZEROS)
    assert trace["summary"]["method"] == "expansion" and trace["summary"]["line"] == ["col", 1]
    assert [q["id"] for q in trace["questions"]] == ["line", "cofactors", "value"]
    assert [option["id"] for option in trace["questions"][1]["options"]] == ["2,1"]
    assert solve(OPERATION)["summary"]["method"] == "operation"


def test_the_conclusion_says_whether_the_matrix_is_invertible():
    keys = lambda matrix: [block["text"]["key"] for block in solve(matrix)["conclusion"]]
    assert keys(PLAIN) == ["determinant.conclusion", "determinant.invertible"]
    assert keys(SINGULAR) == ["determinant.conclusion", "determinant.not_invertible"]
    assert keys(PARAMETER) == ["determinant.conclusion", "determinant.invertible.parameter"]


def test_input_errors_name_the_field():
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["1", "2", "3"], ["4", "5", "6"]]}, OPTIONS)
    assert error.value.message_key == "matrix.error.not_square"
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["1", "2"], ["3", "x+"]]}, OPTIONS)
    assert error.value.field == "matrix.1.1"


def test_any_line_is_accepted_and_the_best_one_is_named():
    context = {"matrix": ZEROS}
    assert page.check("determinant.line", {"choice": "col:1"}, context)["verdict"] == "correct"
    other = page.check("determinant.line", {"choice": "row:0"}, context)
    assert other["verdict"] == "valid-alternative" and other["params"]["line"] == "C_{2}"
    # Lines with as many zeros as the reference are as good.
    assert page.check("determinant.line", {"choice": "row:2"}, {"matrix": PLAIN})["verdict"] == "correct"


def test_cofactors_are_checked_with_their_sign():
    context = {"matrix": ZEROS}  # along C2: only a(3,2) = 4, minor |1 2; 3 -1| = -7, cofactor (-1)^5 x (-7) = 7
    assert page.check("determinant.cofactors", {"values": {"2,1": "7"}}, context)["verdict"] == "correct"
    minor = page.check("determinant.cofactors", {"values": {"2,1": "-7"}}, context)
    assert minor["verdict"] == "incorrect" and minor["noteKey"] == "determinant.check.cofactor_sign" and minor["wrong"] == ["2,1"]
    assert page.check("determinant.cofactors", {"values": {"2,1": "3"}}, context)["noteKey"] == "determinant.check.cofactors"


def test_the_value_is_compared_exactly_and_a_wrong_sign_is_recognised():
    context = {"matrix": PARAMETER}
    assert page.check("determinant.value", {"value": "m^3 - 3m + 2"}, context)["verdict"] == "correct"
    assert page.check("determinant.value", {"value": "(m-1)^2 (m+2)"}, context)["verdict"] == "correct"
    assert page.check("determinant.value", {"value": "-m^3 + 3m - 2"}, context)["noteKey"] == "determinant.check.value_sign"
    assert page.check("determinant.value", {"value": "m"}, context)["noteKey"] == "determinant.check.value"
    with pytest.raises(InvalidInput):
        page.check("determinant.value", {"value": ""}, context)


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_reachable_by_hand(level):
    for seed in range(12):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        trace = solve(exercise["matrix"])
        assert abs(sympify(trace["summary"]["determinant"])) <= 90
        value = str(sympify(trace["summary"]["determinant"]))
        assert page.check("determinant.value", {"value": value}, {"matrix": exercise["matrix"]})["verdict"] == "correct"


@settings(max_examples=40, deadline=None)
@given(st.integers(1, 5).flatmap(lambda n: st.lists(st.lists(st.integers(-5, 5), min_size=n, max_size=n), min_size=n, max_size=n)))
def test_agrees_with_sympy_on_random_matrices(rows):
    matrix = [[str(c) for c in row] for row in rows]
    assert sympify(solve(matrix)["summary"]["determinant"]) == Matrix(rows).det()


def test_the_page_is_registered_with_the_engine():
    trace = api.solve(page.PAGE, {"matrix": ORDER2}, OPTIONS)
    assert trace["page"] == "determinant"
