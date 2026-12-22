"""Pivot de Gauss, and Gauss-Jordan (hors programme): solving a linear system step by step.

The method and its conventions are those of SPEC §11.1:
- the pivot rule adapts to the matrix (a coefficient 1 when there is one, by a row swap if
  needed; otherwise a fraction-free combination of rows), and the explanation mentions the
  other way the teacher accepts;
- free unknowns keep their own names ("inconnues secondaires");
- a column without a pivot produces an explicit step.

Everything here is pure: `solve` and `check` depend only on their arguments, so a trace
can be produced from any state reached by the student in practice mode.
"""

from __future__ import annotations

import random
import re

from sympy import Expr, Integer, Matrix, Symbol, cancel, expand, fraction, srepr, sympify

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...parsing import parse_entry, parse_expression
from ...printing import to_latex
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "pivot-gauss"
MAX_ROWS = 6
MAX_UNKNOWNS = 6


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def _zero(expr: Expr) -> bool:
    return cancel(expr) == 0


def _row(i: int) -> str:
    return f"L_{{{i + 1}}}"


def _par(expr: Expr) -> str:
    """LaTeX of a factor, in parentheses when it is negative or a sum."""
    latex = to_latex(expr)
    if expr.is_Add or (expr.is_number and expr < 0) or latex.startswith("-"):
        return rf"\left({latex}\right)"
    return latex


def _times_row(coefficient: Expr, i: int) -> str:
    """LaTeX of coefficient·L_i without a sign problem: the caller handles the sign."""
    if coefficient == 1:
        return _row(i)
    if coefficient.is_Add:
        return rf"\left({to_latex(coefficient)}\right){_row(i)}"
    return f"{to_latex(coefficient)}{_row(i)}"


def combination_latex(i: int, a: Expr, b: Expr, h: int) -> str:
    """LaTeX of the operation L_i <- a·L_i - b·L_h."""
    negative = b.is_number and b < 0
    sign = "+" if negative else "-"
    return rf"{_row(i)} \leftarrow {_times_row(a, i)} {sign} {_times_row(-b if negative else b, h)}"


def unknowns_of(p: int) -> list[Symbol]:
    return [Symbol(f"x_{j + 1}") for j in range(p)]


def _equation_cells(row: list[Expr], unknowns: list[Symbol]) -> list[str]:
    """The aligned LaTeX pieces of one equation: one cell per unknown, then the right-hand side."""
    cells: list[str] = []
    started = False
    for coefficient, unknown in zip(row[:-1], unknowns):
        if _zero(coefficient):
            cells.append("")
            continue
        negative = coefficient.is_number and coefficient < 0
        magnitude = -coefficient if negative else coefficient
        body = to_latex(unknown) if magnitude == 1 else (
            rf"\left({to_latex(magnitude)}\right){to_latex(unknown)}" if magnitude.is_Add else f"{to_latex(magnitude)}{to_latex(unknown)}"
        )
        cells.append((r"-\," if negative else (r"+\," if started else "")) + body)
        started = True
    if not started:
        cells[-1] = "0"
    cells.append(rf"=\,{to_latex(row[-1])}")
    return cells


def is_echelon(rows: list[list[Expr]]) -> bool:
    """Each non-zero row starts with more zeros than the previous one; zero rows come last."""
    previous = -1
    seen_zero_row = False
    for row in rows:
        lead = next((j for j, c in enumerate(row[:-1]) if not _zero(c)), None)
        if lead is None:
            seen_zero_row = True
            continue
        if seen_zero_row or lead <= previous:
            return False
        previous = lead
    return True


def _reduced(rows: list[list[Expr]]) -> Matrix:
    reduced, _ = Matrix(rows).rref()
    return reduced


def equivalent(first: list[list[Expr]], second: list[list[Expr]]) -> bool:
    """Two systems of the same shape with the same solutions (same reduced echelon form)."""
    if len(first) != len(second) or len(first[0]) != len(second[0]):
        return False
    return _reduced(first) == _reduced(second)


# ---------------------------------------------------------------------------
# The system being transformed, and its display blocks
# ---------------------------------------------------------------------------

