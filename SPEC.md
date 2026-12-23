# SZPMath v2 — Specification

**Status:** approved plan for the v2.0 build (planning closed 2026-12-11).
**Audience:** Claude Code, building autonomously in this repository. The author will not read the code.
**Author of the product:** Théo Szappanyos.
**Predecessors:** v1 (PySide6, archived in `reference/v1/`, tag `v1.0-alpha`) and the earlier planning spec `reference/SPEC-v1-planning.md`. No v1 code is reused. v1 is the reference for mathematics and pedagogy; the earlier spec is the origin of the trace model, the inspector and practice mode, which this document keeps and generalises.

How to use this document: read §1–§7 once, then work from `PROGRESS.md` and the milestone in §14 you are on. §12 (page specifications) and §11 (mathematical conventions) are reference sections: read only the entries you are building. When an instruction here conflicts with what seems easier, the document wins or the document is changed in the same commit. It is never quietly ignored.

---

## 1. Product

SZPMath is a free, open-source, offline desktop application that helps students of an AI & Data Science programme learn the mathematics of their courses. Primary users are the author's class (second year); first-year students use it too. The interface is in French.

It is not a calculator that shows its work. It makes a derivation **inspectable** and **practisable**: every number in an explanation knows where it came from, every key word opens its explanation, and every step can be turned into a question. Explanations follow the methods the teachers teach, because that is what is expected in exams.

Non-goals for v2.0: accounts, sync, telemetry, monetisation, English content (the mechanism exists, only French is written), a published web version (the web build must work, but is not deployed), second-year pages (declared in the curriculum registry, built later).

## 2. Scope and curriculum

### 2.1 Scope of v2.0

Thirty-eight pages in five modules: every v1 page rebuilt to the new standard, plus the ten first-year pages v1 lacked. Around them: the shell, the trace engine, the three renderers (explanation, inspector, practice), glossary, formula sheets, search, favourites and recents, input history, typed copy and paste, export to PNG and PDF, practice statistics, settings, Windows and macOS installers.

Since 2026-12-11 the two second-year modules are in scope too and are built first (§14): `optimisation` (six pages, specified in §12.6) and `modeles-apprentissage` (nine pages, specified in §12.7).

### 2.2 Curriculum registry

One data file (`app/src/curriculum/registry.ts`) declares every module and page: id, module, title key, year (1 or 2), labels (`hors-programme`, `bonus`), status (`built` or `planned`), search keywords. Navigation, home, search and statistics read only this file. The year is data only: **the interface never filters or groups by year**. Modules with no built page are hidden.

Sources: `ALG`, `CALC`, `S1`, `S2`, `OPT`, `ML` are the digests in `reference/digests/` (local, git-ignored). † = content outside the course (label "Hors programme"). ◆ = bonus chapter (label "Bonus").

**Module `algebre` — Algèbre linéaire** (hue violet)

| Page id | Title | v1 source | Digest |
|---|---|---|---|
| `calcul-matriciel` | Calcul matriciel | `algebra/matrix_calc.py` | ALG §2 |
| `pivot-gauss` | Systèmes linéaires : pivot de Gauss | `algebra/system_gauss.py` | ALG §3 |
| `determinant` | Déterminant | `algebra/cramer_solver.py` | ALG §4 |
| `inverse` | Inverse d'une matrice | `algebra/cramer_solver.py` | ALG §3 (M2.3), §4 |
| `cramer` | Formules de Cramer | `algebra/cramer_solver.py` | ALG §4 |
| `sous-espaces` | Sous-espaces vectoriels | `algebra/vector_spaces.py` | ALG §5 |
| `familles-vecteurs` | Familles de vecteurs | `algebra/vector_spaces.py` | ALG §5 |
| `applications-lineaires` ◆ | Applications linéaires | new | ALG §6 |
| `diagonalisation` | Diagonalisation | `algebra/diagonalisation.py` | ALG §7 |
| `transformations` | Transformations linéaires 2D / 3D | `algebra/visualisation_2d.py`, `_3d.py` | — |

**Module `analyse` — Analyse** (hue orange)

| Page id | Title | v1 source | Digest |
|---|---|---|---|
| `traceur` | Traceur de courbes | `calculus/function_plotter.py` | — |
| `derivation` | Dérivation | `calculus/derivatives.py` | CALC §2 |
| `etude-fonction` | Étude de fonction | `calculus/derivatives.py` | CALC §2 (M6, M7) |
| `convexite` | Convexité | `calculus/derivatives.py` | CALC §4 |
| `limites` | Limites | `calculus/limits_continuity.py` | CALC §5 |
| `continuite` | Continuité | `calculus/limits_continuity.py` | CALC §6 |
| `integrales` † | Intégrales | `calculus/integrals.py` | CALC §7 |
| `descente-gradient` | Descente de gradient et méthode de Newton | new | CALC §2 (M8, M9), §3 (M21) |
| `plusieurs-variables` | Fonctions de plusieurs variables | new | CALC §3 |
| `points-critiques` | Points critiques et hessienne | new | CALC §3 (M13–M15, M18, M20), §4 |

**Module `stat-descriptive` — Statistique descriptive** (hue green)

| Page id | Title | v1 source | Digest |
|---|---|---|---|
| `tableaux-graphiques` | Tableaux et graphiques | `statisitcs/descriptives.py` | S1 §3 |
| `tendance-centrale` | Tendance centrale | `statisitcs/descriptives.py` | S1 §3, §4, §6 |
| `dispersion` | Dispersion | `statisitcs/descriptives.py` | S1 §3, §4 |
| `forme` | Forme | `statisitcs/descriptives.py` | S1 §4, S2 §2.4 |
| `correlation-regression` | Corrélation et régression linéaire | `statisitcs/test_correlation.py` | S2 §2.5 |

**Module `probabilites` — Probabilités** (hue fuchsia)

| Page id | Title | v1 source | Digest |
|---|---|---|---|
| `denombrement` | Dénombrement | `probas/anal_combinaison.py` | S1 §5 |
| `variable-discrete` | Variable aléatoire discrète | new | S1 §5 (M5.1, M5.2) |
| `lois-discretes` | Lois discrètes | `probas/discrete_laws.py` | S1 §5 |
| `lois-continues` | Lois continues | `probas/continuous_laws.py` | S1 §5, S2 §2.11 |
| `khi2-student-fisher` | Lois du khi-deux, de Student et de Fisher | new | S2 §2.1, §2.8 |
| `moyenne-echantillon` | Moyenne d'échantillon et TLC | new | S2 §2.2 (M-04.1) |

**Module `stat-inferentielle` — Statistique inférentielle** (hue teal)

| Page id | Title | v1 source | Digest |
|---|---|---|---|
| `estimation` | Estimation et intervalles de confiance | `statisitcs/estimations.py` | S2 §2.2, §2.8 |
| `tests-conformite` | Tests de conformité | new | S2 §2.3 |
| `deux-echantillons` | Comparaison de deux échantillons | new | S2 §2.3, §2.7, §2.9 |
| `normalite` | Tests de normalité | `statisitcs/testnormalite.py` | S2 §2.4 |
| `khi2-adequation` | Khi-deux d'adéquation | `statisitcs/test_adequation.py` | S2 §2.6 |
| `khi2-independance` | Khi-deux d'indépendance et d'homogénéité | `test_independance.py`, `test_homogeneite.py` | S2 §2.6 |
| `anova` | ANOVA à un facteur | new | S2 §2.7 |

**Module `optimisation` — Optimisation** (hue amber, year 2)

| Page id | Title | v1 source | Digest |
|---|---|---|---|
| `modelisation` | Modélisation | new | OPT §2 (M1), §4 (M9) |
| `programmation-lineaire` | Programmation linéaire | new | OPT §2 (M2), §4 (M9), §5 (M13), §7 |
| `prix-fictifs` | Prix fictifs et sensibilité | new | OPT §4 (M10, M11), §5 (M13) |
| `sans-contrainte` | Optimisation sans contrainte | new | OPT §3 (M5, M6), §7 |
| `descente-gradient-2d` | Descente de gradient à deux variables | new | OPT §7 (M19) |
| `lagrange` | Multiplicateurs de Lagrange | new | OPT §3 (M7), §4 (M12), §5 (M14), §7 |

**Module `modeles-apprentissage` — Modèles d'apprentissage** (hue rose, year 2)

| Page id | Title | v1 source | Digest |
|---|---|---|---|
| `regression-simple` | Régression linéaire simple | new | ML §2, §6 (M23) |
| `regression-multiple` | Régression multiple : méthode matricielle | new | ML §3, §5, §6 (M26), §12 |
| `qualite-modeles` | Qualité et comparaison de modèles | new | ML §6 (M27, M29), §12 |
| `inference-regression` ◆ | Inférence en régression | new | ML §4, §6 (M24, M25) |
| `matrice-confusion` | Matrice de confusion et métriques | new | ML §7, §9 (M31) |
| `regression-logistique` | Régression logistique | new | ML §8, §9 (M30–M35), §12 |
| `descente-gradient-logistique` | Descente de gradient logistique | new | ML §9 (M33), §12 |
| `bayes-naif` ◆ | Classification bayésienne naïve | new | ML §10 |
| `arbres-decision` ◆ | Arbres de décision | new | ML §11 |

## 3. The central architectural principle

**Solving produces data, never text.** A solver returns a `Trace`. Renderers turn a `Trace` into a scrollable explanation, an inspector panel, or a sequence of practice questions. No renderer contains mathematical logic. No solver contains presentation logic or user-facing strings.

Consequences that hold from the first commit:

- **Solvers are pure functions.** `solve(page, input, options)` depends on nothing else. Practice mode accepts valid answers that differ from the reference method and continues from the student's state, so a trace must be generatable from any valid state.
- **Provenance is recursive.** Every displayed value references the step that produced it, down to raw arithmetic. The inspector and practice mode both walk this structure.
- **Narration is tokens, not markup.** This is what makes clickable provenance and translation possible.
- **The UI cannot reach into the solver.** The engine runs in a Web Worker and exchanges only versioned JSON messages.

## 4. Technical stack

Every choice was re-evaluated for this build. Hard constraints: exact rational and symbolic mathematics, fully offline, desktop first, easy to install, a web version later from the same code.

| Layer | Choice |
|---|---|
| Mathematical core | Python 3.14 + SymPy 1.14 (with mpmath 1.3), package `szpmath_core`, running under **Pyodide 314** in a **Web Worker** |
| Interface | **React 19 + TypeScript (strict) + Vite** |
| Styling | CSS Modules over design tokens (CSS custom properties) |
| Math rendering | KaTeX, fonts bundled |
| Animation | ReactBits components (TS + CSS variants) with their dependencies (`gsap`, `motion`) |
| Charts | Own SVG chart components on `d3-scale`, `d3-shape`, `d3-contour`; the function plotter is the plane drawing with pan, zoom and a readout; 3D drawn by our own `Scene` component (an SVG projection the reader turns by dragging), not `three`: the scenes are a few dozen segments and faces, and SVG keeps them on the design tokens, light and testable |
| Icons, fonts | Lucide icons; Inter Variable; all bundled |
| State, routing | Zustand; React Router with hash routing |
| Storage | localStorage for settings, favourites, recents and layout (Zustand `persist`); IndexedDB for input history and practice results; both behind `state/` and `platform/storage` |
| Desktop shell | **Electron**, packaged with electron-builder (Windows NSIS per-user installer; macOS dmg for arm64 and x64) |
| Tests | pytest + hypothesis (core, native); Vitest (UI); Playwright (end to end, driving the packaged Electron app and the web build) |
| Package management | npm workspaces; `uv` for the Python dev environment (Python 3.14, pinned) |

Why:

- **SymPy must run in the shipped product**, and the web version must reuse it. Pyodide gives one runtime for desktop and web, with no second process to build, ship and supervise. The worker boundary enforces §3 structurally.
- **No SciPy.** Normal, Student, khi-deux and Fisher distribution functions and quantiles are implemented in the core on mpmath special functions. SciPy under Pyodide would add tens of megabytes and seconds of load time. SciPy is a dev-only dependency used to cross-check these functions in native tests.
- **TypeScript** because nobody will read the code: the compiler is the reviewer, especially for the engine protocol and the trace types.
- **Electron instead of Tauri** (a change from the earlier spec). Classmates use Windows and Mac; the build machine is Windows and nothing can be checked visually on a Mac. Electron renders with the same Chromium on both, Playwright can drive the real packaged app for acceptance checks, and no extra toolchain is needed. The cost is a larger download (128 MB installer measured at milestone 1).
- **Function plotting is sampled by the core.** `traceur` sends its window to the engine, which samples the curves and finds roots, extrema and intersections; the interface only moves what it has during a gesture and asks again when it ends. No expression is evaluated in TypeScript.

Binding requirements:

- **Everything is bundled.** Pyodide runtime, SymPy and mpmath (pinned versions, fetched once at setup), `szpmath_core`, fonts. At run time the app makes no network request except the optional update check (§8.11).
- **Python code ships as precompiled bytecode archives** (`deps.zip`, `core.zip`), imported in place with zipimport. This cut engine start-up from about 13 s to under 4 s at milestone 1. The bytecode must be built by the same Python minor version as Pyodide's interpreter; `scripts/build_engine_assets.py` refuses to run otherwise, and `core/.python-version` pins it.
- **The app is served from a custom `app://` protocol in Electron**, not `file://`, so WebAssembly streaming, module workers and fetch behave as on the web.
- **The shell never waits for the engine.** Navigation renders immediately; the engine warms up in the background; pages show an engine-loading state until it is ready.
- **Electron security defaults:** context isolation on, node integration off, a strict Content Security Policy, a minimal preload API (`platform` functions only).
- **The engine protocol is versioned** and its message types are defined once in TypeScript and mirrored by a JSON Schema that the Python tests validate against.

## 5. Repository layout

```
SPEC.md  CLAUDE.md  PROGRESS.md  README.md  README.fr.md  LICENSE
app/                      Vite + React + TypeScript
  src/design/             tokens.css (the only place raw values live), themes
  src/components/         shared component library (§9.6)
  src/vendor/react-bits/  copied ReactBits components + their LICENSE
  src/shell/              sidebar, top bar, routes, home, search
  src/curriculum/         registry.ts
  src/engine/             worker, client, protocol types
  src/trace/              sentence renderer, explanation renderer, inspector host, formula sheets, practice/
  src/pages/<module>/<page>/   page definition (§7), found from the folder; usePageState, useSolve
  src/state/              settings store (localStorage), hooks over the local records
  tests/                  unit tests of the pure UI helpers (Vitest)
  src/platform/           storage, export, clipboard, updates: web and desktop implementations
  src/i18n/               key resolution, number and notation formatting
  locales/fr/             all French strings, one file per module plus shared files; every file is loaded
  content/fr/             glossary/ (every file is loaded), formulas/<page>.json, examples/<page>.json
core/                     Python package szpmath_core + tests
  szpmath_core/trace/     data model, builders, schema
  szpmath_core/solvers/<module>/<page>.py   found and registered from the folder
  szpmath_core/numeric/   distributions, rounding
  szpmath_core/printing/  LaTeX printer, expression tree serialiser
desktop/                  Electron main, preload, builder config, icons
e2e/                      Playwright tests and helpers
scripts/                  fetch-python-deps, build_engine_assets, build-icon, lint-tokens, lint-i18n, lint-concepts
docs/                     gallery and page screenshots produced by milestones
reference/                v1 archive and earlier spec (committed); courses, digests, fixtures (git-ignored)
```

## 6. Engine

### 6.1 Protocol (version 1)

Defined once in `app/src/engine/protocol.ts` and mirrored by `core/szpmath_core/api.py`. Requests from UI to worker, each with an `id`: `init`, `solve {page, input, options}`, `preview {kind, text, variables}` (live rendering of a field as it is typed), `check {page, kind, answer, context}`, `generate {page, level, seed}`. Responses: `ready {versions, timings}`, `result {id, payload}`, `error {id, kind, messageKey, field?, params}`. Every response also carries `protocol` (the protocol version). `options` always carries `locale` and `rounding`. Errors are of three kinds: `invalid-input` (a field-level problem, with the field path such as `matrix.2.3`), `invalid-request` (the request itself is malformed: not JSON, unknown type or page, missing field) and `internal` (a bug: shown as a generic error state, the input kept).

Traces are computed whole: a 4×5 system solves in a few milliseconds, so steps are never fetched lazily. If a later page needs it, lazy children are a deliberate addition to this section.

A mathematical dead end is never an error. A non-invertible matrix, an incompatible system or an inapplicable test is a result, and its trace explains why.

### 6.1b The engine without the interface, and the future SZP connector

The author will later build a separate project, the "SZP connector": one MCP server shared by all his SZP apps (SZPMath, SZPFlow and others), letting an AI use SZPMath's engine ("solve this system step by step", "check my answer", "give me three similar exercises"). SymPy does the mathematics; the AI only explains. **Nothing of it is built in this repository**: no MCP server, no AI connection, no network. SZPMath must always work fully on its own, offline.

Standing rule: the engine stays usable without the interface. `api.handle(request_json)` is the single entry point: plain JSON in and out, a `protocol` version on every response, and errors with a `kind` (`invalid-input`, `invalid-request`, `internal`) and a `messageKey`. Finished work is not refactored for the connector. `docs/ENGINE_API.md`, written after the v2.0.0 release, documents the requests, the responses, the limits and what a connector still lacks; `core/tests/test_engine_api_doc.py` runs every example of it, so a change to the engine that makes the document false fails the core tests.

### 6.2 Trace

```
Trace   { page, input (echo), phases[{id, titleKey}], intro: Block[], steps[], values{}, conclusion: Block[],
          summary{} (machine-readable result, used by check and tests), questions[], concepts[] }
Step    { id, kind, phase, parentId, children[], title?: Text, blocks[], values[], concepts[], collapsed?, after?, data? }
Value   { id, latex, exact (serialised), approx?, derivation? (LaTeX of the computation), role,
          producedBy (step id | null for input), concepts[] }
Question{ id, kind, stepId (the step that corrects it), answerType, prompt: Text, options?, decomposes }
```

