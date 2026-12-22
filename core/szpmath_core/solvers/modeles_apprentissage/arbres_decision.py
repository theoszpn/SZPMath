"""Arbres de décision (SPEC §11.7, §12.7), a bonus chapter.

Either one or two separations of a node given by their class counts (impurity of the node, of the
children, weighted impurity, gain, comparison), or a small table of numbers with a class, from
which a tree of depth two at most is built: every candidate threshold, the best one, the same in
each impure child, the tree and the class of a new observation. Gini or entropy, exactly. Class
names are words typed by the student. The solver returns data only.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field
from itertools import pairwise

from sympy import Expr, Integer, N, Rational, log

from ...api import register, register_check, register_generate
from ...errors import InvalidInput
from ...methods.decimales import Decimals, grade
from ...methods.descriptive import TIMES
from ...parsing import parse_number
from ...trace.figures import cell, table, words
from ...trace.figures import tree as drawn_tree
from ...trace.model import Step, Trace, callout, math, paragraph, plain, result, tex, text, val

PAGE = "arbres-decision"
TASKS = ("separation", "arbre")
CRITERIA = ("gini", "entropie")
CONCEPTS = {"gini": "impurete-gini", "entropie": "impurete-entropie"}
MAX_CLASSES = 3
MAX_VARIABLES = 2
MIN_ROWS = 4
MAX_ROWS = 12
MAX_COUNT = 10_000
DEPTH = 2
WORD = re.compile(r"^(?:[^\W_]|[ '\-]){1,20}$")


@dataclass
class Problem:
    task: str
    criterion: str
    parent: list[int] = field(default_factory=list)
    splits: list[list[list[int]]] = field(default_factory=list)  # one or two separations, each two children
    p: int = 1
    xs: list[list[Rational]] = field(default_factory=list)
    labels: list[str] = field(default_factory=list)
    classes: list[str] = field(default_factory=list)
    observation: list[Rational] | None = None


@dataclass
class Candidate:
    variable: int
    threshold: Rational
    left: list[int]  # row indices
    right: list[int]
    counts: tuple[list[int], list[int]]
    weighted: Expr


@dataclass
class Node:
    name: str
    rows: list[int]
    counts: list[int]
    depth: int
    split: Candidate | None = None
    children: list[Node] = field(default_factory=list)
    candidates: list[Candidate] = field(default_factory=list)
    stop: str = ""  # why a leaf is a leaf: pure | depth | gain | same


def _typed(value: object) -> str:
    return str(value if value is not None else "").strip()


def _counts(given: object, size: int, name: str) -> list[int]:
    typed = [_typed(c) for c in (given if isinstance(given, list) else [])][:size]
    typed += [""] * (size - len(typed))
    out = []
    for k, value in enumerate(typed):
        number = parse_number(value, field=f"{name}.{k}")
        if not number.is_integer or not 0 <= number <= MAX_COUNT:
            raise InvalidInput("ad.error.count", field=f"{name}.{k}")
        out.append(int(number))
    return out


def _parse(input: dict) -> Problem:
    task = input.get("task", "separation")
    if task not in TASKS:
        raise InvalidInput("ad.error.task", field="task")
    criterion = input.get("criterion", "gini")
    if criterion not in CRITERIA:
        raise InvalidInput("ad.error.criterion", field="criterion")
    if task == "separation":
        size = len(input.get("parent") or [])
        if not 2 <= size <= MAX_CLASSES:
            raise InvalidInput("ad.error.classes", field="parent.0")
        parent = _counts(input.get("parent"), size, "parent")
        if not sum(parent):
            raise InvalidInput("ad.error.empty", field="parent.0")
        splits = []
        for name in ("children", "second"):
            given = input.get(name) or []
            if name == "second" and not any(_typed(c) for child in given for c in child):
                continue
            if len(given) != 2:
                raise InvalidInput("ad.error.children", field=f"{name}.0.0")
            children = [_counts(child, size, f"{name}.{i}") for i, child in enumerate(given)]
            for k in range(size):
                if children[0][k] + children[1][k] != parent[k]:
                    raise InvalidInput("ad.error.sum", field=f"{name}.1.{k}")
            if not sum(children[0]) or not sum(children[1]):
                raise InvalidInput("ad.error.empty", field=f"{name}.0.0")
            splits.append(children)
        return Problem(task, criterion, parent=parent, splits=splits)
    try:
        p = int(input.get("variables", 1))
    except (TypeError, ValueError) as exc:
        raise InvalidInput("ad.error.variables", field="variables") from exc
    if not 1 <= p <= MAX_VARIABLES:
        raise InvalidInput("ad.error.variables", field="variables")
    data = input.get("data")
    if not isinstance(data, list) or not all(isinstance(row, list) for row in data):
        raise InvalidInput("table.error.shape", field="data")
    xs, labels = [], []
    for r, row in enumerate(data):
        cells = [_typed(c) for c in row]
        if not any(cells):
            continue
        if len(cells) != p + 1:
            raise InvalidInput("table.error.shape", field="data")
        for c, value in enumerate(cells):
            if not value:
                raise InvalidInput("table.error.empty_cell", field=f"data.{r}.{c}")
        xs.append([parse_number(cells[c], field=f"data.{r}.{c}") for c in range(p)])
        if not WORD.match(cells[p]):
            raise InvalidInput("ad.error.word", field=f"data.{r}.{p}")
        labels.append(cells[p])
    if len(xs) < MIN_ROWS:
        raise InvalidInput("table.error.too_few", field="data", params={"min": str(MIN_ROWS)})
    if len(xs) > MAX_ROWS:
        raise InvalidInput("table.error.too_many", field="data", params={"max": str(MAX_ROWS)})
    classes = list(dict.fromkeys(labels))
    if not 2 <= len(classes) <= MAX_CLASSES:
        raise InvalidInput("ad.error.data_classes", field="data")
    typed = [_typed(c) for c in (input.get("observation") or [])][:p]
    observation = None
    if any(typed):
        typed += [""] * (p - len(typed))
        observation = [parse_number(c, field=f"observation.{j}") for j, c in enumerate(typed)]
    return Problem(task, criterion, p=p, xs=xs, labels=labels, classes=classes, observation=observation)


def impurity(counts: list[int], criterion: str) -> Expr:
    total = sum(counts)
    shares = [Rational(c, total) for c in counts]
    if criterion == "gini":
        return 1 - sum((q**2 for q in shares), Integer(0))
    return -sum((q * log(q) / log(2) for q in shares if q), Integer(0))


def weighted(children: list[list[int]], criterion: str) -> Expr:
    total = sum(sum(child) for child in children)
    return sum((Rational(sum(child), total) * impurity(child, criterion) for child in children), Integer(0))


def _compare(a: Expr, b: Expr) -> int:
    """-1, 0 or 1. Two entropies can be equal without being written the same way."""
    gap = N(a - b, 40, maxn=200)
    if abs(gap) < N(Rational(1, 10**30)):
        return 0
    return -1 if gap < 0 else 1


def _best(values: list[Expr]) -> list[int]:
    """The indices of the smallest value (several when they are tied)."""
    best = [0]
    for i in range(1, len(values)):
        order = _compare(values[i], values[best[0]])
        if order < 0:
            best = [i]
        elif order == 0:
            best.append(i)
    return best


def _tally(problem: Problem, rows: list[int]) -> list[int]:
    return [sum(problem.labels[i] == label for i in rows) for label in problem.classes]


def _candidates(problem: Problem, rows: list[int]) -> list[Candidate]:
    out = []
    for j in range(problem.p):
        values = sorted({problem.xs[i][j] for i in rows})
        for low, high in pairwise(values):
            threshold = (low + high) / 2
            left = [i for i in rows if problem.xs[i][j] <= threshold]
            right = [i for i in rows if problem.xs[i][j] > threshold]
            counts = (_tally(problem, left), _tally(problem, right))
            out.append(Candidate(j, threshold, left, right, counts, weighted(list(counts), problem.criterion)))
    return out


def _grow(problem: Problem, name: str, rows: list[int], depth: int) -> Node:
    node = Node(name, rows, _tally(problem, rows), depth)
    if sum(c > 0 for c in node.counts) == 1:
        node.stop = "pure"
    elif depth == DEPTH:
        node.stop = "depth"
    else:
        node.candidates = _candidates(problem, rows)
        if not node.candidates:
            node.stop = "same"
            return node
        best = node.candidates[_best([c.weighted for c in node.candidates])[0]]
        if _compare(best.weighted, impurity(node.counts, problem.criterion)) >= 0:
            node.stop = "gain"
            return node
        node.split = best
        base = "" if name == "N" else name[3:-1]
        node.children = [_grow(problem, f"N_{{{base}{i + 1}}}", side, depth + 1) for i, side in enumerate((best.left, best.right))]
    return node


def _walk(node: Node) -> list[Node]:
    return [node, *[n for child in node.children for n in _walk(child)]]


def _leaf(problem: Problem, tree: Node) -> tuple[list[Node], list[int]]:
    """The path followed by the observation and the majority classes of its leaf (two when tied)."""
    path = [tree]
    while path[-1].split:
        node = path[-1]
        path.append(node.children[0 if problem.observation[node.split.variable] <= node.split.threshold else 1])
    counts = path[-1].counts
    return path, [k for k, c in enumerate(counts) if c == max(counts)]


def _names(problem: Problem) -> list[str]:
    return ["x"] if problem.p == 1 else ["x_1", "x_2"]


def _label(word: str) -> str:
    return rf"\text{{{word}}}"


def _listed(counts: list[int]) -> str:
    return r"\left(" + r"\,;\,".join(map(str, counts)) + r"\right)"


def _formula(criterion: str) -> str:
    return r"g = 1 - \sum p_k^2" if criterion == "gini" else r"e = -\sum p_k \log_2 p_k"


def _symbol(criterion: str) -> str:
    return "g" if criterion == "gini" else "e"


def _value(step: Step, dec: Decimals, counts: list[int], criterion: str, name: str) -> str:
    """The impurity of a node, with its computation."""
    total = sum(counts)
    if criterion == "gini":
        terms = " - ".join(rf"\left(\frac{{{c}}}{{{total}}}\right)^2" for c in counts)
        computation = rf"1 - {terms}"
    else:
        terms = " - ".join(rf"\frac{{{c}}}{{{total}}}\log_2\frac{{{c}}}{{{total}}}" for c in counts if c)
        computation = rf"-{terms}" if terms else "0"
    value = impurity(counts, criterion)
    return dec.value(step, value, "impurity", rf"{_symbol(criterion)}\left({name}\right) = {computation} {dec.tail(value)}", concepts=(CONCEPTS[criterion],))


def _weighted_value(step: Step, dec: Decimals, children: list[list[int]], criterion: str, child_ids: list[str]) -> tuple[str, Expr]:
    total = sum(sum(child) for child in children)
    value = weighted(children, criterion)
    terms = " + ".join(rf"\frac{{{sum(child)}}}{{{total}}}{TIMES}{dec.rounded(impurity(child, criterion))[0]}" for child in children)
    value_id = dec.value(step, value, "impurity", rf"{terms} {dec.tail(value)}", concepts=("impurete-ponderee",))
    shown = " + ".join(rf"\frac{{{sum(child)}}}{{{total}}}{TIMES}{step.trace.ref(i)}" for child, i in zip(children, child_ids, strict=True))
    step.add(math(rf"{shown} {dec.shown(step.trace, value_id)}", [*child_ids, value_id]))
    return value_id, value


def _separations(trace: Trace, dec: Decimals, problem: Problem) -> None:
    criterion = problem.criterion
    symbol = _symbol(criterion)
    total = sum(problem.parent)
    head = [words("ad.head.node"), *[words("ad.head.class", k=plain(k + 1)) for k in range(len(problem.parent))]]
    rows = [[cell("N"), *[cell(str(c)) for c in problem.parent]]]
    for s, children in enumerate(problem.splits):
        for i, child in enumerate(children):
            rows.append([cell(_child_name(s, i, len(problem.splits))), *[cell(str(c)) for c in child]])
    trace.intro = [paragraph("ad.intro.separation", n=plain(total)), table(head, rows)]

    phase = trace.phase("node", "ad.phase.node")
    step = trace.step("ad.node", phase)
    step.title = text("ad.step.node")
    step.concept("arbre-de-decision", CONCEPTS[criterion])
    root_id = _value(step, dec, problem.parent, criterion, "N")
    step.add(paragraph(f"ad.node.{criterion}"), math(_formula(criterion)),
             math(rf"{symbol}\left(N\right) {dec.shown(trace, root_id)}", [root_id]))
    node_step = step

    gains, gain_ids, weighted_values, first = [], [], [], None
    for s, children in enumerate(problem.splits):
        phase = trace.phase(f"split{s + 1}", f"ad.phase.split{s + 1}" if len(problem.splits) > 1 else "ad.phase.split")
        step = trace.step("ad.children", phase)
        step.title = text("ad.step.children")
        step.concept(CONCEPTS[criterion])
        child_ids = []
        for i, child in enumerate(children):
            name = _child_name(s, i, len(problem.splits))
            child_ids.append(_value(step, dec, child, criterion, name))
            step.add(math(rf"{symbol}\left({name}\right) {dec.shown(trace, child_ids[-1])}", [child_ids[-1]]))

        step = trace.step("ad.weighted", phase)
        step.title = text("ad.step.weighted")
        step.concept("impurete-ponderee")
        step.add(paragraph("ad.weighted.intro"))
        w_id, value = _weighted_value(step, dec, children, criterion, child_ids)
        first = first or step
        weighted_values.append(value)

        step = trace.step("ad.gain", phase)
        step.title = text(f"ad.step.gain.{criterion}")
        step.concept("gain-information")
        gain = impurity(problem.parent, criterion) - value
        gain_id = dec.value(step, gain, "gain", rf"{symbol}\left(N\right) - {symbol}_{{\text{{p}}}} = {dec.rounded(impurity(problem.parent, criterion))[0]} - {dec.rounded(value)[0]} {dec.tail(gain)}", concepts=("gain-information",))
        step.add(paragraph(f"ad.gain.{criterion}"), math(rf"{trace.ref(root_id)} - {trace.ref(w_id)} {dec.shown(trace, gain_id)}", [root_id, w_id, gain_id]))
        gains.append(gain)
        gain_ids.append(gain_id)

    best = _best(weighted_values)
    comparison = None
    if len(problem.splits) == 2:
        phase = trace.phase("comparison", "ad.phase.comparison")
        step = trace.step("ad.comparison", phase)
        step.title = text("ad.step.comparison")
        step.concept("gain-information")
        step.add(paragraph("ad.comparison.tie") if len(best) == 2 else paragraph("ad.comparison.best", k=plain(best[0] + 1), gain=val(gain_ids[best[0]])))
        comparison = step

    trace.conclusion = [result("ad.conclusion.tie") if comparison and len(best) == 2
                        else result("ad.conclusion.best", k=plain(best[0] + 1)) if comparison
                        else result("ad.conclusion.gain", gain=val(gain_ids[0]))]
    trace.summary = {"task": "separation", "impurity": str(impurity(problem.parent, criterion)), "weighted": [str(v) for v in weighted_values],
                     "gains": [str(g) for g in gains], "best": best[0] + 1 if len(best) == 1 else None}
    trace.questions = [
        {"id": "root", "kind": "ad.root", "stepId": node_step.id, "answerType": "number", "prompt": text(f"ad.q.root.{criterion}"), "decomposes": False},
        {"id": "weighted", "kind": "ad.weighted", "stepId": first.id, "answerType": "number", "prompt": text("ad.q.weighted"), "decomposes": False},
    ]
    if comparison and len(best) == 1:
        trace.questions.append({"id": "best", "kind": "ad.best", "stepId": comparison.id, "answerType": "choice", "prompt": text("ad.q.best"), "decomposes": False,
                                "options": [{"id": "0", "latex": "S_1"}, {"id": "1", "latex": "S_2"}]})


def _child_name(split: int, child: int, splits: int) -> str:
    return f"N_{{{child + 1}}}" if splits == 1 else f"N_{{{split + 1}{child + 1}}}"


def _drawing(trace: Trace, problem: Problem, dec: Decimals, tree: Node, impurity_ids: dict[str, str], path: list[Node]) -> dict:
    """The tree as a drawing: each node with its test or its class, its counts and its impurity; the
    branches say whether the test holds; the nodes of `path` (a prediction) are marked."""
    names, symbol = _names(problem), _symbol(problem.criterion)
    nodes: list[dict] = []

    def visit(node: Node, parent: Node | None, branch: str | None) -> None:
        majority = [problem.classes[k] for k, c in enumerate(node.counts) if c == max(node.counts)]
        lines = [cell(_listed(node.counts)), cell(rf"{symbol} = {trace.ref(impurity_ids[node.name])}")]
        if node.split:
            lines.insert(0, cell(rf"{names[node.split.variable]} \leq {dec.exact(node.split.threshold)}\ ?"))
        else:
            lines.append(cell(_label(majority[0])) if len(majority) == 1 else words("ad.tree.tie"))
        entry: dict = {"id": node.name, "parent": parent.name if parent else None, "name": node.name, "lines": lines, "leaf": node.split is None}
        if branch:
            entry["branch"] = words(branch)
        if any(node is other for other in path):
            entry["marked"] = True
        nodes.append(entry)
        for child, word in zip(node.children, ("ad.tree.yes", "ad.tree.no"), strict=False):
            visit(child, node, word)

    visit(tree, None, None)
    return drawn_tree("ad.tree.title", nodes)


def _tree(trace: Trace, dec: Decimals, problem: Problem) -> None:
    criterion, names, symbol = problem.criterion, _names(problem), _symbol(problem.criterion)
    n = len(problem.xs)
    x_ids = [[dec.value(trace, problem.xs[i][j], "data", style="exact") for j in range(problem.p)] for i in range(n)]
    heads = ["x_i"] if problem.p == 1 else ["x_{i1}", "x_{i2}"]
    trace.intro = [paragraph("ad.intro.tree", n=plain(n)),
                   table([cell("i"), *[cell(h) for h in heads], cell("Y")],
                         [[cell(str(i + 1)), *[cell(trace.ref(v)) for v in x_ids[i]], cell(_label(problem.labels[i]))] for i in range(n)])]
    tree = _grow(problem, "N", list(range(n)), 0)
    classes = r"\,;\,".join(_label(c) for c in problem.classes)

    phase = trace.phase("node", "ad.phase.node")
    step = trace.step("ad.node", phase)
    step.title = text("ad.step.node")
    step.concept("arbre-de-decision", CONCEPTS[criterion])
    root_id = _value(step, dec, tree.counts, criterion, "N")
    step.add(paragraph(f"ad.node.{criterion}"), math(_formula(criterion)),
             paragraph("ad.node.counts", classes=tex(classes), counts=tex(_listed(tree.counts))),
             math(rf"{symbol}\left(N\right) {dec.shown(trace, root_id)}", [root_id]))
    node_step = step

    first_step = None
    impurity_ids = {"N": root_id}
    for node in _walk(tree):
        if not node.candidates:
            continue
        if node is not tree:
            phase = trace.phase(f"node{node.name}", "ad.phase.child")
        else:
            phase = trace.phase("splits", "ad.phase.root_split")
        step = trace.step("ad.candidates", phase)
        step.title = text("ad.step.candidates", node=tex(node.name))
        step.concept("separation-noeud", "impurete-ponderee")
        best = _best([c.weighted for c in node.candidates])
        rows = []
        candidate_ids = []
        for c, candidate in enumerate(node.candidates):
            total = len(node.rows)
            terms = " + ".join(rf"\frac{{{sum(side)}}}{{{total}}}{TIMES}{dec.rounded(impurity(side, criterion))[0]}" for side in candidate.counts)
            value_id = dec.value(step, candidate.weighted, "impurity", rf"{terms} {dec.tail(candidate.weighted)}", concepts=("impurete-ponderee",))
            candidate_ids.append(value_id)
            rows.append([cell(rf"{names[candidate.variable]} \leq {dec.exact(candidate.threshold)}"), cell(_listed(candidate.counts[0])),
                         cell(_listed(candidate.counts[1])), cell(trace.ref(value_id))])
        step.add(paragraph("ad.candidates.intro", classes=tex(classes)),
                 table([words("ad.head.test"), words("ad.head.left"), words("ad.head.right"), words("ad.head.weighted")], rows,
                       [{"row": i, "role": "result"} for i in best]))
        if node is tree:
            step.add(callout("remark", "ad.candidates.midpoints"))
        if len(best) > 1:
            step.add(callout("remark", "ad.candidates.tie"))
        if node is tree:
            first_step = step

        step = trace.step("ad.split", phase)
        step.title = text("ad.step.split", node=tex(node.name))
        step.concept("separation-noeud", "gain-information")
        if node.split is None:
            step.add(callout("warning", "ad.split.none", node=tex(node.name)))
            continue
        chosen = node.split
        test = rf"{names[chosen.variable]} \leq {dec.exact(chosen.threshold)}"
        step.add(paragraph("ad.split.chosen", test=tex(test), left=tex(node.children[0].name), right=tex(node.children[1].name)))
        for child in node.children:
            impurity_ids[child.name] = _value(step, dec, child.counts, criterion, child.name)
            step.add(math(rf"{child.name} : {_listed(child.counts)} \qquad {symbol}\left({child.name}\right) {dec.shown(trace, impurity_ids[child.name])}", [impurity_ids[child.name]]))

    phase = trace.phase("tree", "ad.phase.tree")
    step = trace.step("ad.tree", phase)
    step.title = text("ad.step.tree")
    step.concept("arbre-de-decision", "feuille")
    rows = []
    leaves = []
    for node in _walk(tree):
        majority = [problem.classes[k] for k, c in enumerate(node.counts) if c == max(node.counts)]
        if node.split:
            test = cell(rf"{names[node.split.variable]} \leq {dec.exact(node.split.threshold)}")
            verdict = cell(r"\text{--}")
        else:
            test = words("ad.tree.leaf")
            verdict = cell(_label(majority[0])) if len(majority) == 1 else words("ad.tree.tie")
            leaves.append(node)
        rows.append([cell(node.name), test, cell(_listed(node.counts)), cell(trace.ref(impurity_ids[node.name])), verdict])
    step.add(paragraph("ad.tree.intro", classes=tex(classes)),
             table([words("ad.head.node"), words("ad.head.test"), words("ad.head.counts"), words("ad.head.impurity"), words("ad.head.verdict")], rows),
             paragraph("ad.tree.drawn"),
             _drawing(trace, problem, dec, tree, impurity_ids, []))
    for reason in dict.fromkeys(leaf.stop for leaf in leaves):
        step.add(paragraph(f"ad.tree.stop.{reason}"))

    prediction = None
    prediction_step = None
    if problem.observation is not None:
        phase = trace.phase("prediction", "ad.phase.prediction")
        step = trace.step("ad.prediction", phase)
        step.title = text("ad.step.prediction")
        step.concept("feuille")
        path, majority = _leaf(problem, tree)
        given = r",\ ".join(rf"{name} = {dec.exact(v)}" for name, v in zip(names, problem.observation, strict=True))
        step.add(paragraph("ad.prediction.intro", point=tex(given)))
        step.add(_drawing(trace, problem, dec, tree, impurity_ids, path))
        for node, child in pairwise(path):
            split = node.split
            sign = r"\leq" if child is node.children[0] else ">"
            step.add(math(rf"{node.name} : {names[split.variable]} = {dec.exact(problem.observation[split.variable])} {sign} {dec.exact(split.threshold)} \Rightarrow {child.name}"))
        if len(majority) == 1:
            prediction = majority[0]
            step.add(paragraph("ad.prediction.class", leaf=tex(path[-1].name), label=plain(problem.classes[prediction])))
        else:
            step.add(callout("warning", "ad.prediction.tie", leaf=tex(path[-1].name)))
        prediction_step = step

    if prediction is not None:
        trace.conclusion = [result("ad.conclusion.class", label=plain(problem.classes[prediction]))]
    else:
        trace.conclusion = [result("ad.conclusion.tree", leaves=plain(len(leaves)))]
    trace.summary = {
        "task": "arbre", "impurity": str(impurity(tree.counts, criterion)),
        "nodes": [{"name": node.name, "counts": node.counts, "test": None if node.split is None else [node.split.variable, str(node.split.threshold)]} for node in _walk(tree)],
        "prediction": None if prediction is None else problem.classes[prediction],
    }
    trace.questions = [{"id": "root", "kind": "ad.root", "stepId": node_step.id, "answerType": "number", "prompt": text(f"ad.q.root.{criterion}"), "decomposes": False}]
    if first_step is not None:
        head = tree.candidates[0]
        test = rf"{names[head.variable]} \leq {dec.exact(head.threshold)}"
        trace.questions.append({"id": "weighted", "kind": "ad.weighted", "stepId": first_step.id, "answerType": "number", "prompt": text("ad.q.weighted.test", test=tex(test)), "decomposes": False})
        if len(_best([c.weighted for c in tree.candidates])) == 1:
            options = [{"id": str(i), "latex": rf"{names[c.variable]} \leq {dec.exact(c.threshold)}"} for i, c in enumerate(tree.candidates)]
            trace.questions.append({"id": "best", "kind": "ad.best", "stepId": first_step.id, "answerType": "choice", "prompt": text("ad.q.best.test"), "decomposes": False, "options": options})
    if prediction is not None:
        trace.questions.append({"id": "class", "kind": "ad.class", "stepId": prediction_step.id, "answerType": "choice", "prompt": text("ad.q.class", point=tex(given)), "decomposes": False,
                                "options": [{"id": str(k), "latex": _label(c)} for k, c in enumerate(problem.classes)]})


@register(PAGE)
def solve(input: dict, options: dict) -> dict:
    problem = _parse(input)
    dec = Decimals(options)
    echo = {key: input.get(key) for key in ("task", "criterion", "parent", "children", "second", "variables", "data", "observation") if input.get(key) is not None}
    trace = Trace(PAGE, echo, options.get("locale", "fr"))
    (_separations if problem.task == "separation" else _tree)(trace, dec, problem)
    trace.intro.append(callout("hors-programme", "ad.bonus"))
    return trace.to_dict()


# ---------------------------------------------------------------------------
# Practice: checking and generation
# ---------------------------------------------------------------------------

def _verdict(value: str, note: str | None = None, wrong: list[str] | None = None) -> dict:
    out: dict = {"verdict": value}
    if note:
        out["noteKey"] = note
        out["params"] = {}
    if wrong:
        out["wrong"] = wrong
    return out


@register_check(PAGE)
def check(kind: str, answer: dict, context: dict) -> dict:
    problem = _parse(context)
    criterion = problem.criterion
    separation = problem.task == "separation"
    tree = None if separation else _grow(problem, "N", list(range(len(problem.xs))), 0)
    counts = problem.parent if separation else tree.counts

    if kind in ("ad.root", "ad.weighted"):
        if kind == "ad.root":
            expected = impurity(counts, criterion)
        elif separation:
            expected = weighted(problem.splits[0], criterion)
        elif tree.candidates:
            expected = tree.candidates[0].weighted
        else:
            raise InvalidInput("ad.check.unknown", field="kind")
        dec = Decimals()
        verdict, _ = grade(dec, {"value": answer.get("value", "")}, {"value": expected}, field="value")
        if verdict != "incorrect":
            return _verdict(verdict, "ma.check.rounding" if verdict == "valid-alternative" else None)
        given = parse_number(_typed(answer.get("value")), field="value")
        other = "entropie" if criterion == "gini" else "gini"
        if kind == "ad.root" and dec.compare(given, impurity(counts, other)) == "correct":
            return _verdict(verdict, f"ad.check.root.other.{criterion}", ["value"])
        return _verdict(verdict, f"ad.check.{kind[3:]}.{criterion}" if kind == "ad.root" else "ad.check.weighted", ["value"])

    if kind == "ad.best":
        values = [weighted(s, criterion) for s in problem.splits] if separation else [c.weighted for c in tree.candidates]
        best = _best(values) if values else []
        if len(best) == 1:
            return _verdict("correct") if _typed(answer.get("choice")) == str(best[0]) else _verdict("incorrect", "ad.check.best")

    if kind == "ad.class" and not separation and problem.observation is not None:
        _, majority = _leaf(problem, tree)
        if len(majority) == 1:
            return _verdict("correct") if _typed(answer.get("choice")) == str(majority[0]) else _verdict("incorrect", "ad.check.class")

    raise InvalidInput("ad.check.unknown", field="kind")


@register_generate(PAGE)
def generate(level: int, seed: int) -> dict:
    """Level 1: one separation; level 2: two to compare; level 3: a tree on two variables. Classes are letters."""
    rng = random.Random(seed)
    criterion = "gini" if seed % 2 == 0 else "entropie"
    if level <= 2:
        while True:
            parent = [rng.randint(4, 9), rng.randint(4, 9)]
            splits = []
            for _ in range(level):
                left = [rng.randint(0, c) for c in parent]
                splits.append([[str(v) for v in left], [str(c - v) for c, v in zip(parent, left, strict=True)]])
            exercise = {"task": "separation", "criterion": criterion, "parent": [str(c) for c in parent], "children": splits[0]}
            if level == 2:
                exercise["second"] = splits[1]
            try:
                problem = _parse(exercise)
            except InvalidInput:
                continue
            values = [weighted(s, criterion) for s in problem.splits]
            if level == 1 or len(_best(values)) == 1:
                return exercise
    while True:
        rows = []
        for _ in range(8):
            a, b = rng.randint(1, 9), rng.randint(1, 9)
            label = "A" if a + b <= 10 else "B"
            rows.append([str(a), str(b), label])
        exercise = {"task": "arbre", "criterion": "gini", "variables": 2, "data": rows, "observation": [str(rng.randint(1, 9)), str(rng.randint(1, 9))]}
        if len({row[2] for row in rows}) < 2:
            continue
        problem = _parse(exercise)
        tree = _grow(problem, "N", list(range(8)), 0)
        if tree.split and len(_best([c.weighted for c in tree.candidates])) == 1 and len(_leaf(problem, tree)[1]) == 1:
            return exercise
