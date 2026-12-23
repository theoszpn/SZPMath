# The SZPMath engine without the interface

SZPMath's mathematics lives in a Python package, `core/szpmath_core`, built on SymPy. The interface is one caller of it among others: everything the app shows comes from one function that takes a JSON string and returns a JSON string. This document says how to call that function from another program, what it accepts and what it answers.

It describes the engine as released in v2.0.0 (protocol version 1). Every request and response below was produced by calling the engine; `core/tests/test_engine_api_doc.py` runs them again at every test run, so an example that stops being true fails the tests.

Nothing here is a network service. There is no server, no MCP endpoint and no AI connection in this repository (SPEC §6.1b). The last section lists what a connector would have to add.

## Calling the engine

```python
from szpmath_core import api

response_json = api.handle(request_json)   # str in, str out, never raises
```

- The package is not installed anywhere: put the `core/` folder on the Python path. From the repository, with [uv](https://docs.astral.sh/uv/) (which installs the pinned Python 3.14, SymPy 1.14 and mpmath 1.3):

  ```
  cd core
  uv run python -c "import json; from szpmath_core import api; print(api.handle(json.dumps({'type': 'versions', 'id': 1})))"
  ```

- `handle` never raises: a problem comes back as a response of type `error`.
- The engine keeps no state between calls. A solver is a pure function of its input and options; `check` receives the state it applies to; `generate` is a pure function of the level and the seed. Calls can be made in any order, and repeated.
- In the app the same function runs in a Web Worker under Pyodide (`app/src/engine/worker.ts`), which only forwards these strings. `app/src/engine/protocol.ts` is the typed definition of everything below, and `core/szpmath_core/trace/schema.json` is the JSON schema every trace is checked against in the core tests.

### Requests and responses

A request is a JSON object with a `type` (`solve`, `check`, `generate`, `preview` or `versions`) and an `id` of the caller's choice, which is copied into the response.

A response always carries `protocol` (the protocol version, `1`), `type` (`result` or `error`) and the request's `id`. A result has a `payload`; an error has a `kind` and a `messageKey` (see [Errors](#errors)).

<!-- example: versions -->
```json
{"type": "versions", "id": 1}
```

```json
{"protocol": 1, "type": "result", "id": 1, "payload": {"protocol": 1, "core": "2.0.0", "sympy": "1.14.0", "mpmath": "1.3.0"}}
```

A caller should check `protocol` and refuse a version it does not know. (Inside the app the worker adds the Pyodide version to this payload; the Python function does not know it.)

### Conventions of the data

- **Numbers are typed as text**, the way a student types them: `"3"`, `"-2"`, `"3/4"`, `"1,5"` or `"1.5"`. Expressions are text too: `"(x^2 - 3)*exp(x)"`, `"2x + 1"`, `"sqrt(x)"`, `"ln(x)"`. A constraint is `"5x + 3y = 90"`, `"x + y <= 8"`.
- **Mathematics comes back as LaTeX** (`latex` fields), written for KaTeX. `\htmlData{v=v5}{23}` wraps the part of a formula that shows the value `v5`: strip it, or use it to link the formula to the value.
- **Exact values**: every value of a trace has `exact`, the SymPy `srepr` of the exact object (`"Integer(23)"`, `"Rational(315, 31)"`), which `sympy.sympify` reads back. Decimal forms appear only as `approx`, already rounded and written the French way (`"10{,}161"`).
- **No sentence is ever returned.** A sentence is `{"key": …, "params": …}`: a key of the French locale files (`app/locales/fr/*.json`) and its parameters, each one `{"latex": …}`, `{"value": <id of a value>}` or `{"plain": …}`. See [Limits](#limits).

## `solve`: a problem solved step by step

`{"type": "solve", "id", "page", "input", "options"}`. `page` is a solver id from the [list below](#the-53-solvers); `input` is that page's input; `options` is optional: `rounding` (decimals of final results, default 2), `precision` (decimals of intermediate values on the pages that compute as on a calculator, default 4), `locale` (`"fr"`, the only one, used for the decimal comma).

The payload is a **trace**:

| Field | What it holds |
|---|---|
| `page`, `input` | The request, as understood |
| `phases` | The parts of the explanation, each with the locale key of its title |
| `intro` | Blocks that restate the problem |
| `steps` | The steps, in order. A step has an `id`, a `kind` (what it does, stable across inputs), its `phase`, a `title`, `blocks`, the ids of the `values` it produced, the glossary `concepts` it uses, and `parentId` / `children` when it details another step |
| `values` | Every number or expression shown, by id: `latex`, `exact`, `approx` when rounded, `role`, `producedBy` (the step that computed it, `null` for an input) and `derivation` (the LaTeX of the computation) |
| `conclusion` | Blocks that state the result |
| `summary` | The result in machine-readable form; its fields are the page's own |
| `questions` | The practice questions of this problem (see `check`) |
| `concepts` | The glossary ids used anywhere in the trace |

A block has a `type`: `paragraph`, `math`, `callout`, `result`, `rule`, `matrices`, `system`, `table`, `variation-table`, `plot`, `chart` or `tree`. Their fields are defined in `protocol.ts` and in the schema. A mathematical dead end (a singular matrix, an empty feasible region) is a normal trace whose conclusion says so, not an error.

A determinant of order 2. This response is complete except for three of the four entries of the matrix in `values`:

<!-- example: solve-determinant -->
```json
{"type": "solve", "id": 2, "page": "determinant", "input": {"matrix": [["3", "-2"], ["4", "5"]]}, "options": {"locale": "fr", "rounding": 2}}
```

```json
{
  "protocol": 1,
  "type": "result",
  "id": 2,
  "payload": {
    "page": "determinant",
    "input": {"matrix": [["3", "-2"], ["4", "5"]]},
    "phases": [{"id": "calcul", "titleKey": "determinant.phase.calcul"}],
    "intro": [
      {"type": "paragraph", "text": {"key": "determinant.intro", "params": {"n": {"plain": "2"}}}},
      {"type": "matrices", "items": [
        {"kind": "latex", "latex": "A ="},
        {"kind": "matrix", "rows": [["3", "-2"], ["4", "5"]], "delimiter": "paren", "cellValues": [["v1", "v2"], ["v3", "v4"]]}
      ]}
    ],
    "steps": [
      {
        "id": "s1",
        "kind": "determinant.compute",
        "phase": "calcul",
        "parentId": null,
        "children": [],
        "title": {"key": "determinant.step.order2", "params": {}},
        "blocks": [
          {"type": "paragraph", "text": {"key": "determinant.order2", "params": {}}},
          {"type": "matrices", "items": [
            {"kind": "latex", "latex": "\\det(A) ="},
            {"kind": "matrix", "rows": [["3", "-2"], ["4", "5"]], "delimiter": "bars", "cellValues": [["v1", "v2"], ["v3", "v4"]]}
          ]},
          {"type": "math", "latex": "\\det(A) = \\htmlData{v=v1}{3} \\times \\htmlData{v=v4}{5} - \\left(\\htmlData{v=v2}{-2}\\right) \\times \\htmlData{v=v3}{4} = \\htmlData{v=v5}{23}", "valueRefs": ["v5"]}
        ],
        "values": ["v5"],
        "concepts": ["determinant"]
      }
    ],
    "values": {
      "v1": {"id": "v1", "latex": "3", "exact": "Integer(3)", "role": "entry", "producedBy": null, "concepts": []},
      "v5": {"id": "v5", "latex": "23", "exact": "Integer(23)", "role": "determinant", "producedBy": "s1", "concepts": [], "derivation": "3 \\times 5 - \\left(-2\\right) \\times 4 = 23"},
      "…": "…"
    },
    "conclusion": [
      {"type": "result", "tone": "result", "text": {"key": "determinant.conclusion", "params": {"value": {"value": "v5"}}}},
      {"type": "callout", "tone": "remark", "text": {"key": "determinant.invertible", "params": {}}}
    ],
    "summary": {"order": 2, "determinant": "Integer(23)", "method": "order2", "line": ["col", 0]},
    "questions": [
      {"id": "value", "kind": "determinant.value", "stepId": "s1", "answerType": "expression", "prompt": {"key": "determinant.q.value", "params": {}}, "decomposes": false}
    ],
    "concepts": ["determinant"]
  }
}
```

In the examples of this document, `"…": "…"` inside an object means that other fields were left out, and `"…"` at the end of a list that it goes on.

A page of another module, with a table of data as input. The trace is about 9 kB; only its summary, its first question and one rounded value are shown:

<!-- example: solve-tendance-centrale -->
```json
{"type": "solve", "id": 3, "page": "tendance-centrale", "input": {"mode": "brute", "brute": [["9"], ["12"], ["7"], ["14"], ["12"]], "trim": ""}, "options": {"locale": "fr", "rounding": 3}}
```

```json
{
  "protocol": 1,
  "type": "result",
  "id": 3,
  "payload": {
    "page": "tendance-centrale",
    "summary": {"n": 5, "mode": ["12"], "median": "12", "mean": "54/5", "trimmed": "54/5", "geometric": "2*3**(4/5)*7**(2/5)", "harmonic": "315/31"},
    "questions": [
      {"id": "mode", "kind": "tc.mode", "stepId": "s2", "answerType": "choices", "decomposes": false, "prompt": {"key": "tc.q.mode", "params": {}},
       "options": [{"id": "0", "latex": "7"}, {"id": "1", "latex": "9"}, {"id": "2", "latex": "12"}, {"id": "3", "latex": "14"}]},
      "…"
    ],
    "values": {
      "v14": {"id": "v14", "latex": "10{,}161", "exact": "Rational(315, 31)", "approx": "10{,}161", "role": "mean", "producedBy": "s7", "concepts": ["moyenne-harmonique"],
              "derivation": "\\bar x_h = \\frac{5}{\\frac{1}{7} + \\frac{1}{9} + \\frac{2}{12} + \\frac{1}{14}} = \\frac{315}{31} \\approx 10{,}161"},
      "…": "…"
    },
    "…": "…"
  }
}
```

A derivative, with its tangent. The trace is about 16 kB; the summary and the outline of the steps are shown (step `s2` details step `s1`):

<!-- example: solve-derivation -->
```json
{"type": "solve", "id": 4, "page": "derivation", "input": {"f": "(x^2 - 3)*exp(x)", "a": "0", "definition": false}}
```

```json
{
  "protocol": 1,
  "type": "result",
  "id": 4,
  "payload": {
    "page": "derivation",
    "phases": [{"id": "derivative", "titleKey": "dr.phase.derivative"}, {"id": "tangent", "titleKey": "dr.phase.tangent"}],
    "steps": [
      {"id": "s1", "kind": "dr.derivative", "parentId": null, "children": ["s2"], "…": "…"},
      {"id": "s2", "kind": "diff.piece", "parentId": "s1", "…": "…"},
      {"id": "s3", "kind": "dr.rewrite", "parentId": null, "…": "…"},
      {"id": "s4", "kind": "dr.tangent", "parentId": null, "…": "…"}
    ],
    "summary": {
      "status": "ok",
      "derivative": "Add(Mul(Integer(2), Symbol('x', real=True), exp(Symbol('x', real=True))), Mul(Add(Pow(Symbol('x', real=True), Integer(2)), Integer(-3)), exp(Symbol('x', real=True))))",
      "tangent": "Add(Mul(Integer(-1), Integer(3), Symbol('x', real=True)), Integer(-3))"
    },
    "…": "…"
  }
}
```

## `check`: marking an answer

`{"type": "check", "id", "page", "kind", "answer", "context"}`.

- `kind` is the `kind` of a question of the trace (`questions[i].kind`).
- `context` is the state the answer applies to: the `input` of the trace. (One exception: `pivot-gauss` takes `{"matrix": <the input's matrix>}`.) The engine solves it again itself: it does not trust a result sent by the caller.
- `answer` has one shape per `answerType` of the question:

| `answerType` | `answer` |
|---|---|
| `expression`, `number` | `{"value": "23"}` |
| `expressions` | `{"values": {"<option id>": "…", …}}` |
| `choice` | `{"choice": "<option id>"}` |
| `choices` | `{"selected": ["<option id>", …]}` |
| `matrix` | `{"matrix": [["…", …], …]}`, of the question's `shape` |
| `row-operation`, `cell` | Used by `pivot-gauss` and a few others: see the page's check function and its tests |

The payload is a verdict: `verdict` is `correct`, `valid-alternative` (right, but not the course's way: `noteKey` says what the course would do) or `incorrect` (`noteKey` is a hint, and some pages add fields such as `wrong`, the ids of the wrong parts). Answers are compared as SymPy objects, never as text: `(x^2+2x-3)*exp(x)` is the derivative above, however it is written.

<!-- example: check-correct -->
```json
{"type": "check", "id": 5, "page": "determinant", "kind": "determinant.value", "answer": {"value": "23"}, "context": {"matrix": [["3", "-2"], ["4", "5"]]}}
```

```json
{"protocol": 1, "type": "result", "id": 5, "payload": {"verdict": "correct"}}
```

<!-- example: check-incorrect -->
```json
{"type": "check", "id": 6, "page": "determinant", "kind": "determinant.value", "answer": {"value": "7"}, "context": {"matrix": [["3", "-2"], ["4", "5"]]}}
```

```json
{"protocol": 1, "type": "result", "id": 6, "payload": {"verdict": "incorrect", "noteKey": "determinant.check.value", "params": {}, "wrong": ["value"]}}
```

<!-- example: check-expression -->
```json
{"type": "check", "id": 7, "page": "derivation", "kind": "dr.derivative", "answer": {"value": "(x^2+2x-3)*exp(x)"}, "context": {"f": "(x^2 - 3)*exp(x)", "a": "0", "definition": false}}
```

```json
{"protocol": 1, "type": "result", "id": 7, "payload": {"verdict": "correct"}}
```

<!-- example: check-choices -->
```json
{"type": "check", "id": 8, "page": "tendance-centrale", "kind": "tc.mode", "answer": {"selected": ["2"]}, "context": {"mode": "brute", "brute": [["9"], ["12"], ["7"], ["14"], ["12"]], "trim": ""}}
```

```json
{"protocol": 1, "type": "result", "id": 8, "payload": {"verdict": "correct"}}
```

A number typed as a decimal is accepted when it is the exact value rounded (`"10,8"` and `"54/5"` are both the mean above).

## `generate`: a new exercise

`{"type": "generate", "id", "page", "level", "seed"}`. `level` is 1 (direct application), 2 (examination level) or 3 (harder); it defaults to 1. Send only these three: another level is not refused, and what comes back depends on the page (an exercise of some level, or an `internal` error). `seed` is any integer, default 0. The same page, level and seed always give the same exercise.

The payload is an **input** of that page: send it to `solve` to get its solution and its questions. "Three similar exercises" are three calls with three seeds.

<!-- example: generate-determinant -->
```json
{"type": "generate", "id": 9, "page": "determinant", "level": 1, "seed": 7}
```

```json
{"protocol": 1, "type": "result", "id": 9, "payload": {"matrix": [["1", "1"], ["-4", "-2"]]}}
```

<!-- example: generate-lagrange -->
```json
{"type": "generate", "id": 10, "page": "lagrange", "level": 2, "seed": 5}
```

```json
{"protocol": 1, "type": "result", "id": 10, "payload": {"f": "3x*y", "constraint": "5x + 3y = 90", "convention": "plus", "positive": true, "…": "…"}}
```

## `preview`: reading one field

`{"type": "preview", "id", "kind", "text", "variables"}` parses one piece of typed text and answers its LaTeX, or why it cannot be read. `kind` is `number`, `entry` (a matrix entry: a number or a parameter), `expression`, `equation` or `relation`; `variables` lists the names allowed in an expression. It is the cheapest way to validate what a user typed before a `solve`.

<!-- example: preview-ok -->
```json
{"type": "preview", "id": 11, "kind": "expression", "text": "ln(x) + 1,5", "variables": ["x"]}
```

```json
{"protocol": 1, "type": "result", "id": 11, "payload": {"ok": true, "latex": "\\ln{\\left(x \\right)} + 1{,}5"}}
```

<!-- example: preview-unknown-name -->
```json
{"type": "preview", "id": 12, "kind": "expression", "text": "foo(x)", "variables": ["x"]}
```

```json
{"protocol": 1, "type": "result", "id": 12, "payload": {"ok": false, "messageKey": "input.error.unknown_name", "params": {"name": "foo"}}}
```

A text that cannot be read is a result with `ok: false`, not an error response.

## Errors

An error response has `type: "error"`, the request's `id` (or `null` when the request could not be read), a `kind`, a `messageKey` and `params`.

| `kind` | Meaning | What to do |
|---|---|---|
| `invalid-input` | The request is well formed but its mathematical content cannot be used: a field that cannot be read, a matrix that is not square, an answer left empty. `field` says where (`"matrix.0.1"` is row 0, column 1 of `matrix`, counted from 0) | Show the message to the person and let them correct the field. In practice mode this is "answer to review", not a wrong answer |
| `invalid-request` | The request itself is malformed: not JSON, no `type`, unknown `type`, unknown `page`, a missing `page` or `input`. `params.detail` says which, in English | A bug of the caller |
| `internal` | An exception inside the engine. `params.detail` is a Python traceback | A bug of the engine, or one of the malformed requests listed under [Limits](#limits). Do not show the traceback to a student |

<!-- example: error-invalid-input -->
```json
{"type": "solve", "id": 13, "page": "determinant", "input": {"matrix": [["1", "x+"], ["2", "3"]]}}
```

```json
{"protocol": 1, "type": "error", "id": 13, "kind": "invalid-input", "messageKey": "input.error.syntax", "field": "matrix.0.1", "params": {}}
```

<!-- example: error-not-square -->
```json
{"type": "solve", "id": 14, "page": "determinant", "input": {"matrix": [["1", "2", "3"], ["2", "3", "4"]]}}
```

```json
{"protocol": 1, "type": "error", "id": 14, "kind": "invalid-input", "messageKey": "matrix.error.not_square", "field": "matrix", "params": {}}
```

<!-- example: error-unreadable-answer -->
```json
{"type": "check", "id": 15, "page": "determinant", "kind": "determinant.value", "answer": {"value": "2+"}, "context": {"matrix": [["3", "-2"], ["4", "5"]]}}
```

```json
{"protocol": 1, "type": "error", "id": 15, "kind": "invalid-input", "messageKey": "input.error.syntax", "field": "value", "params": {}}
```

<!-- example: error-unknown-page -->
```json
{"type": "solve", "id": 16, "page": "nope", "input": {}}
```

```json
{"protocol": 1, "type": "error", "id": 16, "kind": "invalid-request", "messageKey": "engine.error.invalid-request", "params": {"detail": "unknown page: nope"}}
```

<!-- example: error-internal -->
```json
{"type": "check", "id": 17, "page": "determinant", "answer": {"value": "23"}, "context": {"matrix": [["3", "-2"], ["4", "5"]]}}
```

```json
{"protocol": 1, "type": "error", "id": 17, "kind": "internal", "messageKey": "engine.error.internal", "params": {"detail": "…"}}
```

(The last request has no `kind`: see the first item of [Limits](#limits).)

## The 53 solvers

One solver per page of the app, under the page's id. For each of them:

- **the input** is read at the top of the page's `solve` function, in `core/szpmath_core/solvers/<module folder>/<file>.py` (the file is the id with `-` written `_`);
- **real inputs** are the built-in examples of the page, `app/content/fr/examples/<id>.json` (each entry has an `input`), and what `generate` returns;
- **the questions and the answers** are in the same file (`check` and the `questions` of the trace), and exercised in `core/tests/test_<file>.py`;
- **the summary** is the page's own: read it from a trace.

Every page has `solve`. Every page except `traceur` and `transformations` (the two visual pages) has `check` and `generate`.

| Module (folder) | Solver ids |
|---|---|
| Algèbre linéaire (`algebre`) | `calcul-matriciel`, `pivot-gauss`, `determinant`, `inverse`, `cramer`, `sous-espaces`, `familles-vecteurs`, `applications-lineaires`, `diagonalisation`, `transformations` |
| Analyse (`analyse`) | `traceur`, `derivation`, `etude-fonction`, `convexite`, `limites`, `continuite`, `integrales`, `descente-gradient`, `plusieurs-variables`, `points-critiques` |
| Statistique descriptive (`stat_descriptive`) | `tableaux-graphiques`, `tendance-centrale`, `dispersion`, `forme`, `correlation-regression` |
| Probabilités (`probabilites`) | `denombrement`, `variable-discrete`, `lois-discretes`, `lois-continues`, `khi2-student-fisher`, `moyenne-echantillon` |
| Statistique inférentielle (`stat_inferentielle`) | `estimation`, `tests-conformite`, `deux-echantillons`, `normalite`, `khi2-adequation`, `khi2-independance`, `anova` |
| Optimisation (`optimisation`) | `modelisation`, `programmation-lineaire`, `prix-fictifs`, `sans-contrainte`, `descente-gradient-2d`, `lagrange` |
| Modèles d'apprentissage (`modeles_apprentissage`) | `regression-simple`, `regression-multiple`, `qualite-modeles`, `inference-regression`, `matrice-confusion`, `regression-logistique`, `descente-gradient-logistique`, `bayes-naif`, `arbres-decision` |

The scope of each page (what it solves, which method it follows, what is outside the course) is in `SPEC.md` §11 and §12.

## Limits

- **Some malformed requests answer `internal` instead of `invalid-request`**: a `check` without `kind`, a `check` or `generate` on `traceur` or `transformations`, a `preview` without `text`, on some pages a `generate` with a level other than 1, 2 or 3. The response is still well formed. An unknown `kind` of `preview` is read as a number.
- **The shapes of `input`, `answer`, `context` and `summary` are per page and have no schema.** Only the trace has one. The sources are those listed above; a connector needs them written down (see below).
- **`summary` is not uniform**: some pages write exact values as SymPy `srepr` (`"Integer(23)"`), others as plain SymPy text (`"54/5"`). The values of the trace (`values[id].exact`) are always `srepr`.
- **Locale keys, not text.** Titles, sentences, hints and error messages are keys of `app/locales/fr/*.json`, with templates such as `{{name}}`, `{{name|one|many}}` (the word that agrees with a count) and `[[shown text|concept-id]]`; glossary entries are in `app/content/fr/glossary/`. The engine does not read these files: a caller that wants French sentences must resolve the keys itself (the app does it in `app/src/i18n/`). French is the only locale.
- **Exactness.** Computation is exact (rationals, radicals, symbolic parameters). Decimals appear only where the course works with decimals: the statistics, probability and learning-model pages round as on a calculator (`precision` for intermediate values, `rounding` for results) and say so in the trace; quantiles of the Student, khi-deux and Fisher laws are computed numerically with mpmath. A typed decimal (`"1,5"`) is read as the exact fraction.
- **Performance.** Importing the engine and its solvers takes 2 to 3 seconds natively (about 4 seconds in the app, under Pyodide); after that a solve takes from under a millisecond to a few hundred milliseconds, natively, depending on the page. There is no time limit inside the engine: an input far from a course exercise (a function SymPy struggles to integrate, for example) can take long, and the caller must set its own timeout.
- **One call at a time.** `handle` is synchronous and not written for threads; run one engine per process.
- **No command-line, stdio or HTTP entry point.** Only the Python function.
- **Drawings are data.** `plot`, `chart` and `tree` blocks give coordinates for the app's own renderer; there is no image output.
- **Stability.** `protocol` changes when a request or a response changes shape incompatibly. Step kinds, question kinds, roles and locale keys are stable identifiers within a version of the app, but they are not covered by the protocol number: a new version of a page may add or rename some.

## What is missing for a connector

The future "SZP connector" (one MCP server shared by the author's SZP apps, in a separate project) would let an AI ask the engine to solve, check and generate, and explain the result in its own words. The engine already gives it pure functions, exact results, provenance for every value and a marking that does not trust the caller. What it does not give, and what that project would have to add or ask for here:

1. **A process to talk to.** A small wrapper that reads requests and writes responses (stdio or a local socket), keeps the engine warm, and enforces a timeout per request.
2. **A machine-readable catalogue of the pages**: for each solver id, its title, what it solves, and a JSON schema of its `input`, of each question's `answer`, of its `context` and of its `summary`. Today this is spread over the solver files, the examples and the tests.
3. **Text from keys.** A resolver of `{"key", "params"}` into French sentences, outside the browser (the locale files and the template syntax are simple, but the only implementation is the app's TypeScript), and access to the glossary entries. Without it the AI sees keys such as `determinant.order2`.
4. **A plain rendering of a trace**: the steps as Markdown with LaTeX, `\htmlData` removed, drawings described or dropped. An AI should not receive 60 kB of layout data to explain a Lagrangian.
5. **From a sentence to an input.** "Solve this system" has to become `{"matrix": …, "rhs": …}` for `pivot-gauss`. `preview` validates one field; nothing maps a free statement to a page and its input. That is the connector's job, helped by the catalogue.
6. **Strict request validation**, so that every malformed request is `invalid-request` (the cases under Limits), and `internal` errors without a traceback for callers that are not developers.
7. **Uniform summaries** (one writing of exact values), if results are to be consumed without reading the trace.
8. **Packaging.** The engine is a folder inside this repository, not an installable package with a version of its own that another project could depend on.
9. **A stated compatibility policy** for step kinds, question kinds and locale keys across versions of SZPMath.

None of this is built, and SPEC §6.1b rules that finished work is not refactored for it: SZPMath works fully on its own, offline.
