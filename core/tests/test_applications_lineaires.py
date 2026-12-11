"""The linear maps page: valid traces, exact values, practice checks, generator."""

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Matrix, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.algebre import applications_lineaires as page

OPTIONS = {"locale": "fr", "rounding": 4}

# Original data. The comment gives the expected nature of the map.
ONE_DIM_KERNEL = [["1", "2", "-1"], ["2", "1", "4"], ["1", "-1", "5"]]  # rank 2, kernel of dimension 1
BIJECTIVE = [["2", "1", "0"], ["1", "3", "1"], ["0", "1", "2"]]  # det = 8
SURJECTIVE = [["1", "0", "2"], ["0", "1", "-1"]]  # 2x3, rank 2, kernel of dimension 1: surjective, not injective
INJECTIVE = [["1", "2"], ["0", "1"], ["3", "-1"]]  # 3x2, rank 2: injective, not surjective
NEITHER = [["1", "2", "3"], ["2", "4", "6"], ["1", "2", "3"]]  # rank 1, kernel of dimension 2
ZERO = [["0", "0"], ["0", "0"], ["0", "0"]]
TWO_PARAMETERS = [["1", "0", "2", "-1"], ["0", "1", "1", "3"]]  # 2x4, rank 2, kernel of dimension 2
FRACTIONS = [["1/2", "1"], ["1", "2"]]  # rank 1
ENDO = [["3", "1"], ["2", "4"]]
BASIS = [["1", "1"], ["1", "2"]]  # det = 1
ENDO3 = [["1", "2", "0"], ["0", "1", "1"], ["2", "0", "1"]]
BASIS3 = [["1", "0", "1"], ["1", "1", "0"], ["0", "1", "1"]]  # det = 2


def solve(matrix, task="noyau-image", **extra):
    trace = page.solve({"matrix": matrix, "task": task, **extra}, OPTIONS)
    assert_valid_trace(trace)
    return trace


def study(matrix):
    return solve(matrix)


def exact_vectors(trace, key):
    return [Matrix([sympify(c) for c in vector]) for vector in trace["summary"][key]]


def top_kinds(trace):
    return [step["kind"] for step in trace["steps"] if step["parentId"] is None]


def children(trace, step):
    by_id = {s["id"]: s for s in trace["steps"]}
    return [by_id[c] for c in step["children"]]


# ---------------------------------------------------------------------------
# Image of a vector
# ---------------------------------------------------------------------------

def test_the_image_of_a_vector_is_the_matrix_times_the_vector():
    matrix, vector = [["1", "0", "2"], ["3", "-1", "1"]], ["2", "1", "-3"]
    trace = solve(matrix, "image-vecteur", vector=vector)
    expected = Matrix([[1, 0, 2], [3, -1, 1]]) * Matrix([2, 1, -3])
    assert Matrix([sympify(c) for c in trace["summary"]["image"]]) == expected
    assert top_kinds(trace) == ["applin.image_vector"]
    step = trace["steps"][0]
    kids = children(trace, step)
    assert [k["kind"] for k in kids] == ["applin.coordinate"] * 2
    assert [k.get("collapsed", False) for k in kids] == [False, True]
    # Each coordinate carries its derivation, with the products written in order.
    values = [trace["values"][k["values"][0]] for k in kids]
    assert values[0]["derivation"] == r"y_{1} = 1 \times 2 + 0 \times 1 + 2 \times \left(-3\right) = -4"
    assert trace["summary"]["rank"] is None and trace["summary"]["kernel_basis"] is None
    assert [q["kind"] for q in trace["questions"]] == ["applin.image_vector"]
    question = trace["questions"][0]
    assert question["answerType"] == "matrix" and question["shape"] == {"rows": 2, "cols": 1}


def test_the_vector_may_be_a_column_and_has_the_right_size():
    trace = solve([["1", "2"], ["3", "4"]], "image-vecteur", vector=[["1"], ["1"]])
    assert [sympify(c) for c in trace["summary"]["image"]] == [3, 7]
    for vector in (["1"], ["1", "2", "3"], "1,2", None):
        with pytest.raises(InvalidInput) as error:
            page.solve({"matrix": [["1", "2"], ["3", "4"]], "task": "image-vecteur", "vector": vector}, OPTIONS)
        assert error.value.field == "vector"
    with pytest.raises(InvalidInput) as error:
        page.solve({"matrix": [["1", "2"], ["3", "4"]], "task": "image-vecteur", "vector": ["1", "x"]}, OPTIONS)
    assert error.value.message_key == "applin.error.not_numeric" and error.value.field == "vector.1.0"