class System:
    """The augmented matrix [A|B], each entry tied to the value that produced it."""

    def __init__(self, trace: Trace, rows: list[list[Expr]], unknowns: list[Symbol] | None = None):
        self.trace = trace
        self.rows = [list(row) for row in rows]
        self.n = len(rows)
        self.p = len(rows[0]) - 1
        self.unknowns = list(unknowns) if unknowns else unknowns_of(self.p)
        self.ids = [[trace.value(c, "rhs" if j == self.p else "coefficient") for j, c in enumerate(row)] for row in rows]

    def block(self, highlight: dict | None = None, notes: dict[int, str] | None = None) -> dict:
        notes = notes or {}
        return {
            "type": "system",
            "matrix": {
                "rows": [[to_latex(c) for c in row] for row in self.rows],
                "augmented": 1,
                "colHeads": [to_latex(u) for u in self.unknowns] + ["b"],
                "highlight": highlight or {},
                "rowNotes": [notes.get(i) for i in range(self.n)],
                "cellValues": [list(row) for row in self.ids],
            },
            "brace": {
                "rows": [_equation_cells(row, self.unknowns) for row in self.rows],
                "labels": [notes.get(i, _row(i)) for i in range(self.n)],
            },
        }

    def exact(self) -> list[list[str]]:
        return [[srepr(c) for c in row] for row in self.rows]

    def swap(self, i: int, j: int) -> None:
        self.rows[i], self.rows[j] = self.rows[j], self.rows[i]
        self.ids[i], self.ids[j] = self.ids[j], self.ids[i]

    def combine(self, step: Step, i: int, a: Expr, b: Expr, h: int) -> None:
        """L_i <- a·L_i - b·L_h. Each new entry is a value whose derivation is its own arithmetic."""
        new_row, new_ids = [], []
        for j in range(self.p + 1):
            current, pivot_entry = self.rows[i][j], self.rows[h][j]
            new = cancel(a * current - b * pivot_entry)
            left = to_latex(current) if a == 1 else rf"{_par(a)} \times {_par(current)}"
            derivation = rf"{left} - {_par(b)} \times {_par(pivot_entry)} = {to_latex(new)}"
            new_row.append(new)
            new_ids.append(step.value(new, "rhs" if j == self.p else "coefficient", derivation=derivation))
        self.rows[i], self.ids[i] = new_row, new_ids

    def scale(self, step: Step, i: int, divisor: Expr) -> None:
        """L_i <- L_i / divisor."""
        new_row, new_ids = [], []
        for j in range(self.p + 1):
            current = self.rows[i][j]
            new = cancel(current / divisor)
            derivation = rf"\frac{{{to_latex(current)}}}{{{to_latex(divisor)}}} = {to_latex(new)}"
            new_row.append(new)
            new_ids.append(step.value(new, "rhs" if j == self.p else "coefficient", derivation=derivation))
        self.rows[i], self.ids[i] = new_row, new_ids


# ---------------------------------------------------------------------------
# Decisions of the method (SPEC §11.1)
# ---------------------------------------------------------------------------

def choose_pivot(rows: list[list[Expr]], h: int, k: int, candidates: list[int]) -> tuple[int, str]:
    """Which row provides the pivot of column k, and by which rule."""
    numeric = [i for i in candidates if rows[i][k].is_number]
    pool = numeric or candidates
    entry = lambda i: rows[i][k]
    if h in pool and abs(entry(h)) == 1:
        return h, "unit_in_place"
    units = [i for i in pool if entry(i) == 1] + [i for i in pool if entry(i) == -1]
    if units and numeric:
        return units[0], "unit_swap"
    if h in pool and all(cancel(entry(i) / entry(h)).is_integer for i in candidates if i != h):
        return h, "divides"
    if not numeric:
        return (h if h in candidates else candidates[0]), "symbolic"
    return min(pool, key=lambda i: (abs(entry(i)), i)), "smallest"


def coefficients(pivot: Expr, target: Expr) -> tuple[Expr, Expr]:
    """(a, b) such that a·L_i - b·L_h cancels the target, without fractions when possible."""
    numerator, denominator = fraction(cancel(target / pivot))
    if denominator.is_number and denominator < 0:
        numerator, denominator = -numerator, -denominator
    return denominator, numerator


# ---------------------------------------------------------------------------
# The solver
# ---------------------------------------------------------------------------

def parse_rows(matrix: object) -> list[list[Expr]]:
    if not isinstance(matrix, list) or not matrix or not all(isinstance(row, list) for row in matrix):
        raise InvalidInput("gauss.error.shape", field="matrix")
    width = len(matrix[0])
    if width < 2 or any(len(row) != width for row in matrix):
        raise InvalidInput("gauss.error.shape", field="matrix")
    if len(matrix) > MAX_ROWS or width - 1 > MAX_UNKNOWNS:
        raise InvalidInput("gauss.error.too_large", field="matrix")
    return [[parse_entry(str(cell), field=f"matrix.{r}.{c}") for c, cell in enumerate(row)] for r, row in enumerate(matrix)]


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    method = input.get("method", "gauss")
    if method not in ("gauss", "gauss-jordan"):
        raise InvalidInput("gauss.error.method", field="method")
    rows = parse_rows(input.get("matrix"))
    trace = Trace(PAGE, {"matrix": input["matrix"], "method": method}, options.get("locale", "fr"))
    _run(trace, rows, method)
    return trace.to_dict()


