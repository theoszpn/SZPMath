"""The families-of-vectors page: valid traces, exact results, practice checks, generator."""

import json
from pathlib import Path

import pytest
from conftest import assert_valid_trace
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import Matrix, Rational, Symbol, sympify

from szpmath_core import api
from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.algebre import familles_vecteurs as page

OPTIONS = {"locale": "fr", "rounding": 4}

# Vectors are the columns. LIBRE3: u3 = u1 + u2 in R^3 (liee). INDEP3: libre, a base of R^3.
LIBRE3 = [["1", "2", "3"], ["0", "1", "1"], ["1", "0", "1"]]
INDEP3 = [["1", "0", "1"], ["1", "1", "0"], ["0", "1", "1"]]
MORE = [["1", "0", "1", "2"], ["0", "1", "1", "3"]]  # four vectors of R^2
FEWER = [["1", "0"], ["2", "1"], ["0", "1"]]  # two vectors of R^3
ZERO = [["1", "0", "2"], ["2", "0", "1"]]  # u2 = 0
FOUR = [["1", "0", "1", "2"], ["2", "1", "0", "3"], ["0", "1", "1", "1"], ["1", "1", "0", "2"]]  # R^4, libre
FOUR_LIEE = [["1", "0", "1", "1"], ["2", "1", "0", "3"], ["0", "1", "1", "1"], ["1", "1", "0", "2"]]  # R^4, u4 = u1 + u2, liee
PARAMETER_FREE = [["1", "2", "0", "1"], ["2", "4", "1", "3"], ["1", "2", "1", "2"]]  # rank 2, secondary unknowns: lambda_2 and lambda_4


def solve(vectors, task, target=None):
    data = {"vectors": vectors, "task": task}
    if target is not None:
        data["target"] = target
    trace = page.solve(data, OPTIONS)
    assert_valid_trace(trace)
    return trace


def matrix(vectors):
    return Matrix([[sympify(c) for c in row] for row in vectors])


def top(trace):
    return [step["kind"] for step in trace["steps"] if step["parentId"] is None]


def exact(trace, key):
    return [sympify(c) for c in trace["summary"][key]]


@pytest.mark.parametrize("vectors", [LIBRE3, INDEP3, MORE, FEWER, ZERO, FOUR, FOUR_LIEE, PARAMETER_FREE])
@pytest.mark.parametrize("task", ["libre", "generatrice", "base", "rang"])
def test_every_task_gives_a_valid_trace_and_the_rank_of_sympy(vectors, task):
    trace = solve(vectors, task)
    u = matrix(vectors)
    assert trace["summary"]["rank"] == u.rank()
    assert trace["summary"]["libre"] is (u.rank() == u.cols)
    assert trace["summary"]["generatrice"] is (u.rank() == u.rows)
    assert trace["summary"]["base"] is (u.rank() == u.cols == u.rows)
    assert (trace["summary"]["n"], trace["summary"]["k"], trace["summary"]["task"]) == (u.rows, u.cols, task)


def test_a_liee_family_gives_a_relation_that_sums_to_zero():
    for vectors in (LIBRE3, MORE, FOUR_LIEE, PARAMETER_FREE, ZERO):
        trace = solve(vectors, "libre")
        u = matrix(vectors)
        relation = Matrix(exact(trace, "relation"))
        assert any(c != 0 for c in relation)
        assert u * relation == Matrix.zeros(u.rows, 1)
        assert all(c.is_Integer for c in relation)  # no fractions: the value given to the free unknown clears them
        assert trace["conclusion"][0]["text"]["key"] == "familles.conclusion.liee"
        assert top(trace)[-1] == "familles.relation"


def test_the_known_relation():
    trace = solve(LIBRE3, "libre")  # u3 = u1 + u2
    assert exact(trace, "relation") == [-1, -1, 1]
    zero = solve(ZERO, "libre")  # u2 = 0 gives the relation 0 u1 + 1 u2
    assert exact(zero, "relation") == [0, 1, 0]
    assert zero["steps"][0]["kind"] == "familles.shortcut"


