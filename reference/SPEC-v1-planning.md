# SZPMath v2 — Feature Specification

**Status:** approved feature scope. Technical stack not yet chosen (see §14).
**Audience:** Claude Code, working in the SZPMath repository.
**Author:** Théo Szappanyos.
**Predecessor:** SZPMath Alpha v1.0 (PySide6, ~9,570 LOC, 27 page modules). v2 is a
ground-up rewrite. No v1 code is carried over. v1 remains the reference for
*mathematical content and pedagogy only*.

---

## 1. Purpose and audience

SZPMath is a free, open-source, offline desktop application that helps first-year
AI & Data Science students learn the mathematics taught in their course. The
users are the author's classmates, working through exercises of the kind found in
`reference/exam_2025.pdf`: 3×3 linear systems, small integer coefficients, done
by hand under exam conditions.

The application is not a calculator that shows its work. It is a tool that makes
a derivation **inspectable** and **practisable**. Every number in an explanation
knows where it came from, and every step can be turned into a question.

### Non-goals for v2

- No user accounts, no server, no sync. All state is local.
- No web version (planned for v3; see §14 for the constraint this places on v2).
- No English localisation (but see §12 — the mechanism is built, only French
  content is written).
- No monetisation, no premium tier. This is free and open source.

---

## 2. Scope of v2.0

**In scope:**

1. The application shell: dashboard, module submenus, sidebar, theming, design
   system.
2. One fully realised page: **Gauss / Gauss-Jordan linear system solver.**
3. The trace engine that page runs on.
4. The three renderers of a trace: main explanation, inspector, practice mode.
5. Glossary (~10 concepts, Gauss-related).
6. Cross-page input history.
7. Export of the main explanation to PNG and PDF.

**Explicitly deferred to later versions:** the other 26 pages of v1 (matrix
calculator, Cramer, vector spaces, diagonalisation, 2D/3D visualisation, all of
calculus, all of probability, all of statistics). Their v1 implementations are
the functional reference when their turn comes.

The Gauss page is the pilot. Every abstraction built for it must be built to
serve the other pages, but must not be *generalised speculatively* — build for
Gauss, refactor when the second page arrives.

---

## 3. The central architectural principle

In v1, computation and narration happened in the same pass and the narration was
appended to a rich-text widget as HTML strings. There are 192 such calls across
the v1 codebase. The structure of the reasoning existed briefly in local
variables and was discarded.

**In v2, solving produces a data structure, never text.** A solver returns a
`Trace`. Renderers turn a `Trace` into a scrollable explanation, or into an
inspector panel, or into a sequence of practice questions. No renderer may
contain mathematical logic, and no solver may contain presentation logic or
user-facing strings.

Two consequences that must be respected from the first commit:

- **A trace is generatable from arbitrary state, not only from the user's
  original input.** Practice mode accepts mathematically valid answers that
  differ from the reference method, and must then continue from the student's
  matrix. `solve(matrix, method)` must be a pure function with no hidden
  dependence on where the matrix came from.
- **Provenance is recursive.** Every displayed value carries a reference to the
  step that produced it, all the way down to raw arithmetic. The inspector and
  practice mode both descend this structure. Children may be computed lazily,
  but the link must exist at every level.

---

## 4. Data model

Names below are indicative; adapt to the chosen language's conventions but keep
the shape.

### 4.1 Value

Every mathematical quantity that appears anywhere in a trace.

| Field | Meaning |
|---|---|
| `id` | Unique within the trace. |
| `expr` | The exact SymPy expression. Never a float, never a string. |
| `display` | Structured render hint (see §4.4), not pre-rendered markup. |
| `produced_by` | `id` of the step that computed this value, or `null` for user input. |
| `role` | `pivot`, `coefficient`, `multiplier`, `rhs`, `determinant`, `result`, `parameter`, … |
| `concepts` | Glossary concept ids relevant to this value. |

### 4.2 Step

| Field | Meaning |
|---|---|
| `id` | Unique within the trace. |
| `kind` | One of the nine kinds in §5. |
| `phase` | `echelonnement` or `remontee`. |
| `parent_id` | `null` for top-level steps. |
| `children` | Sub-steps. May be lazily generated. |
| `state_before` | Augmented matrix `[A\|B]` before this step. |
| `state_after` | After. Identical to `state_before` for pure-judgment steps. |
| `narration` | Token list (§4.4). |
| `values` | Values introduced by this step. |
| `concepts` | Glossary concept ids. |
| `question` | A `Question` (§4.3), or `null` if this step is not askable. |

### 4.3 Question