# ---------------------------------------------------------------------------
# Kernel, image, rank theorem, nature
# ---------------------------------------------------------------------------

CASES = [ONE_DIM_KERNEL, BIJECTIVE, SURJECTIVE, INJECTIVE, NEITHER, ZERO, TWO_PARAMETERS, FRACTIONS]


@pytest.mark.parametrize("matrix", CASES)
def test_rank_and_kernel_agree_with_sympy_and_the_rank_theorem_holds(matrix):
    trace = study(matrix)
    a = Matrix([[sympify(c) for c in row] for row in matrix])
    summary = trace["summary"]
    n, p = a.cols, a.rows
    assert (summary["n"], summary["p"]) == (n, p)
    assert summary["rank"] == a.rank()
    assert summary["kernel_dimension"] == len(a.nullspace())
    assert summary["kernel_dimension"] + summary["rank"] == n
    kernel = exact_vectors(trace, "kernel_basis")
    assert len(kernel) == summary["kernel_dimension"]
    for vector in kernel:
        assert a * vector == Matrix.zeros(p, 1)
    if kernel:
        assert Matrix.hstack(*kernel).rank() == len(kernel)
    # The kernel basis is the one SymPy builds: one secondary unknown at 1, the others at 0.
    assert kernel == list(a.nullspace())
    image = exact_vectors(trace, "image_basis")
    assert len(image) == a.rank()
    if image:
        assert Matrix.hstack(*image).rank() == a.rank()
        # They are columns of A, and they span the column space.
        columns = [a[:, j] for j in range(n)]
        assert all(vector in columns for vector in image)
        assert Matrix.hstack(*image, *columns).rank() == a.rank()


def test_injective_surjective_bijective():
    expected = {
        "bijective": (BIJECTIVE, True, True, True),
        "surjective only": (SURJECTIVE, False, True, False),
        "injective only": (INJECTIVE, True, False, False),
        "neither": (NEITHER, False, False, False),
        "zero": (ZERO, False, False, False),
    }
    for matrix, injective, surjective, bijective in expected.values():
        summary = study(matrix)["summary"]
        assert (summary["injective"], summary["surjective"], summary["bijective"]) == (injective, surjective, bijective)


def test_a_kernel_of_dimension_one_is_written_as_a_chain():
    trace = study(ONE_DIM_KERNEL)
    kernel = trace["steps"][0]
    assert kernel["kind"] == "applin.kernel"
    # The elimination is the Gauss page's, written as folded children of the kernel step.
    kids = [c for c in children(trace, kernel)]
    assert kids and all("title" in k and k.get("collapsed") for k in kids)
    assert any(k["kind"] == "gauss.elimination" for k in kids)
    assert kernel["blocks"][0]["text"]["key"] == "applin.kernel.definition"
    assert any(block["type"] == "system" for block in kernel["blocks"])
    latex = " ".join(block.get("latex", "") for block in kernel["blocks"] if block["type"] == "math")
    assert r"\ker(f) =" in latex
    dimension = [trace["values"][v] for v in kernel["values"] if trace["values"][v]["role"] == "dimension"]
    assert [v["latex"] for v in dimension] == ["1"]
    assert exact_vectors(trace, "kernel_basis") == [Matrix([-3, 2, 1])]
    assert top_kinds(trace) == ["applin.kernel", "applin.image", "applin.rank_theorem", "applin.nature"]
    assert [phase["id"] for phase in trace["phases"]] == ["noyau", "image", "bilan"]