def test_a_libre_family_has_no_relation():
    trace = solve(INDEP3, "libre")
    assert trace["summary"]["relation"] is None and trace["summary"]["libre"] is True
    assert trace["conclusion"][0]["text"]["key"] == "familles.conclusion.libre"
    assert top(trace) == ["familles.setup", "familles.solve", "familles.reading", "familles.libre"]
    four = solve(FOUR, "libre")
    assert four["summary"]["rank"] == 4 and four["summary"]["libre"] is True


def test_more_vectors_than_the_dimension_is_said_before_the_system_and_the_system_is_still_solved():
    trace = solve(MORE, "libre")
    assert top(trace)[:3] == ["familles.shortcut", "familles.setup", "familles.solve"]
    first = trace["steps"][0]["blocks"][0]["text"]
    assert first["key"] == "familles.shortcut.more" and first["params"]["k"] == {"plain": "4"}
    assert trace["summary"]["libre"] is False and trace["summary"]["rank"] == 2
    two = solve([["1", "2"], ["2", "4"], ["0", "0"]], "libre")  # two colinear vectors of R^3
    assert any(b["text"]["key"] == "familles.shortcut.two" for b in two["steps"][0]["blocks"] if b["type"] == "paragraph")
    assert two["summary"]["libre"] is False


def test_the_elimination_is_written_inside_the_resolution_step():
    trace = solve(LIBRE3, "libre")
    solving = next(s for s in trace["steps"] if s["kind"] == "familles.solve")
    assert solving["children"] and all(trace["steps"][int(c[1:]) - 1]["collapsed"] for c in solving["children"])
    assert [p["id"] for p in trace["phases"]] == ["mise", "resolution", "conclusion"]
    # The system is displayed once, where it is set up; the resolution step does not repeat it.
    assert not any(b["type"] == "system" for b in solving["blocks"])
    setup = next(s for s in trace["steps"] if s["kind"] == "familles.setup")
    system = next(b for b in setup["blocks"] if b["type"] == "system")
    assert system["matrix"]["colHeads"][:3] == [r"\lambda_{1}", r"\lambda_{2}", r"\lambda_{3}"]
    assert [row[-1] for row in system["matrix"]["rows"]] == ["0", "0", "0"]


def test_the_vectors_are_shown_as_columns_sharing_the_values_of_the_matrix():
    trace = solve(LIBRE3, "libre")
    items = trace["intro"][1]["items"]
    columns = [item for item in items if item["kind"] == "matrix"]
    assert len(columns) == 3 and all(len(c["rows"]) == 3 and len(c["rows"][0]) == 1 for c in columns)
    assert [row[0] for row in columns[1]["rows"]] == ["2", "1", "0"]
    assert len({v for c in columns for row in c["cellValues"] for v in row}) == 9


def test_base_counts_first_when_the_size_is_wrong():
    for vectors in (MORE, FEWER):
        trace = solve(vectors, "base")
        assert top(trace) == ["familles.count"]
        assert trace["summary"]["base"] is False
        assert trace["conclusion"][0]["text"]["key"] == "familles.conclusion.base_count" and trace["conclusion"][0]["tone"] == "rejected"
        assert [q["kind"] for q in trace["questions"]] == ["familles.conclusion"]
    assert solve(MORE, "base")["steps"][0]["blocks"][1]["text"]["key"] == "familles.count.more"
    assert solve(FEWER, "base")["steps"][0]["blocks"][1]["text"]["key"] == "familles.count.fewer"


def test_base_of_the_right_size():
    yes = solve(INDEP3, "base")
    assert yes["summary"]["base"] is True and yes["conclusion"][0]["text"]["key"] == "familles.conclusion.base"
    assert top(yes)[-2:] == ["familles.libre", "familles.base"]
    no = solve(LIBRE3, "base")
    assert no["summary"]["base"] is False and no["conclusion"][0]["text"]["key"] == "familles.conclusion.not_base"
    assert top(no)[-2:] == ["familles.relation", "familles.base"]


