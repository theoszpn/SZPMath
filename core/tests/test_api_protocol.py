"""The engine is callable without the UI: plain JSON in, plain JSON out, versioned, clear errors."""

import json

from szpmath_core import PROTOCOL_VERSION, api


def call(request):
    return json.loads(api.handle(request if isinstance(request, str) else json.dumps(request)))


def test_every_response_carries_the_protocol_version():
    assert call({"type": "versions", "id": 1})["protocol"] == PROTOCOL_VERSION
    assert call({"type": "versions", "id": 1})["payload"]["protocol"] == PROTOCOL_VERSION
    assert call({"type": "solve", "id": 2, "page": "determinant", "input": {"matrix": [["1"], ["2"]]}})["protocol"] == PROTOCOL_VERSION


def test_malformed_requests_are_invalid_request_not_internal():
    for bad in ("not json", "[1]", {"id": 1}, {"type": "nope", "id": 2}, {"type": "solve", "id": 3, "page": "absent", "input": {}}, {"type": "solve", "id": 4}):
        reply = call(bad)
        assert reply["type"] == "error" and reply["kind"] == "invalid-request", bad
        assert reply["protocol"] == PROTOCOL_VERSION
        assert reply["params"]["detail"]
