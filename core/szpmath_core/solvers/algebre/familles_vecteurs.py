"""Families of vectors of R^n (SPEC §11, §12.1).

The vectors are the columns of a matrix `U` (n rows, k columns). Every question about them comes
down to the linear system `lambda_1 u_1 + ... + lambda_k u_k = b` for a right-hand side `b`:
  - libre / base / rang: `b = 0` (the zero combination);
  - generatrice: `b` is an arbitrary vector with literal coordinates `a_1 ... a_n`;
  - combinaison: `b = w`, the given vector.
The system is always solved by the shared Gauss elimination (`explain_system`); this page only
writes the system, reads the result and interprets it.
"""

from __future__ import annotations

import random
from math import lcm

from sympy import Expr, Integer, Matrix, Rational, Symbol, expand, srepr, sympify

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...parsing import parse_entry, parse_expression
from ...printing import to_latex
from ...trace.matrices import Grid, matrices, matrix_latex, par
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val
from .pivot_gauss import System, explain_system

PAGE = "familles-vecteurs"
TASKS = ("libre", "generatrice", "base", "rang", "combinaison")
MAX_DIM = 5


# ---------------------------------------------------------------------------
# Reading the input and exact facts (no trace involved)
# ---------------------------------------------------------------------------

def _number(cell: object, field: str) -> Expr:
    value = parse_entry(str(cell), field=field)
    if not value.is_number:
        raise InvalidInput("familles.error.entry", field=field)
    return value


def _read(input: dict) -> tuple[list[list[Expr]], str, list[Expr] | None]:
    """The matrix whose columns are the vectors, the task, and the target vector (combinaison only)."""
    raw = input.get("vectors")
    if not isinstance(raw, list) or not raw or not all(isinstance(row, list) and row for row in raw) or len({len(row) for row in raw}) != 1:
        raise InvalidInput("familles.error.shape", field="vectors")
    if len(raw) > MAX_DIM or len(raw[0]) > MAX_DIM:
        raise InvalidInput("familles.error.too_large", field="vectors")
    rows = [[_number(cell, f"vectors.{i}.{j}") for j, cell in enumerate(row)] for i, row in enumerate(raw)]
    task = input.get("task")
    if task not in TASKS:
        raise InvalidInput("familles.error.task", field="task")
    if task != "combinaison":
        return rows, task, None
    given = input.get("target")
    if not isinstance(given, list) or len(given) != len(rows):
        raise InvalidInput("familles.error.target", field="target")
    # The target is a flat list of entries; a one-column grid (a list of one-cell rows) is accepted too.
    cells = [cell[0] if isinstance(cell, list) and len(cell) == 1 else cell for cell in given]
    if any(isinstance(cell, list) for cell in cells):
        raise InvalidInput("familles.error.target", field="target")
    return rows, task, [_number(cell, f"target.{i}.0") for i, cell in enumerate(cells)]


def _columns(rows: list[list[Expr]]) -> list[list[Expr]]:
    return [[row[j] for row in rows] for j in range(len(rows[0]))]


def _facts(rows: list[list[Expr]]) -> dict:
    n, k = len(rows), len(rows[0])
    rank = Matrix(rows).rank()
    return {"n": n, "k": k, "rank": rank, "libre": rank == k, "generatrice": rank == n, "base": rank == k == n}


def _combines(rows: list[list[Expr]], target: list[Expr]) -> bool:
    return Matrix(rows).row_join(Matrix(target)).rank() == Matrix(rows).rank()


# ---------------------------------------------------------------------------
# Notation
# ---------------------------------------------------------------------------

def _u(j: int) -> str:
    return f"u_{{{j + 1}}}"


def _lam(j: int) -> str:
    return rf"\lambda_{{{j + 1}}}"


def _space(n: int) -> dict:
    return tex(rf"\mathbb{{R}}^{{{n}}}")


def _vector(column: list[Expr]) -> str:
    return matrix_latex([[c] for c in column])


