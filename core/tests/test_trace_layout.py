"""What the trace says about layout: a child step written in its place, a drawing that is not pinned."""

import jsonschema
import pytest
from conftest import SCHEMA, assert_valid_trace

from szpmath_core.solvers.algebre import applications_lineaires
from szpmath_core.trace.figures import plot, tree, words
from szpmath_core.trace.model import Trace, paragraph, text

OPTIONS = {"locale": "fr", "rounding": 2}


def test_a_child_step_can_say_where_it_belongs():
    trace = Trace("pivot-gauss", {})
    step = trace.step("gauss.pivot_choice", trace.phase("p", "gauss.phase.elimination"))
    step.add(paragraph("gauss.intro"))
    placed = step.child("gauss.pivot_choice", here=True)
    step.add(paragraph("gauss.intro"), paragraph("gauss.intro"))
    last = step.child("gauss.pivot_choice")
    assert placed.to_dict()["after"] == 1
    assert "after" not in last.to_dict() and "after" not in step.to_dict()


def test_the_elimination_of_a_kernel_is_read_before_the_basis_it_gives():
    trace = applications_lineaires.solve({"task": "noyau-image", "matrix": [["1", "2", "3"], ["2", "4", "6"], ["1", "1", "1"]]}, OPTIONS)
    assert_valid_trace(trace)
    kernel = next(step for step in trace["steps"] if step["kind"] == "applin.kernel")
    children = [step for step in trace["steps"] if step["parentId"] == kernel["id"] and "title" in step]
    assert children and all("after" in child for child in children)
    # Everything deduced from the elimination (pivots, basis) is written after it.
    assert max(child["after"] for child in children) < len(kernel["blocks"]) - 1


def test_a_plot_says_when_it_is_never_pinned():
    window = {"x": (0, 1), "y": (0, 1)}
    assert "pin" not in plot("ui.plane.title", window, "x", "y")
    assert plot("ui.plane.title", window, "x", "y", pin=False)["pin"] is False


def test_the_schema_knows_the_tree_block():
    block = tree("ad.tree.title", [{"id": "N", "parent": None, "name": "N", "lines": [words("ad.tree.tie")], "leaf": True}])
    trace = Trace("arbres-decision", {})
    trace.intro = [block]
    trace.conclusion = [paragraph("ad.tree.drawn")]
    jsonschema.validate(trace.to_dict(), SCHEMA)
    broken = {**block, "nodes": [{"id": "N", "name": "N", "lines": [], "leaf": True, "colour": "red"}]}
    trace.intro = [broken]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(trace.to_dict(), SCHEMA)
    assert text("ad.tree.yes")["key"] == "ad.tree.yes"