- `kind` is namespaced by solver (`gauss.pivot_choice`). `role` is a small shared vocabulary (`pivot`, `coefficient`, `multiplier`, `rhs`, `determinant`, `result`, `parameter`, `statistic`, `critical-value`, `p-value`, …); each role has a label `role.<name>` in the locale.
- Exact values are never floats. `approx` is produced by the core's rounding layer, never by the UI. In the modules that compute on a calculator (`modeles-apprentissage`), a value is shown in decimal writing (`latex` is the decimal, exact or rounded; `approx` is present when it is rounded) while `exact` keeps the exact SymPy object: `methods/decimales.py`. The options of a `solve` carry two numbers of decimals: `rounding` for final results (2 by default) and `precision` for intermediate values and probabilities (4 by default).
- Top-level steps are numbered and titled. A child step that has a title renders inside its parent as a foldable detail, folded from the start when `collapsed` is set (minors of minors, cofactors); a child without a title is provenance only, reached through the inspector. Titled children are shown after the blocks of their parent, unless the child says where it belongs: `after` is the number of blocks of its parent written before it (`step.child(kind, here=True)`), so that a detail that leads to a result is read before that result (the elimination nested in another page's step).
- The schema is `core/szpmath_core/trace/schema.json`; every core test validates its traces against it.

### 6.3 Blocks and sentences

A step's content is an ordered list of typed blocks. Renderers map block types to shared components; adding a block type is a deliberate change to this section, to the schema and to `protocol.ts`.

Blocks built so far: `paragraph {text}`, `math {latex, valueRefs}`, `system {matrix, brace}` (a linear system at one moment in both writings, with highlights, row notes and the value behind each entry), `matrices {items}` (a line of matrices and notation such as `A × B = C` or `det(A) = |…|`; each matrix has parentheses or determinant bars, highlights and the value behind each entry), `callout {tone, text}` (remark, alternative method, warning, tip, hors-programme note), `result {tone, text}`, `rule {nameKey, latex}` (a named formula or theorem being applied). `table {head, rows, highlight}` (cells are notation, with clickable values, or words of the locale; whole rows can be highlighted), `plot {titleKey, window, xLabel, yLabel, region, lines, contours, arrows, points}` (a drawing of the plane: a shaded polygon, lines `a x + b y = c` with a short name and a legend entry, level curves of a function sampled on a grid, arrows, named points that open the inspector on a value). Positions in a `plot` are screen geometry: decimal numbers computed from the exact values, never read back as results. The drawings of an explanation stay in view while it is scrolled (a setting, on by default): in a column of their own beside the text when the explanation is wide enough, above the text otherwise, where the drawing is limited in height and can be folded to one line. With several drawings, the one shown is that of the step being read (the last one whose step has been reached; two arrows go from one to the other). A `plot` with `pin: false` only belongs to its step and is never pinned (the decision curve of a test). Printing and export put every drawing back in its step. Constraint lines of one drawing each take their own colour (six, in a fixed order, checked for colour-blind readers in both themes), shared with their name and their legend entry. A `plot` also draws graphs of functions (`curves`, up to four colour roles, branches never joined) and may have tangent and asymptote lines. `variation-table {variable, signLabel, funcLabel, points, intervals}` is the tableau de variations or of convexity: abscissas (plain, zero, forbidden with a limit on each side, bound) and, between them, a sign and a shape (up, down, convex, concave, or outside the domain). `chart {kind, titleKey, xKey, yKey, …}` is a statistical drawing of the descriptive statistics pages: bars, histogram, pie, cumulative curve (staircase for a discrete variable, with the graphical reading of the median), box plot, scatter plot with a fitted line or curve; like a `plot`, its positions are screen geometry. Bars may carry a second series (`compare`, `seriesKeys`: observed against expected counts, drawn side by side on one scale with a legend). A `plot` whose `yLabel` is empty is a number line: no numbers on the y axis; a window that starts at `x ≥ 0` gets extra room on the left for the y numbers. `tree {titleKey, nodes}` is a drawn tree (the decision tree): each node has an `id`, its `parent` (null for the root, parents listed before their children), a `name`, the `lines` of its box and optionally what is written on the `branch` that leads to it (cells as in a `table`: notation with clickable values, or words of the locale), `leaf`, and `marked` on the path being followed; it scrolls inside its own box when it is wide. To come with the page that needs it: `figure`.

A sentence (`Text`) is `{key, params}`. The key names a French template in `app/locales/fr/`; each parameter is typed: `{latex}` (notation), `{value}` (the id of a value: rendered as a clickable chip that opens the inspector) or `{plain}` (a word or a count). The template decides the words and their order:

- `{{name}}` is replaced by the parameter of that name;
- `[[shown text|concept-id]]` makes the shown text a link to a glossary entry;
- a `count` parameter below two selects the template `<key>.one` when it exists;
- `{{name|one|many}}` writes the word `one` when the parameter `name` is below two, `many` otherwise (the number itself is `{{name}}`), so that several counts of one sentence agree each with its own.

A `hors-programme` callout of a page labelled Bonus shows the label "Bonus".

Content files (glossary entries, formula sheets) use the same link syntax, plus `$…$` for inline mathematics. Inside block-level LaTeX, a value is wrapped so the renderer can make it clickable (`\htmlData{v=<id>}{…}` with KaTeX `trust` limited to that command).

No parameter and no block ever contains French text or HTML.

### 6.4 Practice interface

- `questions` on a trace are the **checkpoints** of that page (three or four, matching how exam work is assessed), each pointing at the step that corrects it. A question with `decomposes: true` can be taken step by step: the page provides a guide that asks for one elementary action at a time through `check`.
- `check(kind, answer, context)` returns `{verdict: correct | valid-alternative | incorrect, noteKey?, params?}` plus fields specific to the kind (for a row operation: `nextState`, its LaTeX, the operation as written, and whether the system is now echelonné). `context` is the state the answer applies to, so a valid alternative continues from the student's own state. Answers are parsed to SymPy objects and compared mathematically, never as strings. An answer that cannot be read is an `invalid-input` error, shown inline and not counted as an attempt.
- `generate` returns an input for the page at a given level (`1` direct application, `2` exam level, `3` harder), reproducible from `seed`. Generators produce the sizes and coefficient ranges seen in the real tests, and aim for answers a student can reach by hand.

### 6.5 Printing and formatting

The core owns mathematical notation: one LaTeX printer with French conventions (decimal comma, intervals `]a ; b[`, `\ln`, transpose notation, row operations `L_2 \leftarrow L_2 - 2L_1`). The UI owns only plain numbers in non-mathematical places (statistics page), through `i18n/format`.

## 7. Page contract

A page is added by providing exactly these. Solvers, pages, strings, glossary files and formula sheets are found from their folders, so no shared file is edited except the one registry line:

1. **Solver** `core/szpmath_core/solvers/<module>/<page>.py`: `solve` registered with `@register`, and where applicable `check` (`@register_check`) and `generate` (`@register_generate`), under the page id.
2. **Page definition** `app/src/pages/<module>/<page>/index.tsx` (default export): a `SolverPage` given the page's fields (built from shared input components such as `MatrixField`), its examples and its practice options; a guide component if a question decomposes; optional figure components. `SolverPage` owns everything common to pages: input memory, the engine call and its states, examples, inspector, formula sheet, export, history, new exercises.
3. **Strings** in `app/locales/fr/` for every key the solver emits and every label the page shows, the page's sentence in `purpose.json` and its search words in `search.json`.
4. **Content**: glossary entries for its concepts (`content/fr/glossary/`), two to four original built-in examples (`content/fr/examples/<page>.json`), a formula sheet if the page has one (`content/fr/formulas/<page>.json`).
5. **Registry entry**: `ready: true` on the page's line in `app/src/curriculum/registry.ts`.
6. **Tests**: core tests (§13.1) and one end-to-end test file `e2e/tests/web.<page>.spec.ts`.

The step-by-step checklist is in `CLAUDE.md` ("How to add a page").

Page types (layout in §9.4): `solver` (most pages), `visual` (`traceur`, `transformations`), `data` (statistics pages whose input is a data table; same layout as `solver` with a wider default input zone).

## 8. Features around the trace

### 8.1 Explanation renderer
The full derivation renders at once and scrolls; it is not step-gated. Phase headings and step separators give the structure. At the top of the explanation the result is stated first (the conclusion's `result` blocks, with a formula written right under one). Below it an outline lists the phases and the conclusion on one line that never wraps (it scrolls sideways), marks the part being read and scrolls to one on click; the outline stays in view while scrolling (above a pinned drawing both scroll away with the text). Both are absent from exports, practice mode and visual pages. Values and concepts are marked as interactive with one consistent treatment (underline plus the module tint). Highlight colours inside explanations are fixed roles (§9.2), identical in every module. Each explanation states the method it uses and, where the teacher accepts another, mentions it in a `callout`.

### 8.2 Inspector
A floating panel, draggable and resizable, **confined to the content area** (it never covers the sidebar or the top bar, and stays in bounds when the window resizes). It opens when a value or a concept is clicked. For a value: the step that produced it, its inputs and the relevant concepts. For a concept: the glossary entry. Content inside is itself interactive: clicking replaces the content and pushes onto a navigation stack with a back button. Position and size persist for the session. When it opens on a value or a word that it would cover, it slides below it, above it or beside it so that what it explains stays visible. Switching to practice mode closes it. That values and words can be clicked is shown once, by the guided tour (§8.12), not written on every page.

### 8.3 Practice mode
A switch in the page header (`Explication` / `Entraînement`). In practice mode the output zone shows questions with inline answer fields and inline corrections; there is no separate screen. The statement stays in view at the top while the answers scroll, with small matrices and a height of its own past which it scrolls. After a validation the verdict is brought into view. Structure: checkpoint questions first; a wrong answer decomposes into its steps, asked one at a time, until the student is back on track (the practice stepper shows progress; the next question unlocks once the current one is answered, corrected or worked through). Marking: any mathematically valid row operation, pivot choice or method step is correct; when it differs from the reference, the correction adds a note naming what the course method would do and why. Final values (determinant, solution, statistic, decision) must be equal. A `Nouvel exercice` button generates a problem at the chosen level. Every `solver` and `data` page has practice mode; `visual` pages do not.

An answer already judged for a question, given again (spaces and the order of ticked options aside), shows its verdict and is not counted a second time. Once `Voir la correction` has been used, the question is locked: its answer can no longer be changed or validated.

An answer the engine cannot read (empty, incomplete, a matrix left blank) is not an attempt: it is tagged `Réponse à revoir` with what is wrong, never `Incorrect`, and is not counted.

Answer widgets: matrix grid, row-operation field (accepts `L2 <- 2L2 - 3L1`, `L₂ ← 2L₂ − 3L₁` and close variants), expression field, number field, choice buttons, cell selection in a displayed matrix or table.

### 8.4 Glossary
Entries are data (`content/fr/glossary/*.json`): id, term, module, short definition, detailed explanation with a worked example, related concepts. The pages that use a concept are not written by hand: they are read at build time from what each page owns (the links of its strings, examples and formula sheet, and the concepts its solver attaches to steps; `virtual:concept-pages` in `app/vite.config.ts`). Reachable from every `concept` token, from search, and from the Glossaire page, which lists every entry, filters by module, gives each entry an address (`#/glossaire/<id>`) and lists the pages that use it. **Every key word used in an explanation must be a concept with an entry**: this is the author's main requirement and is checked by a lint (§13.3). Entries are written from the digests in original wording.

### 8.5 Formula sheets
Pages with reference tables (dérivées usuelles, primitives, lois, tables of quantiles) expose them behind a `Formulaire` button in the page header, opening a side sheet. They are not always visible. Formula sheets are data and are searchable.

### 8.6 Inputs: history, copy, paste
Next to every input: `Historique` (a popover listing past entries of that field type across all pages, each showing the page it came from), `Copier`, `Coller`. The clipboard is typed: matrix, vector, data table, expression. Copy also writes a plain-text form to the system clipboard (tab-separated for matrices and tables), and paste accepts that form, so tables paste from and to Excel. System inputs also carry the display switch `Matrice` / `Accolade` (§11.1).

### 8.7 Symbol palette
Expression fields accept plain text (`x^2/exp(x)`, `sqrt`, `ln`, `pi`, comma or point as decimal separator, implicit multiplication `2x`, the signs `√ π ∞ × ÷ ² ³`) and show a live rendered preview. Two numbers separated only by a space are refused (thousands are typed without one), a division by zero is named, `√` covers a number, a letter, `|…|` or a parenthesis, and an error never names a word the student did not type. A small palette lists every accepted symbol and inserts its plain-text form (power, root, fraction, π, e, ln, exp, trigonometric functions, absolute value, ∞, comparison signs where relevant). Invalid input is flagged inline as it is typed, never on submit.

### 8.8 Search, favourites, recents
The sidebar search box (`Ctrl+K` focuses it) searches pages, modules, glossary terms and formula sheets from a local index built from the registry and the content files. Results are grouped by kind (pages, modules, glossary, formula sheets), accents and case are ignored, and the arrows and `Entrée` walk through every group. A page result also says what the page does, in its one sentence (`purpose.<module>.<id>`). Besides its title and its subject, a page is found by the verbs and everyday words a student would type (`résoudre`, `inverser`, `dériver`; `keywords.<module>.<id>` in `app/locales/fr/search.json`); little words (`le`, `de`, `un`) are ignored, and a match on a title or on these words ranks above one found only in a sentence. A glossary result opens its entry; a formula-sheet result opens its page with the sheet shown (`?formulaire=1`, removed when the sheet closes). A star in the page header adds the page to `Favoris`. `Récents` lists the last visited pages.

### 8.9 Export
The explanation exports to PNG or PDF: the full derivation, not the visible viewport, always in the light theme, with the page title and the input (the system as given opens every explanation). The same print stylesheet serves `Ctrl+P`. Desktop uses Electron's print-to-PDF and saves through a native dialog; the web build uses the browser's print path and a download for the image. Practice sessions are not exported.

### 8.10 Practice statistics
Stored locally per attempt: page, question kind, concepts, verdict, whether it needed decomposition, whether it is the first answer given to its question, date. The Statistiques page shows: success rate per module and per page, first-try rate, weakest concepts (with links to their glossary entries and pages), activity over the last weeks, recent sessions. Numbers animate once with Count Up. No streaks, no goals.

Definitions (`app/src/state/statistics.ts`, pure and unit-tested): *success* is the share of answers marked correct or valid; *first-try rate* is the share of questions answered correctly at their first answer, without help; the *trend* of a page compares its last ten answers with the ten before (at least four on each side; more than ten points of difference is a rise or a fall); a *concept to review* has at least three answers and less than 80 % of success; *activity* counts answers per week over eight weeks, weeks starting on Monday; a *session* is a run of answers on one page with less than half an hour between two answers. `Effacer les résultats` asks for confirmation and erases the practice results only. The home page uses the same functions for the progress of each module and for its suggestion: the weakest practised page first, then a page opened recently but never practised, then the next unpractised page of the module last worked on.

### 8.11 Updates
When online, the desktop app asks the GitHub Releases API for the latest version at most once a day and shows a discreet notice with a link if a newer one exists. Never blocking, never automatic, silent when offline.

How: the page never makes the request (its content security policy forbids it). It asks the shell through the bridge (`latestVersion`), and the main process fetches one fixed address, `https://api.github.com/repos/theoszpn/SZPMath/releases/latest`, at most once per launch; pre-releases are not "latest". The shell's request filter lets through that address only, and only for the main process; everything else is still refused and recorded. The page keeps the date of the last check (stamped when it asks, so a failed check is not retried the same day), compares versions in semantic-versioning order, and shows the notice on the home page: a line with a button that opens the releases page in the system browser (a fixed address too) and a button to stop announcing that version. `Réglages > Mises à jour` turns the check off (on by default); the row exists only in the desktop app. The web build has no bridge and never checks. Tests: `desktop.offline.spec.ts` asserts that no request is refused, that the only one let through is that address, at most once per launch, and none when the setting is off; `web.finish.spec.ts` tests the notice with a stand-in bridge.

### 8.12 Welcome and guided tour
**Welcome.** On the first launch (the stored state does not say `welcomeSeen: true`; anything else there, or a state from before the welcome existed, counts as not seen) a welcome covers the whole window in the application's own style (`shell/welcome/`): the mark, the step count with a row of marks, one question per step, `Passer` always there, `Retour` and `Continuer` (`Terminer` on the last step). Steps: the theme (`Système`, `Clair`, `Sombre`, as tiles with a miniature of the application drawn in that theme); the writing of systems (augmented matrix or brace, each tile showing the same small system written that way); rounding (decimals of approximate values and of probabilities, each beside a sample rewritten at once); and, in the desktop app only, the update check (§8.11), the one setting that concerns the network. These are the application's real settings (§9.4): every choice is stored and applied at once, and the same controls stay in Réglages. There is no language step: the interface exists in French only. Finishing or skipping stores `welcomeSeen`; `Terminer` then starts the guided tour, `Passer` and `Échap` open nothing. Keyboard: each step starts on its choice, the arrows move it, `Entrée` goes on (a button keeps its own `Entrée`), `Échap` skips, `Tab` stays inside, and the application's shortcuts wait; it is a modal dialog with a name. `Revoir l'accueil` in Réglages shows it again. `Tout effacer` clears `welcomeSeen`, and the welcome then comes at the next launch, not at once. Preferences are asked here and not in the installer, whose pages could only be drawn with classic Windows controls (§8.13).

**Guided tour.** The tour is given on a real page, `pivot-gauss`, with its first built-in example solved by the engine, and points at real elements one at a time: the window is dimmed except for what the step shows, which is ringed, and a bubble beside it carries a title, one or two sentences, the step count, `Passer la visite`, `Précédent` and `Suivant` (`Terminer` at the end). Nine steps: a value (the tour clicks it and the inspector really opens), a key word (its glossary entry opens), practice mode (the page really switches to it and shows its first question), the examples, the input history, the formula sheet, the export, the search and its shortcut, and Réglages, where the shortcuts are listed and the tour can be replayed. It is started by the end of the welcome and by `Revoir la visite` in Réglages (the application has no help menu).

Rules. It is one component of the shell (`shell/Tour.tsx`), and no page knows about it: it finds elements through `data-tour` attributes on shared components and existing test ids, and drives the page as a student would (a click on the value, the `szp:run` and `szp:mode` window events). Each step puts the page in the state it describes, so `Précédent` works from anywhere; leaving restores the explanation with nothing floating over it. The bubble is placed by pure geometry (`shell/tourPlacement.ts`, unit-tested): beside the element, never on it, never out of the window, and off the inspector when a side is free; the element is scrolled into view first, and when the inspector cannot move off the value or word it explains (a small window), the step takes the next one that stays visible. While the tour runs the page behind cannot be clicked and the application's shortcuts wait; `Échap` leaves the tour before anything else (it neither closes the inspector nor asks to go back to the home screen), and so does leaving the page. The bubble is a modal dialog named by its title and described by its text; the keyboard goes to its main button at every step, `Tab` stays inside, `←` and `→` move between steps, and at the end the focus returns to where it was (found again through its `data-tour` anchor when its page was drawn anew), or to the page's main button. A step whose element is not on screen is shown as a card in the middle of the window, without a ring. No movement beyond a fade, removed under reduced motion.

The tour changes nothing of the student's. When it ends, however it ends, the student is back on the page they were on, and what the tour had to change to show its example is put back: what was typed on `pivot-gauss`, the recent pages, the page last used in the module, the sidebar folded or not. Its example is solved through `szp:run` with `{ remember: false }`, so it does not enter the input history. (Started from `pivot-gauss` itself, the tour leaves its example there.) The tour stores nothing of its own: only the welcome is remembered. An installation that already has local data from before the welcome meets it once too, and keeps its settings. The web tests start from a stored state where the welcome was seen (`e2e/tests/storage.ts`, set in the Playwright configuration); only `web.welcome.spec.ts` and `web.tour.spec.ts` start from nothing, and a tool or test that writes the `szpmath` key itself puts `welcomeSeen: true` in it.

### 8.13 Windows installer
An assisted NSIS wizard (electron-builder, `build.nsis` in `desktop/package.json`), short and in the application's colours: welcome, folder, progress, finish. It installs for the current account only and never asks for administrator rights (`perMachine: false`, `allowElevation: false`; `desktop/installer/installer.nsh` forces the per-user mode, so the "for me or for everyone" page is never shown). It is in English and in French, chosen from the language of Windows without a question. The welcome page says that it installs without administrator rights and that the theme, the notation and the rounding are chosen in the application on its first launch (§8.12): the installer has no page for preferences and no licence page. It creates a desktop and a Start menu shortcut named SZPMath, offers to run the application at the end, and its uninstaller leaves the user's data in place.

The artwork (side panel 164 × 314 of the welcome and finish pages, the uninstaller's with a neutral accent, header 150 × 57; 24-bit bitmaps in `desktop/installer/`) is drawn by `node scripts/build-installer-art.mjs` from `desktop/icons/icon.svg` and the colours of `tokens.css`, with previews in `docs/installer/art/`; nothing about the brand is written twice. The application id (`fr.szpmath.app`) is unchanged, so the installer upgrades an existing installation where it is; a new installation goes to `%LOCALAPPDATA%\Programs\SZPMath`. The shell sets its AppUserModelID to the same id, so the taskbar shows the SZPMath icon. The user's data stays where v2.0.0 put it (`%APPDATA%\@szpmath\desktop`).

## 9. UI specification

Direction approved by the author: closer to macOS than to Notion; restrained chrome; light theme by default with a dark theme; one subtle hue per module; ReactBits used sparingly. The exact visual result is approved in the component gallery (milestone 2).

### 9.1 Navigation

- **Sidebar**, foldable to an icon rail (56 px; 240 px open). Top to bottom: logo and name; `Accueil`, an ordinary item with a blue house icon (icon only when folded), leading to the home screen; search box; `Favoris`; `Récents`; the modules, each with its colour dot; then, at the bottom, `Glossaire`, `Statistiques`, `Réglages`. Choosing a module opens the page last used there, or its first page.
- **Top bar**, always visible inside a module: the module's pages as a pill bar (ReactBits Pill Nav restyled with tokens, active pill in the module tint). A pill shows the page's short title when the locale gives one (`page.<module>.<id>.short`; the heading keeps the full title), so that every page of a module fits at 1280 px with the sidebar open. A button before the pills opens the module's overview (`#/m/<module>/apercu`): every page with its sentence and labels. In a narrower window, pages that do not fit collapse into a final pill that says how many (`+ 3 pages`) and opens a menu. Labels `Hors programme` and `Bonus` appear as a small tag on the pill and in the page header.
- **Home (`Accueil`)**: the logo and the name, static; the update notice when there is one (§8.11); `Reprendre` card (last page, neutral button) beside a card suggesting what to practise next (§8.10); on a first run, with nothing recorded, one welcome card leading to a first page instead; module cards (no glow; they grow by a couple of pixels on hover, with the module hue on the icon tile and the hover border), each with its progress once it has practice results (pages practised, success rate, a thin bar); recent pages and favourites side by side; a practice summary (answers, success, first-try rate); links to Glossaire, Statistiques and Réglages.
- A module has no screen one must go through (choosing it still opens a page; the overview is asked for), and there is no year filter.

### 9.2 Colour

All values live in `design/tokens.css`, which is the authority: the values below were the starting point, and several were adjusted at milestone 2 to meet the contrast rule (darker module hues in the light theme, lighter inks in the dark theme).

| Token group | Light | Dark |
|---|---|---|
| Window background | `#F5F5F7` | `#1C1C1E` |
| Surface (cards, zones) | `#FFFFFF` | `#2C2C2E` |
| Sidebar | `#ECECF0` | `#232325` |
| Border (hairline) | black at 8 % | white at 10 % |
| Text primary / secondary / tertiary | `#1D1D1F` / `#66666C` / `#6A6A70` | `#F5F5F7` / `#A8A8AE` / `#9D9DA3` |
| Brand blue | `#2563EB` | `#60A5FA` |
| Success / warning / danger | `#16A34A` / `#D97706` / `#DC2626` | `#4ADE80` / `#FBBF24` / `#F87171` |

Module hues (solid, used with a 10–14 % tint and a darker text shade derived in tokens): algèbre violet `#7C3AED`, analyse orange `#EA580C`, statistique descriptive green `#16A34A`, probabilités fuchsia `#C026D3`, statistique inférentielle teal `#0D9488`, optimisation amber `#CA8A04`, modèles d'apprentissage rose `#E0457B`. The module hue appears in three places only: the home page (module cards, recent pages), the sidebar (module icons, search results) and the top bar (the active pill). **Page content never takes the module hue** (author's decision, 2026-12-11): inside a page, the main button, step numbers, key words, clickable values and every other accent use the brand blue, so that an explanation looks the same in every module.

Main buttons and module tiles use `--accent-solid`, the module hue slightly muted, so that no button is flashy. Clickable values in formulas are a tinted box with no underline; result boxes have no side border. Every clickable element shows the pointer cursor.

Explanation highlight roles, fixed across modules: `pivot` (amber), `target` (blue, the entry or column being eliminated or computed), `changed` (neutral tint, the row or cell just modified), `result` (green), `rejected` (red, a rejection region or an impossible row).

Rules: no hex value outside `tokens.css`; every text and tint pair meets WCAG AA contrast in both themes (checked by a script); semantic colours never replace module hues and vice versa.

### 9.3 Typography, spacing, shape, motion

- **Type:** Arial for the whole interface, titles included (the author's choice at the milestone 2 review; system font, nothing to bundle); KaTeX fonts for mathematics. Sizes: 12 caption, 13 interface, 15 explanation body (line height 1.6), 17 section heading, 24 page title, 34 home wordmark. Arial has two weights, regular and bold. Tabular numbers in tables.
- **Spacing:** 4 px grid: 4, 8, 12, 16, 20, 24, 32, 40, 48.
- **Radius:** 6 small controls, 8 controls, 12 cards and zones, 16 dialogs, full for pills.
- **Depth:** hairline borders everywhere; shadows only on floating elements (popover, inspector, dialog, toast), two levels.
- **Icons:** Lucide, 1.5 px stroke, 16 px in controls and 20 px in the sidebar.
- **Motion:** durations 120 / 180 / 260 ms, one ease-out curve; page change is a 150 ms cross-fade; explanation steps fade in once when computed (Fade Content, staggered, total under 400 ms); nothing ever makes the user wait for an animation; with the system's reduced-motion setting, all motion collapses to instant.
- **ReactBits, the complete list:** Pill Nav (top bar; the highlight glides only when a page is chosen, hovering just outlines a pill), Text Type (empty-state hints only), Fade Content (step reveal), Count Up (statistics). The author removed three at the milestone 2 review: the typed home greeting, the glow on module cards (Spotlight Card) and the ReactBits Stepper, which is replaced by our own `PracticeStepper`. Adding another requires changing this line. Their sources live in `app/src/vendor/react-bits/` with the ReactBits licence notice (MIT + Commons Clause) and are restyled only through tokens.
- **Logo:** option C2: a white Σ with a pale typing cursor on a rounded square, background gradient sky blue `#38BDF8` to deep blue `#1D4ED8`. Master SVG in `desktop/icons/`, exported to `.ico` and `.icns`.

### 9.4 Page layouts

- **Every module page** says under its title, in one sentence, what it does.
- **`solver` and `data` pages:** page header (title, labels, favourite star, `Explication` / `Entraînement` switch, `Formulaire` when available, export). Below: input zone on the left, output zone on the right, separated by a draggable divider limited to 280–520 px for the input zone (360 default; 440 default on `data` pages). When the page has a figure, it sits **above the explanation** in the output zone. The inspector floats over the content area only.
- **`visual` pages:** controls on the left (same limits), the drawing on the right with its own controls (animation, legend), then the readout: the short explanation the engine returns, with the inspector. A visual page follows its input as it is typed, with no button to run. It places shapes on the screen itself (interpolation of an animation, projection, a combination driven by sliders); everything displayed as mathematics, and every number read in the explanation, still comes from the engine.
- **Home, Glossaire, Statistiques, Réglages:** a single centred column, 960 px maximum.
- **Réglages:** theme (clair, sombre, système), default system display (matrice, accolade), rounding (decimals for approximate values: 2 by default, 4 for probabilities), chart background grid (on by default; the two axes are always drawn), update check (desktop app only, on by default, §8.11), the list of keyboard shortcuts (§9.7), `Revoir la visite` (replays the guided tour, §8.12), `Revoir l'accueil` (shows the welcome of the first launch again, §8.12), reset local data (with confirmation; erases settings, favourites, recents, input history and practice results, and the memory of the welcome).

### 9.5 States

- **Engine loading:** the shell is usable; the output zone shows a skeleton with a progress line and one sentence; the main button is in a loading state. Target: ready in under 6 s on a cold start.
- **Empty:** a short hint (Text Type, once) and a `Charger un exemple` button.
- **Computing:** if a solve takes more than 300 ms, a progress indicator replaces the output; never before.
- **Invalid input:** inline on the field, with the reason.
- **Internal error:** an error state with `Réessayer`; the input is kept.

### 9.6 Shared component library

A first-class deliverable, shown in the gallery route in both themes. Every page is assembled only from it. Controls: Button (primary, secondary, ghost, danger), IconButton, Segmented, Switch, Checkbox, Radio, Select, TextField, NumberField, ExpressionField (with palette and preview), Slider. Mathematical inputs: MatrixInput, VectorInput, DataTableInput (raw series, value–count table, class table, paired data, contingency table), RowOperationField. Mathematical display: InlineMath, MathBlock, MatrixDisplay, SystemDisplay, VariationTable, DataTableDisplay, RuleBox, Callout, ResultBox. Charts: axes, bars, histogram, line, shaded area, box plot, scatter with line, contour, 3D canvas. Navigation and surfaces: Sidebar items, PillNav, SearchBox with results, Card, ModuleCard, Tag, Tooltip, Popover, Dialog, Toast, SideSheet, Inspector, SplitPane, Stepper. Feedback: Skeleton, EmptyState, ErrorState, Progress, Kbd, HistoryPopover, StatTile.

One matrix input and one matrix display exist, used everywhere (v1 had five copies of each). The matrix and vector inputs are drawn between parentheses with flat, tightly packed cells; their size is set from one small button ("3 × 3") that opens a grid to click and two fields to type the numbers (the author's choice: no always-visible steppers); the data table input is a ruled table with a header row. Charts draw both axes as solid lines, an optional background grid, and a readout of the nearest value on hover.

### 9.7 Window and keyboard

- Designed for 1920×1080. Fully usable at a 1280×680 viewport (a 1080p laptop at 150 % scaling). Minimum window 1100×640.
- `Esc` closes the topmost open element (popover, palette, inspector, dialog, side sheet). If nothing is open, it asks `Retour à l'accueil ?`; confirming goes home.
- `Tab` and `Shift+Tab` only move the focus, as in any application: with nothing focused, `Tab` goes to the first control; they never fold the sidebar (`Ctrl+B` does). A modal dialog keeps the focus inside it. A page that opens with nothing focused gives the keyboard to its first text field in view.
- `Ctrl+K` search, `Ctrl+Entrée` run the page's main action, `Ctrl+D` favourite, `Alt+←` / `Alt+→` back and forward. On macOS, `Cmd` replaces `Ctrl`. The main button of a `solver` page names its shortcut in its tooltip, and Réglages lists them all. On a wide window (from 1600 px) the form starts at the width of a data form and the key is written beside the main button, where the column has room for it; the search box shows the platform’s key.
- Everything is reachable by keyboard, with visible focus. Values that open the inspector keep the number of `Tab` stops low: a value in a sentence is a button of its own; a matrix is one stop (an ARIA grid: the arrows, `Home` and `End` move between cells, `Entrée` or `Espace` opens), its hint said once in its name; a formula, and the title of a folded step, is one stop for all its values (buttons hidden from view, moved through with the arrows, the value pointed at ringed where it is written). A drawing's points are buttons. A table wider than its place takes the keyboard so that the arrows scroll it. Opened from the keyboard, the inspector takes the focus; `Échap` closes it and gives the focus back.

## 10. Internationalisation and content rules

- No user-facing string in code, Python or TypeScript. All strings live in `app/locales/fr/`, referenced by key, including every word of every narration token. Enforced by lint (§13.3).
- Mathematical notation is produced by the core printer (§6.5), locale-aware from the start.
- French typography is applied when the strings are loaded (`frenchSpaces` in `app/src/i18n`), outside `$mathematics$`: the space before `:` and inside `« »` is non-breaking, and the one before `; ? !` is a narrow non-breaking space. Locale and content files are written with plain spaces. A test that matches such a text with a regular expression writes `\s` for that space.
- The French is written for students: direct, second person plural avoided in favour of « on », sentence case, no exclamation marks.
- **Course material never enters the repository or the app.** `reference/courses/` and `reference/digests/` are git-ignored. App texts, glossary entries and built-in examples are original wording and original data. Fixtures derived from course examples or real tests live in the git-ignored `reference/fixtures/` and are used by local tests only; committed tests use original examples.

## 11. Mathematical conventions

Decisions taken with the author. Where the course and v1 disagree and nothing is said here, follow the course digest and say so in `PROGRESS.md`.

### 11.1 Linear systems (Gauss)
- **Display:** augmented matrix `[A|B]` by default, because matrices must be copyable between pages; a switch near the input shows the same derivation in brace form with rows labelled `L1, L2, …`, as written in exams. Both are renderings of the same trace.
- **Unknowns** are `x1 … xp`. Free unknowns keep their own names (« inconnues secondaires »); there is no renaming to parameters. Pivot unknowns are « inconnues principales ».
- **Pivot and elimination rule** (the teacher uses both methods; apply the one that suits the matrix and mention the other in a callout):
  1. If the pivot position holds ±1, keep it.
  2. Otherwise, if a row below holds ±1 in that column, swap it up (« coefficient plus maniable »), preferring 1 over −1, then the first such row.
  3. Otherwise, if every entry below is an integer multiple of the pivot, keep it and use `Li ← Li − m·Lh`.
  4. Otherwise use the fraction-free combination `Li ← p'·Li − t'·Lh`, where `p'` and `t'` are the pivot and the target divided by their gcd, choosing as pivot the non-zero entry of smallest absolute value.
  With `p = ±1` the narration says simply that a multiple of `Lh` is subtracted or added.
- **Symbolic entries:** prefer numeric pivots; a symbolic pivot is used only when no numeric candidate exists, with a callout stating it is assumed non-zero.
- A column with no usable pivot produces an explicit step: it is where rank deficiency becomes visible.
- Rows `0 = 0` are reported as redundant and removed; a row `0 = b`, `b ≠ 0`, ends the trace: « le système n'est pas compatible ».
- Conclusion wording follows the course: unique solution found « en remontant »; infinitely many solutions with principal unknowns expressed from the secondary ones; no solution.
- **Gauss-Jordan** † is offered as a second method: same pivot rule, then normalisation and elimination above the pivots.

### 11.2 Other linear algebra
- **Determinant:** order 2 by the diagonal rule; otherwise expansion along the row or column with the most zeros (ties: first column, then first row), sign written `(-1)^{i+j}`; when one row operation `Li ← Li + βLj` creates a line with all but one zero, do it first and say that it does not change the determinant; triangular matrices by the product of the diagonal. Every minor is a child step (never a bare number).
- **Inverse:** by the comatrix (`A^{-1} = \frac{1}{\det A}\,{}^t\mathrm{com}(A)`), or by solving `AX = B` with a literal second member; Gauss-Jordan on `(A|I)` †. Transpose is written `{}^tA`.
- **Cramer:** `D`, then `D_i` with the column replaced; if `D = 0` the system is not de Cramer and the page points to Gauss.
- **Sub-spaces:** the three conditions are really verified. When one fails, the trace exhibits a concrete counter-example. Bases come from parametrising with the free coordinates and factoring them out.
- **Diagonalisation:** `P_A(λ) = det(A − λI)` kept factorised; eigenvalues in increasing order; eigenvectors read off by factoring the free unknown, not normalised; `D` and `P` in the same order; `A^n = PD^nP^{-1}`.

### 11.3 Analysis
- **Derivatives:** the structure is identified (somme, produit, quotient, composée, puissance) and the rule applied recursively, each sub-derivative being a child step, with `u`, `v` named as in the course tables. The tables include the trigonometric and `ln u` lines the exercises need.
- **Extrema in one variable:** by the sign change of `f'` in the tableau de variations. No second-derivative test.
- **Limits:** technique chosen in the course's order: substitution directe, factorisation, conjugué, changement de variable, règle de l'Hôpital, degree rule for rational functions at infinity; one-sided limits for piecewise functions. Croissances comparées †. When no taught technique applies, the result is given with a callout saying it is computed directly.
- **Critical points, two variables:** `det H > 0` and `∂²f/∂x² > 0` minimum; `det H > 0` and `∂²f/∂x² < 0` maximum; `det H < 0` point selle; `det H = 0` inconclusive. Three variables: signs of the eigenvalues of the Hessian.
- **Gradient descent:** `a_{k+1} = a_k − δ f'(a_k)`, step called « le pas », fixed number of iterations, table `k | a_k | f'(a_k) | f(a_k)`. Newton: `x_{n+1} = x_n − f(x_n)/f'(x_n)`.

### 11.4 Descriptive statistics
- **Median** of a series: middle value for odd `n`, mean of the two middle values for even `n`. Value–count tables are treated as the expanded series. Classes: linear interpolation.
- **Quartiles:** « médiane des moitiés »; for odd `n` the median belongs to neither half. The inspector entry mentions that other definitions exist.
- **Variance:** `V_x` with divisor `n` (definition and Koenig), with the corrected `V'_x` (divisor `n − 1`) shown alongside and explained.
- **Coefficient interquartile relatif:** `(Q_3 − Q_1)/M_e`.
- **Skewness and kurtosis:** v1's formulas. On `forme`: moments and standard deviation with divisor `n`, kurtosis with `− 3`. On `normalite` (Jarque-Bera): centred moments with divisor `n` over powers of the corrected variance, `JB = \frac{n-k}{6}\left(S^2 + \frac{(K-3)^2}{4}\right)`. Interpretation thresholds from the course: ±0,5 and ±1 for skewness, ±2 for kurtosis.
- **Outliers:** outside `[Q_1 − 1{,}5\,IQR ; Q_3 + 1{,}5\,IQR]`.
- **Correlation and regression:** `C_{xy} = \overline{xy} − \bar x\bar y`, `R = C_{xy}/(σ_xσ_y)` with divisor `n`, `y = ax + b`, `a = C_{xy}/σ_x^2`, `b = \bar y − a\bar x`.

### 11.5 Probability and inference
- **Notation:** `N(m, σ²)` (second parameter the variance), `E(λ)` for the exponential law, `B(n, p)`, `P(λ)`.
- **Tests** follow the course's déroulement (hypothèses, risque, statistique et loi sous `H_0`, décision, conclusion en contexte) and show both decision styles: critical value and p-value.
- **Quantile notation and tables** as in the course: `t_β` (two-sided normal by confidence level), `t_α` (two-sided by risk), `t_{α,k}` (upper-tail khi-deux). Embedded tables use these conventions.
- **Estimation:** normal-approximation intervals with `V_x` as in the slides for large `n`; Student and khi-deux intervals with the corrected variance. The explanation states which is used and why. Thresholds: `n > 30`; `n_1 + n_2 ≥ 50`.
- **Khi-deux tests:** expected counts must be at least 5; otherwise the trace merges classes and says so.
- Content beyond the course is kept and labelled: Lilliefors, khi-deux d'homogénéité, loi géométrique, arrangements, intervals for the median, skewness and kurtosis, Gauss-Jordan, intégrales, croissances comparées.

### 11.6 Optimisation (second year)
Decided with the author on 2026-12-11, from the course and its real test. The test decides where the decks disagree.
- **Writing.** A programme is written `max` or `min` of the objective next to a brace of constraints, sign constraints last. Variables are `x, y` (and `z`) with an objective `f`, or `x_1, x_2` with an objective `z`; the page follows what the student types. Points and vectors use semicolons: `(4 ; 3)`. Function arguments use commas: `f(x, y)`.
- **Numbers.** Computations stay in exact fractions. A final result that is not an integer also gets its decimal writing: `28/5 = 5,6` when it is finite, `≈` at the rounding setting otherwise (`printing.decimal_latex`). A remark says when an optimum is not a whole number of units; the continuous optimum is the answer given.
- **Vocabulary.** « région admissible » (the glossary lists « région réalisable » and « domaine admissible »), « sommet », « contrainte saturée », « contraintes de signe », « droite de niveau », « pas » `η`, « matrice hessienne », « Lagrangien ».
- **Linear programme, two variables.** The vertex method is the decision rule. Boundary lines are named `D_1, D_2, …` in the order typed; the side kept is found by testing the origin (another point when the line goes through it). Vertices are the intersections of two boundaries that satisfy every constraint, named `O` (the origin), then `A, B, …` counter-clockwise; an intersection that is not a vertex is listed with the constraint it breaks. Two general lines are intersected by elimination on equations numbered (1) and (2), then substitution. The objective is evaluated at every vertex in a table (Sommet, Obtenu par, value) with the best row marked. The level line through the optimum is drawn dashed and the sliding level line is mentioned as the accepted alternative. Special cases are results: empty region, objective without bound, two optimal vertices (the whole side is optimal), region without vertex.
- **Sensitivity.** By re-solving with the changed right-hand side, as the course does; the prix fictif of a constraint is the change of the optimal value per unit, zero for a constraint that is not saturated.
- **Unconstrained, two variables.** The teacher's table: `det(H) = rt − s²`, then `Tr(H) = r + t` (`det > 0` and `Tr > 0` minimum local; `det > 0` and `Tr < 0` maximum local; `det < 0` point selle; `det = 0` no conclusion). This replaces the sign of `r` used in §11.3 for the first-year page; both agree when `det > 0`.
- **Gradient descent, two variables.** `(x_{k+1} ; y_{k+1}) = (x_k ; y_k) − η ∇f(x_k, y_k)`, one iteration by default, with `f` compared before and after.
- **Lagrange.** `L = f + λ(g − c)` by default, with a switch to `L = f − λ(g − c)` and a callout giving the multiplier in the other convention; practice accepts either sign of `λ`. The meaning of `λ` is given in its positive reading (change of the optimal value for one more unit of the constraint). The nature of the point is an optional folded step, outside the checkpoints: with two variables and one constraint, the determinant of the Hessienne bordée (`> 0` maximum, `< 0` minimum, the reverse of the unconstrained rule), with `Q(h, k)` mentioned in a note; with three variables, nothing, as in the test.

### 11.7 Modèles d'apprentissage (second year)
Decided on 2026-12-12 from the course and its real test (contrôle continu: one exercise of multiple regression and one of logistic regression, no statistical test, no drawing). The decks and the exercise documents disagree on several conventions; **the test follows the exercise collections, and so does the app**. The glossary lists the other writings.
- **Numbers.** Data are exact (a decimal typed is an exact rational). Matrices, sums and coefficients of a regression stay exact fractions, the decimal writing being added to a result that is not an integer. Per-observation tables (`ŷ_i`, `e_i`, `z_i`, `p_i`, losses) and everything that involves a root, an exponential or a logarithm are written in decimals: intermediate values at the working precision (4 decimals), final results at the rounding setting (2 decimals, as the test asks), `≈` when rounded. Nothing is re-rounded between steps: the engine keeps the exact value behind every decimal shown. Practice accepts an answer within one unit of the last decimal asked (a student who rounded intermediate values is not wrong), as `valid-alternative` with a note when it is not the rounding of the exact value.
- **Descriptive statistics.** `\bar x`, `V(x)`, `\sigma_x`, `\operatorname{cov}(x,y)`, `r_{xy}` with divisor `n` (collections and test); a switch gives the divisor `n − 1` of the decks, written `s_x^2`, and practice accepts both. `r`, the coefficients and `R^2` do not depend on it, and the explanation says so.
- **Variables.** `y` is explained by `x` (one variable) or `x_1, …, x_p` (`p ≤ 3`); `n` observations indexed by `i`.
- **Simple regression.** `\hat y = \hat a x + \hat b`, `\hat a = \operatorname{cov}(x,y)/V(x)`, `\hat b = \bar y − \hat a\bar x`. The decks' `y = \beta_0 + \beta_1 x` is the glossary alias.
- **Multiple regression.** `Y = X\beta + \varepsilon`, `X` with a first column of ones, dimensions stated; `\hat\beta = (X^TX)^{-1}X^TY` with hats; transpose written `X^T` in this module (the course's writing, unlike `{}^tA` in §11.2). The inverse of a 2×2 or 3×3 `X^TX` is computed by the comatrice (`methods/inverse.py`, the determinant by `methods/determinant`); a 4×4 inverse is given, as the course gives it to software, and checked by a product. The variance–covariance formulas for `p = 2` are the accepted alternative. A coefficient is read « toutes choses égales par ailleurs ». `X^TX` not invertible (collinear columns, too few observations) is a result with its reason.
- **Fitted values and quality.** `\hat y_i`, residual `e_i = y_i − \hat y_i`, check `\sum e_i = 0`. Sums of squares are **SST** (totale), **SSR** (expliquée), **SSE** (résiduelle), always with the French word next to the abbreviation because TSS/ESS/RSS and SCT/SCE/SCR name the same quantities with the letters crossed; `SST = SSR + SSE` is checked, and when it fails (a model that is not the least squares one) the explanation says why and `R^2 = 1 − SSE/SST` is the definition used. `R^2_{\text{ajusté}} = 1 − (1 − R^2)(n − 1)/(n − p − 1)`. Error metrics MAE, MSE, RMSE (MAPE when no `y_i` is zero), read in the unit of `y`. A prediction says whether the point is inside the observed ranges.
- **Inference (bonus).** `\hat\sigma^2 = SSE/(n − p − 1)`, `s(\hat\beta_j)`, `t_j`, `F`, quantiles written `t_{0{,}975}(n − p − 1)` and `F_{0{,}95}(p ; n − p − 1)`, decision « on rejette `H_0` si … », level 5 %. Jarque-Bera with `1/n` moments, `K = 3` for a normal law and the threshold 5,99.
- **Classification.** Class 1 is the event studied. Confusion matrix with rows « Réel 0, Réel 1 » and columns « Prédit 0, Prédit 1 »: `VN, FP` then `FN, VP`. Metrics by their French names: exactitude, taux d'erreur, précision, rappel (sensibilité, TVP), spécificité (TVN), `F_1`, TFP, TFN, taux de fausses omissions, in a table Métrique, Formule, Calcul, Valeur.
- **Logistic regression.** Score linéaire `z_i = \beta_0 + \beta_1 x_{i1} + …`, sigmoïde `p_i = \sigma(z_i) = 1/(1 + e^{−z_i})`, natural logarithm `\ln`, class 1 **when `p_i ≥ s`** (`s = 0{,}5` by default, so `p = 0{,}5` exactly is class 1). Log-loss `J = −\frac1n\sum[y_i\ln p_i + (1 − y_i)\ln(1 − p_i)]`, individual losses `\ell_i`, compared with `\ln 2`. Cote `p/(1 − p) = e^z`, odds ratio `e^{\beta_j}`. Frontière de décision `z = 0` (`x^* = −\beta_0/\beta_1`, or the line `x_2 = a x_1 + b`). The decks' « fonction logistique », `\log` and `LL` are glossary aliases.
- **Gradient descent.** Taux d'apprentissage `\alpha`; per iteration the table `x_i, y_i, z_i, p_i, p_i − y_i, (p_i − y_i)x_i` with its row « Moyenne », whose means are `\partial J/\partial\beta_0` and `\partial J/\partial\beta_1`; all coefficients updated from the old values; `J` before and after.
- **Bonus chapters** keep their decks' conventions. Naive Bayes: `P(Y = k)`, conditional frequencies, normal density with the variance of the class computed with `n − 1` (a switch gives `n`), products compared as scores, no smoothing (a zero frequency is explained). Trees: `g = 1 − \sum p_i^2` by default and entropie `e = −\sum p_i\log_2 p_i` as a switch, `x ≤ c` to the left, candidate thresholds at the midpoints of consecutive values (the app's own rule, stated as such).

## 12. Page specifications

Each entry: what the student gives, what the page explains, its practice checkpoints, and v1 defects to fix. Inputs accept exact rationals and, where meaningful, symbols. Sizes are limits, not targets: 3×3 and 4×4 must feel instant.

### 12.1 Algèbre linéaire

- **`calcul-matriciel`** — Two matrices (up to 6×6) and a scalar. Operations: sum, difference, scalar multiple, product, transpose, power. Explains size conditions (and why an operation is impossible), and the product cell by cell with the row and column highlighted. Checkpoints: is the operation possible and what size is the result; the result. v1 gave results only.
- **`pivot-gauss`** — The template page. System `n × p` (up to 6×7), method Gauss or Gauss-Jordan †. Step kinds: `pivot_choice`, `row_swap`, `elimination`, `column_skip`, `normalization` (Gauss-Jordan), `classification` (inconnues principales et secondaires, number of pivots), `compatibility`, `back_substitution`, conclusion. Checkpoints: the échelonné form; principal and secondary unknowns; the solution set. v1 defects: silent column skip, swap justification reading the pivot after the swap, `abs()` on symbolic entries.
- **`determinant`** — Square matrix up to 5×5. Methods of §11.2 with every minor expandable. Checkpoints: which line to expand along; the cofactors; the value. v1 printed sub-determinants as bare numbers.
- **`inverse`** — Square matrix up to 4×4. Methods: comatrice; system with literal second member; Gauss-Jordan †. Shows the check `A A^{-1} = I`. Checkpoints: determinant and invertibility; comatrix; inverse.
- **`cramer`** — Square system up to 4×4. Checkpoints: `D` and whether the system is de Cramer; each `D_i`; the solution.
- **`sous-espaces`** — A subset of `ℝ^n` (`n ≤ 4`) given by one to three equations in the coordinates. Tasks: is it a sous-espace vectoriel (three conditions, or a counter-example); basis and dimension. Checkpoints: each condition; a basis; the dimension. v1 declared any set containing the zero vector a sub-space.
- **`familles-vecteurs`** — Up to five vectors of `ℝ^n` (`n ≤ 5`). Tasks: libre or liée (with the dependency relation), génératrice, base, rang, is a given vector a combination of the family. The underlying system is solved with the Gauss trace as children. Checkpoints: the system; its solutions; the conclusion.
- **`applications-lineaires`** ◆ — A linear map by its matrix. Tasks: image of a vector, noyau and image with bases, rang and théorème du rang, injective / surjective / bijective, change of basis (`P`, `P^{-1}AP`). Checkpoints: a basis of the kernel; the rank; the conclusion.
- **`diagonalisation`** — Square matrix 2×2 to 4×4. Characteristic polynomial, eigenvalues with multiplicities, each eigenspace in the course's layout, diagonalisability, `D`, `P`, `P^{-1}`, `A^n`. A button sends the matrix to `transformations`. Checkpoints: `P_A(λ)` factorised; eigenvalues; a basis of each eigenspace; diagonalisable or not; `D` and `P`.
- **`transformations`** — `visual`. Switch 2D / 3D. A matrix transforms the unit square or cube and the grid, on a canvas that is dark in both themes (`--scene-*` tokens): the grid of the start, faint, under the transformed grid, bright. Each basis vector has one fixed colour (`--basis-1..3`), shared by its image on the drawing and by its column of the matrix in the form and in the explanation (`data-tone="basis-j"`). The image of the unit square is filled, with its area (the exact determinant from the engine, in absolute value) written inside; in 3D the volume is written in the corner of the canvas. When orientation is reversed the shape is hatched in another colour and the canvas says so. The animation goes from the identity to the matrix and plays by itself whenever the matrix changes (not under reduced motion), with play / pause / replay and a scrubber. In 2D the tips of the images of the basis vectors are handles: dragged, or moved with the arrow keys, they land on halves and rewrite their column of the matrix; the explanation follows. Eigenvectors overlay; a mode for linear combinations of the columns. The 3D view stays our own SVG projection (slight perspective, faces shaded by how they face the viewer), turned by dragging.

### 12.2 Analyse

- **`traceur`** — `visual`. Several functions, pan and zoom, window settings, readout of roots, extrema and intersections.
- **`derivation`** — A function of `x`. Derivative by the rules (§11.3), simplified in developed and factorised forms; nombre dérivé from the definition for simple functions; tangent at a point with a plot and a slider. Checkpoints: the structure and rule; `u'` and `v'`; `f'(x)`; the tangent.
- **`etude-fonction`** — Domain, `f'`, sign, tableau de variations with limits at the bounds, extrema (local or global), plot. Checkpoints: zeros of `f'`; the sign table; the extrema and their nature.
- **`convexite`** — `f''`, its sign, convex and concave intervals, points d'inflexion, plot.
- **`limites`** — Function, point (finite, `±∞`, left or right). Names the indeterminate form, applies the taught technique step by step, concludes on asymptotes. Checkpoints: the form; the technique; the limit. v1 gave only the result.
- **`continuite`** — Piecewise functions (two or three pieces): continuity at a junction, the constant that makes a function continuous, repairable discontinuity; domain of continuity of an expression; théorème des valeurs intermédiaires on an interval. Checkpoints: left and right limits; the conclusion.
- **`integrales`** † — Primitive by recognised forms and by parts, definite integral with the bracket notation, area plot, valeur moyenne. Checkpoints: the form; a primitive; the value. v1's plot window was fixed and often missed the function.
- **`descente-gradient`** — Modes: descente de gradient in one variable (table, plot of the iterates, comparison with the analytic minimum, effect of the step), Newton (iterates and tangents), one or more descent steps in two variables for a cost function. Checkpoints: the update formula; `x_1`, `x_2`; the comment on convergence.
- **`plusieurs-variables`** — `f(x, y)` or `f(x, y, z)`. Domain, partial derivatives, gradient at a point, level curve through a point, tangent plane and linear approximation; surface and contour plots. Checkpoints: each partial derivative; the gradient at the point; the tangent plane.
- **`points-critiques`** — First-order system and its solutions, Hessian, nature of each critical point (§11.3), value and whether the extremum is global for a quadratic; convexity through the eigenvalues; extrema on a rectangle. Checkpoints: the critical points; the Hessian; the nature.

### 12.3 Statistique descriptive

All pages share one data input: raw series, value–count table, or classes with counts. Data persists across the module's pages. (`app/src/pages/SeriesField.tsx`, read by `methods/serie.py`; `tableaux-graphiques` also accepts the modalities of a qualitative variable. `correlation-regression` has its own table of pairs. The other writing of the variance, `1/(n−1)`, is shown as `V'_x` and accepted in practice.)

- **`tableaux-graphiques`** — Type of variable; table with effectifs, fréquences, fréquences cumulées, densités for unequal classes; diagramme en bâtons, histogramme, diagramme circulaire (angles), courbe des fréquences cumulées. Checkpoints: a frequency; a density; which chart suits the variable.
- **`tendance-centrale`** — Mode or classe modale, médiane (with graphical reading for classes), moyenne (pondérée, class centres), moyenne tronquée, géométrique, harmonique.
- **`dispersion`** — Étendue, quartiles, écart interquartile, écarts absolus, variance and écart-type (both divisors), coefficients of relative dispersion, boîte à moustaches with outliers, winsorisation.
- **`forme`** — Skewness and kurtosis with interpretation and comparison to the normal curve.
- **`correlation-regression`** — Paired data. Scatter plot, covariance, `R`, `R²`, significance test, regression line and forecast; exponential, power and logarithmic models by change of variable, chosen by the largest `|R|`. Checkpoints: `C_{xy}`; `R`; the line; a forecast.

### 12.4 Probabilités

- **`denombrement`** — Factorielle, combinaisons, arrangements †, with the expanded computation and a short guide to choosing (order, repetition).
- **`variable-discrete`** — A law given as a table. Checks that it is a law; `E(X)`, `E(X²)`, `V(X)`, `σ`; probabilities of events; bar chart.
- **`lois-discretes`** — Bernoulli, binomiale, Poisson, géométrique †. `P(X = k)`, `≤`, `>`, between; expectation and variance; conditions for recognising a binomial law; chart with the event highlighted.
- **`lois-continues`** — Uniforme, exponentielle, normale. Probabilities by the distribution function; for the normal law, centring and reducing then reading the table; inverse reading (quantile); density with the area shaded.
- **`khi2-student-fisher`** — The three laws: definition from the normal law, degrees of freedom, distribution function and quantiles with table reading in the course's conventions, density plots.
- **`moyenne-echantillon`** — Law of the sample mean, probabilities on it through the TLC (condition `n > 30`), with an illustration of the loi des grands nombres.

### 12.5 Statistique inférentielle

Inputs accept raw data or summary statistics.

- **`estimation`** — Point estimates; confidence intervals for a mean (normal; Student), a proportion, a variance (normal approximation; khi-deux), the parameter of a Poisson law and of an exponential law; median, skewness, kurtosis †. Checkpoints: the estimator; the quantile; the interval.
- **`tests-conformite`** — Mean, proportion, Poisson intensity against a reference value; two-sided and one-sided. Checkpoints: hypotheses; statistic; decision.
- **`deux-echantillons`** — Two independent means (normal; Student), paired samples, two proportions, two variances (Fisher).
- **`normalite`** — Jarque-Bera from data or from `n`, `S`, `K`; Lilliefors † with its table.
- **`khi2-adequation`** — Observed counts against a law: uniform, given proportions, binomial, Poisson. Merges classes when needed. v1's binomial and Poisson options were mis-specified (implicit `n`, silent renormalisation).
- **`khi2-independance`** — Contingency table. Expected counts, distance, degrees of freedom, decision, V de Cramer. A switch gives the homogénéité † wording.
- **`anova`** — Several groups. Decomposition of the sums of squares (SCE totale, inter, intra, with the other deck's names as aliases in the glossary), ANOVA table, `F`, `R²`, decision.

## 13. Quality

### 13.1 Core tests (pytest, native)
For every solver: the trace validates against the schema; **invariants** (replaying each recorded operation reproduces the next state; the solution satisfies the original problem; values' `producedBy` links resolve); **cross-checks** against SymPy's direct result (`linsolve`, `det`, `inv`, `diff`, `limit`, `integrate`) on generated inputs with hypothesis; **golden traces** (sequence of step kinds) for a handful of original examples; every `text` key emitted exists in the French locale; `generate` outputs are solvable and `check` accepts the reference answer. Distribution functions are cross-checked against SciPy to 1e-9. When `reference/fixtures/` exists, course-derived fixtures run too.

### 13.2 UI and end-to-end tests
Vitest (`app/tests/`) for the pure helpers: strings, formatting, clipboard parsing, the row-operation preview, the practice summary. Playwright covers each page in the web build, in Chromium and WebKit: load an example, solve, open the inspector on a value, answer practice checkpoints, export. The packaged Electron app is driven with every non-`app://` request refused, which proves offline operation: it starts the engine, solves a page and exports a PDF and a PNG. Screenshots of each page in both themes go to `docs/pages/`.

### 13.3 Lints (fail the build)
- `lint-tokens`: no colour literal anywhere in app code, and no pixel size or duration literal in a stylesheet, outside `design/tokens.css` (vendored ReactBits files excepted).
- `lint-i18n`: no user-facing literal in TS/TSX or Python; every key used exists. The gallery route, a review tool for the author, is excepted.
- `lint-concepts`: every concept link in a French string or a content file, every concept a solver attaches to a step and every `related` id names a glossary entry; every entry is complete and belongs to a known module.
- TypeScript strict; ruff on the core. ESLint is not used: the type checker and the three lints above cover what this project needs from it.

### 12.6 Optimisation

Variables are typed by name (`x`, `y`, `z` or `x1`, `x2`, `x3`); constraints are typed as relations (`<=`, `>=`, `=`). Conventions: §11.6. The exam's four exercises are the reference for what each page explains.

- **`programmation-lineaire`** — The model page of the module. A sense (maximiser, minimiser), a linear objective, one to five inequality constraints in two variables, and a switch for the sign constraints. Step kinds: `lines` (each boundary, two points, the side kept, the drawing of the region), `vertices` with one `vertex` child each and a `rejected` child (intersections outside the region), `evaluate` (the table), `optimum` (the drawing with the vertices and the optimal level line), `saturation` (each constraint at the optimum with its margin). Dead ends: empty region, objective without bound, no vertex. Checkpoints: which intersections are vertices; the vertex where two constraints meet; the optimal point and value; the saturated constraints.
- **`modelisation`** — A word problem as a small data table: two products (their names, what one unit counts), a gain or a cost per unit (optionally a selling price and unit costs, from which the margin is computed), and one to four resources or needs (use per unit of each product, amount available or required). Explains the method in three steps: decision variables with unit and period, objective, each constraint in words then as an inequality, sign constraints; then the assembled programme, which can be sent to `programmation-lineaire`. Built-in and generated exercises carry an original statement. Checkpoints: the objective; each constraint; the sign constraints.
- **`prix-fictifs`** — A programme as on `programmation-lineaire`, the constraint whose right-hand side changes and by how much (default: one more unit). Solves the programme, re-solves it with the new right-hand side (new vertex by elimination, new table), and reads the change of the optimal value; gives the prix fictif of every constraint (zero when it is not saturated), says when the change moves the optimum to other constraints, and checks `∇f = λ_1 ∇g_1 + λ_2 ∇g_2`. A second task treats a programme with a single constraint by comparing the ratios gain per unit of resource (two or three variables). Checkpoints: the new vertex; the new optimal value; the prix fictif; for the ratio task, the ratios and the optimum.
- **`sans-contrainte`** — A function of two variables. Gradient, the system `∇f = 0` and its critical points `M_1, M_2, …`, the Hessian, then at each point `det(H)`, `Tr(H)` and the nature of the point, the value of `f`, and a drawing of the level curves with the points. A second task treats a function of one variable (`f'`, then `f''`, then the sign change of `f'` when `f''` is zero). Checkpoints: the gradient; the critical points; `det(H)` and `Tr(H)`; the nature; the optimal value.
- **`descente-gradient-2d`** — A function of two variables, a starting point, a pas `η` and a number of iterations (one by default, ten at most). Gradient, then for each iteration the gradient at the point, the new point, the two values of `f` and whether `f` decreased; a table of the iterates, their path on the level curves, and a warning when the pas makes `f` increase. Checkpoints: the gradient at the starting point; the new point; the new value of `f`; whether it decreased.
- **`lagrange`** — A function of two or three variables, one equality constraint `g = c`, the convention for `L`, and whether the variables are positive. The Lagrangien, its partial derivatives and the system `∇L = 0`, the resolution (each variable from `λ` when the equations are linear in the variables; elimination of `λ` between two equations otherwise, as in the symmetric case of the test), the point, the value, `λ` and its meaning with a numerical check on one more unit; the optional second-order step of §11.6; with two variables, a drawing of the level curves, the constraint and the point. Several critical points are compared by their values. Checkpoints: the equations of `∇L = 0`; the point; the optimal value; `λ`; the effect of one more unit. **Methods** (input `method`, one solver id, so no page is added to the registry): `lagrange` (above); `substitution`, with two variables, solving the constraint for the variable that gives a single expression (linear in it first), writing `φ` of one variable, its derivative, the critical points, the sign of `φ''` and the other variable recovered, the same figure and conclusion, checkpoints `φ`, the critical value, the point, the value; when the constraint gives several branches (`x² + y² = 25` with free signs), no expression, or three variables, the trace explains why substitution is not offered and points to the Lagrangian. `kkt` (**Hors programme**, label on the method and callout): two variables, one or two inequality constraints (`≤`, `≥`; `<` and `=` refused), `max` or `min`; each choice of active constraints is a case (`2^m`), solved with the multipliers of the active ones, then kept when those multipliers are not negative and the inactive constraints hold; the candidates are compared in a table and a drawing, and a callout says whether concavity/convexity makes them global (constant Hessians only) or that the region must be bounded. Checkpoints: the active constraints, the point, the multipliers, the value. `generate` returns the Lagrange exercise and, under `alternatives`, the same level for the other methods; the page keeps the one of the current method.

### 12.7 Modèles d'apprentissage

Every page takes a data table (the shared `DataTableField`: one row per observation, pasted from a spreadsheet or typed). Conventions: §11.7. The four exercises of the contrôle continu are the reference for what each page explains; none of them asks for a drawing, so drawings are a complement (the `plot` block) and never a checkpoint.

- **`regression-multiple`** — The model page of the module: the first exercise of the test from end to end. One to three explanatory variables and `y`, 3 to 12 observations, the divisor of the variance, optionally a point to predict. Step kinds: `describe` (mean and variance of each variable, the correlations, what they say about redundancy), `matrix_form` (`Y`, `X`, the dimensions), `normal` (`X^TX` and `X^TY`, each entry a sum), `inverse` (determinant, comatrice, transpose, division, as foldable children), `coefficients` (`\hat\beta`, the equation), `interpretation`, `residuals` (table `y_i, \hat y_i, e_i, e_i^2`, check `\sum e_i = 0`), `decomposition` (SST, SSR, SSE, the check, `R^2`, `R^2_{\text{ajusté}}`), `metrics` (MAE, MSE, RMSE), `prediction`. Dead end: `X^TX` not invertible. Checkpoints: `X^TX`; the coefficients; SSE and `R^2`; the prediction (or the RMSE when no point is given).
- **`regression-simple`** — `x` and `y`, 3 to 15 observations. The table of deviations, products and squares; `\bar x, \bar y, V, \sigma`, `\operatorname{cov}`, `r` and its reading (sens, intensité); `\hat a`, `\hat b`, the line; `\hat y_i`, `e_i`; SST / SSR / SSE, `R^2 = r^2`; error metrics; a prediction with the extrapolation remark; the cloud and the line drawn. A second task fits an exponential, power or logarithmic model by change of variable and comes back to `y`. Checkpoints: the covariance; `r`; the line; `R^2`; the prediction.
- **`qualite-modeles`** — Data and one or two models given by their coefficients (the second can instead be given by its SSE alone, as software output). For each model: `\hat y_i`, `e_i`, whether `\sum e_i = 0`, SST, SSR, SSE, whether the decomposition holds (and why not when the model is not the least squares one), `R^2`, `R^2_{\text{ajusté}}`, the metrics, the first normal equation; then the comparison (smaller SSE, larger `R^2`, adjusted `R^2` when the numbers of variables differ) and a prediction with the model kept. Checkpoints: the residuals; SSE; `R^2`; which model is kept.
- **`inference-regression`** ◆ — Data for one to three explanatory variables. `\hat\sigma^2`, the standard errors from the diagonal of `(X^TX)^{-1}`, `t_j` against `t_{0{,}975}`, the global `F` against `F_{0{,}95}`, the test of `r` in simple regression, Jarque-Bera on the residuals. Checkpoints: `\hat\sigma^2`; a standard error; the decision on a coefficient; the decision on the model.
- **`matrice-confusion`** — Either the four counts, or a list of real classes with predicted classes or probabilities and a threshold. Each observation labelled VP / VN / FP / FN, the matrix in the course's layout, the table of metrics, the checks (rappel + TFN = 1, spécificité + TFP = 1), the comparison with the model that always answers the majority class. Checkpoints: the four counts; exactitude; précision; rappel.
- **`regression-logistique`** — Coefficients `\beta_0 … \beta_p` (`p ≤ 3`), a data table with the real classes, a threshold, optionally a new observation. `z_i`, `p_i` (the three calculator steps on the first one), classes, the confusion matrix with exactitude and précision, the log-loss with its individual losses against `\ln 2`, the frontière de décision (drawn with the points when `p ≤ 2`), the odds ratios, the new observation. Checkpoints: a score and its probability; the classes; the confusion matrix; the log-loss; the frontière.
- **`descente-gradient-logistique`** — `x` (one variable; two allowed) and `y`, the starting coefficients (zero by default), `\alpha`, one to three iterations; optionally a final model to evaluate. Per iteration the course's table with its row « Moyenne », the two partial derivatives, the update, `J` before and after and whether it decreased; a remark when `\alpha` makes `J` increase or the data are séparables; the least squares cost `J_{MC}` as a folded comparison. Checkpoints: the probabilities at the start; the partial derivatives; the new coefficients; the new `J`.
- **`bayes-naif`** ◆ — A small training table (qualitative columns as words, quantitative columns as numbers, a class column) and a new observation. Class proportions, conditional frequencies, mean and variance inside each class with the normal density, the product for each class, the decision; the normalised probabilities as a clearly marked addition. Checkpoints: the class proportions; a conditional frequency; the products; the class predicted.
- **`arbres-decision`** ◆ — Task 1: the class counts of a node and of its two children: `g` (or `e`) of each, the weighted impurity, the change of impurity, two candidate separations compared. Task 2: a small table (one or two quantitative variables, a class): the best threshold of each variable among the midpoints, the separation chosen, the recursion until pure nodes or depth 2, the tree as a table of nodes, the class of a new observation. Checkpoints: the impurity of a node; the weighted impurity; the best separation; the class predicted.

## 14. Milestones

Each milestone ends with: all checks green, `PROGRESS.md` updated, a commit, a push to `origin main`.

**M1 — Risk spike: the engine, offline, in the packaged app. Hard stop if it fails.**
Build the thinnest vertical slice: Electron shell serving the Vite build over `app://`; Pyodide, SymPy and a minimal `szpmath_core` loaded in a worker from bundled assets; one `solve` returning a small valid trace; KaTeX rendering it with one clickable value.
Acceptance: (a) native pytest green; (b) Playwright launches the **packaged** app with all external requests blocked, solves a 3×3 system, and finds the rendered result; (c) zero external requests attempted; (d) measured on this machine: engine ready ≤ 10 s cold (target 6), warm 3×3 solve ≤ 500 ms, numbers recorded in `PROGRESS.md`; (e) the web build passes the same test in Chromium and WebKit from a local static server; (f) installer size recorded.
**Hard stop:** if the engine cannot load offline in the packaged app, or is not ready within 20 s, or fails in WebKit for a reason not fixable within the milestone, stop and report with measurements and alternatives (native Python sidecar is the fallback to evaluate). Do not build on a broken foundation.

**M2 — Shell and design system. Planned stop for approval.**
Tokens, themes, the full shared component library (§9.6), sidebar, top bar, routing over the registry, home (static content), search over the registry, favourites and recents, settings, keyboard shortcuts, engine-loading states, the logo and icons, the gallery route showing the tokens and every component.
Acceptance: all lints green; Playwright screenshots of the gallery and the shell in both themes at 1920×1080 and 1280×680 saved in `docs/gallery/`; contrast test green; shortcuts tested. The 3D canvas and the contour chart are built with the pages that need them (M5, M7), not here.
**Then stop and wait for the author's approval of the visual design. Show the tokens and every component, both themes, with the screenshots. Build no page before approval. This is the only planned stop.**

**M3 — `pivot-gauss`, completely finished, as the template.**
Trace model and schema, Gauss solver with every step kind, explanation renderer, both displays, inspector with navigation stack, practice mode with decomposition and alternative-answer handling, generator, glossary entries, formula sheet mechanism, history, typed copy and paste, export, statistics recording.
Acceptance: §13 complete for the page; original test systems covering unique solution, one and two free unknowns, incompatible, column skip, symbolic entry, each branch of the pivot rule; practice accepts a valid non-reference row operation and continues from the student's matrix; export produces a full-derivation PDF and PNG; a written "how to add a page" checklist in `CLAUDE.md` refined from the experience.

**Order after M5 (changed by the author on 2026-12-11):** the two year-2 modules are built before M6: **MO — Optimisation** (`modelisation`, `sans-contrainte`, `descente-gradient-2d`, `programmation-lineaire`, `prix-fictifs`, `lagrange`), then **MA — Modèles d'apprentissage** (its nine pages, §12.7). Their page specifications are added to §12 when each module is designed. Same acceptance as M4–M10. Then M6 to M11 as below.

**M4 — Algèbre A:** `calcul-matriciel`, `determinant`, `inverse`, `cramer`.
**M5 — Algèbre B:** `sous-espaces`, `familles-vecteurs`, `applications-lineaires`, `diagonalisation`, `transformations`.
**M6 — Analyse A:** `traceur`, `derivation`, `etude-fonction`, `convexite`, `integrales`.
**M7 — Analyse B:** `limites`, `continuite`, `descente-gradient`, `plusieurs-variables`, `points-critiques`.
**M8 — Statistique descriptive:** its five pages and the shared data input.
**M9 — Probabilités:** its six pages and the distribution functions.
**M10 — Statistique inférentielle:** its seven pages.
Acceptance for each of M4–M10: every page meets the page contract (§7) and §13; screenshots of each page in both themes in `docs/pages/`; no shared component was forked; `PROGRESS.md` lists any deviation from the digests.

**M11 — Finish.**
Home with live data, Glossaire page, Statistiques page, complete search index, update notice, Windows installer, GitHub Actions workflow building and smoke-testing the macOS and Windows packages, both READMEs rewritten with new screenshots and install notes (including the unsigned-app steps on Windows and macOS), `LICENSE`, version 2.0.0.
Acceptance: full end-to-end suite green on the packaged Windows app, offline; CI green on macOS; web build green in Chromium and WebKit; a final pass over every page at 1280×680.

## 15. Build process

- **Resumability.** `PROGRESS.md` at the root records: current milestone and next action, a status table of the pages, measurements, open problems, deviations and decisions. It is updated at every commit. A session always starts by reading `CLAUDE.md` and `PROGRESS.md`, then only the sections of this spec it needs.
- **Models and effort.** Never above Fable 5.2 at high effort. The main session does the architecture, the shell, the Gauss template and all reviews. Pages of M4–M10 may be built by subagents on a cheaper model, one batch at a time, each given: the page contract, the template page as the example, the page's entry in §12, the relevant §11 conventions, and the digest sections named in §2.2. Every subagent result is reviewed and its tests run before it is committed.
- **Token economy.** Read digest sections, never whole digests; never re-read `reference/courses/` unless a digest is missing something; prefer text assertions to screenshots, and view screenshots only when a visual judgment is needed; do not re-read files just written.
- **Git.** Work on `main` (the branch `v2` was merged into it at the v2.0.0 release; version 1 is kept on the branch `v1`). Commit at each milestone and at stable points inside one; push at each milestone. Never commit `reference/courses/`, `reference/digests/` or `reference/fixtures/`.
- **Installing tools.** npm packages may be installed freely. Ask the author once before installing any toolchain beyond Node and uv-managed Python.

## 16. v1 defects that must not come back

- Computation and narration in one pass, with HTML strings (192 of them) and inline colours (190 stylesheet calls).
- Five copies of the matrix input and four of the matrix renderer.
- Silent column skip; swap justification read after the swap; `abs()` on symbolic entries.
- Sub-determinants shown as bare numbers.
- The sub-space check asserting stability without verifying it.
- Explanations that give only a result (limits, matrix calculator).
- Mis-specified laws in the khi-deux d'adéquation page.
- A misspelled package name (`statisitcs`) propagated through imports.

## 17. Departures from the earlier spec

Kept: the trace model, tokenised narration, recursive provenance, the floating inspector, adaptive practice with validity-plus-conformity marking, the glossary, input history, export, internationalisation rules, Pyodide.
Changed: scope (38 pages, not one); TypeScript instead of JavaScript; Electron instead of Tauri; no SciPy; a pill bar of pages and no module submenu; one hue per module instead of no accent colours; systems switchable between augmented matrix and brace form; free unknowns keep their names; the Gauss pivot rule of §11.1; practice mode with a problem generator on every solver page.
