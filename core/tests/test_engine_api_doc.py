"""docs/ENGINE_API.md cannot go stale: every example request in it is run, and its documented response compared.

An example is a comment `<!-- example: name -->` followed by two `json` blocks, the request and the response.
In a documented response, `"…": "…"` in an object means "other fields left out", `"…"` ending a list means
"and more", and the string `"…"` alone stands for any value.
"""

import json
import re
from pathlib import Path

import pytest

from szpmath_core import PROTOCOL_VERSION, api

DOC = Path(__file__).resolve().parents[2] / "docs" / "ENGINE_API.md"
TEXT = DOC.read_text(encoding="utf-8")
MORE = "…"


def examples():
    found = []
    for chunk in re.split(r"<!-- example: ", TEXT)[1:]:
        name = chunk.split(" -->", 1)[0]
        blocks = re.findall(r"```json\n(.*?)\n```", chunk, flags=re.DOTALL)
        assert len(blocks) >= 2, f"example {name} needs a request and a response"
        found.append(pytest.param(blocks[0], blocks[1], id=name))
    return found


def mismatch(documented, actual, path="response"):
    """The first difference between a documented response and the real one, or None."""
    if documented == MORE:
        return None
    if isinstance(documented, dict):
        if not isinstance(actual, dict):
            return f"{path}: not an object"
        partial = MORE in documented
        for key, value in documented.items():
            if key == MORE:
                continue
            if key not in actual:
                return f"{path}.{key}: missing"
            found = mismatch(value, actual[key], f"{path}.{key}")
            if found:
                return found
        extra = set(actual) - set(documented)
        return None if partial or not extra else f"{path}: undocumented fields {sorted(extra)}"
    if isinstance(documented, list):
        if not isinstance(actual, list):
            return f"{path}: not a list"
        partial = bool(documented) and documented[-1] == MORE
        items = documented[:-1] if partial else documented
        if len(actual) < len(items) or (not partial and len(actual) != len(items)):
            return f"{path}: {len(actual)} items, {len(items)} documented"
        for i, value in enumerate(items):
            found = mismatch(value, actual[i], f"{path}[{i}]")
            if found:
                return found
        return None
    return None if documented == actual and type(documented) is type(actual) else f"{path}: {actual!r}, documented {documented!r}"


def test_the_document_has_examples_of_every_request_type():
    types = {json.loads(request)["type"] for request, _ in (param.values for param in examples())}
    assert types == {"solve", "check", "generate", "preview", "versions"}


@pytest.mark.parametrize(("request_json", "response_json"), examples())
def test_documented_example(request_json, response_json):
    actual = json.loads(api.handle(request_json))
    assert mismatch(json.loads(response_json), actual) is None


def test_the_document_states_the_protocol_version_and_lists_every_solver():
    assert f"protocol version {PROTOCOL_VERSION})" in TEXT
    api._load_solvers()
    table = TEXT.split("## The 53 solvers", 1)[1].split("## Limits", 1)[0]
    rows = [line for line in table.splitlines() if line.startswith("| ") and "`" in line.split("|")[2]]
    listed = [name for row in rows for name in re.findall(r"`([a-z0-9-]+)`", row.split("|")[2])]
    assert sorted(listed) == sorted(api._SOLVERS) and len(listed) == 53
    folders = {re.search(r"\(`(\w+)`\)", row).group(1): re.findall(r"`([a-z0-9-]+)`", row.split("|")[2]) for row in rows}
    solvers = Path(api.__file__).parent / "solvers"
    for folder, names in folders.items():
        for name in names:
            assert (solvers / folder / f"{name.replace('-', '_')}.py").is_file(), name
    without_practice = sorted(set(api._SOLVERS) - set(api._CHECKERS))
    assert without_practice == sorted(set(api._SOLVERS) - set(api._GENERATORS)) == ["traceur", "transformations"]


def test_the_documented_limits_are_still_true():
    def kind(request):
        return json.loads(api.handle(json.dumps(request))).get("kind")

    assert kind({"type": "check", "id": 1, "page": "traceur", "kind": "x", "answer": {}, "context": {}}) == "internal"
    assert kind({"type": "generate", "id": 1, "page": "transformations"}) == "internal"
    assert kind({"type": "preview", "id": 1, "kind": "number"}) == "internal"
    odd = json.loads(api.handle(json.dumps({"type": "preview", "id": 1, "kind": "nope", "text": "3/4"})))
    assert odd["payload"] == {"ok": True, "latex": "\\frac{3}{4}"}
