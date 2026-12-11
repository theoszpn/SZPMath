"""The diagonalisation page: valid traces, exact values, practice checks, generator."""

import random

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Matrix, Symbol, eye, simplify, sqrt, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.algebre import diagonalisation as page

OPTIONS = {"locale": "fr", "rounding": 4}
TWO = [["4", "1"], ["2", "3"]]  # (l - 2)(l - 5)
THREE = [["2", "1", "0"], ["0", "3", "0"], ["1", "-1", "4"]]  # 2, 3, 4
DOUBLE = [["2", "0", "1"], ["2", "1", "2"], ["0", "0", "1"]]  # 1 (twice, two eigenvectors), 2
JORDAN = [["2", "1", "0"], ["0", "2", "0"], ["1", "0", "5"]]  # 2 (twice, one eigenvector), 5
NOT_REAL = [["0", "-3"], ["1", "0"]]  # l^2 + 3
MIXED = [["0", "-1", "0", "0"], ["1", "0", "0", "0"], ["0", "0", "2", "0"], ["0", "0", "0", "3"]]  # (l^2 + 1)(l - 2)(l - 3)
IRRATIONAL = [["1", "3"], ["2", "1"]]  # 1 -+ sqrt(6)
WIDE = [["1", "0", "0"], ["0", "4", "0"], ["2", "0", "4"]]  # 1, then 4 (twice, two eigenvectors)
SYMMETRIC = [["0", "2", "2"], ["2", "0", "2"], ["2", "2", "0"]]  # -2 (twice), 4
TRIANGULAR = [["2", "0", "0"], ["1", "-1", "0"], ["4", "3", "5"]]  # -1, 2, 5
ORDER4 = [["2", "1", "0", "0"], ["1", "2", "0", "0"], ["0", "0", "5", "4"], ["0", "0", "4", "5"]]  # 1 (twice), 3, 9
FRACTION = [["3", "3"], ["2", "4"]]  # 1 and 6; the eigenvector for 1 read off is (-3/2, 1)
LAMBDA = Symbol("lambda", real=True)
POWER = Symbol("n", integer=True, positive=True)
SOLVABLE = [TWO, THREE, DOUBLE, JORDAN, IRRATIONAL, SYMMETRIC, TRIANGULAR, ORDER4, FRACTION]


def solve(matrix):
    trace = page.solve({"matrix": matrix}, OPTIONS)
    assert_valid_trace(trace)
    return trace


def matrix_of(rows):
    return Matrix(page._parse(rows))


def exact(text):
    return sympify(text, locals={"lambda": LAMBDA})


def top_kinds(trace):
    return [step["kind"] for step in trace["steps"] if step["parentId"] is None]


def eigenvalues_of(trace):
    return [(exact(e["value"]), e["multiplicity"]) for e in trace["summary"]["eigenvalues"]]


@pytest.mark.parametrize("matrix", SOLVABLE)
def test_eigenvalues_and_multiplicities_are_sympys_and_increasing(matrix):
    trace = solve(matrix)
    a = matrix_of(matrix)
    found = eigenvalues_of(trace)
    assert {lam: m for lam, m in found} == a.eigenvals()
    values = [lam for lam, _ in found]
    assert all((values[i + 1] - values[i]).is_positive for i in range(len(values) - 1))
    assert trace["summary"]["real"] is True
    assert (exact(trace["summary"]["polynomial"]) - (a - LAMBDA * eye(a.rows)).det()).expand() == 0


@pytest.mark.parametrize("matrix", SOLVABLE)
def test_every_basis_vector_is_an_eigenvector_and_dimensions_are_right(matrix):
    trace = solve(matrix)
    a = matrix_of(matrix)
    for entry in trace["summary"]["eigenvalues"]:
        lam = exact(entry["value"])
        basis = [Matrix([exact(c) for c in v]) for v in entry["basis"]]
        assert entry["dimension"] == len(basis) == len((a - lam * eye(a.rows)).nullspace(simplify=True))
        for v in basis:
            assert any(c != 0 for c in v)
            assert (a * v - lam * v).applyfunc(simplify) == Matrix.zeros(a.rows, 1)
        if basis:
            assert Matrix.hstack(*basis).rank(simplify=True) == len(basis)