def test_the_trivial_kernel_and_the_zero_matrix():
    trace = study(INJECTIVE)
    assert trace["summary"]["kernel_basis"] == [] and trace["summary"]["kernel_dimension"] == 0
    latex = [block["latex"] for block in trace["steps"][0]["blocks"] if block["type"] == "math"]
    assert r"\ker(f) = \{0\}" in latex
    assert [q["kind"] for q in trace["questions"]] == ["applin.kernel_dimension", "applin.rank", "applin.nature"]
    zero = study(ZERO)
    assert zero["summary"]["rank"] == 0 and zero["summary"]["kernel_dimension"] == 2 and zero["summary"]["image_basis"] == []
    assert [sympify(c) for vector in zero["summary"]["kernel_basis"] for c in vector] == [1, 0, 0, 1]
    image_latex = [block["latex"] for step in zero["steps"] if step["kind"] == "applin.image" for block in step["blocks"] if block["type"] == "math"]
    assert r"\mathrm{Im}(f) = \{0\}" in image_latex
    assert zero["conclusion"][1]["type"] == "result"


def test_two_secondary_unknowns_and_fractions():
    trace = study(TWO_PARAMETERS)
    assert exact_vectors(trace, "kernel_basis") == [Matrix([-2, -1, 1, 0]), Matrix([1, -3, 0, 1])]
    kernel = trace["steps"][0]
    heads = next(block for block in kernel["blocks"] if block["type"] == "system")["matrix"]["colHeads"]
    assert heads == ["x", "y", "z", "t", "b"]
    fractions = study(FRACTIONS)
    assert fractions["summary"]["rank"] == 1
    assert exact_vectors(fractions, "kernel_basis") == [Matrix([-2, 1])]


def test_the_rank_theorem_step_uses_the_actual_numbers():
    trace = study(ONE_DIM_KERNEL)
    step = next(s for s in trace["steps"] if s["kind"] == "applin.rank_theorem")
    math_block = next(block for block in step["blocks"] if block["type"] == "math")
    assert math_block["latex"].startswith(r"\dim \ker(f) + \mathrm{rg}(f) = ")
    assert len(math_block["valueRefs"]) == 2 and math_block["latex"].endswith("= 3")


def test_every_value_has_a_producer_or_is_an_input():
    trace = study(ONE_DIM_KERNEL)
    roles = {v["role"] for v in trace["values"].values()}
    assert {"entry", "dimension", "rank", "vector"} <= roles
    for value in trace["values"].values():
        if value["role"] in ("dimension", "rank", "vector"):
            assert value["producedBy"] is not None


def test_the_questions_of_the_study():
    trace = study(ONE_DIM_KERNEL)
    kinds = {q["kind"]: q for q in trace["questions"]}
    assert list(kinds) == ["applin.kernel_dimension", "applin.kernel_basis", "applin.rank", "applin.nature"]
    assert kinds["applin.kernel_dimension"]["answerType"] == "number" and kinds["applin.rank"]["answerType"] == "number"
    assert kinds["applin.kernel_basis"]["answerType"] == "matrix" and kinds["applin.kernel_basis"]["shape"] == {"rows": 3, "cols": 1}
    assert kinds["applin.nature"]["answerType"] == "choices"
    assert [o["id"] for o in kinds["applin.nature"]["options"]] == ["injective", "surjective", "bijective"]
    steps = {s["id"] for s in trace["steps"]}
    assert all(q["stepId"] in steps for q in trace["questions"])


# ---------------------------------------------------------------------------
# Change of basis
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(("a", "basis"), [(ENDO, BASIS), (ENDO3, BASIS3)])
def test_the_new_matrix_is_p_inverse_a_p(a, basis):
    trace = solve(a, "changement-base", basis=basis)
    matrix, p = Matrix([[sympify(c) for c in row] for row in a]), Matrix([[sympify(c) for c in row] for row in basis])
    assert Matrix([[sympify(c) for c in row] for row in trace["summary"]["new_matrix"]]) == p.inv() * matrix * p
    assert top_kinds(trace) == ["applin.basis", "applin.inverse", "applin.inverse_check", "applin.product_ap", "applin.product_pap"]
    n = len(a)
    # Each product is explained coefficient by coefficient, all folded.
    for kind in ("applin.product_ap", "applin.product_pap"):
        step = next(s for s in trace["steps"] if s["kind"] == kind)
        kids = children(trace, step)
        assert len(kids) == n * n and all(k["collapsed"] and k["kind"] == "applin.coefficient" for k in kids)
    question = trace["questions"][0]
    assert question["kind"] == "applin.new_matrix" and question["answerType"] == "matrix" and question["shape"] == {"rows": n, "cols": n}
    # The inverse is a value produced by its step, and P P^-1 = I is shown.
    inverse = next(s for s in trace["steps"] if s["kind"] == "applin.inverse")
    entries = [trace["values"][v] for v in inverse["values"]]
    assert [sympify(v["exact"]) for v in entries] == list(p.inv())
    assert all(v["role"] == "inverse" for v in entries)
    check = next(s for s in trace["steps"] if s["kind"] == "applin.inverse_check")
    assert [sympify(trace["values"][v]["exact"]) for v in check["values"]] == list(Matrix.eye(n))
    latex = [block["latex"] for block in inverse["blocks"] if block["type"] == "math"]
    assert r"P^{-1} = \frac{1}{\det(P)}\,{}^t\mathrm{com}(P)" in latex


