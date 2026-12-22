"""The `chart` block (SPEC §6.3): the statistical drawings of one or two variables.

Positions are screen geometry, computed from the exact values and sent as decimal numbers;
they are never read back as results. Titles and axis names are locale keys; slice and bar
names are the words the student typed.
"""

from __future__ import annotations

from typing import Any


def _block(kind: str, title_key: str, x_key: str | None = None, y_key: str | None = None, **content: Any) -> dict:
    out: dict = {"type": "chart", "kind": kind, "titleKey": title_key}
    if x_key:
        out["xKey"] = x_key
    if y_key:
        out["yKey"] = y_key
    out.update({k: v for k, v in content.items() if v is not None})
    return out


def _pair(p) -> list[float]:
    return [float(p[0]), float(p[1])]


def bars(title_key: str, data: list, *, labels: list[str] | None = None, x_key: str | None = None, y_key: str | None = None,
         marked: list | None = None, compare: list | None = None, series_keys: list[str] | None = None) -> dict:
    """A stick or bar chart. `data` is [(x, height)]; `labels` names the bars of a qualitative variable;
    `marked` lists the abscissas of the bars of an event, the others being dimmed.
    `compare` is a second series, one height per bar of `data`, drawn beside it on the same scale (observed against
    expected counts); `series_keys` are the locale keys naming the two series in the legend."""
    return _block("bars", title_key, x_key, y_key, data=[_pair(p) for p in data], labels=labels,
                  marked=None if marked is None else [float(x) for x in marked],
                  compare=None if compare is None else [float(h) for h in compare], seriesKeys=series_keys)


def histogram(title_key: str, classes: list, *, x_key: str | None = None, y_key: str | None = None) -> dict:
    """`classes` is [(from, to, height)]; the height is the density when the amplitudes differ."""
    return _block("histogram", title_key, x_key, y_key, classes=[[float(a), float(b), float(h)] for a, b, h in classes])


def pie(title_key: str, labels: list[str], values: list) -> dict:
    """Diagramme circulaire. A sector's angle is proportional to its value."""
    return _block("pie", title_key, labels=labels, values=[float(v) for v in values])


def cumulative(title_key: str, data: list, *, step: bool = False, level=None, mark=None, x_key: str | None = None, y_key: str | None = None) -> dict:
    """Courbe des fréquences cumulées. `step` draws the staircase of a discrete variable.

    `level` is a horizontal reference line and `mark` an abscissa read on the curve (the median).
    """
    return _block("cumulative", title_key, x_key, y_key, data=[_pair(p) for p in data], step=step or None,
                  level=None if level is None else float(level), mark=None if mark is None else float(mark))


def box(title_key: str, minimum, q1, median, q3, maximum, *, outliers: list | None = None, x_key: str | None = None) -> dict:
    """A box plot. `minimum` and `maximum` are the ends of the whiskers."""
    return _block("box", title_key, x_key, box={"min": float(minimum), "q1": float(q1), "median": float(median), "q3": float(q3),
                                                "max": float(maximum), "outliers": [float(v) for v in outliers or []]})


def scatter(title_key: str, data: list, *, line: tuple | None = None, curve: list | None = None, x_key: str | None = None, y_key: str | None = None) -> dict:
    """Nuage de points, with the fitted line `y = a x + b` given as `(a, b)`, or a fitted curve as points."""
    return _block("scatter", title_key, x_key, y_key, data=[_pair(p) for p in data],
                  line=None if line is None else {"a": float(line[0]), "b": float(line[1])},
                  curve=None if curve is None else [_pair(p) for p in curve])