| Field | Meaning |
|---|---|
| `answer_type` | `matrix`, `row_operation`, `expression`, `choice`, `cell_selection`. |
| `prompt_key` | i18n key, with interpolation parameters. |
| `expected` | The reference answer, as a SymPy object or structured operation. |
| `accepts_alternatives` | Whether mathematically valid non-reference answers are accepted (§8.3). |
| `decomposes_to` | Step ids to ask instead when this question is answered wrongly. |

### 4.4 Narration tokens

Narration is **never** a string containing markup. It is an ordered list of
tokens:

- `{type: "text", key: "...", params: {...}}` — i18n key, resolved at render time.
- `{type: "value", value_id: "..."}` — renders the value, clickable, styled as
  interactive.
- `{type: "concept", concept_id: "..."}` — renders the term, clickable, styled as
  interactive.
- `{type: "math", expr: ...}` — inline notation that is not itself interactive.
- `{type: "matrix", matrix_ref: ..., highlight: {...}}` — a matrix, with optional
  highlighted row/column/cell.

This token list is what makes clickable provenance possible, and it is what
makes translation possible. Both features die if narration is ever flattened to
markup inside the solver.

---

## 5. The Gauss solver: step catalogue

The reference method is the one taught in the author's course. Fidelity to it
matters: the explanation must match what the teacher expects on an exam.

### Échelonnement phase

**1. `pivot_choice`** *(judgment)*
Among nonzero entries at or below row `h` in column `k`, select the pivot.
- **Gauss:** smallest absolute value, to keep integer arithmetic.
- **Gauss-Jordan:** largest absolute value, for numerical stability.
- **Symbolic entries:** prefer numeric candidates. Only choose a symbolic pivot
  if no numeric candidate exists, and when doing so, emit a narration token
  stating that the pivot is assumed nonzero. *(v1 bug: `abs()` on a symbolic
  entry raises. Handle this explicitly.)*
- Askable as `cell_selection` or `choice`.

**2. `row_swap`** *(computation)*
`Lₕ ↔ Lₚ`. Only emitted when `p ≠ h`.
- The justification narration must reference the pivot value **as it was before
  the swap**. *(v1 bug: it reads `M[h,k]` after `row_swap` has already run.)*
- Askable as `matrix` or `row_operation`.

**3. `normalization`** *(computation, Gauss-Jordan only)*
`Lₕ ← Lₕ / p` so the pivot becomes 1. Skipped when `p == 1`.

**4. `elimination`** *(computation)*
For each target row `i` with `M[i,k] ≠ 0`:
- **Gauss:** `Lᵢ ← p·Lᵢ − t·Lₕ` where `p` is the pivot and `t = M[i,k]`. This
  form is deliberate: it avoids fractions. When `p == 1` the narration should say
  simply that `t·Lₕ` is subtracted, without mentioning the multiplication.
- **Gauss-Jordan:** `Lᵢ ← Lᵢ − t·Lₕ`, applied to *all* rows, not only those below.
- Askable as `row_operation` or `matrix`.

**5. `column_skip`** *(judgment)*
No usable pivot in column `k`; advance `k` without advancing `h`.
- **v1 does this silently.** In v2 it must emit a step, because it is exactly
  where rank deficiency becomes visible and it is a common source of student
  confusion.

### Remontée phase

**6. `pivot_classification`** *(judgment)*
Identify which columns carry pivots and which are free. Emits the rank.
- Askable as `choice`.

**7. `parametrization`** *(judgment)*
Each free variable `xⱼ` becomes a parameter `k₁, k₂, …` ranging over ℝ.

**8. `compatibility_check`** *(judgment)*
A zero row with nonzero right-hand side means the system has no solution — the
trace terminates here with that conclusion. A fully zero row is a redundant
equation and is reported as such.

**9. `back_substitution`** *(computation)*
For pivot row `r` with pivot column `p`:
`xₚ = (bᵣ − Σⱼ₌ₚ₊₁ mᵣⱼ·xⱼ) / mᵣₚ`, then substitute already-known solutions and
simplify.
- Askable as `expression`. Answers are frequently parametric (`x₁ = 2 − 3k₁`).

### Conclusion

A terminal node holding the solution set: unique solution, parametric family
(with dimension), or empty.

---

## 6. Main explanation renderer

The primary surface. Not step-gated — the full derivation renders at once and
the student scrolls. (Step-gating is practice mode's job; forcing clicks in
normal mode adds friction without pedagogical benefit.)

- Renders the trace top to bottom from narration tokens.
- `value` and `concept` tokens are visually marked as interactive. Use a single
  consistent treatment — an underline plus a subtle colour shift — not one colour
  per role. Colour inside explanations is allowed and useful (highlighting the
  active pivot row, the column being eliminated); colour in the surrounding chrome
  is not (§11).