def _unknowns(k: int) -> list[Symbol]:
    return [Symbol(f"lambda_{j + 1}") for j in range(k)]


def _literals(n: int) -> list[Symbol]:
    return [Symbol(f"a_{i + 1}") for i in range(n)]


def _family(indices: list[int]) -> str:
    return r"\left(" + ", ".join(_u(j) for j in indices) + r"\right)"


def _combination(coefficients: list[Expr], bodies: list[str], sep: str = "") -> str:
    """`2u_1 - u_2`: the terms with a non-zero coefficient, signs folded into the operators."""
    out = ""
    for coefficient, body in zip(coefficients, bodies, strict=True):
        if coefficient == 0:
            continue
        negative = coefficient < 0
        magnitude = -coefficient if negative else coefficient
        term = body if magnitude == 1 else f"{to_latex(magnitude)}{sep}{body}"
        if out:
            out += (" - " if negative else " + ") + term
        else:
            out = ("-" if negative else "") + term
    return out or "0"


def _zero_vector(n: int) -> str:
    return _vector([Integer(0)] * n)


# ---------------------------------------------------------------------------
# Reading the elimination
# ---------------------------------------------------------------------------

def _names(indices: list[int]) -> dict:
    return tex(r",\ ".join(_lam(j) for j in indices))


def _secondary(found: dict, k: int) -> list[int]:
    return [j for j in range(k) if j not in found["principal"]]


def _solution_with(found: dict, k: int, assigned: dict[int, Expr]) -> list[Expr]:
    """The coefficients when the secondary unknowns take the given values (the others are 0)."""
    symbols = found["symbols"]
    values = {symbols[j]: assigned.get(j, Integer(0)) for j in _secondary(found, k)}
    out: list[Expr] = [Integer(0)] * k
    for j in range(k):
        out[j] = values[symbols[j]] if j in _secondary(found, k) else expand(found["expressions"][j].subs(values))
    return out


def _dependency(found: dict, k: int, s: int, scaled: bool) -> tuple[list[Expr], Expr]:
    """A non-zero solution of the zero combination: unknown `s` takes a value t, the other secondary ones 0.

    With `scaled`, t is the smallest positive integer that clears every denominator.
    """
    ratios = _solution_with(found, k, {s: Integer(1)})
    t = lcm(*(Rational(r).q for r in ratios)) if scaled else 1
    return [Integer(t) * r for r in ratios], Integer(t)


def _impossible_rows(found: dict, n: int) -> list[Expr]:
    """The right-hand sides of the rows that read 0 = b with b not zero, in the echelon form."""
    rows = [[sympify(c) for c in row] for row in found["echelon"]]
    return [expand(row[-1]) for row in rows[found["rank"] : n] if expand(row[-1]) != 0]


# ---------------------------------------------------------------------------
# The solver
# ---------------------------------------------------------------------------