@pytest.mark.parametrize("matrix", SOLVABLE)
def test_d_and_p_are_consistent_and_diagonalise_a(matrix):
    trace = solve(matrix)
    summary = trace["summary"]
    a = matrix_of(matrix)
    expected = all(e["dimension"] == e["multiplicity"] for e in summary["eigenvalues"])
    assert summary["diagonalisable"] is expected
    if not expected:
        assert summary["D"] is None and summary["P"] is None
        return
    d = Matrix([[exact(c) for c in row] for row in summary["D"]])
    p = Matrix([[exact(c) for c in row] for row in summary["P"]])
    assert p.det(method="berkowitz").simplify() != 0
    assert (p.inv() * a * p - d).applyfunc(simplify) == Matrix.zeros(a.rows, a.rows)
    # D lists each eigenvalue as many times as its multiplicity, increasing; column j of P goes with entry j of D.
    diagonal = [d[i, i] for i in range(d.rows)]
    assert diagonal == [lam for lam, m in eigenvalues_of(trace) for _ in range(m)]
    for j in range(a.rows):
        assert (a * p[:, j] - diagonal[j] * p[:, j]).applyfunc(simplify) == Matrix.zeros(a.rows, 1)


@pytest.mark.parametrize("matrix", [TWO, THREE, DOUBLE, SYMMETRIC, ORDER4, IRRATIONAL])
def test_the_explicit_power_is_a_to_the_n(matrix):
    trace = solve(matrix)
    a = matrix_of(matrix)
    powers = next(step for step in trace["steps"] if step["kind"] == "diag.powers")
    formula = Matrix([[exact(c) for c in row] for row in powers["data"]["power"]])
    for k in (1, 2, 3):
        assert (formula.subs(POWER, k) - a**k).applyfunc(simplify) == Matrix.zeros(a.rows, a.rows)


def test_the_phases_and_steps_of_a_diagonalisable_matrix():
    trace = solve(TWO)
    assert [p["id"] for p in trace["phases"]] == ["polynome", "valeurs-propres", "sous-espaces", "diagonalisabilite", "matrices"]
    assert top_kinds(trace) == ["diag.polynomial", "diag.eigenvalues", "diag.eigenspace", "diag.eigenspace", "diag.diagonalisable", "diag.dp", "diag.verify", "diag.powers"]
    assert [q["kind"] for q in trace["questions"]] == ["diag.polynomial", "diag.eigenvalues", "diag.eigenvector", "diag.diagonalisable", "diag.p"]
    assert trace["conclusion"][0]["type"] == "result" and trace["conclusion"][0]["tone"] == "result"
    assert trace["conclusion"][1]["tone"] == "remark"


def test_an_eigenspace_step_holds_the_folded_gauss_steps_and_the_layout_of_the_course():
    trace = solve(DOUBLE)
    spaces = [s for s in trace["steps"] if s["kind"] == "diag.eigenspace"]
    assert len(spaces) == 2
    by_id = {s["id"]: s for s in trace["steps"]}
    children = [by_id[c] for c in spaces[0]["children"] if "title" in by_id[c]]
    assert children and all(c["collapsed"] and c["kind"].startswith("gauss.") for c in children)
    keys = [b["text"]["key"] for b in spaces[0]["blocks"] if b["type"] == "paragraph"]
    assert keys[:4] == ["diag.es.definition", "diag.es.system", "diag.es.homogeneous", "diag.es.solve"]
    assert keys[-3:] == ["diag.es.basis", "diag.es.dimension", "diag.es.check"]
    # The eigenspace of the double eigenvalue has two free unknowns.
    assert [e["dimension"] for e in trace["summary"]["eigenvalues"]] == [2, 1]
    assert next(b for b in spaces[0]["blocks"] if b["type"] == "paragraph" and b["text"]["key"] == "diag.es.unknowns")["text"]["params"]["secondary"] == {"latex": r"x_{2},\ x_{3}"}