- Matrices render with the current pivot cell, row, or column highlighted as the
  step dictates.
- Clicking any interactive token opens the inspector (§7).
- Phase headings (`Échelonnement`, `Remontée`, `Conclusion`) and per-step
  separators give the scroll structure.

---

## 7. Inspector panel

A floating panel, draggable anywhere within the window and resizable. The only
free-floating element in the application.

- Opens on click of a `value` or `concept` token.
- For a **value**: shows the step that produced it — the operation, its inputs,
  its result, and the relevant concepts.
- For a **concept**: shows the glossary entry (§9).
- Content inside the inspector is itself interactive. Clicking a value there
  **replaces** the panel content and pushes onto a navigation stack.
- Header carries a back button (active when the stack is non-empty) and a close
  button.
- Position and size persist within a session. Panel must stay within window
  bounds on resize.

---

## 8. Practice mode

A toggle on the page. When on, the explanation zone renders questions instead of
the derivation. Answers are entered inline, directly beneath each question, and
the correction appears beneath the answer. There is no separate panel, modal, or
page for practice mode.

### 8.1 Structure: adaptive (approach C)

Practice mode asks **checkpoint-level questions** by default — roughly three or
four per exercise, matching how exam work is actually assessed:

1. Give the row-echelon form of `[A|B]`.
2. Identify the pivot and free variables (equivalently, the rank).
3. Give the solution set.

When an answer is **wrong**, that checkpoint decomposes into its constituent
steps (§5) and those are asked instead, one at a time, until the student is back
on track. Correct answers stay fast; wrong answers open up exactly where the
difficulty is.

This decomposition is the same recursive descent the inspector performs. Build
it once.

### 8.2 Implementation order

Week one ships **checkpoint questions only**, with every `Question` object
already carrying its `decomposes_to` links. The decomposition behaviour drops in
afterwards without touching the data model.

### 8.3 Marking policy: validity, plus a conformity note

For **row operations and pivot choices** — any mathematically valid answer is
marked correct. If it differs from the reference method, the correction adds a
note naming what the course method would do and why:

> Correct. La méthode vue en cours utiliserait ici `L₂ ← 2L₂ − 3L₁`, ce qui
> évite les fractions.

When a valid non-reference answer is accepted, **the trace is regenerated from
the student's resulting matrix** and practice continues from there. The exam
(`Exercice 3`) explicitly asks students to solve a system by two different
methods, so marking a valid alternative route as wrong would contradict the
course itself.

For **final values** — determinants, solutions, rank — equality is required.

### 8.4 Answer checking

Never compare strings. Parse the student's input to a SymPy object and test
`simplify(student - expected) == 0`. Otherwise `1/2`, `0.5` and `2/4` score as
three different answers.

Validity checking for a row operation `Lᵢ ← α·Lᵢ + β·Lⱼ` requires `α ≠ 0` and
`i ≠ j`, plus verifying the student's claimed resulting matrix matches applying
their own stated operation.

### 8.5 Input widgets

- **matrix** — the same grid component used for input (§10).
- **row_operation** — text field accepting `L2 <- 2L2 - 3L1`, `L₂ ← 2L₂ − 3L₁`,
  and reasonable variants. Requires a small dedicated parser. This is the only
  genuinely new input component.
- **expression** — SymPy-parsed field, must accept parameters `k₁, k₂, …`.
- **choice** — buttons.
- **cell_selection** — click a cell in the displayed matrix.

---

## 9. Glossary

Roughly 10 concepts for the Gauss page: pivot, échelonnement, matrice augmentée,
opération élémentaire, variable libre, paramètre, rang, système incompatible,
système échelonné réduit, substitution arrière.

Each entry has:
- a short definition, always shown;
- an expandable detailed description with a worked example, behind a button.

Content is authored by hand from the course material, in French. Store it as
data (JSON or equivalent), not in code. Entries are reachable from the inspector
and from a dedicated glossary page on the dashboard.

---

## 10. Shell, navigation, and input

### 10.1 Navigation

Three levels:

1. **Dashboard (home).** Cards for the four modules, plus cards for settings,
   glossary, and practice statistics. No sidebar, no top bar.
2. **Module submenu.** Cards for that module's pages. Sidebar appears, showing a
   menu button at top and the four modules.
3. **Page.** Sidebar remains.

The v1 top bar of page tabs is removed. Page switching within a module happens
through the submenu or a dropdown, not a row of seven tabs.

