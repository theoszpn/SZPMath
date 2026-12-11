"""The transformations page: a short valid trace and the numbers the drawing needs."""

import pytest
from conftest import assert_valid_trace
from sympy import sympify

from szpmath_core.errors import InvalidInput
from szpmath_core.solvers.algebre import transformations as page

OPTIONS = {"locale": "fr", "rounding": 2}


def solve(dimension, matrix):
    trace = page.solve({"dimension": dimension, "matrix": matrix}, OPTIONS)
    assert_valid_trace(trace)
    return trace


def test_a_plane_map_gives_its_determinant_and_the_directions_it_keeps():
    trace = solve(2, [["2", "1"], ["1", "2"]])
    summary = trace["summary"]
    assert summary["matrix"] == [[2.0, 1.0], [1.0, 2.0]] and summary["determinant"]["value"] == 3.0
    assert sympify(summary["determinant"]["exact"]) == 3
    assert [round(d["value"], 9) for d in summary["directions"]] == [1.0, 3.0]
    # Each direction is really kept: A v = value * v.
    for direction in summary["directions"]:
        x, y = direction["vector"]
        assert abs(2 * x + y - direction["value"] * x) < 1e-9 and abs(x + 2 * y - direction["value"] * y) < 1e-9
    assert [step["kind"] for step in trace["steps"] if step["parentId"] is None] == ["transformations.images", "transformations.determinant", "transformations.directions"]


def test_a_rotation_keeps_no_direction_and_a_projection_flattens():
    assert solve(2, [["0", "-1"], ["1", "0"]])["summary"]["directions"] == []
    flat = solve(2, [["1", "1"], ["1", "1"]])
    assert flat["summary"]["determinant"]["value"] == 0.0
    assert flat["conclusion"][0]["text"]["key"] == "transformations.conclusion.zero"
    assert [round(d["value"], 9) for d in flat["summary"]["directions"]] == [0.0, 2.0]


def test_irrational_and_numeric_eigenvalues_are_real_and_sorted():
    golden = solve(2, [["1", "1"], ["1", "0"]])["summary"]["directions"]
    assert [round(d["value"], 6) for d in golden] == [-0.618034, 1.618034]
    # A cubic that does not factor over the rationals is solved numerically.
    cubic = solve(3, [["0", "0", "1"], ["1", "0", "1"], ["0", "1", "0"]])["summary"]["directions"]
    assert len(cubic) == 1 and abs(cubic[0]["value"] ** 3 - cubic[0]["value"] - 1) < 1e-9
    x, y, z = cubic[0]["vector"]
    value = cubic[0]["value"]
    assert abs(z - value * x) < 1e-8 and abs(x + z - value * y) < 1e-8 and abs(y - value * z) < 1e-8


def test_space_maps_and_input_errors():
    trace = solve(3, [["2", "0", "0"], ["0", "1", "0"], ["0", "0", "1/2"]])
    assert trace["summary"]["determinant"]["value"] == 1.0 and len(trace["summary"]["directions"]) == 3
    with pytest.raises(InvalidInput) as error:
        page.solve({"dimension": 3, "matrix": [["1", "0"], ["0", "1"]]}, OPTIONS)
    assert error.value.message_key == "transformations.error.size"
    with pytest.raises(InvalidInput) as error:
        page.solve({"dimension": 2, "matrix": [["a", "0"], ["0", "1"]]}, OPTIONS)
    assert error.value.field == "matrix.0.0"
