"""Is a set defined by equations a sub-space of R^n? A basis and its dimension (SPEC §11.2, §12.1).

The method (digest M4.1, M4.2, M4.8): a subset F of R^n is a sub-space when it contains the zero
vector and is stable under addition and under multiplication by a real. The three conditions are
really verified, in that order. When one fails, the trace exhibits a concrete counter-example.
When F is a sub-space, a basis is found by solving the homogeneous system of its equations
(the shared Gauss elimination) and splitting the generic element along the free coordinates.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from itertools import product

from sympy import Expr, Integer, Matrix, Poly, Rational, Symbol, expand, simplify, srepr
from sympy.polys.polyerrors import GeneratorsError, PolynomialError

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...parsing import parse_equation, parse_number
from ...printing import to_latex
from ...trace.matrices import matrix_latex, par, parse_matrix
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text
from .pivot_gauss import explain_system

PAGE = "sous-espaces"
NAMES = ("x", "y", "z", "t")
SPACES = (2, 3, 4)
MAX_EQUATIONS = 3
SEARCH_RANGE = 3  # counter-examples are searched among the integer points of [-3, 3]^n
SEARCH_LIMIT = 60  # how many small elements of F are combined
SCALARS = (Integer(-1), Integer(2), Rational(1, 2))
CONDITIONS = ("zero", "sum", "scalar")


# ---------------------------------------------------------------------------
# Reading the input and the exact facts about the set
# ---------------------------------------------------------------------------

@dataclass
class Study:
    n: int
    syms: list[Symbol]
    sides: list[tuple[Expr, Expr]]
    forms: list[Expr]  # left - right, expanded: the equation "form = 0"
    kind: str  # linear | affine | nonlinear

    def at(self, expr: Expr, point: list[Expr] | tuple) -> Expr:
        return expr.xreplace(dict(zip(self.syms, point, strict=True)))

    def holds(self, i: int, point: list[Expr] | tuple) -> bool:
        left, right = self.sides[i]
        return _equal(self.at(left, point), self.at(right, point))

    def member(self, point: list[Expr] | tuple) -> bool:
        return all(self.holds(i, point) for i in range(len(self.sides)))

    def zero(self) -> list[Expr]:
        return [Integer(0)] * self.n

    def coefficients(self) -> list[list[Expr]] | None:
        """The rows of the linear form of each equation (None when an equation is not of degree 1)."""
        if self.kind == "nonlinear":
            return None
        return [[Poly(f, *self.syms).coeff_monomial(s) for s in self.syms] for f in self.forms]


def _equal(first: Expr, second: Expr) -> bool:
    difference = first - second
    if difference == 0:
        return True
    if difference.is_Rational:
        return False
    return bool(difference.is_number and simplify(difference) == 0)


def _kind(forms: list[Expr], syms: list[Symbol]) -> str:
    affine = False
    for form in forms:
        try:
            poly = Poly(form, *syms)
        except (PolynomialError, GeneratorsError):
            return "nonlinear"
        if poly.is_zero:
            continue
        if poly.total_degree() > 1:
            return "nonlinear"
        if poly.coeff_monomial(1) != 0:
            affine = True
    return "affine" if affine else "linear"


def _study(input: object) -> tuple[Study, list[str]]:
    if not isinstance(input, dict):
        raise InvalidInput("sousespaces.error.count", field="equations")
    n = input.get("n")
    if isinstance(n, bool) or n not in SPACES:
        raise InvalidInput("sousespaces.error.n", field="n")
    n = int(n)
    raw = input.get("equations")
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_EQUATIONS:
        raise InvalidInput("sousespaces.error.count", field="equations")
    names = NAMES[:n]
    sides = [parse_equation(str(source), names, field=f"equations.{i}") for i, source in enumerate(raw)]
    syms = [Symbol(name, real=True) for name in names]
    forms = [expand(left - right) for left, right in sides]
    return Study(n, syms, sides, forms, _kind(forms, syms)), [str(source) for source in raw]


def _consistent(study: Study) -> bool:
    """Whether an affine set is non-empty."""
    rows = study.coefficients() or []
    constants = [[-Poly(f, *study.syms).coeff_monomial(1)] for f in study.forms]
    return Matrix(rows).rank() == Matrix(rows).row_join(Matrix(constants)).rank()


def _conditions(study: Study) -> dict[str, bool] | None:
    """Which of the three conditions hold, decided exactly (None for a non-linear set)."""
    if study.kind == "nonlinear":
        return None
    if study.kind == "linear":
        return {"zero": True, "sum": True, "scalar": True}
    empty = not _consistent(study)  # an empty set is stable by default
    return {"zero": False, "sum": empty, "scalar": empty}


def _ordered_points(n: int) -> list[tuple[int, ...]]:
    points = [p for p in product(range(-SEARCH_RANGE, SEARCH_RANGE + 1), repeat=n) if any(p)]
    return sorted(points, key=lambda p: (sum(abs(c) for c in p), sum(1 for c in p if c < 0), p))


def _search(study: Study) -> dict | None:
    """A counter-example among small integer points: two elements whose sum leaves F, or an element and a real."""
    members: list[list[Expr]] = []
    for point in _ordered_points(study.n):
        candidate = [Integer(c) for c in point]
        if study.member(candidate):
            members.append(candidate)
            if len(members) >= SEARCH_LIMIT:
                break
    for i, u in enumerate(members):
        for v in members[i + 1 :]:
            total = [a + b for a, b in zip(u, v, strict=True)]
            if not study.member(total):
                return {"kind": "sum", "u": u, "v": v, "w": total}
    for u in members:
        for lam in SCALARS:
            scaled = [lam * a for a in u]
            if not study.member(scaled):
                return {"kind": "scalar", "lam": lam, "u": u, "w": scaled}
    return None


def _decide(study: Study) -> dict:
    """The verdict of the three conditions: `subspace` (True, False or None), the `failed` condition and the counter-example."""
    zero = study.zero()
    failing = [i for i in range(len(study.sides)) if not study.holds(i, zero)]
    if failing:
        return {"subspace": False, "failed": "zero", "equation": failing[0], "example": None}
    if study.kind == "linear":
        return {"subspace": True, "failed": None, "equation": None, "example": None}
    example = _search(study)
    if example is None:
        return {"subspace": None, "failed": None, "equation": None, "example": None}
    violated = next(i for i in range(len(study.sides)) if not study.holds(i, example["w"]))
    return {"subspace": False, "failed": example["kind"], "equation": violated, "example": example}


def _reference(study: Study) -> dict:
    """The basis of a linear set, from the reduced echelon form of its equations (exact, without any trace)."""
    reduced, pivots = Matrix(study.coefficients() or []).rref()
    free = [c for c in range(study.n) if c not in pivots]
    basis: list[list[Expr]] = []
    for k in free:
        vector = [Integer(0)] * study.n
        vector[k] = Integer(1)
        for r, c in enumerate(pivots):
            vector[c] = -reduced[r, k]
        basis.append(vector)
    return {"basis": basis, "rank": len(pivots), "free": free}


# ---------------------------------------------------------------------------
# Writing equations with their values substituted
# ---------------------------------------------------------------------------

def _substituted(expr: Expr, syms: list[Symbol], values: list[Expr]) -> str:
    """LaTeX of `expr` where each coordinate is replaced by its value, one product per term (`2 \\times 0`)."""
    expr = expand(expr)
    if expr == 0:
        return "0"
    tokens = {s: Symbol("qq" + chr(97 + i)) for i, s in enumerate(syms)}
    terms: list[tuple[Expr, dict]] = []
    for term in _ordered_terms(expr, syms):
        coefficient, rest = term.as_independent(*syms, as_Add=False)
        powers = {k: v for k, v in rest.as_powers_dict().items() if k != 1}
        if not coefficient.is_number or any(k not in syms or not isinstance(v, Integer) for k, v in powers.items()):
            line = to_latex(expr.xreplace(tokens))
            for i, s in enumerate(syms):
                line = line.replace(to_latex(tokens[s]), par(values[i]))
            return line
        terms.append((coefficient, powers))
    out = ""
    for index, (coefficient, powers) in enumerate(terms):
        parts = []
        if abs(coefficient) != 1 or not powers:
            parts.append(to_latex(abs(coefficient)))
        for i, s in enumerate(syms):
            if s not in powers:
                continue
            value, k = values[i], int(powers[s])
            if k == 1:
                parts.append(par(value))
            elif value.is_Symbol or (value.is_number and value >= 0):
                parts.append(rf"{to_latex(value)}^{{{k}}}")
            else:
                parts.append(rf"\left({to_latex(value)}\right)^{{{k}}}")
        body = r" \times ".join(parts)
        negative = coefficient < 0
        out += (("-" if negative else "") + body) if index == 0 else ((" - " if negative else " + ") + body)
    return out


def _space(n: int) -> str:
    return rf"\mathbb{{R}}^{{{n}}}"


def _column(entries: list[Expr]) -> str:
    return matrix_latex([[e] for e in entries])


def _ordered_terms(expr: Expr, syms: list[Symbol]) -> list[Expr]:
    """The terms of a sum in the order of the declared variables (`x + t`, not `t + x`), the constant last."""
    def key(term: Expr) -> tuple[int, int]:
        positions = [i for i, s in enumerate(syms) if term.has(s)]
        return (positions[0] if positions else len(syms), -len(positions))
    return sorted(list(expr.args) if expr.is_Add else [expr], key=key)


def _written(expr: Expr, syms: list[Symbol]) -> str:
    """LaTeX of `expr` with its terms in the order of the declared variables."""
    terms = _ordered_terms(expr, syms)
    out = ""
    for index, term in enumerate(terms):
        negative = term.could_extract_minus_sign()
        body = to_latex(-term if negative else term)
        if index == 0:
            out = ("-" if negative else "") + body
        else:
            out += (" - " if negative else " + ") + body
    return out


def _equation_latex(study: Study, i: int) -> str:
    left, right = study.sides[i]
    return rf"{_written(left, study.syms)} = {_written(right, study.syms)}"


def _set_latex(study: Study) -> str:
    equations = [_equation_latex(study, i) for i in range(len(study.sides))]
    condition = equations[0] if len(equations) == 1 else r"\begin{cases} " + r" \\ ".join(equations) + r" \end{cases}"
    return rf"F = \left\{{ {_column(study.syms)} \in {_space(study.n)}\ \middle|\ {condition} \right\}}"


def _check_lines(step: Step, study: Study, i: int, point: list[Expr]) -> tuple[list[dict], bool]:
    """The equation `i` computed at a point: the line with the values, then what each side comes to."""
    trace = step.trace
    left, right = study.sides[i]
    shown = [_substituted(side, study.syms, point) for side in (left, right)]
    ok = study.holds(i, point)
    ids = []
    for side, written in zip((left, right), shown, strict=True):
        value = study.at(side, point)
        derivation = None if written == to_latex(value) else rf"{written} = {to_latex(value)}"
        ids.append(step.value(value, "sousespaces.side", derivation=derivation))
    relation = "=" if ok else r"\neq"
    blocks = [math(rf"{shown[0]} = {shown[1]}"), math(rf"{trace.ref(ids[0])} {relation} {trace.ref(ids[1])}", ids)]
    return blocks, ok


def _membership(step: Step, study: Study, name: str, point: list[Expr]) -> bool:
    """Writes the check that `point` satisfies every equation. Returns whether it does."""
    step.add(paragraph("sousespaces.membership", name=tex(name), vector=tex(_column(point))))
    everything = True
    for i in range(len(study.sides)):
        blocks, ok = _check_lines(step, study, i, point)
        step.add(*blocks)
        everything = everything and ok
    return everything


# ---------------------------------------------------------------------------
# The solver
# ---------------------------------------------------------------------------

def _zero_step(trace: Trace, phase: str, study: Study) -> tuple[Step, int | None]:
    step = trace.step("sousespaces.zero", phase)
    step.title = text("sousespaces.step.zero")
    step.concept("sous-espace-vectoriel", "vecteur-nul")
    step.add(paragraph("sousespaces.zero.intro", space=tex(_space(study.n)), zero=tex(_column(study.zero()))))
    failing = None
    for i in range(len(study.sides)):
        blocks, ok = _check_lines(step, study, i, study.zero())
        step.add(*blocks)
        if not ok and failing is None:
            failing = i
    if failing is None:
        step.add(paragraph("sousespaces.zero.holds"))
    else:
        step.add(paragraph("sousespaces.zero.fails", equation=tex(_equation_latex(study, failing))))
    return step, failing


def _primes(study: Study) -> list[Symbol]:
    return [Symbol(f"{s.name}'", real=True) for s in study.syms]


def _linear_sum_step(trace: Trace, phase: str, study: Study) -> Step:
    step = trace.step("sousespaces.sum", phase)
    step.title = text("sousespaces.step.sum")
    step.concept("sous-espace-vectoriel")
    u, v = list(study.syms), _primes(study)
    active = [f for f in study.forms if f != 0]
    step.add(paragraph("sousespaces.sum.take", u=tex(_column(u)), v=tex(_column(v))))
    if not active:
        step.add(paragraph("sousespaces.trivial"))
        return step
    step.add(paragraph("sousespaces.sum.hypothesis"))
    for f in active:
        f_v = f.xreplace(dict(zip(u, v, strict=True)))
        step.add(math(rf"{_written(f, u)} = 0 \qquad {_written(f_v, v)} = 0"))
    total = [a + b for a, b in zip(u, v, strict=True)]
    step.add(paragraph("sousespaces.sum.compute"), math(rf"u + v = {_column(u)} + {_column(v)} = {_column(total)}"))
    for f in active:
        f_v = f.xreplace(dict(zip(u, v, strict=True)))
        zero = step.value(Integer(0), "sousespaces.side", derivation=r"0 + 0 = 0")
        step.add(
            math(rf"{_substituted(f, u, total)} = \left({_written(f, u)}\right) + \left({_written(f_v, v)}\right) = 0 + 0 = {trace.ref(zero)}", [zero]),
        )
    step.add(paragraph("sousespaces.sum.holds"))
    return step


def _linear_scalar_step(trace: Trace, phase: str, study: Study) -> Step:
    step = trace.step("sousespaces.scalar", phase)
    step.title = text("sousespaces.step.scalar")
    step.concept("sous-espace-vectoriel")
    u = list(study.syms)
    lam = Symbol("lambda", real=True)
    scaled = [lam * s for s in u]
    active = [f for f in study.forms if f != 0]
    step.add(paragraph("sousespaces.scalar.take", u=tex(_column(u))))
    if not active:
        step.add(paragraph("sousespaces.trivial"))
        return step
    step.add(paragraph("sousespaces.scalar.hypothesis"))
    for f in active:
        step.add(math(rf"{_written(f, list(study.syms))} = 0"))
    step.add(paragraph("sousespaces.scalar.compute"), math(rf"\lambda u = \lambda {_column(u)} = {_column(scaled)}"))
    for f in active:
        zero = step.value(Integer(0), "sousespaces.side", derivation=r"\lambda \times 0 = 0")
        step.add(math(rf"{_substituted(f, u, scaled)} = \lambda \left({_written(f, u)}\right) = \lambda \times 0 = {trace.ref(zero)}", [zero]))
    step.add(paragraph("sousespaces.scalar.holds"))
    return step


def _nonlinear_sum_step(trace: Trace, phase: str, study: Study, example: dict | None) -> Step:
    step = trace.step("sousespaces.sum", phase)
    step.title = text("sousespaces.step.sum")
    step.concept("sous-espace-vectoriel")
    step.add(paragraph("sousespaces.search.sum", low=tex(str(-SEARCH_RANGE)), high=tex(str(SEARCH_RANGE))))
    if example is None or example["kind"] != "sum":
        step.add(paragraph("sousespaces.search.none_sum"))
        return step
    u, v, w = example["u"], example["v"], example["w"]
    step.add(paragraph("sousespaces.sum.found", u=tex(_column(u)), v=tex(_column(v))))
    _membership(step, study, "u", u)
    _membership(step, study, "v", v)
    step.add(paragraph("sousespaces.sum.total"), math(rf"u + v = {_column(u)} + {_column(v)} = {_column(w)}"))
    _membership(step, study, "u + v", w)
    step.add(paragraph("sousespaces.sum.fails", w=tex(_column(w))))
    return step


def _nonlinear_scalar_step(trace: Trace, phase: str, study: Study, example: dict | None) -> Step:
    step = trace.step("sousespaces.scalar", phase)
    step.title = text("sousespaces.step.scalar")
    step.concept("sous-espace-vectoriel")
    step.add(paragraph("sousespaces.search.scalar", low=tex(str(-SEARCH_RANGE)), high=tex(str(SEARCH_RANGE))))
    if example is None or example["kind"] != "scalar":
        step.add(paragraph("sousespaces.search.none_scalar"))
        return step
    u, w, lam = example["u"], example["w"], example["lam"]
    step.add(paragraph("sousespaces.scalar.found", lam=tex(lam), u=tex(_column(u))))
    _membership(step, study, "u", u)
    step.add(paragraph("sousespaces.scalar.product"), math(rf"\lambda u = {par(lam)} {_column(u)} = {_column(w)}"))
    _membership(step, study, r"\lambda u", w)
    step.add(paragraph("sousespaces.scalar.fails", lam=tex(lam), w=tex(_column(w))))
    return step


def _vector_with_refs(step: Step, entries: list[Expr]) -> tuple[str, list[str]]:
    """A column whose entries are values of the step, so each can be inspected."""
    ids = [step.value(e, "sousespaces.coordinate") for e in entries]
    return rf"\begin{{pmatrix}} {r' \\ '.join(step.trace.ref(i) for i in ids)} \end{{pmatrix}}", ids


def _basis_steps(trace: Trace, study: Study, phase: str) -> tuple[Step, dict]:
    """Part 2: the homogeneous system, then the parametrisation and the basis."""
    n = study.n
    rows = [[*study.coefficients()[i], Integer(0)] for i in range(len(study.forms))]
    system = trace.step("sousespaces.system", phase)
    system.title = text("sousespaces.step.system")
    system.concept("systeme-lineaire", "pivot-de-gauss")
    system.add(paragraph("sousespaces.system.intro"))
    found = explain_system(trace, rows, parent=system, unknowns=study.syms, collapsed=True)
    principal, symbols, expressions = found["principal"], found["symbols"], found["expressions"]
    free = [c for c in range(n) if c not in principal]
    names = tex(r",\ ".join(to_latex(symbols[c]) for c in principal)) if principal else None
    if not principal:
        system.add(paragraph("sousespaces.system.free_all"))
    else:
        if free:
            free_names = tex(r",\ ".join(to_latex(symbols[c]) for c in free))
            system.add(paragraph("sousespaces.system.solved", principal=names, free=free_names, count=plain(len(free))))
        else:
            system.add(paragraph("sousespaces.system.all_principal", principal=names))
        lines = [rf"{to_latex(symbols[c])} = {trace.ref(found['values'][c])}" for c in principal]
        system.add(math(r",\qquad ".join(lines), [found["values"][c] for c in principal]))
    if found["rank"] < len(study.forms):
        system.add(callout("remark", "sousespaces.system.redundant", rank=plain(found["rank"]), count=plain(len(study.forms))))

    step = trace.step("sousespaces.basis", phase)
    step.title = text("sousespaces.step.basis")
    step.concept("base", "dimension", "famille-libre", "sous-espace-engendre")
    generic = [expressions[c] if c in principal else symbols[c] for c in range(n)]
    vectors = [[expand(g).diff(symbols[k]) for g in generic] for k in free]
    d = len(free)
    rank = found["rank"]
    dimension = step.value(Integer(d), "sousespaces.dimension", derivation=rf"{n} - {rank} = {d}")
    dim_line = math(rf"\dim F = n - \mathrm{{rg}} = {n} - {rank} = {trace.ref(dimension)}", [dimension])
    info = {"free": free, "vectors": vectors, "dimension": d, "rank": rank, "dimension_id": dimension}

    if d == 0:
        step.add(
            paragraph("sousespaces.basis.nothing_free"),
            math(rf"F = \left\{{ {_column(generic)} \right\}} = \{{ 0 \}}"),
            paragraph("sousespaces.basis.empty"),
            dim_line,
        )
        info["basis_latex"] = r"\varnothing"
        return step, info

    cells = [[trace.ref(found["values"][c]) if c in principal else to_latex(symbols[c])] for c in range(n)]
    generic_latex = rf"\begin{{pmatrix}} {r' \\ '.join(row[0] for row in cells)} \end{{pmatrix}}"
    free_names = ",\\ ".join(to_latex(symbols[k]) for k in free)
    refs = [found["values"][c] for c in principal]
    columns, ids = [], []
    for vector in vectors:
        column, column_ids = _vector_with_refs(step, vector)
        columns.append(column)
        ids.extend(column_ids)
    split = " + ".join(rf"{to_latex(symbols[k])} {columns[j]}" for j, k in enumerate(free))
    plain_vectors = [_column(vector) for vector in vectors]
    step.add(
        paragraph("sousespaces.basis.generic", free=tex(free_names), count=plain(d)),
        math(rf"F = \left\{{ {generic_latex},\ {free_names} \in \mathbb{{R}} \right\}}", refs),
        paragraph("sousespaces.basis.split"),
        math(rf"{generic_latex} = {split}", refs + ids),
        paragraph("sousespaces.basis.vect", count=plain(d)),
        math(rf"F = \left\{{ {split},\ {free_names} \in \mathbb{{R}} \right\}} = \mathrm{{Vect}}\left( {r',\ '.join(columns)} \right)", ids),
        paragraph("sousespaces.basis.free", free=tex(free_names), count=plain(d)),
        paragraph("sousespaces.basis.dimension", count=plain(d)),
        math(rf"\mathcal{{B}} = \left( {r',\ '.join(plain_vectors)} \right)"),
        dim_line,
    )
    info["basis_latex"] = rf"\left( {r',\ '.join(plain_vectors)} \right)"
    return step, info


def _questions(study: Study, decision: dict, steps: dict, info: dict | None) -> list[dict]:
    questions: list[dict] = []
    conditions = _conditions(study)
    if conditions is not None and (study.kind == "linear" or _consistent(study)):
        questions.append({
            "id": "conditions", "kind": "sousespaces.conditions", "stepId": steps["first"].id, "answerType": "choices", "prompt": text("sousespaces.q.conditions"),
            "options": [{"id": name, "key": f"sousespaces.cond.{name}"} for name in CONDITIONS], "decomposes": False,
        })
    if decision["subspace"] is not None:
        questions.append({
            "id": "subspace", "kind": "sousespaces.subspace", "stepId": steps["last"].id, "answerType": "choice", "prompt": text("sousespaces.q.subspace"),
            "options": [{"id": "yes", "key": "sousespaces.q.subspace.yes"}, {"id": "no", "key": "sousespaces.q.subspace.no"}], "decomposes": False,
        })
    if info is not None:
        questions.append({
            "id": "dimension", "kind": "sousespaces.dimension", "stepId": steps["basis"].id, "answerType": "number", "prompt": text("sousespaces.q.dimension"), "decomposes": False,
        })
        if info["dimension"] >= 1:
            questions.append({
                "id": "basis", "kind": "sousespaces.basis", "stepId": steps["basis"].id, "answerType": "matrix", "prompt": text("sousespaces.q.basis"),
                "shape": {"rows": study.n, "cols": info["dimension"], "colHeads": [rf"v_{{{j + 1}}}" for j in range(info["dimension"])]}, "decomposes": False,
            })
    return questions


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    study, raw = _study(input)
    n = study.n
    trace = Trace(PAGE, {"n": n, "equations": raw}, options.get("locale", "fr"))
    trace.intro = [paragraph("sousespaces.intro", space=tex(_space(n)), count=plain(len(raw))), math(_set_latex(study))]
    decision = _decide(study)
    phase = trace.phase("conditions", "sousespaces.phase.conditions")
    zero_step, failing = _zero_step(trace, phase, study)
    steps = {"first": zero_step, "last": zero_step}
    info = None
    basis: list[list[Expr]] | None = None
    space = tex(_space(n))

    if failing is not None:
        trace.conclusion = [result("sousespaces.conclusion.zero", tone="rejected", space=space, equation=tex(_equation_latex(study, failing)))]
        trace.conclusion.append(callout("remark", "sousespaces.remark.affine" if study.kind == "affine" else "sousespaces.remark.zero"))
    elif study.kind == "linear":
        _linear_sum_step(trace, phase, study)
        scalar_step = _linear_scalar_step(trace, phase, study)
        steps["last"] = scalar_step
        phase2 = trace.phase("basis", "sousespaces.phase.basis")
        basis_step, info = _basis_steps(trace, study, phase2)
        steps["basis"] = basis_step
        basis = info["vectors"]
        d = info["dimension"]
        if d == 0:
            trace.conclusion = [result("sousespaces.conclusion.trivial", space=space)]
        else:
            trace.conclusion = [result("sousespaces.conclusion.subspace", space=space, basis=tex(info["basis_latex"]), dim=tex(str(d)), count=plain(d))]
        trace.conclusion.append(callout("remark", "sousespaces.remark.linear"))
    else:
        example = decision["example"]
        sum_step = _nonlinear_sum_step(trace, phase, study, example)
        steps["last"] = sum_step
        if decision["failed"] != "sum":
            steps["last"] = _nonlinear_scalar_step(trace, phase, study, example)
        if decision["subspace"] is None:
            trace.conclusion = [result("sousespaces.conclusion.undecided", space=space), callout("warning", "sousespaces.remark.undecided")]
        elif decision["failed"] == "sum":
            trace.conclusion = [result("sousespaces.conclusion.sum", tone="rejected", space=space, u=tex(_column(example["u"])), v=tex(_column(example["v"])), w=tex(_column(example["w"])))]
        else:
            trace.conclusion = [result("sousespaces.conclusion.scalar", tone="rejected", space=space, lam=tex(example["lam"]), u=tex(_column(example["u"])), w=tex(_column(example["w"])))]

    trace.summary = {
        "n": n,
        "kind": study.kind,
        "subspace": decision["subspace"],
        "failed": decision["failed"],
        "dimension": info["dimension"] if info else None,
        "basis": [[srepr(c) for c in vector] for vector in basis] if basis is not None else None,
    }
    trace.questions = _questions(study, decision, steps, info)
    return trace.to_dict()


# ---------------------------------------------------------------------------
# Practice: checking an answer
# ---------------------------------------------------------------------------

def _verdict(value: str, note: str | None = None, **params: str) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = params
    return out


def _incorrect(note: str, wrong: list[str], **params: str) -> dict:
    return {**_verdict("incorrect", note, **params), "wrong": wrong}


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, `valid-alternative` (a basis that differs from the reference one) or `incorrect`."""
    study, _ = _study(context)
    decision = _decide(study)
    zero_ok = decision["failed"] != "zero"

    if kind == "sousespaces.conditions":
        expected = _conditions(study)
        if expected is None:
            raise InvalidInput("sousespaces.check.nonlinear_conditions", field="kind")
        selected = answer.get("selected", [])
        if not isinstance(selected, list) or any(c not in CONDITIONS for c in selected):
            raise InvalidInput("sousespaces.check.no_choice", field="selected")
        chosen = {c: c in selected for c in CONDITIONS}
        wrong = [c for c in CONDITIONS if chosen[c] != expected[c]]
        if not wrong:
            return _verdict("correct")
        if "zero" in wrong:
            return _incorrect("sousespaces.check.conditions_zero_true" if expected["zero"] else "sousespaces.check.conditions_zero_false", wrong)
        if study.kind == "affine":
            return _incorrect("sousespaces.check.conditions_affine", wrong)
        return _incorrect("sousespaces.check.conditions", wrong)

    if kind == "sousespaces.subspace":
        if decision["subspace"] is None:
            raise InvalidInput("sousespaces.check.undecided", field="kind")
        choice = str(answer.get("choice", ""))
        if choice not in ("yes", "no"):
            raise InvalidInput("sousespaces.check.no_choice", field="choice")
        if (choice == "yes") == decision["subspace"]:
            return _verdict("correct")
        if choice == "no":
            return _incorrect("sousespaces.check.subspace_is", [choice])
        return _incorrect("sousespaces.check.subspace_zero_only" if zero_ok else "sousespaces.check.subspace_zero_fails", [choice])

    if kind not in ("sousespaces.dimension", "sousespaces.basis"):
        raise InvalidInput("sousespaces.check.unknown", field="kind")
    if decision["subspace"] is not True:
        raise InvalidInput("sousespaces.check.not_subspace", field="kind")
    reference = _reference(study)
    d = len(reference["basis"])

    if kind == "sousespaces.dimension":
        given = parse_number(str(answer.get("value", "")), field="value")
        if given == d:
            return _verdict("correct")
        count = len(study.forms)
        if given == study.n:
            return _incorrect("sousespaces.check.dimension_ambient", ["value"])
        if given == count:
            return _incorrect("sousespaces.check.dimension_equations", ["value"])
        if given == study.n - count:
            return _incorrect("sousespaces.check.dimension_redundant", ["value"])
        return _incorrect("sousespaces.check.dimension", ["value"])

    rows = parse_matrix(answer.get("matrix"), field="matrix", max_rows=study.n, max_cols=d)
    if len(rows) != study.n or len(rows[0]) != d:
        raise InvalidInput("sousespaces.check.shape", field="matrix")
    if any(c.free_symbols for row in rows for c in row):
        raise InvalidInput("sousespaces.check.not_numeric", field="matrix")
    columns = [[rows[r][c] for r in range(study.n)] for c in range(d)]
    outside = [c for c, column in enumerate(columns) if not study.member(column)]
    if outside:
        return _incorrect("sousespaces.check.basis_outside", [str(c) for c in outside], k=str(outside[0] + 1))
    if Matrix(columns).rank() < d:
        if any(all(entry == 0 for entry in column) for column in columns):
            return _incorrect("sousespaces.check.basis_zero", [str(c) for c in range(d)])
        return _incorrect("sousespaces.check.basis_dependent", [str(c) for c in range(d)])
    if Matrix(columns) == Matrix(reference["basis"]):
        return _verdict("correct")
    return _verdict("valid-alternative", "sousespaces.check.basis_alternative")