def _run(trace: Trace, rows: list[list[Expr]], method: str, *, parent: Step | None = None, unknowns: list[Symbol] | None = None, collapsed: bool = False, show: bool = True) -> dict:
    """Solves the system and writes the explanation. Returns what was found (see `explain_system`).

    Without `parent`, this is the Gauss page: phases, numbered steps, conclusion and questions.
    With `parent`, the same steps become titled children of that step (foldable details of
    another page's explanation) and nothing else of the trace is touched.
    """
    system = System(trace, rows, unknowns)
    n, p, unknowns = system.n, system.p, system.unknowns
    jordan = method == "gauss-jordan"
    conclusion: list[dict] = [] if parent else trace.conclusion

    def new_step(kind: str, phase: str | None) -> Step:
        if not parent:
            return trace.step(kind, phase)
        # Inside another explanation the elimination is read where it is done, before what is deduced from it.
        child = parent.child(kind, here=True)
        child.collapsed = collapsed
        return child

    def open_phase(phase_id: str, title_key: str) -> str | None:
        return parent.phase if parent else trace.phase(phase_id, title_key)

    if parent:
        if show:
            parent.add(system.block())
    else:
        trace.intro.append(paragraph("gauss.intro.jordan" if jordan else "gauss.intro"))
        if jordan:
            trace.intro.append(callout("hors-programme", "gauss.jordan.note"))
        trace.intro.append(system.block())

    # ----- Échelonnement -----
    phase = open_phase("echelonnement", "gauss.phase.echelonnement")
    pivots: list[tuple[int, int]] = []
    h = k = 0
    while h < n and k < p:
        if all(_zero(system.rows[i][j]) for i in range(h, n) for j in range(k, p)):
            break  # nothing left to eliminate: the remaining unknowns are dealt with below
        x = tex(unknowns[k])
        candidates = [i for i in range(h, n) if not _zero(system.rows[i][k])]
        if not candidates:
            skip = new_step("gauss.column_skip", phase)
            skip.title = text("gauss.step.skip.title", x=x)
            skip.concepts = ["inconnue-secondaire", "pivot"]
            skip.add(paragraph("gauss.column_skip", x=x))
            skip.data = {"column": k}
            k += 1
            continue

        step = new_step("gauss.elimination", phase)
        step.title = text("gauss.step.column.title", x=x)
        step.concepts = ["pivot", "operation-elementaire"]
        step.data = {"column": k, "pivotRow": h, "before": system.exact()}

        # Pivot choice
        row, rule = choose_pivot(system.rows, h, k, candidates)
        original_here = system.rows[h][k]
        pivot_id = system.ids[row][k]
        choice = step.child("gauss.pivot_choice")
        choice.concepts = ["pivot"]
        choice.data = {"row": row, "rule": rule, "candidates": candidates, "column": k}
        swapped = row != h
        key = f"gauss.pivot.{rule}" + (("_swap" if swapped else "_in_place") if rule in ("smallest", "symbolic") else "")
        if h == n - 1 and not swapped:
            key = "gauss.pivot.last"  # nothing below: no choice to explain
            step.title = text("gauss.step.last.title", x=x)
        sentence = paragraph(key, x=x, p=val(pivot_id), row=tex(_row(row)), target=tex(_row(h)))
        choice.add(sentence)
        step.add(sentence)
        if swapped and _zero(original_here):
            zero_note = paragraph("gauss.pivot.zero_here", x=x, target=tex(_row(h)))
            choice.blocks.insert(0, zero_note)
            step.blocks.insert(0, zero_note)

        if swapped:
            swap = step.child("gauss.row_swap")
            swap.concepts = ["operation-elementaire"]
            system.swap(h, row)
            swap.data = {"op": {"type": "swap", "rows": [h, row]}, "after": system.exact()}
            notes = {h: rf"{_row(h)} \leftrightarrow {_row(row)}"}  # one note for the exchange, beside the pivot's line
            shown = system.block({"cells": [{"row": h, "col": k, "role": "pivot"}], "rows": [{"row": h, "role": "changed"}, {"row": row, "role": "changed"}]}, notes)
            swap.add(paragraph("gauss.swap", row=tex(_row(row)), target=tex(_row(h))), shown)
            step.add(shown)

        # Elimination below the pivot
        pivot = system.rows[h][k]
        targets = [i for i in range(h + 1, n) if not _zero(system.rows[i][k])]
        if not targets:
            if h < n - 1:
                step.add(paragraph("gauss.elimination.none", x=x))
                if not swapped:
                    step.add(system.block({"cells": [{"row": h, "col": k, "role": "pivot"}]}))
        else:
            notes = {}
            first_alternative: str | None = None
            for i in targets:
                target = system.rows[i][k]
                a, b = coefficients(pivot, target)
                operation = step.child("gauss.row_operation")
                operation.concepts = ["operation-elementaire"]
                multiplier_id = operation.value(b, "multiplier")
                system.combine(operation, i, a, b, h)
                notes[i] = combination_latex(i, a, b, h)
                operation.data = {"op": {"type": "combine", "row": i, "a": srepr(a), "b": srepr(b), "pivotRow": h}, "after": system.exact()}
                operation.add(
                    paragraph("gauss.operation.fraction_free" if a != 1 else "gauss.operation", op=tex(notes[i]), x=x, row=tex(_row(i)), m=val(multiplier_id), a=tex(a)),
                    system.block({"cells": [{"row": h, "col": k, "role": "pivot"}, {"row": i, "col": k, "role": "target"}], "rows": [{"row": i, "role": "changed"}]}, {i: notes[i]}),
                )
                if a != 1 and first_alternative is None:
                    ratio = cancel(target / pivot)
                    negative = ratio.is_number and ratio < 0
                    first_alternative = rf"{_row(i)} \leftarrow {_row(i)} {'+' if negative else '-'} {_times_row(-ratio if negative else ratio, h)}"
            step.add(
                paragraph("gauss.elimination.do", x=x),
                system.block(
                    {
                        "cells": [{"row": h, "col": k, "role": "pivot"}] + [{"row": i, "col": k, "role": "target"} for i in targets],
                        "rows": [{"row": i, "role": "changed"} for i in targets],
                    },
                    notes,
                ),
            )
            if first_alternative:
                step.add(callout("alternative", "gauss.alternative.fractions", op=tex(first_alternative)))
        if rule == "unit_swap" and not _zero(original_here):
            other = system.rows[row][k]  # the former pivot-position entry, now in `row`
            a, b = coefficients(other, pivot)
            if a != 1:
                step.add(callout("alternative", "gauss.alternative.keep", p=tex(other), op=tex(combination_latex(row, a, b, h))))
        step.data["after"] = system.exact()
        pivots.append((h, k))
        h += 1
        k += 1

    triangular = len(pivots) == n == p
    echelon = new_step("gauss.echelon", phase)
    echelon.title = text("gauss.step.echelon.title")
    echelon.concepts = ["systeme-echelonne"]
    echelon.data = {"matrix": system.exact(), "pivots": [list(pv) for pv in pivots]}
    echelon.add(
        paragraph("gauss.echelon.triangular" if triangular else "gauss.echelon"),
        system.block({"cells": [{"row": r, "col": c, "role": "pivot"} for r, c in pivots]}),
    )
    echelon_rows = [list(row) for row in system.rows]

    # ----- Résolution -----
    phase = open_phase("resolution", "gauss.phase.resolution")
    pivot_columns = [c for _, c in pivots]
    principal = [unknowns[c] for c in pivot_columns]
    secondary = [u for j, u in enumerate(unknowns) if j not in pivot_columns]
    names = lambda symbols: tex(r",\ ".join(to_latex(s) for s in symbols))

    classification = new_step("gauss.classification", phase)
    classification.title = text("gauss.step.classification.title")
    classification.concepts = ["inconnue-principale", "inconnue-secondaire", "pivot"]
    classification.data = {"principal": pivot_columns, "rank": len(pivots)}
    if principal:
        classification.add(paragraph("gauss.classification.principal", count=plain(len(pivots)), principal=names(principal)))
    else:
        classification.add(paragraph("gauss.classification.no_pivot"))
    classification.add(
        paragraph("gauss.classification.secondary", count=plain(len(secondary)), secondary=names(secondary)) if secondary else paragraph("gauss.classification.no_secondary")
    )

    compatibility = new_step("gauss.compatibility", phase)
    compatibility.title = text("gauss.step.compatibility.title")
    compatibility.concepts = ["systeme-compatible"]
    impossible = None
    for r in range(len(pivots), n):
        rhs = system.rows[r][p]
        if _zero(rhs):
            compatibility.add(paragraph("gauss.compatibility.redundant", row=tex(_row(r))))
        elif impossible is None:
            impossible = r
            compatibility.add(paragraph("gauss.compatibility.impossible", row=tex(_row(r)), b=val(system.ids[r][p])))
    if impossible is None:
        compatibility.add(paragraph("gauss.compatibility.ok"))

    summary = {
        "unknowns": [to_latex(u) for u in unknowns],
        "echelon": [[srepr(c) for c in row] for row in echelon_rows],
        "principal": pivot_columns,
        "rank": len(pivots),
    }
    if impossible is not None:
        conclusion.append(result("gauss.conclusion.none", tone="rejected"))
        found = {**summary, "nature": "none", "solution": {}}
        if not parent:
            trace.summary = found
            trace.questions = _checkpoints(trace, summary, "none", unknowns, pivot_columns)
        return {**found, "symbols": unknowns, "expressions": {}, "values": {}}

    # ----- Gauss-Jordan: eliminate above the pivots -----
    if jordan:
        for r, c in reversed(pivots):
            reduction = new_step("gauss.reduction", phase)
            reduction.title = text("gauss.step.reduction.title", x=tex(unknowns[c]))
            reduction.concepts = ["operation-elementaire", "pivot"]
            notes = {}
            pivot = system.rows[r][c]
            if pivot != 1:
                normalization = reduction.child("gauss.normalization")
                pivot_id = system.ids[r][c]
                system.scale(normalization, r, pivot)
                notes[r] = rf"{_row(r)} \leftarrow \frac{{1}}{{{to_latex(pivot)}}}{_row(r)}" if not (pivot.is_number and pivot < 0) else rf"{_row(r)} \leftarrow -\frac{{1}}{{{to_latex(-pivot)}}}{_row(r)}"
                normalization.data = {"op": {"type": "scale", "row": r, "divisor": srepr(pivot)}, "after": system.exact()}
                sentence = paragraph("gauss.reduction.normalize", row=tex(_row(r)), p=val(pivot_id))
                normalization.add(sentence, system.block({"rows": [{"row": r, "role": "changed"}]}, {r: notes[r]}))
                reduction.add(sentence)
            above = [i for i in range(r) if not _zero(system.rows[i][c])]
            for i in above:
                target = system.rows[i][c]
                operation = reduction.child("gauss.row_operation")
                system.combine(operation, i, Integer(1), target, r)
                notes[i] = combination_latex(i, Integer(1), target, r)
                operation.data = {"op": {"type": "combine", "row": i, "a": srepr(Integer(1)), "b": srepr(target), "pivotRow": r}, "after": system.exact()}
                operation.add(paragraph("gauss.operation", op=tex(notes[i]), x=tex(unknowns[c]), row=tex(_row(i)), m=tex(target), a=tex(Integer(1))), system.block({"rows": [{"row": i, "role": "changed"}]}, {i: notes[i]}))
            if above:
                reduction.add(paragraph("gauss.reduction.eliminate", x=tex(unknowns[c])))
            if notes:
                reduction.add(system.block({"cells": [{"row": r, "col": c, "role": "pivot"}], "rows": [{"row": i, "role": "changed"} for i in notes]}, notes))
            else:
                reduction.add(paragraph("gauss.reduction.nothing", x=tex(unknowns[c])))

    # ----- Back substitution (or direct reading after Gauss-Jordan) -----
    back = new_step("gauss.back_substitution", phase)
    back.title = text("gauss.step.back.title.jordan" if jordan else "gauss.step.back.title")
    back.concepts = ["remontee", "inconnue-principale"]
    back.add(paragraph("gauss.back.intro.jordan" if jordan else "gauss.back.intro"))
    known: dict[Symbol, Expr] = {}
    solution_ids: dict[int, str] = {}
    for r, c in reversed(pivots):
        row = system.rows[r]
        others = sum((row[j] * unknowns[j] for j in range(c + 1, p)), Integer(0))
        numerator = row[p] - others
        isolated = to_latex(numerator) if row[c] == 1 else rf"\frac{{{to_latex(numerator)}}}{{{to_latex(row[c])}}}"
        value = expand(cancel((numerator / row[c]).subs(known)))
        line = back.child("gauss.back_line")
        line.data = {"unknown": c}
        equation = " ".join(cell for cell in _equation_cells(row, unknowns) if cell)
        derivation = rf"{to_latex(unknowns[c])} = {isolated}" + ("" if to_latex(value) == isolated else rf" = {to_latex(value)}")
        value_id = line.value(value, "result", derivation=derivation)
        solution_ids[c] = value_id
        known[unknowns[c]] = value
        shown = rf"{to_latex(unknowns[c])} = {isolated}" + ("" if to_latex(value) == isolated else rf" = {trace.ref(value_id)}")
        if to_latex(value) == isolated:
            shown = rf"{to_latex(unknowns[c])} = {trace.ref(value_id)}"
        blocks = [paragraph("gauss.back.line", row=tex(_row(r)), equation=tex(equation)), math(shown, [value_id])]
        line.add(*blocks)
        back.add(*blocks)

    # ----- Conclusion -----
    ordered = sorted(solution_ids)
    solution_latex = r",\quad ".join(rf"{to_latex(unknowns[c])} = {trace.ref(solution_ids[c])}" for c in ordered)
    nature = "infinite" if secondary else "unique"
    if nature == "unique":
        conclusion.append(result("gauss.conclusion.unique"))
    else:
        conclusion.append(result("gauss.conclusion.infinite", count=plain(len(secondary)), secondary=names(secondary)))
    if ordered:
        conclusion.append(math(solution_latex, [solution_ids[c] for c in ordered]))
    found = {**summary, "nature": nature, "solution": {str(c): srepr(known[unknowns[c]]) for c in ordered}}
    if not parent:
        trace.summary = found
        trace.questions = _checkpoints(trace, summary, nature, unknowns, pivot_columns)
    return {**found, "symbols": unknowns, "expressions": {c: known[unknowns[c]] for c in ordered}, "values": dict(solution_ids)}