**Sidebar behaviour:** collapsible via an arrow control on the sidebar itself.
When collapsed, moving the cursor to the left edge of the window reveals an
arrow; clicking it slides the sidebar back in.

### 10.2 Page layout

A page is two containers: **input zone** (matrix entry, method selector, action
buttons) and **output zone** (explanation or practice). The divider between them
is draggable to resize. No free-form panel rearrangement — the inspector is the
only floating element.

### 10.3 Matrix input component

One component, used everywhere. v1's failure mode was five copies of
`NumericDelegate` and four variants of `matrix_to_html`; this must not recur.

- Accepts exact rationals and symbolic entries (`3`, `-2/3`, `sqrt(2)`, `a`).
  Students should be able to type what they would write on an exam.
- Dimension controls, up to 8×8. Practical target is 3×3 and 4×4 — those must
  feel instant.
- Invalid entries are flagged inline, not on submit.

### 10.4 Input history

Cross-page, persisted locally.

- A history button sits next to every input field.
- It opens a scrollable floating element (not a page), listing that user's past
  entries **filtered by field type** — matrix history for a matrix field,
  expression history for an expression field.
- Each entry displays the page it was originally entered on.
- Clicking an entry loads it into the field.

Layout persistence across restarts is not required.

---

## 11. Design system

Reference points: macOS and iOS, and the Notion desktop app. What this means
concretely:

- **Restraint in chrome, expressiveness in content.** Few colours in the
  interface itself. No gradients, no decorative shadows, no accent colour per
  module. Colour is reserved for the explanation content, where it carries
  meaning.
- **Motion is the personality.** Smooth hover transitions, page-change
  transitions, loading states where computation takes real time. Motion should be
  quick and subtle; nothing that makes the user wait for an animation.
- **Avoid two failure modes:** the saturated, dated density of existing
  mathematical software, and the over-decorated look of generated interfaces.
  When uncertain, remove something.
- **Light and dark themes**, light by default, switchable in settings.

Implement as **design tokens** — colour, spacing, radius, type scale, motion
duration and easing — defined in exactly one place, consumed everywhere. No
hard-coded hex value may appear in a component. (v1 had 190 `setStyleSheet`
calls with inline colours.)

A shared component library is a first-class deliverable, not a by-product:
button, matrix input, panel, card, dropdown, toggle, field, history popover. The
Gauss page must be assembled entirely from it.

---

## 12. Internationalisation

**v2 ships French only.** The mechanism is built anyway.

- No user-facing string appears in code. All strings live in locale resource
  files, referenced by key. This includes every word of every narration token.
- Because narration is tokenised (§4.4), translating it later is a matter of
  translating keys, not re-authoring HTML.
- Number and notation formatting goes through a locale-aware layer from the
  start — decimal separator, interval notation — even though only one locale
  exists today.

The cost of doing this now is roughly an hour. The cost of retrofitting it onto
192 embedded HTML f-strings is what v1 demonstrated.

---

## 13. Export

The main explanation exports to **PNG or PDF**, user's choice. Export renders
the full derivation, not the visible viewport. Practice mode sessions are out of
scope for export in v2.

---

## 14. Technical stack

### 14.1 Decision

| Layer | Choice |
|---|---|
| Mathematical core | Python + SymPy, running under **Pyodide** (CPython compiled to WebAssembly) in a **Web Worker** |
| Interface | **React** + **Vite**, plain JavaScript (not TypeScript) |
| Desktop shell | **Tauri v2**, added late in the build (see §15) |
| Storage | Browser storage APIs in the web build; Tauri store on desktop, behind one storage abstraction |
| Distribution | Static site (GitHub Pages) **and** Tauri installers, from the same build |

### 14.2 Why

- **SymPy must run in the shipped product.** Exact rationals, symbolic entries,
  and fidelity to the taught derivation all require it; no JavaScript equivalent
  exists.
- **The interface must be web technology.** Clickable narration tokens (§4.4) and
  the inspector need a document model. v1's native-widget approach could not
  provide per-token interaction without reimplementing one.
- **Pyodide removes the process boundary.** The alternatives (Tauri or Electron
  with a PyInstaller sidecar) require compiling the Python core to a binary,
  spawning it, supervising it, and debugging across two processes. Pyodide has
  none of that, and the Web Worker boundary *structurally enforces* the
  serialisation invariant in §3 — the UI cannot reach into the solver even by
  accident.
- **The v3 web version becomes the same artifact**, hosted as static files. Not a
  port, not a shared core with two frontends.
- **Performance is a non-issue at this scale.** Matrices are capped at 8×8 with a
  practical target of 3×3 and 4×4. SymPy under WebAssembly is several times
  slower than native, which is invisible on problems this size.