def _shortcuts(task: str, n: int, k: int, columns: list[list[Expr]]) -> list[dict]:
    """What can be said before any computation, without replacing it."""
    blocks: list[dict] = []
    if task in ("libre", "base"):
        if k > n:
            blocks.append(paragraph("familles.shortcut.more", n=plain(n), k=plain(k)))
        zero = [j for j, column in enumerate(columns) if all(c == 0 for c in column)]
        if zero:
            blocks.append(paragraph("familles.shortcut.zero", u=tex(_u(zero[0]))))
        if k == 2:
            blocks.append(paragraph("familles.shortcut.two"))
    elif task == "generatrice" and k < n:
        blocks.append(paragraph("familles.shortcut.fewer", n=plain(n), k=plain(k)))
    elif task == "rang":
        blocks.append(paragraph("familles.shortcut.bound", n=plain(n), k=plain(k), m=plain(min(n, k))))
    return blocks


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    rows, task, target = _read(input)
    n, k = len(rows), len(rows[0])
    echo: dict = {"vectors": input["vectors"], "task": task}
    if target is not None:
        echo["target"] = input["target"]
    trace = Trace(PAGE, echo, options.get("locale", "fr"))
    columns = _columns(rows)
    facts = _facts(rows)

    grid = Grid.from_input(trace, rows, "entry")
    column_grids = [Grid(trace, [[row[j]] for row in rows], [[ids[j]] for ids in grid.ids]) for j in range(k)]
    items: list[str | dict] = []
    for j, column_grid in enumerate(column_grids):
        items += [(r"\quad " if j else "") + f"{_u(j)} =", column_grid.item()]
    if target is not None:
        items += [r"\quad w =", Grid.from_input(trace, [[c] for c in target], "entry").item()]
    trace.intro = [paragraph(f"familles.intro.{task}", n=plain(n), k=plain(k), count=plain(k), space=_space(n)), matrices(*items)]

    summary = {"n": n, "k": k, "task": task, "rank": int(facts["rank"]), "libre": facts["libre"], "generatrice": facts["generatrice"], "base": facts["base"],
               "relation": None, "coefficients": None, "combination": None}
    if target is not None:
        summary["combination"] = _combines(rows, target)

    # ----- Counting alone settles a base of the wrong size -----
    if task == "base" and k != n:
        phase = trace.phase("comptage", "familles.phase.comptage")
        step = trace.step("familles.count", phase)
        step.title = text("familles.step.count")
        step.concept("base", "dimension", "famille-libre", "famille-generatrice")
        step.add(paragraph("familles.count.rule"), paragraph("familles.count.fewer" if k < n else "familles.count.more", n=plain(n), k=plain(k)))
        trace.conclusion = [
            result("familles.conclusion.base_count", tone="rejected", n=plain(n), k=plain(k), space=_space(n)),
            callout("remark", "familles.remark.base_count"),
        ]
        trace.summary = summary
        trace.questions = [_conclusion_question(task, step.id, summary)]
        return trace.to_dict()

    # ----- Phase 1: the system -----
    phase = trace.phase("mise", "familles.phase.mise")
    shortcuts = _shortcuts(task, n, k, columns)
    if shortcuts:
        hint = trace.step("familles.shortcut", phase)
        hint.title = text("familles.step.shortcut")
        concepts = ["famille-generatrice", "dimension"] if task == "generatrice" else ["famille-libre", "famille-liee", "dimension", "vecteurs-colineaires", "rang"]
        hint.concept(*concepts)
        hint.add(*shortcuts)

    unknowns = _unknowns(k)
    homogeneous = task != "generatrice" and task != "combinaison"
    if task == "generatrice":
        literals = _literals(n)
        right = list(literals)
    elif task == "combinaison":
        literals = []
        right = list(target or [])
    else:
        literals = []
        right = [Integer(0)] * n
    system = [list(rows[i]) + [right[i]] for i in range(n)]

    setup = trace.step("familles.setup", phase)
    setup.title = text(f"familles.step.setup.{'zero' if homogeneous else task}")
    setup.concept("combinaison-lineaire", "systeme-lineaire", *(["famille-libre"] if homogeneous else ["famille-generatrice"] if literals else []))
    setup.add(paragraph(f"familles.setup.goal.{task}"))
    left = " + ".join(rf"{_lam(j)} {_vector(columns[j])}" for j in range(k))
    if task == "generatrice":
        setup.add(paragraph("familles.setup.arbitrary", n=plain(n)), math(rf"w = {_vector(literals)}"))
    setup.add(math(rf"{left} = {_vector(right) if not homogeneous else _zero_vector(n)}"))
    setup.add(paragraph("familles.setup.equations", n=plain(n), k=plain(k), count=plain(k)), System(trace, system, unknowns).block())

    # ----- Phase 2: solving, then reading the result -----
    phase = trace.phase("resolution", "familles.phase.resolution")
    solving = trace.step("familles.solve", phase)
    solving.title = text("familles.step.solve")
    solving.concept("pivot-de-gauss", "systeme-lineaire")
    solving.add(paragraph("familles.solve.intro"))
    found = explain_system(trace, system, parent=solving, unknowns=unknowns, collapsed=True, show=False)
    rank = found["rank"]
    principal = list(found["principal"])
    secondary = _secondary(found, k)

    reading = trace.step("familles.reading", phase)
    reading.title = text("familles.step.reading")
    reading.concept("rang", "inconnue-principale", "inconnue-secondaire")
    rank_id = reading.value(Integer(rank), "result", derivation=rf"\mathrm{{rg}} = {rank}", concepts=("rang",))
    names = _names
    reading.add(paragraph("familles.reading.rank", r=val(rank_id), principal=names(principal)) if principal else paragraph("familles.reading.rank_zero", r=val(rank_id)))
    reading.add(paragraph("familles.reading.secondary", secondary=names(secondary), count=plain(len(secondary))) if secondary else paragraph("familles.reading.no_secondary"))
    impossible = _impossible_rows(found, n) if found["nature"] == "none" else []
    if task == "generatrice":
        reading.add(paragraph("familles.reading.sometimes", cond=tex(impossible[0])) if impossible else paragraph("familles.reading.always", n=plain(n)))
    elif task == "combinaison":
        reading.add(paragraph(f"familles.reading.{found['nature']}", **({"cond": tex(impossible[0])} if impossible else {})))
    else:
        reading.add(paragraph("familles.reading.zero_only" if not secondary else "familles.reading.more"))

    # ----- Phase 3: interpretation -----
    phase = trace.phase("conclusion", "familles.phase.conclusion")
    question_steps: dict[str, str] = {"rank": reading.id, "nature": reading.id}
    conclusion: list[dict] = []

    if task in ("libre", "base", "rang"):
        if not secondary:
            step = trace.step("familles.libre", phase)
            step.title = text("familles.step.libre")
            step.concept("famille-libre")
            zeros = ",\\ ".join(rf"{_lam(j)} = 0" for j in range(k))
            step.add(paragraph("familles.libre.zero"), math(zeros), paragraph("familles.libre.conclude"))
        elif task == "rang":
            step = trace.step("familles.liee", phase)
            step.title = text("familles.step.liee")
            step.concept("famille-liee", "combinaison-lineaire")
            step.add(paragraph("familles.rank.liee"))
            for s in secondary:
                coefficients, _ = _dependency(found, k, s, scaled=False)
                combo = [-coefficients[j] if j != s else Integer(0) for j in range(k)]
                step.add(math(rf"{_u(s)} = {_combination(combo, [_u(j) for j in range(k)])}"))
            summary["relation"] = [srepr(c) for c in _dependency(found, k, secondary[0], scaled=False)[0]]
        else:
            step = _relation_step(trace, phase, found, k, columns, secondary, summary)
        question_steps["conclusion"] = step.id

        if task == "base":
            base = trace.step("familles.base", phase)
            base.title = text("familles.step.base")
            base.concept("base", "famille-libre", "dimension")
            base.add(paragraph("familles.base.yes" if facts["libre"] else "familles.base.no", n=plain(n)))
            question_steps["conclusion"] = base.id
        if task == "rang":
            extract = trace.step("familles.rank", phase)
            extract.title = text("familles.step.rank")
            extract.concept("rang", "dimension", "sous-espace-engendre", "famille-libre")
            extract.add(
                paragraph("familles.rank.extract", r=plain(rank)),
                math(rf"\mathrm{{rg}}{_family(list(range(k)))} = \dim \mathrm{{Vect}}{_family(list(range(k)))} = {rank}"),
            )
            if principal:
                extract.add(paragraph("familles.rank.family", family=tex(_family(principal))))
            question_steps["conclusion"] = extract.id
        if task == "libre":
            conclusion = [result("familles.conclusion.libre" if facts["libre"] else "familles.conclusion.liee"), callout("remark", "familles.remark.libre", r=plain(rank), k=plain(k))]
        elif task == "base":
            conclusion = [result("familles.conclusion.base" if facts["base"] else "familles.conclusion.not_base", tone="result" if facts["base"] else "rejected"), callout("remark", "familles.remark.base", n=plain(n))]
        else:
            conclusion = [result("familles.conclusion.rang", r=plain(rank), k=plain(k), n=plain(n)), callout("remark", "familles.remark.rang", m=plain(min(n, k)))]

    elif task == "generatrice":
        step = trace.step("familles.generatrice", phase)
        step.title = text("familles.step.generatrice")
        step.concept("famille-generatrice", "combinaison-lineaire")
        if rank == n:
            coefficients = _solution_with(found, k, {})
            lines = []
            for j in principal:
                value = step.value(coefficients[j], "result", derivation=rf"{_lam(j)} = {to_latex(coefficients[j])}")
                lines.append(rf"{_lam(j)} &= {trace.ref(value)}")
            step.add(paragraph("familles.generatrice.yes", n=plain(n), space=_space(n)), math(r"\begin{aligned} " + r" \\ ".join(lines) + r" \end{aligned}"))
            if secondary:
                step.add(paragraph("familles.generatrice.free", secondary=names(secondary)))
            conclusion = [result("familles.conclusion.generatrice", space=_space(n)), callout("remark", "familles.remark.generatrice", n=plain(n), r=plain(rank))]
        else:
            condition = impossible[0]
            symbol = next(s for s in sorted(condition.free_symbols, key=lambda s: s.name) if condition.coeff(s) != 0)
            witness = [Integer(1) if literal == symbol else Integer(0) for literal in _literals(n)]
            value = condition.subs({literal: w for literal, w in zip(_literals(n), witness, strict=True)})
            step.add(
                paragraph("familles.generatrice.no", cond=tex(condition), space=_space(n)),
                paragraph("familles.generatrice.witness", w=tex(_vector(witness))),
                math(rf"0 = {to_latex(condition)} \;\longrightarrow\; 0 = {to_latex(value)}"),
                paragraph("familles.generatrice.absurd"),
            )
            conclusion = [result("familles.conclusion.not_generatrice", tone="rejected", w=tex(_vector(witness))), callout("remark", "familles.remark.generatrice", n=plain(n), r=plain(rank))]
        question_steps["conclusion"] = step.id

    else:  # combinaison
        w = target or []
        step = trace.step("familles.combination", phase)
        step.title = text("familles.step.combination")
        step.concept("combinaison-lineaire", "sous-espace-engendre")
        if found["nature"] == "none":
            step.add(paragraph("familles.combination.no", cond=tex(impossible[0])))
            conclusion = [result("familles.conclusion.not_combination", tone="rejected", w=tex(_vector(w))), callout("remark", "familles.remark.combination")]
        else:
            coefficients = _solution_with(found, k, {})
            summary["coefficients"] = [srepr(c) for c in coefficients]
            combo = _combination(coefficients, [_u(j) for j in range(k)])
            step.add(paragraph("familles.combination.yes_free", secondary=names(secondary)) if secondary else paragraph("familles.combination.yes_unique"))
            step.add(math(rf"w = {combo}"))
            lines = []
            for i in range(n):
                terms = " + ".join(rf"{par(coefficients[j])} \times {par(columns[j][i])}" for j in range(k) if coefficients[j] != 0) or "0"
                lines.append(rf"{terms} &= {to_latex(w[i])}")
            step.add(paragraph("familles.combination.check"), math(r"\begin{aligned} " + r" \\ ".join(lines) + r" \end{aligned}"))
            if secondary:
                step.add(callout("alternative", "familles.combination.other"))
            conclusion = [result("familles.conclusion.combination", w=tex(_vector(w)), combo=tex(combo)), callout("remark", "familles.remark.combination")]
        question_steps["conclusion"] = step.id
        question_steps["coefficients"] = step.id

    trace.conclusion = conclusion
    trace.summary = summary
    trace.questions = _questions(task, question_steps, summary, found, k)
    return trace.to_dict()