def explain_system(trace: Trace, rows: list[list[Expr]], *, parent: Step, unknowns: list[Symbol] | None = None, collapsed: bool = False, show: bool = True) -> dict:
    """The Gauss elimination of `[A | b]`, written as foldable children of `parent`: for the pages
    whose question comes down to a linear system (families of vectors, kernels, eigenspaces).

    Returns the summary of the Gauss page (`rank`, `principal` and `nature`: unique | infinite | none,
    `echelon`, `solution` as srepr) plus live objects: `symbols` (the unknowns), `expressions`
    (column -> the unknown's expression in the secondary unknowns) and `values` (column -> value id).
    Secondary unknowns are the columns absent from `principal`; they keep their names.
    `show=False` leaves out the system itself, for a host that has just displayed it.
    """
    return _run(trace, rows, "gauss", parent=parent, unknowns=unknowns, collapsed=collapsed, show=show)


# ---------------------------------------------------------------------------
# Practice: checkpoints, checking, generation (SPEC §6.4, §8.3)
# ---------------------------------------------------------------------------

def _checkpoints(trace: Trace, summary: dict, nature: str, unknowns: list[Symbol], pivot_columns: list[int]) -> list[dict]:
    names = [to_latex(u) for u in unknowns]
    step_of = lambda kind: next((s.id for s in trace.steps if s.kind == kind), None)
    questions = [
        {"id": "echelon", "kind": "gauss.echelon", "stepId": step_of("gauss.echelon"), "answerType": "matrix", "prompt": text("gauss.q.echelon"), "decomposes": True},
        {"id": "principal", "kind": "gauss.principal", "stepId": step_of("gauss.classification"), "answerType": "choices", "prompt": text("gauss.q.principal"), "options": [{"id": str(j), "latex": name} for j, name in enumerate(names)], "decomposes": False},
        {
            "id": "nature",
            "kind": "gauss.nature",
            "stepId": step_of("gauss.compatibility"),
            "answerType": "choice",
            "prompt": text("gauss.q.nature"),
            "options": [{"id": option, "key": f"gauss.nature.{option}"} for option in ("unique", "infinite", "none")],
            "decomposes": False,
        },
    ]
    if nature != "none" and pivot_columns:
        questions.append(
            {
                "id": "solution",
                "kind": "gauss.solution",
                "stepId": step_of("gauss.back_substitution"),
                "answerType": "expressions",
                "prompt": text("gauss.q.solution.infinite" if nature == "infinite" else "gauss.q.solution"),
                "options": [{"id": str(c), "latex": names[c]} for c in pivot_columns],
                "decomposes": False,
            }
        )
    return questions