def test_a_family_that_is_not_a_basis_is_an_explained_result():
    trace = solve(ENDO, "changement-base", basis=[["1", "2"], ["2", "4"]])
    assert top_kinds(trace) == ["applin.basis"]
    assert trace["conclusion"][0]["tone"] == "rejected" and trace["conclusion"][0]["text"]["key"] == "applin.conclusion.not_a_basis"
    assert trace["summary"]["new_matrix"] is None and trace["questions"] == []
    with pytest.raises(InvalidInput):
        page.check("applin.new_matrix", {"matrix": [["1", "0"], ["0", "1"]]}, {"matrix": ENDO, "task": "changement-base", "basis": [["1", "2"], ["2", "4"]]})


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------

def test_bad_inputs_name_the_field():
    cases = [
        ({"matrix": [["1"]], "task": "other"}, "applin.error.task", "task"),
        ({"matrix": [["1", "2"], ["3"]], "task": "noyau-image"}, "matrix.error.shape", "matrix"),
        ({"matrix": [[str(i + j) for j in range(5)] for i in range(2)], "task": "noyau-image"}, "matrix.error.too_large", "matrix"),
        ({"matrix": [["1", "m"], ["3", "4"]], "task": "noyau-image"}, "applin.error.not_numeric", "matrix.0.1"),
        ({"matrix": [["1", "2", "3"], ["4", "5", "6"]], "task": "changement-base", "basis": [["1", "0"], ["0", "1"]]}, "applin.error.not_endomorphism", "matrix"),
        ({"matrix": [[str(i * 4 + j) for j in range(4)] for i in range(4)], "task": "changement-base", "basis": [["1", "0"], ["0", "1"]]}, "applin.error.endomorphism_size", "matrix"),
        ({"matrix": [["1"]], "task": "changement-base", "basis": [["1"]]}, "applin.error.endomorphism_size", "matrix"),
        ({"matrix": ENDO, "task": "changement-base", "basis": [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]]}, "applin.error.basis_size", "basis"),
        ({"matrix": ENDO, "task": "changement-base", "basis": [["1", "0"], ["0", "x+"]]}, None, "basis.1.1"),
        ({"matrix": ENDO, "task": "changement-base"}, "matrix.error.shape", "basis"),
    ]
    for payload, key, field in cases:
        with pytest.raises(InvalidInput) as error:
            page.solve(payload, OPTIONS)
        assert error.value.field == field
        if key:
            assert error.value.message_key == key


def test_fractions_and_decimals_are_read_exactly():
    trace = study([["0,5", "1"], ["1", "2"]])
    assert trace["summary"]["rank"] == 1


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

CONTEXT = {"matrix": ONE_DIM_KERNEL, "task": "noyau-image"}  # kernel spanned by (-3, 2, 1)