# ---------------------------------------------------------------------------
# Practice: new exercises
# ---------------------------------------------------------------------------

def _linear_text(coefficients: list[int], names: tuple[str, ...]) -> str:
    out = ""
    for c, name in zip(coefficients, names, strict=True):
        if c == 0:
            continue
        body = name if abs(c) == 1 else f"{abs(c)}{name}"
        out += ("-" if c < 0 else "") + body if not out else (" - " if c < 0 else " + ") + body
    return out or "0"


def _with_constant(body: str, constant: int) -> str:
    if constant == 0:
        return body
    if body == "0":
        return str(constant)
    return f"{body} {'-' if constant < 0 else '+'} {abs(constant)}"


def _linear_equation(rng: random.Random, coefficients: list[int], names: tuple[str, ...], constant: int = 0) -> str:
    """`a.x = c` written either with everything on the left, or with one coordinate isolated."""
    if rng.randrange(2) == 0:
        return f"{_linear_text(coefficients, names)} = {constant}"
    k = rng.choice([i for i, c in enumerate(coefficients) if c != 0])
    sign = 1 if coefficients[k] > 0 else -1
    left = _linear_text([coefficients[i] * sign if i == k else 0 for i in range(len(names))], names)
    right = _linear_text([-coefficients[i] * sign if i != k else 0 for i in range(len(names))], names)
    return f"{left} = {_with_constant(right, constant * sign)}"


