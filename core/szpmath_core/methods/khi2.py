"""What the two khi-deux tests share (SPEC §12.5): the condition « expected counts ≥ 5 », the merging of classes
and the practice checks of the statistic and of the degrees of freedom.

Merging follows the course: classes (or rows and columns) whose expected count is below 5 are merged with a neighbour
until every expected count reaches 5. Everything here is exact; only the writing is decimal.
"""

from __future__ import annotations

from collections.abc import Callable

from sympy import Expr, N, Rational

from . import serie as series

FLOOR = 5
FLOOR_VALUE = Rational(FLOOR)


def below(value: Expr) -> bool:
    """The condition `E >= 5` fails (decided on a 30-digit value, so an irrational count is safe)."""
    return float(N(value, 30)) < FLOOR


def contribution(observed: Expr, expected: Expr) -> Expr:
    """`(O − E)² / E`."""
    return (observed - expected) ** 2 / expected


def merge_runs(expected: list[Expr]) -> tuple[list[list[int]], list[tuple[list[int], list[int]]]]:
    """Merges ordered classes until each has an expected count of at least 5 (or only two are left).

    Returns the final groups (lists of class indices, in order) and the merges made (the two groups joined).
    The smallest group is joined to its neighbour of smaller expected count (the previous one on a tie).
    """
    groups = [[i] for i in range(len(expected))]
    merges: list[tuple[list[int], list[int]]] = []

    def total(group: list[int]) -> float:
        return sum(float(N(expected[i], 30)) for i in group)

    while len(groups) > 2:
        sizes = [total(g) for g in groups]
        smallest = min(range(len(groups)), key=lambda i: (sizes[i], i))
        if sizes[smallest] >= FLOOR:
            break
        neighbours = [j for j in (smallest - 1, smallest + 1) if 0 <= j < len(groups)]
        other = min(neighbours, key=lambda j: (sizes[j], j))
        first, second = sorted((smallest, other))
        merges.append((groups[first], groups[second]))
        groups[first:second + 1] = [groups[first] + groups[second]]
    return groups, merges


def merge_grid(observed: list[list[int]]) -> tuple[list[list[int]], list[list[int]], list[tuple[str, list[int], list[int]]]]:
    """Merges the rows and columns of a contingency table until every expected count `n_i. n_.j / n` is at least 5.

    Returns the row groups, the column groups (lists of original indices) and the merges (`axis`, the two groups joined).
    The row or the column with the smaller margin around the smallest expected count is merged with its smaller neighbour;
    a dimension with two groups is never merged further.
    """
    rows = [[i] for i in range(len(observed))]
    cols = [[j] for j in range(len(observed[0]))]
    merges: list[tuple[str, list[int], list[int]]] = []
    n = sum(map(sum, observed))

    def margins() -> tuple[list[int], list[int]]:
        r = [sum(observed[i][j] for i in g for j in range(len(observed[0]))) for g in rows]
        c = [sum(observed[i][j] for j in g for i in range(len(observed))) for g in cols]
        return r, c

    while True:
        r, c = margins()
        low = min((r[i] * c[j] / n, i, j) for i in range(len(rows)) for j in range(len(cols)))
        if low[0] >= FLOOR:
            break
        _, i, j = low
        options = []
        if len(rows) > 2:
            options.append((r[i], "row", i))
        if len(cols) > 2:
            options.append((c[j], "col", j))
        if not options:
            break
        _, axis, index = min(options)
        groups, sizes = (rows, r) if axis == "row" else (cols, c)
        neighbours = [k for k in (index - 1, index + 1) if 0 <= k < len(groups)]
        other = min(neighbours, key=lambda k: (sizes[k], k))
        first, second = sorted((index, other))
        merges.append((axis, groups[first], groups[second]))
        groups[first:second + 1] = [groups[first] + groups[second]]
    return rows, cols, merges


# ---------- practice checks ----------


def check_expected(answer: dict, expected: Expr, *, note: str, traps: list[tuple[Expr, str]] | None = None) -> dict:
    return series.check_number(answer, expected, note=note, traps=traps)


def check_chi2(answer: dict, expected: Expr, observed: list[Expr], theory: list[Expr], *, note: str) -> dict:
    """`χ²` at two decimals; the usual slips (no division, dividing by the observed count) have their note."""
    traps = [
        (sum(((o - e) ** 2 for o, e in zip(observed, theory, strict=True)), Rational(0)), "kh.check.chi2.nodivide"),
        (sum((((o - e) ** 2 / o if o != 0 else Rational(0)) for o, e in zip(observed, theory, strict=True)), Rational(0)), "kh.check.chi2.observed"),
    ]
    return series.check_number(answer, expected, note=note, traps=traps)


def check_df(answer: dict, expected: int, wrong: Callable[[], int | None] | None = None, *, note: str, trap_note: str) -> dict:
    """The degrees of freedom: a whole number; the usual slip has its note."""
    typed = answer.get("value", "")
    traps = []
    alt = wrong() if wrong else None
    if alt is not None and alt != expected:
        traps.append((Rational(alt), trap_note))
    return series.check_number({"value": typed}, Rational(expected), note=note, traps=traps)