def test_the_kernel_dimension_and_the_rank_are_checked():
    assert page.check("applin.kernel_dimension", {"value": "1"}, CONTEXT) == {"verdict": "correct"}
    confused = page.check("applin.kernel_dimension", {"value": "2"}, CONTEXT)
    assert confused["verdict"] == "incorrect" and confused["noteKey"] == "applin.check.kernel_is_rank"
    assert page.check("applin.kernel_dimension", {"value": "7"}, CONTEXT)["noteKey"] == "applin.check.kernel_dimension_range"
    assert page.check("applin.kernel_dimension", {"value": "0"}, CONTEXT)["noteKey"] == "applin.check.kernel_dimension"
    assert page.check("applin.rank", {"value": "2"}, CONTEXT)["verdict"] == "correct"
    assert page.check("applin.rank", {"value": "2,0"}, CONTEXT)["verdict"] == "correct"
    wide = {"matrix": SURJECTIVE, "task": "noyau-image"}  # 2x3, rank 2 = rows: use a rank-1 map for the confusion with rows
    rows = page.check("applin.rank", {"value": "3"}, {"matrix": NEITHER, "task": "noyau-image"})
    assert rows["noteKey"] == "applin.check.rank_rows" and rows["wrong"] == ["value"]
    assert page.check("applin.rank", {"value": "5"}, wide)["noteKey"] == "applin.check.rank_range"
    assert page.check("applin.rank", {"value": "1"}, CONTEXT)["noteKey"] == "applin.check.rank_is_kernel"
    assert page.check("applin.rank", {"value": "0"}, CONTEXT)["noteKey"] == "applin.check.rank_theorem"
    for kind in ("applin.rank", "applin.kernel_dimension"):
        with pytest.raises(InvalidInput):
            page.check(kind, {"value": ""}, CONTEXT)


def test_the_kernel_basis_accepts_any_basis_and_recognises_the_mistakes():
    reference = page.check("applin.kernel_basis", {"matrix": [["-3"], ["2"], ["1"]]}, CONTEXT)
    assert reference == {"verdict": "correct"}
    other = page.check("applin.kernel_basis", {"matrix": [["3"], ["-2"], ["-1"]]}, CONTEXT)
    assert other["verdict"] == "valid-alternative" and other["noteKey"] == "applin.check.basis_alternative"
    assert page.check("applin.kernel_basis", {"matrix": [["-6"], ["4"], ["2"]]}, CONTEXT)["verdict"] == "valid-alternative"
    outside = page.check("applin.kernel_basis", {"matrix": [["1"], ["1"], ["1"]]}, CONTEXT)
    assert outside["verdict"] == "incorrect" and outside["noteKey"] == "applin.check.basis_not_in_kernel" and outside["params"] == {"column": "1"}
    assert outside["wrong"] == ["0,0", "1,0", "2,0"]
    assert page.check("applin.kernel_basis", {"matrix": [["-3", "-3"], ["2", "2"], ["1", "1"]]}, CONTEXT)["noteKey"] == "applin.check.basis_size"
    assert page.check("applin.kernel_basis", {"matrix": [["0"], ["0"], ["0"]]}, CONTEXT)["noteKey"] == "applin.check.basis_dependent"
    assert page.check("applin.kernel_basis", {"matrix": [["-3"], ["1"]]}, CONTEXT)["noteKey"] == "applin.check.basis_shape"
    with pytest.raises(InvalidInput):
        page.check("applin.kernel_basis", {"matrix": [["1"], ["0"]]}, {"matrix": INJECTIVE, "task": "noyau-image"})


def test_a_basis_of_a_kernel_of_dimension_two_in_another_form():
    context = {"matrix": TWO_PARAMETERS, "task": "noyau-image"}
    assert page.check("applin.kernel_basis", {"matrix": [["-2", "1"], ["-1", "-3"], ["1", "0"], ["0", "1"]]}, context) == {"verdict": "correct"}
    # (-2,-1,1,0) + (1,-3,0,1) and (-2,-1,1,0): another valid basis.
    answer = {"matrix": [["-1", "-2"], ["-4", "-1"], ["1", "1"], ["1", "0"]]}
    assert page.check("applin.kernel_basis", answer, context)["verdict"] == "valid-alternative"
    dependent = {"matrix": [["-2", "-4"], ["-1", "-2"], ["1", "2"], ["0", "0"]]}
    assert page.check("applin.kernel_basis", dependent, context)["noteKey"] == "applin.check.basis_dependent"


