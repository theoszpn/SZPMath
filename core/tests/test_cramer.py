"""The Cramer page: valid traces, exact values, practice checks, generator."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Matrix, Rational, Symbol, cancel, simplify, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.algebre import cramer as page

OPTIONS = {"locale": "fr", "rounding": 4}
ORDER2 = [["3", "2", "4"], ["1", "-5", "7"]]  # D = -17, x = (2, -1)
ORDER3 = [["2", "0", "1", "5"], ["1", "3", "-1", "-8"], ["0", "2", "4", "8"]]  # D = 30, x = (1, -2, 3)
FRACTIONS = [["2", "1", "0", "3"], ["1", "-1", "2", "1"], ["0", "3", "1", "4"]]  # D = -15, x = (14/15, 17/15, 3/5)
ORDER4 = [["1", "2", "0", "1", "3"], ["0", "1", "1", "2", "1"], ["2", "0", "1", "0", "4"], ["1", "1", "0", "3", "2"]]
SINGULAR = [["1", "2", "3", "1"], ["2", "4", "6", "3"], ["1", "0", "1", "2"]]
PARAMETER = [["m", "1", "2"], ["1", "m", "3"]]  # D = m^2 - 1
PARAMETER3 = [["m", "1", "1", "1"], ["1", "m", "1", "2"], ["1", "1", "m", "3"]]


def solve(matrix):
    trace = page.solve({"matrix": matrix}, OPTIONS)
    assert_valid_trace(trace)
    return trace


def reference(matrix):
    """SymPy's own solution of the system, on the entries as the page reads them."""
    rows = page._parse(matrix)
    a, b = page._split(rows)
    return Matrix(a), Matrix(b)


def exact(trace, key):
    return sympify(trace["summary"][key])


def top_steps(trace):
    return [step for step in trace["steps"] if step["parentId"] is None]


@pytest.mark.parametrize("matrix", [ORDER2, ORDER3, FRACTIONS, ORDER4])
def test_the_solution_is_exact_and_satisfies_the_system(matrix):
    trace = solve(matrix)
    a, b = reference(matrix)
    solution = Matrix([sympify(s) for s in trace["summary"]["solution"]])
    assert trace["summary"]["cramer"] is True
    assert solution == a.LUsolve(b)
    assert a * solution == b
    assert (exact(trace, "D") - a.det()).expand() == 0


@pytest.mark.parametrize("matrix", [ORDER2, ORDER3, FRACTIONS, ORDER4])
def test_each_determinant_of_an_unknown_replaces_one_column(matrix):
    trace = solve(matrix)
    a, b = reference(matrix)
    for j, value in enumerate(trace["summary"]["Di"]):
        replaced = a.copy()
        replaced[:, j] = b
        assert sympify(value) == replaced.det()
    assert [step["kind"] for step in top_steps(trace)] == ["cramer.determinant", "cramer.decision"] + ["cramer.unknown"] * a.shape[0]


def test_known_values_and_the_stacked_fraction():
    trace = solve(FRACTIONS)
    assert trace["summary"]["order"] == 3
    assert [sympify(v) for v in trace["summary"]["Di"]] == [-14, -17, -9]
    assert [sympify(v) for v in trace["summary"]["solution"]] == [Rational(14, 15), Rational(17, 15), Rational(3, 5)]
    # The third unknown is simplified: -9 / -15 = 3 / 5, and the derivation of its value says so.
    last = [v for v in trace["values"].values() if v["role"] == "result"][-1]
    assert last["derivation"] == r"x_{3} = \frac{-9}{-15} = \frac{3}{5}"
    assert [q["kind"] for q in trace["questions"]] == ["cramer.D", "cramer.is_cramer", "cramer.Di", "cramer.solution"]
    # D_i is shown with its replaced column, and the minors are folded.
    first = next(step for step in trace["steps"] if step["kind"] == "cramer.unknown")
    shown = next(block for block in first["blocks"] if block["type"] == "matrices")["items"][1]
    assert {"col": 0, "role": "changed"} in shown["highlight"]["cols"]
    children = [trace["steps"][int(c[1:]) - 1] for c in first["children"]]
    # The detail of the minors comes first, the quotient closes the step as an open sub-step.
    assert children[-1]["kind"] == "cramer.quotient" and not children[-1].get("collapsed")
    assert all(child["collapsed"] for child in children[:-1]) and len(children) > 1


