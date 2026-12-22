"""Entry points of the engine protocol (version 1).

The worker calls `handle(request_json)` and gets a JSON string back.
Everything that crosses this boundary is plain JSON.
"""

from __future__ import annotations

import json
import traceback
from collections.abc import Callable

from . import PROTOCOL_VERSION, __version__
from .errors import InvalidInput

Solver = Callable[[dict, dict], dict]
_SOLVERS: dict[str, Solver] = {}
_CHECKERS: dict[str, Callable[[str, dict, dict], dict]] = {}
_GENERATORS: dict[str, Callable[[int, int], dict]] = {}


def register(page: str) -> Callable[[Solver], Solver]:
    """Register the `solve` function of a page under its id."""

    def decorator(fn: Solver) -> Solver:
        _SOLVERS[page] = fn
        return fn

    return decorator


def register_check(page: str):
    """Register the `check(kind, answer, context)` function of a page (practice mode)."""

    def decorator(fn):
        _CHECKERS[page] = fn
        return fn

    return decorator


def register_generate(page: str):
    """Register the `generate(level, seed)` function of a page (new exercises)."""

    def decorator(fn):
        _GENERATORS[page] = fn
        return fn

    return decorator


def check(page: str, kind: str, answer: dict, context: dict) -> dict:
    """Pure: marks an answer given the state it applies to."""
    _load_solvers()
    return _CHECKERS[page](kind, answer, context)


def generate(page: str, level: int, seed: int) -> dict:
    """Pure: the same level and seed always give the same exercise."""
    _load_solvers()
    return _GENERATORS[page](level, seed)


def solve(page: str, input: dict, options: dict | None = None) -> dict:
    """Pure: the trace depends only on the arguments."""
    _load_solvers()
    if page not in _SOLVERS:
        raise KeyError(f"unknown page: {page}")
    return _SOLVERS[page](input, options or {})


def versions() -> dict:
    import mpmath
    import sympy

    return {
        "protocol": PROTOCOL_VERSION,
        "core": __version__,
        "sympy": sympy.__version__,
        "mpmath": mpmath.__version__,
    }


class InvalidRequest(Exception):
    """The request itself is malformed: not JSON, unknown type or unknown page."""

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


def _reply(body: dict) -> str:
    """Every response carries the protocol version, so a caller can check compatibility."""
    return json.dumps({"protocol": PROTOCOL_VERSION, **body})


def handle(request_json: str) -> str:
    request_id = None
    try:
        try:
            request = json.loads(request_json)
        except (TypeError, ValueError) as exc:
            raise InvalidRequest(f"not valid JSON: {exc}") from exc
        if not isinstance(request, dict) or "type" not in request:
            raise InvalidRequest("the request must be a JSON object with a 'type'")
        request_id = request.get("id")
        for name in ("page", "input") if request["type"] == "solve" else ("page",) if request["type"] in ("check", "generate") else ():
            if name not in request:
                raise InvalidRequest(f"missing field: {name}")
        if request["type"] in ("solve", "check", "generate"):
            _load_solvers()
            if request["page"] not in _SOLVERS:
                raise InvalidRequest(f"unknown page: {request['page']}")
        kind = request["type"]
        if kind == "solve":
            payload = solve(request["page"], request["input"], request.get("options"))
        elif kind == "check":
            payload = check(request["page"], request["kind"], request.get("answer") or {}, request.get("context") or {})
        elif kind == "generate":
            payload = generate(request["page"], int(request.get("level", 1)), int(request.get("seed", 0)))
        elif kind == "preview":
            from .parsing import preview

            options = request.get("options") or {}
            payload = preview(request["kind"], request["text"], request.get("variables"), options.get("locale", "fr"))
        elif kind == "versions":
            payload = versions()
        else:
            raise InvalidRequest(f"unknown request type: {kind}")
        return _reply({"type": "result", "id": request_id, "payload": payload})
    except InvalidRequest as exc:
        return _reply(
            {
                "type": "error",
                "id": request_id,
                "kind": "invalid-request",
                "messageKey": "engine.error.invalid-request",
                "params": {"detail": exc.detail},
            }
        )
    except InvalidInput as exc:
        return _reply(
            {
                "type": "error",
                "id": request_id,
                "kind": "invalid-input",
                "messageKey": exc.message_key,
                "field": exc.field,
                "params": exc.params,
            }
        )
    except Exception:  # noqa: BLE001 - a bug: reported, never shown raw to the student
        return _reply(
            {
                "type": "error",
                "id": request_id,
                "kind": "internal",
                "messageKey": "engine.error.internal",
                "params": {"detail": traceback.format_exc(limit=6)},
            }
        )


_loaded = False


def _load_solvers() -> None:
    global _loaded
    if not _loaded:
        from . import solvers  # noqa: F401  (imports register the solvers)

        _loaded = True