def _state(rows: list[list[Expr]]) -> list[list[str]]:
    """A state as plain text entries, readable again by `parse_rows`."""
    return [[str(c).replace("**", "^") for c in row] for row in rows]


def _reference(rows: list[list[Expr]]) -> dict:
    trace = Trace(PAGE, {"matrix": _state(rows), "method": "gauss"})
    _run(trace, rows, "gauss")
    return trace.to_dict()


_ARROWS = [("<->", "↔"), ("<=>", "↔"), ("<-", "←"), ("<=", "←"), (":=", "←"), ("−", "-"), ("–", "-"), ("×", "*")]
_TERM = re.compile(r"([+-]?)(\(?[^L()+]*?\)?)\*?L_?\{?(\d+)\}?", re.IGNORECASE)


def parse_row_operation(source: str, n: int) -> dict:
    """Reads `L2 <- 2L2 - 3L1`, `L1 <-> L3`, `L2 <- L2/3`. Raises InvalidInput when it is not one."""
    compact = re.sub(r"\s+", "", source or "")
    for old, new in _ARROWS:
        compact = compact.replace(old, new)
    swap = re.fullmatch(r"L_?\{?(\d+)\}?↔L_?\{?(\d+)\}?", compact, re.IGNORECASE)
    if swap:
        i, j = int(swap[1]) - 1, int(swap[2]) - 1
        if i == j or not (0 <= i < n and 0 <= j < n):
            raise InvalidInput("gauss.check.row_out_of_range")
        return {"type": "swap", "rows": [i, j]}
    assign = re.fullmatch(r"L_?\{?(\d+)\}?←(.+)", compact, re.IGNORECASE)
    if not assign:
        raise InvalidInput("gauss.check.not_an_operation")
    target = int(assign[1]) - 1
    body = assign[2]
    division = re.fullmatch(r"\(?L_?\{?(\d+)\}?\)?/(.+)", body, re.IGNORECASE)
    terms: dict[int, Expr] = {}
    if division:
        terms[int(division[1]) - 1] = 1 / parse_entry(division[2].strip("()"))
    else:
        position = 0
        for match in _TERM.finditer(body):
            if match.start() != position:
                raise InvalidInput("gauss.check.not_an_operation")
            position = match.end()
            raw = match[2].strip("()")
            coefficient = parse_entry(raw) if raw else Integer(1)
            row = int(match[3]) - 1
            terms[row] = terms.get(row, Integer(0)) + (-coefficient if match[1] == "-" else coefficient)
        if position != len(body) or not terms:
            raise InvalidInput("gauss.check.not_an_operation")
    if any(not 0 <= row < n for row in [target, *terms]):
        raise InvalidInput("gauss.check.row_out_of_range")
    if _zero(terms.get(target, Integer(0))):
        raise InvalidInput("gauss.check.target_lost", params={"row": str(target + 1)})
    return {"type": "combine", "row": target, "terms": terms}


