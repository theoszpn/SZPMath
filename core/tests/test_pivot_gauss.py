"""Pivot de Gauss: the contract, the method's rules, and agreement with SymPy."""

import json

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Matrix, Symbol, linsolve, symbols, sympify

from szpmath_core import api
from szpmath_core.solvers.algebre import pivot_gauss as gauss

PAGE = "pivot-gauss"


def solve(matrix, method="gauss"):
    return api.solve(PAGE, {"matrix": [[str(c) for c in row] for row in matrix], "method": method})


def steps(trace, kind):
    return [s for s in trace["steps"] if s["kind"] == kind]


def exact(rows):
    return Matrix([[sympify(c) for c in row] for row in rows])


UNIQUE = [[2, 1, -1, 3], [1, 3, 2, 1], [4, 0, 1, 5]]
NO_UNIT = [[2, 3, 1, 4], [3, 5, 2, 1], [5, 2, 4, 3]]
ONE_FREE = [[1, 1, -2, -2, -4], [2, 2, -1, -1, -1], [1, 1, 4, 4, 10]]
NONE = [[1, 1, -2, -2, -4], [2, 2, -1, -1, -1], [1, 1, 4, 4, 11]]
TWO_FREE = [[1, 2, 1, 1, 3], [2, 4, 2, 2, 6], [1, 2, 1, 1, 3]]
ZERO_FIRST = [[0, 2, 1, 3], [1, 1, 1, 2], [2, 1, 3, 1]]
SYMBOLIC = [["a", 1, 2], [1, "a", 3]]


@pytest.mark.parametrize("matrix", [UNIQUE, NO_UNIT, ONE_FREE, NONE, TWO_FREE, ZERO_FIRST, SYMBOLIC])
@pytest.mark.parametrize("method", ["gauss", "gauss-jordan"])
def test_every_case_gives_a_valid_trace(matrix, method):
    assert_valid_trace(solve(matrix, method))


def test_unique_solution_is_exact_and_explained_by_a_unit_pivot_swap():
    trace = solve(UNIQUE)
    assert trace["summary"]["nature"] == "unique"
    x = [sympify(trace["summary"]["solution"][str(j)]) for j in range(3)]
    assert Matrix(3, 3, [2, 1, -1, 1, 3, 2, 4, 0, 1]) * Matrix(x) == Matrix([3, 1, 5])
    # Row 2 starts with 1: the method swaps it into pivot position ("coefficient plus maniable").
    first = steps(trace, "gauss.pivot_choice")[0]
    assert first["data"]["rule"] == "unit_swap" and first["data"]["row"] == 1
    assert steps(trace, "gauss.row_swap")[0]["data"]["op"] == {"type": "swap", "rows": [0, 1]}


def test_without_a_unit_pivot_the_combination_avoids_fractions():
    trace = solve(NO_UNIT)
    assert steps(trace, "gauss.pivot_choice")[0]["data"]["rule"] == "smallest"
    for step in steps(trace, "gauss.row_operation"):
        assert all(sympify(c).is_integer for row in step["data"]["after"] for c in row)
    assert any(b["type"] == "callout" and b["text"]["key"] == "gauss.alternative.fractions" for s in trace["steps"] for b in s["blocks"])


def test_integer_multiples_keep_the_pivot_in_place():
    trace = solve([[2, 1, 1, 4], [4, 3, 1, 6], [6, 1, 5, 2]])
    assert steps(trace, "gauss.pivot_choice")[0]["data"]["rule"] == "divides"
    assert not steps(trace, "gauss.row_swap")[:1] or steps(trace, "gauss.row_swap")[0]["parentId"] != steps(trace, "gauss.elimination")[0]["id"]


def test_free_unknowns_keep_their_names_and_the_skip_is_explicit():
    trace = solve(ONE_FREE)
    assert trace["summary"]["nature"] == "infinite"
    assert trace["summary"]["principal"] == [0, 2]
    assert len(steps(trace, "gauss.column_skip")) == 1  # x_2 disappears with x_1
    x2, x4 = symbols("x_2 x_4")
    assert sympify(trace["summary"]["solution"]["0"]).free_symbols <= {x2, x4}
    assert "Symbol('k" not in json.dumps(trace)  # no renaming to parameters k1, k2


def test_incompatible_system_stops_with_a_result_not_an_error():
    trace = solve(NONE)
    assert trace["summary"]["nature"] == "none"
    assert trace["conclusion"][0]["tone"] == "rejected"
    assert not steps(trace, "gauss.back_substitution")