def test_the_nature_is_checked():
    for matrix, selected in ((BIJECTIVE, ["injective", "surjective", "bijective"]), (SURJECTIVE, ["surjective"]), (INJECTIVE, ["injective"]), (NEITHER, [])):
        assert page.check("applin.nature", {"selected": selected}, {"matrix": matrix, "task": "noyau-image"}) == {"verdict": "correct"}
    both = {"matrix": BIJECTIVE, "task": "noyau-image"}
    missing = page.check("applin.nature", {"selected": ["injective", "surjective"]}, both)
    assert missing["noteKey"] == "applin.check.nature_bijective_missing" and missing["wrong"] == ["bijective"]
    needs = page.check("applin.nature", {"selected": ["injective", "bijective"]}, {"matrix": INJECTIVE, "task": "noyau-image"})
    assert needs["noteKey"] == "applin.check.nature_bijective_needs_both" and needs["wrong"] == ["bijective"]
    assert page.check("applin.nature", {"selected": ["injective"]}, {"matrix": SURJECTIVE, "task": "noyau-image"})["noteKey"] == "applin.check.nature_injective"
    assert page.check("applin.nature", {"selected": []}, {"matrix": SURJECTIVE, "task": "noyau-image"})["noteKey"] == "applin.check.nature_surjective"
    with pytest.raises(InvalidInput):
        page.check("applin.nature", {"selected": ["linear"]}, both)


def test_the_image_of_a_vector_is_checked():
    context = {"matrix": [["1", "0", "2"], ["3", "-1", "1"]], "task": "image-vecteur", "vector": ["2", "1", "-3"]}
    assert page.check("applin.image_vector", {"matrix": [["-4"], ["2"]]}, context) == {"verdict": "correct"}
    wrong = page.check("applin.image_vector", {"matrix": [["-4"], ["3"]]}, context)
    assert wrong["verdict"] == "incorrect" and wrong["noteKey"] == "applin.check.image_vector" and wrong["wrong"] == ["1,0"]
    assert page.check("applin.image_vector", {"matrix": [["-4", "2"]]}, context)["noteKey"] == "applin.check.image_shape"
    with pytest.raises(InvalidInput):
        page.check("applin.image_vector", {"matrix": [["1"]]}, CONTEXT)


def test_the_new_matrix_is_checked_and_the_wrong_order_is_recognised():
    context = {"matrix": ENDO, "task": "changement-base", "basis": BASIS}
    a, p = Matrix([[3, 1], [2, 4]]), Matrix([[1, 1], [1, 2]])
    right = p.inv() * a * p
    as_rows = lambda m: [[str(c) for c in row] for row in m.tolist()]
    assert page.check("applin.new_matrix", {"matrix": as_rows(right)}, context) == {"verdict": "correct"}
    reversed_order = page.check("applin.new_matrix", {"matrix": as_rows(p * a * p.inv())}, context)
    assert reversed_order["verdict"] == "incorrect" and reversed_order["noteKey"] == "applin.check.new_matrix_reversed"
    assert page.check("applin.new_matrix", {"matrix": as_rows(a * p)}, context)["noteKey"] == "applin.check.new_matrix_half"
    assert page.check("applin.new_matrix", {"matrix": as_rows(a)}, context)["noteKey"] == "applin.check.new_matrix_unchanged"
    assert page.check("applin.new_matrix", {"matrix": [["1", "2"], ["3", "4"]]}, context)["noteKey"] == "applin.check.new_matrix"
    assert page.check("applin.new_matrix", {"matrix": [["1"]]}, context)["noteKey"] == "applin.check.new_matrix_shape"
    with pytest.raises(InvalidInput):
        page.check("applin.new_matrix", {"matrix": [["1", "x+"], ["0", "0"]]}, context)


def test_checks_refuse_what_does_not_apply():
    for kind, context in (
        ("applin.rank", {"matrix": ENDO, "task": "changement-base", "basis": BASIS}),
        ("applin.new_matrix", CONTEXT),
        ("applin.other", CONTEXT),
    ):
        with pytest.raises(InvalidInput):
            page.check(kind, {"value": "1", "matrix": [["1"]]}, context)