def test_the_entries_of_d_i_keep_the_ids_of_the_right_hand_sides():
    trace = solve(ORDER2)
    first = next(step for step in trace["steps"] if step["kind"] == "cramer.unknown")
    shown = next(block for block in first["blocks"] if block["type"] == "matrices")["items"][1]
    assert [row[0] for row in shown["cellValues"]] == [trace["intro"][1]["matrix"]["cellValues"][i][2] for i in range(2)]


def test_a_zero_determinant_is_a_result_not_an_error():
    trace = solve(SINGULAR)
    assert trace["summary"] == {"order": 3, "D": "Integer(0)", "cramer": False, "Di": None, "solution": None}
    assert [block["tone"] for block in trace["conclusion"]] == ["rejected"]
    assert trace["conclusion"][0]["text"]["key"] == "cramer.conclusion.zero"
    assert [step["kind"] for step in top_steps(trace)] == ["cramer.determinant", "cramer.decision"]
    assert [q["kind"] for q in trace["questions"]] == ["cramer.D", "cramer.is_cramer"]


def test_a_parameter_gives_a_system_that_is_de_cramer_when_d_is_not_zero():
    trace = solve(PARAMETER)
    m = Symbol("m", real=True)
    assert trace["summary"]["cramer"] is True
    assert (exact(trace, "D") - (m**2 - 1)).expand() == 0
    assert simplify(sympify(trace["summary"]["solution"][0]) - (2 * m - 3) / (m**2 - 1)) == 0
    assert trace["conclusion"][0]["text"]["key"] == "cramer.conclusion.parameter"
    assert [q["kind"] for q in trace["questions"]] == ["cramer.D", "cramer.Di", "cramer.solution"]
    # The solution satisfies the system for any value of m that does not cancel D.
    a, b = reference(PARAMETER)
    solution = Matrix([sympify(s) for s in trace["summary"]["solution"]])
    assert (a * solution - b).applyfunc(cancel) == Matrix([0, 0])
    solve(PARAMETER3)


def test_input_errors_name_the_field():
    for matrix in ([["1", "2"], ["3", "4"]], [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]], [["1", "2", "3", "4"]], [["1", "2"]]):
        with pytest.raises(InvalidInput) as error:
            page.solve({"matrix": matrix}, OPTIONS)
        assert error.value.message_key == "cramer.error.shape" and error.value.field == "matrix"
    too_large = [[str(i + j) for j in range(6)] for i in range(5)]
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": too_large}, OPTIONS)
    assert error.value.message_key == "matrix.error.too_large" and error.value.field == "matrix"
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["1", "2", "3"], ["4", "x+", "6"]]}, OPTIONS)
    assert error.value.field == "matrix.1.1"


def test_d_and_the_type_of_system_are_checked():
    context = {"matrix": ORDER2}
    assert page.check("cramer.D", {"value": "-17"}, context)["verdict"] == "correct"
    sign = page.check("cramer.D", {"value": "17"}, context)
    assert sign["verdict"] == "incorrect" and sign["noteKey"] == "cramer.check.D_sign" and sign["wrong"] == ["value"]
    assert page.check("cramer.D", {"value": "3"}, context)["noteKey"] == "cramer.check.D"
    with pytest.raises(InvalidInput):
        page.check("cramer.D", {"value": ""}, context)
    assert page.check("cramer.is_cramer", {"choice": "yes"}, context)["verdict"] == "correct"
    assert page.check("cramer.is_cramer", {"choice": "no"}, context)["noteKey"] == "cramer.check.cramer_nonzero"
    assert page.check("cramer.is_cramer", {"choice": "no"}, {"matrix": SINGULAR})["verdict"] == "correct"
    assert page.check("cramer.is_cramer", {"choice": "yes"}, {"matrix": SINGULAR})["noteKey"] == "cramer.check.cramer_zero"
    with pytest.raises(InvalidInput):
        page.check("cramer.is_cramer", {}, context)
    assert page.check("cramer.D", {"value": "m^2 - 1"}, {"matrix": PARAMETER})["verdict"] == "correct"
    assert page.check("cramer.D", {"value": "(m-1)(m+1)"}, {"matrix": PARAMETER})["verdict"] == "correct"