def test_generatrice_yes_gives_coefficients_in_the_literal_coordinates():
    trace = solve(INDEP3, "generatrice")
    assert trace["summary"]["generatrice"] is True
    assert top(trace)[-1] == "familles.generatrice" and trace["conclusion"][0]["text"]["key"] == "familles.conclusion.generatrice"
    system = next(b for b in trace["steps"][0]["blocks"] if b["type"] == "system")
    assert [row[-1] for row in system["matrix"]["rows"]] == ["a_{1}", "a_{2}", "a_{3}"]
    # The coefficients displayed really rebuild an arbitrary vector.
    values = [v for v in trace["values"].values() if v["producedBy"] == trace["steps"][-1]["id"]]
    assert len(values) == 3
    a = [Symbol(f"a_{i + 1}") for i in range(3)]
    lam = Matrix([sympify(v["exact"]) for v in values])
    assert (matrix(INDEP3) * lam - Matrix(a)).expand() == Matrix.zeros(3, 1)


def test_generatrice_no_gives_a_vector_that_is_not_a_combination():
    for vectors in (LIBRE3, FEWER, [["0", "0"], ["0", "0"]]):
        trace = solve(vectors, "generatrice")
        u = matrix(vectors)
        assert trace["summary"]["generatrice"] is False
        step = trace["steps"][-1]
        witness = step["blocks"][1]["text"]["params"]["w"]["latex"]
        entries = [int(x) for x in witness.replace(r"\begin{pmatrix}", "").replace(r"\end{pmatrix}", "").split(r"\\")]
        assert u.row_join(Matrix(entries)).rank() == u.rank() + 1
        assert trace["conclusion"][0]["tone"] == "rejected"


def test_the_rank_task_extracts_a_libre_family():
    trace = solve(PARAMETER_FREE, "rang")
    u = matrix(PARAMETER_FREE)
    assert trace["summary"]["rank"] == 2 == u.rank()
    extract = trace["steps"][-1]
    assert extract["kind"] == "familles.rank"
    family = extract["blocks"][-1]["text"]["params"]["family"]["latex"]
    assert family == r"\left(u_{1}, u_{3}\right)"
    assert u[:, [0, 2]].rank() == 2  # the extracted vectors are independent
    liee = next(s for s in trace["steps"] if s["kind"] == "familles.liee")
    assert len([b for b in liee["blocks"] if b["type"] == "math"]) == 2  # u_2 and u_4 written with u_1, u_3
    assert [q["kind"] for q in trace["questions"]] == ["familles.rank", "familles.nature"]
    assert u * Matrix(exact(trace, "relation")) == Matrix.zeros(3, 1)
    libre = solve(INDEP3, "rang")
    assert libre["summary"]["rank"] == 3 and "familles.liee" not in top(libre)


def test_combination_yes_unique_and_with_free_unknowns():
    trace = solve([["1", "0"], ["1", "1"], ["0", "1"]], "combinaison", ["3", "4", "1"])  # w = 3u1 + u2
    assert trace["summary"]["combination"] is True and exact(trace, "coefficients") == [3, 1]
    assert trace["steps"][-1]["blocks"][0]["text"]["key"] == "familles.combination.yes_unique"
    assert [q["kind"] for q in trace["questions"]] == ["familles.rank", "familles.nature", "familles.conclusion", "familles.coefficients"]
    # u3 = u1 + u2: the coefficients are not unique, the secondary unknown is set to 0.
    free = solve(LIBRE3, "combinaison", ["5", "1", "3"])
    coefficients = Matrix(exact(free, "coefficients"))
    assert matrix(LIBRE3) * coefficients == Matrix([5, 1, 3])
    assert coefficients[2] == 0
    assert any(b["type"] == "callout" for b in free["steps"][-1]["blocks"])
    assert free["steps"][-1]["blocks"][0]["text"]["key"] == "familles.combination.yes_free"


def test_combination_no_says_why():
    trace = solve(LIBRE3, "combinaison", ["1", "1", "5"])
    assert trace["summary"]["combination"] is False and trace["summary"]["coefficients"] is None
    assert trace["steps"][-1]["blocks"][0]["text"]["key"] == "familles.combination.no"
    assert trace["conclusion"][0]["tone"] == "rejected"
    assert [q["kind"] for q in trace["questions"]] == ["familles.rank", "familles.nature", "familles.conclusion"]