def _coefficients(rng: random.Random, n: int, nonzero: int) -> list[int]:
    coefficients = [0] * n
    for k in rng.sample(range(n), nonzero):
        coefficients[k] = rng.choice([-3, -2, -1, 1, 2, 3])
    return coefficients


def _independent(rng: random.Random, n: int, count: int) -> list[list[int]]:
    while True:
        rows = [_coefficients(rng, n, rng.randint(2, min(n, 3))) for _ in range(count)]
        if Matrix(rows).rank() == count:
            return rows


NONLINEAR = ("{p}*{q} = 0", "{p}^2 + {q}^2 = {r}^2", "{p} = {q}^2", "{p}^2 = {q}^2", "{p}*{q} = {r}", "{p} = abs({q})")


def _draw(rng: random.Random, level: int) -> dict | None:
    if level <= 1:
        n = rng.choice([2, 3])
        names = NAMES[:n]
        return {"n": n, "equations": [_linear_equation(rng, _coefficients(rng, n, rng.randint(2, n)), names)]}
    if level == 2:
        names = NAMES[:3]
        if rng.randrange(4) == 0:
            constant = rng.choice([-3, -2, -1, 1, 2, 3])
            return {"n": 3, "equations": [_linear_equation(rng, _coefficients(rng, 3, rng.randint(1, 3)), names, constant)]}
        rows = _independent(rng, 3, rng.choice([1, 2, 2]))
        return {"n": 3, "equations": [_linear_equation(rng, row, names) for row in rows]}
    if rng.randrange(4) == 0:
        n = rng.choice([3, 4])
        p, q, r = rng.sample(NAMES[:n], 3)
        template = rng.choice(NONLINEAR)
        study, _ = _study({"n": n, "equations": [template.format(p=p, q=q, r=r)]})
        if _decide(study)["failed"] not in ("sum", "scalar"):
            return None
        return {"n": n, "equations": [template.format(p=p, q=q, r=r)]}
    rows = _independent(rng, 4, 2)
    return {"n": 4, "equations": [_linear_equation(rng, row, NAMES[:4]) for row in rows]}


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """An exercise to finish by hand: level 1 one equation, level 2 up to two equations or an affine one, level 3 R^4 or a non-linear set."""
    rng = random.Random(seed)
    while True:
        exercise = _draw(rng, level)
        if exercise is not None:
            return exercise