- **React** is the most widely used framework, which serves the author's stated
  learning goal, and its state-in/view-out model maps directly onto the
  one-trace/three-renderers architecture of this application.
- **JavaScript, not TypeScript.** The author is learning React, npm, Vite and
  Pyodide simultaneously within 35 hours. TypeScript can be adopted later without
  architectural change.

### 14.3 Binding technical requirements

- **Pyodide assets must be bundled locally, not fetched from a CDN.** The
  application is offline-first. A default Pyodide setup loads the runtime and
  SymPy over the network; this must be configured away. Verify by running the
  built application with networking disabled.
- **First-load cost must be handled in the UI.** Loading the Pyodide runtime plus
  SymPy takes a few seconds on first launch. This is what §11's loading animation
  is for. Subsequent launches are cached. Never block the interface on it — the
  shell and navigation must render while the core initialises.
- **The worker protocol is the architectural seam.** The UI sends
  `{matrix, method}` and receives a serialised `Trace`. Nothing else crosses.
  Keep the message schema versioned and documented.
- **The author has not used Node, npm, or any JS framework before.** Scaffolding
  steps should be performed and briefly explained, not assumed.

### 14.4 Distribution

Unsigned installers trigger Windows SmartScreen and macOS Gatekeeper warnings.
Code signing is out of budget. Therefore the **hosted static build is the primary
distribution channel** for classmates — a URL, no install, no warning — and the
Tauri installers are the offline option. Both come from the same build.

---

## 15. Build order

Budget: ~35 hours, roughly 5 hours a day for 7 days. This is tight; the ordering
below is by consequence-of-getting-it-wrong, not by visibility.

Development happens in the browser via `npm run dev`, which is the fastest
iteration loop available. The Tauri wrapper is deliberately late: with Pyodide it
is a packaging step, not a prerequisite, so it must not consume day one.

| Day | Deliverable |
|---|---|
| 1 | Repo setup, Vite + React scaffolding, Pyodide loading in a worker with SymPy available and bundled locally, `CLAUDE.md`, design tokens. |
| 2 | Shell: dashboard, module submenu, sidebar with collapse behaviour, theming, page transitions. First shared components. |
| 3 | Trace engine (Python): data model, échelonnement steps 1–5, unit tests run natively with pytest. |
| 4 | Remontée steps 6–9, conclusion, trace regeneration from arbitrary state. Worker protocol finalised. |
| 5 | Main explanation renderer, matrix input component, tokenised narration end to end. |
| 6 | Inspector with navigation stack; glossary content and rendering. |
| 7 | Practice mode at checkpoint level; buffer. |

The Python core is tested with **pytest running natively**, not through Pyodide.
It is ordinary Python; the WebAssembly runtime is a delivery mechanism, not a
test target. Only the worker protocol needs testing in the browser.

Deferred beyond the week, in priority order: practice-mode decomposition, input
history, export, animation polish, remaining pages.

**Testing.** The solver is pure and must have unit tests from day three: a
unique-solution system, a system with one free variable, a system with two, an
incompatible system, a system requiring a column skip, a system with symbolic
entries, and the 3×3 system from `reference/exam_2025.pdf` Exercise 3 in both
methods. These tests are the safety net for every later refactor.

---

## 16. Carried-over defects to avoid

From v1, verified in the source:

- `modules/statisitcs/` is misspelled and the typo propagated into imports.
- Silent column skip during échelonnement (no explanation emitted).
- Row-swap justification reads the pivot value *after* the swap has occurred.
- `abs()` applied to symbolic matrix entries during pivot selection raises.
- Cramer's determinant explanation prints a sub-determinant as a bare number
  with no derivation, so the "detailed calculation" explains nothing when the
  expansion collapses to a single term. The recursive trace model exists to make
  this class of failure structurally impossible.

---

## 17. Open questions

- Whether practice statistics are stored per-page, per-concept, or both — deferred
  until practice mode exists.
- Whether to adopt TypeScript once the author is comfortable with React (§14.2).
- Whether the Tauri wrapper lands in week one or week two, decided on day six
  against actual progress.

---

## How to use this document

Read it fully before writing code. Then write `CLAUDE.md` at the repository root
capturing the stack, the commands to run and test, and the invariants in §3 —
those are the rules most likely to be violated by a well-meaning change months
from now. v1 had a `GEMINI.md` documenting one module's conventions; that
instinct was right, and per-module context files are worth adding as the app
grows past one page.

When any instruction here conflicts with what seems easier at the keyboard, the
document wins or the document changes. It does not get quietly ignored.