def test_the_eigenvector_read_off_keeps_its_fractions_and_the_integer_multiple_is_given():
    trace = solve(FRACTION)
    entry = trace["summary"]["eigenvalues"][0]
    assert exact(entry["value"]) == 1
    assert [exact(c) for c in entry["basis"][0]] == [sympify("-3/2"), 1]
    space = next(s for s in trace["steps"] if s["kind"] == "diag.eigenspace")
    note = next(b for b in space["blocks"] if b["type"] == "paragraph" and b["text"]["key"] == "diag.es.multiple")
    assert note["text"]["params"]["k"] == {"plain": "2"} and note["text"]["params"]["w"]["latex"].count("-3") == 1


def test_a_matrix_whose_eigenspace_is_too_small_is_a_rejected_result():
    trace = solve(JORDAN)
    summary = trace["summary"]
    assert summary["diagonalisable"] is False and summary["real"] is True
    assert [(e["multiplicity"], e["dimension"]) for e in summary["eigenvalues"]] == [(2, 1), (1, 1)]
    assert trace["conclusion"][0]["tone"] == "rejected" and trace["conclusion"][0]["text"]["key"] == "diag.conclusion.small"
    assert top_kinds(trace)[-1] == "diag.diagonalisable"
    assert [q["kind"] for q in trace["questions"]] == ["diag.polynomial", "diag.eigenvalues", "diag.eigenvector", "diag.diagonalisable"]
    assert next(b for b in trace["steps"][-1]["blocks"] if b["text"]["key"].startswith("diag.diag.no"))


@pytest.mark.parametrize("matrix", [NOT_REAL, MIXED])
def test_a_factor_without_a_real_root_stops_with_an_explained_result(matrix):
    trace = solve(matrix)
    summary = trace["summary"]
    assert summary["real"] is False and summary["diagonalisable"] is False and summary["D"] is None and summary["P"] is None
    assert trace["conclusion"][0]["tone"] == "rejected" and trace["conclusion"][0]["text"]["key"] == "diag.conclusion.complex"
    assert top_kinds(trace) == ["diag.polynomial", "diag.eigenvalues"]
    assert all(e["dimension"] is None for e in summary["eigenvalues"])
    assert {lam for lam, _ in eigenvalues_of(trace)} == ({2, 3} if matrix is MIXED else set())


def test_irrational_eigenvalues_stay_exact():
    trace = solve(IRRATIONAL)
    assert [lam for lam, _ in eigenvalues_of(trace)] == [1 - sqrt(6), 1 + sqrt(6)]
    assert all(v["role"] != "float" and "Float" not in v["exact"] for v in trace["values"].values())
    p = Matrix([[exact(c) for c in row] for row in trace["summary"]["P"]])
    assert p.shape == (2, 2) and any(not c.is_Rational for c in p)


def test_a_symmetric_matrix_and_n_distinct_eigenvalues_mention_the_shortcuts():
    keys = lambda trace: [b["text"]["key"] for s in trace["steps"] if s["kind"] == "diag.diagonalisable" for b in s["blocks"] if b["type"] == "paragraph"]
    assert "diag.diag.shortcut.symmetric" in keys(solve(SYMMETRIC)) and "diag.diag.shortcut.distinct" not in keys(solve(SYMMETRIC))
    assert "diag.diag.shortcut.distinct" in keys(solve(THREE)) and "diag.diag.shortcut.symmetric" not in keys(solve(THREE))
    both = keys(solve([["2", "1"], ["1", "2"]]))
    assert "diag.diag.shortcut.distinct" in both and "diag.diag.shortcut.symmetric" in both


