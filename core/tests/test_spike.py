"""Milestone 1: the minimal solver obeys the contract."""

import json
from pathlib import Path

import jsonschema
import pytest
from sympy import Matrix, sympify

from szpmath_core import api

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "core/szpmath_core/trace/schema.json").read_text(encoding="utf-8"))
LOCALE = {}
for file in (ROOT / "app/locales/fr").glob("*.json"):
    LOCALE.update(json.loads(file.read_text(encoding="utf-8")))

SYSTEM = {"matrix": [["2", "1", "-1"], ["1", "3", "2"], ["4", "0", "1"]], "rhs": ["3", "1", "5"]}


def text_keys(node):
    if isinstance(node, dict):
        if node.get("type") == "text":
            yield node["key"]
        for child in node.values():
            yield from text_keys(child)
    elif isinstance(node, list):
        for child in node:
            yield from text_keys(child)


def test_trace_is_valid_and_solution_is_exact():
    trace = api.solve("spike-systeme", SYSTEM)
    jsonschema.validate(trace, SCHEMA)

    a = Matrix(3, 3, [sympify(x) for row in SYSTEM["matrix"] for x in row])
    b = Matrix(3, 1, [sympify(x) for x in SYSTEM["rhs"]])
    x = Matrix(3, 1, [sympify(trace["values"][f"x{i}"]["exact"]) for i in (1, 2, 3)])
    assert a * x == b


def test_every_value_has_provenance_and_every_key_a_translation():
    trace = api.solve("spike-systeme", SYSTEM)
    step_ids = {step["id"] for step in trace["steps"]}
    for value in trace["values"].values():
        assert value["producedBy"] in step_ids
    missing = sorted(set(text_keys(trace)) - set(LOCALE))
    assert not missing, f"keys without a French string: {missing}"


def test_singular_system_is_a_result_not_an_error():
    trace = api.solve("spike-systeme", {"matrix": [["1", "2"], ["2", "4"]], "rhs": ["1", "2"]})
    jsonschema.validate(trace, SCHEMA)
    assert trace["conclusion"]["tokens"][0]["key"] == "spike.conclusion.not_cramer"


def test_protocol_round_trip_and_invalid_input():
    ok = json.loads(api.handle(json.dumps({"type": "solve", "id": 7, "page": "spike-systeme", "input": SYSTEM})))
    assert ok["type"] == "result" and ok["id"] == 7

    bad = dict(SYSTEM, rhs=["3", "abc", "5"])
    err = json.loads(api.handle(json.dumps({"type": "solve", "id": 8, "page": "spike-systeme", "input": bad})))
    assert err == {
        "type": "error",
        "id": 8,
        "kind": "invalid-input",
        "messageKey": "input.error.not_a_number",
        "field": "rhs.1",
        "params": {},
    }


def test_solver_is_pure():
    assert api.solve("spike-systeme", SYSTEM) == api.solve("spike-systeme", SYSTEM)


@pytest.mark.parametrize("page", ["nope"])
def test_unknown_page_is_an_internal_error(page):
    err = json.loads(api.handle(json.dumps({"type": "solve", "id": 1, "page": page, "input": {}})))
    assert err["kind"] == "internal"
