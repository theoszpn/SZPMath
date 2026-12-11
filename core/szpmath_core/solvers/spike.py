"""Milestone 1 slice: a square linear system solved exactly.

This is not the Gauss page. It exists to prove the whole chain
(Pyodide, SymPy, trace, protocol, rendering) and is replaced at milestone 3.
"""

from __future__ import annotations

from sympy import Matrix, Rational, latex, srepr

from ..api import register
from ..errors import InvalidInput

PAGE = "spike-systeme"


def _parse(text: object, field: str) -> Rational:
    try:
        return Rational(str(text).strip().replace(",", "."))
    except (TypeError, ValueError) as exc:
        raise InvalidInput("input.error.not_a_number", field=field) from exc


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    rows = input.get("matrix") or []
    rhs = input.get("rhs") or []
    n = len(rows)
    if n == 0 or any(len(row) != n for row in rows) or len(rhs) != n:
        raise InvalidInput("input.error.not_square", field="matrix")

    a = Matrix(n, n, lambda i, j: _parse(rows[i][j], f"matrix.{i}.{j}"))
    b = Matrix(n, 1, lambda i, _: _parse(rhs[i], f"rhs.{i}"))

    values: dict[str, dict] = {}

    def value(value_id: str, expr, role: str, produced_by: str | None) -> str:
        values[value_id] = {
            "id": value_id,
            "latex": latex(expr),
            "exact": srepr(expr),
            "role": role,
            "producedBy": produced_by,
            "concepts": [],
        }
        return value_id

    det = a.det()
    value("det", det, "determinant", "s1")
    augmented = {"rows": [[latex(a[i, j]) for j in range(n)] + [latex(b[i])] for i in range(n)]}

    steps = [
        {
            "id": "s1",
            "kind": "spike.determinant",
            "parentId": None,
            "children": [],
            "blocks": [
                {
                    "type": "paragraph",
                    "tokens": [
                        {"type": "text", "key": "spike.step.determinant"},
                        {"type": "value", "valueId": "det"},
                    ],
                }
            ],
            "values": ["det"],
            "concepts": ["determinant"],
        }
    ]

    if det == 0:
        conclusion = {
            "type": "result",
            "tokens": [{"type": "text", "key": "spike.conclusion.not_cramer"}],
        }
    else:
        solution = a.LUsolve(b)
        ids = [value(f"x{i + 1}", solution[i], "result", "s2") for i in range(n)]
        steps.append(
            {
                "id": "s2",
                "kind": "spike.solution",
                "parentId": None,
                "children": [],
                "blocks": [
                    {"type": "paragraph", "tokens": [{"type": "text", "key": "spike.step.solution"}]},
                    {
                        "type": "math",
                        "latex": r",\quad ".join(
                            rf"x_{{{i + 1}}} = \htmlData{{v={ids[i]}}}{{{values[ids[i]]['latex']}}}"
                            for i in range(n)
                        ),
                        "valueRefs": ids,
                    },
                ],
                "values": ids,
                "concepts": [],
            }
        )
        conclusion = {
            "type": "result",
            "tokens": [{"type": "text", "key": "spike.conclusion.unique"}],
        }

    return {
        "page": PAGE,
        "input": {"matrix": rows, "rhs": rhs},
        "blocks": [
            {"type": "paragraph", "tokens": [{"type": "text", "key": "spike.intro"}]},
            {"type": "matrix", "ref": augmented, "augmented": True},
        ],
        "steps": steps,
        "values": values,
        "conclusion": conclusion,
        "questions": [],
        "figures": {},
        "concepts": ["determinant"],
    }