def test_the_target_may_be_a_one_column_grid_and_defaults_to_zero():
    flat = solve(LIBRE3, "combinaison", ["5", "1", "3"])
    grid = solve(LIBRE3, "combinaison", [["5"], ["1"], ["3"]])
    assert flat["summary"] == grid["summary"]
    zero = solve(LIBRE3, "combinaison", ["", "", ""])
    assert zero["summary"]["combination"] is True and exact(zero, "coefficients") == [0, 0, 0]


def test_input_errors_name_the_field():
    cases = [
        ({"vectors": [["1", "2"], ["3"]], "task": "libre"}, "familles.error.shape", "vectors"),
        ({"vectors": [[str(i + j) for j in range(6)] for i in range(2)], "task": "libre"}, "familles.error.too_large", "vectors"),
        ({"vectors": [["1", "x"], ["3", "4"]], "task": "libre"}, "familles.error.entry", "vectors.0.1"),
        ({"vectors": [["1", "2"], ["3", "4"]], "task": "other"}, "familles.error.task", "task"),
        ({"vectors": [["1", "2"], ["3", "4"]], "task": "combinaison", "target": ["1"]}, "familles.error.target", "target"),
        ({"vectors": [["1", "2"], ["3", "4"]], "task": "combinaison"}, "familles.error.target", "target"),
    ]
    for data, key, field in cases:
        with pytest.raises(InvalidInput) as error:
            page.solve(data, OPTIONS)
        assert (error.value.message_key, error.value.field) == (key, field)
    with pytest.raises(InvalidInput) as error:
        page.solve({"vectors": [["1", "2"], ["3", "4"]], "task": "combinaison", "target": ["1", "q+"]}, OPTIONS)
    assert error.value.field == "target.1.0"


def test_fractions_and_decimals_are_exact():
    trace = solve([["1/2", "1"], ["1,5", "3"]], "libre")  # u2 = 2 u1
    assert trace["summary"]["libre"] is False
    assert exact(trace, "relation") == [-2, 1]
    assert Rational(1, 2) in [sympify(v["exact"]) for v in trace["values"].values()]


def test_the_checkpoints():
    trace = solve(LIBRE3, "libre")
    assert [q["kind"] for q in trace["questions"]] == ["familles.rank", "familles.nature", "familles.conclusion"]
    rank, nature, conclusion = trace["questions"]
    assert rank["answerType"] == "number" and nature["answerType"] == "choice" and conclusion["answerType"] == "choice"
    assert [o["id"] for o in nature["options"]] == ["zero", "infinite"]
    assert [o["id"] for o in conclusion["options"]] == ["libre", "liee"]
    steps = {s["id"] for s in trace["steps"]}
    assert all(q["stepId"] in steps for q in trace["questions"])
    generating = solve(LIBRE3, "generatrice")["questions"]
    assert [o["id"] for o in generating[1]["options"]] == ["always", "sometimes"]
    combination = solve(LIBRE3, "combinaison", ["5", "1", "3"])["questions"]
    assert [o["id"] for o in combination[1]["options"]] == ["unique", "infinite", "none"]
    assert combination[3]["options"] == [{"id": str(j), "latex": rf"\lambda_{{{j + 1}}}"} for j in range(3)]


def test_the_rank_is_checked_with_the_typical_mistakes():
    context = {"vectors": LIBRE3, "task": "libre"}  # rank 2, three vectors
    assert page.check("familles.rank", {"value": "2"}, context) == {"verdict": "correct"}
    count = page.check("familles.rank", {"value": "3"}, context)
    assert count["verdict"] == "incorrect" and count["noteKey"] == "familles.check.rank_is_count" and count["wrong"] == ["value"] and count["params"] == {"k": "3"}
    assert page.check("familles.rank", {"value": "7"}, context)["noteKey"] == "familles.check.rank_too_big"
    assert page.check("familles.rank", {"value": "1"}, context)["noteKey"] == "familles.check.rank"
    with pytest.raises(InvalidInput):
        page.check("familles.rank", {"value": ""}, context)