def _relation_step(trace: Trace, phase: str, found: dict, k: int, columns: list[list[Expr]], secondary: list[int], summary: dict) -> Step:
    """A non-trivial zero combination and one vector written with the others (the family is liee)."""
    s = secondary[0]
    coefficients, t = _dependency(found, k, s, scaled=True)
    step = trace.step("familles.relation", phase)
    step.title = text("familles.step.relation")
    step.concept("famille-liee", "combinaison-lineaire", "inconnue-secondaire")
    step.add(paragraph("familles.relation.choose", s=tex(_lam(s)), t=plain(t)) if len(secondary) > 1 else paragraph("familles.relation.choose_alone", s=tex(_lam(s)), t=plain(t)))
    parts = []
    for j in range(k):
        if j in secondary:
            value = step.value(coefficients[j], "choice", derivation=rf"{_lam(j)} = {to_latex(coefficients[j])}")
        else:
            expression = found["expressions"][j]
            shown = to_latex(expression)
            value = step.value(coefficients[j], "result", derivation=rf"{_lam(j)} = {shown}" + ("" if shown == to_latex(coefficients[j]) else rf" = {to_latex(coefficients[j])}"))
        parts.append(rf"{_lam(j)} = {trace.ref(value)}")
    step.add(math(r",\quad ".join(parts)))
    if t != 1:
        step.add(paragraph("familles.relation.scaled"))
    labels = [_u(j) for j in range(k)]
    step.add(paragraph("familles.relation.write"), math(rf"{_combination(coefficients, labels)} = 0"))
    step.add(paragraph("familles.relation.check"), math(rf"{_combination(coefficients, [_vector(c) for c in columns], sep=r"\,")} = {_zero_vector(len(columns[0]))}"))
    isolated = [-coefficients[j] / t if j != s else Integer(0) for j in range(k)]
    step.add(paragraph("familles.relation.isolate", u=tex(_u(s))), math(rf"{_u(s)} = {_combination(isolated, labels)}"))
    summary["relation"] = [srepr(c) for c in coefficients]
    return step


