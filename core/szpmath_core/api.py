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


def register(page: str) -> Callable[[Solver], Solver]:
    """Register the `solve` function of a page under its id."""

    def decorator(fn: Solver) -> Solver:
        _SOLVERS[page] = fn
        return fn

    return decorator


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


def handle(request_json: str) -> str:
    request = json.loads(request_json)
    request_id = request.get("id")
    try:
        kind = request["type"]
        if kind == "solve":
            payload = solve(request["page"], request["input"], request.get("options"))
        elif kind == "preview":
            from .parsing import preview

            options = request.get("options") or {}
            payload = preview(request["kind"], request["text"], request.get("variables"), options.get("locale", "fr"))
        elif kind == "versions":
            payload = versions()
        else:
            raise KeyError(f"unknown request type: {kind}")
        return json.dumps({"type": "result", "id": request_id, "payload": payload})
    except InvalidInput as exc:
        return json.dumps(
            {
                "type": "error",
                "id": request_id,
                "kind": "invalid-input",
                "messageKey": exc.message_key,
                "field": exc.field,
                "params": exc.params,
            }
        )
    except Exception:  # a bug: reported, never shown raw to the student
        return json.dumps(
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
