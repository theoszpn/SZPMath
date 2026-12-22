"""The trace: what a solver returns instead of text (SPEC §6).

A trace is plain data: steps, the values they produce, and blocks to display.
Text never appears here. A sentence is an i18n key with parameters; the interface
resolves the key, so word order and vocabulary belong to the locale files.

Parameters of a text are small dicts built with the helpers below:
    tex(expr)        a piece of notation
    val(value_id)    a value the reader can click to see where it comes from
    plain(n)         a number or a word used as is (counts, names of rows)
"""

from __future__ import annotations

from typing import Any

from sympy import srepr

from ..printing import to_latex


def tex(expr_or_latex: Any) -> dict:
    """A parameter rendered as mathematics. Accepts a SymPy object or ready LaTeX."""
    return {"latex": expr_or_latex if isinstance(expr_or_latex, str) else to_latex(expr_or_latex)}


def val(value_id: str) -> dict:
    """A parameter rendered as a clickable value."""
    return {"value": value_id}


def plain(text: Any) -> dict:
    return {"plain": str(text)}


def text(key: str, **params: dict) -> dict:
    return {"key": key, "params": params}


def paragraph(key: str, **params: dict) -> dict:
    return {"type": "paragraph", "text": text(key, **params)}


def math(latex: str, value_refs: list[str] | None = None) -> dict:
    return {"type": "math", "latex": latex, "valueRefs": value_refs or []}


def callout(tone: str, key: str, **params: dict) -> dict:
    """tone: remark | alternative | warning | tip | hors-programme"""
    return {"type": "callout", "tone": tone, "text": text(key, **params)}


def result(key: str, tone: str = "result", **params: dict) -> dict:
    return {"type": "result", "tone": tone, "text": text(key, **params)}


def rule(name_key: str, latex: str) -> dict:
    return {"type": "rule", "nameKey": name_key, "latex": latex}


class Step:
    def __init__(self, trace: Trace, step_id: str, kind: str, phase: str | None, parent: Step | None):
        self.trace = trace
        self.id = step_id
        self.kind = kind
        self.phase = phase
        self.parent = parent
        self.children: list[str] = []
        self.blocks: list[dict] = []
        self.values: list[str] = []
        self.concepts: list[str] = []
        self.title: dict | None = None
        # A titled child is shown inside its parent; `collapsed` folds it until the reader opens it.
        self.collapsed = False
        # For a titled child written in its place: how many blocks of its parent come before it.
        # Without it the child is shown after all the blocks of its parent.
        self.after: int | None = None
        self.data: dict = {}

    def add(self, *blocks: dict) -> Step:
        self.blocks.extend(blocks)
        return self

    def value(self, expr: Any, role: str, derivation: str | None = None, concepts: tuple[str, ...] = (), latex: str | None = None, approx: str | None = None) -> str:
        """A value produced by this step. `derivation` is the LaTeX of its own computation."""
        return self.trace.value(expr, role, produced_by=self.id, derivation=derivation, concepts=concepts, latex=latex, approx=approx)

    def concept(self, *concept_ids: str) -> Step:
        """Attaches glossary concepts to this step, once each (checked by lint-concepts)."""
        for concept_id in concept_ids:
            if concept_id not in self.concepts:
                self.concepts.append(concept_id)
        return self

    def child(self, kind: str, here: bool = False) -> Step:
        """A step inside this one. With `here`, a titled child is shown where it is created, between the
        blocks written before it and those written after (a detail that leads to a result is read before it)."""
        step = self.trace.step(kind, phase=self.phase, parent=self)
        if here:
            step.after = len(self.blocks)
        return step

    def to_dict(self) -> dict:
        out = {
            "id": self.id,
            "kind": self.kind,
            "phase": self.phase,
            "parentId": self.parent.id if self.parent else None,
            "children": self.children,
            "blocks": self.blocks,
            "values": self.values,
            "concepts": self.concepts,
        }
        if self.title:
            out["title"] = self.title
        if self.collapsed:
            out["collapsed"] = True
        if self.after is not None:
            out["after"] = self.after
        if self.data:
            out["data"] = self.data
        return out


class Trace:
    def __init__(self, page: str, input: dict, locale: str = "fr"):
        self.page = page
        self.input = input
        self.locale = locale
        self.phases: list[dict] = []
        self.intro: list[dict] = []
        self.steps: list[Step] = []
        self.values: dict[str, dict] = {}
        # Ids of the values given their own writing (a decimal) instead of the printer's.
        self.written: set[str] = set()
        self.conclusion: list[dict] = []
        self.summary: dict = {}
        self.questions: list[dict] = []

    def phase(self, phase_id: str, title_key: str) -> str:
        self.phases.append({"id": phase_id, "titleKey": title_key})
        return phase_id

    def value(self, expr: Any, role: str, produced_by: str | None = None, derivation: str | None = None, concepts: tuple[str, ...] = (),
              latex: str | None = None, approx: str | None = None) -> str:
        """`latex` replaces the exact writing where the value is shown (a decimal writing); `approx` is set when that writing is rounded."""
        value_id = f"v{len(self.values) + 1}"
        entry = {
            "id": value_id,
            "latex": latex if latex is not None else to_latex(expr, self.locale),
            "exact": srepr(expr),
            "role": role,
            "producedBy": produced_by,
            "concepts": list(concepts),
        }
        if derivation:
            entry["derivation"] = derivation
        if approx:
            entry["approx"] = approx
        if latex is not None:
            self.written.add(value_id)
        self.values[value_id] = entry
        if produced_by:
            next(step for step in self.steps if step.id == produced_by).values.append(value_id)
        return value_id

    def ref(self, value_id: str) -> str:
        """LaTeX of a value, wrapped so the interface can make it clickable inside a formula."""
        return rf"\htmlData{{v={value_id}}}{{{self.values[value_id]['latex']}}}"

    def step(self, kind: str, phase: str | None = None, parent: Step | None = None) -> Step:
        step = Step(self, f"s{len(self.steps) + 1}", kind, phase, parent)
        self.steps.append(step)
        if parent:
            parent.children.append(step.id)
        return step

    def to_dict(self) -> dict:
        concepts: list[str] = []
        for step in self.steps:
            for concept in step.concepts:
                if concept not in concepts:
                    concepts.append(concept)
        return {
            "page": self.page,
            "input": self.input,
            "phases": self.phases,
            "intro": self.intro,
            "steps": [step.to_dict() for step in self.steps],
            "values": self.values,
            "conclusion": self.conclusion,
            "summary": self.summary,
            "questions": self.questions,
            "concepts": concepts,
        }