def test_a_triangular_matrix_has_its_diagonal_as_spectrum():
    trace = solve(TRIANGULAR)
    assert [lam for lam, _ in eigenvalues_of(trace)] == [-1, 2, 5]
    polynomial = next(s for s in trace["steps"] if s["kind"] == "diag.polynomial")
    assert any(b["type"] == "paragraph" and b["text"]["key"] == "det.triangular.lower" for b in polynomial["blocks"])


def test_a_fourth_order_matrix_with_a_double_eigenvalue():
    trace = solve(ORDER4)
    assert [(lam, m) for lam, m in eigenvalues_of(trace)] == [(1, 2), (3, 1), (9, 1)]
    assert trace["summary"]["diagonalisable"] is True and trace["summary"]["order"] == 4


def test_the_entries_of_a_minus_lambda_i_keep_the_ids_of_a():
    trace = solve(TWO)
    shown = next(b for b in trace["steps"][0]["blocks"] if b["type"] == "matrices" and b["items"][0].get("latex", "").startswith("A - "))["items"][1]
    given = trace["intro"][1]["items"][1]["cellValues"]
    assert shown["cellValues"][0][1] == given[0][1] and shown["cellValues"][1][0] == given[1][0]
    assert shown["cellValues"][0][0] != given[0][0]


def test_input_errors_name_the_field():
    cases = {
        "diag.error.size": [["3"]],
        "matrix.error.not_square": [["1", "2", "3"], ["4", "5", "6"]],
        "matrix.error.too_large": [[str(i + j) for j in range(5)] for i in range(5)],
        "matrix.error.shape": [["1", "2"], ["3"]],
    }
    for key, matrix in cases.items():
        with pytest.raises(InvalidInput) as error:
            page.solve({"matrix": matrix}, OPTIONS)
        assert error.value.message_key == key and error.value.field == "matrix"
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["1", "m"], ["3", "4"]]}, OPTIONS)
    assert error.value.message_key == "diag.error.entry" and error.value.field == "matrix.0.1"
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["1", "2"], ["3", "sqrt(2)"]]}, OPTIONS)
    assert error.value.message_key == "diag.error.entry" and error.value.field == "matrix.1.1"
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["1", "2"], ["3", "4+"]]}, OPTIONS)
    assert error.value.field == "matrix.1.1"
    with pytest.raises(InvalidInput):
        page.solve({}, OPTIONS)


def test_an_irreducible_factor_of_degree_three_with_real_roots_is_refused():
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["0", "1", "0"], ["0", "0", "1"], ["-1", "3", "0"]]}, OPTIONS)  # l^3 - 3l + 1
    assert error.value.message_key == "diag.error.degree" and error.value.field == "matrix"


# ----- practice -----

def test_the_polynomial_is_checked_with_any_spelling_and_the_opposite_convention_is_accepted():
    context = {"matrix": TWO}  # l^2 - 7l + 10
    for spelled in ("l^2 - 7l + 10", "(l-2)(l-5)", "lambda^2 - 7*lambda + 10", "x^2-7x+10", "λ^2 - 7λ + 10"):
        assert page.check("diag.polynomial", {"value": spelled}, context) == {"verdict": "correct"}
    assert page.check("diag.polynomial", {"value": "l^2 - 7l + 12"}, context)["noteKey"] == "diag.check.polynomial"
    assert page.check("diag.polynomial", {"value": "-l^2 + 7l - 10"}, context)["noteKey"] == "diag.check.polynomial_sign"
    cubic = {"matrix": THREE}  # -(l - 2)(l - 3)(l - 4)
    assert page.check("diag.polynomial", {"value": "-(l-2)(l-3)(l-4)"}, cubic)["verdict"] == "correct"
    alternative = page.check("diag.polynomial", {"value": "(l-2)(l-3)(l-4)"}, cubic)
    assert alternative["verdict"] == "valid-alternative" and alternative["noteKey"] == "diag.check.polynomial_convention"
    with pytest.raises(InvalidInput):
        page.check("diag.polynomial", {"value": ""}, context)
    with pytest.raises(InvalidInput):
        page.check("diag.polynomial", {"value": "y^2"}, context)


