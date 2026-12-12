"""Modelling a word problem as a linear programme with two variables (SPEC §11.6, §12.6).

The input is a small data table: two products, what each unit earns or costs, and one to four
resources or needs. The explanation builds the programme in three steps (decision variables,
objective, constraints) and assembles it; it is not solved here. The names typed by the
student are echoed unchanged.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import Expr, Integer, Rational, Symbol, srepr

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...parsing import DECISION_NAMES, RELATION_LATEX, parse_expression, parse_number
from ...printing import to_latex
from ...trace.figures import cell, table, words
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, val
from ...trace.model import text as sentence
from .programmation_lineaire import Problem, _statement

PAGE = "modelisation"
MAX_RESOURCES = 4
MAX_TEXT = 60
VARIABLES = (Symbol("x1", real=True), Symbol("x2", real=True))


@dataclass
class Resource:
    name: str
    use: tuple[Rational, Rational]
    sign: str  # "<=" (available) | ">=" (required)
    amount: Rational

    @property
    def left(self) -> Expr:
        return self.use[0] * VARIABLES[0] + self.use[1] * VARIABLES[1]


@dataclass
class Model:
    sense: str
    margin: bool
    period: str
    products: list[tuple[str, str]]  # (name, what one unit counts)
    gain: tuple[Rational, Rational]  # gain, cost or margin per unit
    price: tuple[Rational, Rational] | None
    material: tuple[Rational, Rational] | None
    other: tuple[Rational, Rational] | None
    resources: list[Resource]

    @property
    def objective(self) -> Expr:
        return self.gain[0] * VARIABLES[0] + self.gain[1] * VARIABLES[1]

    @property
    def amount_kind(self) -> str:
        """What the figure per unit is: gain | cost | margin."""
        if self.margin:
            return "margin"
        return "gain" if self.sense == "max" else "cost"


# ---------- reading the input ----------


def _words(value: object, field: str, key: str) -> str:
    out = " ".join(str(value or "").split())
    if not out:
        raise InvalidInput(key, field=field)
    if len(out) > MAX_TEXT:
        raise InvalidInput("mod.error.too_long", field=field)
    return out


def _number(value: object, field: str) -> Rational:
    source = str(value or "").strip()
    if not source:
        raise InvalidInput("mod.error.missing", field=field)
    return parse_number(source, field=field)


def _item(values: object, index: int) -> object:
    return values[index] if isinstance(values, list) and index < len(values) else ""


def _pair(input: dict, name: str, blank_is_zero: bool = False) -> tuple[Rational, Rational]:
    out = []
    for index in (0, 1):
        value = _item(input.get(name), index)
        if blank_is_zero and not str(value or "").strip():
            out.append(Integer(0))
        else:
            out.append(_number(value, f"{name}.{index}"))
    return out[0], out[1]


def _parse(input: dict) -> Model:
    sense = input.get("sense", "max")
    if sense not in ("max", "min"):
        raise InvalidInput("mod.error.sense", field="sense")
    margin = bool(input.get("margin")) and sense == "max"
    products = []
    for index in (0, 1):
        product = _item(input.get("products"), index) or {}
        products.append((
            _words(product.get("name"), f"products.{index}.name", "mod.error.name"),
            _words(product.get("unit"), f"products.{index}.unit", "mod.error.unit"),
        ))
    period = " ".join(str(input.get("period") or "").split())
    if len(period) > MAX_TEXT:
        raise InvalidInput("mod.error.too_long", field="period")

    price = material = other = None
    if margin:
        price, material, other = _pair(input, "price"), _pair(input, "material"), _pair(input, "other", blank_is_zero=True)
        gain = (price[0] - material[0] - other[0], price[1] - material[1] - other[1])
    else:
        gain = _pair(input, "gain")
    if gain == (0, 0):
        raise InvalidInput("mod.error.constant_objective", field="price.0" if margin else "gain.0")

    resources: list[Resource] = []
    for index, entry in enumerate(input.get("resources") or []):
        entry = entry or {}
        typed = [entry.get("name"), _item(entry.get("use"), 0), _item(entry.get("use"), 1), entry.get("amount")]
        if not any(str(value or "").strip() for value in typed):
            continue
        if len(resources) == MAX_RESOURCES:
            raise InvalidInput("mod.error.too_many", field=f"resources.{index}.name")
        name = _words(entry.get("name"), f"resources.{index}.name", "mod.error.resource_name")
        use = tuple(_number(_item(entry.get("use"), n), f"resources.{index}.use.{n}") for n in (0, 1))
        sign = entry.get("sign", "<=")
        if sign not in ("<=", ">="):
            raise InvalidInput("mod.error.sign", field=f"resources.{index}.sign")
        amount = _number(entry.get("amount"), f"resources.{index}.amount")
        if use == (0, 0):
            raise InvalidInput("mod.error.no_use", field=f"resources.{index}.use.0")
        resources.append(Resource(name, (use[0], use[1]), sign, amount))
    if not resources:
        raise InvalidInput("mod.error.no_resource", field="resources.0.name")
    return Model(sense, margin, period, products, gain, price, material, other, resources)


# ---------- notation ----------


def _linear_latex(parts: list[tuple[Rational, str]], symbols: tuple[Symbol, Symbol] = VARIABLES) -> str:
    """`a x_1 + b x_2`; `parts` gives each coefficient and the LaTeX that shows its size."""
    out = ""
    for (coefficient, shown), symbol in zip(parts, symbols, strict=True):
        if coefficient == 0:
            continue
        body = to_latex(symbol) if abs(coefficient) == 1 else f"{shown} {to_latex(symbol)}"
        if not out:
            out = ("-" if coefficient < 0 else "") + body
        else:
            out += (" - " if coefficient < 0 else " + ") + body
    return out or "0"


def _refs(trace: Trace, values: tuple[Rational, Rational], ids: list[str]) -> list[tuple[Rational, str]]:
    """Coefficients shown as clickable values (their size only: the sign is written by the sum)."""
    return [(value, trace.ref(value_id) if value >= 0 else to_latex(abs(value))) for value, value_id in zip(values, ids, strict=True)]


def _typed(a: Rational, b: Rational) -> str:
    """The same sum as it is typed in a field of the linear programming page."""
    out = ""
    for coefficient, name in ((a, "x1"), (b, "x2")):
        if coefficient == 0:
            continue
        size = abs(coefficient)
        body = name if size == 1 else f"{size}{name}" if size.q == 1 else f"{size.p}/{size.q}*{name}"
        if not out:
            out = ("-" if coefficient < 0 else "") + body
        else:
            out += (" - " if coefficient < 0 else " + ") + body
    return out


def _typed_constraint(resource: Resource) -> str:
    return f"{_typed(*resource.use)} {resource.sign} {resource.amount}"


def _relation(resource: Resource) -> str:
    left = _linear_latex([(c, to_latex(abs(c))) for c in resource.use])
    return f"{left} {RELATION_LATEX[resource.sign]} {to_latex(resource.amount)}"


# ---------- the explanation ----------


def _data_table(model: Model) -> dict:
    """The data as given: it opens the explanation and is the statement in practice mode."""
    head = [words("mod.table.data")]
    head += [words("mod.table.name", name=plain(name)) for name, _ in model.products]
    head += [words("mod.table.limit")]
    none = cell(r"\text{—}")
    if model.margin:
        rows = [
            [words(f"mod.table.{row}"), *[cell(to_latex(v)) for v in values], none]
            for row, values in (("price", model.price), ("material", model.material), ("other", model.other))
        ]
    else:
        rows = [[words(f"mod.table.{model.amount_kind}"), *[cell(to_latex(v)) for v in model.gain], none]]
    for resource in model.resources:
        rows.append([
            words("mod.table.name", name=plain(resource.name)),
            *[cell(to_latex(v)) for v in resource.use],
            cell(rf"{RELATION_LATEX[resource.sign]} {to_latex(resource.amount)}"),
        ])
    return table(head, rows)


def _explain_variables(step: Step, model: Model) -> None:
    step.concept("variables-de-decision")
    step.add(paragraph("mod.variables.intro"))
    for symbol, (name, unit) in zip(VARIABLES, model.products, strict=True):
        if model.period:
            step.add(paragraph("mod.variables.item_period", variable=tex(symbol), name=plain(name), unit=plain(unit), period=plain(model.period)))
        else:
            step.add(paragraph("mod.variables.item", variable=tex(symbol), name=plain(name), unit=plain(unit)))
    step.add(callout("alternative", "mod.variables.alternative"))


def _explain_objective(step: Step, model: Model) -> None:
    trace = step.trace
    kind = model.amount_kind
    step.concept("fonction-objectif")
    step.add(paragraph(f"mod.objective.intro.{kind}"))
    if model.margin:
        step.concept("marge-unitaire")
        step.add(paragraph("mod.margin.intro"))
    ids: list[str] = []
    for n, ((name, _), value) in enumerate(zip(model.products, model.gain, strict=True)):
        derivation = None
        if model.margin:
            costs = (model.price[n], model.material[n], model.other[n])
            derivation = f"{to_latex(costs[0])} - {to_latex(costs[1])}"
            if costs[2] != 0:
                derivation += f" - {to_latex(costs[2])}"
            derivation += f" = {to_latex(value)}"
        ids.append(step.value(value, f"mod_{kind}", derivation=derivation))
        if model.margin:
            step.add(paragraph("mod.margin.item", name=plain(name), computation=tex(derivation)))
        term = _linear_latex(
            [(value if i == n else Integer(0), to_latex(abs(value))) for i in (0, 1)],
        )
        step.add(paragraph(f"mod.objective.term.{kind}", name=plain(name), value=val(ids[n]), variable=tex(VARIABLES[n]), term=tex(term)))
    step.add(paragraph(f"mod.objective.sum.{model.sense}"))
    step.add(math(rf"\{model.sense}\ z = {_linear_latex(_refs(trace, model.gain, ids))}", ids))
    if any(value < 0 for value in model.gain) and model.sense == "max":
        step.add(callout("warning", "mod.objective.loss"))


def _explain_constraint(step: Step, model: Model, resource: Resource) -> None:
    trace = step.trace
    step.concept("contrainte")
    ids = [step.value(value, "mod_use") for value in resource.use]
    amount = step.value(resource.amount, "mod_amount")
    side = "le" if resource.sign == "<=" else "ge"
    step.add(paragraph(f"mod.constraint.words.{side}", name=plain(resource.name), amount=val(amount)))
    step.add(paragraph(
        "mod.constraint.use",
        name=plain(resource.name), first=plain(model.products[0][0]), second=plain(model.products[1][0]),
        a=val(ids[0]), b=val(ids[1]), x=tex(VARIABLES[0]), y=tex(VARIABLES[1]),
    ))
    step.add(paragraph(f"mod.constraint.inequality.{side}"))
    step.add(math(
        rf"{_linear_latex(_refs(trace, resource.use, ids))} {RELATION_LATEX[resource.sign]} {trace.ref(amount)}",
        [*ids, amount],
    ))


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    model = _parse(input)
    echoed = {
        "sense": model.sense,
        "margin": model.margin,
        "period": model.period,
        "products": [{"name": name, "unit": unit} for name, unit in model.products],
        **{name: [str(_item(input.get(name), n) or "") for n in (0, 1)] for name in ("gain", "price", "material", "other")},
        "resources": [{"name": r.name, "use": [str(r.use[0]), str(r.use[1])], "sign": r.sign, "amount": str(r.amount)} for r in model.resources],
    }
    trace = Trace(PAGE, echoed, options.get("locale", "fr"))
    trace.intro = [paragraph("mod.intro"), _data_table(model)]

    variables = trace.phase("variables", "mod.phase.variables")
    variables_step = trace.step("mod.variables", variables)
    variables_step.title = sentence("mod.step.variables")
    _explain_variables(variables_step, model)

    objective = trace.phase("objective", "mod.phase.objective")
    objective_step = trace.step("mod.objective", objective)
    objective_step.title = sentence(f"mod.step.objective.{model.amount_kind}")
    _explain_objective(objective_step, model)

    constraints = trace.phase("constraints", "mod.phase.constraints")
    constraints_step = trace.step("mod.constraints", constraints)
    constraints_step.title = sentence("mod.step.constraints")
    constraints_step.concept("contrainte")
    constraints_step.add(paragraph("mod.constraints.intro"))
    constraint_steps: list[str] = []
    for resource in model.resources:
        child = constraints_step.child("mod.constraint")
        child.title = sentence("mod.constraint.title", name=plain(resource.name))
        _explain_constraint(child, model, resource)
        constraint_steps.append(child.id)

    signs_step = trace.step("mod.signs", constraints)
    signs_step.title = sentence("mod.step.signs")
    signs_step.concept("contraintes-de-signe")
    signs = rf"{to_latex(VARIABLES[0])} \ge 0,\ {to_latex(VARIABLES[1])} \ge 0"
    signs_step.add(paragraph("mod.signs.intro"))
    signs_step.add(math(signs))
    signs_step.add(callout("remark", "mod.signs.integers"))

    programme = trace.phase("programme", "mod.phase.programme")
    programme_step = trace.step("mod.programme", programme)
    programme_step.title = sentence("mod.step.programme")
    programme_step.concept("programme-lineaire", "modelisation")
    programme_step.add(paragraph("mod.programme.intro"))
    typed = [(resource.left, resource.sign, resource.amount) for resource in model.resources]
    statement = _statement(Problem(model.sense, VARIABLES, model.gain[0], model.gain[1], Integer(0), "z", [], typed, True))
    programme_step.add(math(statement))
    programme_step.add(table(
        [words("mod.table.constraint"), words("mod.table.inequality")],
        [[words("mod.table.name", name=plain(r.name)), cell(_relation(r))] for r in model.resources],
    ))

    objective_text = _typed(*model.gain)
    constraint_texts = [_typed_constraint(r) for r in model.resources]
    trace.conclusion = [result(f"mod.conclusion.{model.sense}"), paragraph("mod.conclusion.typing"), paragraph("mod.conclusion.objective", text=plain(objective_text))]
    trace.conclusion += [paragraph("mod.conclusion.constraint", index=plain(n), text=plain(t)) for n, t in enumerate(constraint_texts, 1)]
    trace.summary = {
        "sense": model.sense,
        "objective": srepr(model.objective),
        "typed": {"objective": objective_text, "constraints": constraint_texts},
    }

    trace.questions.append({
        "id": "objective", "kind": "mod.objective", "stepId": objective_step.id, "answerType": "expression", "decomposes": False,
        "prompt": sentence(f"mod.q.objective.{model.amount_kind}"),
    })
    for n, resource in enumerate(model.resources):
        side = "le" if resource.sign == "<=" else "ge"
        trace.questions.append({
            "id": f"constraint-{n}", "kind": f"mod.constraint.{n}", "stepId": constraint_steps[n], "answerType": "expressions", "decomposes": False,
            "prompt": sentence(f"mod.q.constraint.{side}", name=plain(resource.name)),
            "options": [{"id": "left", "key": "mod.q.left"}, {"id": "amount", "key": "mod.q.amount"}],
        })
    x, y = (to_latex(s) for s in VARIABLES)
    trace.questions.append({
        "id": "signs", "kind": "mod.signs", "stepId": signs_step.id, "answerType": "choice", "decomposes": False, "prompt": sentence("mod.q.signs"),
        "options": [
            {"id": "negative", "latex": rf"{x} \le 0,\ {y} \le 0"},
            {"id": "positive", "latex": signs},
            {"id": "none", "key": "mod.choice.none"},
        ],
    })
    return trace.to_dict()


# ---------- practice ----------


def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None, **params: str) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = params
    if wrong:
        out["wrong"] = wrong
    return out


def _sum(source: str, field: str) -> tuple[Rational, Rational, Rational, bool] | None:
    """A typed sum as (coefficient of the first variable, of the second, constant, written with x and y).

    None when it is not a linear expression of one pair of variables.
    """
    expr = parse_expression(source, DECISION_NAMES, field=field)
    used = {s.name for s in expr.free_symbols}
    family = next((f for f in (("x1", "x2"), ("x", "y")) if used <= set(f)), None)
    if family is None:
        return None
    x, y = (Symbol(name, real=True) for name in family)
    poly = expr.as_poly(x, y)
    if poly is None or poly.total_degree() > 1 or not all(c.is_Rational for c in poly.coeffs()):
        return None
    return poly.coeff_monomial((1, 0)), poly.coeff_monomial((0, 1)), poly.coeff_monomial((0, 0)), family == ("x", "y") and bool(used)


def _check_objective(model: Model, answer: dict) -> dict:
    source = str(answer.get("value", "")).strip()
    # `z = ...` in front of the sum is welcome.
    head, equals, tail = source.partition("=")
    if equals and head.replace(" ", "") in ("z", "f", "f(x,y)", "f(x1,x2)"):
        source = tail
    found = _sum(source, "value")
    if found is None:
        return _verdict("incorrect", "mod.check.variables")
    a, b, constant, other_names = found
    if (a, b) == model.gain and constant == 0:
        return _verdict("valid-alternative", "mod.check.names") if other_names else _verdict("correct")
    if constant != 0:
        return _verdict("incorrect", "mod.check.objective.constant")
    if (b, a) == model.gain:
        return _verdict("incorrect", "mod.check.objective.swapped")
    if model.margin and (a, b) == model.price:
        return _verdict("incorrect", "mod.check.objective.price")
    return _verdict("incorrect", "mod.check.objective")


def _check_constraint(resource: Resource, answer: dict) -> dict:
    values = answer.get("values", {}) or {}
    found = _sum(str(values.get("left", "")), "values.left")
    amount = parse_number(str(values.get("amount", "")), field="values.amount")
    if found is None:
        return _verdict("incorrect", "mod.check.variables", ["left"])
    a, b, constant, other_names = found
    given = (a, b, amount - constant)
    expected = (*resource.use, resource.amount)
    pivot = next(n for n, value in enumerate(expected) if value != 0)
    factor = given[pivot] / expected[pivot]
    if factor > 0 and all(g == factor * e for g, e in zip(given, expected, strict=True)):
        if factor != 1:
            return _verdict("valid-alternative", "mod.check.constraint.multiple")
        return _verdict("valid-alternative", "mod.check.names") if other_names else _verdict("correct")
    u, v = resource.use
    lead = a / u if u != 0 else b / v
    if lead > 0 and (a, b) == (lead * u, lead * v):
        return _verdict("incorrect", "mod.check.constraint.amount", ["amount"])
    if (b, a) == resource.use:
        return _verdict("incorrect", "mod.check.constraint.swapped", ["left"])
    return _verdict("incorrect", "mod.check.constraint", ["left"] if given[2] == resource.amount else ["left", "amount"])


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    """Marks an answer: `correct`, `valid-alternative` (accepted, with a note), or `incorrect`."""
    model = _parse(context)
    if kind == "mod.objective":
        return _check_objective(model, answer)
    if kind.startswith("mod.constraint."):
        index = kind.rsplit(".", 1)[1]
        if index.isdigit() and int(index) < len(model.resources):
            return _check_constraint(model.resources[int(index)], answer)
    if kind == "mod.signs":
        choice = str(answer.get("choice", ""))
        if not choice:
            raise InvalidInput("mod.check.no_choice", field="choice")
        return _verdict("correct") if choice == "positive" else _verdict("incorrect", "mod.check.signs")
    raise InvalidInput("mod.check.unknown", field="kind")


# ---------- new exercises ----------

# Each theme lists its resources; the words (names, units, statement) are in the locale.
THEMES = {
    "menuiserie": ("wood", "hours", "varnish"),
    "jus": ("apples", "carrots", "press"),
    "savonnerie": ("oil", "time", "moulds"),
    "elevage": ("protein", "fibre", "calcium"),
}


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """A theme and integer figures. Level 1: two resources; level 2: three; level 3: needs or a margin.

    The page writes the names and the statement of the theme from the locale.
    """
    rng = random.Random(seed)
    if level >= 3:
        theme = rng.choice(("savonnerie", "elevage"))
    else:
        theme = rng.choice(("menuiserie", "jus"))
    minimise = theme == "elevage"
    count = 2 if level <= 1 else 3
    # A point that satisfies every constraint keeps the exercise solvable.
    px, py = rng.randint(3, 9), rng.randint(3, 9)
    resources = []
    seen: list[tuple[int, int]] = []
    for key in THEMES[theme][:count]:
        while True:
            a, b = rng.randint(1, 5), rng.randint(1, 5)
            if all(a * d != b * c for c, d in seen):
                break
        seen.append((a, b))
        spare = rng.randint(0, 3) if len(seen) == 3 else 0
        resources.append({"key": key, "use": [str(a), str(b)], "sign": ">=" if minimise else "<=", "amount": str(a * px + b * py + spare)})
    out: dict = {"theme": theme, "sense": "min" if minimise else "max", "margin": theme == "savonnerie", "resources": resources}
    if theme == "savonnerie":
        material = [rng.randint(1, 4), rng.randint(1, 4)]
        other = [rng.randint(1, 2), rng.randint(1, 2)]
        gain = [rng.randint(2, 8), rng.randint(2, 8)]
        out["price"] = [str(g + m + o) for g, m, o in zip(gain, material, other, strict=True)]
        out["material"] = [str(m) for m in material]
        out["other"] = [str(o) for o in other]
    else:
        out["gain"] = [str(rng.randint(2, 12)), str(rng.randint(2, 12))]
    return out
