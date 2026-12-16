"""The `variation-table` block (SPEC §6.3): abscissas, the sign of a derivative on each
stretch, and what the function does there (rises and falls, or is convex and concave)."""

from __future__ import annotations


def column(x: str, mark: str = "plain", value: str | None = None, left: str | None = None, right: str | None = None) -> dict:
    """One abscissa of the table.

    mark    "zero" (the derivative vanishes) | "forbidden" (double bar) | "bound" (end of the
            domain or of the study) | "plain"
    value   LaTeX of the function there (or of its limit at an infinite end); wrap a trace value
            with `trace.ref` to make it clickable
    left, right   the limits on each side of a forbidden value
    """
    out = {"x": x, "mark": mark}
    for key, content in (("value", value), ("left", left), ("right", right)):
        if content is not None:
            out[key] = content
    return out


def stretch(sign: int | None, shape: str | None = None) -> dict:
    """What happens between two abscissas. `sign` is None outside the domain.

    shape   "up" | "down" (variations, deduced from the sign when not given) | "convex" | "concave"
    """
    if sign is None:
        return {"sign": None, "shape": "none"}
    return {"sign": "+" if sign > 0 else "-" if sign < 0 else "0", "shape": shape or ("up" if sign > 0 else "down" if sign < 0 else "flat")}


def variation_table(variable: str, sign_label: str, func_label: str, points: list[dict], intervals: list[dict]) -> dict:
    assert len(intervals) == len(points) - 1
    return {"type": "variation-table", "variable": variable, "signLabel": sign_label, "funcLabel": func_label, "points": points, "intervals": intervals}