def test_a_zero_in_pivot_position_forces_a_swap():
    trace = solve(ZERO_FIRST)
    assert steps(trace, "gauss.row_swap")
    assert trace["summary"]["nature"] == "unique"


def test_symbolic_pivot_is_announced_as_assumed_non_zero():
    trace = solve([["a", 2, 1], ["b", 3, 4]])
    assert steps(trace, "gauss.pivot_choice")[0]["data"]["rule"] == "symbolic"


def test_every_operation_keeps_the_system_equivalent_and_values_have_derivations():
    trace = solve(NO_UNIT)
    original = [[sympify(str(c)) for c in row] for row in NO_UNIT]
    for step in trace["steps"]:
        after = step.get("data", {}).get("after")
        if after:
            assert gauss.equivalent([[sympify(c) for c in row] for row in after], original)
    produced = [v for v in trace["values"].values() if v["producedBy"] and v["role"] in ("coefficient", "rhs")]
    assert produced and all("derivation" in v for v in produced)


def test_gauss_jordan_reaches_the_reduced_form():
    trace = solve(UNIQUE, "gauss-jordan")
    last = [s for s in trace["steps"] if s.get("data", {}).get("after")][-1]
    reduced, _ = Matrix(UNIQUE).rref()
    assert exact(last["data"]["after"]) == reduced
    assert trace["intro"][1]["tone"] == "hors-programme"


def test_solver_is_pure_and_input_errors_are_field_errors():
    assert solve(UNIQUE) == solve(UNIQUE)
    bad = json.loads(api.handle(json.dumps({"type": "solve", "id": 1, "page": PAGE, "input": {"matrix": [["1", "x+"], ["2", "3"]]}})))
    assert bad["kind"] == "invalid-input" and bad["field"] == "matrix.0.1"
    assert json.loads(api.handle(json.dumps({"type": "solve", "id": 2, "page": PAGE, "input": {"matrix": [["1"], ["2"]]}})))["messageKey"] == "gauss.error.shape"


entries = st.integers(min_value=-6, max_value=6)


@settings(max_examples=120, deadline=None)
@given(st.integers(2, 4).flatmap(lambda n: st.integers(2, 4).flatmap(lambda p: st.lists(st.lists(entries, min_size=p + 1, max_size=p + 1), min_size=n, max_size=n))))
def test_agrees_with_sympy_on_random_systems(matrix):
    trace = solve(matrix)
    p = len(matrix[0]) - 1
    unknowns = [Symbol(f"x_{j + 1}") for j in range(p)]
    a, b = Matrix(matrix)[:, :p], Matrix(matrix)[:, p]
    solutions = linsolve((a, b), unknowns)
    summary = trace["summary"]
    assert gauss.is_echelon([[sympify(c) for c in row] for row in summary["echelon"]])
    if not solutions:
        assert summary["nature"] == "none"
        return
    (expected,) = solutions
    assert summary["nature"] == ("infinite" if any(e.free_symbols for e in expected) or summary["rank"] < p else "unique")
    values = {unknowns[int(c)]: sympify(v, locals={u.name: u for u in unknowns}) for c, v in summary["solution"].items()}
    full = Matrix([values.get(u, u) for u in unknowns])
    assert (a * full - b).applyfunc(lambda e: e.expand()) == Matrix.zeros(len(matrix), 1)


# ----- practice -----

CONTEXT = {"matrix": [[str(c) for c in row] for row in UNIQUE]}


def check(kind, answer, context=CONTEXT):
    return api.check(PAGE, kind, answer, context)


def test_reference_echelon_form_is_correct_and_other_valid_forms_are_accepted():
    reference = solve(UNIQUE)["summary"]["echelon"]
    as_text = [[str(sympify(c)) for c in row] for row in reference]
    assert check("gauss.echelon", {"matrix": as_text})["verdict"] == "correct"
    doubled = [[str(2 * sympify(c)) for c in row] for row in reference]
    other = check("gauss.echelon", {"matrix": doubled})
    assert other["verdict"] == "valid-alternative" and other["noteKey"] == "gauss.check.echelon_alternative"
    assert check("gauss.echelon", {"matrix": CONTEXT["matrix"]})["noteKey"] == "gauss.check.not_echelon"
    wrong = [row[:] for row in as_text]
    wrong[0][3] = "99"
    assert check("gauss.echelon", {"matrix": wrong})["noteKey"] == "gauss.check.not_equivalent"