def test_the_nature_is_checked():
    context = {"vectors": LIBRE3, "task": "libre"}
    assert page.check("familles.nature", {"choice": "infinite"}, context)["verdict"] == "correct"
    wrong = page.check("familles.nature", {"choice": "zero"}, context)
    assert wrong["noteKey"] == "familles.check.nature.homogeneous.zero_infinite" and wrong["wrong"] == ["zero"]
    assert page.check("familles.nature", {"choice": "zero"}, {"vectors": INDEP3, "task": "rang"})["verdict"] == "correct"
    assert page.check("familles.nature", {"choice": "sometimes"}, {"vectors": LIBRE3, "task": "generatrice"})["verdict"] == "correct"
    assert page.check("familles.nature", {"choice": "always"}, {"vectors": LIBRE3, "task": "generatrice"})["noteKey"] == "familles.check.nature.generatrice.always_sometimes"
    combo = {"vectors": LIBRE3, "task": "combinaison", "target": ["5", "1", "3"]}
    assert page.check("familles.nature", {"choice": "infinite"}, combo)["verdict"] == "correct"
    assert page.check("familles.nature", {"choice": "unique"}, combo)["noteKey"] == "familles.check.nature.combinaison.unique_infinite"
    assert page.check("familles.nature", {"choice": "none"}, {**combo, "target": ["1", "1", "5"]})["verdict"] == "correct"
    with pytest.raises(InvalidInput):
        page.check("familles.nature", {"choice": "none"}, {"vectors": LIBRE3, "task": "libre"})


def test_the_conclusion_is_checked_with_the_typical_mistakes():
    liee = {"vectors": LIBRE3, "task": "libre"}
    assert page.check("familles.conclusion", {"choice": "liee"}, liee)["verdict"] == "correct"
    no_zero = page.check("familles.conclusion", {"choice": "libre"}, liee)  # no vector is zero, yet the family is liee
    assert no_zero["noteKey"] == "familles.check.libre_no_zero" and no_zero["wrong"] == ["libre"]
    more = page.check("familles.conclusion", {"choice": "libre"}, {"vectors": MORE, "task": "libre"})
    assert more["noteKey"] == "familles.check.libre_more"
    assert page.check("familles.conclusion", {"choice": "liee"}, {"vectors": INDEP3, "task": "libre"})["noteKey"] == "familles.check.liee_wrong"
    assert page.check("familles.conclusion", {"choice": "generatrice"}, {"vectors": FEWER, "task": "generatrice"})["noteKey"] == "familles.check.generatrice_fewer"
    assert page.check("familles.conclusion", {"choice": "generatrice"}, {"vectors": LIBRE3, "task": "generatrice"})["noteKey"] == "familles.check.generatrice_wrong"
    assert page.check("familles.conclusion", {"choice": "not_generatrice"}, {"vectors": INDEP3, "task": "generatrice"})["noteKey"] == "familles.check.not_generatrice_wrong"
    assert page.check("familles.conclusion", {"choice": "base"}, {"vectors": MORE, "task": "base"})["noteKey"] == "familles.check.base_count"
    assert page.check("familles.conclusion", {"choice": "base"}, {"vectors": LIBRE3, "task": "base"})["noteKey"] == "familles.check.base_liee"
    assert page.check("familles.conclusion", {"choice": "not_base"}, {"vectors": INDEP3, "task": "base"})["noteKey"] == "familles.check.not_base_wrong"
    assert page.check("familles.conclusion", {"choice": "not_base"}, {"vectors": MORE, "task": "base"})["verdict"] == "correct"
    combo = {"vectors": LIBRE3, "task": "combinaison", "target": ["5", "1", "3"]}
    assert page.check("familles.conclusion", {"choice": "yes"}, combo)["verdict"] == "correct"
    assert page.check("familles.conclusion", {"choice": "no"}, combo)["noteKey"] == "familles.check.no_wrong"
    assert page.check("familles.conclusion", {"choice": "yes"}, {**combo, "target": ["1", "1", "5"]})["noteKey"] == "familles.check.yes_wrong"
    with pytest.raises(InvalidInput):
        page.check("familles.conclusion", {"choice": "libre"}, {"vectors": LIBRE3, "task": "rang"})
    with pytest.raises(InvalidInput):
        page.check("familles.conclusion", {"choice": "yes"}, liee)
    with pytest.raises(InvalidInput):
        page.check("familles.conclusion", {}, liee)