def test_the_typical_mistakes_on_the_d_i_are_recognised():
    context = {"matrix": ORDER2}  # D_1 = -34, D_2 = 17; replacing row 1 by b gives |4 7; 1 -5| = -27
    assert page.check("cramer.Di", {"values": {"0": "-34", "1": "17"}}, context) == {"verdict": "correct"}
    swapped = page.check("cramer.Di", {"values": {"0": "17", "1": "-34"}}, context)
    assert swapped["verdict"] == "incorrect" and swapped["noteKey"] == "cramer.check.Di_column" and swapped["wrong"] == ["0", "1"]
    assert swapped["params"] == {"D": "D_{1}", "other": "D_{2}", "col": "1"}
    partly = page.check("cramer.Di", {"values": {"0": "-34", "1": "-34"}}, context)
    assert partly["wrong"] == ["1"] and partly["params"]["other"] == "D_{1}"
    row = page.check("cramer.Di", {"values": {"0": "-27", "1": "17"}}, context)
    assert row["noteKey"] == "cramer.check.Di_row" and row["wrong"] == ["0"]
    other = page.check("cramer.Di", {"values": {"0": "5", "1": ""}}, context)
    assert other["noteKey"] == "cramer.check.Di" and other["wrong"] == ["0", "1"]


def test_the_typical_mistakes_on_the_solution_are_recognised():
    context = {"matrix": ORDER2}  # x = (2, -1), D = -17, D_1 = -34, D_2 = 17
    assert page.check("cramer.solution", {"values": {"0": "2", "1": "-1"}}, context)["verdict"] == "correct"
    assert page.check("cramer.solution", {"values": {"0": "4/2", "1": "-1.0"}}, context)["verdict"] == "correct"
    numerator = page.check("cramer.solution", {"values": {"0": "-34", "1": "-1"}}, context)
    assert numerator["noteKey"] == "cramer.check.solution_numerator" and numerator["wrong"] == ["0"] and numerator["params"]["D"] == "D_{1}"
    fractions = {"matrix": FRACTIONS}  # x = (14/15, 17/15, 3/5); D_3 = -9, D = -15
    flipped = page.check("cramer.solution", {"values": {"0": "14/15", "1": "17/15", "2": "5/3"}}, fractions)
    assert flipped["noteKey"] == "cramer.check.solution_inverted" and flipped["wrong"] == ["2"]
    assert page.check("cramer.solution", {"values": {"0": "14/15", "1": "17/15", "2": "3/5"}}, fractions)["verdict"] == "correct"
    assert page.check("cramer.solution", {"values": {"0": "1"}}, context)["noteKey"] == "cramer.check.solution"
    symbolic = {"matrix": PARAMETER}
    assert page.check("cramer.solution", {"values": {"0": "(2m-3)/(m^2-1)", "1": "(3m-2)/(m^2-1)"}}, symbolic)["verdict"] == "correct"


def test_checks_refuse_what_does_not_apply():
    with pytest.raises(InvalidInput):
        page.check("cramer.Di", {"values": {}}, {"matrix": SINGULAR})
    with pytest.raises(InvalidInput):
        page.check("cramer.solution", {"values": {}}, {"matrix": SINGULAR})
    with pytest.raises(InvalidInput):
        page.check("cramer.other", {}, {"matrix": ORDER2})


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_solvable(level):
    seen_singular = False
    for seed in range(40):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        trace = solve(exercise["matrix"])
        a, b = reference(exercise["matrix"])
        assert a.shape == (2, 2) if level == 1 else a.shape == (3, 3)
        if trace["summary"]["cramer"]:
            solution = Matrix([sympify(s) for s in trace["summary"]["solution"]])
            assert a * solution == b
            context = {"matrix": exercise["matrix"]}
            values = {str(i): str(x) for i, x in enumerate(solution)}
            assert page.check("cramer.solution", {"values": values}, context)["verdict"] == "correct"
            if level < 3:
                assert all(x.is_Integer for x in solution) and 2 <= abs(a.det()) <= 12
            else:
                assert not all(x.is_Integer for x in solution)
        else:
            seen_singular = True
            assert level == 3 and a.det() == 0
    assert seen_singular == (level == 3)


@settings(max_examples=40, deadline=None)
@given(st.integers(2, 3).flatmap(lambda n: st.lists(st.lists(st.integers(-5, 5), min_size=n + 1, max_size=n + 1), min_size=n, max_size=n)))
def test_agrees_with_sympy_on_random_systems(rows):
    matrix = [[str(c) for c in row] for row in rows]
    trace = solve(matrix)
    a = Matrix([row[:-1] for row in rows])
    b = Matrix([row[-1] for row in rows])
    if a.det() == 0:
        assert trace["summary"]["cramer"] is False
    else:
        assert Matrix([sympify(s) for s in trace["summary"]["solution"]]) == a.LUsolve(b)


def test_the_page_is_registered_with_the_engine():
    trace = api.solve(page.PAGE, {"matrix": ORDER2}, OPTIONS)
    assert trace["page"] == "cramer"
