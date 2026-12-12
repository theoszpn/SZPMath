"""Partial derivatives, gradient and Hessian of a function of several variables, explained as
blocks of a step (SPEC §11.6). Shared by the optimisation pages.

Every derivative is a value of the trace: it can be inspected, and reused at a point.
"""

from __future__ import annotations

from dataclasses import dataclass

from sympy import Expr, Symbol, diff, expand

from ..printing import point_latex, to_latex
from ..trace.matrices import Grid, matrices
from ..trace.model import Step, math, paragraph, tex


@dataclass
class Gradient:
    variables: tuple[Symbol, ...]
    exprs: list[Expr]
    ids: list[str]


def arguments(variables: tuple[Symbol, ...]) -> str:
    """`(x, y)`: the arguments of a function, separated by commas as the courses write them."""
    return "(" + ", ".join(to_latex(v) for v in variables) + ")"


def partial_latex(name: str, *by: Symbol) -> str:
    """Notation of a partial derivative: first order, pure second order or mixed."""
    if len(by) == 1:
        return rf"\dfrac{{\partial {name}}}{{\partial {to_latex(by[0])}}}"
    if by[0] == by[1]:
        return rf"\dfrac{{\partial^2 {name}}}{{\partial {to_latex(by[0])}^2}}"
    return rf"\dfrac{{\partial^2 {name}}}{{\partial {to_latex(by[0])}\,\partial {to_latex(by[1])}}}"


def gradient(step: Step, f: Expr, variables: tuple[Symbol, ...], name: str = "f") -> Gradient:
    """Adds the first partial derivatives and the gradient to the step."""
    step.concept("derivee-partielle", "gradient")
    step.add(paragraph("deriv.partials", name=tex(name)))
    args = arguments(variables)
    exprs, ids = [], []
    for v in variables:
        d = expand(diff(f, v), power_exp=False)
        value = step.value(d, "partial", derivation=rf"{partial_latex(name, v)}{args} = {to_latex(d)}")
        step.add(math(rf"{partial_latex(name, v)}{args} = {step.trace.ref(value)}", [value]))
        exprs.append(d)
        ids.append(value)
    step.add(paragraph("deriv.gradient", name=tex(name)))
    step.add(math(rf"\nabla {name}{args} = {point_latex([step.trace.ref(i) for i in ids])}", ids))
    return Gradient(variables, exprs, ids)


def gradient_at(step: Step, grad: Gradient, point: tuple[Expr, ...], name: str = "f") -> list[str]:
    """Adds the gradient at a point; returns the ids of its coordinates."""
    ids = [step.value(d.subs(dict(zip(grad.variables, point, strict=True))), "partial_at") for d in grad.exprs]
    step.add(math(rf"\nabla {name}{point_latex(point)} = {point_latex([step.trace.ref(i) for i in ids])}", ids))
    return ids


def hessian(step: Step, f: Expr, variables: tuple[Symbol, ...], name: str = "f") -> Grid:
    """Adds the second partial derivatives and the Hessian matrix to the step; its entries are values."""
    step.concept("matrice-hessienne")
    step.add(paragraph("deriv.hessian", name=tex(name)))
    args = arguments(variables)
    n = len(variables)
    rows = [[expand(diff(f, variables[i], variables[j]), power_exp=False) for j in range(n)] for i in range(n)]
    derivations = [[rf"{partial_latex(name, variables[i], variables[j])}{args} = {to_latex(rows[i][j])}" for j in range(n)] for i in range(n)]
    grid = Grid.produced(step, rows, "second_partial", derivations)
    for i in range(n):
        for j in range(i, n):
            step.add(math(rf"{partial_latex(name, variables[i], variables[j])}{args} = {grid.ref(i, j)}", [grid.ids[i][j]]))
    if n > 1:
        step.add(paragraph("deriv.schwarz"))
    step.add(matrices(rf"H_{{{args}}} =", grid.item()))
    return grid


def hessian_at(step: Step, grid: Grid, variables: tuple[Symbol, ...], point: tuple[Expr, ...]) -> Grid:
    """Adds the Hessian matrix at a point; returns it as a grid of numbers."""
    at = dict(zip(variables, point, strict=True))
    rows = [[c.subs(at) for c in row] for row in grid.rows]
    numeric = Grid.produced(step, rows, "second_partial_at")
    step.add(matrices(rf"H_{{{point_latex(point)}}} =", numeric.item()))
    return numeric