def test_any_valid_set_of_coefficients_is_accepted():
    context = {"vectors": LIBRE3, "task": "combinaison", "target": ["5", "1", "3"]}  # u3 = u1 + u2, w = 3u1 + u2 + 0u3 (the plane -x + 2y + z = 0)
    reference = page.check("familles.coefficients", {"values": {"0": "3", "1": "1", "2": "0"}}, context)
    assert reference == {"verdict": "correct"}
    alternative = page.check("familles.coefficients", {"values": {"0": "2", "1": "0", "2": "1"}}, context)  # 2u1 + u3 = 3u1 + u2
    assert alternative["verdict"] == "valid-alternative" and alternative["noteKey"] == "familles.check.coefficients_alternative"
    assert page.check("familles.coefficients", {"values": {"0": "3", "1": "1", "2": "1/2 - 1/2"}}, context) == {"verdict": "correct"}
    wrong = page.check("familles.coefficients", {"values": {"0": "3", "1": "1", "2": "1"}}, context)
    assert wrong["verdict"] == "incorrect" and wrong["noteKey"] == "familles.check.coefficients" and wrong["params"] == {"row": "1"}
    opposite = page.check("familles.coefficients", {"values": {"0": "-3", "1": "-1", "2": "0"}}, context)
    assert opposite["noteKey"] == "familles.check.coefficients_sign"
    missing = page.check("familles.coefficients", {"values": {"0": "3"}}, context)
    assert missing["noteKey"] == "familles.check.coefficients_missing" and missing["wrong"] == ["1"]
    with pytest.raises(InvalidInput):
        page.check("familles.coefficients", {"values": {}}, {**context, "target": ["1", "1", "5"]})
    with pytest.raises(InvalidInput):
        page.check("familles.coefficients", {"values": {}}, {"vectors": LIBRE3, "task": "libre"})


def test_unique_coefficients_have_no_alternative():
    context = {"vectors": INDEP3, "task": "combinaison", "target": ["2", "3", "1"]}
    solution = list(matrix(INDEP3).LUsolve(Matrix([2, 3, 1])))
    answer = {"values": {str(j): str(c) for j, c in enumerate(solution)}}
    assert page.check("familles.coefficients", answer, context) == {"verdict": "correct"}


def test_the_checks_agree_with_the_references_of_the_solver():
    for vectors, task, target in [(LIBRE3, "libre", None), (INDEP3, "base", None), (LIBRE3, "generatrice", None), (FOUR, "rang", None), (LIBRE3, "combinaison", ["5", "1", "3"])]:
        trace = solve(vectors, task, target)
        context = trace["input"]
        assert page.check("familles.rank", {"value": str(trace["summary"]["rank"])}, context)["verdict"] == "correct"
        for q in trace["questions"]:
            if q["kind"] == "familles.conclusion":
                expected = {"libre": "libre" if trace["summary"]["libre"] else "liee", "generatrice": "generatrice" if trace["summary"]["generatrice"] else "not_generatrice",
                            "base": "base" if trace["summary"]["base"] else "not_base", "combinaison": "yes" if trace["summary"]["combination"] else "no"}[task]
                assert page.check("familles.conclusion", {"choice": expected}, context)["verdict"] == "correct"
        if trace["summary"]["coefficients"]:
            values = {str(j): str(sympify(c)) for j, c in enumerate(trace["summary"]["coefficients"])}
            assert page.check("familles.coefficients", {"values": values}, context) == {"verdict": "correct"}