def test_the_eigenvalues_are_accepted_in_any_order_with_a_note():
    context = {"matrix": IRRATIONAL}  # 1 - sqrt(6), 1 + sqrt(6)
    assert page.check("diag.eigenvalues", {"values": {"0": "1-sqrt(6)", "1": "1+sqrt(6)"}}, context) == {"verdict": "correct"}
    swapped = page.check("diag.eigenvalues", {"values": {"0": "1+sqrt(6)", "1": "1-sqrt(6)"}}, context)
    assert swapped["verdict"] == "valid-alternative" and swapped["noteKey"] == "diag.check.eigenvalues_order"
    wrong = page.check("diag.eigenvalues", {"values": {"0": "1-sqrt(6)", "1": "3"}}, context)
    assert wrong["verdict"] == "incorrect" and wrong["wrong"] == ["1"] and wrong["noteKey"] == "diag.check.eigenvalues"
    twice = page.check("diag.eigenvalues", {"values": {"0": "1-sqrt(6)", "1": "1-sqrt(6)"}}, context)
    assert twice["wrong"] == ["1"]
    opposite = page.check("diag.eigenvalues", {"values": {"0": "-2", "1": "5"}}, {"matrix": TWO})
    assert opposite["noteKey"] == "diag.check.eigenvalues_sign" and opposite["wrong"] == ["0"]
    blank = page.check("diag.eigenvalues", {"values": {"0": "2"}}, {"matrix": TWO})
    assert blank["wrong"] == ["1"]
    with pytest.raises(InvalidInput):
        page.check("diag.eigenvalues", {"values": {}}, {"matrix": NOT_REAL})
    # The distinct eigenvalues only: a double eigenvalue is asked once.
    assert page.check("diag.eigenvalues", {"values": {"0": "1", "1": "3", "2": "9"}}, {"matrix": ORDER4}) == {"verdict": "correct"}


def test_the_eigenvector_question_accepts_any_basis_of_the_largest_eigenspace():
    context = {"matrix": DOUBLE}  # the largest eigenvalue, 2, has a single eigenvector
    reference = solve(DOUBLE)["summary"]["eigenvalues"][-1]["basis"]
    column = [str(exact(c)) for c in reference[0]]
    answer = {"matrix": [[c] for c in column]}
    assert page.check("diag.eigenvector", answer, context) == {"verdict": "correct"}
    doubled = {"matrix": [[str(2 * exact(c))] for c in reference[0]]}
    assert page.check("diag.eigenvector", doubled, context)["verdict"] == "valid-alternative"
    zero = page.check("diag.eigenvector", {"matrix": [["0"], ["0"], ["0"]]}, context)
    assert zero["verdict"] == "incorrect" and zero["noteKey"] == "diag.check.eigenvector_zero"
    wrong = page.check("diag.eigenvector", {"matrix": [["1"], ["1"], ["1"]]}, context)
    assert wrong["noteKey"] == "diag.check.eigenvector"
    with pytest.raises(InvalidInput):
        page.check("diag.eigenvector", {"matrix": [["1", "2"], ["1", "2"], ["1", "2"]]}, context)
    with pytest.raises(InvalidInput):
        page.check("diag.eigenvector", {"matrix": [["x"], ["1"], ["1"]]}, context)


