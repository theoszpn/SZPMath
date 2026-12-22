"""Shared helpers for the core tests."""

import json
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "core/szpmath_core/trace/schema.json").read_text(encoding="utf-8"))
LOCALE: dict[str, str] = {}
for _file in (ROOT / "app/locales/fr").glob("*.json"):
    LOCALE.update(json.loads(_file.read_text(encoding="utf-8")))


def text_keys(node):
    """Every i18n key a trace refers to: texts, phase titles, rule names, question options."""
    if isinstance(node, dict):
        if set(node) >= {"key", "params"}:
            yield node["key"]
        for name in ("titleKey", "nameKey", "noteKey"):
            if isinstance(node.get(name), str):
                yield node[name]
        if isinstance(node.get("key"), str) and "params" not in node:
            yield node["key"]
        for child in node.values():
            yield from text_keys(child)
    elif isinstance(node, list):
        for child in node:
            yield from text_keys(child)


def wrapped_formulas(node):
    """Sentences whose template puts a parameter (formula, value or plain) between dollar signs: the parameter's name would be printed."""
    if isinstance(node, dict):
        if set(node) >= {"key", "params"}:
            for key in (node["key"], node["key"] + ".one"):
                inside = LOCALE.get(key, "").split("$")[1::2]
                for name, value in node["params"].items():
                    if isinstance(value, dict) and ("latex" in value or "value" in value or "plain" in value) and any("{{" + name + "}}" in part for part in inside):
                        yield f"{key}: {name}"
        for child in node.values():
            yield from wrapped_formulas(child)
    elif isinstance(node, list):
        for child in node:
            yield from wrapped_formulas(child)


def assert_valid_trace(trace: dict) -> None:
    """The contract every solver obeys (SPEC §13.1)."""
    jsonschema.validate(trace, SCHEMA)
    step_ids = {step["id"] for step in trace["steps"]}
    for value in trace["values"].values():
        assert value["producedBy"] is None or value["producedBy"] in step_ids
    for step in trace["steps"]:
        assert step["parentId"] is None or step["parentId"] in step_ids
        assert set(step["children"]) <= step_ids
        assert set(step["values"]) <= set(trace["values"])
    missing = sorted(set(text_keys(trace)) - set(LOCALE))
    assert not missing, f"keys without a French string: {missing}"
    wrapped = sorted(set(wrapped_formulas(trace)))
    assert not wrapped, f"formula parameters between dollar signs: {wrapped}"
    json.dumps(trace)  # everything is plain JSON


# Hypothesis: a fixed seed (the same examples on every run) and no timing-based failures. Two
# cross-check tests had failed once in a while on a loaded machine; a test that passes today must
# pass tomorrow. Tests that set their own `max_examples` keep it; only these defaults are shared.
from hypothesis import HealthCheck, settings  # noqa: E402

settings.register_profile("szpmath", derandomize=True, deadline=None, suppress_health_check=[HealthCheck.too_slow])
settings.load_profile("szpmath")