@pytest.mark.parametrize("level", [1, 2, 3])
def test_generated_exercises_are_reproducible_and_solvable(level):
    tasks_seen = set()
    for seed in range(40):
        exercise = page.generate(level, seed)
        assert exercise == page.generate(level, seed)
        trace = solve(exercise["vectors"], exercise["task"], exercise.get("target"))
        n, k = len(exercise["vectors"]), len(exercise["vectors"][0])
        tasks_seen.add(exercise["task"])
        assert all(abs(int(c)) <= 12 for row in exercise["vectors"] for c in row)
        assert (n, k) in ({1: [(2, 2), (2, 3), (3, 2), (3, 3)], 2: [(3, 3)], 3: [(3, 4), (4, 4), (4, 3)]}[level])
        assert ("target" in exercise) == (exercise["task"] == "combinaison")
        # Every question can be answered correctly with what the trace itself says.
        assert page.check("familles.rank", {"value": str(trace["summary"]["rank"])}, trace["input"])["verdict"] == "correct"
    assert tasks_seen == {1: {"libre"}, 2: {"libre", "base", "combinaison"}, 3: {"rang", "generatrice", "combinaison"}}[level]


def test_level_one_offers_both_libre_and_liee_families():
    outcomes = {solve(e["vectors"], "libre")["summary"]["libre"] for e in (page.generate(1, seed) for seed in range(30))}
    assert outcomes == {True, False}


@settings(max_examples=40, deadline=None)
@given(
    st.integers(1, 4).flatmap(lambda n: st.integers(1, 4).flatmap(lambda k: st.lists(st.lists(st.integers(-3, 3), min_size=k, max_size=k), min_size=n, max_size=n))),
    st.sampled_from(["libre", "generatrice", "rang", "base"]),
)
def test_agrees_with_sympy_on_random_small_families(rows, task):
    vectors = [[str(c) for c in row] for row in rows]
    trace = solve(vectors, task)
    u = Matrix(rows)
    assert trace["summary"]["rank"] == u.rank()
    assert trace["summary"]["libre"] is (u.rank() == u.cols)
    assert trace["summary"]["generatrice"] is (u.rank() == u.rows)
    if trace["summary"]["relation"] is not None:
        assert u * Matrix(exact(trace, "relation")) == Matrix.zeros(u.rows, 1)
        assert any(c != 0 for c in exact(trace, "relation"))
    if task == "libre":
        assert (trace["summary"]["relation"] is None) == trace["summary"]["libre"]


@settings(max_examples=30, deadline=None)
@given(st.integers(1, 3).flatmap(lambda n: st.integers(1, 3).flatmap(lambda k: st.tuples(
    st.lists(st.lists(st.integers(-3, 3), min_size=k, max_size=k), min_size=n, max_size=n), st.lists(st.integers(-4, 4), min_size=n, max_size=n)))))
def test_combination_agrees_with_sympy(data):
    rows, w = data
    trace = solve([[str(c) for c in row] for row in rows], "combinaison", [str(c) for c in w])
    u = Matrix(rows)
    expected = u.row_join(Matrix(w)).rank() == u.rank()
    assert trace["summary"]["combination"] is expected
    if expected:
        assert u * Matrix(exact(trace, "coefficients")) == Matrix(w)
    else:
        assert trace["summary"]["coefficients"] is None


def test_the_page_is_registered_with_the_engine():
    trace = api.solve(page.PAGE, {"vectors": LIBRE3, "task": "libre"}, OPTIONS)
    assert trace["page"] == "familles-vecteurs"
    assert api.generate(page.PAGE, 1, 3) == page.generate(1, 3)
    assert api.check(page.PAGE, "familles.rank", {"value": "2"}, {"vectors": LIBRE3, "task": "libre"})["verdict"] == "correct"


def test_the_built_in_examples_solve_and_cover_every_task():
    examples = json.loads((Path(__file__).resolve().parents[2] / "app/content/fr/examples/familles-vecteurs.json").read_text(encoding="utf-8"))
    assert {e["input"]["task"] for e in examples} == set(page.TASKS)
    expected = {"libre": True, "liee": False, "generatrice": False, "base": False, "rang": 2, "combinaison": True}
    for example in examples:
        trace = solve(example["input"]["vectors"], example["input"]["task"], example["input"].get("target"))
        summary = trace["summary"]
        outcome = {"libre": summary["libre"], "liee": summary["libre"], "generatrice": summary["generatrice"], "base": summary["base"], "rang": summary["rank"], "combinaison": summary["combination"]}
        assert outcome[example["id"]] == expected[example["id"]], example["id"]
