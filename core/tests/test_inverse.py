"""The inverse page: three methods, valid traces, exact values, practice checks, generator."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Matrix, cancel, eye, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.algebre import inverse as page

OPTIONS = {"locale": "fr", "rounding": 4}
METHODS = ["comatrice", "systeme", "gauss-jordan"]
ORDER2 = [["2", "5"], ["1", "3"]]
INTEGER_INVERSE = [["1", "2", "0"], ["0", "1", "3"], ["0", "0", "1"]]
FRACTIONS = [["2", "0", "1"], ["1", "3", "-1"], ["0", "2", "4"]]
SWAPS = [["0", "1", "2"], ["3", "0", "1"], ["1", "1", "0"]]
ORDER4 = [["2", "1", "0", "3"], ["1", "2", "0", "2"], ["0", "3", "1", "1"], ["4", "1", "0", "1"]]
SINGULAR = [["1", "2", "3"], ["2", "4", "6"], ["1", "1", "1"]]
SINGULAR2 = [["2", "-4"], ["-1", "2"]]
PARAMETER = [["m", "1", "1"], ["1", "m", "1"], ["1", "1", "m"]]
PARAMETER2 = [["a", "1"], ["2", "3"]]
INVERTIBLE = [ORDER2, INTEGER_INVERSE, FRACTIONS, SWAPS, ORDER4, PARAMETER, PARAMETER2]


def solve(matrix, method="comatrice"):
    trace = page.solve({"matrix": matrix, "method": method}, OPTIONS)
    assert_valid_trace(trace)
    return trace


def exact(matrix):
    return Matrix(page._parse(matrix))


def read(rows):
    return Matrix([[sympify(c) for c in row] for row in rows])


def zero_matrix(matrix):
    return matrix.applyfunc(cancel) == Matrix.zeros(*matrix.shape)


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("matrix", INVERTIBLE)
def test_every_method_gives_a_valid_trace_and_the_exact_inverse(method, matrix):
    trace = solve(matrix, method)
    summary = trace["summary"]
    assert summary["invertible"] is True and summary["order"] == len(matrix)
    inverse = read(summary["inverse"])
    a = exact(matrix)
    assert zero_matrix(inverse - a.inv())
    assert zero_matrix(a * inverse - eye(len(matrix)))
    assert zero_matrix(read(summary["comatrix"]) - a.adjugate().T)
    assert (sympify(summary["determinant"]) - a.det()).expand() == 0


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("matrix", [SINGULAR, SINGULAR2])
def test_a_singular_matrix_is_explained_not_refused(method, matrix):
    trace = solve(matrix, method)
    assert trace["summary"]["invertible"] is False
    assert trace["summary"]["inverse"] is None and trace["summary"]["comatrix"] is None
    assert [b["text"]["key"] for b in trace["conclusion"]] == ["inverse.conclusion.singular"]
    assert [q["id"] for q in trace["questions"]] == ["determinant", "invertible"]
    assert not any(step["kind"] == "inverse.check" for step in trace["steps"])


def test_the_comatrix_method_follows_the_course():
    trace = solve(FRACTIONS)
    assert [p["id"] for p in trace["phases"]] == ["determinant", "comatrice", "inverse", "verification"]
    cofactors = [s for s in trace["steps"] if s["kind"] == "inverse.cofactor"]
    assert len(cofactors) == 9 and all(s.get("collapsed") for s in cofactors)
    assert all(s["title"]["key"] == "inverse.cofactor.title" for s in cofactors)
    # The value of the cofactor at (2, 1) is its signed minor: -(0*4 - 1*2) = 2.
    exact_values = {sympify(v["exact"]) for s in cofactors for v in (trace["values"][i] for i in s["values"])}
    assert 2 in exact_values
    kinds = [s["kind"] for s in trace["steps"] if s["parentId"] is None]
    assert kinds == ["inverse.determinant", "inverse.invertible", "inverse.comatrix", "inverse.transpose", "inverse.divide", "inverse.check"]
    assert [q["id"] for q in trace["questions"]] == ["determinant", "invertible", "comatrix", "inverse"]
    assert trace["questions"][2]["shape"] == {"rows": 3, "cols": 3}
    last = trace["steps"][-1]
    assert [b["text"]["key"] for b in last["blocks"] if b["type"] == "callout"] == ["inverse.alternative.comatrice"]


def test_the_order_4_cofactors_fold_their_own_minors():
    trace = solve(ORDER4)
    cofactors = [s for s in trace["steps"] if s["kind"] == "inverse.cofactor"]
    assert len(cofactors) == 16
    nested = [s for s in trace["steps"] if s["kind"] == "det.minor" and s["parentId"] in {c["id"] for c in cofactors}]
    assert nested and all(s.get("collapsed") for s in nested)


def test_every_inverse_entry_has_its_derivation_and_provenance():
    trace = solve(ORDER2)
    divide = next(s for s in trace["steps"] if s["kind"] == "inverse.divide")
    entries = [trace["values"][i] for i in divide["values"]]
    assert len(entries) == 4 and all(v["role"] == "inverse" and v["producedBy"] == divide["id"] and v["derivation"] for v in entries)


def test_a_parameter_gives_a_conditional_inverse():
    trace = solve(PARAMETER)
    texts = [b["text"]["key"] for step in trace["steps"] for b in step["blocks"] if b["type"] == "callout"]
    assert "inverse.parameter" in texts
    assert [b["text"]["key"] for b in trace["conclusion"]] == ["inverse.conclusion", "inverse.conclusion.parameter"]
    assert [q["id"] for q in trace["questions"]] == ["determinant", "comatrix", "inverse"]


def test_the_system_method_reuses_the_elimination_and_reads_the_matrix():
    trace = solve(FRACTIONS, "systeme")
    assert [p["id"] for p in trace["phases"]] == ["echelonnement", "resolution", "lecture", "verification"]
    assert trace["intro"][-2]["text"]["key"] == "inverse.system.intro" and trace["intro"][-1]["type"] == "system"
    assert [b["text"]["key"] for b in trace["conclusion"]] == ["inverse.conclusion"]
    read_step = next(s for s in trace["steps"] if s["kind"] == "inverse.system_read")
    assert len(read_step["values"]) == 9
    assert [q["id"] for q in trace["questions"]] == ["determinant", "invertible", "inverse"]
    callouts = [b["text"]["key"] for b in trace["steps"][-1]["blocks"] if b["type"] == "callout"]
    assert callouts == ["inverse.alternative.systeme"]


def test_gauss_jordan_is_labelled_outside_the_course_and_ends_with_the_identity():
    trace = solve(SWAPS, "gauss-jordan")
    assert trace["intro"][0]["type"] == "callout" and trace["intro"][0]["tone"] == "hors-programme"
    assert [p["id"] for p in trace["phases"]] == ["reduction", "lecture", "verification"]
    rule_keys = {b["text"]["key"] for s in trace["steps"] for b in s["blocks"] if b["type"] == "paragraph"}
    assert "inverse.gj.pivot.swap_zero" in rule_keys or "inverse.gj.pivot.swap_unit" in rule_keys
    items = [item for s in trace["steps"] if s["kind"] == "inverse.gj_column" for b in s["blocks"] if b["type"] == "matrices" for item in b["items"] if item["kind"] == "matrix"]
    assert items and all(item["augmented"] == 3 for item in items)
    assert [b["text"]["key"] for b in trace["conclusion"]] == ["inverse.conclusion"]


def test_gauss_jordan_stops_when_no_pivot_is_left():
    trace = solve(SINGULAR2, "gauss-jordan")
    assert any(s["kind"] == "inverse.gj_stuck" for s in trace["steps"])


def test_input_errors_name_the_field():
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["1", "2", "3"], ["4", "5", "6"]]}, OPTIONS)
    assert error.value.message_key == "matrix.error.not_square"
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["1", "2"], ["3", "x+"]]}, OPTIONS)
    assert error.value.field == "matrix.1.1"
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["5"]]}, OPTIONS)
    assert error.value.message_key == "inverse.error.too_small"
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["1"] * 5] * 5}, OPTIONS)
    assert error.value.message_key == "matrix.error.too_large"
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": ORDER2, "method": "cramer"}, OPTIONS)
    assert error.value.field == "method"


# ----- Practice -----

def text_rows(matrix):
    return [[str(c) for c in row] for row in matrix.tolist()]


def test_the_determinant_and_the_invertibility_are_checked():
    context = {"matrix": FRACTIONS}  # determinant 2*(12+2) + 1*(2) = 30
    assert page.check("inverse.determinant", {"value": "30"}, context)["verdict"] == "correct"
    assert page.check("inverse.determinant", {"value": "-30"}, context)["noteKey"] == "inverse.check.determinant_sign"
    assert page.check("inverse.determinant", {"value": "3"}, context)["noteKey"] == "inverse.check.determinant"
    with pytest.raises(InvalidInput):
        page.check("inverse.determinant", {"value": ""}, context)
    assert page.check("inverse.determinant", {"value": "(m-1)^2 (m+2)"}, {"matrix": PARAMETER})["verdict"] == "correct"
    assert page.check("inverse.invertible", {"choice": "yes"}, context)["verdict"] == "correct"
    assert page.check("inverse.invertible", {"choice": "no"}, context)["noteKey"] == "inverse.check.invertible"
    assert page.check("inverse.invertible", {"choice": "no"}, {"matrix": SINGULAR})["verdict"] == "correct"
    assert page.check("inverse.invertible", {"choice": "yes"}, {"matrix": SINGULAR})["verdict"] == "incorrect"


def test_the_comatrix_is_checked_and_its_typical_mistakes_are_recognised():
    context = {"matrix": FRACTIONS}
    a = exact(FRACTIONS)
    com = a.adjugate().T
    assert page.check("inverse.comatrix", {"matrix": text_rows(com)}, context)["verdict"] == "correct"
    minors = Matrix(3, 3, lambda i, j: a.minor(i, j))
    signs = page.check("inverse.comatrix", {"matrix": text_rows(minors)}, context)
    assert signs["verdict"] == "incorrect" and signs["noteKey"] == "inverse.check.comatrix_signs" and signs["wrong"]
    assert page.check("inverse.comatrix", {"matrix": text_rows(com.T)}, context)["noteKey"] == "inverse.check.comatrix_transposed"
    assert page.check("inverse.comatrix", {"matrix": text_rows(Matrix.zeros(3, 3))}, context)["noteKey"] == "inverse.check.comatrix"
    assert page.check("inverse.comatrix", {"matrix": [["1", "2"], ["3", "4"]]}, context)["noteKey"] == "inverse.check.shape"


def test_the_inverse_is_checked_with_exact_fractions():
    context = {"matrix": FRACTIONS}
    a = exact(FRACTIONS)
    inverse = a.inv()
    typed = [[str(c) for c in row] for row in inverse.tolist()]
    assert page.check("inverse.inverse", {"matrix": typed}, context)["verdict"] == "correct"
    assert page.check("inverse.inverse", {"matrix": [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]]}, context)["noteKey"] == "inverse.check.inverse"
    # Decimals are read exactly.
    assert page.check("inverse.inverse", {"matrix": [["0,5", "0"], ["0", "0.25"]]}, {"matrix": [["2", "0"], ["0", "4"]]})["verdict"] == "correct"
    cof = a.adjugate().T
    forgot_transpose = (cof / a.det()).tolist()
    assert page.check("inverse.inverse", {"matrix": [[str(c) for c in row] for row in forgot_transpose]}, context)["noteKey"] == "inverse.check.inverse_transpose"
    forgot_division = a.adjugate().tolist()
    assert page.check("inverse.inverse", {"matrix": [[str(c) for c in row] for row in forgot_division]}, context)["noteKey"] == "inverse.check.inverse_divide"
    assert page.check("inverse.inverse", {"matrix": text_rows(inverse * 2)}, context)["noteKey"] == "inverse.check.inverse"
    with pytest.raises(InvalidInput):
        page.check("inverse.inverse", {"matrix": [["1", "0"], ["0", "1"]]}, {"matrix": SINGULAR2})


def test_the_inverse_with_a_parameter_is_compared_symbolically():
    context = {"matrix": PARAMETER2}  # [[a, 1], [2, 3]], determinant 3a - 2
    typed = [["3/(3a-2)", "-1/(3a-2)"], ["-2/(3a-2)", "a/(3a-2)"]]
    assert page.check("inverse.inverse", {"matrix": typed}, context)["verdict"] == "correct"
    assert page.check("inverse.inverse", {"matrix": [["3", "-1"], ["-2", "a"]]}, context)["noteKey"] == "inverse.check.inverse_divide"


def test_an_unknown_question_is_refused():
    with pytest.raises(InvalidInput):
        page.check("inverse.nothing", {}, {"matrix": ORDER2})


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_solvable(level):
    sizes = {1: 2, 2: 3, 3: 3}
    for seed in range(15):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed) and exercise["method"] == "comatrice"
        assert len(exercise["matrix"]) == sizes[level]
        trace = solve(exercise["matrix"])
        det = sympify(trace["summary"]["determinant"])
        if level == 1:
            assert abs(det) in (1, 2)
        if level == 2:
            assert 1 <= abs(det) <= 4
        if trace["summary"]["invertible"]:
            reference = [[str(c) for c in row] for row in read(trace["summary"]["inverse"]).tolist()]
            assert page.check("inverse.inverse", {"matrix": reference}, {"matrix": exercise["matrix"]})["verdict"] == "correct"
            assert page.check("inverse.comatrix", {"matrix": [[str(c) for c in row] for row in read(trace["summary"]["comatrix"]).tolist()]}, {"matrix": exercise["matrix"]})["verdict"] == "correct"
        else:
            assert level == 3 and det == 0


def test_level_3_sometimes_gives_a_singular_matrix():
    singular = [seed for seed in range(40) if sympify(solve(page.generate(3, seed)["matrix"])["summary"]["determinant"]) == 0]
    assert 2 <= len(singular) <= 20


@settings(max_examples=25, deadline=None)
@given(st.integers(2, 3).flatmap(lambda n: st.lists(st.lists(st.integers(-4, 4), min_size=n, max_size=n), min_size=n, max_size=n)))
def test_the_three_methods_agree_with_sympy_on_random_matrices(rows):
    matrix = [[str(c) for c in row] for row in rows]
    a = Matrix(rows)
    for method in METHODS:
        summary = solve(matrix, method)["summary"]
        if a.det() == 0:
            assert summary["invertible"] is False
        else:
            assert summary["invertible"] is True
            assert read(summary["inverse"]) == a.inv()


def test_the_page_is_registered_with_the_engine():
    trace = api.solve(page.PAGE, {"matrix": ORDER2, "method": "comatrice"}, OPTIONS)
    assert trace["page"] == "inverse"
    assert api.solve(page.PAGE, {"matrix": ORDER2}, OPTIONS)["input"]["method"] == "comatrice"


def _all_latex(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("latex", "derivation") and isinstance(value, str):
                yield value
            else:
                yield from _all_latex(value)
    elif isinstance(node, list):
        for value in node:
            yield from _all_latex(value)


def test_a_determinant_of_one_drops_the_factor_and_says_why():
    trace = solve(INTEGER_INVERSE)
    assert not [text for text in _all_latex(trace) if r"\frac{1}{1}" in text]
    keys = [block["text"]["key"] for step in trace["steps"] for block in step["blocks"] if block["type"] == "paragraph"]
    assert "inverse.divide.unit" in keys and "inverse.divide.simplify" not in keys
    # another determinant keeps the factor and the sentence about simplifying
    other = [block["text"]["key"] for step in solve(FRACTIONS)["steps"] for block in step["blocks"] if block["type"] == "paragraph"]
    assert "inverse.divide.simplify" in other and "inverse.divide.unit" not in other