def test_every_reference_answer_of_the_trace_is_accepted_by_check():
    for matrix in CASES:
        trace = study(matrix)
        context = trace["input"]
        summary = trace["summary"]
        assert page.check("applin.kernel_dimension", {"value": str(summary["kernel_dimension"])}, context)["verdict"] == "correct"
        assert page.check("applin.rank", {"value": str(summary["rank"])}, context)["verdict"] == "correct"
        selected = [name for name in ("injective", "surjective", "bijective") if summary[name]]
        assert page.check("applin.nature", {"selected": selected}, context)["verdict"] == "correct"
        if summary["kernel_dimension"]:
            vectors = exact_vectors(trace, "kernel_basis")
            answer = [[str(c) for c in row] for row in Matrix.hstack(*vectors).tolist()]
            assert page.check("applin.kernel_basis", {"matrix": answer}, context) == {"verdict": "correct"}


# ---------------------------------------------------------------------------
# Generator, engine, random cross-check
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_solvable(level):
    tasks = set()
    for seed in range(40):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        trace = solve(exercise["matrix"], exercise["task"], **{k: v for k, v in exercise.items() if k not in ("matrix", "task")})
        tasks.add(exercise["task"])
        a = Matrix([[sympify(c) for c in row] for row in exercise["matrix"]])
        assert all(abs(c) <= 5 for c in a)
        if level == 1:
            assert exercise["task"] == "image-vecteur" and a.shape in ((2, 2), (2, 3))
            vector = Matrix([sympify(c) for c in exercise["vector"]])
            answer = [[str(c)] for c in a * vector]
            assert page.check("applin.image_vector", {"matrix": answer}, trace["input"])["verdict"] == "correct"
        elif level == 2:
            assert exercise["task"] == "noyau-image" and a.shape in ((3, 3), (2, 3)) and a.rank() == 2
        elif exercise["task"] == "noyau-image":
            assert a.shape in ((3, 4), (4, 3)) and a.rank() in (2, 3)
        else:
            assert a.shape == (2, 2)
            p = Matrix([[sympify(c) for c in row] for row in exercise["basis"]])
            assert abs(p.det()) in (1, 2, 3)
            answer = [[str(c) for c in row] for row in (p.inv() * a * p).tolist()]
            assert page.check("applin.new_matrix", {"matrix": answer}, trace["input"])["verdict"] == "correct"
    assert tasks == ({"image-vecteur"} if level == 1 else {"noyau-image"} if level == 2 else {"noyau-image", "changement-base"})


@settings(max_examples=40, deadline=None)
@given(st.integers(1, 4).flatmap(lambda p: st.integers(1, 4).flatmap(lambda n: st.lists(st.lists(st.integers(-4, 4), min_size=n, max_size=n), min_size=p, max_size=p))))
def test_agrees_with_sympy_on_random_small_matrices(rows):
    matrix = [[str(c) for c in row] for row in rows]
    trace = solve(matrix)
    a = Matrix(rows)
    summary = trace["summary"]
    assert summary["rank"] == a.rank() and summary["kernel_dimension"] == a.cols - a.rank()
    kernel = exact_vectors(trace, "kernel_basis")
    assert kernel == list(a.nullspace())
    assert all(a * vector == Matrix.zeros(a.rows, 1) for vector in kernel)
    assert summary["injective"] == (a.rank() == a.cols)
    assert summary["surjective"] == (a.rank() == a.rows)
    assert summary["bijective"] == (a.rank() == a.cols == a.rows)


@settings(max_examples=25, deadline=None)
@given(
    st.integers(2, 3).flatmap(
        lambda n: st.tuples(
            st.lists(st.lists(st.integers(-3, 3), min_size=n, max_size=n), min_size=n, max_size=n),
            st.lists(st.lists(st.integers(-3, 3), min_size=n, max_size=n), min_size=n, max_size=n),
        )
    )
)
def test_the_change_of_basis_agrees_with_sympy(pair):
    a_rows, p_rows = pair
    a, p = Matrix(a_rows), Matrix(p_rows)
    trace = solve([[str(c) for c in row] for row in a_rows], "changement-base", basis=[[str(c) for c in row] for row in p_rows])
    if p.det() == 0:
        assert trace["summary"]["new_matrix"] is None
    else:
        assert Matrix([[sympify(c) for c in row] for row in trace["summary"]["new_matrix"]]) == p.inv() * a * p


def test_the_page_is_registered_with_the_engine():
    trace = api.solve(page.PAGE, {"matrix": SURJECTIVE, "task": "noyau-image"}, OPTIONS)
    assert trace["page"] == "applications-lineaires"