def apply_operation(rows: list[list[Expr]], operation: dict) -> list[list[Expr]]:
    new = [list(row) for row in rows]
    if operation["type"] == "swap":
        i, j = operation["rows"]
        new[i], new[j] = new[j], new[i]
    else:
        width = len(rows[0])
        new[operation["row"]] = [cancel(sum(c * rows[r][j] for r, c in operation["terms"].items())) for j in range(width)]
    return new


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, `valid-alternative` (accepted, with a note), or `incorrect`."""
    rows = parse_rows(context.get("matrix"))
    p = len(rows[0]) - 1
    reduced, pivot_columns = Matrix(rows).rref()
    pivot_columns = [c for c in pivot_columns if c < p]
    incompatible = any(all(reduced[r, j] == 0 for j in range(p)) and reduced[r, p] != 0 for r in range(reduced.rows))

    def verdict(value: str, note: str | None = None, **params: str) -> dict:
        out = {"verdict": value}
        if note:
            out["noteKey"] = note
            out["params"] = params
        return out

    if kind == "gauss.echelon":
        student = parse_rows(answer.get("matrix"))
        if len(student) != len(rows) or len(student[0]) != len(rows[0]):
            return verdict("incorrect", "gauss.check.shape")
        if not is_echelon(student):
            return verdict("incorrect", "gauss.check.not_echelon")
        if not equivalent(student, rows):
            return verdict("incorrect", "gauss.check.not_equivalent")
        expected = [[sympify(c) for c in row] for row in _reference(rows)["summary"]["echelon"]]
        if Matrix(student) == Matrix(expected):
            return verdict("correct")
        return verdict("valid-alternative", "gauss.check.echelon_alternative")

    if kind == "gauss.principal":
        chosen = sorted(int(c) for c in answer.get("selected", []))
        return verdict("correct" if chosen == sorted(pivot_columns) else "incorrect", None if chosen == sorted(pivot_columns) else "gauss.check.principal")

    if kind == "gauss.nature":
        nature = "none" if incompatible else ("unique" if len(pivot_columns) == p else "infinite")
        return verdict("correct" if answer.get("choice") == nature else "incorrect", None if answer.get("choice") == nature else f"gauss.check.nature.{nature}")

    if kind == "gauss.solution":
        unknowns = unknowns_of(p)
        names = {}
        for j, unknown in enumerate(unknowns):
            names[f"x{j + 1}"] = unknown
            names[f"x_{j + 1}"] = unknown
        expected = _reference(rows)["summary"]["solution"]
        wrong = []
        for column, exact in expected.items():
            typed = str(answer.get("values", {}).get(column, ""))
            try:
                student_value = parse_expression(typed, names=names, field=f"values.{column}")
            except InvalidInput:
                wrong.append(column)
                continue
            if cancel(student_value - sympify(exact, locals={u.name: u for u in unknowns})) != 0:
                wrong.append(column)
        if wrong:
            return {"verdict": "incorrect", "noteKey": "gauss.check.solution", "params": {}, "wrong": wrong}
        return verdict("correct")

    if kind == "gauss.row_operation":
        try:
            operation = parse_row_operation(str(answer.get("text", "")), len(rows))
        except InvalidInput as exc:
            return {"verdict": "incorrect", "noteKey": exc.message_key, "params": exc.params}
        after = apply_operation(rows, operation)
        # The reference continues from the same state. The student's operation conforms when
        # it gives what one operation of the reference's current elimination step gives.
        reference = _reference(rows)
        by_id = {step["id"]: step for step in reference["steps"]}
        current = next((step for step in reference["steps"] if step["kind"] == "gauss.elimination" and any(by_id[c]["kind"] in ("gauss.row_swap", "gauss.row_operation") for c in step["children"])), None)
        operations = [by_id[c]["data"]["op"] for c in current["children"] if by_id[c]["kind"] in ("gauss.row_swap", "gauss.row_operation")] if current else []
        if operations and operations[0]["type"] == "swap":
            operations = operations[:1]
        first_latex = None
        conforms = False
        for op in operations:
            if op["type"] == "swap":
                latex = rf"{_row(op['rows'][0])} \leftrightarrow {_row(op['rows'][1])}"
                candidate = apply_operation(rows, {"type": "swap", "rows": op["rows"]})
            else:
                a, b = sympify(op["a"]), sympify(op["b"])
                latex = combination_latex(op["row"], a, b, op["pivotRow"])
                candidate = apply_operation(rows, {"type": "combine", "row": op["row"], "terms": {op["row"]: a, op["pivotRow"]: -b}})
            first_latex = first_latex or latex
            if Matrix(candidate) == Matrix(after):
                conforms = True
                break
        out = verdict("correct") if conforms else verdict("valid-alternative", "gauss.check.operation_alternative", op=first_latex or "")
        out["nextState"] = _state(after)
        out["nextStateLatex"] = [[to_latex(c) for c in row] for row in after]
        out["echelon"] = is_echelon(after)
        out["operation"] = (
            rf"{_row(operation['rows'][0])} \leftrightarrow {_row(operation['rows'][1])}"
            if operation["type"] == "swap"
            else rf"{_row(operation['row'])} \leftarrow " + _terms_latex(operation["terms"], operation["row"])
        )
        return out

    raise KeyError(f"unknown question kind: {kind}")


def _terms_latex(terms: dict[int, Expr], target: int) -> str:
    pieces = []
    for row in sorted(terms, key=lambda r: (r != target, r)):
        coefficient = terms[row]
        if _zero(coefficient):
            continue
        negative = coefficient.is_number and coefficient < 0
        body = _times_row(-coefficient if negative else coefficient, row)
        pieces.append(("- " if negative else ("+ " if pieces else "")) + body)
    return " ".join(pieces)


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """An exercise at the level of the real tests: small integers, answers reachable by hand."""
    rng = random.Random(seed)
    small = lambda lo=-3, hi=4: Integer(rng.randint(lo, hi))

    def invertible(n: int, need_unit: bool) -> Matrix:
        while True:
            a = Matrix(n, n, lambda *_: small())
            determinant = a.det()
            if determinant == 0 or abs(determinant) > (12 if n == 3 else 40):
                continue
            has_unit = any(abs(a[i, 0]) == 1 for i in range(n))
            if need_unit == has_unit and all(any(a[i, j] != 0 for j in range(n)) for i in range(n)):
                return a

    kind = {1: "unique"}.get(level) or rng.choice(["unique-no-unit", "infinite", "none"] if level == 2 else ["unique-4", "infinite-4", "none"])
    if kind in ("unique", "unique-no-unit", "unique-4"):
        n = 4 if kind == "unique-4" else 3
        a = invertible(n, need_unit=kind != "unique-no-unit")
        x = Matrix(n, 1, lambda *_: small(-3, 3))
        augmented = a.row_join(a * x)
    else:
        # Three equations, the third a combination of the first two: compatible or not.
        p = 4 if kind in ("infinite", "infinite-4") else 3
        while True:
            top = Matrix(2, p, lambda *_: small())
            if top.rank() == 2:
                break
        x = Matrix(p, 1, lambda *_: small(-2, 3))
        rhs = top * x
        alpha, beta = Integer(rng.choice([1, 2, -1])), Integer(rng.choice([1, -1, 2]))
        third = alpha * top.row(0) + beta * top.row(1)
        third_rhs = alpha * rhs[0] + beta * rhs[1] + (Integer(rng.choice([1, 2, -1, 3])) if kind == "none" else 0)
        augmented = top.row_join(rhs).col_join(third.row_join(Matrix([[third_rhs]])))
    return {"matrix": [[str(c) for c in augmented.row(i)] for i in range(augmented.rows)], "method": "gauss"}
