"""Derivation (SPEC §11.3, §12.2): the derivative by the rules of the course, rewritten and
factorised; the nombre dérivé from the definition for simple functions; the tangent at a point.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import Abs, Expr, Poly, S, Symbol, diff, expand, fraction, oo, srepr, together, zoo

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods import derivation
from ...methods.etude import APPROX, shown, value_of, window
from ...methods.fonctions import Interval, Unsupported, X, conditions, domain, number, parse_function, sample_curve, tidy
from ...parsing import parse_expression
from ...printing import to_latex
from ...trace.figures import plot
from ...trace.model import Step, Trace, callout, math, paragraph, result, tex, text, val

PAGE = "derivation"
_A = Symbol("a", real=True)
_H = Symbol("h", real=True)


@dataclass
class Study:
    f: Expr
    at: Expr | None
    definition: bool
    derivative: Expr


def _parse(input: dict) -> Study:
    f = parse_function(str(input.get("f", "")), field="f")
    if not f.has(X):
        raise InvalidInput("fn.error.constant", field="f")
    raw = str(input.get("a", "") or "").strip()
    at = parse_expression(raw, field="a", names={}) if raw else None
    if at is not None and (at.has(zoo, S.NaN, oo) or at.is_extended_real is False):
        raise InvalidInput("dr.error.point", field="a")
    return Study(f, at, bool(input.get("definition")), diff(f, X))


# ---------- the mathematics ----------


def _real_at(g: Expr, at: Expr) -> Expr | None:
    """`g(at)`, or None where the function does not exist there."""
    try:
        if not all(c.holds(at, X) for c in conditions(g, X)):
            return None
        value = g.subs(X, at)
    except Unsupported:
        return None
    if value.has(zoo, S.NaN, oo, -oo) or value.is_extended_real is False or value.evalf().is_real is False:
        return None
    return tidy(value)


def _at_point(study: Study) -> tuple[Expr | None, Expr | None]:
    """`f(a)` and `f'(a)`, each None where it does not exist."""
    value = _real_at(study.f, study.at)
    if value is None:
        return None, None
    # An absolute value has no derivative where its argument vanishes.
    corner = any(part.args[0].subs(X, study.at).equals(0) for part in study.f.atoms(Abs))
    slope = None if corner else _real_at(study.derivative, study.at)
    return value, slope


def _definition_kind(f: Expr) -> str | None:
    if f.is_polynomial(X):
        return "polynomial" if 1 <= Poly(f, X).degree() <= 3 else None
    top, bottom = fraction(together(f))
    if top.has(X) or not bottom.is_polynomial(X):
        return None
    poly = Poly(bottom, X)
    return "inverse" if poly.degree() == 1 and poly.LC() == 1 else None


def _structure_answers(f: Expr) -> tuple[str, set[str]] | None:
    """The expected shape of `f` and every name accepted for it."""
    node = derivation.structure(f, X)
    if derivation._immediate(f, X):
        return "table", {"table"}
    if node.kind == "scaled":
        return _structure_answers(node.parts[1])
    if node.kind in ("sum", "product", "quotient"):
        return node.kind, {node.kind}
    if node.kind == "inverse":
        return "quotient", {"quotient", "composed"}
    if node.kind in derivation.COMPOSED:
        return "composed", {"composed"}
    return None


def _inner(f: Expr) -> list[tuple[str, Expr]]:
    """The pieces the rule names, with their derivatives to ask for."""
    node = derivation.structure(f, X)
    if node.kind == "scaled" and not derivation._immediate(f, X):
        return _inner(node.parts[1])
    if derivation._immediate(f, X):
        return []
    if node.kind in ("product", "quotient"):
        return [("u", node.parts[0]), ("v", node.parts[1])]
    if node.kind in derivation.COMPOSED:
        return [("u", node.parts[0])]
    return []


# ---------- writing ----------


def _explain_definition(step: Step, study: Study, kind: str) -> None:
    step.concept("nombre-derive", "limite")
    at = study.at if study.at is not None else _A
    where = to_latex(at)
    step.add(paragraph("dr.definition.intro"), math(rf"f'({where}) = \lim_{{h \to 0}} \dfrac{{f({where} + h) - f({where})}}{{h}}"))
    quotient = rf"\dfrac{{f({where} + h) - f({where})}}{{h}}"
    if kind == "polynomial":
        ahead = expand(study.f.subs(X, at + _H))
        here = expand(study.f.subs(X, at))
        difference = expand(ahead - here)
        simplified = expand(difference / _H)
        step.add(paragraph("dr.definition.expand"))
        step.add(math(rf"f({where} + h) = {to_latex(ahead)} \qquad f({where}) = {to_latex(here)}"))
        step.add(paragraph("dr.definition.cancel"))
        step.add(math(rf"{quotient} = \dfrac{{{to_latex(difference)}}}{{h}} = {to_latex(simplified)}"))
        limit_ = expand(simplified.subs(_H, 0))
    else:
        top, bottom = fraction(together(study.f))
        below = bottom.subs(X, at)
        ahead = bottom.subs(X, at + _H)
        step.add(paragraph("dr.definition.denominator"))
        step.add(math(rf"f({where} + h) - f({where}) = \dfrac{{{to_latex(top)}}}{{{to_latex(ahead)}}} - \dfrac{{{to_latex(top)}}}{{{to_latex(below)}}} = \dfrac{{{to_latex(-top)}\,h}}{{\left({to_latex(below)}\right)\left({to_latex(ahead)}\right)}}"))
        step.add(paragraph("dr.definition.simplify"))
        step.add(math(rf"{quotient} = \dfrac{{{to_latex(-top)}}}{{\left({to_latex(below)}\right)\left({to_latex(ahead)}\right)}}"))
        limit_ = -top / below**2
    value = step.value(limit_, "derived_number", derivation=rf"\lim_{{h \to 0}} {quotient} = {to_latex(limit_)}")
    step.add(paragraph("dr.definition.limit"), math(rf"f'({where}) = {step.trace.ref(value)}", [value]))
    if study.at is None:
        step.add(paragraph("dr.definition.every", value=tex(f"f'(x) = {to_latex(limit_.subs(_A, X))}")))


def _figure(study: Study, at_value: Expr, slope: Expr, point_value: str) -> dict:
    try:
        on = domain(study.f, X)
    except Unsupported:
        on = [Interval(-oo, oo)]
    view = window(study.f, on, [study.at], [at_value])
    a = number(study.at)
    lines = [{"a": -number(slope), "b": 1, "c": number(at_value) - number(slope) * a, "role": "tangent"}]
    points = [{"x": a, "y": number(at_value), "role": "point", "label": "A", "value": point_value}]
    curves = [{"branches": sample_curve(study.f, on, view), "role": "main", "latex": "y = f(x)"}]
    return plot("dr.figure", view, "x", "y", curves=curves, lines=lines, points=points)


# ---------- the explanation ----------


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    study = _parse(input)
    trace = Trace(PAGE, input, options.get("locale", "fr"))
    trace.intro = [paragraph("dr.intro"), math(rf"f(x) = {to_latex(study.f)}")]
    if study.at is not None:
        trace.intro.append(math(rf"a = {to_latex(study.at)}"))

    derivative_phase = trace.phase("derivative", "dr.phase.derivative")
    step = trace.step("dr.derivative", derivative_phase)
    step.title = text("dr.step.derivative")
    step.concept("derivee")
    value = derivation.explain(step, study.f, X, "f")

    shape = _structure_answers(study.f)
    if shape:
        trace.questions.append({
            "id": "structure", "kind": "dr.structure", "stepId": step.id, "answerType": "choice", "decomposes": False, "prompt": text("dr.q.structure"),
            "options": [{"id": kind, "key": f"dr.choice.{kind}"} for kind in ("table", "sum", "product", "quotient", "composed")],
        })
    pieces = _inner(study.f)
    if pieces:
        trace.questions.append({
            "id": "pieces", "kind": "dr.pieces", "stepId": step.id, "answerType": "expressions", "decomposes": False,
            "prompt": text("dr.q.pieces.two" if len(pieces) > 1 else "dr.q.pieces.one", u=tex(pieces[0][1]), v=tex(pieces[-1][1])),
            "options": [{"id": letter, "latex": f"{letter}'(x)"} for letter, _ in pieces],
        })

    final = study.derivative
    later = derivation.forms(study.derivative, X)
    if later:
        rewrite = trace.step("dr.rewrite", derivative_phase)
        rewrite.title = text("dr.step.rewrite")
        chain = " = ".join(to_latex(form) for form in later)
        rewrite.add(paragraph("dr.rewrite"), math(rf"f'(x) = {chain}"))
        final = later[-1]
        value = rewrite.value(final, "derivative", derivation=rf"f'(x) = {to_latex(final)}")
    trace.questions.append({"id": "derivative", "kind": "dr.derivative", "stepId": step.id, "answerType": "expression", "decomposes": False, "prompt": text("dr.q.derivative")})
    trace.conclusion = [result("dr.conclusion.derivative", value=val(value))]

    if study.definition:
        phase = trace.phase("definition", "dr.phase.definition")
        defined = trace.step("dr.definition", phase)
        defined.title = text("dr.step.definition")
        kind = _definition_kind(study.f)
        if kind is None:
            defined.add(callout("remark", "dr.definition.not_detailed"))
        elif study.at is not None and _at_point(study)[1] is None:
            defined.add(callout("remark", "dr.definition.not_at", at=tex(f"a = {to_latex(study.at)}")))
        else:
            _explain_definition(defined, study, kind)

    summary = {"status": "ok", "derivative": srepr(study.derivative), "tangent": None}
    if study.at is not None:
        summary.update(_explain_tangent(trace, study))
    trace.summary = summary
    return trace.to_dict()


def _explain_tangent(trace: Trace, study: Study) -> dict:
    phase = trace.phase("tangent", "dr.phase.tangent")
    step = trace.step("dr.tangent", phase)
    step.title = text("dr.step.tangent")
    step.concept("tangente")
    where = to_latex(study.at)
    at_value, slope = _at_point(study)
    if at_value is None or slope is None:
        reason = "value" if at_value is None else "slope"
        step.add(result(f"dr.tangent.none.{reason}", tone="rejected", at=tex(f"a = {where}")))
        trace.conclusion.append(result(f"dr.tangent.none.{reason}", tone="rejected", at=tex(f"a = {where}")))
        return {"status": f"no_{reason}"}
    image = value_of(step, at_value, "dr_image", f"f({where})")
    rate = value_of(step, slope, "derived_number", f"f'({where})")
    step.add(paragraph("dr.tangent.intro"), math(r"y = f'(a)(x - a) + f(a)"))
    for value_id, head, value in ((image, f"f({where})", at_value), (rate, f"f'({where})", slope)):
        step.add(math(rf"{head} {APPROX if shown(value)[1] else '='} {trace.ref(value_id)}", [value_id]))
    reduced = slope * X + expand(at_value - slope * study.at)
    gap = X - study.at
    step.add(math(rf"y = {to_latex(slope)}\left({to_latex(gap)}\right) + {to_latex(at_value)}" if gap != X else rf"y = {to_latex(slope)}\,x + {to_latex(at_value)}"))
    equation = step.value(reduced, "dr_tangent", derivation=rf"y = f'({where})(x - {where}) + f({where})", concepts=("tangente",))
    step.add(paragraph("dr.tangent.reduced"), math(rf"y = {trace.ref(equation)}", [equation]))
    if slope == 0:
        step.add(paragraph("dr.tangent.horizontal"))
    step.add(paragraph("dr.drawing"), _figure(study, at_value, slope, image))
    trace.conclusion.append(result("dr.conclusion.tangent", at=tex(f"a = {where}"), value=val(equation)))
    trace.questions.append({"id": "tangent", "kind": "dr.tangent", "stepId": step.id, "answerType": "expression", "decomposes": False, "prompt": text("dr.q.tangent", at=tex(f"a = {where}"))})
    return {"status": "ok", "tangent": srepr(reduced)}


# ---------- practice ----------


def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    if wrong:
        out["wrong"] = wrong
    return out


def _typed(raw: object, field: str) -> Expr:
    return parse_expression(str(raw), names={"x": X}, field=field)


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    study = _parse(context)
    if kind == "dr.structure":
        expected = _structure_answers(study.f)
        if answer.get("choice") in expected[1]:
            return _verdict("correct")
        return _verdict("incorrect", "dr.check.structure")
    if kind == "dr.pieces":
        values = answer.get("values", {}) or {}
        wrong = [letter for letter, part in _inner(study.f) if not derivation.same(_typed(values.get(letter, ""), f"values.{letter}"), diff(part, X), X)]
        return _verdict("incorrect", "dr.check.pieces", wrong) if wrong else _verdict("correct")
    if kind == "dr.derivative":
        given = _typed(answer.get("value", ""), "value")
        return _verdict("correct") if derivation.same(given, study.derivative, X) else _verdict("incorrect", "dr.check.derivative")
    if kind == "dr.tangent":
        raw = str(answer.get("value", "")).strip()
        if raw.replace(" ", "").startswith("y="):
            raw = raw.split("=", 1)[1]
        at_value, slope = _at_point(study)
        given = _typed(raw, "value")
        if derivation.same(given, slope * (X - study.at) + at_value, X):
            return _verdict("correct")
        return _verdict("incorrect", "dr.check.tangent")
    raise ValueError(f"unknown question kind: {kind}")


# ---------- new exercises ----------


def _written(expr: Expr) -> str:
    return str(expr).replace("**", "^").replace("log", "ln")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: a polynomial; 2: a product or a quotient; 3: a composed function."""
    rng = random.Random(f"{PAGE}-{level}-{seed}")
    x = Symbol("x")
    nonzero = lambda limit_: rng.choice([n for n in range(-limit_, limit_ + 1) if n])
    at = rng.randint(-2, 3)
    if level == 1:
        f = _written(expand(nonzero(3) * x ** rng.choice([2, 3]) + nonzero(5) * x + rng.randint(-6, 6)))
    elif level == 2:
        first = f"({_written(x**2 + nonzero(4))})"
        if rng.random() < 0.5:
            f = f"{first}*({_written(nonzero(4) * x + nonzero(5))})"
        else:
            pole = nonzero(4)
            f = f"({_written(nonzero(4) * x + nonzero(5))})/({_written(x - pole)})"
            if at == pole:
                at = pole + 1
    else:
        shape = rng.choice(["exp", "ln", "sqrt", "power"])
        inner = _written(x**2 + rng.randint(1, 4))
        if shape == "power":
            f = f"({_written(nonzero(3) * x + nonzero(4))})^{rng.randint(3, 5)}"
        elif shape == "exp":
            f = f"exp({_written(nonzero(3) * x + nonzero(3))})"
        else:
            f = f"{'ln' if shape == 'ln' else 'sqrt'}({inner})"
    return {"f": f, "a": str(at), "definition": False}