def test_the_eigenvector_question_with_a_two_dimensional_eigenspace():
    context = {"matrix": WIDE}  # the largest eigenvalue, 4, has the eigenspace spanned by (0, 1, 0) and (0, 0, 1)
    reference = [["0", "0"], ["1", "0"], ["0", "1"]]
    assert page.check("diag.eigenvector", {"matrix": reference}, context) == {"verdict": "correct"}
    other_basis = page.check("diag.eigenvector", {"matrix": [["0", "0"], ["1", "1"], ["1", "-1"]]}, context)
    assert other_basis["verdict"] == "valid-alternative" and other_basis["noteKey"] == "diag.check.eigenvector_alternative"
    dependent = page.check("diag.eigenvector", {"matrix": [["0", "0"], ["1", "2"], ["0", "0"]]}, context)
    assert dependent["verdict"] == "incorrect" and dependent["noteKey"] == "diag.check.eigenvector_dependent" and dependent["params"] == {"d": "2"}
    mixed = page.check("diag.eigenvector", {"matrix": [["0", "3"], ["1", "0"], ["0", "-2"]]}, context)  # second column: eigenvector for 1
    assert mixed["noteKey"] == "diag.check.eigenvector_other" and mixed["params"] == {"lam": "4", "mu": "1", "col": "2"}
    with pytest.raises(InvalidInput):  # one column where two are asked
        page.check("diag.eigenvector", {"matrix": [["0"], ["1"], ["0"]]}, context)


def test_an_eigenvector_of_another_eigenvalue_is_recognised():
    context = {"matrix": TWO}  # 2 and 5: the largest is 5, with (1, 1); for 2 the vector is (1, -2)
    other = page.check("diag.eigenvector", {"matrix": [["1"], ["-2"]]}, context)
    assert other["verdict"] == "incorrect" and other["noteKey"] == "diag.check.eigenvector_other" and other["params"]["mu"] == "2"
    assert page.check("diag.eigenvector", {"matrix": [["1"], ["1"]]}, context)["verdict"] in ("correct", "valid-alternative")
    irrational = {"matrix": IRRATIONAL}
    reference = solve(IRRATIONAL)["summary"]["eigenvalues"][-1]["basis"][0]
    typed = {"matrix": [[str(exact(c)).replace("**", "^")] for c in reference]}
    assert page.check("diag.eigenvector", typed, irrational) == {"verdict": "correct"}
    assert page.check("diag.eigenvector", {"matrix": [["sqrt(6)"], ["2"]]}, irrational)["verdict"] == "valid-alternative"


def test_diagonalisable_or_not():
    assert page.check("diag.diagonalisable", {"choice": "yes"}, {"matrix": TWO}) == {"verdict": "correct"}
    assert page.check("diag.diagonalisable", {"choice": "no"}, {"matrix": TWO})["noteKey"] == "diag.check.diag_is"
    assert page.check("diag.diagonalisable", {"choice": "no"}, {"matrix": JORDAN})["verdict"] == "correct"
    small = page.check("diag.diagonalisable", {"choice": "yes"}, {"matrix": JORDAN})
    assert small["noteKey"] == "diag.check.diag_small" and small["params"] == {"lam": "2", "m": "2", "d": "1"} and small["wrong"] == ["yes"]
    assert page.check("diag.diagonalisable", {"choice": "yes"}, {"matrix": NOT_REAL})["noteKey"] == "diag.check.diag_complex"
    assert page.check("diag.diagonalisable", {"choice": "no"}, {"matrix": MIXED})["verdict"] == "correct"
    with pytest.raises(InvalidInput):
        page.check("diag.diagonalisable", {}, {"matrix": TWO})


def test_p_is_correct_when_it_is_invertible_and_ap_equals_pd():
    context = {"matrix": TWO}  # D = diag(2, 5); eigenvectors (1, -2) and (1, 1)
    assert page.check("diag.p", {"matrix": [["1", "1"], ["-2", "1"]]}, context) == {"verdict": "correct"}
    assert page.check("diag.p", {"matrix": [["-2", "3"], ["4", "3"]]}, context) == {"verdict": "correct"}  # other multiples
    swapped = page.check("diag.p", {"matrix": [["1", "1"], ["1", "-2"]]}, context)
    assert swapped["verdict"] == "incorrect" and swapped["noteKey"] == "diag.check.p_order"
    repeated = page.check("diag.p", {"matrix": [["1", "2"], ["-2", "-4"]]}, context)  # both columns are eigenvectors, but dependent
    assert repeated["verdict"] == "incorrect" and repeated["noteKey"] == "diag.check.p_singular"
    bad = page.check("diag.p", {"matrix": [["1", "1"], ["0", "1"]]}, context)
    assert bad["noteKey"] == "diag.check.p_columns" and bad["params"] == {"col": "1"}
    double = {"matrix": DOUBLE}
    reference = solve(DOUBLE)["summary"]["P"]
    typed = [[str(exact(c)) for c in row] for row in reference]
    assert page.check("diag.p", {"matrix": typed}, double) == {"verdict": "correct"}
    with pytest.raises(InvalidInput):
        page.check("diag.p", {"matrix": [["1", "1"], ["1", "1"]]}, {"matrix": JORDAN})


