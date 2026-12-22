"""What a matrix does to the plane or to space (SPEC §12.1, a `visual` page).

The trace is short: the images of the basis vectors, the determinant as an area or volume
factor, the directions the map keeps. The summary carries the numbers the drawing needs,
rounded here: the interface draws, it does not compute any mathematics shown as such.
"""

from __future__ import annotations

from sympy import Expr, Matrix, N, Poly, Symbol, eye, factor_list, im, sqrt, srepr

from ...api import register
from ...errors import InvalidInput
from ...methods import determinant as method
from ...printing import to_latex
from ...trace.matrices import Grid, matrices, matrix_latex, parse_matrix
from ...trace.model import Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "transformations"


def _parse(input: dict) -> tuple[int, list[list[Expr]]]:
    dimension = input.get("dimension", 2)
    if dimension not in (2, 3):
        raise InvalidInput("transformations.error.dimension", field="dimension")
    rows = parse_matrix(input.get("matrix"), max_rows=3, max_cols=3, square=True)
    if len(rows) != dimension:
        raise InvalidInput("transformations.error.size", field="matrix")
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            if not cell.is_number:
                raise InvalidInput("transformations.error.number", field=f"matrix.{r}.{c}")
    return dimension, rows


def _float(value: Expr) -> float:
    return float(N(value, 15))


def real_eigen(rows: list[list[Expr]]) -> list[dict]:
    """The real eigenvalues in increasing order, each with a basis of its eigenspace.

    Exact whenever the characteristic polynomial splits into factors of degree 1 or 2 over the
    rationals; a cubic that does not factor is solved numerically (`exact` is then False).
    """
    a = Matrix(rows)
    n = a.rows
    lam = Symbol("lambda", real=True)
    polynomial = (a - lam * eye(n)).det(method="berkowitz")
    found: list[dict] = []
    for factor, multiplicity in factor_list(polynomial, lam)[1]:
        poly = Poly(factor, lam)
        if poly.degree() == 1:
            values = [(-poly.nth(0) / poly.nth(1), True)]
        elif poly.degree() == 2:
            p, q, r = poly.nth(2), poly.nth(1), poly.nth(0)
            discriminant = q * q - 4 * p * r
            if discriminant < 0:
                continue
            values = [((-q + sign * sqrt(discriminant)) / (2 * p), True) for sign in (-1, 1)]
        else:
            values = [(root, False) for root in poly.nroots(n=15) if abs(im(root)) < 1e-12]
        for value, exact in values:
            if exact:
                vectors = [[_float(c) for c in vector] for vector in (a - value * eye(n)).nullspace()]
            else:
                # Rank 2 for a simple real root of a cubic: the direction is orthogonal to two rows.
                shifted = (a - value * eye(n)).evalf(15)
                crosses = [shifted.row(i).cross(shifted.row(j)) for i, j in ((0, 1), (0, 2), (1, 2))]
                best = max(crosses, key=lambda v: _float(v.norm()))
                vectors = [[_float(c) for c in best]]
            found.append({"value": value, "exact": exact, "multiplicity": multiplicity, "vectors": vectors})
    return sorted(found, key=lambda entry: _float(entry["value"]))


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    dimension, rows = _parse(input)
    locale = options.get("locale", "fr")
    decimals = int(options.get("rounding", 2))
    trace = Trace(PAGE, {"dimension": dimension, "matrix": input["matrix"]}, locale)
    grid = Grid.from_input(trace, rows, "entry")
    space = "plane" if dimension == 2 else "space"
    trace.intro = [paragraph(f"transformations.intro.{space}"), matrices("A =", grid.item())]
    phase = trace.phase("lecture", "transformations.phase.lecture")

    # The columns of A are the images of the basis vectors.
    images = trace.step("transformations.images", phase)
    images.title = text("transformations.step.images")
    images.concept("matrice")
    images.add(paragraph("transformations.images"))
    columns = [[row[j] for row in rows] for j in range(dimension)]
    images.add(math(r",\qquad ".join(rf"f(e_{{{j + 1}}}) = {matrix_latex([[c] for c in column])}" for j, column in enumerate(columns))))

    # The determinant: by how much areas or volumes are multiplied, and whether orientation is kept.
    area = trace.step("transformations.determinant", phase)
    area.title = text(f"transformations.step.determinant.{space}")
    determinant_id = method.explain(area, grid, r"\det(A)", fold_from=0)
    total = Matrix(rows).det()
    sense = "zero" if total == 0 else "negative" if total < 0 else "positive"
    area.add(paragraph(f"transformations.determinant.{space}.{sense}", d=val(determinant_id), factor=tex(abs(total))))

    # The directions the map keeps.
    eigen = real_eigen(rows)
    kept = trace.step("transformations.directions", phase)
    kept.title = text("transformations.step.directions")
    kept.concept("valeur-propre", "vecteur-propre")
    kept.add(paragraph("transformations.directions.intro"))
    shown: list[dict] = []
    # A scalar matrix keeps every direction: one sentence, instead of the basis directions alone.
    scalar = all(rows[i][j] == (rows[0][0] if i == j else 0) for i in range(dimension) for j in range(dimension))
    if scalar:
        factor = rows[0][0]
        kept.add(paragraph("transformations.directions.all_zero") if factor == 0 else paragraph("transformations.directions.all", value=tex(to_latex(factor, locale))))
    for entry in eigen:
        value = entry["value"]
        latex = to_latex(value, locale) if entry["exact"] else rf"\approx {to_latex(N(value, 4).round(decimals), locale)}"
        for vector in entry["vectors"]:
            pretty = matrix_latex([[c] for c in Matrix(vector).applyfunc(lambda c: N(c, 4).round(decimals))]) if not entry["exact"] else None
            exact_vectors = (Matrix(rows) - value * eye(dimension)).nullspace() if entry["exact"] else []
            index = entry["vectors"].index(vector)
            vector_latex = matrix_latex([[c] for c in exact_vectors[index]]) if entry["exact"] else pretty
            if not scalar:
                key = "transformations.directions.zero" if value == 0 else "transformations.directions.one"
                kept.add(paragraph(key, v=tex(vector_latex), **({} if value == 0 else {"value": tex(latex)})))
            shown.append({"latex": latex, "value": _float(value), "vector": vector})
    if not shown:
        kept.add(paragraph(f"transformations.directions.none.{space}"))
    kept.add(callout("tip", "transformations.directions.more"))

    trace.conclusion = [result(f"transformations.conclusion.{sense}", d=val(determinant_id), count=plain(len(shown)))]
    trace.summary = {
        "dimension": dimension,
        "matrix": [[_float(c) for c in row] for row in rows],
        "determinant": {"exact": srepr(total), "latex": to_latex(total, locale), "value": _float(total)},
        "directions": shown,
    }
    return trace.to_dict()