# ---------------------------------------------------------------------------
# Checkpoints
# ---------------------------------------------------------------------------

_CHOICES = {
    "libre": ("libre", "liee"),
    "generatrice": ("generatrice", "not_generatrice"),
    "base": ("base", "not_base"),
    "combinaison": ("yes", "no"),
}
_NATURE = {
    "homogeneous": ("zero", "infinite"),
    "generatrice": ("always", "sometimes"),
    "combinaison": ("unique", "infinite", "none"),
}


def _nature_group(task: str) -> str:
    return task if task in ("generatrice", "combinaison") else "homogeneous"


def _conclusion_question(task: str, step_id: str, summary: dict) -> dict:
    return {
        "id": "conclusion", "kind": "familles.conclusion", "stepId": step_id, "answerType": "choice", "prompt": text(f"familles.q.conclusion.{task}"),
        "options": [{"id": option, "key": f"familles.opt.{option}"} for option in _CHOICES[task]], "decomposes": False,
    }


def _questions(task: str, steps: dict[str, str], summary: dict, found: dict, k: int) -> list[dict]:
    group = _nature_group(task)
    questions = [
        {"id": "rank", "kind": "familles.rank", "stepId": steps["rank"], "answerType": "number", "prompt": text("familles.q.rank"), "decomposes": False},
        {
            "id": "nature", "kind": "familles.nature", "stepId": steps["nature"], "answerType": "choice", "prompt": text(f"familles.q.nature.{group}"),
            "options": [{"id": option, "key": f"familles.opt.{group}.{option}"} for option in _NATURE[group]], "decomposes": False,
        },
    ]
    if task in _CHOICES:
        questions.append(_conclusion_question(task, steps["conclusion"], summary))
    if task == "combinaison" and summary["combination"]:
        questions.append({
            "id": "coefficients", "kind": "familles.coefficients", "stepId": steps["coefficients"], "answerType": "expressions", "prompt": text("familles.q.coefficients"),
            "options": [{"id": str(j), "latex": _lam(j)} for j in range(k)], "decomposes": False,
        })
    return questions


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


