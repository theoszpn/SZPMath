"""Matrices inside a trace: every entry is a value, so every entry can be inspected.

`Grid` keeps the exact entries next to the ids of the values behind them. Sub-matrices,
transposes and replaced lines share those ids, so provenance follows an entry wherever
it is shown again.
"""

from __future__ import annotations

from sympy import Expr, Matrix

from ..errors import InvalidInput
from ..parsing import parse_entry
from ..printing import to_latex
from .model import Step, Trace


def par(expr: Expr) -> str:
    """LaTeX of a factor, in parentheses when it is negative or a sum."""
    latex = to_latex(expr)
    if expr.is_Add or (expr.is_number and expr < 0) or latex.startswith("-"):
        return rf"\left({latex}\right)"
    return latex


def matrix_latex(rows: list[list[Expr]], env: str = "pmatrix") -> str:
    """Plain LaTeX of a matrix, for use inside a formula or a sentence. `env`: pmatrix | vmatrix."""
    body = r" \\ ".join(" & ".join(to_latex(c) for c in row) for row in rows)
    return rf"\begin{{{env}}} {body} \end{{{env}}}"


def matrices(*items: str | dict) -> dict:
    """A line of matrices and notation, e.g. `matrices("A =", grid.item())`. Strings are LaTeX."""
    return {"type": "matrices", "items": [{"kind": "latex", "latex": item} if isinstance(item, str) else item for item in items]}


def parse_matrix(value: object, field: str = "matrix", *, max_rows: int = 6, max_cols: int = 6, square: bool = False) -> list[list[Expr]]:
    """Reads a matrix typed in the interface. An empty cell is 0; a bad cell names its position."""
    if not isinstance(value, list) or not value or not all(isinstance(row, list) and row for row in value):
        raise InvalidInput("matrix.error.shape", field=field)
    width = len(value[0])
    if any(len(row) != width for row in value):
        raise InvalidInput("matrix.error.shape", field=field)
    if square and len(value) != width:
        raise InvalidInput("matrix.error.not_square", field=field)
    if len(value) > max_rows or width > max_cols:
        raise InvalidInput("matrix.error.too_large", field=field)
    return [[parse_entry(str(cell), field=f"{field}.{r}.{c}") for c, cell in enumerate(row)] for r, row in enumerate(value)]


class Grid:
    """A matrix whose entries are values of the trace."""

    def __init__(self, trace: Trace, rows: list[list[Expr]], ids: list[list[str]]):
        self.trace = trace
        self.rows = [list(row) for row in rows]
        self.ids = [list(row) for row in ids]

    @classmethod
    def from_input(cls, trace: Trace, rows: list[list[Expr]], role: str = "coefficient") -> Grid:
        """Entries given by the student: values with no producing step."""
        return cls(trace, rows, [[trace.value(c, role) for c in row] for row in rows])

    @classmethod
    def produced(cls, step: Step, rows: list[list[Expr]], role: str, derivations: list[list[str | None]] | None = None) -> Grid:
        """Entries computed by `step`. `derivations[i][j]` is the LaTeX of the entry's own computation."""
        ids = [[step.value(c, role, derivation=derivations[i][j] if derivations else None) for j, c in enumerate(row)] for i, row in enumerate(rows)]
        return cls(step.trace, rows, ids)

    @property
    def n(self) -> int:
        return len(self.rows)

    @property
    def p(self) -> int:
        return len(self.rows[0])

    def matrix(self) -> Matrix:
        return Matrix(self.rows)

    def ref(self, i: int, j: int, parenthesised: bool = False) -> str:
        """Clickable LaTeX of an entry; with `parenthesised`, wrapped when it is negative or a sum."""
        latex = self.trace.ref(self.ids[i][j])
        return rf"\left({latex}\right)" if parenthesised and par(self.rows[i][j]).startswith(r"\left(") else latex

    def item(self, delimiter: str = "paren", highlight: dict | None = None, augmented: int = 0) -> dict:
        """This matrix as an item of a `matrices` block. `delimiter`: paren | bars (determinant)."""
        # An entry whose value has its own writing (a decimal instead of a fraction) is shown that way.
        values, written = self.trace.values, self.trace.written
        shown = [[values[i]["latex"] if i in written else to_latex(c, self.trace.locale) for c, i in zip(row, ids, strict=True)] for row, ids in zip(self.rows, self.ids, strict=True)]
        out: dict = {"kind": "matrix", "rows": shown, "delimiter": delimiter, "cellValues": [list(row) for row in self.ids]}
        if highlight:
            out["highlight"] = highlight
        if augmented:
            out["augmented"] = augmented
        return out

    def minor(self, i: int, j: int) -> Grid:
        """Without row i and column j."""
        keep = lambda table: [[c for cj, c in enumerate(row) if cj != j] for ri, row in enumerate(table) if ri != i]
        return Grid(self.trace, keep(self.rows), keep(self.ids))

    def transpose(self) -> Grid:
        flip = lambda table: [list(column) for column in zip(*table, strict=True)]
        return Grid(self.trace, flip(self.rows), flip(self.ids))

    def with_row(self, i: int, row: list[Expr], ids: list[str]) -> Grid:
        rows, all_ids = [list(r) for r in self.rows], [list(r) for r in self.ids]
        rows[i], all_ids[i] = list(row), list(ids)
        return Grid(self.trace, rows, all_ids)

    def with_column(self, j: int, column: list[Expr], ids: list[str]) -> Grid:
        rows, all_ids = [list(r) for r in self.rows], [list(r) for r in self.ids]
        for i in range(self.n):
            rows[i][j], all_ids[i][j] = column[i], ids[i]
        return Grid(self.trace, rows, all_ids)

    def column(self, j: int) -> tuple[list[Expr], list[str]]:
        return [row[j] for row in self.rows], [row[j] for row in self.ids]

    def augmented_with(self, other: Grid) -> Grid:
        """[self | other], side by side."""
        return Grid(self.trace, [a + b for a, b in zip(self.rows, other.rows, strict=True)], [a + b for a, b in zip(self.ids, other.ids, strict=True)])
