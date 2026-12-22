"""The sous-espaces page: really verified conditions, real counter-examples, bases, practice checks, generator."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Integer, Matrix, Rational, sympify

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.algebre import sous_espaces as page

OPTIONS = {"locale": "fr", "rounding": 4}
PLANE = {"n": 3, "equations": ["x + y = 2z"]}
LINE2 = {"n": 2, "equations": ["y = 3x"]}
LINE3 = {"n": 3, "equations": ["x + 2y = z", "y - z = 0"]}
SPACE4 = {"n": 4, "equations": ["x + t = y", "z = 2x - t"]}
REDUNDANT = {"n": 3, "equations": ["x - y = 0", "2x - 2y = 0", "z = 0"]}
TRIVIAL = {"n": 2, "equations": ["x = 0", "y = 0"]}
EVERYTHING = {"n": 2, "equations": ["x + y = x + y"]}
AFFINE = {"n": 2, "equations": ["y = 3x + 2"]}
AFFINE3 = {"n": 3, "equations": ["x + y + z = 1", "x = y"]}
EMPTY_AFFINE = {"n": 2, "equations": ["x = 1", "x = 2"]}
CONE = {"n": 3, "equations": ["x^2 + y^2 = z^2"]}
PRODUCT = {"n": 2, "equations": ["x*y = 0"]}
HALF_PLANE = {"n": 2, "equations": ["x = abs(x)"]}
HIDDEN = {"n": 2, "equations": ["x^2 = 0"]}
LINEAR_CASES = [PLANE, LINE2, LINE3, SPACE4, REDUNDANT, TRIVIAL, EVERYTHING, {"n": 4, "equations": ["x = y", "y = z", "z = t"]}]


def solve(input):
    trace = page.solve(input, OPTIONS)
    assert_valid_trace(trace)
    return trace


def top(trace):
    return [step["kind"] for step in trace["steps"] if step["parentId"] is None]


def study(input):
    return page._study(input)[0]


def exact(vector):
    return [sympify(c) for c in vector]


def math_lines(trace):
    return [block["latex"] for step in trace["steps"] for block in step["blocks"] if block["type"] == "math"]


@pytest.mark.parametrize("input", LINEAR_CASES)
def test_a_linear_set_is_a_subspace_whose_dimension_is_n_minus_the_rank(input):
    trace = solve(input)
    s = study(input)
    rows = Matrix(s.coefficients())
    summary = trace["summary"]
    assert summary["kind"] == "linear" and summary["subspace"] is True and summary["failed"] is None
    assert summary["dimension"] == s.n - rows.rank()
    basis = [exact(vector) for vector in summary["basis"]]
    assert len(basis) == summary["dimension"]
    for vector in basis:
        assert s.member(vector)
    if basis:
        assert Matrix(basis).rank() == len(basis)
        # Every solution of the system is a combination of the basis: same dimension, so same space.
        assert Matrix(basis).rank() == len(rows.nullspace())
    assert trace["conclusion"][0]["tone"] == "result"


def test_the_three_conditions_are_examined_in_the_courses_order_then_the_basis():
    trace = solve(PLANE)
    assert top(trace) == ["sousespaces.zero", "sousespaces.sum", "sousespaces.scalar", "sousespaces.system", "sousespaces.basis"]
    assert [p["id"] for p in trace["phases"]] == ["conditions", "basis"]
    system = next(step for step in trace["steps"] if step["kind"] == "sousespaces.system")
    children = [s for s in trace["steps"] if s["parentId"] == system["id"]]
    assert children and all(child["collapsed"] and child["kind"].startswith("gauss.") for child in children)
    assert trace["summary"]["dimension"] == 2
    assert [q["kind"] for q in trace["questions"]] == ["sousespaces.conditions", "sousespaces.subspace", "sousespaces.dimension", "sousespaces.basis"]
    ids = {step["id"] for step in trace["steps"]}
    assert all(q["stepId"] in ids for q in trace["questions"])
    assert trace["questions"][-1]["shape"] == {"rows": 3, "cols": 2, "colHeads": ["v_{1}", "v_{2}"]}


def test_the_zero_vector_line_is_computed_with_the_coefficients():
    lines = math_lines(solve(PLANE))
    assert "0 + 0 = 2 \\times 0" in lines


def test_the_sum_and_scalar_lines_are_written_with_the_actual_coefficients():
    lines = math_lines(solve(PLANE))
    assert any(line.startswith(r"\left(x + x'\right) + \left(y + y'\right) - 2 \times \left(z + z'\right) = ") and "0 + 0" in line for line in lines)
    assert any(line.startswith(r"\lambda x + \lambda y - 2 \times \lambda z = \lambda ") and r"\lambda \times 0" in line for line in lines)


def test_the_parametrisation_chain_matches_the_basis():
    trace = solve({"n": 3, "equations": ["x + y = 2z", "x - z = 0"]})
    assert trace["summary"]["basis"] == [["Integer(1)", "Integer(1)", "Integer(1)"]]
    chain = [line for line in math_lines(trace) if r"\mathrm{Vect}" in line]
    assert len(chain) == 1 and chain[0].startswith(r"F = \left\{ z ")
    assert any(r"\dim F = n - \mathrm{rg} = 3 - 2 = " in line for line in math_lines(trace))


def test_the_dimension_zero_set_has_no_basis_vector():
    trace = solve(TRIVIAL)
    assert trace["summary"]["dimension"] == 0 and trace["summary"]["basis"] == []
    assert trace["conclusion"][0]["text"]["key"] == "sousespaces.conclusion.trivial"
    assert [q["kind"] for q in trace["questions"]] == ["sousespaces.conditions", "sousespaces.subspace", "sousespaces.dimension"]


def test_redundant_equations_are_noted_and_do_not_change_the_dimension():
    trace = solve(REDUNDANT)
    assert trace["summary"]["dimension"] == 1
    system = next(step for step in trace["steps"] if step["kind"] == "sousespaces.system")
    assert any(block["type"] == "callout" and block["text"]["key"] == "sousespaces.system.redundant" for block in system["blocks"])


def test_the_whole_space_has_every_coordinate_free():
    trace = solve(EVERYTHING)
    assert trace["summary"]["dimension"] == 2
    assert trace["summary"]["basis"] == [["Integer(1)", "Integer(0)"], ["Integer(0)", "Integer(1)"]]


@pytest.mark.parametrize("input", [AFFINE, AFFINE3])
def test_an_affine_set_stops_at_the_zero_vector_with_its_counter_example(input):
    trace = solve(input)
    assert trace["summary"] == {"n": input["n"], "kind": "affine", "subspace": False, "failed": "zero", "dimension": None, "basis": None}
    assert top(trace) == ["sousespaces.zero"]
    assert [block["tone"] for block in trace["conclusion"] if block["type"] == "result"] == ["rejected"]
    assert trace["conclusion"][1]["text"]["key"] == "sousespaces.remark.affine"
    assert any(r"\neq" in line for line in math_lines(trace))
    assert [q["kind"] for q in trace["questions"]] == ["sousespaces.conditions", "sousespaces.subspace"]


def test_the_zero_vector_is_not_enough_for_a_non_linear_set():
    for input in (CONE, PRODUCT, HALF_PLANE):
        trace = solve(input)
        assert trace["steps"][0]["kind"] == "sousespaces.zero"
        assert any(block["type"] == "paragraph" and block["text"]["key"] == "sousespaces.zero.holds" for block in trace["steps"][0]["blocks"])


@pytest.mark.parametrize(("input", "failed"), [(CONE, "sum"), (PRODUCT, "sum"), (HALF_PLANE, "scalar")])
def test_a_non_linear_set_gets_a_real_counter_example(input, failed):
    trace = solve(input)
    s = study(input)
    decision = page._decide(s)
    example = decision["example"]
    assert trace["summary"]["subspace"] is False and trace["summary"]["failed"] == failed == decision["failed"]
    assert all(s.member(example[name]) for name in ("u", "v") if name in example) and s.member(example["u"])
    assert not s.member(example["w"])
    if failed == "sum":
        assert example["w"] == [a + b for a, b in zip(example["u"], example["v"], strict=True)]
        assert top(trace) == ["sousespaces.zero", "sousespaces.sum"]
    else:
        assert example["w"] == [example["lam"] * a for a in example["u"]]
        assert top(trace) == ["sousespaces.zero", "sousespaces.sum", "sousespaces.scalar"]
    assert trace["conclusion"][0]["tone"] == "rejected" and trace["conclusion"][0]["text"]["key"] == f"sousespaces.conclusion.{failed}"
    assert any(r"\neq" in line for line in math_lines(trace))
    assert [q["kind"] for q in trace["questions"]] == ["sousespaces.subspace"]


def test_the_cone_counter_example_is_the_small_one():
    example = page._decide(study(CONE))["example"]
    assert [list(map(int, v)) for v in (example["u"], example["v"], example["w"])] == [[0, 1, 1], [1, 0, 1], [1, 1, 2]]


def test_a_non_linear_equation_hiding_a_subspace_is_undecided_not_an_error():
    trace = solve(HIDDEN)
    assert trace["summary"] == {"n": 2, "kind": "nonlinear", "subspace": None, "failed": None, "dimension": None, "basis": None}
    assert trace["conclusion"][0]["text"]["key"] == "sousespaces.conclusion.undecided"
    assert trace["conclusion"][0]["tone"] == "result"
    assert top(trace) == ["sousespaces.zero", "sousespaces.sum", "sousespaces.scalar"]
    assert trace["questions"] == []


def test_a_function_that_is_not_a_polynomial_is_non_linear():
    assert study({"n": 2, "equations": ["y = sin(x)"]}).kind == "nonlinear"
    # No small integer point other than zero lies on the curve: the page says it cannot decide.
    assert solve({"n": 2, "equations": ["y = sin(x)"]})["summary"]["subspace"] is None
    assert solve({"n": 2, "equations": ["y = 1/x"]})["summary"]["failed"] == "zero"


def test_an_empty_affine_set_is_not_asked_the_conditions():
    trace = solve(EMPTY_AFFINE)
    assert trace["summary"]["failed"] == "zero"
    assert [q["kind"] for q in trace["questions"]] == ["sousespaces.subspace"]


def test_every_equation_must_vanish_at_zero_in_a_system_mixing_kinds():
    trace = solve({"n": 3, "equations": ["x = y", "z = x^2 + 1"]})
    assert trace["summary"]["failed"] == "zero" and trace["summary"]["kind"] == "nonlinear"


@pytest.mark.parametrize(
    ("input", "field"),
    [
        ({"n": 5, "equations": ["x = 0"]}, "n"),
        ({"n": 3, "equations": []}, "equations"),
        ({"n": 3, "equations": ["x = 0"] * 4}, "equations"),
        ({"n": 3, "equations": ["x = 0", "y = = 1"]}, "equations.1"),
        ({"n": 3, "equations": ["x = 0", ""]}, "equations.1"),
        ({"n": 2, "equations": ["x + z = 0"]}, "equations.0"),
        ({"n": 3, "equations": ["x + w = 0"]}, "equations.0"),
    ],
)
def test_bad_input_names_the_field(input, field):
    with pytest.raises(InvalidInput) as error:
        page.solve(input, OPTIONS)
    assert error.value.field == field


@settings(max_examples=20, deadline=None)
@given(
    st.lists(st.lists(st.integers(-3, 3), min_size=3, max_size=3), min_size=1, max_size=3),
)
def test_the_dimension_agrees_with_sympy_for_random_linear_systems(rows):
    equations = [page._linear_text(row, ("x", "y", "z")) + " = 0" for row in rows]
    trace = solve({"n": 3, "equations": equations})
    expected = Matrix(rows).nullspace()
    assert trace["summary"]["dimension"] == len(expected) == 3 - Matrix(rows).rank()
    basis = [exact(vector) for vector in trace["summary"]["basis"]]
    for vector in basis:
        assert Matrix(rows) * Matrix(vector) == Matrix([0] * len(rows))
    if basis:
        assert Matrix(basis).rank() == len(basis)


# ---------------------------------------------------------------------------
# Practice
# ---------------------------------------------------------------------------

def run(kind, answer, input):
    return page.check(kind, answer, input)


def test_the_conditions_question_expects_exactly_the_true_ones():
    assert run("sousespaces.conditions", {"selected": ["zero", "sum", "scalar"]}, PLANE)["verdict"] == "correct"
    assert run("sousespaces.conditions", {"selected": []}, AFFINE)["verdict"] == "correct"
    wrong = run("sousespaces.conditions", {"selected": ["sum", "scalar"]}, AFFINE)
    assert wrong["verdict"] == "incorrect" and wrong["noteKey"] == "sousespaces.check.conditions_affine" and wrong["wrong"] == ["sum", "scalar"]
    assert run("sousespaces.conditions", {"selected": ["zero"]}, PLANE)["verdict"] == "incorrect"
    assert run("sousespaces.conditions", {"selected": ["zero", "sum"]}, AFFINE)["noteKey"] == "sousespaces.check.conditions_zero_false"
    assert run("sousespaces.conditions", {"selected": ["sum"]}, AFFINE)["noteKey"] == "sousespaces.check.conditions_affine"
    assert run("sousespaces.conditions", {"selected": ["sum", "scalar"]}, PLANE)["noteKey"] == "sousespaces.check.conditions_zero_true"
    with pytest.raises(InvalidInput):
        run("sousespaces.conditions", {"selected": ["zero"]}, CONE)


def test_the_subspace_question_recognises_the_zero_vector_mistake():
    assert run("sousespaces.subspace", {"choice": "yes"}, PLANE)["verdict"] == "correct"
    assert run("sousespaces.subspace", {"choice": "no"}, CONE)["verdict"] == "correct"
    assert run("sousespaces.subspace", {"choice": "no"}, PLANE)["noteKey"] == "sousespaces.check.subspace_is"
    assert run("sousespaces.subspace", {"choice": "yes"}, CONE)["noteKey"] == "sousespaces.check.subspace_zero_only"
    assert run("sousespaces.subspace", {"choice": "yes"}, AFFINE)["noteKey"] == "sousespaces.check.subspace_zero_fails"
    with pytest.raises(InvalidInput):
        run("sousespaces.subspace", {"choice": "yes"}, HIDDEN)
    with pytest.raises(InvalidInput):
        run("sousespaces.subspace", {}, PLANE)


def test_the_dimension_question_names_the_typical_mistakes():
    assert run("sousespaces.dimension", {"value": "2"}, PLANE)["verdict"] == "correct"
    assert run("sousespaces.dimension", {"value": "3"}, PLANE)["noteKey"] == "sousespaces.check.dimension_ambient"
    assert run("sousespaces.dimension", {"value": "1"}, PLANE)["noteKey"] == "sousespaces.check.dimension_equations"
    assert run("sousespaces.dimension", {"value": "0"}, REDUNDANT)["noteKey"] == "sousespaces.check.dimension_redundant"
    assert run("sousespaces.dimension", {"value": "4"}, LINE3)["noteKey"] == "sousespaces.check.dimension"
    with pytest.raises(InvalidInput):
        run("sousespaces.dimension", {"value": "abc"}, PLANE)
    with pytest.raises(InvalidInput):
        run("sousespaces.dimension", {"value": "1"}, AFFINE)


def test_the_basis_question_accepts_the_reference_and_any_other_basis():
    reference = [exact(v) for v in solve(PLANE)["summary"]["basis"]]
    as_columns = [[str(reference[c][r]) for c in range(2)] for r in range(3)]
    assert run("sousespaces.basis", {"matrix": as_columns}, PLANE) == {"verdict": "correct"}
    other = [["1", "3"], ["1", "1"], ["1", "2"]]  # (1,1,1) and (3,1,2) satisfy x + y = 2z
    verdict = run("sousespaces.basis", {"matrix": other}, PLANE)
    assert verdict["verdict"] == "valid-alternative" and verdict["noteKey"] == "sousespaces.check.basis_alternative"
    scaled = [["2", "-1"], ["2", "1"], ["2", "0"]]  # (2,2,2) and (-1,1,0)
    assert run("sousespaces.basis", {"matrix": scaled}, PLANE)["verdict"] == "valid-alternative"


def test_the_basis_question_recognises_the_mistakes():
    outside = run("sousespaces.basis", {"matrix": [["1", "1"], ["0", "1"], ["0", "1"]]}, PLANE)
    assert outside["verdict"] == "incorrect" and outside["noteKey"] == "sousespaces.check.basis_outside" and outside["params"] == {"k": "1"} and outside["wrong"] == ["0"]
    dependent = run("sousespaces.basis", {"matrix": [["1", "2"], ["1", "2"], ["1", "2"]]}, PLANE)
    assert dependent["noteKey"] == "sousespaces.check.basis_dependent"
    zero = run("sousespaces.basis", {"matrix": [["1", "0"], ["1", "0"], ["1", "0"]]}, PLANE)
    assert zero["noteKey"] == "sousespaces.check.basis_zero"
    with pytest.raises(InvalidInput):
        run("sousespaces.basis", {"matrix": [["1"], ["1"], ["1"]]}, PLANE)
    with pytest.raises(InvalidInput):
        run("sousespaces.basis", {"matrix": [["a", "1"], ["1", "1"], ["1", "1"]]}, PLANE)
    with pytest.raises(InvalidInput):
        run("sousespaces.basis", {"matrix": [["1"]]}, CONE)
    with pytest.raises(InvalidInput):
        run("sousespaces.other", {}, PLANE)


def test_a_fraction_basis_is_read_exactly():
    other = [["1/2", "1"], ["1/2", "0"], ["1/2", "0"]]  # the second column, (1, 0, 0), does not satisfy x + y = 2z
    assert run("sousespaces.basis", {"matrix": other}, PLANE)["noteKey"] == "sousespaces.check.basis_outside"
    good = [["1/2", "-1"], ["1/2", "1"], ["1/2", "0"]]
    assert run("sousespaces.basis", {"matrix": good}, PLANE)["verdict"] == "valid-alternative"


def test_every_practice_question_of_a_trace_can_be_answered():
    for input in LINEAR_CASES + [AFFINE, CONE, HALF_PLANE]:
        trace = solve(input)
        for question in trace["questions"]:
            assert question["kind"].startswith("sousespaces.") and question["answerType"] in ("choices", "choice", "number", "matrix")
        if trace["summary"]["subspace"] is True:
            run("sousespaces.dimension", {"value": str(trace["summary"]["dimension"])}, trace["input"])


# ---------------------------------------------------------------------------
# Exercises
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_solvable(level):
    kinds = set()
    for seed in range(15):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        trace = solve(exercise)
        kinds.add(trace["summary"]["kind"])
        assert trace["summary"]["subspace"] is not None
        if level == 1:
            assert exercise["n"] in (2, 3) and len(exercise["equations"]) == 1 and trace["summary"]["subspace"] is True
        if level == 3:
            assert exercise["n"] in (3, 4)
    assert {1: {"linear"}, 2: {"linear", "affine"}, 3: {"linear", "nonlinear"}}[level] == kinds
    assert len({str(page.generate(level, seed)) for seed in range(15)}) > 5


def test_generated_non_linear_exercises_have_a_counter_example():
    found = [page.generate(3, seed) for seed in range(40)]
    non_linear = [e for e in found if study(e).kind == "nonlinear"]
    assert non_linear
    for exercise in non_linear:
        assert page._decide(study(exercise))["failed"] in ("sum", "scalar")


def test_the_exact_values_use_no_floats():
    trace = solve({"n": 3, "equations": ["x/2 + y = 3z/4"]})
    assert trace["summary"]["subspace"] is True
    assert all(isinstance(sympify(c), (Integer, Rational)) for vector in trace["summary"]["basis"] for c in vector)


def _math_lines(node):
    if isinstance(node, dict):
        if node.get("type") == "math":
            yield node["latex"]
        for value in node.values():
            yield from _math_lines(value)
    elif isinstance(node, list):
        for value in node:
            yield from _math_lines(value)


def test_typed_equations_are_echoed_in_the_order_of_the_declared_variables():
    lines = list(_math_lines(page.solve(SPACE4, OPTIONS)))
    assert any(r"x + t = y" in line for line in lines)
    assert not [line for line in lines if r"t + x" in line]
    assert any(r"z = 2 x - t" in line for line in lines)