def test_principal_unknowns_nature_and_solution():
    assert check("gauss.principal", {"selected": ["0", "1", "2"]})["verdict"] == "correct"
    assert check("gauss.principal", {"selected": ["0", "1"]})["verdict"] == "incorrect"
    assert check("gauss.nature", {"choice": "unique"})["verdict"] == "correct"
    assert check("gauss.nature", {"choice": "none"})["noteKey"] == "gauss.check.nature.unique"
    assert check("gauss.solution", {"values": {"0": "33/25", "1": "2/25", "2": "-7/25"}})["verdict"] == "correct"
    assert check("gauss.solution", {"values": {"0": "1,32", "1": "0.08", "2": "-0,28"}})["verdict"] == "correct"
    assert check("gauss.solution", {"values": {"0": "1", "1": "2/25", "2": ""}})["wrong"] == ["0", "2"]
    free = {"matrix": [[str(c) for c in row] for row in ONE_FREE]}
    assert check("gauss.solution", {"values": {"0": "2/3 - x2", "2": "7/3 - x_4"}}, free)["verdict"] == "correct"


def test_row_operations_valid_alternatives_continue_from_the_students_state():
    swap = check("gauss.row_operation", {"text": "L1 <-> L2"})
    assert swap["verdict"] == "correct" and swap["nextState"][0] == ["1", "3", "2", "1"]
    other = check("gauss.row_operation", {"text": "L2 <- 2L2 - L1"})
    assert other["verdict"] == "valid-alternative" and other["nextState"][1] == ["0", "5", "5", "-1"]
    assert "leftrightarrow" in other["params"]["op"]
    after_swap = {"matrix": swap["nextState"]}
    assert check("gauss.row_operation", {"text": "L2 ← L2 − 2L1"}, after_swap)["verdict"] == "correct"
    assert check("gauss.row_operation", {"text": "L3 <- L3 - 4 L1"}, after_swap)["verdict"] == "correct"
    assert check("gauss.row_operation", {"text": "L2 <- 3L1"}, after_swap)["noteKey"] == "gauss.check.target_lost"
    assert check("gauss.row_operation", {"text": "L9 <- L9 - L1"}, after_swap)["noteKey"] == "gauss.check.row_out_of_range"
    assert check("gauss.row_operation", {"text": "bonjour"}, after_swap)["noteKey"] == "gauss.check.not_an_operation"
    assert check("gauss.row_operation", {"text": "L2 <- L2/2"}, after_swap)["verdict"] == "valid-alternative"


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_solvable(level):
    for seed in range(12):
        exercise = api.generate(PAGE, level, seed)
        assert exercise == api.generate(PAGE, level, seed)
        trace = api.solve(PAGE, exercise)
        assert_valid_trace(trace)
        if level == 1:
            assert trace["summary"]["nature"] == "unique"
            assert all(sympify(v).is_integer for v in trace["summary"]["solution"].values())


def test_the_elimination_can_be_written_inside_another_pages_step():
    from sympy import Symbol

    from szpmath_core.trace.model import Trace, text

    trace = Trace("host-page", {})
    phase = trace.phase("calcul", "trace.conclusion")
    host = trace.step("host.system", phase)
    host.title = text("trace.conclusion")
    names = [Symbol("a"), Symbol("b"), Symbol("c")]
    rows = [[sympify(c) for c in row] for row in [[1, 2, -1, 0], [2, 4, 1, 0], [1, 2, 2, 0]]]
    found = gauss.explain_system(trace, rows, parent=host, unknowns=names, collapsed=True)
    out = trace.to_dict()
    assert_valid_trace(out)
    # Nothing of the host trace is touched: no extra phase, conclusion or question.
    assert [p["id"] for p in out["phases"]] == ["calcul"] and out["conclusion"] == [] and out["questions"] == []
    children = [s for s in out["steps"] if s["parentId"] == host.id]
    assert children and all("title" in s and s["collapsed"] for s in children)
    assert out["steps"][0]["blocks"][0]["type"] == "system"
    assert found["rank"] == 2 and found["nature"] == "infinite" and found["principal"] == [0, 2]
    assert found["symbols"] == names and found["expressions"][0] == -2 * names[1] and found["expressions"][2] == 0
    assert out["steps"][0]["blocks"][0]["matrix"]["colHeads"][:3] == ["a", "b", "c"]