def _reference_nature(task: str, rows: list[list[Expr]], target: list[Expr] | None, facts: dict) -> str:
    if task == "generatrice":
        return "always" if facts["generatrice"] else "sometimes"
    if task == "combinaison":
        if not _combines(rows, target or []):
            return "none"
        return "unique" if facts["libre"] else "infinite"
    return "zero" if facts["libre"] else "infinite"


def _reference_conclusion(task: str, rows: list[list[Expr]], target: list[Expr] | None, facts: dict) -> str:
    if task == "libre":
        return "libre" if facts["libre"] else "liee"
    if task == "generatrice":
        return "generatrice" if facts["generatrice"] else "not_generatrice"
    if task == "base":
        return "base" if facts["base"] else "not_base"
    return "yes" if _combines(rows, target or []) else "no"


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, `valid-alternative` (another valid set of coefficients) or `incorrect`."""
    rows, task, target = _read(context)
    facts = _facts(rows)
    n, k, rank = facts["n"], facts["k"], facts["rank"]
    columns = _columns(rows)

    if kind == "familles.rank":
        given = parse_expression(str(answer.get("value", "")), names={}, field="value")
        if given.is_number and expand(given - rank) == 0:
            return _verdict("correct")
        if given.is_number and given == k:
            return _incorrect("familles.check.rank_is_count", ["value"], k=str(k))
        if given.is_number and (given > min(n, k) or given < 0):
            return _incorrect("familles.check.rank_too_big", ["value"], m=str(min(n, k)))
        return _incorrect("familles.check.rank", ["value"])

    if kind == "familles.nature":
        group = _nature_group(task)
        choice = str(answer.get("choice", ""))
        if choice not in _NATURE[group]:
            raise InvalidInput("familles.check.no_choice", field="choice")
        expected = _reference_nature(task, rows, target, facts)
        if choice == expected:
            return _verdict("correct")
        return _incorrect(f"familles.check.nature.{group}.{choice}_{expected}", [choice])

    if kind == "familles.conclusion":
        if task not in _CHOICES:
            raise InvalidInput("familles.check.unknown", field="kind")
        choice = str(answer.get("choice", ""))
        if choice not in _CHOICES[task]:
            raise InvalidInput("familles.check.no_choice", field="choice")
        expected = _reference_conclusion(task, rows, target, facts)
        if choice == expected:
            return _verdict("correct")
        if choice == "libre":
            if k > n:
                note = "familles.check.libre_more"
            elif not any(all(c == 0 for c in column) for column in columns) and k >= 2:
                note = "familles.check.libre_no_zero"
            else:
                note = "familles.check.libre_wrong"
        elif choice == "generatrice":
            note = "familles.check.generatrice_fewer" if k < n else "familles.check.generatrice_wrong"
        elif choice == "base":
            note = "familles.check.base_count" if k != n else "familles.check.base_liee"
        elif choice == "not_base":
            note = "familles.check.not_base_wrong"
        else:
            note = f"familles.check.{choice}_wrong"
        return _incorrect(note, [choice], n=str(n), k=str(k))

    if kind == "familles.coefficients":
        if task != "combinaison" or target is None or not _combines(rows, target):
            raise InvalidInput("familles.check.not_applicable", field="kind")
        typed = answer.get("values", {}) or {}
        coefficients: list[Expr] = []
        for j in range(k):
            try:
                value = parse_expression(str(typed.get(str(j), "")), names={}, field=f"values.{j}")
            except InvalidInput:
                return _incorrect("familles.check.coefficients_missing", [str(j)])
            if not value.is_number:
                return _incorrect("familles.check.coefficients_missing", [str(j)])
            coefficients.append(value)
        everyone = [str(j) for j in range(k)]
        for i in range(n):
            if expand(sum((coefficients[j] * columns[j][i] for j in range(k)), Integer(0)) - target[i]) != 0:
                negated = all(expand(sum((coefficients[j] * columns[j][r] for j in range(k)), Integer(0)) + target[r]) == 0 for r in range(n))
                if negated:
                    return _incorrect("familles.check.coefficients_sign", everyone)
                return _incorrect("familles.check.coefficients", everyone, row=str(i + 1))
        reference = _reference_coefficients(rows, target)
        if all(expand(coefficients[j] - reference[j]) == 0 for j in range(k)):
            return _verdict("correct")
        return _verdict("valid-alternative", "familles.check.coefficients_alternative")

    raise InvalidInput("familles.check.unknown", field="kind")


def _reference_coefficients(rows: list[list[Expr]], target: list[Expr]) -> list[Expr]:
    """The coefficients the explanation gives: secondary unknowns at 0, as the elimination reads them."""
    trace = Trace(PAGE, {})
    host = trace.step("familles.solve", trace.phase("resolution", "familles.phase.resolution"))
    k = len(rows[0])
    found = explain_system(trace, [list(row) + [target[i]] for i, row in enumerate(rows)], parent=host, unknowns=_unknowns(k), collapsed=True)
    return _solution_with(found, k, {})


# ---------------------------------------------------------------------------
# Practice: new exercises
# ---------------------------------------------------------------------------

def _combo(rng: random.Random, vectors: list[list[int]], low: int = -2, high: int = 2) -> list[int]:
    """A random non-trivial integer combination of the vectors."""
    while True:
        coefficients = [rng.randint(low, high) for _ in vectors]
        if sum(1 for c in coefficients if c) >= 2 or (len(vectors) == 1 and any(coefficients)):
            return [sum(c * v[i] for c, v in zip(coefficients, vectors, strict=True)) for i in range(len(vectors[0]))]


def _family_of_rank(rng: random.Random, n: int, k: int, r: int, bound: int) -> list[list[int]] | None:
    """k vectors of R^n whose family has rank r, built from r independent ones."""
    base = [[rng.randint(-3, 3) for _ in range(n)] for _ in range(r)]
    if Matrix(base).rank() != r:
        return None
    vectors = [list(v) for v in base]
    while len(vectors) < k:
        vectors.append(_combo(rng, base) if r >= 2 else [rng.choice([-2, 2, 3]) * c for c in base[0]])
    rng.shuffle(vectors)
    if any(abs(c) > bound or all(c == 0 for c in v) for v in vectors for c in v):
        return None
    return vectors


def _exercise(vectors: list[list[int]], task: str, target: list[int] | None = None) -> dict:
    n = len(vectors[0])
    out: dict = {"vectors": [[str(v[i]) for v in vectors] for i in range(n)], "task": task}
    if target is not None:
        out["target"] = [str(c) for c in target]
    return out


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """An exercise to finish by hand with small integers (deterministic from the seed).

    Level 1: two or three vectors of R^2 or R^3, libre or liee. Level 2: three vectors of R^3, libre / base / combinaison.
    Level 3: four vectors of R^3 or R^4: rang / generatrice / combinaison.
    """
    rng = random.Random(seed)
    while True:
        if level <= 1:
            n, k = rng.choice([(2, 2), (2, 3), (3, 2), (3, 3)])
            vectors = _family_of_rank(rng, n, k, rng.choice([min(n, k), max(1, min(n, k) - 1)]), 5)
            task, target = "libre", None
        elif level == 2:
            n, k = 3, 3
            vectors = _family_of_rank(rng, n, k, rng.choice([3, 3, 2]), 6)
            task = rng.choice(["libre", "base", "combinaison"])
            target = None
        else:
            n, k = rng.choice([(3, 4), (4, 4), (3, 4), (4, 3)])
            vectors = _family_of_rank(rng, n, k, rng.randint(2, min(n, k)), 6)
            task = rng.choice(["rang", "generatrice", "combinaison"])
            target = None
        if vectors is None:
            continue
        if task == "combinaison":
            if rng.random() < 0.7:
                target = _combo(rng, vectors, -2, 3)
            else:
                target = [rng.randint(-4, 4) for _ in range(n)]
            if all(c == 0 for c in target) or any(abs(c) > 12 for c in target):
                continue
        return _exercise(vectors, task, target)