def test_checks_refuse_what_does_not_apply():
    with pytest.raises(InvalidInput):
        page.check("diag.other", {}, {"matrix": TWO})
    with pytest.raises(InvalidInput):
        page.check("diag.eigenvector", {"matrix": [["1"], ["1"]]}, {"matrix": NOT_REAL})
    with pytest.raises(InvalidInput):
        page.check("diag.p", {"matrix": [["1", "1"], ["1", "1"]]}, {"matrix": NOT_REAL})


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_solvable(level):
    seen = set()
    for seed in range(25):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        trace = solve(exercise["matrix"])
        a = matrix_of(exercise["matrix"])
        order = 2 if level == 1 else a.rows
        assert a.rows == order and (level != 3 or order == 3) and all(c.is_Integer for c in a)
        summary = trace["summary"]
        assert summary["real"] is True
        assert all(exact(e["value"]).is_Integer for e in summary["eigenvalues"])
        assert all(all(exact(c).is_Rational for c in v) for e in summary["eigenvalues"] for v in e["basis"])
        seen.add((a.rows, len(summary["eigenvalues"]), summary["diagonalisable"]))
        if summary["diagonalisable"]:
            context = {"matrix": exercise["matrix"]}
            p = [[str(exact(c)) for c in row] for row in summary["P"]]
            assert page.check("diag.p", {"matrix": p}, context)["verdict"] == "correct"
            values = {str(i): str(exact(e["value"])) for i, e in enumerate(summary["eigenvalues"])}
            assert page.check("diag.eigenvalues", {"values": values}, context)["verdict"] == "correct"
    if level == 1:
        assert seen == {(2, 2, True)}
    if level == 2:
        assert (3, 3, True) in seen and (2, 1, False) in seen
    if level == 3:
        assert {(3, 2, True), (3, 2, False)} <= seen


@settings(max_examples=25, deadline=None)
@given(st.integers(0, 10_000), st.lists(st.integers(-4, 4), min_size=2, max_size=4, unique=True))
def test_agrees_with_sympy_on_matrices_built_as_p_d_p_inverse(seed, eigenvalues):
    n = len(eigenvalues)
    p = page._unimodular(random.Random(seed), n)
    d = Matrix.diag(*eigenvalues)
    a = p * d * p.inv()
    trace = solve([[str(c) for c in a.row(i)] for i in range(n)])
    summary = trace["summary"]
    assert summary["diagonalisable"] is True and summary["order"] == n
    assert {lam: m for lam, m in eigenvalues_of(trace)} == {lam: 1 for lam in eigenvalues}
    found_d = Matrix([[exact(c) for c in row] for row in summary["D"]])
    found_p = Matrix([[exact(c) for c in row] for row in summary["P"]])
    assert found_d == Matrix.diag(*sorted(eigenvalues))
    assert found_p.inv() * a * found_p == found_d


def test_the_page_is_registered_with_the_engine():
    trace = api.solve(page.PAGE, {"matrix": TWO}, OPTIONS)
    assert trace["page"] == "diagonalisation"
    assert api.check(page.PAGE, "diag.diagonalisable", {"choice": "yes"}, {"matrix": TWO}) == {"verdict": "correct"}
    assert api.generate(page.PAGE, 1, 3) == page.generate(1, 3)
