"""Limites (SPEC §11.3, §12.2): the indeterminate form is named, then the technique of the course
is applied in its order (substitution, factorisation, conjugué, changement de variable, règle
de l'Hôpital, degrees at infinity), with one-sided limits where they differ.

The limit shown is the engine's; the technique only explains how to reach it. When no taught
technique applies, the page says the limit is computed directly.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from sympy import Expr, Poly, Rational, S, Symbol, cancel, diff, expand, factor, fraction, oo, sin, sqrt, srepr, tan, together

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods.etude import shown, window
from ...methods.fonctions import Interval, Unsupported, X, conditions, domain, limit_at, number, parse_function, sample_curve, sign_of, tidy, zeros
from ...methods.reponses import real_number, same, typed, verdict, written
from ...printing import to_latex
from ...trace.figures import plot
from ...trace.model import Step, Trace, callout, math, paragraph, result, tex, text, val

PAGE = "limites"
FORMS = ("number", "zero_zero", "inf_inf", "k_zero", "other")
TECHNIQUES = ("substitution", "factorisation", "conjugue", "variable", "hopital", "degres", "signe", "direct")


@dataclass
class Branch:
    """The study of one expression, approaching `a` from `side` (`both`, `-`, `+`)."""

    expr: Expr
    side: str
    values: dict = field(default_factory=dict)  # "-" / "+" (or "inf") -> limit, None when there is none
    form: str = "other"
    technique: str = "direct"


@dataclass
class Problem:
    at: Expr
    side: str
    pieces: bool
    branches: list[Branch]


def _point(raw: object) -> Expr:
    value = typed(raw, "a") if str(raw or "").strip() else None
    if value is None:
        raise InvalidInput("input.error.empty", field="a")
    if value in (oo, -oo):
        return value
    return real_number(raw, "a")


def _defined_on(expr: Expr, at: Expr, side: str) -> bool:
    """True when the expression exists just beside `at`."""
    if at in (oo, -oo):
        probe = Rational(10**6) if at == oo else Rational(-(10**6))
    else:
        probe = at + Rational(1 if side == "+" else -1, 10**6)
    try:
        return all(c.holds(probe, X) for c in conditions(expr, X))
    except (Unsupported, TypeError):
        return True


def _limit(expr: Expr, at: Expr, side: str) -> Expr | None:
    try:
        return limit_at(expr, at, side)
    except (Unsupported, NotImplementedError, TypeError, ValueError):
        return None


def _parse(input: dict) -> Problem:
    f = parse_function(str(input.get("f", "")), field="f")
    g_text = str(input.get("g", "") or "").strip()
    at = _point(input.get("a"))
    side = input.get("side", "both")
    if side not in ("both", "-", "+"):
        raise InvalidInput("lm.error.side", field="side")
    pieces = bool(g_text)
    if pieces and at in (oo, -oo):
        raise InvalidInput("lm.error.pieces_infinity", field="g")
    if pieces:
        g = parse_function(g_text, field="g")
        branches = [Branch(f, "-"), Branch(g, "+")]
        side = "both"
    elif at in (oo, -oo):
        branches = [Branch(f, "inf")]
        side = "both"
    else:
        branches = [Branch(f, side)]
    for branch, name in zip(branches, ("f", "g"), strict=False):
        sides = ["inf"] if branch.side == "inf" else ["-", "+"] if branch.side == "both" else [branch.side]
        kept = [s for s in sides if _defined_on(branch.expr, at, "+" if s == "inf" else s)]
        if not kept:
            raise InvalidInput("lm.error.outside", field=name)
        for s in kept:
            branch.values[s] = _limit(branch.expr, at, "+" if s == "inf" else s)
    return Problem(at, side, pieces, branches)


# ---------- the mathematics ----------


def _parts(expr: Expr) -> tuple[Expr, Expr]:
    return fraction(together(expr))


def _value_at(expr: Expr, at: Expr) -> Expr | None:
    """`expr(at)` when the expression is defined there, otherwise None."""
    try:
        if not all(c.holds(at, X) for c in conditions(expr, X)):
            return None
    except (Unsupported, TypeError):
        pass
    value = expr.subs(X, at)
    if value.has(S.NaN, S.ComplexInfinity, oo, -oo) or value.is_extended_real is False:
        return None
    return tidy(value)


def _zero(expr: Expr, at: Expr) -> bool:
    value = expr.subs(X, at)
    if value.has(S.NaN, S.ComplexInfinity, oo, -oo):
        return False
    try:
        return sign_of(value) == 0
    except Unsupported:
        return False


def _is_polynomial(expr: Expr) -> bool:
    return expr.is_polynomial(X)


def _variable_change(top: Expr, bottom: Expr, at: Expr) -> tuple[Expr, Expr, Expr, type] | None:
    """`c·sin(kx)/(m·x)` or with tan, at 0: (c, k, m, function)."""
    if at != 0:
        return None
    c, rest = top.as_independent(X, as_Add=False)
    m, variable = bottom.as_independent(X, as_Add=False)
    if variable != X or not isinstance(rest, (sin, tan)):
        return None
    k, inner = rest.args[0].as_independent(X, as_Add=False)
    return (c, k, m, type(rest)) if inner == X and k != 0 else None


def _conjugate(part: Expr) -> Expr | None:
    """The conjugate of `√u − b`, `√u + b` or `√u − √v`."""
    terms = part.as_ordered_terms()
    if len(terms) != 2 or not any(_has_root(t) for t in terms):
        return None
    conjugate = terms[0] - terms[1]
    return conjugate if _is_polynomial(expand(part * conjugate)) else None


def _has_root(expr: Expr) -> bool:
    return any(p.exp == S.Half and p.base.has(X) for p in expr.atoms(type(sqrt(X))) if hasattr(p, "exp"))


# ---------- writing ----------


def _lim(at: Expr, side: str, body: str) -> str:
    where = shown(at)[0] + ({"-": "^-", "+": "^+"}.get(side, ""))
    return rf"\lim_{{x \to {where}}} {body}"


def _quotient(top: Expr, bottom: Expr) -> str:
    return to_latex(top) if bottom == 1 else rf"\dfrac{{{to_latex(top)}}}{{{to_latex(bottom)}}}"


def _substitute(step: Step, expr: Expr, at: Expr, side: str) -> bool:
    """The last substitution of a technique: writes the value when the expression exists at `at`."""
    value = _value_at(expr, at)
    if value is None:
        return False
    value_id = step.value(value, "lm_limit", derivation=rf"{_lim(at, side, to_latex(expr))} = {shown(value)[0]}", latex=None)
    step.add(paragraph("lm.substitute", a=tex(f"x = {shown(at)[0]}")), math(rf"{_lim(at, side, to_latex(expr))} = {step.trace.ref(value_id)}", [value_id]))
    return True


def _sides_of_quotient(step: Step, branch: Branch, at: Expr, top: Expr, bottom: Expr) -> None:
    """A quotient `k/0`: the sign of the denominator on each side gives the infinite limits."""
    top_value = tidy(top.subs(X, at))
    step.add(paragraph("lm.k_zero", top=tex(shown(top_value)[0])))
    try:
        near = [z for z in zeros(bottom, X) if not same(z, at)]
        gap = min([abs(number(z) - number(at)) for z in near], default=2.0)
    except Unsupported:
        gap = 0.001
    offset = Rational(1, max(2, int(2 / gap) + 1))
    for s in branch.values:
        probe = at + offset if s == "+" else at - offset
        try:
            below = sign_of(bottom.subs(X, probe))
            above = sign_of(top.subs(X, probe))
        except Unsupported:
            continue
        limit_ = branch.values[s]
        if limit_ is None or below == 0:
            continue
        sign = ">" if below > 0 else "<"
        step.add(paragraph(f"lm.side.{'right' if s == '+' else 'left'}", sign=tex(f"{to_latex(bottom)} {sign} 0"), top=tex(f"{to_latex(top)} {'>' if above > 0 else '<'} 0")))
        step.add(math(rf"{_lim(at, s, _quotient(top, bottom))} = {shown(limit_)[0]}"))


def _factorise(step: Step, branch: Branch, at: Expr, side: str, top: Expr, bottom: Expr) -> None:
    step.concept("factorisation")
    step.add(paragraph("lm.factor.intro", a=tex(f"x - ({to_latex(at)})" if at < 0 else f"x - {to_latex(at)}" if at else "x")))
    step.add(math(rf"{to_latex(top)} = {to_latex(factor(top))} \qquad {to_latex(bottom)} = {to_latex(factor(bottom))}"))
    reduced = factor(cancel(top / bottom))
    step.add(paragraph("lm.factor.simplify", a=tex(f"x \\neq {to_latex(at)}")))
    step.add(math(rf"{_quotient(top, bottom)} = {to_latex(reduced)}"))
    new_top, new_bottom = _parts(reduced)
    if _zero(new_bottom, at):
        _sides_of_quotient(step, branch, at, new_top, new_bottom)
    else:
        _substitute(step, reduced, at, side)


def _conjugation(step: Step, branch: Branch, at: Expr, side: str, top: Expr, bottom: Expr) -> None:
    step.concept("expression-conjuguee")
    above = _conjugate(top) is not None
    rooted, other = (top, bottom) if above else (bottom, top)
    conjugate = _conjugate(rooted)
    product = factor(expand(rooted * conjugate))
    step.add(paragraph("lm.conjugate.intro", conjugate=tex(to_latex(conjugate))))
    step.add(math(rf"\left({to_latex(rooted)}\right)\left({to_latex(conjugate)}\right) = {to_latex(expand(rooted * conjugate))}"))
    reduced = cancel(product / other) if above else cancel(other / product)
    over, under = fraction(factor(reduced))
    if above:
        simplified, latex = over / (under * conjugate), rf"\dfrac{{{to_latex(over)}}}{{{_times(under, conjugate)}}}"
    else:
        simplified, latex = over * conjugate / under, rf"\dfrac{{{_times(over, conjugate)}}}{{{to_latex(under)}}}" if under != 1 else _times(over, conjugate)
    step.add(paragraph("lm.factor.simplify", a=tex(f"x \\neq {to_latex(at)}")))
    step.add(math(rf"{_quotient(top, bottom)} = {latex}"))
    if not _substitute(step, simplified, at, side):
        low_top, low_bottom = _parts(simplified)
        _sides_of_quotient(step, branch, at, low_top, low_bottom)


def _times(factor_: Expr, other: Expr) -> str:
    if factor_ == 1:
        return to_latex(other)
    head = to_latex(factor_)
    if factor_.is_Add:
        head = rf"\left({head}\right)"
    return rf"{head}\left({to_latex(other)}\right)"


def _change(step: Step, at: Expr, side: str, found: tuple) -> None:
    c, k, m, function = found
    step.concept("changement-variable-limite", "limite-reference")
    name = r"\sin" if function is sin else r"\tan"
    ratio = c * k / m
    step.add(paragraph("lm.change.intro", u=tex(f"u = {to_latex(k * X)}")))
    step.add(math(rf"\dfrac{{{to_latex(c * function(k * X))}}}{{{to_latex(m * X)}}} = {to_latex(ratio)} \times \dfrac{{{name}(u)}}{{u}}"))
    step.add(paragraph("lm.change.reference"), math(rf"\lim_{{u \to 0}} \dfrac{{{name}(u)}}{{u}} = 1"))
    value_id = step.value(ratio, "lm_limit", derivation=rf"{to_latex(ratio)} \times 1 = {to_latex(ratio)}")
    step.add(math(rf"{_lim(at, side, _quotient(c * function(k * X), m * X))} = {step.trace.ref(value_id)}", [value_id]))


def _hopital_form(top: Expr, bottom: Expr, at: Expr, side: str) -> str | None:
    """`zero_zero` or `inf_inf` when the rule applies."""
    if at not in (oo, -oo) and _zero(top, at) and _zero(bottom, at):
        return "zero_zero"
    above, below = _limit(top, at, side), _limit(bottom, at, side)
    if above in (oo, -oo) and below in (oo, -oo):
        return "inf_inf"
    if above == 0 and below == 0:
        return "zero_zero"
    return None


def _hopital(step: Step, branch: Branch, at: Expr, side: str, top: Expr, bottom: Expr) -> None:
    step.concept("regle-hopital")
    one = "+" if side in ("both", "inf") else side
    for turn in range(4):
        form = _hopital_form(top, bottom, at, one)
        if form is None:
            break
        step.add(paragraph(f"lm.hopital.{'first' if turn == 0 else 'again'}", form=tex(r"\dfrac{0}{0}" if form == "zero_zero" else r"\dfrac{\infty}{\infty}")))
        new_top, new_bottom = diff(top, X), diff(bottom, X)
        step.add(math(rf"\left({to_latex(top)}\right)' = {to_latex(new_top)} \qquad \left({to_latex(bottom)}\right)' = {to_latex(new_bottom)}"))
        step.add(math(rf"{_lim(at, side if side != 'inf' else '', _quotient(top, bottom))} = {_lim(at, side if side != 'inf' else '', _quotient(new_top, new_bottom))}"))
        top, bottom = _parts(new_top / new_bottom)
    quotient = top / bottom
    plain_side = "" if side in ("inf", "both") else side
    if at not in (oo, -oo) and _substitute(step, quotient, at, plain_side):
        return
    if at not in (oo, -oo) and _zero(bottom, at) and not _zero(top, at):
        _sides_of_quotient(step, branch, at, top, bottom)


def _degrees(step: Step, at: Expr, top: Expr, bottom: Expr) -> None:
    step.concept("terme-dominant")
    p, q = Poly(top, X), Poly(bottom, X)
    lead_top, lead_bottom = p.LC() * X ** p.degree(), q.LC() * X ** q.degree()
    step.add(paragraph("lm.degrees.intro", p=tex(str(p.degree())), q=tex(str(q.degree()))))
    step.add(math(rf"{_lim(at, '', _quotient(top, bottom))} = {_lim(at, '', _quotient(lead_top, lead_bottom))}"))
    rule = "below" if p.degree() < q.degree() else "equal" if p.degree() == q.degree() else "above"
    step.add(paragraph(f"lm.degrees.{rule}"))


def _explain_branch(trace: Trace, branch: Branch, at: Expr, phase: str, name: str, pieces: bool) -> Step:
    expr = branch.expr
    top, bottom = _parts(expr)
    side = branch.side
    plain_side = "" if side in ("both", "inf") else side
    step = trace.step("lm.form", phase)
    step.title = text(f"lm.step.form.{name}" if pieces else "lm.step.form")
    step.concept("limite", "forme-indeterminee")
    if plain_side:
        step.concept("limite-laterale")

    # 1. Name the form obtained by substitution.
    if at in (oo, -oo):
        if _is_polynomial(top) and _is_polynomial(bottom) and top.has(X) and bottom.has(X):
            branch.form, branch.technique = "inf_inf", "degres"
        elif _is_polynomial(expr) and expr.has(X):
            branch.form, branch.technique = "other", "degres"
        elif bottom.has(X) and _limit(top, at, "+") in (oo, -oo) and _limit(bottom, at, "+") in (oo, -oo):
            branch.form, branch.technique = "inf_inf", "hopital"
        step.add(paragraph(f"lm.form.infinity.{branch.form}", a=tex(f"x \\to {shown(at)[0]}")))
    else:
        value = _value_at(expr, at)
        zero_top, zero_bottom = _zero(top, at), _zero(bottom, at)
        if value is not None and not zero_bottom:
            branch.form, branch.technique = "number", "substitution"
        elif zero_top and zero_bottom:
            branch.form = "zero_zero"
            if _variable_change(top, bottom, at):
                branch.technique = "variable"
            elif _is_polynomial(top) and _is_polynomial(bottom) and at.is_rational:
                branch.technique = "factorisation"
            elif (_conjugate(top) is not None and _is_polynomial(bottom)) or (_conjugate(bottom) is not None and _is_polynomial(top)):
                branch.technique = "conjugue"
            else:
                branch.technique = "hopital"
        elif zero_bottom and top.subs(X, at).is_finite:
            branch.form, branch.technique = "k_zero", "signe"
        step.add(paragraph(f"lm.form.point.{branch.form}", a=tex(f"x = {shown(at)[0]}")))
        if branch.form in ("zero_zero", "k_zero"):
            above, below = tidy(top.subs(X, at)), tidy(bottom.subs(X, at))
            step.add(math(rf"\text{{}}{to_latex(top)} \to {shown(above)[0]} \qquad {to_latex(bottom)} \to {shown(below)[0]}"))

    # 2. Apply the technique.
    technique = trace.step("lm.technique", phase)
    technique.title = text(f"lm.step.{branch.technique}")
    if branch.technique == "substitution":
        technique.add(paragraph("lm.substitution.intro"))
        _substitute(technique, expr, at, plain_side)
    elif branch.technique == "factorisation":
        _factorise(technique, branch, at, plain_side, top, bottom)
    elif branch.technique == "conjugue":
        _conjugation(technique, branch, at, plain_side, top, bottom)
    elif branch.technique == "variable":
        _change(technique, at, plain_side, _variable_change(top, bottom, at))
    elif branch.technique == "hopital":
        _hopital(technique, branch, at, side, top, bottom)
    elif branch.technique == "signe":
        _sides_of_quotient(technique, branch, at, top, bottom)
    elif branch.technique == "degres":
        _degrees(technique, at, top, bottom)
    else:
        technique.add(callout("remark", "lm.direct"))
    for s, limit_ in branch.values.items():
        if limit_ is None:
            technique.add(result("lm.none_side", tone="rejected"))
        elif branch.technique in ("degres", "direct") or not any(trace.values[v]["role"] == "lm_limit" for v in technique.values):
            value_id = technique.value(limit_, "lm_limit", derivation=rf"{_lim(at, '' if s == 'inf' or side == 'both' else s, to_latex(expr))} = {shown(limit_)[0]}")
            suffix = "" if s == "inf" or (side == "both" and len(set(branch.values.values())) == 1) else s
            technique.add(math(rf"{_lim(at, suffix, to_latex(expr))} = {trace.ref(value_id)}", [value_id]))
            if side == "both" and len(set(branch.values.values())) == 1:
                break
    return technique


def _final(problem: Problem) -> tuple[str, dict]:
    """`ok` with one value, `different` (left and right disagree) or `none`; and the values by side."""
    values: dict = {}
    for branch in problem.branches:
        values.update(branch.values)
    if any(v is None for v in values.values()):
        return "none", values
    found = list(values.values())
    return ("ok" if all(same(v, found[0]) for v in found) else "different"), values


def _figure(problem: Problem, status: str, values: dict) -> dict | None:
    at = problem.at
    finite = [v for v in values.values() if v is not None and v.is_finite]
    infinite_at = at in (oo, -oo)
    marks = [] if infinite_at else [at]
    pieces = []
    for branch in problem.branches:
        try:
            on = domain(branch.expr, X)
        except (Unsupported, TypeError, NotImplementedError):
            on = [Interval(-oo, oo)]
        if problem.pieces:
            half = Interval(-oo, at) if branch.side == "-" else Interval(at, oo)
            on = [Interval(max(i.lo, half.lo), min(i.hi, half.hi)) for i in on
                  if (i.hi > half.lo) == True and (i.lo < half.hi) == True]
        pieces.append((branch.expr, on))
    try:
        view = window(pieces[0][0], pieces[0][1], marks or [S.Zero], finite)
        if infinite_at:
            left, right = view["x"]
            view["x"] = (left, max(right, 12.0)) if at == oo else (min(left, -12.0), right)
        curves = [{"branches": sample_curve(expr, on, view), "role": "main" if n == 0 else "secondary", "latex": f"y = {to_latex(expr)}"}
                  for n, (expr, on) in enumerate(pieces)]
    except Exception:  # noqa: BLE001 - a drawing is a complement; never fail the page for it
        return None
    lines, points = [], []
    if infinite_at and status == "ok" and finite:
        lines.append({"a": 0, "b": 1, "c": number(finite[0]), "role": "asymptote", "latex": f"y = {shown(finite[0])[0]}"})
    if not infinite_at and any(v in (oo, -oo) for v in values.values()):
        lines.append({"a": 1, "b": 0, "c": number(at), "role": "asymptote", "latex": f"x = {shown(at)[0]}"})
    if not infinite_at:
        for v in dict.fromkeys(finite):
            points.append({"x": number(at), "y": number(v), "role": "point"})
    return plot("lm.figure", view, "x", "y", curves=curves, lines=lines, points=points)


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    at = problem.at
    trace = Trace(PAGE, input, options.get("locale", "fr"))
    first = problem.branches[0]
    if problem.pieces:
        second = problem.branches[1]
        written_f = rf"f(x) = \begin{{cases}} {to_latex(first.expr)} & (x < {shown(at)[0]}) \\ {to_latex(second.expr)} & (x > {shown(at)[0]}) \end{{cases}}"
    else:
        written_f = rf"f(x) = {to_latex(first.expr)}"
    plain_side = "" if problem.side == "both" else problem.side
    trace.intro = [paragraph("lm.intro"), math(written_f), math(_lim(at, plain_side, "f(x)"))]

    phase = trace.phase("study", "lm.phase.study")
    steps = []
    if problem.pieces:
        for branch, name in zip(problem.branches, ("left", "right"), strict=True):
            steps.append(_explain_branch(trace, branch, at, phase, name, True))
    else:
        steps.append(_explain_branch(trace, first, at, phase, "", False))
    status, values = _final(problem)

    conclude = trace.step("lm.conclude", trace.phase("conclusion", "lm.phase.conclusion"))
    conclude.title = text("lm.step.conclusion")
    value_id = None
    if status == "ok":
        value = next(iter(values.values()))
        value_id = conclude.value(value, "lm_limit", derivation=rf"{_lim(at, plain_side, 'f(x)')} = {shown(value)[0]}")
        if len(values) > 1 and (problem.pieces or any(v not in (oo, -oo) for v in values.values())) and problem.pieces:
            conclude.add(paragraph("lm.sides.equal"))
        conclude.add(math(rf"{_lim(at, plain_side, 'f(x)')} = {trace.ref(value_id)}", [value_id]))
        trace.conclusion = [result("lm.conclusion.value", limit=tex(_lim(at, plain_side, "f(x)")), value=val(value_id))]
    elif status == "different":
        conclude.concept("limite-laterale")
        conclude.add(paragraph("lm.sides.different"))
        conclude.add(math(r" \qquad ".join(rf"{_lim(at, s, 'f(x)')} = {shown(v)[0]}" for s, v in values.items())))
        trace.conclusion = [result("lm.conclusion.different", tone="rejected", a=tex(f"x \\to {shown(at)[0]}"))]
    else:
        conclude.add(result("lm.none_side", tone="rejected"))
        trace.conclusion = [result("lm.conclusion.none", tone="rejected", a=tex(f"x \\to {shown(at)[0]}"))]

    if status == "ok" and at in (oo, -oo) and next(iter(values.values())).is_finite:
        conclude.concept("asymptote")
        line = f"y = {shown(next(iter(values.values())))[0]}"
        conclude.add(paragraph("lm.asymptote.horizontal", line=tex(line)))
        trace.conclusion.append(paragraph("lm.asymptote.horizontal", line=tex(line)))
    elif at not in (oo, -oo) and any(v in (oo, -oo) for v in values.values()):
        conclude.concept("asymptote")
        line = f"x = {shown(at)[0]}"
        conclude.add(paragraph("lm.asymptote.vertical", line=tex(line)))
        trace.conclusion.append(paragraph("lm.asymptote.vertical", line=tex(line)))
    drawing = _figure(problem, status, values)
    if drawing:
        conclude.add(drawing)

    form_step = trace.steps[0]
    if not problem.pieces:
        trace.questions.append({"id": "form", "kind": "lm.form", "stepId": form_step.id, "answerType": "choice", "decomposes": False, "prompt": text("lm.q.form"),
                                "options": [{"id": k, "key": f"lm.choice.form.{k}"} for k in FORMS]})
        trace.questions.append({"id": "technique", "kind": "lm.technique", "stepId": steps[0].id, "answerType": "choice", "decomposes": False, "prompt": text("lm.q.technique"),
                                "options": [{"id": k, "key": f"lm.choice.technique.{k}"} for k in TECHNIQUES]})
    if status == "ok" and not problem.pieces:
        trace.questions.append({"id": "limit", "kind": "lm.limit", "stepId": conclude.id, "answerType": "expression", "decomposes": False, "prompt": text("lm.q.limit")})
    elif status != "none":
        trace.questions.append({"id": "sides", "kind": "lm.sides", "stepId": conclude.id, "answerType": "expressions", "decomposes": False, "prompt": text("lm.q.sides"),
                                "options": [{"id": "left" if s == "-" else "right", "latex": _lim(at, s, "f(x)")} for s in values]})
        trace.questions.append({"id": "exists", "kind": "lm.exists", "stepId": conclude.id, "answerType": "choice", "decomposes": False, "prompt": text("lm.q.exists"),
                                "options": [{"id": k, "key": f"lm.choice.exists.{k}"} for k in ("yes", "no")]})

    trace.summary = {"status": status, "forms": [b.form for b in problem.branches], "techniques": [b.technique for b in problem.branches],
                     "values": {s: srepr(v) if v is not None else None for s, v in values.items()}}
    return trace.to_dict()


# ---------- practice ----------


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    status, values = _final(problem)
    if kind in ("lm.form", "lm.technique", "lm.exists"):
        choice = str(answer.get("choice", ""))
        if not choice:
            raise InvalidInput("an.error.no_choice", field="choice")
        if kind == "lm.exists":
            return verdict("correct") if choice == ("yes" if status == "ok" else "no") else verdict("incorrect", "lm.check.exists")
        # The branch is studied again to know the form and the technique the page names.
        _explain_branch(Trace(PAGE, context, "fr"), problem.branches[0], problem.at, "study", "", False)
        branch = problem.branches[0]
        if kind == "lm.form":
            return verdict("correct") if choice == branch.form else verdict("incorrect", "lm.check.form")
        if choice == branch.technique:
            return verdict("correct")
        if choice == "hopital" and branch.form in ("zero_zero", "inf_inf"):
            return verdict("valid-alternative", "lm.check.technique.hopital")
        return verdict("incorrect", "lm.check.technique")
    if kind == "lm.limit":
        given = typed(answer.get("value"), "value")
        return verdict("correct") if same(given, next(iter(values.values()))) else verdict("incorrect", "lm.check.limit")
    if kind == "lm.sides":
        given = answer.get("values", {}) or {}
        wrong = []
        for s, expected in values.items():
            key = "left" if s == "-" else "right"
            if not same(typed(given.get(key), f"values.{key}"), expected):
                wrong.append(key)
        return verdict("incorrect", "lm.check.sides", wrong) if wrong else verdict("correct")
    raise InvalidInput("an.error.question", field="kind")


# ---------- new exercises ----------


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: a factorisation; 2: a conjugate or a rational limit at infinity; 3: a quotient of derivatives or two pieces."""
    rng = random.Random(f"{PAGE}-{level}-{seed}")
    x = Symbol("x")
    out = {"g": "", "side": "both"}
    if level <= 1:
        a, b = rng.randint(1, 5), rng.choice([n for n in range(-5, 6) if n])
        if a + b == 0:
            b += 1
        return {**out, "f": f"({written(expand((x - a) * (x + b)))})/({written(x - a)})", "a": str(a)}
    if level == 2:
        if rng.random() < 0.5:
            m = rng.randint(2, 6)
            a = rng.randint(-2, 5)
            return {**out, "f": f"(sqrt({written(x + m * m - a)}) - {m})/({written(x - a)})", "a": str(a)}
        top = rng.randint(2, 7) * x**2 + rng.randint(1, 6)
        bottom = rng.randint(2, 7) * x**2 - rng.randint(1, 6) * x
        return {**out, "f": f"({written(top)})/({written(bottom)})", "a": rng.choice(("+inf", "-inf"))}
    if rng.random() < 0.5:
        k = rng.randint(2, 5)
        return {**out, "f": rng.choice((f"(exp({k}x) - 1 - {k}x)/x^2", f"ln(1 + {k}x)/x", f"sin({k}x)/x", f"(1 - cos({k}x))/x^2")), "a": "0"}
    a = rng.randint(-2, 3)
    m, p = rng.randint(1, 4), rng.randint(-5, 5)
    jump = rng.choice((0, 0, 2, -3))
    return {**out, "f": written(x**2 + p), "g": written(expand(m * (x - a) + a**2 + p + jump)), "a": str(a)}
