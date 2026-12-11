"""The shared determinant method (SPEC §11.2): decisions, exact value, valid traces."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Integer, Matrix, Rational, Symbol, expand, sympify

from szpmath_core.methods import determinant
from szpmath_core.trace.matrices import Grid, parse_matrix
from szpmath_core.trace.model import Trace, text


def explained(rows, fold_from=1):
    """A minimal trace around the method; returns (trace as dict, exact value)."""
    rows = [[sympify(c) for c in row] for row in rows]
    trace = Trace("test-determinant", {})
    phase = trace.phase("calcul", "trace.conclusion")
    step = trace.step("det.compute", phase)
    step.title = text("trace.conclusion")
    value = determinant.explain(step, Grid.from_input(trace, rows), r"\det(A)", fold_from=fold_from)
    out = trace.to_dict()
    assert_valid_trace(out)
    return out, sympify(out["values"][value]["exact"])


def kinds(trace):
    return [step["kind"] for step in trace["steps"]]


def test_order_two_uses_the_diagonal_rule_with_its_arithmetic():
    trace, value = explained([[3, 2], [1, 4]])
    assert value == 10
    assert kinds(trace) == ["det.compute"]
    result = next(v for v in trace["values"].values() if v["role"] == "determinant")
    assert r"\times" in result["derivation"] and result["derivation"].endswith("= 10")


def test_a_line_of_zeros_gives_zero_without_expanding():
    trace, value = explained([[1, 2, 3], [0, 0, 0], [4, 5, 6]])
    assert value == 0
    assert determinant.plan([[Integer(c) for c in row] for row in [[1, 0, 3], [2, 0, 1], [4, 0, 6]]]) == {"method": "zero", "line": ("col", 1)}
    assert kinds(trace) == ["det.compute"]


@pytest.mark.parametrize("rows, shape, expected", [
    ([[2, 7, -1], [0, 3, 4], [0, 0, 5]], "upper", 30),
    ([[2, 0, 0], [1, 3, 0], [4, 5, -1]], "lower", -6),
    ([[2, 0, 0], [0, 3, 0], [0, 0, 4]], "diagonal", 24),
])
def test_triangular_matrices_are_read_on_the_diagonal(rows, shape, expected):
    assert determinant.plan([[Integer(c) for c in row] for row in rows])["method"] == "triangular"
    trace, value = explained(rows)
    assert value == expected
    assert any(block.get("text", {}).get("key") == f"det.triangular.{shape}" for block in trace["steps"][0]["blocks"])


def test_expansion_follows_the_line_with_the_most_zeros_and_every_minor_is_a_step():
    rows = [[1, 2, 3], [0, 4, 5], [2, 0, 6]]  # each line has at most one zero; the first column comes first
    decision = determinant.plan([[Integer(c) for c in row] for row in rows])
    assert decision["method"] == "operation" or decision["line"] == ("col", 0)
    rows = [[1, 2, 3], [4, 5, 6], [7, 8, 10]]  # no zero and no single operation: first column
    decision = determinant.plan([[Integer(c) for c in row] for row in rows])
    assert decision == {"method": "expansion", "line": ("col", 0), "zeros": 0}
    trace, value = explained(rows)
    assert value == Matrix(rows).det() == -3
    minors = [step for step in trace["steps"] if step["kind"] == "det.minor"]
    assert len(minors) == 3 and all(step["parentId"] == "s1" and "title" in step for step in minors)
    assert not any(step.get("collapsed") for step in minors)


def test_ties_go_to_the_first_column_then_the_first_row():
    rows = [[Integer(c) for c in row] for row in [[5, 1, 2, 3], [0, 4, 1, 2], [0, 2, 3, 1], [1, 1, 1, 0]]]
    assert determinant.choose_line(rows)[:2] == ("col", 0)
    rows = [[Integer(c) for c in row] for row in [[1, 0, 0, 2], [3, 1, 2, 1], [1, 2, 1, 3], [2, 1, 3, 1]]]
    assert determinant.choose_line(rows) == ("row", 0, 2)


def test_one_operation_that_leaves_a_single_coefficient_is_done_first():
    rows = [[1, 2, 3], [2, 5, 1], [0, 3, 4]]  # C1 has two non-zero entries: L2 <- L2 - 2L1 empties it
    decision = determinant.plan([[Integer(c) for c in row] for row in rows])
    assert decision["method"] == "operation"
    assert determinant.operation_latex(decision["operation"]) == r"L_{2} \leftarrow L_{2} - 2L_{1}"
    trace, value = explained(rows)
    assert value == Matrix(rows).det()
    assert len([step for step in trace["steps"] if step["kind"] == "det.minor"]) == 1
    keys = [block["text"]["key"] for block in trace["steps"][0]["blocks"] if block["type"] == "paragraph"]
    assert keys[:2] == ["det.operation.row", "det.expand.after_operation.col"]


def test_deeper_minors_are_folded_and_all_of_them_when_asked():
    rows = [[2, 1, 3, 1], [1, 2, 1, 3], [3, 1, 2, 1], [1, 3, 1, 2]]
    trace, value = explained(rows)
    assert value == Matrix(rows).det()
    by_id = {step["id"]: step for step in trace["steps"]}
    for step in trace["steps"]:
        if step["kind"] != "det.minor":
            continue
        top = by_id[step["parentId"]]["kind"] == "det.compute"
        assert bool(step.get("collapsed")) is (not top)
    trace, _ = explained(rows, fold_from=0)
    assert all(step.get("collapsed") for step in trace["steps"] if step["kind"] == "det.minor")


def test_parameters_and_fractions_stay_exact():
    m = Symbol("m")
    _, value = explained([[m, 1, 2], [1, m, 1], [3, 1, 1]])
    assert expand(value - Matrix([[m, 1, 2], [1, m, 1], [3, 1, 1]]).det()) == 0
    _, value = explained([[Rational(1, 2), 3], [Rational(-2, 3), 5]])
    assert value == Rational(9, 2)


@settings(max_examples=60, deadline=None)
@given(st.integers(1, 5).flatmap(lambda n: st.lists(st.lists(st.integers(-6, 6), min_size=n, max_size=n), min_size=n, max_size=n)))
def test_agrees_with_sympy_on_random_matrices(rows):
    _, value = explained(rows)
    assert value == Matrix(rows).det()


def test_parse_matrix_reports_the_cell_and_the_shape():
    from szpmath_core.errors import InvalidInput

    parsed = parse_matrix([["1", ""], ["1/2", "a"]])
    assert parsed[0] == [1, 0] and parsed[1][0] == Rational(1, 2) and str(parsed[1][1]) == "a"
    with pytest.raises(InvalidInput) as error:
        parse_matrix([["1", "2"], ["3", "4+*"]])
    assert error.value.field == "matrix.1.1"
    with pytest.raises(InvalidInput) as error:
        parse_matrix([["1", "2", "3"], ["4", "5", "6"]], square=True)
    assert error.value.message_key == "matrix.error.not_square"
